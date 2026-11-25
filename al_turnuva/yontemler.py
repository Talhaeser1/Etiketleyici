"""Aktif öğrenme seçim yöntemleri."""
import numpy as np
from pathlib import Path
import re

# Sıra, ad, anahtar, bildirilen kazanım, kaynak makale.
KAYIT_50 = [
    (1, "PPAL – DCUS+CCMS (CVPR 2024)", "dcus_ppal", "**+9,3** (%7,5), +8,6 (%10)", "PPAL – DCUS+CCMS (CVPR 2024)"),
    (2, "SHIFT (CVPRW 2026)", "shift", "**+9,1** mAP50-95 (%1)", "SHIFT (CVPRW 2026)"),
    (3, "MI-AOD (CVPR 2021)", "miaod", "+7,99 (%10)", "MI-AOD (CVPR 2021)"),
    (4, "Elezi tutarlılık + sahte etiket (CVPR 2022)", "cevirme_tutarliligi", "+6,72", "Elezi tutarlılık + sahte etiket (CVPR 2022)"),
    (5, "ComPAS / Box-Level (CVPR 2023)", "compas", "+5,63 COCO, +4,0 VOC", "ComPAS / Box-Level (CVPR 2023)"),
    (6, "ALMDN (ICCV 2021)", "almdn", "+4,81 (VOC07'de yalnız +1,19)", "ALMDN (ICCV 2021)"),
    (7, "HUALE (BigData 2023)", "huale", "+4,53 ort.", "HUALE (BigData 2023)"),
    (8, "PAL – Portable AL (CVPR 2026)", "pal", "+4,5 BDD; **YOLO11s COCO +1,5**", "PAL – Portable AL (CVPR 2026)"),
    (9, "BoxAL – epistemik kesinlik (2024)", "tta_bald", "+4,2", "BoxAL – epistemik kesinlik (2024)"),
    (10, "QBC – katman komitesi (BMVC 2018)", "komite_checkpoint", "+3,46", "QBC – katman komitesi (BMVC 2018)"),
    (11, "Topluluk MI (Haussmann, IV 2020)", "topluluk_mi", "+3,2 wMAP", "Topluluk MI (Haussmann, IV 2020)"),
    (12, "CALD (CVPRW 2022)", "cald", "+2,9 VOC07 ort., +0,8 COCO", "CALD (CVPRW 2022)"),
    (13, "Konum-farkında LS+C (Kao 2018)", "olcek_tutarliligi", "+2,4 / +2,1", "Konum-farkında LS+C (Kao 2018)"),
    (14, "Learning Loss (CVPR 2019)", "learning_loss", "+2,21 (kutu bütçesinde rastgelenin altı)", "Learning Loss (CVPR 2019)"),
    (15, "Zamansal tutarlılık (ICCVW 2019)", "zaman_tutarlilik", "+2,1 / +0,9", "Zamansal tutarlılık (ICCVW 2019)"),
    (16, "Brust – Sum/Max belirsizlik (VISAPP 2019)", "entropi_toplam", "+1,9 (100 örnek)", "Brust – Sum/Max belirsizlik (VISAPP 2019)"),
    (17, "Active Teacher (CVPR 2022)", "active_teacher", "+1,8 seçim; **+9,8 yarı-denetim**", "Active Teacher (CVPR 2022)"),
    (18, "MaxHerding (ECCV 2024)", "maxherding", "+0,8…+1,7 mAP50-95", "MaxHerding (ECCV 2024)"),
    (19, "MC-dropout + ortalama entropi", "mc_dropout", "+1,6 VOC, +1,5 COCO", "MC-dropout + ortalama entropi"),
    (20, "EBAL – ENMS + DivProto (CVPR 2022)", "ebal", "+1,33 **YOLOv5** COCO; +1,25 R50", "EBAL – ENMS + DivProto (CVPR 2022)"),
    (21, "Ortalama entropi (Gashi 2024 kıyas)", "entropi_ort", "+1,31", "Ortalama entropi (Gashi 2024 kıyas)"),
    (22, "Üretken doğrulama (arXiv 2026)", "uretken_dogrulama", "~+1 (tabanlara göre)", "Üretken doğrulama (arXiv 2026)"),
    (23, "Sınıf prototip uzaklığı (arXiv 2026)", "prototip", "+1,08 (sınıf olasılığına göre)", "Sınıf prototip uzaklığı (arXiv 2026)"),
    (24, "Ağırlık eğrisi – komşu bastırma (Na 2023)", "komsu_bastir", "%40 daha az etiket", "Ağırlık eğrisi – komşu bastırma (Na 2023)"),
    (25, "BALD (Gashi 2024)", "bald", "+0,26", "BALD (Gashi 2024)"),
    (26, "OFDS – temel model seçimi (2024)", "ofds_dino", "≈0 (dengeli VOC); dengesizde +", "OFDS – temel model seçimi (2024)"),
    (27, "MC-dropout tek başına (Haussmann)", "mc_dropout_tek", "**−1,38**", "MC-dropout tek başına (Haussmann)"),
    (28, "CoreSet (ICLR 2018)", "coreset_yolo", "0 … **−1,4** (YOLOv5 VOC)", "CoreSet (ICLR 2018)"),
    (29, "TypiClust (ICML 2022)", "typiclust_dino", "+0,2 … **−2,2** (YOLOv5 VOC)", "TypiClust (ICML 2022)"),
    (30, "BiLAF (NeurIPS 2024)", "bilaf", "+16,9", "BiLAF (NeurIPS 2024)"),
    (31, "ActiveFT (CVPR 2023)", "activeft", "+11,2 / +7,7", "ActiveFT (CVPR 2023)"),
    (32, "Uncertainty Herding (ICLR 2025)", "uherding", "+11,2 ImageNet, +5,5 C10", "Uncertainty Herding (ICLR 2025)"),
    (33, "ALFA-Mix (CVPR 2022)", "alfa_mix", "+11,0 (C100 %2, DINO)", "ALFA-Mix (CVPR 2022)"),
    (34, "USL / USL-T (ECCV 2022)", "usl", "+10,6 / +7,5 (yarı-denetimli)", "USL / USL-T (ECCV 2022)"),
    (35, "TA-VAAL (CVPR 2021)", "ta_vaal", "+10,4 (C100 %2)", "TA-VAAL (CVPR 2021)"),
    (36, "DCoM (2024)", "dcom", "+4,2 (200), +6,7 (1000)", "DCoM (2024)"),
    (37, "ProbCover (NeurIPS 2022)", "probcover_dino", "+3,3 (100+100)", "ProbCover (NeurIPS 2022)"),
    (38, "SelectAL (NeurIPS 2023)", "selectal", "+3,3 (100+100)", "SelectAL (NeurIPS 2023)"),
    (39, "Margin (Bahri 2022; Lu TMLR 2025)", "marj", "çoğu kıyasta en tutarlı", "Margin (Bahri 2022; Lu TMLR 2025)"),
    (40, "BADGE (ICLR 2020)", "badge_yaklasik", "−0,5 (100+100)", "BADGE (ICLR 2020)"),
    (41, "VAAL (ICCV 2019)", "vaal", "−1,3", "VAAL (ICCV 2019)"),
    (42, "Cluster-Margin (NeurIPS 2021)", "cluster_margin", "Open Images'ta bir sonraki yönteme göre %29–60 daha az etiket", "Cluster-Margin (NeurIPS 2021)"),
    (43, "ALWOD (ICCV 2023)", "alwod", "Bütçesi bize en yakın (5×50 foto); öğretmen–öğrenci anlaşmazlığı", "ALWOD (ICCV 2023)"),
    (44, "KECOR (ICCV 2023)", "kecor", "ALMDN'in mAP'ine %38 daha az kutuyla", "KECOR (ICCV 2023)"),
    (45, "DropQuery / Revisiting AL (2024)", "dropquery", "Temel model + bırakma tutarsızlığı", "DropQuery / Revisiting AL (2024)"),
    (46, "NoiseStability (AAAI 2024)", "gurultu_kararlilik", "Ağırlığa gürültü → çıktı değişimi", "NoiseStability (AAAI 2024)"),
    (47, "CDAL (ECCV 2020)", "cdal", "Bağlamsal sınıf çeşitliliği", "CDAL (ECCV 2020)"),
    (48, "Park EDL + HUA (ICLR 2023)", "park_edl", "Kanıtsal derin öğrenme", "Park EDL + HUA (ICLR 2023)"),
    (49, "MGRAL (ICASSP 2026)", "mgral", "RL ile öğrenilmiş seçici", "MGRAL (ICASSP 2026)"),
    (50, "Sınıflandırma komitesi (Classification Committee)", "siniflandirma_komitesi", "Çoklu sınıflandırıcı başı", "Sınıflandırma komitesi (Classification Committee)"),
]

