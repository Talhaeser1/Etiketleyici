"""Aktif öğrenme öncelik yardımcıları."""
from typing import List, Dict, Any


def oncelik_puani(kare: Dict[str, Any], baglam: Dict[str, Any] = None) -> float:
    """Kare öncelik puanı (yüksek = daha öncelikli)."""
    baglam = baglam or {}
    puan = 0.0
    # model belirsizliği
    if kare.get("kararsizlik") is not None:
        puan += float(kare["kararsizlik"]) * 0.4
    # düşük confidence
    if kare.get("conf") is not None:
        puan += (1 - float(kare["conf"])) * 0.2
    # sınıf dengesizliği (az örnek)
    sinif = kare.get("sinif")
    sayim = (baglam.get("sinif_sayim") or {}).get(str(sinif), 0)
    if sayim < 50:
        puan += 0.2
    # çeşitlilik (yeni görüntü)
    if kare.get("yeni"):
        puan += 0.1
    # hata ihtimali
    if kare.get("hata_ihtimali") is not None:
        puan += float(kare["hata_ihtimali"]) * 0.1
    return round(puan, 4)


def oncelikli_sirala(kareler: List[Dict[str, Any]], baglam: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    return sorted(kareler, key=lambda k: -oncelik_puani(k, baglam))