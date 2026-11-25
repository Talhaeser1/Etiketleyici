"""Turnuva veri kümeleri; gerçek uygulama veri klasörünü kullanmaz."""
from pathlib import Path
import re


UZANTILAR = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}


def bol(havuz, sinav):
    havuz, sinav = sorted(map(str, havuz)), sorted(map(str, sinav))
    if set(havuz) & set(sinav):
        raise ValueError('Havuz ile sınav fotoğrafları çakışıyor')
    if not havuz or not sinav:
        raise ValueError('Havuz ve sınav boş olamaz')
    return havuz, sinav


def _resimler(yol):
    return sorted(str(p.resolve()) for p in Path(yol).rglob('*') if p.suffix.lower() in UZANTILAR)


def yerel_hazirla(kok):
    kok = Path(kok).resolve()
    egitim = kok / 'images' / 'train'
    sinav = kok / 'images' / 'val'
    if not sinav.exists():
        sinav = kok / 'images' / 'test'
    if not egitim.is_dir() or not sinav.is_dir():
        raise ValueError('Yerel YOLO dizininde images/train ve images/val veya images/test gerekli')
    havuz, test = bol(_resimler(egitim), _resimler(sinav))
    def sahne(path):
        stem = Path(path).stem
        match = re.match(r'^(.*?)[_-]\d+$', stem)
        return match.group(1) if match else None
    if ({sahne(x) for x in havuz} - {None}) & ({sahne(x) for x in test} - {None}):
        raise ValueError('Aynı sahne eğitim ve sınav bölümlerinde bulunuyor')
    for p in (egitim, sinav):
        etiket = kok / 'labels' / p.name
        if not etiket.is_dir():
            raise ValueError(f'Etiket klasörü eksik: {etiket}')
    yaml = kok / 'data.yaml'
    if not yaml.exists():
        yaml = kok / 'dataset.yaml'
    if not yaml.exists():
        raise ValueError('Yerel veri kümesi için data.yaml veya dataset.yaml gerekli')
    import yaml as pyyaml
    config = pyyaml.safe_load(yaml.read_text(encoding='utf-8'))
    return {'havuz': havuz, 'sinav': test, 'names': config['names'], 'kok': str(kok)}


def resmi_yapilandirma(ad, hedef):
    """Resmi YAML'yi turnuva alanına kopyalayıp indirme yolunu sabitler."""
    import ultralytics
    import yaml
    hedef = Path(hedef).resolve()
    hedef.mkdir(parents=True, exist_ok=True)
    filename = {'voc': 'VOC.yaml', 'coco': 'coco.yaml'}.get(ad)
    if filename is None:
        raise ValueError(ad)
    source = Path(ultralytics.__file__).parent / 'cfg' / 'datasets' / filename
    config = yaml.safe_load(source.read_text(encoding='utf-8'))
    config['path'] = str(hedef / ('VOC' if ad == 'voc' else 'coco'))
    local = hedef / filename
    local.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding='utf-8')
    return local


def resmi_hazirla(ad, hedef):
    """Ultralytics YAML indirmesini tetikler, resmi splitleri doğrular."""
    from ultralytics.data.utils import check_det_dataset
    config = resmi_yapilandirma(ad, hedef)
    info = check_det_dataset(str(config), autodownload=True)
    kok = Path(info['path'])
    if ad == 'voc':
        havuz = _resimler(kok / 'images' / 'train2007')
        sinav = _resimler(kok / 'images' / 'test2007')
    elif ad == 'coco':
        havuz = _resimler(kok / 'images' / 'train2017')
        sinav = _resimler(kok / 'images' / 'val2017')
    else:
        raise ValueError(ad)
    havuz, sinav = bol(havuz, sinav)
    return {'havuz': havuz, 'sinav': sinav, 'names': info['names'], 'kok': str(kok)}


def hazirla(ad, kok=None):
    return yerel_hazirla(kok) if ad == 'yerel' else resmi_hazirla(ad, kok or Path('al_turnuva') / 'veri')
