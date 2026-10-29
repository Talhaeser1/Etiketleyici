"""Çalışma klasörü (calisma/) içindeki yolların hesabı. Refactor Adım 4'te app.py'den taşındı."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE


def calisma(*p):
    # Web arayüzü veri kümesi seçilmeden de açılabilir. Bu durumda çalışma
    # yolu uygulama klasörü altındaki varsayılan konumdur.
    return Path(st.CFG.get("calisma") or BASE / "calisma").joinpath(*p)


def video_dizini(vid=None):
    kok = calisma("video_test")
    return kok / vid if vid else kok


def ve_dizini(jid=None):
    kok = calisma("video_etiket", "isler")
    return kok / jid if jid else kok


def takip_dizini(jid=None):
    kok = calisma("takip_onizleme", "isler")
    return kok / jid if jid else kok


def arac_dizini(jid=None):
    kok = calisma("araclar", "isler")
    return kok / jid if jid else kok


def _tur_dizini(tur):
    return calisma("turlar", f"tur_{int(tur):03d}")
