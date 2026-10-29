"""Video testi işi: video kimliği, meta bilgisi ve işçi sürecinin bitişinin izlenmesi.
Refactor Adım 4'te app.py'den taşındı."""
import re
import time
import zlib

from flask import abort

from backend.cekirdek import durum as st
from backend.cekirdek.config import COKME_KODLARI
from backend.depolama.calisma import video_dizini
from backend.utils import ortak as O


def _video_id(vid):
    if not vid or not re.fullmatch(r"[0-9a-z_-]{6,40}", vid):
        abort(404)
    if not video_dizini(vid).is_dir():
        abort(404)
    return vid


def video_meta_olustur(yol, ad, kopya):
    """Videonun özellikleri (OpenCV ile, kareler çözülmeden): çözünürlük, fps, kare sayısı, süre."""
    import cv2

    cap = cv2.VideoCapture(str(yol))
    if not cap.isOpened():
        return None, "Video açılamadı. Dosya bozuk olabilir ya da codec desteklenmiyor (H.264 MP4 en güvenlisi)."
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC) or 0)
    cap.release()
    kod = "".join(chr((fourcc >> 8 * i) & 0xFF) for i in range(4)).strip("\x00 ") if fourcc else ""
    vid = time.strftime("%Y%m%d-%H%M%S") + "-" + format(zlib.crc32(str(yol).encode("utf-8")) & 0xFFFF, "04x")
    d = video_dizini(vid)
    d.mkdir(parents=True, exist_ok=True)
    meta = {"id": vid, "ad": ad, "yol": str(yol), "kopya": kopya, "fps": round(fps, 3), "kare": n, "W": W, "H": H,
            "sure_sn": round(n / fps, 1) if fps else None, "codec": kod, "olusturma": round(time.time())}
    O.json_yaz(d / "meta.json", meta)
    return meta, None


def video_kontrol():
    p = st.VIDEO["proc"]
    if p is None or p.poll() is None:
        return
    try:
        st.VIDEO["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = video_dizini(st.VIDEO["id"])
    if not (d / "video_sonuc.json").exists():   # süreç sonuç yazamadan öldü (ör. yerel çökme)
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        son = []
        try:
            son = (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
        except OSError:
            pass
        O.json_yaz(d / "video_sonuc.json", {"durum": "hata", "mesaj": f"Video testi süreci kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')}).",
                                            "log_son": son})
    print(f"[Video] {st.VIDEO['id']} bitti.")
    st.VIDEO.update(proc=None, id=None, log=None)
