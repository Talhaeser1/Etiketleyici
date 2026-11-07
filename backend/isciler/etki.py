"""Etki hazırlığı ve sorgusu; sunucu durumunu veya Flask'ı içe aktarmaz."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from backend.servisler.aktif_ogrenme.etki import (checkpointler, checkpoint_ogrenme_oranlari,
                                                    dallari_normalize_et, onbellek_anahtari, ornek_gradyani,
                                                    son_katman_parametreleri, spearman_uyumu, tracin_skor)


def yaz(yol, veri):
    p = Path(yol)
    gecici = p.with_suffix(p.suffix + ".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
    gecici.replace(p)


def batch_yap(goruntu, etiketler, cihaz, boyut):
    img = cv2.imread(str(goruntu))
    if img is None:
        raise ValueError(f"Görüntü okunamadı: {goruntu}")
    img = cv2.cvtColor(cv2.resize(img, (boyut, boyut)), cv2.COLOR_BGR2RGB)
    et = np.asarray(etiketler, dtype=np.float32).reshape(-1, 5)
    return {"img": torch.from_numpy(img.transpose(2, 0, 1).copy()).unsqueeze(0).to(cihaz).float() / 255,
            "cls": torch.from_numpy(et[:, :1].copy()).to(cihaz),
            "bboxes": torch.from_numpy(et[:, 1:].copy()).to(cihaz),
            "batch_idx": torch.zeros(len(et), device=cihaz)}


def etiket_oku(yol):
    if not Path(yol).exists():
        return []
    satirlar = []
    for satir in Path(yol).read_text(encoding="utf-8").splitlines():
        parca = satir.split()
        if len(parca) == 5:
            satirlar.append([float(x) for x in parca])
    return satirlar


def hesapla(is_yolu):
    islem = json.loads(Path(is_yolu).read_text(encoding="utf-8"))
    job = json.loads(Path(islem["tur_is"]).read_text(encoding="utf-8"))
    durum = Path(islem["durum"])
    sonuc = Path(islem["sonuc"])
    if not job["ayarlar"].get("etki_tahmini"):
        yaz(durum, {"durum": "kapali", "mesaj": "Bu tur için checkpoint kaydı yok"})
        return
    cikti = Path(job["cikti"])
    kayitlar = checkpointler(cikti, job["epochs"])
    if len(kayitlar) < 2:
        yaz(durum, {"durum": "yok", "mesaj": "Bu tur için yeterli ara checkpoint kaydı yok"})
        return
    images, labels = Path(job["images"]), Path(job["labels"])
    adlar = [a for a in job["egitim"] if (labels / (Path(a).stem + ".txt")).exists()]
    if not adlar:
        yaz(durum, {"durum": "yok", "mesaj": "Bu turda karşılaştırılacak etiketli kare yok"})
        return
    etiketler = [labels / (Path(a).stem + ".txt") for a in adlar]
    anahtar = onbellek_anahtari(kayitlar, etiketler)
    cache = cikti / "etki_gradyanlari.npz"
    cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
    boyut = int(job["ayarlar"]["parca"])
    if cache.exists():
        with np.load(cache, allow_pickle=False) as f:
            g = f["gradyanlar"] if str(f["anahtar"]) == anahtar else None
    else:
        g = None
    if g is None:
        yaz(durum, {"durum": "hazirlaniyor", "mesaj": "Eğitim gradyanları hazırlanıyor"})
        dizi = []
        for cp in kayitlar:
            model = YOLO(str(cp)).model.to(cihaz)
            dizi.append([ornek_gradyani(model, batch_yap(images / ad, etiket_oku(lab), cihaz, boyut))
                         for ad, lab in zip(adlar, etiketler)])
            del model
            if cihaz.startswith("cuda"):
                torch.cuda.empty_cache()
        g = np.asarray(dizi, dtype=np.float32)
        np.savez_compressed(cache, gradyanlar=g, anahtar=anahtar)
    # Son modelin kendi tahminleri sahte etikettir; güven eşiği altı kutular dışarıda kalır.
    final = kayitlar[-1].parent / "best.pt"
    if not final.exists():
        final = kayitlar[-1]
    pseudo = YOLO(str(final)).predict(str(images / islem["ad"]), conf=0.25, device=cihaz, verbose=False)[0].boxes
    hedef = [[float(c), *map(float, xy)] for c, xy in zip(pseudo.cls.cpu(), pseudo.xywhn.cpu())]
    q = []
    kutu_boyutu = None
    for cp in kayitlar:
        model = YOLO(str(cp)).model.to(cihaz)
        if kutu_boyutu is None:
            param = son_katman_parametreleri(model)
            kutu_boyutu = sum(p.numel() for p in param[:len(param) // 2])
        q.append(ornek_gradyani(model, batch_yap(images / islem["ad"], hedef, cihaz, boyut)))
        del model
    lr_kayit = json.loads((cikti / "checkpoint_lr.json").read_text(encoding="utf-8"))
    # Ultralytics epochN.pt: N sıfır tabanlı; callback kaydı N+1 anahtarlı.
    lr = checkpoint_ogrenme_oranlari(kayitlar, lr_kayit)
    skor, katkilar = tracin_skor(dallari_normalize_et(q, kutu_boyutu),
                                dallari_normalize_et(g, kutu_boyutu), lr)
    uyum = spearman_uyumu(katkilar)
    sira = sorted(range(len(adlar)), key=lambda i: skor[i], reverse=True)
    sec = [i for i in sira[:6] if skor[i] > 0] + [i for i in reversed(sira[-6:]) if skor[i] < 0]
    yaz(sonuc, {"durum": "hazir", "ad": islem["ad"], "tur": job["tur"], "anahtar": anahtar,
                 "kararlilik": "belirsiz" if uyum is None or uyum < 0.5 else "tutarli",
                 "spearman": uyum, "sahte_etiket": True,
                 "not": "Etiketsiz kare için son modelin tahminleri sahte etiket olarak kullanıldı. Yaklaşık sıralamadır.",
                 "destekleyen": [{"ad": adlar[i], "skor": float(skor[i]), "katkilar": katkilar[:, i].tolist()}
                                 for i in sec if skor[i] > 0],
                 "karsi": [{"ad": adlar[i], "skor": float(skor[i]), "katkilar": katkilar[:, i].tolist()}
                           for i in sec if skor[i] < 0]})
    yaz(durum, {"durum": "hazir"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--is", required=True, dest="is_yolu")
    args = parser.parse_args()
    try:
        hesapla(args.is_yolu)
    except Exception as e:
        islem = json.loads(Path(args.is_yolu).read_text(encoding="utf-8"))
        yaz(islem["durum"], {"durum": "hata", "mesaj": str(e)})
        raise
