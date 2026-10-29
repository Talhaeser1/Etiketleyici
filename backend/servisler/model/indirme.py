"""Hazır YOLO modellerinin listesi, yerelde var mı kontrolü ve arka planda indirilmesi.
Refactor Adım 4'te app.py'den taşındı."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE


DESTEKLENEN_MODELLER = [
    {"id": "yolo11n.pt", "ad": "YOLO11n (nano)", "boyut": "6,2 MB", "hiz": "En hızlı", "vram": "~2 GB"},
    {"id": "yolo11s.pt", "ad": "YOLO11s (small)", "boyut": "19,2 MB", "hiz": "Hızlı", "vram": "~3 GB"},
    {"id": "yolo11m.pt", "ad": "YOLO11m (medium)", "boyut": "40,5 MB", "hiz": "Orta", "vram": "~5 GB"},
    {"id": "yolov8n.pt", "ad": "YOLOv8n (nano)", "boyut": "6,2 MB", "hiz": "En hızlı", "vram": "~2 GB"},
    {"id": "yolov8s.pt", "ad": "YOLOv8s (small)", "boyut": "22,5 MB", "hiz": "Hızlı", "vram": "~3 GB"},
    {"id": "yolov8m.pt", "ad": "YOLOv8m (medium)", "boyut": "52,0 MB", "hiz": "Orta", "vram": "~5 GB"},
]


def _model_var_mi(model_id):
    """Model dosyası bu bilgisayarda mevcut mu? (weights/, BASE, cwd ve ultralytics cache)."""
    adaylar = [AGIRLIK_KLASORU / model_id, Path(model_id), BASE / model_id]
    try:
        import ultralytics
        adaylar.append(Path(ultralytics.__file__).resolve().parent.parent / model_id)
    except Exception:  # noqa: BLE001
        pass
    return any(p.exists() for p in adaylar)


def _model_indir_calistir(model_id, log):
    """Modeli arka planda indirir. log: route'un verdiği app.logger."""
    try:
        from ultralytics import YOLO
        YOLO(model_id)   # indirme tetiklenir
        durum = {"durum": "hazir", "mesaj": f"{model_id} indirildi ve hazır."}
    except Exception as e:  # noqa: BLE001
        log.exception("Model indirilemedi: %s", model_id)
        durum = {"durum": "hata", "mesaj": f"İndirme başarısız: {e}"}
    with st.MODEL_INDIRME_KILIT:
        st.MODEL_INDIRME[model_id] = durum
