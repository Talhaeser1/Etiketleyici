"""Test kopyasinda 20 karelik normal/SAHI karsilastirmasi (yalniz okur)."""
import json
from pathlib import Path

from ultralytics import YOLO

from backend.servisler.model import sahi_degerlendirme as D
from backend.servisler.model.sahi_engine import normal_tahmin, sahi_tahmin
from backend.utils.ortak import goruntu_oku


def olc(veri, agirlik, adet=20):
    veri, agirlik = Path(veri), Path(agirlik)
    yollar = sorted(veri.glob("*.jpg"))
    secilen = [yollar[round(i * (len(yollar) - 1) / (adet - 1))] for i in range(adet)]
    model = YOLO(str(agirlik))
    toplam = {k: {"tp": 0, "fp": 0, "fn": 0} for k in ("normal", 480, 640, 960)}
    for no, yol in enumerate(secilen, 1):
        img = goruntu_oku(yol)
        H, W = img.shape[:2]
        etiket = D.etiket_oku(yol.with_suffix(".txt"), W, H)
        tahminler = {"normal": normal_tahmin(model, img, conf=.25)}
        for parca in (480, 640, 960):
            tahminler[parca] = sahi_tahmin(None, None, tile=parca, overlap=.2,
                                           conf=.25, imgsz=640, model_obj=model,
                                           img=img, secenek={"sinif_bazli": True})["kutular"]
        for yontem, kutular in tahminler.items():
            sayac = D.eslestir(kutular, etiket)
            for k in ("tp", "fp", "fn"):
                toplam[yontem][k] += sayac[k]
        print(json.dumps({"kare": no, "ad": yol.name, "toplam": toplam}), flush=True)
    return toplam


if __name__ == "__main__":
    import sys
    print(json.dumps(olc(sys.argv[1], sys.argv[2])), flush=True)
