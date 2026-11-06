"""SAHI doğruluk ölçümü (v5.15, opsiyonel): tahminleri YOLO etiketleriyle karşılaştırır.

Kutu sayısı tek başına doğruluk değildir: SAHI daha çok kutu bulur ama bunların bir kısmı yanlış alarm olabilir.
Görüntünün etiketi varsa normal tahmin ve SAHI ayrı ayrı eşleştirilir:
  doğru (TP)  : etiketle aynı sınıfta ve IoU >= eşik olan tahmin (her etiket en fazla bir tahminle eşleşir)
  yanlış (FP) : hiçbir etiketle eşleşmeyen tahmin
  kaçan (FN)  : hiçbir tahminle eşleşmeyen etiket
Boyut grupları COCO tanımıyla, orijinal piksel alanına göre: küçük < 32², orta < 96², büyük >= 96².
"""
from pathlib import Path
from typing import Dict, Any, List, Optional

BOYUTLAR = ("kucuk", "orta", "buyuk")


def boyut_grubu(kutu) -> str:
    alan = max(0.0, kutu["x2"] - kutu["x1"]) * max(0.0, kutu["y2"] - kutu["y1"])
    if alan < 32 * 32:
        return "kucuk"
    if alan < 96 * 96:
        return "orta"
    return "buyuk"


def etiket_yolu_bul(goruntu: Path, etiket_klasoru: Optional[Path] = None) -> Optional[Path]:
    """Görüntünün YOLO .txt etiketini arar: verilen klasör → görüntünün yanı → images/ yerine labels/."""
    goruntu = Path(goruntu)
    ad = goruntu.stem + ".txt"
    adaylar = []
    if etiket_klasoru:
        adaylar.append(Path(etiket_klasoru) / ad)
    adaylar.append(goruntu.with_suffix(".txt"))
    parcalar = list(goruntu.parent.parts)
    for i in range(len(parcalar) - 1, -1, -1):   # en yakın 'images' klasörü 'labels' olur
        if parcalar[i].lower() == "images":
            adaylar.append(Path(*parcalar[:i], "labels", *parcalar[i + 1:]) / ad)
            break
    for p in adaylar:
        if p.is_file():
            return p
    return None


def etiket_oku(yol: Path, W: int, H: int) -> List[Dict[str, Any]]:
    """YOLO etiketini piksel kutularına çevirir. Kutu (5 değer) ve poligon (segmentasyon) satırlarını okur."""
    kutular = []
    try:
        satirlar = Path(yol).read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return kutular
    for satir in satirlar:
        p = satir.split()
        if len(p) < 5:
            continue
        try:
            cls = int(float(p[0]))
            v = [float(x) for x in p[1:]]
        except ValueError:
            continue
        if len(v) == 4:
            xc, yc, w, h = v
            x1, y1, x2, y2 = xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2
        elif len(v) >= 6 and len(v) % 2 == 0:
            xs, ys = v[0::2], v[1::2]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
        else:
            continue
        kutular.append({"x1": x1 * W, "y1": y1 * H, "x2": x2 * W, "y2": y2 * H, "cls": cls, "score": 1.0})
    return kutular


def _iou(a, b):
    ix = max(0.0, min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]))
    iy = max(0.0, min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]))
    kes = ix * iy
    bir = (a["x2"] - a["x1"]) * (a["y2"] - a["y1"]) + (b["x2"] - b["x1"]) * (b["y2"] - b["y1"]) - kes
    return kes / bir if bir > 0 else 0.0


def bos_sayac() -> Dict[str, Any]:
    return {"tp": 0, "fp": 0, "fn": 0, "boyut": {b: {"etiket": 0, "bulunan": 0} for b in BOYUTLAR}}


def eslestir(tahminler: List[Dict[str, Any]], gercekler: List[Dict[str, Any]], iou_esik=0.5) -> Dict[str, Any]:
    """Sınıf bazlı, skora göre açgözlü eşleştirme. Her etiket en fazla bir tahminle eşleşir."""
    sayac = bos_sayac()
    kullanildi = [False] * len(gercekler)
    for t in sorted(tahminler, key=lambda k: -k.get("score", 0.0)):
        en_iyi, en_iou = -1, iou_esik
        for j, g in enumerate(gercekler):
            if kullanildi[j] or g["cls"] != t["cls"]:
                continue
            iou = _iou(t, g)
            if iou >= en_iou:
                en_iyi, en_iou = j, iou
        if en_iyi >= 0:
            kullanildi[en_iyi] = True
            sayac["tp"] += 1
        else:
            sayac["fp"] += 1
    for j, g in enumerate(gercekler):
        grup = sayac["boyut"][boyut_grubu(g)]
        grup["etiket"] += 1
        if kullanildi[j]:
            grup["bulunan"] += 1
        else:
            sayac["fn"] += 1
    return sayac


def kutu_durumlari(tahminler, gercekler, iou_esik=0.5):
    """Özgün sıradaki tahmin ve etiketlere doğru/yanlış/kaçırılan durumunu ekler."""
    durum = ["yanlis"] * len(tahminler)
    eslesen = set()
    for i in sorted(range(len(tahminler)), key=lambda n: -tahminler[n].get("score", 0.0)):
        t = tahminler[i]
        adaylar = [(_iou(t, g), j) for j, g in enumerate(gercekler)
                    if j not in eslesen and t["cls"] == g["cls"]]
        if adaylar:
            iou, j = max(adaylar)
            if iou >= iou_esik:
                durum[i] = "dogru"
                eslesen.add(j)
    return durum, ["dogru" if j in eslesen else "kacirilan" for j in range(len(gercekler))]


def topla(hedef: Dict[str, Any], ek: Dict[str, Any]) -> Dict[str, Any]:
    for k in ("tp", "fp", "fn"):
        hedef[k] += ek[k]
    for b in BOYUTLAR:
        for k in ("etiket", "bulunan"):
            hedef["boyut"][b][k] += ek["boyut"][b][k]
    return hedef


def ozetle(sayac: Dict[str, Any]) -> Dict[str, Any]:
    """precision, recall, F1 ve boyuta göre recall ekler (0–1 arası; tanımsızsa None)."""
    tp, fp, fn = sayac["tp"], sayac["fp"], sayac["fn"]
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f1 = 2 * p * r / (p + r) if p is not None and r is not None and p + r > 0 else None
    boyut = {b: {**v, "recall": (v["bulunan"] / v["etiket"]) if v["etiket"] else None}
             for b, v in sayac["boyut"].items()}
    yuvarla = lambda x: None if x is None else round(x, 4)   # noqa: E731
    return {"tp": tp, "fp": fp, "fn": fn, "precision": yuvarla(p), "recall": yuvarla(r), "f1": yuvarla(f1),
            "boyut": {b: {**v, "recall": yuvarla(v["recall"])} for b, v in boyut.items()}}
