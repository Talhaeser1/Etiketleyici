"""Model uçları: model kütüphanesi (liste, ekle, sil), dış model ekleme, desteklenen modeller ve indirme.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import os
import threading
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.depolama.siniflar import read_classes
from backend.servisler.ayarlar import durum_yaz
from backend.servisler.egitim.tur import tur_baslat
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model import model_kutuphane as MK
from backend.servisler.model.indirme import DESTEKLENEN_MODELLER, _model_indir_calistir, _model_var_mi
from backend.servisler.model.listeler import model_listesi

bp = Blueprint("modeller", __name__)


@bp.post("/api/dis_model")
def dis_model_ekle():
    """Başka yerde eğitilmiş bir best.pt'yi ekler. İki yol: dosya (multipart, alan adı 'dosya') ya da JSON {"yol"}.
    Ek alanlar: tam_kare (varsayılan evet: kareler küçültülerek eğitilmiş model), imgsz (varsayılan 640).
    Eğitim yapılmaz: model bu uygulamanın test setinde ölçülür, güveni kalibre edilir ve etiketsiz kareleri tahmin
    eder. Sonuç normal bir tur gibi görünür (Turlar tablosu, Tur raporu, Videoyu etiketle'de model listesi)."""
    if request.files.get("dosya"):
        f = request.files["dosya"]
        alan = request.form
        ad = Path(f.filename or "best.pt").name
        gecici = calisma(f"dis_model_{os.getpid()}.pt")
        f.save(gecici)
        yol = gecici
    else:
        alan = request.get_json(force=True) or {}
        yol = Path(str(alan.get("yol", "")).strip().strip('"').strip("'"))
        ad = yol.name
        gecici = None
    try:
        if not yol.is_file():
            return jsonify(error=f"Dosya bulunamadı: {yol}"), 400
        if yol.suffix.lower() != ".pt":
            return jsonify(error="YOLO model dosyası (.pt) bekleniyordu."), 400
        tam_kare = str(alan.get("tam_kare", "1")).lower() not in ("0", "false", "hayır", "")
        try:
            imgsz = int(alan.get("imgsz", 640))
        except (TypeError, ValueError):
            return jsonify(error="imgsz sayı olmalı (ör. 640)."), 400
        if not 320 <= imgsz <= 1920:
            return jsonify(error="imgsz 320 ile 1920 arasında olmalı."), 400
        try:   # modelin eğitildiği resim genişliği: kare önce buna yumuşak küçültülür (0 = küçültme yok)
            genislik = int(alan.get("genislik", 1280) or 0)
        except (TypeError, ValueError):
            return jsonify(error="Genişlik sayı olmalı (ör. 1280; küçültme yoksa 0)."), 400
        if genislik and not 320 <= genislik <= 8000:
            return jsonify(error="Genişlik 320 ile 8000 arasında olmalı (küçültme yoksa 0)."), 400
        with st.KILIT:
            if gpu_mesgul():
                return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince tekrar dene."), 409
            ok, msg = tur_baslat(manuel=True, dis={"agirlik": str(yol), "ad": ad, "tam_kare": tam_kare, "imgsz": imgsz,
                                                   "genislik": genislik if tam_kare else 0})
            durum_yaz()
        if not ok:
            return jsonify(error=msg), 400
        return jsonify(ok=True, mesaj=f"{ad} eklendi: test setinde ölçülüyor ve etiketsiz kareleri tahmin ediyor.")
    finally:
        if gecici is not None:
            gecici.unlink(missing_ok=True)


@bp.get("/api/modeller")
def modeller_bilgi():
    """Model kütüphanesi, tur modelleri ve (v5.12) tek listede birleşik model seçenekleri + aktif model.
    `modeller`/`aktif` Paket 1'in ortak model seçicisi içindir; eski alanlar (kutuphane, turlar) korunuyor."""
    with st.KILIT:
        turlar = model_listesi()
        test = len(st.DURUM.get("test", []))
        secenekler = AKTIF.secenekler()
        secili, uyari = AKTIF.oku(secenekler)
    return jsonify(kutuphane=MK.listele(calisma("modeller")), turlar=turlar, siniflar=read_classes(), test_kare=test,
                   modeller=secenekler, aktif=secili, uyari=uyari)


@bp.get("/api/model/aktif")
def model_aktif_oku():
    """Tek aktif model kaydı + seçilebilecek bütün modeller (yalnızca diskte var olanlar)."""
    with st.KILIT:
        secenekler = AKTIF.secenekler()
        secili, uyari = AKTIF.oku(secenekler)
    return jsonify(aktif=secili, modeller=secenekler, uyari=uyari)


@bp.post("/api/model/aktif")
def model_aktif_yaz():
    """Aktif modeli değiştirir. Gövde: {"kaynak": "hazir|tur|kutuphane", "kimlik": ...} ya da {"anahtar": "tur:7"}."""
    v = request.get_json(force=True) or {}
    kaynak, kimlik = v.get("kaynak"), v.get("kimlik")
    if not kaynak and v.get("anahtar"):
        kaynak, _, kimlik = str(v["anahtar"]).partition(":")
    try:
        with st.KILIT:
            secili = AKTIF.sec(kaynak, kimlik)
            secenekler = AKTIF.secenekler()
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, aktif=secili, modeller=secenekler)


