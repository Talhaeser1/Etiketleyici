"""Takip önizleme uçları: bilgi, etiket taraması, işi başlatma/iptal/durum, çıktı dosyaları, kıyas resmi ve /api/surum.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, abort, current_app, jsonify, request, send_file

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import takip_dizini, video_dizini
from backend.depolama.siniflar import read_classes
from backend.isciler import takip_onizleme as TP
from backend.isciler import video_etiket as VET
from backend.servisler.video.takip_is import (_kiyas_satirlari, _video_karesi, takip_ayar_temizle, takip_kontrol,
                                              takip_model_etiketleri, takip_yol)
from backend.servisler.video.video_is import _video_id
from backend.utils import ortak as O

bp = Blueprint("takip", __name__)


# Mevcut etiketleri yalnızca OKUR. Etiket klasörüne, veri setine (images), durum dosyalarına ve kare seçimine hiçbir şey
# yazmaz; YOLO çalıştırmaz (ekran kartı kullanılmaz). Yazdığı tek yer iş klasörüdür:
#   <çalışma>/takip_onizleme/isler/<iş>/output/  (ya da kullanıcının seçtiği, etiket/veri klasörü olmayan klasör)
#     etiketli_video.mp4, analiz/benzer_kareler.json, analiz/atlanan_kareler.json, analiz/takip_raporu.txt
#     v4.6.1: + analiz/kamera_hareketi.json, analiz/bbox_hareketleri.json (kamera hareket telafisi)
# Yetki: uç adları ETIKETCI_UCLARI'nda olmadığı için tünelden gelen etiketçiye otomatik kapalıdır (yalnızca yönetici).
TAKIP_DOSYA = re.compile(r"^(etiketli_video\.mp4|analiz/(benzer_kareler|atlanan_kareler|kamera_hareketi|bbox_hareketleri)\.json"
                         r"|analiz/takip_raporu\.txt)$")


@bp.get("/api/surum")
def surum_bilgisi():
    """Çalışan kodun sürümü ve klasörü. Sayfalar bunu gösterir: eski klasörden başlatıldıysa hemen görülsün."""
    return jsonify(surum=VET.KOD_SURUMU, kod_klasoru=str(BASE),
                   video_etiket=str(BASE / "backend" / "isciler" / "video_etiket.py"),
                   takip_onizleme=str(BASE / "backend" / "isciler" / "takip_onizleme.py"))


@bp.get("/api/takip/bilgi")
def takip_bilgi():
    with st.KILIT:
        takip_kontrol()
        isler = []
        kok = takip_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:8]:
                oz = O.json_oku(d / "ozet.json")
                if oz:
                    isler.append({"id": d.name, **oz})
        return jsonify(varsayilan=TP.VARSAYILAN, yontemler=list(TP.YONTEMLER.items()), kamera_modelleri=list(TP.KAMERA_MODELLERI.items()),
                       surum=TP.SURUM, kod_klasoru=str(BASE), etiket_klasor=str(st.CFG["labels"]), siniflar=read_classes(),
                       calisan=st.TAKIP["id"] if st.TAKIP["proc"] is not None else None, isler=isler)


@bp.post("/api/takip/etiket_tara")
def takip_etiket_tara():
    """Etiket klasörünü SALT OKUNUR tarar: hangi ön eklerle kaç etiket var. Gövde: {"klasor": "...", "vid": "..."}."""
    v = request.get_json(force=True) or {}
    klasor = takip_yol(v.get("klasor"))
    if not klasor.is_dir():
        return jsonify(error=f"Klasör bulunamadı: {klasor}"), 400
    with st.KILIT:
        haric = takip_model_etiketleri() if klasor.resolve() == Path(st.CFG["labels"]).resolve() else set()
    onekler = TP.tarama_ozeti(TP.etiketleri_tara(klasor), haric)
    adlar = {o["onek"] for o in onekler}
    onerilen = None
    if v.get("vid"):   # kopyalanan videoda dosya adı 'girdi.mp4' olur; hem kopyanın hem özgün adın ön ekini dene
        meta = O.json_oku(video_dizini(_video_id(v["vid"])) / "meta.json") or {}
        onerilen = next((a for a in (TP.onek_temizle(meta.get("yol") or ""), TP.onek_temizle(meta.get("ad") or "")) if a in adlar), None)
        if onerilen is None and len(onekler) == 1:
            onerilen = onekler[0]["onek"]
    return jsonify(ok=True, onekler=onekler, onerilen=onerilen, toplam=sum(o["adet"] for o in onekler),
                   haric=sum(o["haric"] for o in onekler))


@bp.post("/api/takip/baslat")
def takip_baslat():
    """Etiketli video önizleme işini ayrı bir süreçte başlatır.
    Gövde: {"vid", "etiket_klasor", "onek", "cikti_klasor", "model_etiketlerini_haric": true, "ayar": {...}}."""
    v = request.get_json(force=True) or {}
    with st.KILIT:
        takip_kontrol()
        if st.TAKIP["proc"] is not None:
            return jsonify(error="Bir takip önizleme işi sürüyor. Bitince ya da iptal edince dene."), 409
        meta = O.json_oku(video_dizini(_video_id(v.get("vid"))) / "meta.json") or {}
        if not Path(meta.get("yol", "")).is_file():
            return jsonify(error="Video dosyası bulunamadı."), 400
        klasor = takip_yol(v.get("etiket_klasor"))
        if not klasor.is_dir():
            return jsonify(error=f"Etiket klasörü bulunamadı: {klasor}"), 400
        try:
            ayar = takip_ayar_temizle(v.get("ayar"))
        except ValueError as e:
            return jsonify(error=str(e)), 400
        temel = time.strftime("%Y%m%d-%H%M%S")
        jid, say = temel, 1
        while takip_dizini(jid).exists():
            say += 1
            jid = f"{temel}-{say}"
        d = takip_dizini(jid)
        cikti = takip_yol(v.get("cikti_klasor")) if str(v.get("cikti_klasor") or "").strip() else d / "output"
        cr = cikti.resolve()
        for yasak, ad in ((klasor, "etiket klasörünün"), (st.CFG["labels"], "etiket klasörünün"), (st.CFG["images"], "veri setinin (images)")):
            yr = Path(yasak).resolve()
            if cr == yr or yr in cr.parents:
                return jsonify(error=f"Çıktı klasörü {ad} içinde olamaz; bu özellik oraya hiçbir şey yazmaz."), 400
        d.mkdir(parents=True, exist_ok=True)
        haric = []
        if v.get("model_etiketlerini_haric", True) and klasor.resolve() == Path(st.CFG["labels"]).resolve():
            haric = sorted(takip_model_etiketleri())   # yalnızca senin onayladığın/kaydettiğin etiketler referans olur
        job = {"is_dizini": str(d), "cikti": str(cikti), "video": meta["yol"], "etiket_klasoru": str(klasor.resolve()),
               "onek": str(v.get("onek") or "").strip(), "siniflar": read_classes(), "ayar": ayar, "haric_stemler": haric}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.takip_onizleme", "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        st.TAKIP.update(proc=proc, id=jid, log=log, baslangic=time.time())
    return jsonify(ok=True, id=jid, cikti=str(cikti))


@bp.post("/api/takip/iptal")
def takip_iptal():
    with st.KILIT:
        if st.TAKIP["proc"] is not None:
            (takip_dizini(st.TAKIP["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


@bp.get("/api/takip/durum")
def takip_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not takip_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = takip_dizini(jid)
    with st.KILIT:
        takip_kontrol()
        calisiyor = st.TAKIP["proc"] is not None and st.TAKIP["id"] == jid
    is_ = O.json_oku(d / "is.json", {}) or {}
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   video=is_.get("video"), cikti=is_.get("cikti"), etiket_klasoru=is_.get("etiket_klasoru"),
                   ayar={**TP.VARSAYILAN, **is_.get("ayar", {})})


@bp.get("/api/takip/<jid>/dosya/<path:ad>")
def takip_dosya(jid, ad):
    """Çıktı dosyaları (yalnızca izin verilen üç ad). ?indir=1 ile indirme olarak gönderilir."""
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not TAKIP_DOSYA.match(ad):
        abort(404)
    kok = Path((O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("cikti", ""))
    yol = kok / ad
    if not kok.is_dir() or not yol.is_file():
        abort(404)
    mime = {".mp4": "video/mp4", ".json": "application/json", ".txt": "text/plain; charset=utf-8"}[yol.suffix]
    return send_file(yol, conditional=True, mimetype=mime, as_attachment=bool(request.args.get("indir")), download_name=yol.name)


@bp.get("/api/takip/<jid>/kiyas.jpg")
def takip_kiyas_resmi(jid):
    """Bir takip kararında kıyaslanan iki bölgeden biri. ?kare=N&iz=K&taraf=ref|simdi.
    ref: referans (etiketli) karede etiket kutusu; simdi: N. karede taşınan kutu. Kutunun çevresi de gösterilir."""
    import cv2

    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not takip_dizini(jid).is_dir():
        abort(404)
    try:
        kare, iz = int(request.args["kare"]), int(request.args["iz"])
    except (KeyError, ValueError):
        abort(400)
    taraf = request.args.get("taraf", "simdi")
    veri = _kiyas_satirlari(jid)
    r = veri["satirlar"].get((kare, iz))
    if r is None:
        abort(404)
    kutu = r.get("ref_kutu_px") if taraf == "ref" else (r.get("kutu_px") or r.get("tasinan_px"))
    no = r["referans_kare"] if taraf == "ref" else kare
    if not kutu:
        abort(404)
    video = (O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("video")
    img = _video_karesi(video, no)
    if img is None:
        abort(404)
    kb = veri.get("kare_boyutu") or [img.shape[1], img.shape[0]]
    o = img.shape[1] / float(kb[0] or img.shape[1])            # analiz pikseli -> orijinal piksel
    x1, y1, x2, y2 = [v * o for v in kutu]
    w, h = x2 - x1, y2 - y1
    pay = max(w, h) * 1.5 + 40 * o
    cx1, cy1 = max(0, int(x1 - pay)), max(0, int(y1 - pay))
    cx2, cy2 = min(img.shape[1], int(x2 + pay)), min(img.shape[0], int(y2 + pay))
    parca = img[cy1:cy2, cx1:cx2].copy()
    renk = (60, 200, 60) if taraf == "ref" else ((0, 150, 255) if r.get("gosterildi") else (80, 80, 230))
    k = 360.0 / max(parca.shape[0], 1)
    parca = cv2.resize(parca, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR if k > 1 else cv2.INTER_AREA)
    p1 = (int((x1 - cx1) * k), int((y1 - cy1) * k))
    p2 = (int((x2 - cx1) * k), int((y2 - cy1) * k))
    if taraf == "ref":
        cv2.rectangle(parca, p1, p2, renk, 2)
    else:
        TP.kesikli_dikdortgen(parca, p1, p2, renk, 2, parca=7)
    ok, buf = cv2.imencode(".jpg", parca, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return current_app.response_class(buf.tobytes(), mimetype="image/jpeg")
