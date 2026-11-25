"""Tur sonuçlarından eşli karşılaştırma ve çoklu test düzeltmesi."""
import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def _bootstrap(farklar, tohum=42, tekrar=10000):
    rng = np.random.default_rng(tohum)
    d = np.asarray(farklar, dtype=float)
    means = rng.choice(d, size=(tekrar, len(d)), replace=True).mean(axis=1)
    ga = np.quantile(means, [.025, .975])
    p = min(1., 2 * min(np.mean(means <= 0), np.mean(means >= 0)))
    return float(ga[0]), float(ga[1]), float(p)


def _holm(pvalues):
    order = sorted(pvalues, key=pvalues.get)
    adjusted, running = {}, 0.
    for i, name in enumerate(order):
        running = max(running, min(1., pvalues[name] * (len(order)-i)))
        adjusted[name] = running
    return adjusted


def ozetle(kok, veri):
    kok = Path(kok)
    root = kok / veri
    records = []
    for file in root.glob('*/seed*/tur*.json'):
        record = json.loads(file.read_text(encoding='utf-8'))
        records.append((file.parent.parent.name, file.parent.name, int(file.stem[3:]), record))
    out = root / 'ozet.md'
    out.parent.mkdir(parents=True, exist_ok=True)
    if not records:
        out.write_text('# Turnuva özeti\n\nSonuç bulunamadı.\n', encoding='utf-8')
        return out
    methods = {}
    for method, seed, turn, record in records:
        methods.setdefault(method, {})[(seed, turn)] = record
    pvalues, rows = {}, []
    for name, values in methods.items():
        suffix = name[name.index('@'):] if '@' in name else ''
        pseudo = '+se' if '+se' in name else ''
        baseline_name = f'rastgele{pseudo}{suffix}'
        baseline = methods.get(baseline_name, {})
        common = sorted(set(values) & set(baseline)) if name != baseline_name else []
        diff = [float(values[key]['map50_95']) - float(baseline[key]['map50_95']) for key in common]
        low, high, _ = _bootstrap(diff) if diff else (float('nan'), float('nan'), float('nan'))
        p = float(wilcoxon(diff).pvalue) if diff and any(abs(x) > 1e-12 for x in diff) else 1.
        if diff:
            pvalues[name] = p
        avg = float(np.mean([float(v['map50_95']) for v in values.values()]))
        photos = float(np.mean([v.get('foto_butcesi', len(v.get('secilen', []))) for v in values.values()]))
        boxes = float(np.mean([v.get('kutu_butcesi', v.get('kutu_sayisi', 0)) for v in values.values()]))
        def area(axis):
            curves = {}
            for (seed, _), v in values.items():
                curves.setdefault(seed, []).append(v)
            totals = []
            for series in curves.values():
                points = sorted((float(v.get(axis, len(v.get('secilen', [])))), float(v['map50_95'])) for v in series)
                if len(points) > 1 and points[-1][0] > points[0][0]:
                    totals.append(float(np.trapezoid([y for _, y in points], [x for x, _ in points])) /
                                  (points[-1][0] - points[0][0]))
            return float(np.mean(totals)) if totals else float('nan')
        rows.append((name, len(values), avg, float(np.mean(diff)) if diff else float('nan'), low, high,
                     photos, boxes, area('foto_butcesi'), area('kutu_butcesi'), p))
    holm = _holm(pvalues)
    lines = ['# Turnuva özeti', '', '| Sıra | Yöntem | Tur | mAP50-95 | Rastgeleye eşli fark | %95 GA | Wilcoxon p | Holm p | Foto bütçesi | Kutu bütçesi | AUBC foto | AUBC kutu |',
             '|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|']
    for rank, (name, n, avg, diff, low, high, photos, boxes, af, ab, p) in enumerate(sorted(rows, key=lambda r: -r[2]), 1):
        lines.append(f'| {rank} | {name} | {n} | {avg:.4f} | {diff:.4f} | [{low:.4f}, {high:.4f}] | {p:.4f} | {holm.get(name, float("nan")):.4f} | {photos:.1f} | {boxes:.1f} | {af:.4f} | {ab:.4f} |')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return out
