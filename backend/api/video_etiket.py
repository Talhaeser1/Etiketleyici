"""Videoyu etiketle uçları: bilgi, başlat, iptal, çıktı dosyası, geri al, durum (işçi: isciler/video_etiket.py).
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import os
import hashlib
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, abort, jsonify, request, send_file

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import calisma, ve_dizini, video_dizini
from backend.depolama.etiketler import etiket_degisti, label_path
from backend.depolama.goruntuler import sinif_dosyasiyla_cakisir
from backend.depolama.siniflar import read_classes
from backend.isciler import video_etiket as VET
from backend.servisler.ayarlar import ayarlar_oku, durum_yaz
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model import model_kutuphane as MK
from backend.servisler.model.listeler import model_listesi
from backend.servisler.video.etiketle_is import (test_kare_numaralari, ve_ayar_temizle, video_etiket_kontrol,
                                                 video_kareleri_onaysiz)
from backend.servisler.video.video_is import _video_id
from backend.utils import ortak as O
from backend.utils.cikarim import cikarim_ayari, sinif_eslemesi, sinif_hatasi

bp = Blueprint("video_etiket", __name__)


@bp.get("/api/video_etiket/bilgi")
def video_etiket_bilgi():
    with st.KILIT:
        ayar = ayarlar_oku()
        isler = []
        kok = ve_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:8]:
                oz = O.json_oku(d / "ozet.json")
                if oz:
                    isler.append({"id": d.name, **oz})
        vk = st.DURUM.get("video_kareleri", [])
        onaysiz = video_kareleri_onaysiz()
        return jsonify(modeller=model_listesi(), kutuphane=MK.listele(calisma("modeller")), siniflar=read_classes(),
                       geri_alinabilir=len(onaysiz), video_kareleri_onayli=len(vk) - len(onaysiz),
                       varsayilan={**VET.VARSAYILAN, "guven": ayar["conf_on_etiket"]},
                       calisan=st.VE["id"] if st.VE["proc"] is not None else None, mesgul=gpu_mesgul(), isler=isler)


@bp.post("/api/video_etiket/baslat")
def video_etiket_baslat():
    """Videoyu etiketle işini ayrı bir süreçte başlatır (web isteğinin içinde çalışmaz; sayfa donmaz).
    Gövde: {"vid": <video kimliği (/api/video/yukle ya da /api/video/yol)>, "tur": 7, "ayar": {...}}"""
    v = request.get_json(force=True) or {}
    with st.KILIT:
        if gpu_mesgul():
            return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince ya da iptal edince dene."), 409
        meta = O.json_oku(video_dizini(_video_id(v.get("vid"))) / "meta.json") or {}
        if not Path(meta.get("yol", "")).is_file():
            return jsonify(error="Video dosyası bulunamadı."), 400
        try:
            ayar = ve_ayar_temizle(v.get("ayar"))
        except ValueError as e:
            return jsonify(error=str(e)), 400
        if v.get("kutuphane") or v.get("tur") not in (None, ""):
            return jsonify(error="Video işi yalnız kayıtlı aktif modeli kullanır; önce aktif modeli seç."), 400
        kutup = ""
        istek_tur = None
        hazir = None
        if not kutup and istek_tur in (None, ""):
            # Paket 1: istek model belirtmediyse tek aktif model kaydı kullanılır (Video/Model/Eğitim aynı modeli görür).
            am = AKTIF.agirlik()
            if am is None:
                return jsonify(error="Aktif model yok: Model sekmesinden bir model seç."), 400
            if am["kaynak"] == "kutuphane":
                kutup = am["kimlik"]
            elif am["kaynak"] == "tur":
                istek_tur = am["kimlik"]
            else:
                hazir = am
        if hazir:   # hazır ağırlık (weights/*.pt): tur numarası yok, doğrudan dosya yoluyla çalışılır
            secilen = {"tur": None, "agirlik": hazir["yol"], "ad": hazir["ad"]}
        elif kutup:   # v4.7: Modeller sayfasından eklenen kendi best.pt'n (eğitim turu değil)
            km = next((m for m in MK.listele(calisma("modeller")) if m["kimlik"] == kutup), None)
            if km is None:
                return jsonify(error="Seçilen model kütüphanede yok."), 400
            secilen = {"tur": None, "agirlik": km["agirlik"], "ad": km["ad"]}
        else:
            modeller = {m["tur"]: m for m in model_listesi()}
            try:
                tur = int(istek_tur or next(iter(modeller), 0))
            except (TypeError, ValueError):
                return jsonify(error="Tur sayı olmalı."), 400
            if tur not in modeller:
                return jsonify(error="Bu tur için model dosyası yok. Modeller sayfasından kendi best.pt'ni ekleyebilirsin."), 400
            secilen = {"tur": tur, "agirlik": modeller[tur]["agirlik"], "ad": f"Tur {tur}"}
            dis = modeller[tur].get("dis")
            # Video tespiti model.predict(frame, imgsz=640) ile aynı tam kareyi kullanır.
        if not Path(secilen["agirlik"]).is_file():
            return jsonify(error=f"Seçili model bulunamadı: {secilen['agirlik']}"), 400
        siniflar = read_classes()
        adlar = am.get("sinif_adlari")
        if adlar is None:
            adlar = MK.sinif_adlari(secilen["agirlik"])
        if adlar is None:
            return jsonify(error="Modelin sınıf adları okunamadı. Model dosyasını kontrol et."), 400
        if not any(v is not None for v in sinif_eslemesi(adlar, siniflar).values()):
            return jsonify(error=sinif_hatasi(siniflar)), 400
        karar = cikarim_ayari(am, ayar)
        ayar.update(imgsz=karar["imgsz"], on_genislik=karar["on_genislik"],
                    tam_kare=karar["tam_kare"], nms_iou=karar["iou"], model_meta=am)
        ayar["takip"] = False   # v5.14: video etiketleme tek ve basit: her karede aktif model, takip/doldurma yok
        onek = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(meta["yol"]).stem) or "video"
        # v4.6.2: VARSAYILAN mod "video" = sadece videoda göster. Veri setine ekleme yalnızca açıkça
        # mod="veri_seti" ve veri_setine_ekle_onay=true gönderilirse yapılır.
        mod = str(v.get("mod") or "video")
        if mod != "video":
            return jsonify(error="Video etiketleme yalnız ayrı video çıktı klasörüne yazar."), 400
        if mod == "veri_seti" and v.get("veri_setine_ekle_onay") is not True:
            return jsonify(error="Veri setine ekleme için açık onay gerekli."), 400
        if mod == "veri_seti" and secilen["tur"] is None:
            return jsonify(error="Veri setine ekleme yalnızca eğitim turu modelleriyle yapılır."), 400
        tur = secilen["tur"]
        jid = time.strftime("%Y%m%d-%H%M%S")
        d = ve_dizini(jid)
        d.mkdir(parents=True, exist_ok=True)
        if mod == "video":   # iş dosyasında veri seti yolu YOK: işçi oraya yazamaz bile
            with open(secilen["agirlik"], "rb") as model_dosyasi:
                model_sha256 = hashlib.file_digest(model_dosyasi, "sha256").hexdigest()
            job = {"cikti": str(d), "video": meta["yol"], "agirlik": secilen["agirlik"], "tur": tur, "model_ad": secilen["ad"],
                   "model_sha256": model_sha256, "siniflar": read_classes(), "ayar": ayar, "mod": "video"}
        else:
            job = {"cikti": str(d), "video": meta["yol"], "agirlik": secilen["agirlik"], "tur": tur,
                   "siniflar": read_classes(), "images": str(st.CFG["images"]), "onek": onek, "ayar": ayar,
                   "yasak": test_kare_numaralari(onek), "mod": "veri_seti"}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.video_etiket", "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        st.VE.update(proc=proc, id=jid, log=log, baslangic=time.time(), okunan=0, tasinan=0, mod=mod)
    return jsonify(ok=True, id=jid, mod=mod, yasak=len(job.get("yasak", [])))


@bp.post("/api/video_etiket/iptal")
def video_etiket_iptal():
    with st.KILIT:
        if st.VE["proc"] is not None:
            (ve_dizini(st.VE["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


VE_DOSYA = re.compile(r"^(etiketli_video\.mp4|analiz/kutular\.jsonl|analiz/rapor\.txt)$")


@bp.get("/api/video_etiket/<jid>/dosya/<path:ad>")
def video_etiket_dosya(jid, ad):
    """"Videoda göster" çıktısı (yalnızca üç izinli dosya). ?indir=1 ile indirme."""
    if not re.fullmatch(r"[0-9-]{8,20}", jid) or not VE_DOSYA.match(ad):
        abort(404)
    yol = ve_dizini(jid) / "output" / ad
    if not yol.is_file():
        abort(404)
    mime = {".mp4": "video/mp4", ".jsonl": "application/json", ".txt": "text/plain; charset=utf-8"}[yol.suffix]
    return send_file(yol, conditional=True, mimetype=mime, as_attachment=bool(request.args.get("indir")), download_name=yol.name)


@bp.post("/api/video_etiket/geri_al")
def video_etiket_geri_al():
    """Videodan veri setine eklenmiş, onaylanmamış kareleri veri setinden ÇIKARIR. Silmez: resim, etiket ve kutu
    bilgisi <çalışma>/video_etiket/geri_alinan/<zaman>/ klasörüne taşınır (istenirse elle geri konabilir).
    Kullanıcının onayladığı (D ile ya da kaydederek) kareler ve test/tampon karelerine dokunulmaz."""
    with st.KILIT:
        video_etiket_kontrol()
        if st.VE["proc"] is not None and st.VE.get("mod") == "veri_seti":
            return jsonify(error="Veri setine ekleyen bir video işi sürüyor; önce bitsin ya da iptal et."), 409
        adlar = video_kareleri_onaysiz()
        if not adlar:
            return jsonify(ok=True, sayi=0, klasor=None)
        hedef = calisma("video_etiket", "geri_alinan", time.strftime("%Y%m%d-%H%M%S"))
        for alt in ("images", "labels", "kutular"):
            (hedef / alt).mkdir(parents=True, exist_ok=True)
        cikan = set(adlar)
        # ÖNCE listelerden çıkar (kare hiçbir an "etiketli ama listede değil" görünmesin), SONRA dosyaları taşı
        for anahtar in ("model_etiket", "video_kareleri", "denetim", "kuyruk", "oto_kabul_kareler"):
            if isinstance(st.DURUM.get(anahtar), list):
                st.DURUM[anahtar] = [a for a in st.DURUM[anahtar] if a not in cikan]
        if isinstance(st.DURUM.get("kuyruk_skor"), dict):
            st.DURUM["kuyruk_skor"] = {a: v for a, v in st.DURUM["kuyruk_skor"].items() if a not in cikan}
        durum_yaz()
        yan = calisma("video_etiket", "kutular")
        tasinan = 0
        for ad in adlar:
            stem = Path(ad).stem
            try:
                if label_path(ad).exists() and not sinif_dosyasiyla_cakisir(ad, kesin=True):   # sınıf listesi taşınmaz
                    shutil.move(str(label_path(ad)), str(hedef / "labels" / (stem + ".txt")))
                if (yan / (stem + ".json")).exists():
                    shutil.move(str(yan / (stem + ".json")), str(hedef / "kutular" / (stem + ".json")))
                if (st.CFG["images"] / ad).exists():
                    shutil.move(str(st.CFG["images"] / ad), str(hedef / "images" / ad))
                    tasinan += 1
            except OSError as e:
                print(f"[Geri al] {ad} taşınamadı: {e}")
        O.json_yaz(hedef / "liste.json", {"kareler": adlar, "aciklama": "Videodan eklenmiş, onaylanmamış kareler. "
                                          "Geri koymak için images/ ve labels/ içeriğini veri setine kopyala."})
        etiket_degisti()
        st._ONB["zaman"] = 0.0
        print(f"[Geri al] {tasinan} video karesi veri setinden çıkarıldı -> {hedef}")
    return jsonify(ok=True, sayi=tasinan, klasor=str(hedef))


@bp.get("/api/video_etiket/durum")
def video_etiket_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,20}", jid) or not ve_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = ve_dizini(jid)
    with st.KILIT:
        calisiyor = st.VE["proc"] is not None and st.VE["id"] == jid
        alinan = st.VE["tasinan"] if calisiyor else (O.json_oku(d / "alinan.json", {}) or {}).get("alinan")
    is_ = O.json_oku(d / "is.json", {}) or {}
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   ozet=O.json_oku(d / "ozet.json"), alinan=alinan, video=is_.get("video"), tur=is_.get("tur"),
                   mod=is_.get("mod", "veri_seti"), cikti_klasoru=str(d / "output") if is_.get("mod") == "video" else None,
                   ayar={**VET.VARSAYILAN, **is_.get("ayar", {})}, yasak=len(is_.get("yasak", [])))