HAZIR = ('rastgele en_az_guven marj entropi_ort entropi_toplam entropi_max coreset_yolo coreset_dino kmeans_merkez typiclust_dino probcover_dino badge_yaklasik cluster_margin bilgi_yogunlugu sinif_dengeli_belirsizlik kucuk_nesne cevirme_tutarliligi olcek_tutarliligi komite_checkpoint tta_bald kutu_sayisi_maliyet sahne_degisimi dcus_ppal shift maxherding ebal pal compas').split()
PLAN = {'learning_loss': 'Yoo & Kweon, CVPR 2019', 'vaal': 'Sinha et al., ICCV 2019'}
DURUM = {**{a: 'hazir' for a in HAZIR}, **{a: 'plan' for a in PLAN}}
KAYNAK = {a: PLAN.get(a, 'mdler/al_literatur/CODEX_GOREV_KOSUCU.md') for a in DURUM}
UYGUN_DEGIL = {'miaod', 'almdn', 'huale', 'learning_loss', 'mc_dropout_tek',
                'ta_vaal', 'park_edl', 'mgral'}
for _sira, _ad, _anahtar, _kazanc, _makale in KAYIT_50:
    DURUM[_anahtar] = ('hazir' if _anahtar in HAZIR else
                       'uygun_degil' if _anahtar in UYGUN_DEGIL else 'plan')
    KAYNAK[_anahtar] = _makale


