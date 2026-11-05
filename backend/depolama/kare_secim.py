"""Seçim işlerinin vektör önbelleği ve yeniden üretim günlüğü (Flask yok)."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np


def icerik_ozeti(yol, iptal=None):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(4 * 1024 * 1024), b""):
            if iptal:
                iptal()
            h.update(parca)
    return h.hexdigest()


class VektorOnbellek:
    def __init__(self, kok, video_sha, model_bilgisi):
        anahtar = json.dumps({"video": video_sha, "model": model_bilgisi, "surum": 1}, sort_keys=True)
        self.kok = Path(kok) / hashlib.sha256(anahtar.encode()).hexdigest()
        self.kok.mkdir(parents=True, exist_ok=True)
        (self.kok / "kimlik.json").write_text(anahtar, encoding="utf-8")

    def oku(self, no):
        try:
            x = np.load(self.kok / f"{no:08d}.npy", allow_pickle=False)
            return x if x.ndim == 1 and x.size and np.isfinite(x).all() else None
        except (OSError, ValueError, EOFError):
            return None

    def yaz(self, no, vektor):
        yol = self.kok / f"{no:08d}.npy"
        tmp = yol.with_suffix(".tmp")
        with tmp.open("wb") as f:
            np.save(f, np.asarray(vektor, dtype=np.float32), allow_pickle=False)
        os.replace(tmp, yol)


def gunluk_yaz(yol, kayit):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
