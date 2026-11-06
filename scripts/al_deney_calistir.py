"""Sunucusuz, kopya üzerinde aktif öğrenme deneyi."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.servisler.aktif_ogrenme.deney import is_kur
from backend.isciler.al_deney import calistir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", required=True)
    ap.add_argument("--on-ayar", choices=("duman", "kisa", "tam"), default="duman")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--sure-siniri", type=int, default=0, help="Saniye; 0 sınırsız")
    args = ap.parse_args()
    job = is_kur(args.veri, args.cikti, args.on_ayar, sure_siniri_sn=args.sure_siniri)
    sonuc = calistir(job)
    print(f"{sonuc['durum']}: {sonuc['sure_sn']} saniye; {args.cikti}")
    return 0 if sonuc["durum"] == "tamam" else 1


if __name__ == "__main__":
    raise SystemExit(main())