def _prob(z):
    p = np.asarray(z['olasilik'], dtype=float)
    return p / max(p.sum(), 1e-12)


def _ent(p):
    return float(-np.sum(p * np.log(np.clip(p, 1e-12, 1))))


def _bel(b, x, tur='entropi_ort'):
    kutular = b.tahminler().get(x, [])
    if not kutular:
        return 0.
    if tur == 'en_az_guven':
        puan = [1 - z['conf'] for z in kutular]
    elif tur == 'marj':
        puan = [1 - np.diff(np.sort(_prob(z))[-2:])[0] if len(_prob(z)) > 1 else 0 for z in kutular]
    else:
        puan = [_ent(_prob(z)) for z in kutular]
    topla = 'toplam' if tur == 'entropi_toplam' else 'max' if tur == 'entropi_max' else getattr(b, 'topla', 'ort')
    return float(sum(puan) if topla == 'toplam' else max(puan) if topla == 'max' else np.mean(puan))


def _rank(b, k, scores):
    return sorted(b.etiketsiz, key=lambda x: (-float(scores.get(x, 0)), str(x)))[:k]


def _features(b, ad):
    return b.ozellik('dinov2' if 'dino' in ad or ad in ('probcover_dino', 'dcus_ppal') else 'yolo')


def _dist(a, c):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(c)))


def _video_key(path):
    match = re.match(r'^(.*?)[_-](\d+)$', Path(path).stem)
    return (str(Path(path).parent), match.group(1), int(match.group(2))) if match else None


