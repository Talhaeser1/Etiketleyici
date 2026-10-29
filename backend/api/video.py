"""Video testi uçları: bilgi, yükleme, yol, kaynak, kare, başlat, iptal, durum, tespitler.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import Blueprint, Response, abort, jsonify, request, send_file

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE, VIDEO_UZANTI
from backend.depolama.calisma import calisma, video_dizini
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar
from backend.servisler.ayarlar import ayarlar_oku
from backend.servisler.video.video_is import _video_id, video_meta_olustur
from backend.utils import ortak as O

bp = Blueprint("video", __name__)


VIDEO_MIME = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
              ".mkv": "video/x-matroska", ".avi": "video/x-msvideo", ".wmv": "video/x-ms-wmv", ".mts": "video/mp2t"}


@bp.get("/api/video/bilgi")
def video_bilgi():
    """Sayfa açılışı: kullanılabilir modeller (başarılı turlar), önceki testler, varsayılan ayarlar, çalışan iş."""
    with st.KILIT:
        ayar = ayarlar_oku()
        modeller = []
        for t in reversed(basarili_turlar()):
            agirlik = sorted(calisma("turlar", f"tur_{t['tur']:03d}").glob("egitim*/weights/best.pt"))
            if agirlik:
                kal = O.json_oku(calisma("turlar", f"tur_{t['tur']:03d}", "kalibrasyon.json"), {}) or {}
                modeller.append({"tur": t["tur"], "map50": t.get("map50"), "etiketli": t.get("etiketli"),
                                 "kalibre": bool(kal.get("uygulandi"))})
        testler = []
        kok = video_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:12]:
                m = O.json_oku(d / "meta.json")
                if m:
                    m["sonuc"] = O.json_oku(d / "video_sonuc.json")
                    m["is"] = O.json_oku(d / "is.json", {}).get("video_ayar") if (d / "is.json").exists() else None
                    testler.append(m)
        mesgul = ("eğitim" if st.IS["proc"] is not None else "Kılavuz analizi" if st.ANALIZ["proc"] is not None else None)
        return jsonify(modeller=modeller, testler=testler, siniflar=read_classes(), esik=ayar["conf_on_etiket"],
                       calisan=st.VIDEO["id"] if st.VIDEO["proc"] is not None else None, mesgul=mesgul)


@bp.post("/api/video/yukle")
def video_yukle():
    """Tarayıcıda seçilen videoyu bu bilgisayardaki çalışma klasörüne kopyalar (sunucu aynı bilgisayarda olduğu için
    internete çıkmaz). Büyük dosyalarda 'dosya yolu' seçeneği kopyalamadan, daha hızlı açar."""
    f = request.files.get("dosya")
    if not f or not f.filename:
        return jsonify(error="Dosya gelmedi."), 400
    uz = Path(f.filename).suffix.lower()
    if uz not in VIDEO_UZANTI:
        return jsonify(error=f"Video dosyası bekleniyordu ({', '.join(sorted(VIDEO_UZANTI))})."), 400
    gecici = video_dizini() / f"yukleniyor_{os.getpid()}_{threading.get_ident()}{uz}"
    gecici.parent.mkdir(parents=True, exist_ok=True)
    f.save(gecici)
    meta, hata = video_meta_olustur(gecici, Path(f.filename).name, kopya=True)
    if hata:
        gecici.unlink(missing_ok=True)
        return jsonify(error=hata), 400
    hedef = video_dizini(meta["id"]) / ("girdi" + uz)
    gecici.replace(hedef)
    meta["yol"] = str(hedef)
    O.json_yaz(video_dizini(meta["id"]) / "meta.json", meta)
    return jsonify(ok=True, meta=meta)


@bp.post("/api/video/yol")
def video_yol():
    """Videoyu kopyalamadan, bilgisayardaki yerinden açar. Windows'ta dosyaya Shift + sağ tık > 'Yol olarak kopyala'."""
    yol = Path(str((request.get_json(force=True) or {}).get("yol", "")).strip().strip('"').strip("'"))
    if not yol.is_file():
        return jsonify(error=f"Dosya bulunamadı: {yol}"), 400
    if yol.suffix.lower() not in VIDEO_UZANTI:
        return jsonify(error="Bu bir video dosyası gibi görünmüyor."), 400
    meta, hata = video_meta_olustur(yol, yol.name, kopya=False)
    if hata:
        return jsonify(error=hata), 400
    return jsonify(ok=True, meta=meta)


@bp.get("/api/video/<vid>/kaynak")
def video_kaynak(vid):
    """Orijinal video (tarayıcı oynatır). conditional=True: ileri-geri sarma için parça parça gönderim."""
    m = O.json_oku(video_dizini(_video_id(vid)) / "meta.json") or {}
    yol = Path(m.get("yol", ""))
    if not yol.is_file():
        abort(404)
    return send_file(yol, conditional=True, mimetype=VIDEO_MIME.get(yol.suffix.lower(), "application/octet-stream"))


