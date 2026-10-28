"""kalibrasyon.py birim testleri (Faz 4).

Çalıştırma:
    python testler/test_kalibrasyon.py      (pytest gerekmez)
    pytest testler/test_kalibrasyon.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.servisler.aktif_ogrenme import kalibrasyon as K  # noqa: E402


def _veri(n, egim, kayma=0.0, tohum=0):
    """Gerçek doğruluk olasılığı q olan, ama q'yu 'egim' ile uçlara iten (aşırı güvenli) ve 'kayma' kadar
    sistematik iyimser bir sahte model."""
    rng = np.random.default_rng(tohum)
    z = rng.normal(0, 1.6, n)
    y = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(float)
    return 1 / (1 + np.exp(-(z * egim + kayma))), y


def test_ece_mukemmel_kalibrasyonda_sifira_yakin():
    rng = np.random.default_rng(1)
    p = rng.random(20000)
    y = (rng.random(20000) < p).astype(float)
    assert K.ece_mce(p, y)["ece"] < 0.02


def test_ece_asiri_guvende_yuksek():
    p, y = _veri(5000, 2.5)
    assert K.ece_mce(p, y)["ece"] > 0.1


def test_sicaklik_asiri_guveni_duzeltir_ve_T_birden_buyuk():
    p, y = _veri(6000, 2.5)
    pt, yt = _veri(4000, 2.5, tohum=7)
    k = K.Sicaklik().ogren(p, y)
    assert k.T > 1.5
    assert K.ece_mce(k.donustur(pt), yt)["ece"] < 0.04


def test_sicaklik_cekingen_modelde_T_birden_kucuk():
    p, y = _veri(6000, 0.5)
    assert K.Sicaklik().ogren(p, y).T < 0.8


def test_sicaklik_ve_platt_sirayi_korur():
    """Sıra korunursa AP değişmez: öğrenme eğrisi kalibrasyondan etkilenmez."""
    p, y = _veri(4000, 1.0, 1.5)
    s = np.sort(p)
    for k in (K.Sicaklik().ogren(p, y), K.Platt().ogren(p, y)):
        assert np.all(np.diff(k.donustur(s)) >= -1e-12)


def test_platt_sistematik_kaymayi_duzeltir_sicaklik_duzeltemez():
    p, y = _veri(6000, 1.0, 1.8)
    pt, yt = _veri(4000, 1.0, 1.8, tohum=3)
    e_ts = K.ece_mce(K.Sicaklik().ogren(p, y).donustur(pt), yt)["ece"]
    e_pl = K.ece_mce(K.Platt().ogren(p, y).donustur(pt), yt)["ece"]
    assert e_pl < 0.04 < e_ts


def test_platt_uc_guvenlerde_iraksamaz():
    p = np.r_[np.full(500, 0.999999), np.full(500, 1e-6)]
    y = np.r_[np.ones(250), np.zeros(250), np.zeros(500)]
    k = K.Platt().ogren(p, y)
    assert np.isfinite(k.a) and np.isfinite(k.b) and 0 < k.a < 100


def test_izotonik_az_veride_sicakliga_duser():
    p, y = _veri(80, 2.5)
    assert K.SinifKalibratoru("izotonik").ogren(p, y, np.zeros(80)).genel.ad == "sicaklik"


def test_otomatik_sinif_basina_dogru_yontemi_secer():
    p0, y0 = _veri(3000, 2.5, 0.0, tohum=1)       # yalnızca aşırı güvenli: sıcaklık yeter
    p1, y1 = _veri(3000, 1.0, 1.8, tohum=2)       # sistematik iyimser: Platt gerekir
    sk = K.SinifKalibratoru().ogren(np.r_[p0, p1], np.r_[y0, y1], np.r_[np.zeros(3000), np.ones(3000)])
    assert sk.secim["0"] == "sicaklik" and sk.secim["1"] == "platt"


def test_az_ornekli_sinif_genel_kalibratoru_kullanir():
    p, y = _veri(3000, 2.5)
    sinif = np.r_[np.zeros(2990), np.ones(10)]          # sınıf 1'de yalnızca 10 örnek
    sk = K.SinifKalibratoru("sicaklik").ogren(p, y, sinif)
    assert "1" not in sk.sinif and "0" in sk.sinif
    np.testing.assert_allclose(sk.donustur(p[-10:], sinif[-10:]), sk.genel.donustur(p[-10:]))


def test_json_gidis_donus_ayni_sonucu_verir():
    p, y = _veri(4000, 2.0)
    sinif = np.r_[np.zeros(2000), np.ones(2000)]
    for yontem in ("otomatik", "sicaklik", "platt", "izotonik"):
        sk = K.SinifKalibratoru(yontem).ogren(p, y, sinif)
        sk2 = K.SinifKalibratoru.sozlukten(sk.sozluk())
        if yontem != "izotonik":      # izotonik JSON'da 64 noktaya seyreltilir, birebir aynı olmaz
            np.testing.assert_allclose(sk.donustur(p[:100], sinif[:100]), sk2.donustur(p[:100], sinif[:100]), atol=1e-5)
        else:
            assert np.abs(sk.donustur(p, sinif) - sk2.donustur(p, sinif)).mean() < 0.02


def test_kapali_ya_da_bos_kalibrator_degistirmez():
    p = np.array([0.1, 0.5, 0.9])
    np.testing.assert_allclose(K.SinifKalibratoru("kimlik").donustur(p, np.zeros(3)), p)
    np.testing.assert_allclose(K.SinifKalibratoru.sozlukten(None).donustur(p, np.zeros(3)), p)


def test_tek_turlu_etiket_ogrenmeyi_atlar():
    """Hepsi doğru ya da hepsi yanlışsa kalibrasyon öğrenilemez; dönüşüm kimlik kalmalı."""
    p = np.random.default_rng(0).random(500)
    sk = K.SinifKalibratoru().ogren(p, np.ones(500), np.zeros(500))
    np.testing.assert_allclose(sk.donustur(p, np.zeros(500)), p)


def test_guvenilirlik_kutulari_toplami():
    p, y = _veri(1000, 2.0)
    b = K.guvenilirlik(p, y)
    assert len(b) == K.KUTU_SAYISI and sum(x["n"] for x in b) == 1000


if __name__ == "__main__":
    testler = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    hata = 0
    for t in testler:
        try:
            t()
            print("  ✓", t.__name__)
        except Exception as e:  # noqa: BLE001
            hata += 1
            print("  ✗", t.__name__, "->", repr(e))
    print(f"{len(testler) - hata}/{len(testler)} test geçti")
    sys.exit(1 if hata else 0)
