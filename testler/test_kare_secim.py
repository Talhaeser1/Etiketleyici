"""GPU, Flask ve model ağırlığı gerektirmeyen seçim kabul testleri."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.servisler.video import kare_secim as S


def kutu(cls=0, score=0.8, x=0):
    return dict(cls=cls, score=score, x1=x, y1=0, x2=x + 10, y2=10)


def test_bulanik_en_dusuk_yuzde_ve_esitlik():
    assert S.bulanik_ele([0, 1, 2, 3, 4], [10, 2, 2, 30, 40], 40) == [0, 3, 4]
    assert S.bulanik_ele([0, 1], [0, 1], 0) == [0, 1]
    assert S.bulanik_ele([], [], 10) == []


def test_tekrar_at_aralik_ve_hash():
    h = np.array([[0] * 8, [255] * 8, [255] * 8, [0] * 8], dtype=np.uint8)
    assert S.tekrar_at([0, 5, 15, 30], h, 15, 6) == [0, 15, 30]
    assert S.tekrar_at([0, 15, 30], h[:3], 15, 6) == [0, 15]


def test_kmeans_her_kumeden_keskin_ve_sabit_seed():
    pytest.importorskip("sklearn")
    x = np.array([[0, 0], [0, .1], [10, 10], [10, 10.1], [20, 20], [20, 20.1]])
    a = S.kume_sec(range(6), x, [1, 9, 8, 1, 1, 7], 3, motor="sklearn")
    assert set(a) == {1, 2, 5}
    assert a == S.kume_sec(range(6), x, [1, 9, 8, 1, 1, 7], 3, motor="sklearn")
    assert len(S.kume_sec(range(6), x, [1] * 6, 3, temsilci="merkez", motor="sklearn")) == 3


def test_kmerkez_nadir_uc_noktayi_secer():
    x = np.array([[0], [.01], [.02], [.03], [100]])
    assert 4 in S.k_merkez_sec(range(5), x, 2)


def test_akilli_kopyalari_yeniden_secmez():
    x = np.array([[1, 0], [1, 0], [0, 1], [0, 1]])
    sonuc = S.akilli_sec([0, 1, 2, 3], x, [1, .9, .8, .7], 4)
    assert sonuc[0] == 0
    assert len(sonuc) == 2
    assert sonuc == S.akilli_sec([0, 1, 2, 3], x, [1, .9, .8, .7], 4)


def test_celiski_ortada_kaybolan_kutu_ve_tutarli_dizi():
    assert S.celiski_puanlari([0, 2, 4], [[kutu()], [], [kutu()]])[1] == 1
    assert np.all(S.celiski_puanlari([0, 2, 4], [[kutu()]] * 3) == 0)
    assert np.all(S.celiski_puanlari([0, 2, 4], [[kutu(score=.1)]] * 3) == 0)
    assert S.celiski_puanlari([0, 2], [[kutu(0)], [kutu(1)]])[0] == 1


def test_az_sinif_ve_alfa_sifir():
    t = [[kutu(0, .5)], [kutu(1, .5)]]
    p = S.az_sinif_puanlari(t, {0: 100, 1: 25})
    assert p.tolist() == [1, 2]
    assert S.az_sinif_puanlari(t, {0: 100, 1: 25}, alfa=0).tolist() == [1, 1]
    assert np.isfinite(S.az_sinif_puanlari(t, {0: 0, 1: 0})).all()


def test_yakinlik_test_payi_birlikte_dahil_sinir():
    # Test 100±60: 40 ve 160 dahil yasak. Seçilen 10±15: 25 dahil yasak.
    assert S.yakinlik_uygula([10, 25, 26, 40, 100, 160, 161, 200], 100,
                             pay=15, test_kareleri=[100], mevcut_kareler=[200]) == [10, 26, 161]
    assert S.yakinlik_uygula([1, 1, 2], 0) == []


@pytest.mark.parametrize("bilgi,acik", [
    ({"imgsz": 640, "egitim_genislik": 640}, True),
    ({"imgsz": 640, "egitim_genislik": 1280}, False),
    ({}, False),
])
def test_sahi_uc_durum_ve_elle_ezme(bilgi, acik):
    sonuc = S.sahi_karari(bilgi)
    assert sonuc["acik"] == acik
    assert bool(sonuc["uyari"]) == (not bilgi)
    assert S.sahi_karari(bilgi, "acik")["acik"]
    assert not S.sahi_karari(bilgi, "kapali")["acik"]


def test_keskinlik_640_eski_varsayilan_korunur():
    import cv2
    from backend.servisler.video.kare_ayikla import olc, keskinlik
    img = np.random.default_rng(42).integers(0, 255, (1080, 1920, 3), dtype=np.uint8)
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    assert olc(img, 640)[0] == keskinlik(cv2.resize(gri, None, fx=1/3, fy=1/3, interpolation=cv2.INTER_AREA))
    assert olc(img)[0] != olc(img, 640)[0]


def test_gecersiz_girdi_ve_bos_secim():
    with pytest.raises(ValueError):
        S.akilli_sec([1], [[float('nan')]], [1], 1)
    assert S.akilli_sec([], [], [], 100) == []
    assert S.k_merkez_sec([], [], 100) == []
