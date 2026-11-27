"""Aktif öğrenme turnuvası komut satırı."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from al_turnuva.analiz import ozetle
from al_turnuva.veri import hazirla
from al_turnuva.yontemler import DURUM, KAYNAK, KAYIT_50, sec


KOK = Path(__file__).resolve().parent


def ayarlar(asama, veri):
    presets = {0: (1000, 1, 1, 5), 1: (None, 5, 2, 30),
               2: (20000, 5, 3, 50), 3: (None, 5, 3, 50)}
    if asama not in presets:
        raise ValueError(f'Bilinmeyen aşama: {asama}')
    if asama in (0, 1) and veri == 'coco':
        pass
    return dict(zip(('alt_havuz', 'tekrar', 'tur', 'epoch'), presets[asama]))


def yontem_adlari(value):
    return [{'coreset': 'coreset_yolo'}.get(name.strip(), name.strip()) for name in value.split(',')]


def butceler(value):
    values = [int(part.strip()) for part in str(value).split(',')]
    if not values or any(value <= 0 for value in values):
        raise ValueError('Bütçe pozitif tam sayı olmalı')
    return values


def _atomik_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def _yaml_dataset(directory, names, train, val):
    import yaml
    directory.mkdir(parents=True, exist_ok=True)
    train_list = directory / 'train.txt'
    val_list = directory / 'val.txt'
    train_list.write_text('\n'.join(train) + '\n', encoding='utf-8')
    val_list.write_text('\n'.join(val) + '\n', encoding='utf-8')
    data = directory / 'data.yaml'
    data.write_text(yaml.safe_dump({'path': str(directory), 'train': str(train_list), 'val': str(val_list), 'names': names}, allow_unicode=True), encoding='utf-8')
    return data


def _train(weights, files, dataset, output, epoch, cache, backbone=None):
    from ultralytics import YOLO
    import torch
    data = _yaml_dataset(output / 'veri', dataset['names'], files, dataset['sinav'])
    model = YOLO(str(weights))
    if backbone:
        classifier = YOLO(str(backbone))
        source = classifier.model.state_dict()
        target = model.model.state_dict()
        compatible = {key: value for key, value in source.items()
                      if key in target and target[key].shape == value.shape and 'model.23.' not in key}
        model.model.load_state_dict(compatible, strict=False)
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    start = time.monotonic()
    model.train(data=str(data), epochs=epoch, batch=-1, workers=4, amp=True,
                cache='ram' if cache else False, project=str(output.parent), name=output.name,
                exist_ok=True, verbose=False)
    elapsed = time.monotonic() - start
    checkpoint = output / 'weights' / 'best.pt'
    if not checkpoint.exists():
        raise RuntimeError(f'Eğitim checkpoint bulunamadı: {checkpoint}')
    gpu = float(torch.cuda.max_memory_allocated() / 1024**3) if torch.cuda.is_available() else 0.
    return checkpoint, elapsed, gpu


def _evaluate(checkpoint, dataset, output):
    from ultralytics import YOLO
    data = _yaml_dataset(output / 'sinav_veri', dataset['names'], dataset['havuz'][:1], dataset['sinav'])
    metrics = YOLO(str(checkpoint)).val(data=str(data), split='val', verbose=False)
    return float(metrics.box.map), float(metrics.box.map50)


def _classes(files):
    counts, boxes = {}, 0
    for file in files:
        p = Path(file)
        parts = list(p.parts)
        if 'images' not in parts:
            continue
        parts[parts.index('images')] = 'labels'
        label = Path(*parts).with_suffix('.txt')
        if not label.exists():
            continue
        for line in label.read_text(encoding='utf-8').splitlines():
            fields = line.split()
            if fields:
                cls = fields[0]
                counts[cls] = counts.get(cls, 0) + 1
                boxes += 1
    return counts, boxes


def sahte_etiketler(model, havuz, sinav, etiketli_sayisi, output, esik=.5, oran=1.):
    """Kaynak etiketlere dokunmadan geçici YOLO kopyaları hazırla."""
    if not 0 <= esik <= 1 or oran < 0:
        raise ValueError('Sahte etiket eşiği ve oranı geçersiz')
    exam = set(map(str, sinav))
    candidates = [str(x) for x in havuz if str(x) not in exam]
    limit = min(len(candidates), int(etiketli_sayisi * oran))
    image_dir = Path(output) / 'images' / 'pseudo'
    label_dir = Path(output) / 'labels' / 'pseudo'
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)
    accepted = []
    for index, file in enumerate(candidates):
        if len(accepted) >= limit:
            break
        lines = []
        for box in model.predict(file, conf=esik, verbose=False)[0].boxes:
            if float(box.conf[0]) >= esik:
                xywh = box.xywhn[0].cpu().tolist()
                lines.append(f"{int(box.cls[0])} " + ' '.join(f'{float(x):.6f}' for x in xywh))
        if not lines:
            continue
        source = Path(file)
        name = f'{index:08d}_{source.name}'
        dest = image_dir / name
        try:
            os.link(source, dest)
        except OSError:
            shutil.copy2(source, dest)
        (label_dir / Path(name).with_suffix('.txt').name).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        accepted.append(str(dest))
    return accepted


def calis(args):
    from ultralytics import YOLO
    from al_turnuva.baglam import Baglam
    import torch
    dataset = hazirla(args.veri, args.yol)
    preset = ayarlar(args.asama, args.veri)
    for name in ('alt_havuz', 'tekrar', 'tur', 'epoch'):
        value = getattr(args, name, None)
        if value is not None:
            preset[name] = value
    methods = yontem_adlari(args.yontem) if args.yontem else [x for x, status in DURUM.items() if status == 'hazir']
    if args.veri == 'coco' and args.model == 'yolo11n.pt':
        print('COCO için önceden COCO ile eğitilmiş ağırlık kullanılmaz; yolo11n.yaml seçildi.', file=sys.stderr)
        args.model = 'yolo11n.yaml'
    for method in methods:
        if method not in DURUM:
            raise ValueError(f'Bilinmeyen yöntem: {method}')
        if DURUM[method] == 'plan':
            print(f'{method}: plan, atlandı')
    methods = [m for m in methods if DURUM[m] == 'hazir']
    if not methods:
        return
    for seed in range(preset['tekrar']):
        rng = np.random.default_rng(seed)
        pool = list(dataset['havuz'])
        if preset['alt_havuz']:
            pool = sorted(rng.choice(pool, size=min(preset['alt_havuz'], len(pool)), replace=False))
        if len(pool) <= args.tohum:
            raise ValueError('Havuz başlangıç tohumundan büyük olmalı')
        initial = sorted(rng.choice(pool, size=args.tohum, replace=False))
        base = KOK / 'onbellek' / args.veri / f'seed{seed}' / 'tur0'
        base_checkpoint = base / 'best.pt'
        if not base_checkpoint.exists():
            trained, _, _ = _train(args.model, initial, dataset, base, preset['epoch'], bool(preset['alt_havuz']),
                                   'yolo11n-cls.pt' if args.veri == 'coco' and args.model == 'yolo11n.yaml' else None)
            shutil.copy2(trained, base_checkpoint)
        for method in methods:
          for budget in args.butce:
            key = f'{method}+se' if args.sahte_etiket else method
            key = f'{key}@{budget}' if len(args.butce) > 1 else key
            labelled = list(initial)
            previous = base_checkpoint
            history = []
            for turn in range(1, preset['tur'] + 1):
                result_file = KOK / 'sonuclar' / args.veri / key / f'seed{seed}' / f'tur{turn}.json'
                checkpoint = KOK / 'onbellek' / args.veri / key / f'seed{seed}' / f'tur{turn}' / 'weights' / 'best.pt'
                if result_file.exists():
                    record = json.loads(result_file.read_text(encoding='utf-8'))
                    if not checkpoint.exists():
                        raise RuntimeError(f'Sonuç var ancak checkpoint eksik: {checkpoint}')
                    labelled.extend(record['secilen'])
                    history.append(previous)
                    previous = checkpoint
                    continue
                available = [x for x in pool if x not in set(labelled)]
                if not available:
                    break
                model = YOLO(str(previous))
                context = Baglam(available, labelled, model, np.random.default_rng(seed * 10000 + turn), history, args.topla)
                start = time.monotonic()
                try:
                    selected = sec(method, context, min(budget, len(available)), sarmala=args.sarmala,
                                   komsu_pencere=args.komsu_pencere)
                except RuntimeError as exc:
                    if 'atlandı' in str(exc):
                        print(f'{method}: {exc}')
                        break
                    raise
                selection_time = time.monotonic() - start
                labelled.extend(selected)
                output = checkpoint.parent.parent
                pseudo = (sahte_etiketler(model, [x for x in pool if x not in set(labelled)], dataset['sinav'],
                                        len(labelled), output / 'veri', args.sahte_esik, args.sahte_oran)
                          if args.sahte_etiket else [])
                weights = base_checkpoint if args.ince_ayar else args.model
                backbone = 'yolo11n-cls.pt' if args.veri == 'coco' and weights == 'yolo11n.yaml' else None
                checkpoint, training_time, memory = _train(weights, labelled + pseudo, dataset, output, preset['epoch'], bool(preset['alt_havuz']), backbone)
                map_all, map50 = _evaluate(checkpoint, dataset, output)
                distribution, box_count = _classes(selected)
                _, total_boxes = _classes(labelled)
                _atomik_json(result_file, {'map50_95': map_all, 'map50': map50,
                                           'secilen': selected, 'secim_suresi_sn': selection_time,
                                           'egitim_suresi_sn': training_time, 'gpu_bellek_gb': memory,
                                           'sinif_dagilimi': distribution, 'kutu_sayisi': box_count,
                                           'kutu_butcesi': total_boxes, 'foto_butcesi': len(labelled),
                                           'sahte_foto_sayisi': len(pseudo)})
                history.append(previous)
                previous = checkpoint
                print(f'{method} seed{seed} tur{turn}: mAP50-95={map_all:.4f}')


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure') and sys.stdout.encoding.lower() != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Aktif öğrenme turnuva koşucusu')
    sub = parser.add_subparsers(dest='komut', required=True)
    sub.add_parser('liste').add_argument('--tablo', action='store_true')
    for command in ('hazirla', 'calis', 'analiz'):
        p = sub.add_parser(command)
        p.add_argument('--veri', choices=('voc', 'coco', 'yerel'), default='voc')
        if command != 'analiz':
            p.add_argument('--yol', help='yerel YOLO veri kökü')
        if command == 'calis':
            p.add_argument('--asama', type=int, choices=range(4), default=0)
            p.add_argument('--yontem', help='virgülle ayrılmış yöntemler')
            p.add_argument('--tekrar', type=int)
            p.add_argument('--tur', type=int)
            p.add_argument('--epoch', type=int)
            p.add_argument('--alt-havuz', type=int)
            p.add_argument('--tohum', type=int, default=100)
            p.add_argument('--butce', type=butceler, default=[100])
            p.add_argument('--model', default='yolo11n.pt')
            p.add_argument('--yeniden', action='store_true')
            p.add_argument('--ince-ayar', action='store_true')
            p.add_argument('--sarmala', choices=('komsu_bastir',))
            p.add_argument('--komsu-pencere', type=int, default=15)
            p.add_argument('--sahte-etiket', action='store_true')
            p.add_argument('--sahte-esik', type=float, default=.5)
            p.add_argument('--sahte-oran', type=float, default=1.)
            p.add_argument('--topla', choices=('ort', 'max', 'toplam'), default='ort')
    args = parser.parse_args(argv)
    if args.komut == 'liste':
        if args.tablo:
            print('| Sıra | Ad | Anahtar | Durum | Kaynak makale | Bildirilen kazanım |')
            print('|---:|---|---|---|---|---|')
            for number, name, key, gain, source in KAYIT_50:
                print(f'| {number} | {name} | {key} | {DURUM[key]} | {source} | {gain} |')
        else:
            for ad, status in DURUM.items():
                print(f'{ad}\t{status}\t{KAYNAK[ad]}')
    elif args.komut == 'hazirla':
        data = hazirla(args.veri, args.yol)
        print(f"Havuz: {len(data['havuz'])}, sınav: {len(data['sinav'])}")
    elif args.komut == 'calis':
        calis(args)
    else:
        print(ozetle(KOK / 'sonuclar', args.veri))


if __name__ == '__main__':
    main()
