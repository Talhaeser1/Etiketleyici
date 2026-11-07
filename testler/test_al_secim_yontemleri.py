"""Yeni seçiciler ve eski kuyruk dallarının sabit örnekleri; GPU yok."""
import random

import numpy as np
import pytest

from backend.servisler.video import kare_secim as S
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.aktif_ogrenme.toplu_secim import sec


def test_dks_hata_komsularini_tekrarsiz_secer():
    ad = ["a_1", "a_2", "a_3"]
    x = np.array([[1., 0.], [0., 1.], [-1., 0.]])
    ayar = {"dks_referans": {"r1": x[0], "r2": x[1]}, "dks_puan": {"r1": 3, "r2": 2}}
    secilen, neden = sec("dks", ad, x, butce=2, ayar=ayar)
    assert secilen == ["a_1", "a_2"] and len(secilen) == len(set(secilen)) == len(neden) == 2


def test_dks_hata_yoksa_referanslarla_butceyi_doldurur():
    ad = ["a", "b"]
    x = np.eye(2)
    secilen, _ = sec("dks", ad, x, butce=2,
                     ayar={"dks_referans": {"r": x[0]}, "dks_puan": {"r": 0}})
    assert secilen == ad


def test_ots_kutu_uyusmazligi_secer():
    bos = (np.empty((0, 4)), np.empty(0, dtype=int))
    kutu = (np.array([[0, 0, 10, 10]]), np.array([0]))
    ayar = {"ots_tahmin": {"a": (kutu, kutu), "b": (kutu, bos), "c": (bos, bos)}}
    secilen, neden = sec("ots", ["a", "b", "c"], butce=2, ayar=ayar)
    assert secilen == ["b", "a"] and len(secilen) == len(set(secilen)) == len(neden) == 2


def test_oss_gecis_ve_duragan_temsilci():
    ad = [f"ada_{i}" for i in range(5)]
    x = np.array([[1., 0.], [1., 0.], [0., 1.], [0., 1.], [0., 1.]])
    secilen, neden = sec("oss", ad, x, butce=2, ayar={"oss_sayim": dict(zip(ad, [1, 1, 3, 3, 3]))})
    assert secilen[0] == "ada_2" and len(secilen) == len(set(secilen)) == len(neden) == 2


@pytest.mark.parametrize("yontem,alan", [("celisen", "ogretmen_ogrenci"), ("az_sinif", "sinif_dengesi")])
def test_kisa_kuyruk_yontemi_ilgili_puani_siralar(tmp_path, yama, monkeypatch, yontem, alan):
    from backend.cekirdek import durum as st
    from backend.servisler.aktif_ogrenme import kuyruk as Q
    from backend.utils import ortak as O
    O.json_yaz(tmp_path / "ozet.json", {"kareler": {"a.jpg": {"puan": .2}, "b.jpg": {"puan": .8}}})
    monkeypatch.setattr(st, "DURUM", {"tahmin": {"tur": 1, "dizin": str(tmp_path)}, "denetim": []})
    yama("rol", lambda _: "havuz")
    yama("oncelik_baglam", lambda: {})
    yama("oncelik_agirlik", lambda: {})
    yama("hesapla", lambda kare, *_: {"oncelik": 0, "deger": {alan: kare["puan"]}}, kaynak="backend.servisler.aktif_ogrenme.oncelik")
    Q.kuyruk_kur({"secim": yontem, "tur_buyuklugu": 2})
    assert st.DURUM["kuyruk"] == ["b.jpg", "a.jpg"]


def test_tipik_yogun_noktalar():
    x = np.array([[v, 0] for v in [-1, -.2, -.1, 0, .1, .2, 1, 9, 9.8, 9.9, 10, 10.1, 10.2, 11]])
    assert set(S.kume_sec(range(14), x, np.ones(14), 2, temsilci="tipik")) == {3, 10}


def test_numpy_motor_tekrari(yama):
    yama("kume_motoru", lambda: "numpy")
    x = np.random.default_rng(4).normal(size=(40, 3))
    a = S.kume_sec(range(40), x, np.ones(40), 4)
    assert a == S.kume_sec(range(40), x, np.ones(40), 4)
    assert len(a) == 4


def test_kapsama_etiketli_bolgeyi_atlar():
    x = np.array([[0, 0], [.1, 0], [5, 0], [5.1, 0]])
    neden = {}
    assert S.kapsama_sec(range(4), x, 1, delta=.2, etiketli=[[0, 0]], neden=neden) == [2]
    assert neden[2]["deger"]["yeni"] == 2


def test_delta_ortalama_komsu():
    x = np.random.default_rng(7).normal(size=(100, 3))
    d = S.delta_sec(x)
    derece = ((_uzak := S._uzaklik(x, x)) <= d*d).sum()/len(x)-1
    assert 16 <= derece <= 24


def test_ppal_en_yuksek_u_havuzu():
    ad = [str(i) for i in range(100)]
    s, neden = sec("ppal", ad, U={n: int(n) for n in ad}, butce=5, seed=2)
    assert len(s) == 5 and all(int(n) >= 80 for n in s)
    assert len(neden) == 5
    assert s == sec("ppal", ad, U={n: int(n) for n in ad}, butce=5, seed=2)[0]


def test_dcus_el_hesabi_ve_sifir_agirlik():
    assert P.dcus_puani([.5, .5], [0, 1], {0: 1, 1: 1}) == 2
    assert P.zorluk_katsayisi(1) == pytest.approx(1.2)
    assert P.BILESENLER["zorluk_entropi"]["varsayilan"] == 0
    assert P.hesapla({"u": .5}, {}, P.varsayilan_agirliklar())["oncelik"] == P.hesapla({"u": .5, "U": 100}, {}, P.varsayilan_agirliklar())["oncelik"]


@pytest.mark.parametrize("yontem", ["aktif", "rastgele"])
def test_eski_kuyruk_anlik_goruntu(tmp_path, yama, monkeypatch, yontem):
    from backend.cekirdek import durum as st
    from backend.servisler.aktif_ogrenme import kuyruk as Q
    from backend.utils import ortak as O
    ham = {"f1.jpg": {"u": .1}, "f2.jpg": {"u": .9}, "f3.jpg": {"u": .5}, "f4.jpg": {"u": .9}}
    O.json_yaz(tmp_path / "ozet.json", {"kareler": ham})
    monkeypatch.setattr(st, "DURUM", {"tahmin": {"tur": 7, "dizin": str(tmp_path)}, "denetim": []})
    yama("rol", lambda a: "havuz")
    yama("oncelik_baglam", lambda: {})
    yama("oncelik_agirlik", lambda: {"belirsizlik": 1})
    Q.kuyruk_kur({"secim": yontem, "tur_buyuklugu": 2})
    assert st.DURUM["kuyruk"] == (["f2.jpg", "f4.jpg", "f3.jpg", "f1.jpg"] if yontem == "aktif" else ["f4.jpg", "f2.jpg", "f1.jpg", "f3.jpg"])
    assert st.DURUM["kuyruk_skor"] == ({a: h["u"] for a, h in ham.items()} if yontem == "aktif" else {})
