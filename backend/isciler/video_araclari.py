"""
Video araçları (v4.7): VİDEO BÖLME ve KAREYE BÖLME. Etiket klasörüne ve veri setine hiçbir şey yazmaz; YOLO çalışmaz.
Yazdığı tek yer kullanıcının verdiği çıktı yolu (sunucu, etiket ve images klasörlerini reddeder).

  bol : videonun [baslangic, bitis] saniye aralığını ayrı bir video dosyası olarak kaydeder.
        ffmpeg varsa: hızlı mod yeniden kodlamadan keser (anahtar kareye yuvarlanır, saniyenin altında kayabilir),
        hassas mod H.264 ile yeniden kodlar (kare doğruluğunda). ffmpeg yoksa OpenCV ile yeniden yazılır (mp4v, ses yok).
  kare: videonun [baslangic, bitis] aralığındaki her N. kareyi resim olarak yazar: <onek>_<kare no 6 hane>.jpg
        (kare no videodaki 0 tabanlı sıra; Etiketleyici'nin ve kare_ayikla.py'nin adlandırmasıyla aynı).

Komut satırı (sunucu ayrı süreç olarak başlatır):  python video_araclari.py --is <is.json>
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

SURUM = "4.7"


class Iptal(Exception):
    pass


def video_bilgisi(yol):
    import cv2

    cap = cv2.VideoCapture(str(yol))
    if not cap.isOpened():
        raise ValueError(f"Video açılamadı: {yol}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    kare = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return {"fps": fps, "kare": kare, "W": W, "H": H, "sure_sn": kare / fps if fps else 0.0}


def onek_yap(ad):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(ad).stem) or "video"


def _durum_yazici(yol):
    son = [0.0]

    def yaz(veri, zorla=False):
        if not zorla and time.time() - son[0] < 0.5:
            return
        son[0] = time.time()
        for _ in range(20 if zorla else 1):     # Windows: rename yok, doğrudan yaz
            try:
                Path(yol).write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
                return
            except OSError:
                time.sleep(0.05)
    return yaz


# ------------------------------------------------------------------ kareye bölme
def kareye_bol(video, cikti, baslangic=0.0, bitis=None, aralik=1, bicim="jpg", kalite=95, onek=None, durum=None, iptal=None):
    """Döner: {"yazilan", "ilk_kare", "son_kare", "klasor"}. Atlanan kareler çözülmeden geçilir (grab), hızlıdır."""
    import cv2

    b = video_bilgisi(video)
    fps = b["fps"]
    ilk = max(0, int(round(float(baslangic or 0) * fps)))
    son = b["kare"] - 1 if bitis in (None, "", 0) else min(b["kare"] - 1, int(round(float(bitis) * fps)) - 1)
    if son < ilk:
        raise ValueError("Bitiş başlangıçtan önce olamaz.")
    aralik = max(1, int(aralik))
    cikti = Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    onek = onek or onek_yap(video)
    uz = ".png" if bicim == "png" else ".jpg"
    param = [cv2.IMWRITE_PNG_COMPRESSION, 3] if uz == ".png" else [cv2.IMWRITE_JPEG_QUALITY, int(kalite)]
    cap = cv2.VideoCapture(str(video))
    if ilk:
        cap.set(cv2.CAP_PROP_POS_FRAMES, ilk)
    no, yazilan, toplam, t0 = ilk, 0, (son - ilk) // aralik + 1, time.time()
    while no <= son:
        if iptal and iptal():
            raise Iptal()
        if (no - ilk) % aralik == 0:
            ok, img = cap.read()
            if not ok:
                break
            ok, buf = cv2.imencode(uz, img, param)
            buf.tofile(str(cikti / f"{onek}_{no:06d}{uz}"))      # Türkçe karakterli yollarda da çalışır
            yazilan += 1
            if durum:
                hiz = yazilan / max(time.time() - t0, 1e-6)
                durum({"asama": "kare", "asama_ad": "Kareler yazılıyor", "islenen": yazilan, "toplam": toplam,
                       "hiz": round(hiz, 1), "kalan_sn": round((toplam - yazilan) / hiz) if hiz else None})
        else:
            if not cap.grab():
                break
        no += 1
    cap.release()
    return {"yazilan": yazilan, "ilk_kare": ilk, "son_kare": min(no - 1, son), "klasor": str(cikti), "onek": onek, "uzanti": uz}


# ------------------------------------------------------------------ video bölme
def _ffmpeg_ilerleme(komut, sure, durum, iptal):
    p = subprocess.Popen(komut, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    try:
        for satir in p.stdout:
            if iptal and iptal():
                p.kill()
                raise Iptal()
            if satir.startswith("out_time_ms=") and durum and sure > 0:
                try:
                    sn = int(satir.split("=")[1]) / 1e6
                except ValueError:
                    continue
                durum({"asama": "bol", "asama_ad": "Video kesiliyor", "islenen": round(min(sn, sure), 1), "toplam": round(sure, 1), "birim": "sn"})
        p.wait()
    finally:
        if p.poll() is None:
            p.kill()
    if p.returncode != 0:
        raise RuntimeError("ffmpeg hata verdi: " + (p.stderr.read() or "")[-400:])


def video_bol(video, cikti, baslangic, bitis, hassas=False, durum=None, iptal=None):
    """Döner: {"dosya", "yontem", "sure_sn"}."""
    import cv2

    b = video_bilgisi(video)
    bas = max(0.0, float(baslangic or 0))
    bit = b["sure_sn"] if bitis in (None, "", 0) else min(float(bitis), b["sure_sn"])
    if bit <= bas:
        raise ValueError("Bitiş başlangıçtan sonra olmalı.")
    cikti = Path(cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    sure = bit - bas
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        if hassas:
            komut = [ffmpeg, "-y", "-loglevel", "error", "-progress", "pipe:1", "-ss", f"{bas:.3f}", "-i", str(video), "-t", f"{sure:.3f}",
                     "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(cikti)]
            yontem = "ffmpeg, yeniden kodlama (kare doğruluğunda)"
        else:
            komut = [ffmpeg, "-y", "-loglevel", "error", "-progress", "pipe:1", "-ss", f"{bas:.3f}", "-to", f"{bit:.3f}", "-i", str(video),
                     "-c", "copy", "-avoid_negative_ts", "make_zero", str(cikti)]
            yontem = "ffmpeg, yeniden kodlamadan (hızlı; başlangıç en yakın anahtar kareye yuvarlanır)"
        _ffmpeg_ilerleme(komut, sure, durum, iptal)
        return {"dosya": str(cikti), "yontem": yontem, "sure_sn": round(sure, 2)}
    # ffmpeg yok: OpenCV ile kare kare yeniden yaz
    ilk, son = int(round(bas * b["fps"])), int(round(bit * b["fps"])) - 1
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, ilk)
    w = cv2.VideoWriter(str(cikti), cv2.VideoWriter_fourcc(*"mp4v"), b["fps"], (b["W"], b["H"]))
    if not w.isOpened():
        raise RuntimeError("Çıktı videosu açılamadı (mp4v).")
    toplam = son - ilk + 1
    try:
        for i in range(toplam):
            if iptal and iptal():
                raise Iptal()
            ok, img = cap.read()
            if not ok:
                break
            w.write(img)
            if durum:
                durum({"asama": "bol", "asama_ad": "Video kesiliyor", "islenen": i + 1, "toplam": toplam})
    finally:
        w.release()
        cap.release()
    return {"dosya": str(cikti), "yontem": "OpenCV, mp4v (ffmpeg yok; ses aktarılmaz, VLC ile aç)", "sure_sn": round(sure, 2)}


# ------------------------------------------------------------------ komut satırı
def main():
    ap = argparse.ArgumentParser(description="Video araçları: bölme ve kareye bölme")
    ap.add_argument("--is", dest="is_yolu", required=True)
    a = ap.parse_args()
    job = json.loads(Path(a.is_yolu).read_text(encoding="utf-8"))
    d = Path(job["is_dizini"])
    yaz = _durum_yazici(d / "durum.json")
    iptal = (d / "iptal.bayrak").exists
    t0 = time.time()
    print(time.strftime("%H:%M:%S"), f"Video araçları {SURUM} | {job['islem']} | {job['video']} -> {job['cikti']}", flush=True)
    try:
        if job["islem"] == "kare":
            r = kareye_bol(job["video"], job["cikti"], job.get("baslangic"), job.get("bitis"), job.get("aralik", 1),
                           job.get("bicim", "jpg"), job.get("kalite", 95), job.get("onek"), yaz, iptal)
        else:
            r = video_bol(job["video"], job["cikti"], job.get("baslangic"), job.get("bitis"), bool(job.get("hassas")), yaz, iptal)
        sonuc = {"durum": "tamam", "islem": job["islem"], **r, "sure": round(time.time() - t0, 1)}
    except Iptal:
        sonuc = {"durum": "iptal", "islem": job["islem"], "mesaj": "İptal edildi. O ana kadar yazılanlar çıktı yolunda kaldı."}
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        sonuc = {"durum": "hata", "islem": job["islem"], "mesaj": f"{type(e).__name__}: {e}"}
    print(time.strftime("%H:%M:%S"), json.dumps(sonuc, ensure_ascii=False), flush=True)
    yaz({"asama": "bitti", "durum": sonuc["durum"]}, zorla=True)
    (d / "sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    return 0 if sonuc["durum"] != "hata" else 1


if __name__ == "__main__":
    sys.exit(main())
