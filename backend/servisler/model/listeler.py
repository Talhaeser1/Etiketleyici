"""Eğitim turlarından çıkan modellerin listesi (video ve takip sayfalarındaki model seçimi için).
Refactor Adım 4'te app.py'den taşındı."""
from backend.depolama.calisma import calisma
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar


def model_listesi():
    """Başarılı turların model dosyaları (yeniden eskiye)."""
    cikti = []
    for t in reversed(basarili_turlar()):
        agirlik = sorted(calisma("turlar", f"tur_{t['tur']:03d}").glob("egitim*/weights/best.pt"))
        if agirlik:
            cikti.append({"tur": t["tur"], "map50": t.get("map50"), "map5095": t.get("map5095"),
                          "tam_kare": t.get("tam_kare", False), "imgsz": t.get("imgsz") or t.get("parca", 640),
                          "genislik": t.get("genislik", 0), "etiketli": t.get("etiketli"), "agirlik": str(agirlik[-1]), "dis": t.get("dis")})
    return cikti
