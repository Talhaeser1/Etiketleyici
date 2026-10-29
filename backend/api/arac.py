"""Video araçları uçları: video bilgisi, işi başlatma, iptal ve durum (işçi: isciler/video_araclari.py).
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import os
import re
import subprocess
import sys
import time

from flask import Blueprint, jsonify, request

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import arac_dizini
from backend.isciler import video_araclari as VA
from backend.servisler.video.arac_is import _yasak_yol_mu, arac_kontrol
from backend.servisler.video.takip_is import takip_yol
from backend.utils import ortak as O

bp = Blueprint("arac", __name__)


@bp.post("/api/arac/video_bilgi")
def arac_video_bilgi():
    yol = takip_yol((request.get_json(force=True) or {}).get("yol"))
    if not yol.is_file():
        return jsonify(error=f"Video bulunamadı: {yol}"), 400
    try:
        b = VA.video_bilgisi(yol)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, **b, ad=yol.name, onek=VA.onek_yap(yol.name), klasor=str(yol.parent))


@bp.post("/api/arac/baslat")
def arac_baslat():
    """Gövde: {"islem": "bol" | "kare", "video", "cikti", "baslangic", "bitis", "hassas", "aralik", "bicim", "kalite", "onek",
    "uzerine_yaz"}. bol: cikti dosya yolu (.mp4/.mov/.mkv); kare: cikti klasör."""
    v = request.get_json(force=True) or {}
    islem = v.get("islem")
    if islem not in ("bol", "kare"):
        return jsonify(error="islem 'bol' ya da 'kare' olmalı."), 400
    video, cikti = takip_yol(v.get("video")), takip_yol(v.get("cikti"))
    if not video.is_file():
        return jsonify(error=f"Video bulunamadı: {video}"), 400
    if not str(v.get("cikti") or "").strip():
        return jsonify(error="Çıktı yolunu yaz."), 400
    hata = _yasak_yol_mu(cikti)
    if hata:
        return jsonify(error=hata), 400
    try:
        bas = float(v.get("baslangic") or 0)
        bit = float(v["bitis"]) if str(v.get("bitis") or "").strip() else None
        aralik = int(v.get("aralik") or 1)
        kalite = int(v.get("kalite") or 95)
    except (TypeError, ValueError):
        return jsonify(error="Başlangıç, bitiş, aralık ve kalite sayı olmalı."), 400
    if bas < 0 or (bit is not None and bit <= bas) or aralik < 1 or not 1 <= kalite <= 100:
        return jsonify(error="Bitiş başlangıçtan sonra, aralık en az 1, kalite 1-100 olmalı."), 400
    if islem == "bol":
        if cikti.suffix.lower() not in (".mp4", ".mov", ".mkv", ".avi"):
            return jsonify(error="Çıktı bir video dosyası olmalı (ör. C:\\...\\parca.mp4)."), 400
        if cikti.resolve() == video.resolve():
            return jsonify(error="Çıktı, girdi videosunun üstüne yazılamaz."), 400
        if cikti.exists() and not v.get("uzerine_yaz"):
            return jsonify(error="Bu adda bir dosya var. Başka ad ver ya da 'üzerine yaz'ı işaretle.", var=True), 409
    else:
        if cikti.exists() and not cikti.is_dir():
            return jsonify(error="Kare çıktısı bir klasör olmalı."), 400
        if cikti.is_dir() and any(cikti.iterdir()) and not v.get("uzerine_yaz"):
            return jsonify(error="Klasör boş değil. Boş bir klasör ver ya da 'devam et'i işaretle (aynı adlı kareler yenilenir).", var=True), 409
    with st.KILIT:
        arac_kontrol()
        if st.ARAC["proc"] is not None:
            return jsonify(error="Bir video aracı işi sürüyor. Bitince ya da iptal edince dene."), 409
        temel = time.strftime("%Y%m%d-%H%M%S")
        jid, say = temel, 1
        while arac_dizini(jid).exists():
            say += 1
            jid = f"{temel}-{say}"
        d = arac_dizini(jid)
        d.mkdir(parents=True, exist_ok=True)
        job = {"is_dizini": str(d), "islem": islem, "video": str(video), "cikti": str(cikti), "baslangic": bas, "bitis": bit,
               "hassas": bool(v.get("hassas")), "aralik": aralik, "bicim": "png" if v.get("bicim") == "png" else "jpg",
               "kalite": kalite, "onek": (re.sub(r"[^A-Za-z0-9_.-]+", "_", str(v.get("onek") or "")) or None)}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.video_araclari", "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        st.ARAC.update(proc=proc, id=jid, log=log)
    return jsonify(ok=True, id=jid)


@bp.post("/api/arac/iptal")
def arac_iptal():
    with st.KILIT:
        if st.ARAC["proc"] is not None:
            (arac_dizini(st.ARAC["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


@bp.get("/api/arac/durum")
def arac_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not arac_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = arac_dizini(jid)
    with st.KILIT:
        arac_kontrol()
        calisiyor = st.ARAC["proc"] is not None and st.ARAC["id"] == jid
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   is_=O.json_oku(d / "is.json"))
