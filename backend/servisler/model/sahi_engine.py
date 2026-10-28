"""SAHI benzeri slicing aided hyper inference (ultralytics tabanlı, harici sahi paketi gerektirmez)."""
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np


def _nms(boxes, scores, iou_esik=0.5):
    if not boxes:
        return []
    b = np.asarray(boxes, dtype=float)
    s = np.asarray(scores, dtype=float)
    x1, y1, x2, y2 = b[:, 0], b[:, 1], b[:, 2], b[:, 3]
    alan = (x2 - x1) * (y2 - y1)
    sira = np.argsort(-s)
    tut = []
    while len(sira) > 0:
        i = sira[0]
        tut.append(i)
        if len(sira) == 1:
            break
        rest = sira[1:]
        xx1 = np.maximum(x1[i], x1[rest])
        yy1 = np.maximum(y1[i], y1[rest])
        xx2 = np.minimum(x2[i], x2[rest])
        yy2 = np.minimum(y2[i], y2[rest])
        kes = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        iou = kes / np.maximum(alan[i] + alan[rest] - kes, 1e-9)
        sira = rest[iou < iou_esik]
    return tut


def sahi_tahmin(model_yolu, goruntu_yolu, tile=1024, overlap=0.2, conf=0.25, imgsz=640, model_obj=None):
    """Görüntüyü tile'lara böler, her tile'da YOLO çalıştırır, koordinatları birleştirir, NMS uygular."""
    from ultralytics import YOLO
    import cv2
    img = cv2.imread(str(goruntu_yolu))
    if img is None:
        return {"hata": "görüntü okunamadı"}
    H, W = img.shape[:2]
    model = model_obj or YOLO(str(model_yolu))
    adim = max(1, int(tile * (1 - overlap)))
    # tile başlangıçları
    xs = list(range(0, max(1, W - tile + 1), adim))
    if not xs or xs[-1] + tile < W:
        xs.append(max(0, W - tile))
    ys = list(range(0, max(1, H - tile + 1), adim))
    if not ys or ys[-1] + tile < H:
        ys.append(max(0, H - tile))
    xs = sorted(set(xs)); ys = sorted(set(ys))

    boxes_all = []
    scores_all = []
    classes_all = []
    for y in ys:
        for x in xs:
            x2 = min(W, x + tile)
            y2 = min(H, y + tile)
            if x2 - x < 32 or y2 - y < 32:
                continue
            crop = img[y:y2, x:x2]
            tmp = Path(goruntu_yolu).parent / f".{Path(goruntu_yolu).stem}_sahi_tile_{x}_{y}.jpg"
            try:
                if not cv2.imwrite(str(tmp), crop):
                    continue
                res = model.predict(str(tmp), imgsz=imgsz, conf=conf, verbose=False)
            finally:
                tmp.unlink(missing_ok=True)
            if not res:
                continue
            r = res[0]
            if r.boxes is None:
                continue
            for bb in r.boxes:
                bx1, by1, bx2, by2 = bb.xyxy[0].tolist()
                # tile offset ekle
                boxes_all.append([bx1 + x, by1 + y, bx2 + x, by2 + y])
                scores_all.append(float(bb.conf[0]))
                classes_all.append(int(bb.cls[0]))

    if not boxes_all:
        return {"kutu_sayisi": 0, "kutular": [], "tile_sayisi": len(xs) * len(ys)}

    tut = _nms(boxes_all, scores_all, 0.5)
    out_boxes = [boxes_all[i] for i in tut]
    out_scores = [scores_all[i] for i in tut]
    out_classes = [classes_all[i] for i in tut]
    return {
        "kutu_sayisi": len(out_boxes),
        "kutular": [{"x1": b[0], "y1": b[1], "x2": b[2], "y2": b[3],
                     "score": s, "cls": c} for b, s, c in zip(out_boxes, out_scores, out_classes)],
        "tile_sayisi": len(xs) * len(ys),
        "tile": tile,
        "overlap": overlap,
    }


def sahi_vs_normal(model_yolu, goruntu_yolu, tile=1024, overlap=0.2, conf=0.25, imgsz=640, model_obj=None):
    """Normal YOLO vs SAHI karşılaştırması."""
    from ultralytics import YOLO
    import cv2
    # normal
    model = model_obj or YOLO(str(model_yolu))
    res = model.predict(str(goruntu_yolu), imgsz=imgsz, conf=conf, verbose=False)
    normal_n = 0
    if res and res[0].boxes is not None:
        normal_n = len(res[0].boxes)
    sahi_sonuc = sahi_tahmin(model_yolu, goruntu_yolu, tile, overlap, conf, imgsz, model_obj=model)
    rapor = {
        "normal_kutu": normal_n,
        "sahi_kutu": sahi_sonuc.get("kutu_sayisi", 0),
        "tile_sayisi": sahi_sonuc.get("tile_sayisi", 0),
        "tile": tile,
        "overlap": overlap,
    }
    return rapor, sahi_sonuc