def _komsu_bastir(ranking, k, width):
    remaining, selected = list(ranking), []
    while remaining and len(selected) < k:
        def score(path):
            base = (len(ranking) - ranking.index(path)) / len(ranking)
            key = _video_key(path)
            for chosen in selected:
                other = _video_key(chosen)
                if key and other and key[:2] == other[:2]:
                    base *= 1 - np.exp(-abs(key[2] - other[2]) / width)
            return base
        winner = max(remaining, key=score)
        selected.append(winner)
        remaining.remove(winner)
    return selected


def _maxherding(b, k):
    f = _features(b, 'maxherding_dino')
    names = list(b.etiketsiz)
    all_names = [*names, *[x for x in b.etiketli if x in f]]
    distances = np.asarray([_dist(f[x], f[y]) for x in all_names for y in all_names if x != y])
    sigma = float(np.median(distances[distances > 0])) if np.any(distances > 0) else 1.
    covered = {x: max((np.exp(-_dist(f[x], f[y])**2 / sigma**2) for y in b.etiketli if y in f), default=0.) for x in names}
    selected = []
    while len(selected) < k:
        def gain(y):
            return sum(max(covered[x], np.exp(-_dist(f[x], f[y])**2 / sigma**2)) - covered[x] for x in names)
        winner = max((x for x in names if x not in selected), key=lambda x: (gain(x), x))
        selected.append(winner)
        for x in names:
            covered[x] = max(covered[x], np.exp(-_dist(f[x], f[winner])**2 / sigma**2))
    return selected


def _shift(b, k):
    names = sorted(b.etiketsiz)
    keys = [_video_key(x) for x in names]
    try:
        features = _features(b, 'shift_dino')
    except RuntimeError:
        features = b.ozellik('yolo')
    if not all(keys):
        return _diverse(b, k, features)
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    def ssim(a, c):
        a, c = a.astype(float), c.astype(float)
        ma, mc = gaussian_filter(a, 1.5), gaussian_filter(c, 1.5)
        va = gaussian_filter(a*a, 1.5) - ma*ma
        vc = gaussian_filter(c*c, 1.5) - mc*mc
        cov = gaussian_filter(a*c, 1.5) - ma*mc
        return float(np.mean(((2*ma*mc + 6.5025)*(2*cov + 58.5225)) /
                             ((ma*ma + mc*mc + 6.5025)*(va + vc + 58.5225))))
    changes = [0.]
    for i in range(1, len(names)):
        if keys[i][:2] != keys[i-1][:2]:
            changes.append(changes[-1] + 1.)
            continue
        left = np.asarray(Image.open(names[i-1]).convert('L').resize((128, 128)))
        right = np.asarray(Image.open(names[i]).convert('L').resize((128, 128)))
        changes.append(changes[-1] + max(0., 1 - ssim(left, right)))
    total = changes[-1]
    if total <= 0:
        return _diverse(b, k, features)
    selected = []
    for part in range(k):
        low, high = total * part / k, total * (part + 1) / k
        candidates = [x for x, v in zip(names, changes) if low <= v <= high and x not in selected]
        if not candidates:
            candidates = [x for x in names if x not in selected]
        centers = [features[x] for x in [*b.etiketli, *selected] if x in features]
        selected.append(max(candidates, key=lambda x: (min((_dist(features[x], c) for c in centers), default=1.), x)))
    return selected


def _diverse(b, k, f, scores=None):
    selected = []
    while len(selected) < k:
        candidates = [x for x in b.etiketsiz if x not in selected]
        if not candidates:
            break
        def score(x):
            centers = [f[a] for a in [*b.etiketli, *selected] if a in f]
            distance = min((_dist(f[x], c) for c in centers), default=float(np.linalg.norm(f[x])))
            return distance * (scores.get(x, 1) if scores is not None else 1)
        selected.append(sorted(candidates, key=lambda x: (-score(x), x))[0])
    return selected