@bp.post("/api/modeller/ekle")
def modeller_ekle():
    yukleme = request.files.get("dosya")
    v = request.form.to_dict() if yukleme else (request.get_json(force=True) or {})
    gecici = None
    try:
        if yukleme:
            if Path(yukleme.filename or "").suffix.lower() != ".pt":
                raise ValueError("YOLO model dosyası (.pt) bekleniyordu.")
            calisma().mkdir(parents=True, exist_ok=True)
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".pt", dir=calisma(), delete=False) as f:
                gecici = Path(f.name)
            yukleme.save(gecici)
            v.update(yol=str(gecici), ad=Path(yukleme.filename or "best.pt").name)
        imgsz = int(v["imgsz"]) if str(v.get("imgsz") or "").strip() else None
        genislik = int(v["genislik"]) if str(v.get("genislik") or "").strip() else None
        if imgsz is not None and not 320 <= imgsz <= 1920:
            raise ValueError("imgsz 320 ile 1920 arasında olmalı.")
        if genislik and not 320 <= genislik <= 8000:
            raise ValueError("Genişlik 320 ile 8000 arasında olmalı (küçültme yoksa 0).")
        meta = MK.ekle(calisma("modeller"), v.get("yol", ""), v.get("ad"), str(v.get("kosu") or "").strip().strip('"') or None,
                       imgsz, genislik, read_classes(),
                       tam_kare=str(v.get("tam_kare", "1")).lower() not in ("0", "false", "hayır", ""))
    except (ValueError, KeyError) as e:
        return jsonify(error=str(e)), 400
    except OSError as e:
        return jsonify(error=f"Dosya kopyalanamadı: {e}"), 400
    finally:
        if gecici is not None:
            gecici.unlink(missing_ok=True)
    return jsonify(ok=True, model=meta)


@bp.post("/api/modeller/sil")
def modeller_sil():
    try:
        MK.sil(calisma("modeller"), (request.get_json(force=True) or {}).get("kimlik"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@bp.get("/api/desteklenen_modeller")
def api_desteklenen_modeller():
    """Model Yönetimi (YOLO11) sekmesi için desteklenen modeller ve kurulu durumları."""
    return jsonify(modeller=[{**m, "var": _model_var_mi(m["id"])} for m in DESTEKLENEN_MODELLER])


@bp.post("/api/model_indir")
def api_model_indir():
    """Desteklenen bir YOLO modelini arka planda indirir (v5.7: istek artık indirme bitene kadar beklemez).
    Durum /api/model_indir/durum?id=... ile izlenir."""
    veri = request.get_json(silent=True) or {}
    model_id = str(veri.get("id", "")).strip()
    if model_id not in {m["id"] for m in DESTEKLENEN_MODELLER}:
        return jsonify(error="Desteklenmeyen model."), 400
    if _model_var_mi(model_id):
        return jsonify(ok=True, id=model_id, durum="hazir", mesaj=f"{model_id} zaten hazır.")
    with st.MODEL_INDIRME_KILIT:
        if (st.MODEL_INDIRME.get(model_id) or {}).get("durum") == "indiriliyor":
            return jsonify(ok=True, id=model_id, durum="indiriliyor", mesaj=f"{model_id} zaten indiriliyor.")
        st.MODEL_INDIRME[model_id] = {"durum": "indiriliyor", "mesaj": f"{model_id} indiriliyor…"}
    threading.Thread(target=_model_indir_calistir, args=(model_id, current_app.logger), daemon=True).start()
    return jsonify(ok=True, id=model_id, durum="indiriliyor", mesaj=f"{model_id} indiriliyor…"), 202


@bp.get("/api/model_indir/durum")
def api_model_indir_durum():
    model_id = request.args.get("id", "")
    with st.MODEL_INDIRME_KILIT:
        d = dict(st.MODEL_INDIRME.get(model_id) or {})
    if not d:
        d = {"durum": "hazir" if _model_var_mi(model_id) else "yok", "mesaj": ""}
    return jsonify(id=model_id, **d)
