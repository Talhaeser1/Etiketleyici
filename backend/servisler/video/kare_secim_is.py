"""Seçim işinin ayarları ve salt okunur eğitim ölçeği çözümlemesi."""
import importlib.util
import math
import re
from pathlib import Path

from backend.utils import ortak as O

YONTEMLER = ("cesitli", "bulanik", "tekrar", "esit", "akilli", "celisen", "az_sinif", "tipik", "kapsama", "ppal")
MODELLI = ("akilli", "celisen", "az_sinif", "tipik", "kapsama", "ppal")
VARSAYILAN = {"butce": 100, "pay": 15, "sahi": "otomatik", "tarama": "hizli", "on_genislik": 1280,
              "vektor_model": "dinov2", "kumeleme": "kmeans", "temsilci": "keskin", "seed": 42,
              "bulanik_yuzde": 10.0, "min_aralik": 15, "hamming_esik": 6, "aday_carpani": 2,
              "komsu": 2, "iou_esik": 0.5, "alfa": 0.5, "batch": 16}
SAYILAR = {"butce": (int, 1, 10000), "pay": (int, 0, 100000), "on_genislik": (int, 224, 8000),
           "seed": (int, 0, 2147483647), "bulanik_yuzde": (float, 0, 100), "min_aralik": (int, 1, 100000),
           "hamming_esik": (int, 0, 64), "aday_carpani": (int, 1, 20), "komsu": (int, 1, 1000),
           "iou_esik": (float, .05, 1), "alfa": (float, 0, 2), "batch": (int, 1, 64)}
SECENEKLER = {"sahi": ("otomatik", "acik", "kapali"), "tarama": ("hizli", "tam"),
              "vektor_model": ("dinov2", "clip", "yolo"), "kumeleme": ("kmeans", "kmerkez", "tipik", "kapsama"),
              "temsilci": ("keskin", "merkez")}


def secim_ayarlarini_dogrula(ham):
    if ham is not None and not isinstance(ham, dict):
        raise ValueError("Ayarlar bir nesne olmalı.")
    a = dict(VARSAYILAN)
    for k, v in (ham or {}).items():
        if k not in a:
            raise ValueError(f"Bilinmeyen seçim ayarı: {k}")
        if k in SAYILAR:
            tur, alt, ust = SAYILAR[k]
            try:
                f = float(v)
                if isinstance(v, bool) or not math.isfinite(f) or not alt <= f <= ust or (tur is int and f != int(f)):
                    raise ValueError()
                v = tur(f)
            except (ValueError, TypeError, OverflowError):
                raise ValueError(f"{k}: {alt}–{ust} arasında {'tam ' if tur is int else ''}sayı bekleniyor.")
        elif v not in SECENEKLER[k]:
            raise ValueError(f"{k}: geçersiz seçenek.")
        a[k] = v
    return a


def bagimliliklar():
    return {k: importlib.util.find_spec(k) is not None for k in ("transformers", "open_clip", "faiss", "sklearn")}


def yontem_kontrol(yontem, ayar, model, paketler=None):
    if yontem not in YONTEMLER:
        raise ValueError("Bilinmeyen seçim yöntemi.")
    if yontem in MODELLI and not model:
        raise ValueError("Önce bir model eğit ya da ekle")
    if yontem == "cesitli" and ayar["vektor_model"] == "yolo":
        if not model:
            raise ValueError("Önce bir model eğit ya da ekle")
        return
    if yontem == "cesitli":
        p = paketler if paketler is not None else bagimliliklar()
        mod = "transformers" if ayar["vektor_model"] == "dinov2" else "open_clip"
        if not p[mod]:
            raise ValueError("Kurulu değil: pip install " + ("transformers" if mod == "transformers" else "open_clip_torch"))
        # Kümeleme paketleri yoksa saf numpy motoru kullanılır.


def model_egitim_bilgisi(model, calisma_koku):
    """UI varsayılanları eğitim kanıtı sayılmaz; eksik kayıtta bilinmiyor döner."""
    if not model:
        return {}
    kok = Path(calisma_koku)
    if model.get("kaynak") == "tur":
        d = kok / "turlar" / f"tur_{int(model['kimlik']):03d}"
        job = O.json_oku(d / "is.json", {}) or {}
        ayar = job.get("ayarlar") or {}
        if job.get("tam_kare"):
            return {"imgsz": job.get("tam_imgsz"), "egitim_genislik": job.get("tam_genislik"), "kaynak": str(d / "is.json")}
        if not job.get("dis_model") and ayar.get("parca") and job.get("epochs", 0) > 0:
            return {"imgsz": ayar["parca"], "egitim_genislik": ayar["parca"], "kaynak": str(d / "is.json")}
        # is.json sonraki ölçümle ezilmiş olabilir: tamamlanmış eğitim turunun kaydı.
        durum = O.json_oku(kok / "durum.json", {}) or {}
        tur = next((t for t in durum.get("turlar", []) if str(t.get("tur")) == str(model["kimlik"])), {})
        if tur.get("durum") == "tamam" and not tur.get("dis") and tur.get("parca"):
            return {"imgsz": tur["parca"], "egitim_genislik": tur["parca"], "kaynak": "durum.json/turlar"}
    if model.get("kaynak") == "kutuphane":
        meta = O.json_oku(kok / "modeller" / model["kimlik"] / "meta.json", {}) or {}
        if meta.get("tam_kare") is False and meta.get("imgsz"):
            return {"imgsz": meta["imgsz"], "egitim_genislik": meta.get("parca") or meta["imgsz"], "kaynak": "meta.json/parcali"}
        if meta.get("genislik"):
            return {"imgsz": meta.get("imgsz"), "egitim_genislik": meta["genislik"], "kaynak": "meta.json"}
    return {}


def mevcut_kare_numaralari(onek, images, labels):
    desen = re.compile(r"^" + re.escape(onek) + r"_f?(\d+)$", re.IGNORECASE)
    bulunan = set()
    for kok in {Path(images), Path(labels)}:
        for p in kok.iterdir():
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".txt"):
                m = desen.fullmatch(p.stem)
                if m:
                    bulunan.add(int(m[1]))
    return sorted(bulunan)
