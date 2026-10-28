"""Etiket kalite kontrol yardımcıları."""
from typing import List, Dict, Any


def kutu_kalite_kontrol(boxes, img_w, img_h) -> List[str]:
    """Kutuları kontrol eder, uyarı listesi döner."""
    uyari = []
    if not boxes:
        return uyari
    # duplicate tespiti (IoU yüksek)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            # boxes dict: cx,cy,w,h,cls
            def to_xy(bx):
                cx, cy, w, h = bx["cx"], bx["cy"], bx["w"], bx["h"]
                return (cx - w/2, cy - h/2, cx + w/2, cy + h/2)
            ax1, ay1, ax2, ay2 = to_xy(a)
            bx1, by1, bx2, by2 = to_xy(b)
            ix = max(0, min(ax2, bx2) - max(ax1, bx1))
            iy = max(0, min(ay2, by2) - max(ay1, by1))
            kes = ix * iy
            alan_a = (ax2 - ax1) * (ay2 - ay1)
            alan_b = (bx2 - bx1) * (by2 - by1)
            bir = alan_a + alan_b - kes
            iou = kes / bir if bir > 0 else 0
            if iou > 0.9 and a.get("cls") == b.get("cls"):
                uyari.append("Aynı nesne iki kez çizilmiş olabilir (yüksek IoU).")
    for b in boxes:
        cx, cy, w, h = b["cx"], b["cy"], b["w"], b["h"]
        if cx < 0 or cy < 0 or cx > 1 or cy > 1:
            uyari.append("Kutu görüntü dışında (cx/cy).")
        if w <= 0 or h <= 0:
            uyari.append("Sıfır boyutlu kutu.")
        if w > 1 or h > 1:
            uyari.append("Kutu görüntü dışına taşıyor (w/h).")
        oran = w * h
        if oran < 0.001:
            uyari.append(f"Bu kutu görüntünün %{oran*100:.3f}'i kadar, kontrol edin.")
        if b.get("cls") is None:
            uyari.append("Geçersiz sınıf.")
    return uyari