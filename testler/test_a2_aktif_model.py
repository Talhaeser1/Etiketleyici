"""A2: seçilen ağırlık, öneri kaynağı ve model ekleme sözleşmeleri; yalnız tmp_path."""
import io
import json
import os
from pathlib import Path

import pytest
import app as A
from backend.cekirdek import durum as st
from backend.servisler.model import aktif as AKTIF
from backend.servisler.aktif_ogrenme import model_etiket as ME
from backend.servisler.egitim import tur as TUR
from backend.utils import ortak as O
from test_kare_secim_api import ortam as is_ortami


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    for ad in ('calisma', 'images', 'labels', 'weights'):
        (tmp_path / ad).mkdir()
    monkeypatch.setattr(st, 'CFG', dict(st.CFG, calisma=tmp_path / 'calisma',
                                      images=tmp_path / 'images', labels=tmp_path / 'labels',
                                      classes=tmp_path / 'classes.txt', configured=True))
    monkeypatch.setattr(st, 'DURUM', {})
    monkeypatch.setattr(AKTIF, 'AGIRLIK_KLASORU', tmp_path / 'weights')
    monkeypatch.setattr(AKTIF, 'BASE', tmp_path / 'bos')
    yama('read_classes', lambda: ['insan'])
    yama('sinif_adlari', lambda *a: ['insan'], kaynak='backend.servisler.model.model_kutuphane')
    yama('gpu_mesgul', lambda: None, kaynak='backend.api.egitim_pipeline')
    return A.app.test_client(), tmp_path


@pytest.mark.parametrize('yukleme', [False, True])
@pytest.mark.parametrize('tam', [False, True])
def test_model_ekle_meta_ve_secilebilirlik(ortam, yukleme, tam):
    c, root = ortam
    yol = root / 'benim.pt'
    yol.write_bytes(b'kutuphane model')
    veri = dict(tam_kare=str(int(tam)), imgsz='960', genislik='1280')
    if yukleme:
        r = c.post('/api/modeller/ekle', data={**veri, 'dosya': (io.BytesIO(yol.read_bytes()), 'benim.pt')})
    else:
        r = c.post('/api/modeller/ekle', json={**veri, 'yol': str(yol)})
    assert r.status_code == 200, r.json
    kimlik = r.json['model']['kimlik']
    meta = O.json_oku(root / 'calisma/modeller' / kimlik / 'meta.json')
    assert (meta['tam_kare'], meta['imgsz'], meta['genislik']) == (tam, 960, 1280)
    assert c.post('/api/model/aktif', json={'anahtar': 'kutuphane:' + kimlik}).json['aktif']['kimlik'] == kimlik
    assert not list((root / 'calisma').glob('tmp*.pt'))


@pytest.mark.parametrize('kaynak', ['hazir', 'kutuphane', 'tur'])
def test_oneri_ve_yeni_tur_secili_agirligi_kullanir(ortam, yama, kaynak):
    c, root = ortam
    p = root / 'secili.pt'; p.write_bytes(b'secili')
    model = dict(kaynak=kaynak, kimlik='1', yol=str(p), ad='Seçilen', tam_kare=True, imgsz=960, genislik=1280)
    yama('oku', lambda *a: (model, None), kaynak='backend.servisler.model.aktif')
    yama('acik_secim', lambda: model, kaynak='backend.servisler.model.aktif')
    yama('egitim_kayitlari', lambda *a: pytest.fail('Seçim varken eski model aranmamalı'))
    b = TUR.egitim_baslangici({'parca': 640}, ['insan'])
    assert b['agirlik'] == str(p)
    alinan = []
    yama('tur_baslat', lambda manuel, dis=None: (alinan.append(dis) or True, 'ok'))
    r = c.post('/api/mevcut_model_oneri', json={})
    assert r.status_code == 200, r.json
    assert alinan[0]['agirlik'] == str(p) and alinan[0]['imgsz'] == 960


def test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi(ortam, yama):
    _, root = ortam
    p = root / 'a.pt'; p.write_bytes(b'a')
    q = root / 'b.pt'; q.write_bytes(b'b')
    model = dict(yol=str(p))
    yama('oku', lambda: (model, None), kaynak='backend.servisler.model.aktif')
    st.DURUM['tahmin'] = dict(tur=1, dizin=str(root), model=dict(ad='Eski', kimlik='tur:1', sha=O.dosya_ozeti(p)))
    assert not ME.tahmin_model_durumu()['eski']
    model['yol'] = str(q)
    assert ME.tahmin_model_durumu() == dict(model=st.DURUM['tahmin']['model'], eski=True)
    assert not ME.tahmin_aktif_modele_ait()
    q.write_bytes(b'a')
    # O.dosya_ozeti önbelleği yol + boyut + değişme zamanına bakar. Aynı boyutta art arda iki yazma Windows'ta çoğu
    # kez aynı değişme zamanını alır (2000 denemede 1913) ve eski özet döner: test 40 koşunun 22'sinde düşüyordu.
    # Gerçekte değiştirilen bir model dosyası daha geç bir zaman taşır; test bunu açıkça kurar.
    s = os.stat(q)
    os.utime(q, ns=(s.st_atime_ns, s.st_mtime_ns + 1_000_000_000))
    assert ME.tahmin_aktif_modele_ait()


