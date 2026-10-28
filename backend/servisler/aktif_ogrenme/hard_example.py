"""Hard Example Mining: modelin zorlandığı görüntüleri bulur."""
from typing import Dict, List, Any


def hard_example_bul(tahminler: Dict[str, Any], gercekler: Dict[str, Any],
                     conf_esik: float = 0.5, iou_esik: float = 0.5) -> List[Dict[str, Any]]:
    """Tahmin ve gerçek etiketlerden zor örnekleri çıkarır.

    Kategoriler:
    - düşük confidence (model kararsız)
    - kaçırılan nesne (false negative)
    - yanlış tahmin (false positive)
    """
    sonuc = []
    for ad, tah in (tahminler or {}).items():
        ger = gercekler.get(ad) if isinstance(gercekler, dict) else None
        # tahmin: {kutular, skorlar, siniflar} veya liste
        kutular = tah.get("kutular") if isinstance(tah, dict) else tah
        skorlar = tah.get("skorlar", []) if isinstance(tah, dict) else []
        # düşük confidence
        for i, s in enumerate(skorlar or []):
            if s is not None and float(s) < conf_esik:
                sonuc.append({"görüntü": ad, "tür": "düşük_confidence",
                              "güven": float(s), "neden": "Model bu tahminde kararsız."})
        # kaçırılan: gerçek var ama tahmin yok
        g_kutular = (ger.get("kutular") if isinstance(ger, dict) else ger) or []
        if len(g_kutular) > 0 and (not kutular or len(kutular) == 0):
            sonuc.append({"görüntü": ad, "tür": "kaçırılan_nesne",
                          "neden": "Gerçek nesne var ama model hiç bulamadı (FN)."})
        # false positive: tahmin var ama gerçek yok
        if (kutular and len(kutular) > 0) and (not g_kutular or len(g_kutular) == 0):
            sonuc.append({"görüntü": ad, "tür": "yanlış_tahmin",
                          "neden": "Model nesne dedi ama gerçek etiket yok (FP)."})
    # tekrarları azalt (aynı görüntü birden fazla kategori)
    return sonuc


def zor_ornekleri_kaydet(liste: List[Dict[str, Any]], yol) -> None:
    import json
    Path = __import__("pathlib").Path
    p = Path(yol)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(liste, ensure_ascii=False, indent=2), encoding="utf-8")