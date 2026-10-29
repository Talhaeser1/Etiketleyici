"""Seçili veri klasörünün kökteki veri_klasoru.json'a kaydı. Refactor Adım 4'te app.py'den taşındı."""
from backend.cekirdek.config import VERI_KLASORU_DOSYASI
from backend.utils import ortak as O


def _veri_modu_bul(images, labels):
    """images/labels yollarından düzen etiketi: yolo / ayri / ayni (gösterim için)."""
    if images == labels:
        return "ayni"
    try:
        if (images.parent == labels.parent and images.name.lower() == "images"
                and labels.name.lower() == "labels"):
            return "yolo"
    except Exception:  # noqa: BLE001
        pass
    return "ayri"


def veri_klasoru_kaydet(images, labels, mod=None):
    """Veri klasörü seçimini diske yazar; program yeniden açılınca otomatik yüklenir."""
    try:
        O.json_yaz(VERI_KLASORU_DOSYASI,
                   {"mod": mod or _veri_modu_bul(images, labels),
                    "images": str(images), "labels": str(labels)})
    except OSError:
        print("[Uyarı] Veri klasörü seçimi diske yazılamadı.")


def veri_klasoru_oku():
    """Kayıtlı veri klasörü seçimi; yoksa/boşsa None döner."""
    d = O.json_oku(VERI_KLASORU_DOSYASI, {}) or {}
    return d if d.get("images") else None
