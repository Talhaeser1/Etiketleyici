"""Video sekmesinin kare seçimi uçları; yalnız yönetici, mevcut VE yaşam döngüsü."""
import datetime
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, abort, jsonify, request

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import calisma, ve_dizini, video_dizini
from backend.depolama.siniflar import read_classes
from backend.isciler.video_etiket import VARSAYILAN as VIDEO_VARSAYILAN
from backend.servisler.aktif_ogrenme.kuyruk import sinif_sayim, oncelik_agirlik
from backend.servisler.ayarlar import ayarlar_oku
from backend.servisler.model import aktif as AKTIF
from backend.servisler.video.etiketle_is import test_kare_numaralari, video_etiket_kontrol
from backend.servisler.video.video_is import _video_id
from backend.servisler.video.kare_secim import sahi_karari
from backend.servisler.video.kare_secim_is import (VARSAYILAN, bagimliliklar, model_egitim_bilgisi,
    mevcut_kare_numaralari, secim_ayarlarini_dogrula, yontem_kontrol)
from backend.utils import ortak as O

bp = Blueprint("kare_secim", __name__)


def _is(jid):
    if not re.fullmatch(r"[0-9-]{8,24}", jid):
        abort(404)
    d = ve_dizini(jid)
    job = O.json_oku(d / "is.json", {}) or {}
    if job.get("is_turu") != "kare_secim":
        abort(404)
    return d, job


@bp.get("/api/video/kare_secim/bilgi")
def bilgi():
    with st.KILIT:
        video_etiket_kontrol()
        model = AKTIF.agirlik()
        egitim = model_egitim_bilgisi(model, calisma())
        with st.SAHI_KILIT:
            mesgul = gpu_mesgul() or ("SAHI analizi" if st.SAHI_IS["calisiyor"] else None)
        return jsonify(model=model, egitim_bilgisi=egitim, sahi=sahi_karari(egitim),
                       paketler=bagimliliklar(), varsayilan=VARSAYILAN, mesgul=mesgul,
                       calisan=st.VE["id"] if st.VE.get("is_turu") == "kare_secim" and st.VE["proc"] is not None else None)


@bp.post("/api/video/<vid>/kare_secim/baslat")
def baslat(vid):
    v = request.get_json(silent=True)
    if not isinstance(v, dict):
        return jsonify(error="JSON nesnesi bekleniyor."), 400
    with st.KILIT, st.SAHI_KILIT:
        video_etiket_kontrol()
        mesgul = gpu_mesgul() or ("SAHI analizi" if st.SAHI_IS["calisiyor"] else None)
        if mesgul:
            return jsonify(error=f"{mesgul} sürüyor; bitince ya da iptal edince dene."), 409
        if not st.CFG.get("configured") or not st.CFG.get("images") or not st.CFG.get("labels"):
            return jsonify(error="Önce veri kaynağını seç ve uygula."), 400
        meta = O.json_oku(video_dizini(_video_id(vid)) / "meta.json", {}) or {}
        if not Path(meta.get("yol", "")).is_file():
            return jsonify(error="Video dosyası bulunamadı."), 400
        try:
            ayar = secim_ayarlarini_dogrula(v.get("ayar"))
            model = AKTIF.agirlik()
            yontem_kontrol(v.get("yontem"), ayar, model)
        except (ValueError, TypeError) as e:
            return jsonify(error=str(e)), 400
        egitim = model_egitim_bilgisi(model, calisma())
        onek = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(meta["yol"]).stem) or "video"
        jid = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        d = ve_dizini(jid)
        d.mkdir(parents=True, exist_ok=False)
        kal = {}
        if model and model.get("kaynak") == "tur":
            kal = O.json_oku(calisma("turlar", f"tur_{int(model['kimlik']):03d}", "kalibrasyon.json"), {}) or {}
        job = {"is_turu": "kare_secim", "mod": "veri_seti", "cikti": str(d), "video": meta["yol"],
               "vid": vid, "kare": meta.get("kare", 0), "model": model, "egitim_bilgisi": egitim,
               "sahi": sahi_karari(egitim, ayar["sahi"]), "images": str(st.CFG["images"]),
               "labels": str(st.CFG["labels"]), "onek": onek, "siniflar": read_classes(),
               "ayar": ayar, "yontem": v["yontem"], "yasak": test_kare_numaralari(onek),
               "test_pay": VIDEO_VARSAYILAN["test_pay"],
               "mevcut": mevcut_kare_numaralari(onek, st.CFG["images"], st.CFG["labels"]),
               "sinif_sayim": sinif_sayim(zorla=True), "oncelik_agirlik": oncelik_agirlik(),
               "guven": ayarlar_oku()["conf_on_etiket"],
               "kalibrator": kal.get("kalibrator") if kal.get("uygulandi") else None,
               "onbellek": str(calisma("kare_secim", "vektorler")),
               "gunluk": str(calisma("kare_secim", "secimler.jsonl"))}
        O.json_yaz(d / "is.json", job)
        log = (d / "log.txt").open("w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.kare_secim", "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": str(e)})
            return jsonify(error=f"İş başlatılamadı: {e}"), 500
        st.VE.update(proc=proc, id=jid, log=log, baslangic=time.time(), okunan=0, tasinan=0,
                     mod="veri_seti", is_turu="kare_secim")
    return jsonify(ok=True, id=jid, sahi=job["sahi"]), 202


@bp.get("/api/video/kare_secim/<jid>/durum")
def durum(jid):
    with st.KILIT:
        d, job = _is(jid)
        video_etiket_kontrol()
        aktif = st.VE["proc"] is not None and st.VE["id"] == jid
        alinan = st.VE["tasinan"] if aktif else (O.json_oku(d / "alinan.json", {}) or {}).get("alinan", 0)
        return jsonify(calisiyor=aktif, ilerleme=O.json_oku(d / "durum.json", {}),
                       sonuc=O.json_oku(d / "sonuc.json"), alinan=alinan, yontem=job["yontem"],
                       gunluk=str(d / "secim.jsonl"))


@bp.post("/api/video/kare_secim/<jid>/iptal")
def iptal(jid):
    with st.KILIT:
        d, _ = _is(jid)
        if st.VE["id"] != jid or st.VE["proc"] is None or st.VE.get("is_turu") != "kare_secim":
            return jsonify(error="Bu seçim işi çalışmıyor."), 409
        (d / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)
