"""/api/acikla etiketçiye göremeyeceği karelerin etiketlerini sızdırmaz (2026-11-25).

Eskiden uç rol denetimi yapmıyordu: etiketçi havuz karesi için sorduğunda yanıtta "Sonraki karede (f03.png) aynı
yerde senin etiketinde nesne var" satırı dönüyordu; f03.png test karesiydi. Test karesinin kendisi için de
sorulabiliyor, benzer örneklere ve boyut istatistiğine tampon karelerinin, başka etiketçinin karelerinin kutuları
giriyordu. Artık etiketçinin yanıtı yalnız kendi görebildiği karelerden hesaplanır. Yönetici için yanıt değişmedi.
"""
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

KUTU = "0 0.500000 0.500000 0.400000 0.400000\n"            # bütün etiketli karelerde aynı yerde aynı nesne
IKI_KUTU = KUTU + "0 0.200000 0.200000 0.100000 0.100000\n"
BUYUK = "0 0.500000 0.500000 0.900000 0.900000\n"           # gizli karelerdeki kutu: boyutu ötekilerden ayırt edilir
SORGU = "x1=0.3&y1=0.3&x2=0.7&y2=0.7&cls=0&norm=1"          # ortadaki nesnenin kutusu (normalize)
# tampon, test, başka etiketçinin karesi, sahipsiz etiketli kare, test karesinin aynı köklü eşi
GIZLI = ("f01.png", "f03.png", "f07.png", "f08.png", "g02.jpg")


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    # f01 tampon (etiketli) · f02 havuz, etiketsiz (sorulan kare) · f03 test (etiketli) · f04..f06 Bora'nın etiketleri
    # f07 Ayşe'nin etiketi · f08 sahipsiz etiketli (hazır veri seti etiketi) · g01 havuz, etiketsiz
    # g02.jpg havuz ama etiketi g02.png test karesiyle ortak · g02.png test
    for ad in ("f01.png", "f02.png", "f03.png", "f04.png", "f05.png", "f06.png", "f07.png", "f08.png",
               "g01.png", "g02.jpg", "g02.png"):
        Image.new("RGB", (100, 100), "red").save(img / ad)
    for kok in ("f04", "f05", "f06"):
        (lab / f"{kok}.txt").write_text(IKI_KUTU, encoding="utf-8")
    for kok in ("f01", "f03", "f07", "f08", "g02"):
        (lab / f"{kok}.txt").write_text(BUYUK, encoding="utf-8")
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    test, tampon = ["f03.png", "g02.png"], ["f01.png"]
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": test,
                                      "tampon": tampon, "tahmin": None})
    monkeypatch.setattr(st, "ROL", {"test": set(test), "tampon": set(tampon)})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": [], "yol": None})
    monkeypatch.setattr(st, "_BOYUT", {"zaman": 0.0, "dizin": {}})
    yama("read_classes", lambda: ["nesne", "diger"])
    etiket_degisti()
    bora_anahtar, ayse_anahtar = depo.ekle("Bora", "dogrudan"), depo.ekle("Ayşe", "dogrudan")
    for ad in ("f04.png", "f05.png", "f06.png"):
        depo.sahip_yaz(ad, bora_anahtar)
    depo.sahip_yaz("f07.png", ayse_anahtar)
    bora = A.app.test_client()
    bora.set_cookie("etiketci", bora_anahtar)
    return A.app.test_client(), bora, lab


def _adlar(yanit):
    return {o["ad"] for o in yanit["ornek"] + yanit["karsit"]}


def test_yonetici_yaniti_butun_kareleri_kullanmaya_devam_eder(ortam):
    yonetici, _, _ = ortam
    r = yonetici.get(f"/api/acikla/f02.png?{SORGU}")
    assert r.status_code == 200
    yanit = r.get_json()
    metin = json.dumps(yanit, ensure_ascii=False)
    assert "Önceki karede (f01.png)" in metin and "Sonraki karede (f03.png)" in metin
    assert yanit["ayrinti"]["boyut"]["sinif"]["0"]["n"] == 10   # 6 (Bora) + tampon + Ayşe + sahipsiz + ortak eş; test hariç


def test_etiketciye_gizli_komsunun_etiketi_sizmaz(ortam):
    _, bora, _ = ortam
    r = bora.get(f"/api/acikla/f02.png?{SORGU}")
    assert r.status_code == 200
    yanit = r.get_json()
    metin = json.dumps(yanit, ensure_ascii=False)
    for ad in GIZLI:
        assert ad not in metin, ad
    assert not [k for k in yanit["kanit"] if "karede (" in k["metin"]]     # iki komşu da gizli: zamansal kanıt yok
    assert _adlar(yanit) == {"f04.png", "f05.png", "f06.png"}             # örnekler yalnız kendi etiketlerinden


def test_etiketcinin_boyut_istatistigi_yalniz_kendi_gorebildigi_kutulardan(ortam):
    """Yüzdelikler gizli karelerin kutularını içerirse tek tek kutu boyutu geri çıkarılabiliyordu."""
    _, bora, lab = ortam
    ilk = bora.get(f"/api/acikla/f02.png?{SORGU}").get_json()
    assert ilk["ayrinti"]["boyut"]["sinif"]["0"]["n"] == 6                # yalnız f04..f06 (ikişer kutu)
    for kok in ("f01", "f03", "f07", "f08", "g02"):                       # gizli karelerin etiketleri değişiyor
        (lab / f"{kok}.txt").write_text(KUTU + KUTU.replace("0.4", "0.05") + "1 0.5 0.5 0.3 0.3\n", encoding="utf-8")
    etiket_degisti()
    st._BOYUT["zaman"] = 0.0
    sonra = bora.get(f"/api/acikla/f02.png?{SORGU}").get_json()
    assert sonra == ilk                                                    # etiketçinin yanıtında hiçbir fark yok


def test_etiketci_kendi_karelerinin_komsu_kanitini_gorur(ortam):
    _, bora, _ = ortam
    metin = json.dumps(bora.get(f"/api/acikla/f05.png?{SORGU}").get_json(), ensure_ascii=False)
    assert "Önceki karede (f04.png)" in metin and "Sonraki karede (f06.png)" in metin


def test_etiketciye_ortak_etiketli_komsu_da_sizmaz(ortam):
    """g01'in komşuları: f08 (sahipsiz etiketli) ve g02.jpg (havuz ama etiketi g02.png test karesiyle ortak)."""
    _, bora, _ = ortam
    r = bora.get(f"/api/acikla/g01.png?{SORGU}")
    assert r.status_code == 200
    metin = json.dumps(r.get_json(), ensure_ascii=False)
    assert "g02" not in metin and "f08" not in metin and "karede (" not in metin


@pytest.mark.parametrize("ad,kod", [("f03.png", 403), ("f01.png", 403), ("g02.jpg", 403), ("g02.png", 403),
                                    ("F03.PNG", 404), ("yok.png", 404)])
def test_etiketci_gizli_ya_da_olmayan_kare_icin_soramaz(ortam, ad, kod):
    _, bora, _ = ortam
    r = bora.get(f"/api/acikla/{ad}?{SORGU}")
    assert r.status_code == kod
    assert "kanit" not in (r.get_json(silent=True) or {})


def test_yonetici_test_karesi_icin_sorabilir_olmayan_kare_404(ortam):
    yonetici, _, _ = ortam
    assert yonetici.get(f"/api/acikla/f03.png?{SORGU}").status_code == 200
    assert yonetici.get(f"/api/acikla/yok.png?{SORGU}").status_code == 404
