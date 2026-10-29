"""Sınıf listesi (classes.txt) ve sınıf renkleri dosyasının okunup yazılması. Refactor Adım 4'te app.py'den taşındı."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.utils import ortak as O


def read_classes():
    f = st.CFG.get("classes")
    if not f:
        # Veri kümesi henüz seçilmedi; geçici varsayılanlar dosya oluşturmaz.
        return ["insan", "tasit"]
    f = Path(f)
    if not f.exists():
        f.write_text("insan\ntasit\n", encoding="utf-8")
    return [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


# classes.txt YOLO biçiminde kalır (satır sırası = sınıf numarası); etiket dosyalarına dokunulmaz.
# Renkler classes.txt'ye yazılamayacağı için çalışma klasöründeki sinif_renkleri.json'da tutulur.
def sinif_renkleri():
    return O.json_oku(calisma("sinif_renkleri.json"), {}) or {}


def sinif_dosyasi_yaz(adlar):
    """Önce yedek, sonra atomik yazım. (Varsayılan 'insan/tasit' listesi dosya yoksa read_classes tarafından yazılır.)"""
    f = Path(st.CFG["classes"])
    O.sinif_yedekle(f, calisma("yedek"))
    O.metin_yaz(f, "\n".join(adlar) + "\n")
