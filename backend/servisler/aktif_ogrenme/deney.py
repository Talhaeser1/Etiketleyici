"""Deney ayarları, iş kurma ve eşli karşılaştırma. Flask/durum yüklemez."""
from pathlib import Path

import numpy as np

from backend.depolama.deney import kaynak_oku
from backend.utils import ortak as O
from backend.servisler.aktif_ogrenme.oncelik import varsayilan_agirliklar

KOLLAR = ["rastgele", "aktif", "tipik", "kapsama", "ppal", "dks", "ots", "oss", "tipik_dino"]
ON_AYAR = {"duman": {"tekrar": 1, "kollar": KOLLAR[:2], "epoch": 3},
           "kisa": {"tekrar": 3, "kollar": KOLLAR[:5], "epoch": 15},
           "tam": {"tekrar": 3, "kollar": KOLLAR, "epoch": 25}}


def bolumle(adlar, tampon=10):
    test = [a for a in adlar if a.startswith("test1_")]
    if test:
        return [a for a in adlar if a not in set(test)], test, []
    n = max(1, int(np.ceil(len(adlar)*.15)))
    sinir = len(adlar)-n
    return adlar[:max(0, sinir-tampon)], adlar[sinir:], adlar[max(0, sinir-tampon):sinir]


def is_kur(veri, cikti, on_ayar="duman", **ayar):
    if on_ayar not in ON_AYAR:
        raise ValueError("Ön ayar duman, kisa veya tam olmalı.")
    kaynak, hedef = Path(veri).resolve(), Path(cikti).resolve()
    if kaynak == hedef or kaynak in hedef.parents:
        raise ValueError("Deney çıktısı kaynak klasörün dışında olmalı.")
    a = {"tohum": 100, "butce": 100, "seed": 42, "imgsz": 640, "tampon": 10,
         "conf_aday": .05, "en_fazla_kutu": 100, "ppal_havuz": 4, "kapsama_derece": 20,
         "oncelik_agirlik": varsayilan_agirliklar(),
         "model": str(Path(__file__).resolve().parents[3] / "yolov8n.pt"),
         "sure_siniri_sn": 0, **ON_AYAR[on_ayar], **ayar}
    for k in ("tohum", "butce", "tekrar", "epoch", "imgsz"):
        if isinstance(a[k], bool) or int(a[k]) != float(a[k]) or int(a[k]) < 1:
            raise ValueError(f"{k} pozitif tam sayı olmalı.")
        a[k] = int(a[k])
    for k in ("seed", "tampon", "sure_siniri_sn"):
        if isinstance(a[k], bool) or int(a[k]) != float(a[k]) or int(a[k]) < 0:
            raise ValueError(f"{k} negatif olmayan tam sayı olmalı.")
        a[k] = int(a[k])
    if not a["kollar"] or len(set(a["kollar"])) != len(a["kollar"]) or any(k not in KOLLAR for k in a["kollar"]):
        raise ValueError("Geçersiz deney kolları.")
    images, labels, adlar, siniflar = kaynak_oku(kaynak)
    havuz, test, tampon = bolumle(adlar, int(a["tampon"]))
    if len(havuz) < a["tohum"] + a["butce"]:
        raise ValueError("Tohum ve bütçe için yeterli etiketli havuz karesi yok.")
    hedef.mkdir(parents=True, exist_ok=False)
    job = {"cikti": str(hedef), "images": str(images), "labels": str(labels), "adlar": adlar,
           "siniflar": siniflar, "havuz": havuz, "test": test, "tampon": tampon, "ayar": a, "on_ayar": on_ayar}
    O.json_yaz(hedef / "is.json", job)
    return job


def ozetle(satirlar):
    sonuc = {}
    taban = {s["tekrar"]: s["map5095"] for s in satirlar if s["kol"] == "rastgele"}
    for kol in dict.fromkeys(s["kol"] for s in satirlar):
        ss = [s for s in satirlar if s["kol"] == kol]
        veri = {}
        for metrik in ("map50", "map5095"):
            x = [s[metrik] for s in ss]
            veri[metrik] = {"ortalama": float(np.mean(x)), "std": float(np.std(x, ddof=1)) if len(x)>1 else None}
        fark = [s["map5095"]-taban[s["tekrar"]] for s in ss if s["tekrar"] in taban]
        ort = float(np.mean(fark)) if fark else None
        std = float(np.std(fark, ddof=1)) if len(fark)>1 else None
        veri["esli_fark"] = {"ortalama": ort, "std": std,
                              "yorum": "ayırt edilemedi" if std is None or abs(ort) <= 2*std else
                              ("rastgeleden yüksek" if ort > 0 else "rastgeleden düşük")}
        sonuc[kol] = veri
    return sonuc


def grafik_yaz(satirlar, yol):
    """Tekrar noktaları ve ortalama ± örnek standart sapması; yalnız dosya üretir."""
    if not satirlar:
        return
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(8, 4), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    kollar = list(dict.fromkeys(s["kol"] for s in satirlar))
    for i, kol in enumerate(kollar):
        x = [s["map5095"] for s in satirlar if s["kol"] == kol]
        ax.scatter([i]*len(x), x)
        ax.errorbar(i, np.mean(x), yerr=np.std(x, ddof=1) if len(x)>1 else 0, capsize=5, color="black")
    ax.set(xticks=range(len(kollar)), xticklabels=kollar, ylabel="mAP50-95", title="Tekrarlar ve ortalama ± std")
    fig.savefig(yol, dpi=150)


class DeneyIsleri:
    """Sunucunun süreç sahibi; işçinin içine aktarılmaz."""
    def __init__(self, kok):
        self.kok = Path(kok)
        self.proc = None
        self.jid = None

    def calisiyor(self):
        return self.proc is not None and self.proc.poll() is None

    def dizin(self, jid):
        import re
        if not re.fullmatch(r"[0-9-]{8,30}", jid) or not (self.kok / jid / "is.json").is_file():
            raise FileNotFoundError("Deney bulunamadı.")
        return self.kok / jid

    def baslat(self, veri, on_ayar, ayar):
        import datetime
        import os
        import subprocess
        import sys
        if self.calisiyor():
            raise RuntimeError("Bir deney zaten çalışıyor.")
        jid = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        d = self.kok / jid
        is_kur(veri, d, on_ayar, **ayar)
        with (d / "log.txt").open("w", encoding="utf-8") as log:
            self.proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.al_deney", "--is", str(d / "is.json")],
                                         cwd=str(Path(__file__).resolve().parents[3]), stdout=log, stderr=subprocess.STDOUT,
                                         env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"))
        self.jid = jid
        return jid
