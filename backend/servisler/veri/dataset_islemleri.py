"""YOLO dataset oluşturma için ortak yardımcılar (API tekrarlarını azaltmak için)."""
import os
from pathlib import Path


def dataset_ayarlarini_hazirla(veri):
    """İstek gövdesinden standart dataset parametrelerini çıkarır."""
    veri = veri or {}
    images = veri.get("images")
    labels = veri.get("labels", images)
    cikti = veri.get("cikti")
    oranlar = veri.get("oranlar", veri.get("oran", [0.7, 0.15, 0.15]))
    seed = veri.get("seed", 42)
    siniflar = veri.get("siniflar")
    mod = veri.get("mod", veri.get("mode", "normal"))
    resize = veri.get("resize", veri.get("resize_genislik"))
    shuffle = veri.get("shuffle", True)
    return {
        "images": images,
        "labels": labels,
        "cikti": cikti,
        "oranlar": oranlar,
        "seed": seed,
        "siniflar": siniflar,
        "mod": mod,
        "resize": resize,
        "shuffle": shuffle,
    }


def dataset_oneri_hesapla(images):
    """Görüntü sayısına göre önerilen oranı hesaplar."""
    try:
        n = len([f for f in os.listdir(images)
                 if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp"))])
    except Exception:
        n = 0
    try:
        from backend.servisler.veri.veri_hazirla import onerilen_oran
        oneri, mesaj = onerilen_oran(n)
        return oneri, mesaj
    except Exception:
        return None, None


def dataset_olusturma_sonucu(rapor, oneri=None, mesaj=None):
    """Raporu API yanıtına uygun hale getirir."""
    if isinstance(rapor, dict):
        if oneri is not None:
            rapor["onerilen_oran"] = list(oneri) if oneri else None
        if mesaj is not None:
            rapor["onerilen_mesaj"] = mesaj
    return rapor