@bp.get("/api/video/<vid>/kare/<int:no>")
def video_kare(vid, no):
    """Tek bir kare (JPEG). Tarayıcı videoyu oynatamıyorsa (ör. H.265) kare kare bakmak için."""
    import cv2

    m = O.json_oku(video_dizini(_video_id(vid)) / "meta.json") or {}
    cap = cv2.VideoCapture(m.get("yol", ""))
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, no))
    ok, img = cap.read()
    cap.release()
    if not ok:
        abort(404)
    if img.shape[1] > 1920:
        img = cv2.resize(img, (1920, round(img.shape[0] * 1920 / img.shape[1])), interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return Response(jpg.tobytes(), mimetype="image/jpeg", headers={"Cache-Control": "max-age=3600"})


@bp.post("/api/video/<vid>/baslat")
def video_baslat(vid):
    """Video testini başlatır: {"tur": 4, "parcali": true, "adim": 3, "bas": 0, "bit": null, "esik_alt": 0.1}."""
    _video_id(vid)
    v = request.get_json(force=True) or {}
    with st.KILIT:
        if st.VIDEO["proc"] is not None:
            return jsonify(error="Zaten bir video testi sürüyor."), 409
        if st.IS["proc"] is not None:
            return jsonify(error="Eğitim sürüyor; ekran kartı ona ayrıldı. Tur bitince ya da iptal edince dene."), 409
        if st.ANALIZ["proc"] is not None:
            return jsonify(error="Kılavuz için test tahmini sürüyor; bir dakika içinde biter."), 409
        if st.VE["proc"] is not None:
            return jsonify(error="Videoyu etiketle işi sürüyor; ekran kartı onda."), 409
        try:
            tur = int(v.get("tur") or (st.DURUM.get("son_basarili") or {}).get("tur"))
            adim = max(1, min(60, int(v.get("adim", 3))))
            bas = max(0.0, float(v.get("bas") or 0))
            bit = float(v["bit"]) if v.get("bit") not in (None, "") else None
            esik_alt = max(0.01, min(0.9, float(v.get("esik_alt", 0.1))))
        except (TypeError, ValueError):
            return jsonify(error="Ayarlar sayı olmalı (tur, adım, başlangıç, bitiş)."), 400
        agirlik = sorted(calisma("turlar", f"tur_{tur:03d}").glob("egitim*/weights/best.pt"))
        if not agirlik:
            return jsonify(error=f"Tur {tur} için model dosyası bulunamadı."), 400
        d = video_dizini(vid)
        m = O.json_oku(d / "meta.json") or {}
        kal = O.json_oku(calisma("turlar", f"tur_{tur:03d}", "kalibrasyon.json"), {}) or {}
        kayit = next((t for t in st.DURUM.get("turlar", []) if t["tur"] == tur), {})
        ayar = ayarlar_oku()
        for f in ("tespit.jsonl", "video_sonuc.json", "durum.json", "iptal.bayrak"):
            (d / f).unlink(missing_ok=True)
        video_ayar = {"tur": tur, "parcali": bool(v.get("parcali", True)), "adim": adim, "bas": bas, "bit": bit,
                      "esik_alt": esik_alt}
        job = {"tur": tur, "cikti": str(d), "durum_dosyasi": str(d / "durum.json"), "iptal_dosyasi": str(d / "iptal.bayrak"),
               "images": str(st.CFG["images"]), "labels": str(st.CFG["labels"]), "siniflar": read_classes(),
               "ayarlar": {**ayar, "parca": kayit.get("parca", ayar["parca"])}, "agirlik": str(agirlik[-1]),
               "video": m.get("yol"), "kalibrator": kal.get("kalibrator") if kal.get("uygulandi") else None,
               "video_ayar": video_ayar, **video_ayar}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.egitim", "--video", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        st.VIDEO.update(proc=proc, id=vid, log=log, baslangic=time.time())
    return jsonify(ok=True)


@bp.post("/api/video/iptal")
def video_iptal():
    with st.KILIT:
        if st.VIDEO["proc"] is None:
            return jsonify(ok=True)
        (video_dizini(st.VIDEO["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


@bp.get("/api/video/<vid>/durum")
def video_durum(vid):
    d = video_dizini(_video_id(vid))
    with st.KILIT:
        calisiyor = st.VIDEO["proc"] is not None and st.VIDEO["id"] == vid
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "video_sonuc.json"),
                   meta=O.json_oku(d / "meta.json"), ayar=(O.json_oku(d / "is.json", {}) or {}).get("video_ayar"))


@bp.get("/api/video/<vid>/tespit")
def video_tespit(vid):
    """İşlenmiş karelerin kutuları, 'bas' numaralı satırdan itibaren (iş sürerken parça parça alınır)."""
    yol = video_dizini(_video_id(vid)) / "tespit.jsonl"
    bas = request.args.get("bas", 0, type=int)
    satirlar = []
    try:
        with open(yol, encoding="utf-8") as f:
            for i, satir in enumerate(f):
                if i >= bas and satir.endswith("\n"):   # yarım yazılmış son satırı atla
                    satirlar.append(json.loads(satir))
    except OSError:
        pass
    return jsonify(bas=bas, kareler=satirlar)
