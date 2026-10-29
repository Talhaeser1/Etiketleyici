"""Veri setindeki görüntü dosyalarının listesi ve bulunması. Refactor Adım 4'te app.py'den taşındı."""
import os
import time
from pathlib import Path

from flask import abort

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.utils import ortak as O


def goruntu_adlari():
    simdi = time.time()
    if simdi - st._ONB["zaman"] > 3:
        try:
            images = Path(st.CFG.get("images") or BASE / "images")
            adlar = [e.name for e in os.scandir(images)
                     if os.path.splitext(e.name)[1].lower() in O.IMG_EXTS and e.is_file()]
        except OSError:
            adlar = []
        st._ONB["adlar"] = O.dogal_sirala(adlar)
        st._ONB["zaman"] = simdi
    return st._ONB["adlar"]


def find_image(name):
    images = st.CFG.get("images")
    if not images:
        abort(404)
    images = Path(images)
    p = images / name
    if p.parent != images or p.suffix.lower() not in O.IMG_EXTS or not p.exists():
        abort(404)
    return p
