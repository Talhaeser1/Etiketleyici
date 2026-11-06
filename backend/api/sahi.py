"""SAHI (dilimli çıkarım) uçları: girdi seçimi, arka planda karşılaştırma, durum, iptal ve öneri.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import threading
import time
from pathlib import Path

from flask import Blueprint, Response, current_app, jsonify, request

from backend.cekirdek import durum as st
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model.sahi_is import _sahi_calistir, csv_metni, onizleme_ciz, onizleme_kaydi
from backend.utils.pencere import _dosya_penceresi, _klasor_penceresi

bp = Blueprint("sahi", __name__)

_EVET = (True, 1, "1", "true", "evet", "on")


def _ayarlari_oku(veri):
    """v5.15 gelişmiş seçenekleri. Hiçbiri gönderilmezse None döner ve analiz v5.14'teki gibi çalışır."""
    ayar = {}
    ham = veri.get("secenek")
    if isinstance(ham, dict) and ham:
        from backend.servisler.model.sahi_engine import secenekleri_dogrula
        s = secenekleri_dogrula(ham)
        ayar["secenek"] = s
    if veri.get("dogruluk") in _EVET:
        ayar["dogruluk"] = True
        iou = float(veri.get("iou_esik", 0.5))
        if not 0.1 <= iou <= 0.95:
            raise ValueError("IoU eşiği 0.1–0.95 arasında olmalı.")
        ayar["iou_esik"] = iou
        klasor = str(veri.get("etiket_klasoru") or "").strip()
        if klasor:
            if not Path(klasor).expanduser().is_dir():
                raise ValueError("Etiket klasörü bulunamadı.")
            ayar["etiket_klasoru"] = klasor
    if veri.get("onizleme") in _EVET:
        ayar["onizleme"] = True
    if veri.get("detayli") in _EVET:
        ayar["detayli"] = True
    return ayar or None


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
    if veri.get("aktif_model") in _EVET:
        with st.KILIT:
            model = AKTIF.agirlik()
        if not model:
            return jsonify(error="Aktif model yok. Model sekmesinden bir model seç."), 400
        model_yolu = model["yol"]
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
    try:
        ayar = _ayarlari_oku(veri)
    except (TypeError, ValueError) as e:
        return jsonify(error=f"Gelişmiş seçenek geçersiz: {e}"), 400

    uzantilar = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    girdi = girdi.resolve()
    if girdi.is_dir():
        # alt klasörler taranır; gizli dosyalar (eski sürümün yarıda kalmış ._sahi_tile_ parçaları dahil) atlanır
        goruntuler = sorted(p for p in girdi.rglob("*") if p.is_file() and p.suffix.lower() in uzantilar
                            and not p.name.startswith("."))
    elif girdi.is_file() and girdi.suffix.lower() in uzantilar:
        goruntuler = [girdi]
    else:
        return jsonify(error="Görüntü yolu bulunamadı veya desteklenmeyen dosya türü."), 400
    if not goruntuler:
        return jsonify(error="Seçilen klasörde desteklenen görüntü bulunamadı."), 400
    with st.KILIT, st.SAHI_KILIT:
        if st.VE["proc"] is not None and st.VE.get("is_turu") == "kare_secim":
            return jsonify(error="Videodan kare seçimi sürüyor; bitince ya da iptal edince dene."), 409
        if st.SAHI_IS["calisiyor"]:
            return jsonify(error="Bir SAHI analizi zaten sürüyor. Bitmesini bekleyin ya da iptal edin."), 409
        st.SAHI_IS.update(calisiyor=True, i=0, n=len(goruntuler), ad=None, iptal=False, sonuc=None, hata=None,
                       baslangic=time.time(), kutular=None)
    argumanlar = (model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz, current_app.logger)
    threading.Thread(target=_sahi_calistir, args=argumanlar + ((ayar,) if ayar else ()), daemon=True).start()
    return jsonify(ok=True, basladi=True, n=len(goruntuler)), 202


@bp.get("/api/sahi/durum")
def api_sahi_durum():
    with st.SAHI_KILIT:
        d = dict(st.SAHI_IS)
    d.pop("kutular", None)   # görüntü bazında kutular büyük olabilir; /api/sahi/onizleme ile tek tek istenir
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


@bp.get("/api/sahi/onizleme")
def api_sahi_onizleme():
    """Son analizden bir görüntüyü çizer (önizleme seçeneği açıkken). ?i=sıra&katman=normal,sahi,etiket,izgara&genislik=1400"""
    with st.SAHI_KILIT:
        k = st.SAHI_IS.get("kutular")
    if not k or not k.get("ofsetler"):
        return jsonify(error="Görüntü bazlı önizleme yok. 'Görüntü bazlı önizleme' seçeneğini açıp analizi yeniden çalıştır."), 404
    try:
        i = int(request.args.get("i", 0))
        genislik = int(request.args.get("genislik", 1400))
    except ValueError:
        return jsonify(error="i ve genislik sayı olmalı."), 400
    n = len(k["ofsetler"])
    if not 0 <= i < n:
        return jsonify(error=f"Görüntü sırası 0–{n - 1} arasında olmalı."), 400
    katman = {x for x in request.args.get("katman", "normal,sahi").split(",") if x in ("normal", "sahi", "etiket", "izgara")}
    kayit = onizleme_kaydi(k, i)   # kutular bellekte değil, analiz sırasında yazılan JSONL'de
    if kayit is None:
        return jsonify(error="Önizleme kaydı okunamadı (yeni bir analiz başlamış ya da dosya silinmiş olabilir). "
                             "Analizi yeniden çalıştır."), 410
    resim = onizleme_ciz(kayit, katman, k.get("adlar"), k.get("tile", 1024), k.get("overlap", 0.2),
                         max(0, min(genislik, 8000)))
    if resim is None:
        return jsonify(error="Görüntü okunamadı (taşınmış ya da silinmiş olabilir)."), 410
    return jsonify(ok=True, i=i, n=n, ad=Path(kayit["yol"]).name, resim=resim,
                   normal=len(kayit.get("normal") or []), sahi=len(kayit.get("sahi") or []),
                   etiket=None if kayit.get("gercek") is None else len(kayit["gercek"]))


@bp.get("/api/sahi/csv")
def api_sahi_csv():
    """Son analizin görüntü bazında sonuçlarını CSV olarak indirir (Excel için ';' ayraçlı, UTF-8 BOM)."""
    with st.SAHI_KILIT:
        sonuc = st.SAHI_IS.get("sonuc")
    if not sonuc or not sonuc.get("gorseller"):
        return jsonify(error="İndirilecek SAHI sonucu yok."), 404
    return Response(csv_metni(sonuc["gorseller"]), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=sahi_rapor.csv"})
