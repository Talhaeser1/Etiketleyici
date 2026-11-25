import numpy as np
import pytest

from al_turnuva.yontemler import YONTEMLER, DURUM, sec


class Baglam:
    def __init__(self):
        self.etiketsiz = ['a', 'b', 'c', 'd']
        self.etiketli = ['z']
        self.rng = np.random.default_rng(7)
        self._t = {
            'a': [{'xyxy': [0, 0, 100, 100], 'conf': .9, 'sinif': 0, 'olasilik': [.9, .1]}],
            'b': [{'xyxy': [0, 0, 20, 20], 'conf': .51, 'sinif': 0, 'olasilik': [.51, .49]}],
            'c': [{'xyxy': [0, 0, 5, 5], 'conf': .6, 'sinif': 1, 'olasilik': [.4, .6]}],
            'd': [],
        }
        self._f = {'a': [0., 0.], 'b': [.1, 0.], 'c': [10., 0.], 'd': [0., 10.], 'z': [0., .1]}
        self.agirliklar_gecmis = []
        self.topla = 'ort'

    def tahminler(self):
        return self._t

    def ozellik(self, tur):
        return {x: np.array(v) for x, v in self._f.items()}

    def tahmin_tta(self, donusum):
        return self._t


@pytest.mark.parametrize('ad', [ad for ad, durum in DURUM.items() if durum == 'hazir'])
def test_hazir_yontem_etiketsiz_ve_benzersiz_secer(ad):
    b = Baglam()
    sonuc = sec(ad, b, 2)
    assert len(sonuc) == len(set(sonuc)) == 2
    assert set(sonuc) <= set(b.etiketsiz)


def test_rastgele_ayni_tohumla_tekrarlanir():
    assert sec('rastgele', Baglam(), 3) == sec('rastgele', Baglam(), 3)


@pytest.mark.parametrize('ad', ['en_az_guven', 'marj', 'entropi_ort', 'entropi_toplam', 'entropi_max'])
def test_belirsizlik_en_kararsizi_ilk_secer(ad):
    assert sec(ad, Baglam(), 1) == ['b']


def test_coreset_uzak_kumeyi_secer():
    assert sec('coreset_yolo', Baglam(), 1)[0] in ('c', 'd')


def test_kucuk_nesne_kucuk_kutuyu_secer():
    assert sec('kucuk_nesne', Baglam(), 1) == ['c']


def test_plan_yontem_calismaz():
    assert any(d == 'plan' for d in DURUM.values())
    ad = next(ad for ad, d in DURUM.items() if d == 'plan')
    with pytest.raises(ValueError, match='plan'):
        sec(ad, Baglam(), 1)


def test_kayit_fonksiyonlarinin_durum_ve_kaynagi_var():
    assert all(YONTEMLER[ad].durum == DURUM[ad] and YONTEMLER[ad].kaynak for ad in DURUM)


@pytest.mark.parametrize('ad', [a for a, d in DURUM.items() if d == 'hazir'])
def test_sifir_butce_bos_liste_dondurur(ad):
    assert sec(ad, Baglam(), 0) == []


def test_bos_tespit_en_belirsiz_sayilmaz():
    assert sec('entropi_ort', Baglam(), 1) != ['d']


def test_kutu_sayisi_maliyet_az_kutulu_fotoyu_one_alir():
    b = Baglam()
    b._t['b'] *= 3
    assert sec('kutu_sayisi_maliyet', b, 1) == ['c']


def test_cevirme_tutarliligi_donusen_tahmini_kullanir():
    b = Baglam()
    def changed(transform):
        assert transform == 'cevirme'
        return {**b._t, 'a': [{'xyxy': [0, 0, 100, 100], 'conf': .9, 'sinif': 1, 'olasilik': [.1, .9]}]}
    b.tahmin_tta = changed
    assert sec('cevirme_tutarliligi', b, 1) == ['a']


def test_sahne_degisimi_ardisik_farki_secer():
    b = Baglam()
    b._f['d'] = [10.1, 0]
    assert sec('sahne_degisimi', b, 1) == ['c']


def test_dcus_zor_sinifli_adaya_oncelik_verir():
    b = Baglam()
    b.etiketsiz = ['a', 'c']
    b._t['a'][0]['olasilik'] = [.6, .4]
    b._t['a'][0]['conf'] = .6
    b._t['z'] = [{'xyxy': [0, 0, 1, 1], 'conf': .51, 'sinif': 1, 'olasilik': [.49, .51]}]
    b._f['a'] = b._f['c'] = [1., 0.]
    assert sec('dcus_ppal', b, 1) == ['c']


def test_badge_olasilik_ve_ozelligi_birlikte_kullanir():
    from al_turnuva.yontemler import _badge_vectors
    b = Baglam()
    vectors = _badge_vectors(b)
    assert not np.allclose(vectors['a'], vectors['b'])
    assert vectors['d'].shape == (4,)


def test_coreset_dino_etiketli_merkezden_uzagi_secer():
    assert sec('coreset_dino', Baglam(), 1)[0] in ('c', 'd')


@pytest.mark.parametrize('ad', ['kmeans_merkez', 'typiclust_dino'])
def test_kume_yontemi_iki_farkli_kumeden_secer(ad):
    b = Baglam()
    b._f['d'] = [10.1, 0]
    chosen = sec(ad, b, 2)
    assert len(chosen) == 2
    assert 'a' not in chosen or 'b' not in chosen


def test_probcover_yogun_kumeyi_kapsar():
    b = Baglam()
    b._f['d'] = [10.1, 0]
    assert sec('probcover_dino', b, 1)[0] in ('b', 'c')


def test_cluster_margin_uzak_ve_kararsiz_adayi_secer():
    assert sec('cluster_margin', Baglam(), 1)[0] in ('b', 'c')


def test_bilgi_yogunlugu_belirsizligi_kullanir():
    b = Baglam()
    b._f['b'] = b._f['c']
    assert sec('bilgi_yogunlugu', b, 1) == ['b']


def test_sinif_dengesi_az_gorulen_sinifi_secer():
    b = Baglam()
    b._t['z'] = b._t['a'] * 10
    assert sec('sinif_dengeli_belirsizlik', b, 1) == ['c']


def test_olcek_tutarliligi_olcek_tahminini_kullanir():
    b = Baglam()
    def changed(transform):
        assert transform == 'olcek'
        return {**b._t, 'a': [{'xyxy': [0, 0, 100, 100], 'conf': .9, 'sinif': 1, 'olasilik': [.1, .9]}]}
    b.tahmin_tta = changed
    assert sec('olcek_tutarliligi', b, 1) == ['a']


def test_komite_onceki_checkpoint_ile_anlasmazligi_kullanir():
    b = Baglam()
    b.agirliklar_gecmis = ['previous.pt']
    b.tahmin_tta = lambda t: {**b._t, 'a': [{'xyxy': [0, 0, 100, 100], 'conf': .9, 'sinif': 1, 'olasilik': [.1, .9]}]}
    assert sec('komite_checkpoint', b, 1) == ['a']


def test_tta_bald_bes_tahmin_arasi_anlasmazligi_secer():
    b = Baglam()
    def changed(_):
        return {**b._t, 'a': [{'xyxy': [0, 0, 100, 100], 'conf': .9, 'sinif': 1, 'olasilik': [.1, .9]}]}
    b.tahmin_tta = changed
    assert sec('tta_bald', b, 1) == ['a']
