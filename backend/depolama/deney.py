"""Deney kopyası ve kayıt yolları. Kaynak dosyalar yalnız okunur."""
import hashlib
import shutil
from pathlib import Path

from backend.utils import ortak as O


def kaynak_oku(veri):
    kok = Path(veri).resolve()
    images = kok / "images" if (kok / "images").is_dir() else kok
    labels = kok / "labels" if (kok / "labels").is_dir() else kok
    adlar = O.dogal_sirala(p.name for p in images.iterdir()
                          if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp")
                          and (labels / (p.stem + ".txt")).is_file())
    sinif_yol = next((p for p in (kok / "classes.txt", labels / "classes.txt") if p.is_file()), None)
    if not sinif_yol:
        raise ValueError("classes.txt bulunamadı.")
    siniflar = [s.strip() for s in sinif_yol.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    if not siniflar:
        raise ValueError("Sınıf listesi boş.")
    return images, labels, adlar, siniflar


def kopyala(images, labels, adlar, hedef, kontrol):
    hedef = Path(hedef)
    for alt in ("images", "kahin"):
        (hedef / alt).mkdir(parents=True, exist_ok=False)
    ozet = hashlib.sha256()
    for ad in adlar:
        kontrol()
        for kaynak, cikti in ((images / ad, hedef / "images" / ad),
                              (labels / (Path(ad).stem + ".txt"), hedef / "kahin" / (Path(ad).stem + ".txt"))):
            shutil.copy2(kaynak, cikti)
            with cikti.open("rb") as f:
                for blok in iter(lambda: f.read(1024*1024), b""):
                    ozet.update(blok)
    return ozet.hexdigest()


def etiket_ac(kok, adlar, hedef):
    hedef = Path(hedef)
    hedef.mkdir(parents=True, exist_ok=False)
    for ad in adlar:
        isim = Path(ad).stem + ".txt"
        shutil.copy2(Path(kok) / "kahin" / isim, hedef / isim)
