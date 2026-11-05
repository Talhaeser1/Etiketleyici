"""Yalnız okuma: aynı kare/model ile üç gerçek çıkarım adaptörünü karşılaştırır."""
import argparse
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.isciler.egitim import Isci
from backend.isciler.video_etiket import yolo_fonksiyonlari
from backend.servisler.model.sahi_engine import normal_tahmin, goruntu_oku


def oneri_modeli(siniflar, meta):
    isci = Isci.__new__(Isci)
    isci.siniflar = siniflar
    isci.job = {"tam_kare": meta["tam_kare"], "tam_imgsz": meta["imgsz"],
                "tam_genislik": meta.get("genislik", 0)}
    isci.P, isci.ov, isci.tahmin_batch = meta["imgsz"], .2, 1
    return isci


def oneri_kutular(isci, model, img, conf=.25):
    b, s, c = isci.kare_tahmin(model, img, conf, 300)
    return [(int(ci), float(si), *bi) for bi, si, ci in zip(b, s, c)]


def sozluk_kutular(kutular):
    return [(k["cls"], k["score"], k["x1"], k["y1"], k["x2"], k["y2"]) for k in kutular]


def karsilastir(veri, agirlik):
    from ultralytics import YOLO
    import torch
    cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = YOLO(str(agirlik))
    model.to(cihaz)
    siniflar = (veri / "classes.txt").read_text(encoding="utf-8-sig").splitlines()
    meta = {"tam_kare": True, "imgsz": 640, "genislik": 0}
    isci = oneri_modeli(siniflar, meta)
    isci.cihaz = cihaz
    video, _ = yolo_fonksiyonlari(str(agirlik), {"model_meta": meta, "takip": False,
                                                "guven": .25, "nms_iou": .7}, siniflar, cihaz)
    satirlar = ["| Kare | Etiket önerisi | Video | SAHI normal | Kutular aynı |",
               "|---|---:|---:|---:|---|"]
    kareler = sorted(p for p in veri.iterdir() if p.suffix.lower() in (".jpg", ".png", ".jpeg"))[:5]
    if len(kareler) < 5:
        raise ValueError("Karşılaştırma için beş kare gerekli.")
    for p in kareler:
        img = goruntu_oku(p)
        oneri = oneri_kutular(isci, model, img)
        v = [(c, g, *b) for _, c, g, b in video(img, 0)]
        s = sozluk_kutular(normal_tahmin(model, img, meta=meta))
        ayni = len(oneri) == len(v) == len(s) and np.allclose(oneri, v, atol=1e-5) and np.allclose(oneri, s, atol=1e-5)
        satirlar.append(f"| {p.name} | {len(oneri)} | {len(v)} | {len(s)} | {'Evet' if ayni else 'Hayır'} |")
        if not ayni:
            raise AssertionError(satirlar[-1])
    return "\n".join(satirlar)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--veri", type=Path, default=Path(os.environ["TEMP"]) / "abdul_test_veri")
    parser.add_argument("--model", type=Path, default=Path(os.environ["TEMP"]) / "abdul_test_model/yolov8n_kullanici_best.pt")
    args = parser.parse_args()
    print(karsilastir(args.veri, args.model))
