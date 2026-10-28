"""SAHI kullanım önerisi analizi."""
from typing import Dict, Any


def sahi_onerisi(goruntu_genislik, goruntu_yukseklik, kucuk_nesne_orani=0.0) -> Dict[str, Any]:
    """Görüntü çözünürlüğü ve küçük nesne oranına göre SAHI önerisi."""
    alan = goruntu_genislik * goruntu_yukseklik
    oner = False
    nedenler = []
    if alan >= 1920 * 1080:
        oner = True
        nedenler.append("Büyük çözünürlük (>=1080p).")
    if alan >= 3840 * 2160:
        oner = True
        nedenler.append("4K/8K görüntü.")
    if kucuk_nesne_orani and kucuk_nesne_orani > 0.3:
        oner = True
        nedenler.append("Küçük nesne oranı yüksek.")
    if not oner:
        nedenler.append("Normal YOLO yeterli.")
    return {"sahi_onerilir": oner, "nedenler": nedenler}