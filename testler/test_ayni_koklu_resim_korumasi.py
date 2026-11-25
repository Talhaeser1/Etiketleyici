"""Aynı köklü (uzantısı farklı) iki resmin ortak etiket dosyası üzerinden korumanın atlanamaması (2026-11-25).

Etiket dosyası kök addan türetilir (ortak.png ve ortak.jpg -> ortak.txt); rol ve sahiplik tam ada bakar. Eskiden
"doğrudan" yetkili etiketçi, test karesinin ya da başkasının karesinin aynı köklü eşini açıp ortak etiketi okuyup
ezebiliyordu. Artık etiketi başka resimle ortak olan kare etiketçiye hiç açılmaz ve listesinde görünmez.
"""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.depolama.goruntuler import etiketi_ortak_mi  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

TEST_ETIKETI = "0 0.500000 0.500000 0.200000 0.200000\n"
AYSE_ETIKETI = "0 0.300000 0.300000 0.100000 0.100000\n"
KUTU = {"boxes": [{"cls": 0, "cx": 0.7, "cy": 0.7, "w": 0.1, "h": 0.1}]}


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    # ortak.png = test karesi, ortak.jpg = havuzdaki eşi; baska.png = Ayşe'nin karesi, baska.jpg = eşi;
    # Foto.png = test karesi, foto.jpg = yalnız harfi farklı köklü eşi; tek.png = eşi olmayan olağan kare.
    for ad in ("ortak.png", "ortak.jpg", "baska.png", "baska.jpg", "Foto.png", "foto.jpg", "tek.png", "a.b.png"):
        Image.new("RGB", (40, 30), "red").save(img / ad)
    (lab / "ortak.txt").write_text(TEST_ETIKETI, encoding="utf-8")
    (lab / "Foto.txt").write_text(TEST_ETIKETI, encoding="utf-8")
    (lab / "baska.txt").write_text(AYSE_ETIKETI, encoding="utf-8")
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    test = ["ortak.png", "Foto.png"]
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": test})
    monkeypatch.setattr(st, "ROL", {"test": set(test), "tampon": set()})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": [], "yol": None})
    yama("read_classes", lambda: ["nesne"])
    etiket_degisti()
    ayse = depo.ekle("Ayşe", "dogrudan")
    bora = depo.ekle("Bora", "dogrudan")
    depo.sahip_yaz("baska.png", ayse)
    istemci = A.app.test_client()
    istemci.set_cookie("etiketci", bora)
    return A.app.test_client(), istemci, depo, img, lab


def _etiket_klasoru(lab):
    return {p.name: p.read_text(encoding="utf-8") for p in lab.iterdir() if p.is_file()}


def test_ortak_etiket_tespiti(ortam):
    for ad in ("ortak.png", "ortak.jpg", "baska.png", "baska.jpg", "Foto.png", "foto.jpg"):
        assert etiketi_ortak_mi(ad), ad
    for ad in ("tek.png", "a.b.png"):
        assert not etiketi_ortak_mi(ad), ad


@pytest.mark.parametrize("es", ["ortak.jpg", "foto.jpg", "baska.jpg"])
def test_etiketci_ayni_koklu_esle_ortak_etiketi_ne_okur_ne_yazar(ortam, es):
    """ortak.jpg / foto.jpg test karesinin, baska.jpg Ayşe'nin karesinin etiket dosyasını paylaşır."""
    _, bora, depo, _, lab = ortam
    once = _etiket_klasoru(lab)
    r = bora.get(f"/api/labels/{es}")
    assert r.status_code == 403 and "boxes" not in (r.get_json() or {})
    assert bora.post(f"/api/labels/{es}", json={"boxes": []}).status_code == 403
    assert bora.post(f"/api/labels/{es}", json=KUTU).status_code == 403
    assert _etiket_klasoru(lab) == once
    assert depo.sahip(es) is None and depo.kimde(es) is None


def test_ortak_etiketli_kareler_etiketcinin_listesinde_gorunmez(ortam):
    _, bora, _, _, _ = ortam
    adlar = [i["name"] for i in bora.get("/api/info").get_json()["images"]]
    assert adlar == ["a.b.png", "tek.png"]


