"""Video araçları için yol doğrulama. Refactor Adım 4'te app.py'den taşındı.
Takip önizleme uçları (api/takip.py) kaldırılınca yalnızca onların kullandığı yardımcılar da silindi (2026-11-06)."""
from pathlib import Path


def takip_yol(metin):
    return Path(str(metin or "").strip().strip('"').strip("'"))
