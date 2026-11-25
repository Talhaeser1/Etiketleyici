"""AL Laboratuvarı Atlas sayfalarının dosya, rota ve yetki denetimleri."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from backend import create_app
from backend.cekirdek import durum as st
from backend.cekirdek.yetki import ETIKETCI_UCLARI
from backend.depolama.atlas import atlas_dosyasi
from backend.servisler.ekip import etiketci as E


KOK = Path(__file__).resolve().parents[1]
ATLAS = KOK / "frontend/sayfalar/al-lab-atlas"
SLUGLAR = ("shift", "active-teacher", "ppal", "cald", "maxherding")
ORNEK_URLLER = ("/al-lab/ders/ppal", "/al-lab/makale/2", "/al-lab/makaleler", "/al-lab/ozgun")


@pytest.fixture
def sahte_atlas(tmp_path, monkeypatch):
    dizin = tmp_path / "sayfalar/al-lab-atlas"
    for goreli in ("ders/ppal.html", "makale/02.html", "makaleler.html", "ozgun.html"):
        dosya = dizin / goreli
        dosya.parent.mkdir(parents=True, exist_ok=True)
        dosya.write_text("<!doctype html><html lang='tr'><body>Atlas</body></html>", encoding="utf-8")
    monkeypatch.setitem(st.CFG, "etiketci", None)
    app = create_app()
    app.static_folder = str(tmp_path)
    return tmp_path, app


@pytest.mark.parametrize("url", ORNEK_URLLER)
def test_yonetici_atlas_sayfalarini_acar(sahte_atlas, url):
    _, app = sahte_atlas
    yanit = app.test_client().get(url)
    assert yanit.status_code == 200
    assert yanit.mimetype == "text/html"
    assert "Atlas" in yanit.get_data(as_text=True)


@pytest.mark.parametrize("url", ORNEK_URLLER)
def test_etiketci_atlasa_giremez(sahte_atlas, tmp_path, monkeypatch, url):
    _, app = sahte_atlas
    depo = E.Depo(tmp_path / "etiketci.json", tmp_path / "tutarlilik")
    monkeypatch.setitem(st.CFG, "etiketci", depo)
    anahtar = depo.ekle("Öğrenci", "dogrudan")
    istemci = app.test_client()
    istemci.set_cookie("etiketci", anahtar)
    assert istemci.get(url).status_code == 403


def test_atlas_uclari_etiketci_izin_listesinde_yok():
    for ad in ("al_lab_ders", "al_lab_makale", "al_lab_makaleler", "al_lab_ozgun"):
        assert f"sayfalar.{ad}" not in ETIKETCI_UCLARI


@pytest.mark.parametrize("url", (
    "/al-lab/ders/yok", "/al-lab/ders/..%2f..%2findex", "/al-lab/ders/ppal.html",
    "/al-lab/makale/0", "/al-lab/makale/99", "/al-lab/makale/abc",
))
def test_bilinmeyen_sayfa_404(sahte_atlas, url):
    _, app = sahte_atlas
    assert app.test_client().get(url).status_code == 404


def test_atlas_dosyasi_yalniz_var_olan_dosyalari_verir(sahte_atlas):
    kok, _ = sahte_atlas
    assert atlas_dosyasi(kok, "ders", "ppal") == "sayfalar/al-lab-atlas/ders/ppal.html"
    assert atlas_dosyasi(str(kok), "makale", 2) == "sayfalar/al-lab-atlas/makale/02.html"
    assert atlas_dosyasi(kok, "makaleler") == "sayfalar/al-lab-atlas/makaleler.html"
    assert atlas_dosyasi(kok, "ozgun") == "sayfalar/al-lab-atlas/ozgun.html"
    for ad in ("../x", "..\\x", "ppal/../ppal", "", None, "ppal.html"):
        assert atlas_dosyasi(kok, "ders", ad) is None
    for ad in (0, 99, "2", None):
        assert atlas_dosyasi(kok, "makale", ad) is None
    assert atlas_dosyasi(kok, "bilinmeyen") is None
    assert atlas_dosyasi(kok / "yok", "ders", "ppal") is None


def _gercek_istemci(monkeypatch):
    if not ATLAS.is_dir():
        pytest.skip("Üretilmiş Atlas klasörü henüz yok")
    monkeypatch.setitem(st.CFG, "etiketci", None)
    return create_app().test_client()


def test_gercek_atlas_sayfalari(monkeypatch):
    istemci = _gercek_istemci(monkeypatch)
    for url in ("/al-lab/makaleler", "/al-lab/ozgun",
                *(f"/al-lab/ders/{ad}" for ad in SLUGLAR),
                *(f"/al-lab/makale/{no}" for no in range(1, 15))):
        assert istemci.get(url).status_code == 200, url


class _Baglantilar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.yollar = []

    def handle_starttag(self, tag, attrs):
        for ad, deger in attrs:
            if ad in {"href", "src"} and deger and deger.startswith(("/al-lab", "/static/")):
                self.yollar.append(urlsplit(deger).path)


def test_gercek_atlas_baglantilari_ve_satir_ici_stil(monkeypatch):
    istemci = _gercek_istemci(monkeypatch)
    html_dosyalari = list(ATLAS.rglob("*.html"))
    assert html_dosyalari, "Atlas klasöründe HTML yok"
    for dosya in (*html_dosyalari, KOK / "frontend/sayfalar/al-lab.html"):
        icerik = dosya.read_text(encoding="utf-8")
        if dosya in html_dosyalari:
            kucuk = icerik.lower()
            assert "style=" not in kucuk, dosya
            assert "<style" not in kucuk, dosya
            assert 'href="../' not in kucuk, dosya
            assert 'src="../' not in kucuk, dosya
        ayrac = _Baglantilar()
        ayrac.feed(icerik)
        for url in ayrac.yollar:
            assert istemci.get(url).status_code == 200, f"{dosya}: {url}"
