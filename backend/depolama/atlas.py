"""Üretilmiş Atlas sayfalarının statik klasöre göre güvenli yol seçimi."""
from pathlib import Path


def atlas_dosyasi(kok, tur, ad=None) -> str | None:
    """Var olan Atlas HTML dosyasının `kok` altındaki göreli yolunu döndür."""
    atlas = Path(kok) / "sayfalar" / "al-lab-atlas"
    if tur in {"makaleler", "ozgun"}:
        dosya = atlas / f"{tur}.html"
        return dosya.relative_to(kok).as_posix() if dosya.is_file() else None
    if tur == "makale":
        if type(ad) is not int or not 1 <= ad <= 99:
            return None
        ad = f"{ad:02d}"
    elif tur != "ders" or not isinstance(ad, str):
        return None
    dizin = atlas / tur
    for dosya in dizin.glob("*.html"):
        if dosya.stem == ad and dosya.is_file():
            return dosya.relative_to(kok).as_posix()
    return None
