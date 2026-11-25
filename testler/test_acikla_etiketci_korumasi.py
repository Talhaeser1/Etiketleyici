"""/api/acikla etiketçiye test / tampon karelerinin etiketlerini sızdırmaz (2026-11-25).

Eskiden uç rol denetimi yapmıyordu: etiketçi havuz karesi için sorduğunda yanıtta "Sonraki karede (f03.png) aynı
yerde senin etiketinde nesne var" satırı dönüyordu; f03.png test karesiydi. Test karesinin kendisi için de
sorulabiliyordu. Yönetici için yanıt değişmedi.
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
SORGU = "x1=0.3&y1=0.3&x2=0.7&y2=0.7&cls=0&norm=1"          # o nesnenin kutusu (normalize)
GIZLI = ("f01.png", "f03.png", "g02.jpg")                   # tampon, test, test karesinin aynı köklü eşi


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    # Sıra: f01 (tampon, etiketli) · f02 (havuz: sorulan kare) · f03 (test, etiketli) · f04..f06 (havuz, etiketli)
    # g01 (havuz: sorulan kare) · g02.jpg (havuz ama etiketi g02.png test karesiyle ortak) · g02.png (test)
    for ad in ("f01.png", "f02.png", "f03.png", "f04.png", "f05.png", "f06.png", "g01.png", "g02.jpg", "g02.png"):
        Image.new("RGB", (100, 100), "red").save(img / ad)
    for kok in ("f01", "f03", "f04", "f05", "f06", "g02"):
        (lab / f"{kok}.txt").write_text(KUTU, encoding="utf-8")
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
    bora = A.app.test_client()
    bora.set_cookie("etiketci", depo.ekle("Bora", "dogrudan"))
    return A.app.test_client(), bora


def _adlar(yanit):
    return {o["ad"] for o in yanit["ornek"] + yanit["karsit"]}


def test_yonetici_komsu_kare_kanitini_gormeye_devam_eder(ortam):
    yonetici, _ = ortam
    r = yonetici.get(f"/api/acikla/f02.png?{SORGU}")
    assert r.status_code == 200
    metin = json.dumps(r.get_json(), ensure_ascii=False)
    assert "Önceki karede (f01.png)" in metin and "Sonraki karede (f03.png)" in metin
    assert "f01.png" in _adlar(r.get_json())              # tampon karesi yöneticinin örneklerinde yer alır


def test_etiketciye_test_ve_tampon_komsusunun_etiketi_sizmaz(ortam):
    _, bora = ortam
    r = bora.get(f"/api/acikla/f02.png?{SORGU}")
    assert r.status_code == 200
    yanit = r.get_json()
    metin = json.dumps(yanit, ensure_ascii=False)
    for ad in GIZLI:
        assert ad not in metin, ad
    assert not [k for k in yanit["kanit"] if "karede (" in k["metin"]]     # iki komşu da gizli: zamansal kanıt yok
    assert _adlar(yanit) and _adlar(yanit) <= {"f04.png", "f05.png", "f06.png"}


def test_etiketciye_ortak_etiketli_komsu_da_sizmaz(ortam):
    """g01'in sonraki komşusu g02.jpg havuz karesi görünür ama etiket dosyası g02.png test karesiyle ortaktır."""
    _, bora = ortam
    r = bora.get(f"/api/acikla/g01.png?{SORGU}")
    assert r.status_code == 200
    metin = json.dumps(r.get_json(), ensure_ascii=False)
    assert "g02" not in metin
    assert "Önceki karede (f06.png)" in metin               # görünür havuz komşusunun kanıtı duruyor


@pytest.mark.parametrize("ad,kod", [("f03.png", 403), ("f01.png", 403), ("g02.jpg", 403), ("g02.png", 403),
                                    ("F03.PNG", 404), ("yok.png", 404)])
def test_etiketci_gizli_ya_da_olmayan_kare_icin_soramaz(ortam, ad, kod):
    _, bora = ortam
    r = bora.get(f"/api/acikla/{ad}?{SORGU}")
    assert r.status_code == kod
    assert "kanit" not in (r.get_json(silent=True) or {})


def test_yonetici_test_karesi_icin_sorabilir_olmayan_kare_404(ortam):
    yonetici, _ = ortam
    assert yonetici.get(f"/api/acikla/f03.png?{SORGU}").status_code == 200
    assert yonetici.get(f"/api/acikla/yok.png?{SORGU}").status_code == 404
