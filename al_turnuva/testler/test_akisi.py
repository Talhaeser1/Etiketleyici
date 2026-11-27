import json
from pathlib import Path

import pytest

from al_turnuva.veri import bol, yerel_hazirla, resmi_yapilandirma
from al_turnuva.analiz import ozetle
from al_turnuva.kos import ayarlar, yontem_adlari


def test_havuz_sinav_ayri_kalir():
    havuz, sinav = bol(['a', 'b'], ['c'])
    assert havuz == ['a', 'b']
    assert sinav == ['c']
    with pytest.raises(ValueError):
        bol(['a', 'b'], ['b'])


def test_yerel_yolo_dizini_bulunur(tmp_path):
    for part in ('train', 'val'):
        (tmp_path / 'images' / part).mkdir(parents=True)
        (tmp_path / 'labels' / part).mkdir(parents=True)
        (tmp_path / 'images' / part / 'a.jpg').write_bytes(b'x')
    (tmp_path / 'data.yaml').write_text('names: [object]\n', encoding='utf-8')
    data = yerel_hazirla(tmp_path)
    assert len(data['havuz']) == len(data['sinav']) == 1
    assert data['havuz'][0] != data['sinav'][0]


def test_asama_sifir_on_ayarlari():
    a = ayarlar(0, 'voc')
    assert (a['alt_havuz'], a['tekrar'], a['tur'], a['epoch']) == (1000, 1, 1, 5)


def test_analiz_yoksa_bos_rapor(tmp_path):
    p = ozetle(tmp_path / 'sonuclar', 'voc')
    assert p.exists()
    assert 'Sonuç bulunamadı' in p.read_text(encoding='utf-8')


def test_resmi_indirme_izole_hedefe_yapilandirilir(tmp_path):
    import yaml
    path = resmi_yapilandirma('voc', tmp_path)
    assert path.parent == tmp_path
    assert yaml.safe_load(path.read_text(encoding='utf-8'))['path'] == str(tmp_path / 'VOC')


def test_komut_ornegindeki_coreset_takma_adi():
    assert yontem_adlari('entropi_ort,coreset') == ['entropi_ort', 'coreset_yolo']
