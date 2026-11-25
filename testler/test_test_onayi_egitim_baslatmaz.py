"""Test setini onaylamak, sorulmadan otomatik eğitim başlatmaz (2026-11-25).

Eskiden: hazır etiketli bir veri setinde (etiketli kare sayısı eşiğin üstünde) test seti penceresi onaylanınca
izleyici 2 sn içinde "tur 1, otomatik, 100 epoch" eğitimini kendiliğinden başlatıyordu. Artık koşullar onay anında
zaten sağlanıyorsa otomatik eğitim `oto_beklet = "test_onay"` ile bekler; kullanıcı "Otomatik eğitimi sürdür" der ya da
eğitimi elle başlatır. Koşullar sonradan (etiketledikçe) sağlanırsa otomatik eğitim eskisi gibi kendiliğinden başlar.
"""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.cekirdek.config import MIN_ETIKETLI  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.servisler import ayarlar as AY  # noqa: E402
from backend.servisler.aktif_ogrenme.test_seti import oto_egitim_kosulu  # noqa: E402
from backend.servisler.egitim import tur as TUR  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

KARE = max(40, MIN_ETIKETLI + 20)
ONAY = {"kaynak": "tum", "yerlesim": "son", "sayi": 0, "tampon": 0}


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    for i in range(KARE):                       # hazır etiketli veri seti: bütün kareler etiketli
        Image.new("RGB", (40, 30), "red").save(img / f"k{i:03d}.png")
        (lab / f"k{i:03d}.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab, calisma=work,
                                        classes=lab / "classes.txt",
                                        etiketci=E.Depo(work / "etiketci.json", work / "tutarlilik")))
    monkeypatch.setattr(st, "DURUM", {"turlar": [], "sonraki_tur": 1, "test": [], "tampon": [], "model_etiket": []})
    monkeypatch.setattr(st, "ROL", {"test": set(), "tampon": set()})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": [], "yol": None})
    yama("read_classes", lambda: ["nesne"])
    etiket_degisti()
    ayar = dict(AY.ayarlar_oku(), oto_egitim=True, ilk_egitim_esigi=MIN_ETIKETLI, test_tampon=0)
    yama("ayarlar_oku", lambda: dict(ayar))
    baslatilan = []
    yama("tur_baslat", lambda manuel, dis=None: (baslatilan.append(manuel) or True, "ok"))
    return A.app.test_client(), ayar, baslatilan


def _izleyici_turu():
    """İzleyicinin 2 sn'de bir yaptığı otomatik eğitim denetimi (ekran kartı boş)."""
    with st.KILIT:
        TUR.oto_tetik(lambda: None)


@pytest.mark.parametrize("istek", [ONAY, dict(ONAY, sayi=5), dict(ONAY, kaynak="etiketli", sayi=5, yerlesim="bloklu")])
def test_onay_aninda_kosul_saglaniyorsa_egitim_sorulmadan_baslamaz(ortam, istek):
    istemci, _, baslatilan = ortam
    r = istemci.post("/api/test_seti", json=istek)
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["oto_bekliyor"] is True
    assert st.DURUM["test_onay"] is True and st.DURUM["oto_beklet"] == "test_onay"
    for _ in range(3):
        _izleyici_turu()
    assert baslatilan == []                              # sorulmadan eğitim yok
    assert istemci.get("/api/durum").get_json()["oto_beklet"] == "test_onay"   # arayüz bekleme uyarısını gösterir


def test_kullanici_surdur_deyince_otomatik_egitim_baslar(ortam):
    istemci, _, baslatilan = ortam
    assert istemci.post("/api/test_seti", json=ONAY).status_code == 200
    _izleyici_turu()
    assert baslatilan == []
    assert istemci.post("/api/oto_devam", json={}).status_code == 200
    assert st.DURUM["oto_beklet"] is None
    _izleyici_turu()
    assert baslatilan == [False]                         # otomatik (manuel=False) tur, kullanıcının onayıyla


def test_kosul_sonradan_saglanirsa_otomatik_egitim_eskisi_gibi_baslar(ortam):
    """Olağan akış bozulmadı: test seti erken onaylanır, eşik etiketledikçe dolar, eğitim kendiliğinden başlar."""
    istemci, ayar, baslatilan = ortam
    ayar["ilk_egitim_esigi"] = KARE + 100                # eşik henüz dolmadı
    r = istemci.post("/api/test_seti", json=ONAY)
    assert r.get_json()["oto_bekliyor"] is False and st.DURUM.get("oto_beklet") is None
    _izleyici_turu()
    assert baslatilan == []
    ayar["ilk_egitim_esigi"] = MIN_ETIKETLI              # kullanıcı etiketledi, eşik doldu
    _izleyici_turu()
    assert baslatilan == [False]


def test_otomatik_egitim_kapaliyken_bekleme_isareti_konmaz(ortam):
    istemci, ayar, baslatilan = ortam
    ayar["oto_egitim"] = False
    r = istemci.post("/api/test_seti", json=ONAY)
    assert r.get_json()["oto_bekliyor"] is False and st.DURUM.get("oto_beklet") is None
    _izleyici_turu()
    assert baslatilan == []


def test_baska_bir_bekleme_nedeni_ezilmez(ortam):
    istemci, _, _ = ortam
    st.DURUM["oto_beklet"] = "hata"
    assert istemci.post("/api/test_seti", json=ONAY).status_code == 200
    assert st.DURUM["oto_beklet"] == "hata"


def test_oto_egitim_kosulu_izleyicinin_baktigi_kosulla_ayni(ortam):
    _, ayar, _ = ortam
    assert not oto_egitim_kosulu()                       # test seti onaylanmadı
    st.DURUM["test_onay"] = True
    assert oto_egitim_kosulu()
    ayar["ilk_egitim_esigi"] = KARE + 1
    assert not oto_egitim_kosulu()
