"""Sunucusuz, kopya üzerinde aktif öğrenme deneyi."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.servisler.aktif_ogrenme.deney import is_kur, ON_AYAR
from backend.isciler.al_deney import calistir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", required=True)
    ap.add_argument("--on-ayar", choices=tuple(ON_AYAR), default="duman")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--sure-siniri", type=int, default=0, help="Saniye; 0 sınırsız")
    ap.add_argument("--kollar", help="Virgülle ayrılmış deney kolları")
    ap.add_argument("--tekrar", type=int)
    ap.add_argument("--epoch", type=int)
    ap.add_argument("--tur", type=int)
    ap.add_argument("--tekil", action=argparse.BooleanOptionalAction, default=None,
                    help="Benzer havuz karelerini ayıkla; --no-tekil ile kapat")
    args = ap.parse_args()
    ayar = {k: v for k in ("tekrar", "epoch", "tur", "tekil") if (v := getattr(args, k)) is not None}
    if args.kollar is not None:
        ayar["kollar"] = [k.strip() for k in args.kollar.split(",")]
    job = is_kur(args.veri, args.cikti, args.on_ayar, sure_siniri_sn=args.sure_siniri, **ayar)
    sonuc = calistir(job)
    print(f"{sonuc['durum']}: {sonuc['sure_sn']} saniye; {args.cikti}")
    return 0 if sonuc["durum"] == "tamam" else 1


if __name__ == "__main__":
    raise SystemExit(main())
