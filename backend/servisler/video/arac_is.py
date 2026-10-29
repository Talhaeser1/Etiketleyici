"""Video araçları işi: işçinin izlenmesi ve yasak çıktı yolu kontrolü.
Refactor Adım 4'te app.py'den taşındı."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.depolama.calisma import arac_dizini
from backend.utils import ortak as O


def arac_kontrol():
    p = st.ARAC["proc"]
    if p is None or p.poll() is None:
        return
    try:
        st.ARAC["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = arac_dizini(st.ARAC["id"])
    if not (d / "sonuc.json").exists():
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı (kod {p.returncode})."})
    st.ARAC.update(proc=None, id=None, log=None)


def _yasak_yol_mu(yol):
    yr = Path(yol).resolve()
    for k, ad in ((st.CFG["labels"], "etiket klasörünün"), (st.CFG["images"], "veri setinin (images)")):
        kr = Path(k).resolve()
        if yr == kr or kr in yr.parents:
            return f"Çıktı {ad} içinde olamaz: bu araç etiketlere ve veri setine dokunmaz."
    return None
