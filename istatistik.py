"""Etiketleme istatistikleri."""
from typing import Dict, List, Any
from pathlib import Path
import os


def etiket_istatistikleri(images_klasoru, labels_klasoru=None) -> Dict[str, Any]:
    images = Path(images_klasoru)
    labels = Path(labels_klasoru) if labels_klasoru else images
    IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    toplam = 0
    etiketli = 0
    etiketsiz = 0
    sinif_dagilimi: Dict[str, int] = {}
    kutu_sayisi = 0
    alanlar = []
    try:
        adlar = [e.name for e in images.iterdir() if e.is_file() and e.suffix.lower() in IMG_EXTS]
    except OSError:
        adlar = []
    for ad in adlar:
        toplam += 1
        lbl = labels / (Path(ad).stem + ".txt")
        if not lbl.exists():
            etiketsiz += 1
            continue
        etiketli += 1
        try:
            for satir in lbl.read_text(encoding="utf-8").splitlines():
                p = satir.split()
                if len(p) != 5:
                    continue
                c = int(float(p[0]))
                w, h = float(p[3]), float(p[4])
                sinif_dagilimi[str(c)] = sinif_dagilimi.get(str(c), 0) + 1
                kutu_sayisi += 1
                alanlar.append(w * h)
        except Exception:
            pass
    ort_alan = (sum(alanlar) / len(alanlar)) if alanlar else 0.0
    return {
        "toplam_goruntu": toplam,
        "etiketli": etiketli,
        "etiketsiz": etiketsiz,
        "kutu_sayisi": kutu_sayisi,
        "sinif_dagilimi": sinif_dagilimi,
        "ortalama_kutu_alani": round(ort_alan, 5),
    }