def test_esi_olmayan_karede_etiketci_akisi_bozulmadi(ortam):
    _, bora, depo, _, lab = ortam
    assert bora.get("/api/labels/tek.png").status_code == 200
    assert bora.post("/api/labels/tek.png", json=KUTU).status_code == 200
    assert (lab / "tek.txt").exists() and depo.ad(depo.sahip("tek.png")) == "Bora"
    assert bora.post("/api/labels/a.b.png", json=KUTU).status_code == 200


def test_yonetici_ortak_etiketli_karede_calismaya_devam_eder(ortam):
    """Kısıt yalnız etiketçiye: yönetici veri setini olduğu gibi görür ve düzenler."""
    yonetici, _, _, _, lab = ortam
    adlar = [i["name"] for i in yonetici.get("/api/info").get_json()["images"]]
    assert "ortak.jpg" in adlar and "ortak.png" in adlar
    assert yonetici.get("/api/labels/ortak.jpg").status_code == 200
    assert yonetici.post("/api/labels/baska.jpg", json=KUTU).status_code == 200


def test_es_klasore_dogrudan_kopyalaninca_onbellek_bayatken_de_korunur(ortam):
    """Liste önbelleği 3 sn bayat kalabilir; erişim denetimi eşi klasöre doğrudan bakarak görür."""
    _, bora, depo, img, lab = ortam
    assert bora.get("/api/labels/tek.png").status_code == 200       # önbellek doldu: tek.png'nin eşi yok
    (lab / "tek.txt").write_text(TEST_ETIKETI, encoding="utf-8")
    Image.new("RGB", (40, 30), "blue").save(img / "tek.jpg")         # eş dışarıdan kopyalandı; önbellek hâlâ eski
    assert not etiketi_ortak_mi("tek.jpg") and etiketi_ortak_mi("tek.jpg", kesin=True)
    once = _etiket_klasoru(lab)
    for ad in ("tek.jpg", "tek.png"):
        assert bora.get(f"/api/labels/{ad}").status_code == 403
        assert bora.post(f"/api/labels/{ad}", json={"boxes": []}).status_code == 403
    assert _etiket_klasoru(lab) == once


def test_eski_sahiplik_kaydi_zip_ile_ortak_etiketi_vermez(ortam):
    """Eş eklenmeden önce kalmış sahiplik kaydı varsa zip, artık test karesine ait olan etiket dosyasını içermez."""
    import io
    import zipfile

    _, bora, depo, _, _ = ortam
    bora_anahtar = bora.get_cookie("etiketci").value
    depo.sahip_yaz("ortak.jpg", bora_anahtar)
    depo.sahip_yaz("tek.png", bora_anahtar)
    assert bora.post("/api/labels/tek.png", json=KUTU).status_code == 200
    r = bora.get("/api/etiketci_zip")
    assert r.status_code == 200
    adlar = zipfile.ZipFile(io.BytesIO(r.data)).namelist()
    assert any(a.endswith("labels/tek.txt") for a in adlar)
    assert not [a for a in adlar if "ortak" in a]


def test_eski_inceleme_kaydi_ortak_etikete_onaylanamaz(ortam):
    yonetici, bora, depo, img, lab = ortam
    for ad in ("inc.png", "inc.jpg"):
        Image.new("RGB", (40, 30), "green").save(img / ad)
    st._ONB["zaman"] = 0.0
    depo.inceleme_yaz("inc.jpg", bora.get_cookie("etiketci").value, AYSE_ETIKETI, None)
    r = yonetici.post("/api/etiketci_incele", json={"ad": "inc.jpg", "karar": "onayla"})
    assert r.status_code == 409 and not (lab / "inc.txt").exists()
    assert yonetici.post("/api/etiketci_incele", json={"ad": "inc.jpg", "karar": "reddet"}).status_code == 200


def test_es_sonradan_eklenince_liste_yenilenince_korunur(ortam):
    """Görüntü listesi yenilendiğinde (3 sn önbellek) ortak kök hesabı da yenilenir."""
    _, bora, _, img, _ = ortam
    assert bora.get("/api/labels/tek.png").status_code == 200
    Image.new("RGB", (40, 30), "blue").save(img / "tek.jpg")
    st._ONB["zaman"] = 0.0                      # önbellek süresi dolmuş gibi
    assert etiketi_ortak_mi("tek.png")
    assert bora.post("/api/labels/tek.jpg", json=KUTU).status_code == 403
