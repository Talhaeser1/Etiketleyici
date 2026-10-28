"""Eğitim iyileştirme önerisi sistemi."""
from typing import Dict, List, Any


def egitim_iyilestirme_raporu(metrics: Dict[str, Any],
                              veri_kalite: Dict[str, Any] = None,
                              hard_examples: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    from backend.servisler.model.model_analiz import performans_analizi, iyilestirme_onerileri
    pa = performans_analizi(metrics or {})
    oneriler = iyilestirme_onerileri(metrics or {})
    # veri kalitesine göre ek öneriler
    if veri_kalite:
        if veri_kalite.get("etiketsiz", 0) > 0:
            oneriler.append(f"{veri_kalite['etiketsiz']} etiketsiz görüntü var: etiketle veya çıkar.")
        if veri_kalite.get("cok_kucuk", 0) > 0:
            oneriler.append("Çok küçük kutular var: etiket kalitesini kontrol et.")
        if veri_kalite.get("cok_buyuk", 0) > 0:
            oneriler.append("Çok büyük kutular var: grup kutularını kontrol et.")
        dd = veri_kalite.get("sinif_dagilimi", {})
        if dd:
            vals = list(dd.values())
            if vals and (max(vals) / max(1, min(vals))) > 3:
                oneriler.append("Sınıf dengesizliği var: az olan sınıfa veri ekle.")
    # hard example önerisi
    if hard_examples:
        oneriler.append(f"{len(hard_examples)} zor örnek bulundu: bunları öncelikli etiketle.")
    return {
        "performans": pa,
        "oneriler": oneriler,
        "hard_example_sayisi": len(hard_examples or []),
    }