def _tta_scores(b, transform):
    base, other = b.tahminler(), b.tahmin_tta(transform)
    scores = {}
    for x in b.etiketsiz:
        p = np.mean([_prob(z) for z in base.get(x, [])], axis=0) if base.get(x) else None
        q = np.mean([_prob(z) for z in other.get(x, [])], axis=0) if other.get(x) else None
        scores[x] = float(np.abs(p-q).sum()) if p is not None and q is not None else float(p is not None or q is not None)
    return scores


def _badge_vectors(b):
    features = _features(b, 'badge_yaklasik')
    names = list(b.etiketsiz)
    all_boxes = b.tahminler()
    classes = max((len(z['olasilik']) for x in names for z in all_boxes.get(x, [])), default=1)
    width = len(np.asarray(features[names[0]])) if names else 0
    result = {}
    for x in names:
        gradients = []
        for box in all_boxes.get(x, []):
            p = _prob(box)
            target = np.zeros(classes)
            target[np.argmax(p)] = 1
            padded = np.zeros(classes)
            padded[:len(p)] = p
            gradients.append(np.outer(padded - target, features[x]).ravel())
        result[x] = np.mean(gradients, axis=0) if gradients else np.zeros(classes * width)
    return result


def _ebal(b, k):
    predictions = b.tahminler()
    features = _features(b, 'ebal_dino')
    scores = {}
    for x in b.etiketsiz:
        kept = []
        entropies = []
        for box in sorted(predictions.get(x, []), key=lambda z: -_ent(_prob(z))):
            xy = np.asarray(box['xyxy'], dtype=float)
            vector = np.r_[features[x], (xy[:2] + xy[2:]) / 2 / max(xy[2:].max(), 1)]
            vector /= max(np.linalg.norm(vector), 1e-12)
            if all(box['sinif'] != cls or float(vector @ vec) <= .5 for cls, vec in kept):
                kept.append((box['sinif'], vector))
                entropies.append(_ent(_prob(box)))
        scores[x] = sum(entropies)
    return _diverse(b, k, features, scores)


def _pal(b, k):
    from scipy.special import expit
    from PIL import Image
    predictions = b.tahminler()
    def vector(box, count):
        xy = box['xyxy']
        return [box['conf'], max(0, xy[2]-xy[0])*max(0, xy[3]-xy[1]), box['sinif'], count]
    data, labels = [], []
    for file in b.etiketli:
        parts = list(Path(file).parts)
        if 'images' not in parts:
            continue
        parts[parts.index('images')] = 'labels'
        label_path = Path(*parts).with_suffix('.txt')
        if not label_path.exists():
            continue
        width, height = Image.open(file).size
        truths = []
        for line in label_path.read_text(encoding='utf-8').splitlines():
            fields = line.split()
            if len(fields) < 5:
                continue
            cls, cx, cy, w, h = map(float, fields[:5])
            truths.append((int(cls), [(cx-w/2)*width, (cy-h/2)*height,
                                      (cx+w/2)*width, (cy+h/2)*height]))
        boxes = predictions.get(file, [])
        for box in boxes:
            data.append(vector(box, len(boxes)))
            def iou(a, c):
                overlap = max(0, min(a[2], c[2])-max(a[0], c[0])) * max(0, min(a[3], c[3])-max(a[1], c[1]))
                area_a = max(0, a[2]-a[0])*max(0, a[3]-a[1])
                area_c = max(0, c[2]-c[0])*max(0, c[3]-c[1])
                return overlap / max(area_a + area_c - overlap, 1e-12)
            labels.append(int(any(cls == box['sinif'] and iou(box['xyxy'], xy) >= .5 for cls, xy in truths)))
    if len(set(labels)) < 2:
        return _rank(b, k, {x: _bel(b, x, 'entropi_toplam') for x in b.etiketsiz})
    data = np.asarray(data, dtype=float)
    mean, std = data.mean(axis=0), np.maximum(data.std(axis=0), 1e-6)
    data = np.c_[np.ones(len(data)), (data-mean)/std]
    target = np.asarray(labels, dtype=float)
    weights = np.zeros(data.shape[1])
    for _ in range(300):
        error = expit(data @ weights) - target
        weights -= .1 * (data.T @ error / len(target) + .001 * np.r_[0, weights[1:]])
    scores = {}
    for x in b.etiketsiz:
        boxes = predictions.get(x, [])
        probs = expit(np.c_[np.ones(len(boxes)),
                             (np.asarray([vector(z, len(boxes)) for z in boxes])-mean)/std] @ weights) if boxes else []
        scores[x] = sum(-p*np.log(max(p, 1e-12))-(1-p)*np.log(max(1-p, 1e-12)) for p in probs)
    return _rank(b, k, scores)


