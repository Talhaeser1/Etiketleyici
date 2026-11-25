"""Kare adının harf büyüklüğüyle (ve Windows kısa adıyla) sahiplik / test seti korumasının atlanamaması (2026-11-25).

Windows'ta "TEST.PNG" ve "test.png" aynı dosyayı açar; ama rol ve sahiplik kayıtları adı düz metin olarak karşılaştırır.
Eskiden "doğrudan" yetkili etiketçi adın harfini değiştirip test karesinin ve başkasının etiketini ezebiliyordu.
Artık bir karenin tek geçerli adı klasör listesindeki addır; başka yazımı 404 döner.
"""
import os
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.depolama.goruntuler import goruntu_adlari  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

TEST_ETIKETI = "0 0.500000 0.500000 0.200000 0.200000\n"
AYSE_ETIKETI = "0 0.300000 0.300000 0.100000 0.100000\n"
KUTU = {"boxes": [{"cls": 0, "cx": 0.7, "cy": 0.7, "w": 0.1, "h": 0.1}]}


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    for ad in ("kare.png", "ikinci.png", "test.png", "uzun_dosya_adli_kare.png"):
        Image.new("RGB", (40, 30), "red").save(img / ad)
    (lab / "test.txt").write_text(TEST_ETIKETI, encoding="utf-8")   # yöneticinin test seti etiketi
    (lab / "kare.txt").write_text(AYSE_ETIKETI, encoding="utf-8")   # başka etiketçinin (Ayşe) etiketi
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": ["test.png"]})
    monkeypatch.setattr(st, "ROL", {"test": {"test.png"}, "tampon": set()})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": [], "yol": None})
    yama("read_classes", lambda: ["nesne"])
    etiket_degisti()
    ayse = depo.ekle("Ayşe", "dogrudan")
    bora = depo.ekle("Bora", "dogrudan")
    depo.sahip_yaz("kare.png", ayse)
    istemci = A.app.test_client()
    istemci.set_cookie("etiketci", bora)
    return A.app.test_client(), istemci, depo, img, lab


def _etiket_klasoru(lab):
    return {p.name: p.read_text(encoding="utf-8") for p in lab.iterdir() if p.is_file()}


@pytest.mark.parametrize("ad", ["TEST.PNG", "Test.png", "test.PNG"])
def test_etiketci_harf_degistirerek_test_karesini_ne_okur_ne_yazar(ortam, ad):
    _, bora, depo, _, lab = ortam
    once = _etiket_klasoru(lab)
    assert bora.post("/api/labels/test.png", json={"boxes": []}).status_code == 403   # gerçek adla zaten yasak
    assert bora.get(f"/api/labels/{ad}").status_code == 404
    assert bora.get(f"/api/image/{ad}").status_code == 404
    assert bora.post(f"/api/labels/{ad}", json={"boxes": []}).status_code == 404
    assert bora.post(f"/api/labels/{ad}", json=KUTU).status_code == 404
    assert _etiket_klasoru(lab) == once                 # içerik de dosya adı da (test.txt) değişmedi
    assert depo.sahip(ad) is None and ad not in depo.veri.get("inceleme", {})


@pytest.mark.parametrize("ad", ["KARE.PNG", "Kare.png"])
def test_etiketci_harf_degistirerek_baskasinin_etiketini_ezemez(ortam, ad):
    _, bora, depo, _, lab = ortam
    once = _etiket_klasoru(lab)
    assert bora.post("/api/labels/kare.png", json=KUTU).status_code == 403            # gerçek adla: Ayşe'nin karesi
    assert bora.post(f"/api/labels/{ad}", json={"boxes": []}).status_code == 404
    assert bora.get(f"/api/labels/{ad}").status_code == 404
    assert _etiket_klasoru(lab) == once
    assert depo.sahip(ad) is None and depo.ad(depo.sahip("kare.png")) == "Ayşe"


def test_yonetici_de_yalniz_gercek_adla_calisir(ortam):
    """Yönetici isteği de başka yazımla kabul edilmez: yoksa disk adı (A.txt) ve kayıtlar ikiye bölünür."""
    yonetici, _, _, _, lab = ortam
    once = _etiket_klasoru(lab)
    assert yonetici.get("/api/labels/Kare.png").status_code == 404
    assert yonetici.post("/api/labels/Kare.png", json=KUTU).status_code == 404
    assert _etiket_klasoru(lab) == once
    assert yonetici.get("/api/labels/kare.png").status_code == 200
    assert yonetici.post("/api/labels/kare.png", json=KUTU).status_code == 200


def test_gercek_adla_etiketci_akisi_bozulmadi(ortam):
    _, bora, depo, _, lab = ortam
    assert bora.get("/api/labels/ikinci.png").status_code == 200
    assert bora.post("/api/labels/ikinci.png", json=KUTU).status_code == 200
    assert (lab / "ikinci.txt").exists() and depo.ad(depo.sahip("ikinci.png")) == "Bora"
    assert bora.get("/api/image/ikinci.png").status_code == 200


def test_yeni_eklenen_kare_liste_onbellegi_bayatken_de_acilir(ortam):
    """Liste 3 sn önbellekte durur; yeni yüklenen kare o sürede de gerçek adıyla açılmalı, yanlış harfle açılmamalı."""
    yonetici, _, _, img, _ = ortam
    assert "yeni.png" not in goruntu_adlari()            # önbellek dolduruldu (yeni.png yok)
    Image.new("RGB", (40, 30), "blue").save(img / "yeni.png")
    assert "yeni.png" not in goruntu_adlari()            # önbellek hâlâ bayat
    assert yonetici.get("/api/labels/yeni.png").status_code == 200
    assert yonetici.get("/api/labels/YENI.PNG").status_code == 404


@pytest.mark.skipif(os.name != "nt", reason="Kısa (8.3) dosya adı yalnız Windows'ta var")
def test_windows_kisa_adiyla_da_acilmaz(ortam):
    import ctypes

    _, bora, _, img, _ = ortam
    uzun = img / "uzun_dosya_adli_kare.png"
    tampon = ctypes.create_unicode_buffer(600)
    if not ctypes.windll.kernel32.GetShortPathNameW(str(uzun), tampon, 600):
        pytest.skip("Kısa ad alınamadı")
    kisa = Path(tampon.value).name
    if kisa == uzun.name:
        pytest.skip("Bu sürücüde kısa (8.3) ad üretimi kapalı")
    assert (img / kisa).exists()                          # işletim sistemi kısa adla aynı dosyayı buluyor
    assert bora.get(f"/api/labels/{kisa}").status_code == 404
    assert bora.post(f"/api/labels/{kisa}", json=KUTU).status_code == 404
    assert bora.get(f"/api/labels/{uzun.name}").status_code == 200