def test_tur_sonucu_oneri_modelini_kalici_kaydeder(ortam, yama):
    _, root = ortam
    p = root / 'model.pt'; p.write_bytes(b'tahmin modeli')
    (root / 'calisma/turlar/tur_001/tahmin').mkdir(parents=True)
    st.DURUM['turlar'] = [dict(tur=1, dis={'ad': 'Benim modelim'})]
    for ad in ('_aktif_modeli_ilerlet', 'kuyruk_kur', 'durum_yaz'):
        yama(ad, lambda *a: None)
    yama('m_etiketlerini_yenile', lambda: 0)
    TUR.tur_sonucunu_isle(1, dict(durum='tamam', agirlik=str(p)))
    model = st.DURUM['tahmin']['model']
    assert model == dict(kimlik='tur:1', ad='Benim modelim', sha=O.dosya_ozeti(p))
    assert O.json_oku(root / 'calisma/turlar/tur_001/tahmin/model.json') == model


def test_eski_kayit_kaynagi_bilinmiyorsa_uyarir(ortam):
    _, root = ortam
    st.DURUM['tahmin'] = dict(tur=2, dizin=str(root))
    assert ME.tahmin_model_durumu()['eski']


def test_sahi_aktif_modeli_istek_aninda_cozer(ortam, yama, monkeypatch):
    c, root = ortam
    from backend.api import sahi
    p = root / 'resim.jpg'; p.write_bytes(b'resim')
    yama('agirlik', lambda: {'yol': 'yeni.pt'}, kaynak='backend.servisler.model.aktif')
    monkeypatch.setattr(st, 'SAHI_IS', dict(st.SAHI_IS, calisiyor=False))
    alinan = []
    class Thread:
        def __init__(self, **kw): alinan.append(kw)
        def start(self): pass
    monkeypatch.setattr(sahi.threading, 'Thread', Thread)
    r = c.post('/api/sahi_tahmin', json=dict(aktif_model=True, model='eski.pt', goruntu=str(p)))
    assert r.status_code == 202, r.json
    assert alinan[0]['args'][0] == 'yeni.pt'


@pytest.mark.parametrize('yontem', ['akilli', 'celisen', 'az_sinif', 'bulanik', 'tekrar'])
def test_kare_secimi_isine_aktif_model_gecer(is_ortami, yama, yontem):
    c, root = is_ortami
    p = root / 'secili.pt'; p.write_bytes(b'model')
    model = dict(kaynak='hazir', yol=str(p), ad='Seçilen', imgsz=960, tam_kare=True)
    yama('agirlik', lambda: model, kaynak='backend.servisler.model.aktif')
    r = c.post('/api/video/video01/kare_secim/baslat', json=dict(yontem=yontem))
    assert r.status_code == 202, r.json
    job = O.json_oku(root / 'calisma/video_etiket/isler' / r.json['id'] / 'is.json')
    assert job['model'] == model


def test_video_etiketleme_isine_aktif_model_gecer(is_ortami, yama):
    c, root = is_ortami
    p = root / 'secili.pt'; p.write_bytes(b'model')
    model = dict(kaynak='hazir', yol=str(p), ad='Seçilen', imgsz=960, tam_kare=True, sinif_adlari=['insan', 'tasit'])
    yama('agirlik', lambda: model, kaynak='backend.servisler.model.aktif')
    r = c.post('/api/video_etiket/baslat', json=dict(vid='video01', mod='video'))
    assert r.status_code == 200, r.json
    job = O.json_oku(root / 'calisma/video_etiket/isler' / r.json['id'] / 'is.json')
    assert job['agirlik'] == str(p)


def test_uyari_ve_ortak_rozet_sozlesmesi():
    root = Path(__file__).resolve().parents[1]
    html = (root / 'frontend/index.html').read_text(encoding='utf-8')
    js = (root / 'frontend/model-secici.js').read_text(encoding='utf-8')
    api = (root / 'backend/api/etiketleme.py').read_text(encoding='utf-8')
    assert '"oneri_model": tahmin_model_durumu()' in api
    assert 'Öneriler eski modelden (' in html and 'id="oneriModelYenile"' in html
    assert "await api('/api/mevcut_model_oneri', {})" in html
    for id_ in ('panel-etiketleme', 'panel-video', 'kareSecimPanel', 'panel-sahi', 'panel-model', 'panel-egitim'):
        assert id_ in js
    assert '⚠ sınıfların uymuyor' in js and 'model-rozet' in js
    assert "fetch('/api/modeller/ekle'" in html and 'await window.AktifModel.yukle({ zorla: true })' in html


def test_model_secici_gruplari_ve_sade_uyari():
    js = (Path(__file__).resolve().parents[1] / 'frontend/model-secici.js').read_text(encoding='utf-8')
    assert 'Senin eğittiğin modeller' in js
    assert 'Hazır modeller (genel nesneler, COCO)' in js
    assert 'Bu model senin sınıflarını tanımıyor' in js
    assert 'Bazı sınıflar eşleşmiyor' in js
    assert 'Kendi modelimi seç' in js


def test_kismi_uyumda_eksik_proje_sinifi_bildirilir(ortam, yama):
    _, root = ortam
    yama('read_classes', lambda: ['insan', 'tasit'])
    yama('sinif_adlari', lambda *a: ['insan'], kaynak='backend.servisler.model.model_kutuphane')
    (root / 'weights' / 'test.pt').write_bytes(b'model')
    m = next(m for m in AKTIF.secenekler() if m['kaynak'] == 'hazir')
    assert m['sinif_uyumu']['uyumlu']
    assert m['sinif_uyumu']['eksik'] == ['tasit']


def test_is_surerken_yeni_secim_korunur(ortam, yama):
    secim = dict(kaynak='hazir', kimlik='yeni.pt')
    yama('acik_secim', lambda: secim, kaynak='backend.servisler.model.aktif')
    yama('sec', lambda *a: pytest.fail('Yeni seçim ezilmemeli'), kaynak='backend.servisler.model.aktif')
    TUR._aktif_modeli_ilerlet(1, {'aktif_secim': dict(kaynak='hazir', kimlik='eski.pt')})