def _compas(b, k):
    base = b.tahminler()
    committee = [b.tahmin_tta('cevirme'), b.tahmin_tta('olcek')]
    scores, safe = {}, {}
    for x in b.etiketsiz:
        agreed = []
        disagreement = 0.
        for box in base.get(x, []):
            votes = []
            for version in committee:
                matches = [other for other in version.get(x, []) if other['sinif'] == box['sinif']]
                votes.append(max((other['conf'] for other in matches), default=0.))
            disagreement += float(np.std([box['conf'], *votes]))
            if min([box['conf'], *votes]) >= .5:
                agreed.append(box)
        scores[x] = disagreement
        safe[x] = agreed
    b.sahte_adaylar = safe
    return _rank(b, k, scores)


def _choose(ad, b, k):
    names = b.etiketsiz
    if ad == 'rastgele':
        return list(b.rng.choice(names, size=k, replace=False))
    if ad == 'shift':
        return _shift(b, k)
    if ad == 'maxherding':
        return _maxherding(b, k)
    if ad == 'ebal':
        return _ebal(b, k)
    if ad == 'pal':
        return _pal(b, k)
    if ad == 'compas':
        return _compas(b, k)
    if ad in HAZIR[1:6]:
        return _rank(b, k, {x: _bel(b, x, ad) for x in names})
    if ad.startswith('coreset_'):
        return _diverse(b, k, _features(b, ad))
    if ad in ('kmeans_merkez', 'typiclust_dino'):
        f = _features(b, ad)
        if len(names) <= k:
            return list(names)
        data = np.asarray([f[x] for x in names])
        centers = data[np.linspace(0, len(data)-1, k, dtype=int)].copy()
        for _ in range(30):
            labels = np.linalg.norm(data[:, None] - centers[None, :], axis=2).argmin(axis=1)
            updated = np.asarray([data[labels == i].mean(axis=0) if np.any(labels == i) else centers[i] for i in range(k)])
            if np.allclose(updated, centers):
                break
            centers = updated
        selected = []
        for i in range(k):
            members = np.where(labels == i)[0]
            if not len(members):
                continue
            if ad == 'typiclust_dino':
                distances = np.linalg.norm(data[members, None] - data[None, members], axis=2).mean(axis=1)
            else:
                distances = np.linalg.norm(data[members] - centers[i], axis=1)
            selected.append(names[members[int(np.argmin(distances))]])
        return selected if len(selected) == k else _diverse(b, k, f)
    if ad == 'probcover_dino':
        f = _features(b, ad)
        radius = np.median([_dist(f[a], f[c]) for i, a in enumerate(names) for c in names[i+1:]]) if len(names) > 1 else 0
        remaining, chosen = set(names), []
        while remaining and len(chosen) < k:
            x = sorted(remaining, key=lambda a: (-sum(_dist(f[a], f[c]) <= radius for c in remaining), a))[0]
            chosen.append(x); remaining.remove(x)
        return chosen
    if ad == 'badge_yaklasik':
        vectors = _badge_vectors(b)
        return _diverse(b, k, vectors)
    if ad == 'dcus_ppal':
        difficulty = {}
        for x in b.etiketli:
            for z in b.tahminler().get(x, []):
                difficulty.setdefault(z['sinif'], []).append(_ent(_prob(z)))
        hardness = {cls: 1 + float(np.mean(scores)) for cls, scores in difficulty.items()}
        scores = {x: _bel(b, x) * max((hardness.get(z['sinif'], 1) for z in b.tahminler().get(x, [])), default=1) for x in names}
        return _diverse(b, k, _features(b, ad), scores)
    if ad == 'cluster_margin':
        f = _features(b, ad)
        return _diverse(b, k, f, {x: _bel(b, x, 'marj') for x in names})
    if ad == 'bilgi_yogunlugu':
        f = _features(b, ad)
        return _rank(b, k, {x: _bel(b, x) * np.mean([1/(1+_dist(f[x], f[y])) for y in names]) for x in names})
    if ad == 'sinif_dengeli_belirsizlik':
        counts = {}
        for x in b.etiketli:
            for z in b.tahminler().get(x, []):
                counts[z['sinif']] = counts.get(z['sinif'], 0) + 1
        return _rank(b, k, {x: _bel(b, x)/(1+min((counts.get(z['sinif'], 0) for z in b.tahminler().get(x, [])), default=0)) for x in names})
    if ad == 'kucuk_nesne':
        return _rank(b, k, {x: max((1/(1+max(0,z['xyxy'][2]-z['xyxy'][0])*max(0,z['xyxy'][3]-z['xyxy'][1])) for z in b.tahminler().get(x, [])), default=0) for x in names})
    if ad in ('cevirme_tutarliligi', 'olcek_tutarliligi'):
        return _rank(b, k, _tta_scores(b, 'cevirme' if ad.startswith('cevirme') else 'olcek'))
    if ad == 'komite_checkpoint':
        return _rank(b, k, _tta_scores(b, 'komite') if b.agirliklar_gecmis else {x: _bel(b, x) for x in names})
    if ad == 'tta_bald':
        versions = [b.tahminler(), *[b.tahmin_tta(t) for t in ('cevirme', 'olcek', 'bulaniklik', 'parlaklik')]]
        scores = {}
        for x in names:
            ps = [np.mean([_prob(z) for z in v[x]], axis=0) for v in versions if v.get(x)]
            scores[x] = _ent(np.mean(ps, axis=0)) - np.mean([_ent(p) for p in ps]) if len(ps) > 1 else 0
        return _rank(b, k, scores)
    if ad == 'kutu_sayisi_maliyet':
        return _rank(b, k, {x: _bel(b, x)/max(1,len(b.tahminler().get(x, []))) for x in names})
    if ad == 'sahne_degisimi':
        f = _features(b, ad)
        return _rank(b, k, {x: _dist(f[x], f[names[i-1]]) if i else 0 for i,x in enumerate(names)})
    raise ValueError(ad)


