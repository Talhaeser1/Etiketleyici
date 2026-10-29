"""Takip önizleme işi: ayar temizliği, model etiketleri, yol doğrulama, işçinin izlenmesi ve kıyas resmi verisi.
Refactor Adım 4'te app.py'den taşındı."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import COKME_KODLARI
from backend.depolama.calisma import takip_dizini
from backend.servisler.ayarlar import TAKIP_AYAR_SINIR
from backend.utils import ortak as O


def takip_ayar_temizle(ham):
    cikti = {}
    for k, (tur, alt, ust) in TAKIP_AYAR_SINIR.items():
        if k not in (ham or {}):
            continue
        v = ham[k]
        if tur is bool:
            cikti[k] = bool(v)
            continue
        if tur is str:
            if v not in alt:
                raise ValueError(f"'{k}' şunlardan biri olmalı: {', '.join(alt)}.")
            cikti[k] = v
            continue
        try:
            v = tur(v)
        except (TypeError, ValueError):
            raise ValueError(f"'{k}' sayı olmalı.")
        if not alt <= v <= ust:
            raise ValueError(f"'{k}' {alt} ile {ust} arasında olmalı.")
        cikti[k] = v
    return cikti


def takip_model_etiketleri():
    """Senin kontrol edip kaydetmediğin model etiketlerinin kök adları (M listesi). Salt okunur.
    Bunlar 'doğru etiket' sayılmaz; önizlemede referans alınmaz. Kaydedince (ya da D ile onaylayınca) listeden çıkarlar."""
    return {Path(a).stem for a in st.DURUM.get("model_etiket", [])}


def takip_yol(metin):
    return Path(str(metin or "").strip().strip('"').strip("'"))


def takip_kontrol():
    """Biten süreci temizler; sonuç yazamadan ölmüşse hata sonucu yazar. Sunucu kilidi tutulurken çağrılır."""
    p = st.TAKIP["proc"]
    if p is None or p.poll() is None:
        return
    try:
        st.TAKIP["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = takip_dizini(st.TAKIP["id"])
    if not (d / "sonuc.json").exists():
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')})."})
    st.TAKIP.update(proc=None, id=None, log=None)


def _kiyas_satirlari(jid):
    if jid not in st._KIYAS:
        kok = Path((O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("cikti", ""))
        j = O.json_oku(kok / "analiz" / "bbox_hareketleri.json", {}) or {}
        st._KIYAS.clear()   # bellekte tek iş tut
        st._KIYAS[jid] = {"satirlar": {(r["kare"], r["iz"]): r for r in j.get("satirlar", [])},
                       "kare_boyutu": j.get("kare_boyutu_px"), "orijinal": j.get("orijinal_boyut_px")}
    return st._KIYAS[jid]


def _video_karesi(yol, no):
    import cv2

    cap = cv2.VideoCapture(str(yol))
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(no))
    ok, img = cap.read()
    cap.release()
    return img if ok else None
