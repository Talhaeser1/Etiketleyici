"""Model ve veri kalitesi analiz yardımcıları (modüler, mevcut sisteme dokunmaz)."""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional


def veri_kalite_analizi(images_klasoru, labels_klasoru=None) -> Dict[str, Any]:
    """Dataset kalite kontrolü: etiketsiz, bozuk txt, geçersiz koordinat, çok küçük/büyük kutular, sınıf dengesi."""
    images = Path(images_klasoru)
    labels = Path(labels_klasoru) if labels_klasoru else images
    IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    toplam = 0
    etiketli = 0
    bozuk = 0
    sinif_dagilimi: Dict[str, int] = {}
    sorunlar: List[str] = []
    cok_kucuk = 0
    cok_buyuk = 0
    gecersiz_koord = 0
    try:
        adlar = [e.name for e in images.iterdir() if e.is_file() and e.suffix.lower() in IMG_EXTS]
    except OSError:
        adlar = []
    for ad in adlar:
        toplam += 1
        img_p = images / ad
        lbl_p = labels / (Path(ad).stem + ".txt")
        if not lbl_p.exists():
            sorunlar.append(f"{ad}: etiket yok")
            continue
        etiketli += 1
        try:
            satirlar = lbl_p.read_text(encoding="utf-8").splitlines()
        except Exception as e:
            bozuk += 1
            sorunlar.append(f"{ad}: etiket okunamadı ({e})")
            continue
        for satir in satirlar:
            p = satir.split()
            if len(p) != 5:
                bozuk += 1
                sorunlar.append(f"{ad}: bozuk satır '{satir}'")
                continue
            try:
                c = int(float(p[0]))
                cx, cy, w, h = (float(x) for x in p[1:])
            except ValueError:
                bozuk += 1
                sorunlar.append(f"{ad}: sayısal hata '{satir}'")
                continue
            if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1):
                gecersiz_koord += 1
                sorunlar.append(f"{ad}: geçersiz koordinat '{satir}'")
                continue
            if w * h < 0.0001:
                cok_kucuk += 1
            if w * h > 0.9:
                cok_buyuk += 1
            sinif_dagilimi[str(c)] = sinif_dagilimi.get(str(c), 0) + 1
    return {
        "toplam": toplam,
        "etiketli": etiketli,
        "etiketsiz": toplam - etiketli,
        "bozuk": bozuk,
        "gecersiz_koordinat": gecersiz_koord,
        "cok_kucuk": cok_kucuk,
        "cok_buyuk": cok_buyuk,
        "sinif_dagilimi": sinif_dagilimi,
        "sorun_sayisi": len(sorunlar),
        "sorunlar": sorunlar[:50],
    }


def performans_analizi(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Metriklerden performans özeti ve sınıf bazlı analiz."""
    m = metrics or {}
    sinif = m.get("sinif") or m.get("sinif_bazli") or {}
    per_class = {}
    for k, v in (sinif.items() if isinstance(sinif, dict) else []):
        per_class[str(k)] = {
            "precision": v.get("p") if isinstance(v, dict) else v.get("precision"),
            "recall": v.get("r") if isinstance(v, dict) else v.get("recall"),
            "ap50": v.get("ap50") if isinstance(v, dict) else v.get("mAP50"),
        }
    p = m.get("p") or m.get("precision")
    r = m.get("r") or m.get("recall")
    f1 = None
    if p is not None and r is not None and (p + r) > 0:
        f1 = 2 * p * r / (p + r)
    return {
        "precision": p,
        "recall": r,
        "f1": f1,
        "map50": m.get("map50") or m.get("mAP50"),
        "map95": m.get("map5095") or m.get("mAP50-95") or m.get("mAP50_95"),
        "per_class": per_class,
    }


def iyilestirme_onerileri(metrics: Dict[str, Any]) -> List[str]:
    """Metriklere göre otomatik iyileştirme önerileri."""
    pa = performans_analizi(metrics)
    oneriler = []
    r = pa.get("recall")
    p = pa.get("precision")
    m50 = pa.get("map50")
    if r is not None and r < 0.7:
        oneriler.append("Recall düşük: daha fazla örnek ekle, epoch artır, augmentation azalt.")
    if p is not None and p < 0.7:
        oneriler.append("Precision düşük: label kalitesini kontrol et, confidence threshold değiştir.")
    if m50 is not None and m50 < 0.7:
        oneriler.append("mAP50 düşük: veri çeşitliliğini artır, model boyutunu büyüt (YOLO11s/m).")
    if not oneriler:
        oneriler.append("Performans iyi görünüyor; ince ayar (lr, augmentation) ile iyileştirilebilir.")
    # sınıf bazlı
    for cls, v in (pa.get("per_class") or {}).items():
        if isinstance(v, dict):
            if (v.get("recall") or 0) < 0.6:
                oneriler.append(f"Sınıf {cls}: recall düşük, daha fazla örnek ekle.")
            if (v.get("precision") or 0) < 0.6:
                oneriler.append(f"Sınıf {cls}: precision düşük, etiket kalitesini kontrol et.")
    return oneriler


def hata_analizi_ozet(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Hata analizi özeti (false positive/negative tahminleri)."""
    # Gerçek hata analizi test tahminleri gerektirir; burada metrik tabanlı özet.
    pa = performans_analizi(metrics)
    p = pa.get("precision") or 0
    r = pa.get("recall") or 0
    fp_orani = 1 - p
    fn_orani = 1 - r
    return {
        "false_positive_orani": round(fp_orani, 3),
        "false_negative_orani": round(fn_orani, 3),
        "yorum": "FP: model nesne dedi ama yanlış; FN: gerçek nesneyi kaçırdı.",
    }