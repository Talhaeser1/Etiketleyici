import json
from pathlib import Path

import numpy as np
import pytest

from al_turnuva.analiz import ozetle
from al_turnuva.kos import ayarlar, butceler, main, sahte_etiketler
from al_turnuva.veri import yerel_hazirla
from al_turnuva.yontemler import sec
from test_yontemler import Baglam


def test_asama_birden_sonra_bes_esli_seed():
    assert [ayarlar(i, 'voc')['tekrar'] for i in range(4)] == [1, 5, 5, 5]


def test_butce_dizisi_dogrulanir():
    assert butceler('50,100,200') == [50, 100, 200]
    with pytest.raises(ValueError):
        butceler('50,0')


def test_yerel_sahneler_bolumler_arasi_sizmaz(tmp_path):
    for part in ('train', 'val'):
        (tmp_path / 'images' / part).mkdir(parents=True)
        (tmp_path / 'labels' / part).mkdir(parents=True)
    for part, name in [('train', 'videoA_001.jpg'), ('val', 'videoA_002.jpg')]:
        (tmp_path / 'images' / part / name).write_bytes(b'x')
    (tmp_path / 'data.yaml').write_text('names: [object]\n', encoding='utf-8')
    with pytest.raises(ValueError, match='sahne'):
        yerel_hazirla(tmp_path)


def test_maxherding_kapsami_artiran_uzak_adayi_secer():
    b = Baglam()
    assert sec('maxherding', b, 1) in (['c'], ['d'])


def test_komsu_bastir_yakin_kareleri_birlikte_secmez():
    b = Baglam()
    b.etiketsiz = ['vid_001.jpg', 'vid_002.jpg', 'vid_100.jpg']
    b._t = {x: [{'xyxy': [0, 0, 1, 1], 'conf': .5, 'sinif': 0,
                 'olasilik': [.5, .5]}] for x in b.etiketsiz}
    assert set(sec('entropi_ort', b, 2, sarmala='komsu_bastir')) == {
        'vid_001.jpg', 'vid_100.jpg'}


def test_analiz_kutu_ekseni_ve_wilcoxon_raporlar(tmp_path):
    for method, scores in [('rastgele', [.2, .3]), ('marj', [.4, .5])]:
        for seed, score in enumerate(scores):
            path = tmp_path / 'voc' / method / f'seed{seed}' / 'tur1.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'map50_95': score, 'secilen': ['a'],
                                        'kutu_sayisi': 3, 'kutu_butcesi': 3}), encoding='utf-8')
    report = ozetle(tmp_path, 'voc').read_text(encoding='utf-8')
    assert 'Wilcoxon' in report
    assert 'AUBC' in report
    assert 'Kutu' in report


def test_liste_tablo_elli_satir(capsys):
    main(['liste', '--tablo'])
    rows = [line for line in capsys.readouterr().out.splitlines() if line.startswith('|')]
    assert len(rows) == 52


def test_sahte_etiket_yalniz_havuzdan_gecici_kopyaya_yazar(tmp_path):
    class Box:
        conf = [.8]
        cls = [1]
        xywhn = [type('Vector', (), {'cpu': lambda self: self, 'tolist': lambda self: [.5, .5, .2, .2]})()]
    class Model:
        def predict(self, *_args, **_kwargs):
            return [type('Result', (), {'boxes': [Box()]})()]
    pool = []
    for name in ('pool.jpg', 'exam.jpg'):
        path = tmp_path / name
        path.write_bytes(b'image')
        pool.append(str(path))
    result = sahte_etiketler(Model(), pool[:1], pool[1:], 1, tmp_path / 'temp', .5, 1.)
    assert len(result) == 1
    assert (tmp_path / 'temp' / 'labels' / 'pseudo' / '00000000_pool.txt').exists()
    assert not list((tmp_path / 'temp' / 'labels' / 'pseudo').glob('*exam*'))


def test_shift_iki_videodan_birer_kare_secer(tmp_path):
    from PIL import Image
    b = Baglam()
    files = []
    for video, level in [('a', 20), ('b', 230)]:
        for frame in (1, 2):
            path = tmp_path / f'{video}_{frame:03d}.jpg'
            Image.new('RGB', (20, 20), level).save(path)
            files.append(str(path))
    b.etiketsiz = files
    b._f = {file: [float(i), 1.] for i, file in enumerate(files)}
    assert {Path(x).stem[0] for x in sec('shift', b, 2)} == {'a', 'b'}


def test_shift_dino_yoksa_yolo_ozelligine_doner():
    b = Baglam()
    def ozellik(tur):
        if tur == 'dinov2':
            raise RuntimeError('DINOv2 yok')
        return {x: np.asarray(v) for x, v in b._f.items()}
    b.ozellik = ozellik
    assert len(sec('shift', b, 2)) == 2


def test_compas_tta_anlasmazligini_kullanir():
    b = Baglam()
    b.etiketsiz = ['a', 'b']
    stable = {'xyxy': [0, 0, 1, 1], 'conf': .9, 'sinif': 0, 'olasilik': [.9, .1]}
    b._t = {'a': [stable], 'b': [stable]}
    b.tahmin_tta = lambda transform: {'a': [stable], 'b': []}
    assert sec('compas', b, 1) == ['b']
    assert b.sahte_adaylar['a'] == [stable]


def test_ebal_ayni_sinifin_benzer_kutusunu_iki_kez_saymaz():
    b = Baglam()
    b.etiketsiz = ['a', 'b']
    b.etiketli = []
    uncertain = {'xyxy': [0, 0, 10, 10], 'conf': .5, 'sinif': 0, 'olasilik': [.5, .5]}
    other_class = {**uncertain, 'sinif': 1}
    b._t = {'a': [uncertain, uncertain], 'b': [uncertain, other_class]}
    b._f = {'a': [1., 0.], 'b': [1., 0.]}
    assert sec('ebal', b, 1) == ['b']


def test_pal_tp_fp_egitiminden_siniflayici_kurup_secer(tmp_path):
    from PIL import Image
    b = Baglam()
    labelled = tmp_path / 'images' / 'train' / 'labelled.jpg'
    labelled.parent.mkdir(parents=True)
    Image.new('RGB', (100, 100)).save(labelled)
    label = tmp_path / 'labels' / 'train' / 'labelled.txt'
    label.parent.mkdir(parents=True)
    label.write_text('0 0.25 0.25 0.2 0.2\n', encoding='utf-8')
    b.etiketli = [str(labelled)]
    b.etiketsiz = ['a', 'b']
    def box(conf, xy):
        return {'xyxy': xy, 'conf': conf, 'sinif': 0, 'olasilik': [conf, 1-conf]}
    b._t = {str(labelled): [box(.9, [15, 15, 35, 35]), box(.1, [70, 70, 90, 90])],
            'a': [box(.5, [15, 15, 35, 35])], 'b': [box(.99, [15, 15, 35, 35])]}
    assert sec('pal', b, 1) == ['a']


def test_analiz_her_butceyi_es_butceli_rastgeleyle_karsilastirir(tmp_path):
    for name, score in [('rastgele@50', .2), ('marj@50', .4),
                        ('rastgele@100', .8), ('marj@100', .9)]:
        path = tmp_path / 'voc' / name / 'seed0' / 'tur1.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'map50_95': score, 'foto_butcesi': 100,
                                    'kutu_butcesi': 300}), encoding='utf-8')
    report = ozetle(tmp_path, 'voc').read_text(encoding='utf-8')
    row = next(line for line in report.splitlines() if '| marj@50 |' in line)
    assert '| 0.2000 |' in row