def sec(ad, baglam, k, sarmala=None, komsu_pencere=15):
    if ad not in DURUM:
        raise ValueError(f'Bilinmeyen yöntem: {ad}')
    if DURUM[ad] != 'hazir':
        raise ValueError(f'{ad}: plan aşamasında')
    k = min(max(int(k), 0), len(baglam.etiketsiz))
    if k == 0:
        return []
    if sarmala not in (None, 'komsu_bastir'):
        raise ValueError(f'Bilinmeyen sarmalayıcı: {sarmala}')
    if komsu_pencere <= 0:
        raise ValueError('Komşu penceresi pozitif olmalı')
    result = _choose(ad, baglam, len(baglam.etiketsiz) if sarmala else k)
    if sarmala:
        result = _komsu_bastir(result, k, komsu_pencere)
    if len(result) != k or len(set(result)) != k or not set(result) <= set(baglam.etiketsiz):
        raise ValueError(f'{ad}: geçersiz seçim')
    return [str(x) for x in result]


def _kaydet(ad):
    def secici(baglam, k):
        return sec(ad, baglam, k)
    secici.durum = DURUM[ad]
    secici.kaynak = KAYNAK[ad]
    info = next((row for row in KAYIT_50 if row[2] == ad), None)
    if info:
        secici.sira, secici.ad, _, secici.bildirilen_kazanc, _ = info
    return secici


YONTEMLER = {ad: _kaydet(ad) for ad in DURUM}
