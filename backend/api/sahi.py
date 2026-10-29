"""SAHI (dilimli çıkarım) uçları: girdi seçimi, arka planda karşılaştırma, durum, iptal ve öneri.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import threading
import time
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from backend.cekirdek import durum as st
from backend.servisler.model.sahi_is import _sahi_calistir
from backend.utils.pencere import _dosya_penceresi, _klasor_penceresi

bp = Blueprint("sahi", __name__)


@bp.post("/api/sahi/girdi_sec")
def api_sahi_girdi_sec():
    veri = request.get_json(silent=True) or {}
    tur = veri.get("tur", "dosya")
    try:
        if tur == "klasor":
            secilen = _klasor_penceresi("SAHI görüntü klasörü seç")
        elif tur == "model":
            secilen = _dosya_penceresi("YOLO .pt modeli seç", [("YOLO modelleri", "*.pt"), ("Tüm dosyalar", "*.*")])
        else:
            secilen = _dosya_penceresi("SAHI görüntüsü seç", [("Görüntüler", "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"),
                                                              ("Tüm dosyalar", "*.*")])
    except Exception as e:  # noqa: BLE001
        return jsonify(error=f"Dosya seçici açılamadı: {e}"), 500
    if not secilen:
        return jsonify(ok=False, iptal=True)
    return jsonify(ok=True, yol=str(Path(secilen).resolve()))


@bp.post("/api/sahi_tahmin")
def api_sahi_tahmin():
    """SAHI analizini başlatır ve hemen döner; ilerleme /api/sahi/durum ile izlenir."""
    veri = request.get_json(silent=True) or {}
    model_yolu = str(veri.get("model", "")).strip()
    girdi_metin = str(veri.get("goruntu", "")).strip()
    if not model_yolu or not girdi_metin:
        return jsonify(error="Model .pt dosyası ve görüntü/klasör yolu gerekli."), 400
    girdi = Path(girdi_metin).expanduser()
    try:
        tile = int(veri.get("tile", 1024))
        overlap = float(veri.get("overlap", 0.2))
        conf = float(veri.get("conf", 0.25))
        imgsz = int(veri.get("imgsz", 640))
    except (TypeError, ValueError):
        return jsonify(error="Tile, overlap ve confidence değerleri sayısal olmalı."), 400
    if not 256 <= tile <= 4096 or not 0 <= overlap <= 0.5 or not 0.01 <= conf <= 0.99 or not 320 <= imgsz <= 1920:
        return jsonify(error="Ayar sınırları: tile 256–4096, overlap 0–0.5, confidence 0.01–0.99, imgsz 320–1920."), 400

    uzantilar = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    girdi = girdi.resolve()
    if girdi.is_dir():
        goruntuler = sorted(p for p in girdi.rglob("*") if p.is_file() and p.suffix.lower() in uzantilar)
    elif girdi.is_file() and girdi.suffix.lower() in uzantilar:
        goruntuler = [girdi]
    else:
        return jsonify(error="Görüntü yolu bulunamadı veya desteklenmeyen dosya türü."), 400
    if not goruntuler:
        return jsonify(error="Seçilen klasörde desteklenen görüntü bulunamadı."), 400
    with st.SAHI_KILIT:
        if st.SAHI_IS["calisiyor"]:
            return jsonify(error="Bir SAHI analizi zaten sürüyor. Bitmesini bekleyin ya da iptal edin."), 409
        st.SAHI_IS.update(calisiyor=True, i=0, n=len(goruntuler), ad=None, iptal=False, sonuc=None, hata=None,
                       baslangic=time.time())
    threading.Thread(target=_sahi_calistir, args=(model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz, current_app.logger),
                     daemon=True).start()
    return jsonify(ok=True, basladi=True, n=len(goruntuler)), 202


@bp.get("/api/sahi/durum")
def api_sahi_durum():
    with st.SAHI_KILIT:
        d = dict(st.SAHI_IS)
    d["gecen_sn"] = round(time.time() - d.pop("baslangic")) if d["calisiyor"] else None
    return jsonify(d)


@bp.post("/api/sahi/iptal")
def api_sahi_iptal():
    with st.SAHI_KILIT:
        if not st.SAHI_IS["calisiyor"]:
            return jsonify(ok=False, mesaj="Süren bir SAHI analizi yok.")
        st.SAHI_IS["iptal"] = True
    return jsonify(ok=True, mesaj="İptal istendi; işlenmekte olan görüntü bitince durur.")


@bp.get("/api/sahi_oneri")
def api_sahi_oneri():
    try:
        from backend.servisler.model.sahi_analiz import sahi_onerisi
        return jsonify(ok=True, **sahi_onerisi(int(request.args.get("w", 0)), int(request.args.get("h", 0)),
                                               float(request.args.get("kucuk_oran", 0.0))))
    except Exception as e:
        return jsonify(error=str(e)), 400
