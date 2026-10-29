"""Yerel dosya / klasör seçme pencereleri (tkinter ayrı süreçte açılır). Refactor Adım 4'te app.py'den taşındı."""
import os
import subprocess
import sys


def _klasor_penceresi(baslik):
    """Windows dosya gezgininden klasör seçtirir; UTF-8 güvenli (Türkçe karakter, boşluk).
    Seçilirse tam yolu, iptal edilirse boş string döner."""
    kod = ("import tkinter as tk; from tkinter import filedialog; "
           f"r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
           f"print(filedialog.askdirectory(title={str(baslik)!r})); r.destroy()")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True,
                       encoding="utf-8", timeout=180, env=env)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "Klasör seçilemedi").strip())
    return (p.stdout or "").strip().strip('"')


def _dosya_penceresi(baslik, turler):
    """Dosya seçtirir (tkinter ayrı süreçte: Flask iş parçacığında Tk açmak Windows'ta donma/çökme yapar).
    turler: [(ad, "*.jpg *.png"), ...]. Seçilirse tam yol, iptal edilirse boş string."""
    kod = ("import tkinter as tk; from tkinter import filedialog; "
           f"r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
           f"print(filedialog.askopenfilename(title={str(baslik)!r}, filetypes={list(turler)!r})); r.destroy()")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True,
                       encoding="utf-8", timeout=180, env=env)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "Dosya seçilemedi").strip())
    return (p.stdout or "").strip().strip('"')
