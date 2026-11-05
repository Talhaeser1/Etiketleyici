"""Eğitilmiş bir .pt dosyasını mevcut model kütüphanesine kaydet ve aktif seç.

Kullanım: python scripts/aktif_model_sec.py MODEL.pt CALISMA_KLASORU
Bu işlem eğitim veya tahmin başlatmaz.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.cekirdek import durum as st
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model import model_kutuphane as MK


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", type=Path)
    ap.add_argument("calisma", type=Path)
    ap.add_argument("--imgsz", type=int, default=None,
                    help="Modelin girdi boyutu. Verilmezse eğitimin args.yaml'ındaki değer (o da yoksa 640) kullanılır.")
    args = ap.parse_args()
    st.CFG["calisma"] = args.calisma
    m = MK.ekle(args.calisma / "modeller", args.model, ad=args.model.parent.name + "/best.pt",
                imgsz=args.imgsz, genislik=0, uygulama_siniflari=["insan", "tasit"])
    secili = AKTIF.sec("kutuphane", m["kimlik"])
    print(f"Aktif model: {secili['ad']} | {secili['yol']}")


if __name__ == "__main__":
    main()
