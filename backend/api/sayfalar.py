"""Sayfa route'ları: ana uygulama (index), bağımsız HTML sayfaları, yönlendirmeler ve /health.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import json
from pathlib import Path

from flask import Blueprint, Response, abort, current_app, jsonify, redirect, request, send_from_directory

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.cekirdek.yetki import CEREZ, CEREZ_OMRU, etiketci_mi
from backend.depolama.atlas import atlas_dosyasi
from backend.isciler import video_etiket as VET
from backend.servisler.ekip import etiketci as E

bp = Blueprint("sayfalar", __name__)


@bp.get("/")
def index():
    anahtar = request.args.get("anahtar")
    if anahtar and etiketci_mi():
        # Anahtarı adres çubuğundan kaldır, çereze taşı (ekran paylaşımında görünmesin)
        yanit = redirect("/")
        yanit.set_cookie(CEREZ, anahtar, max_age=CEREZ_OMRU, httponly=True, samesite="Lax", secure=E.https_mi(request))
        return yanit
    yol = Path(current_app.static_folder) / "index.html"
    try:
        icerik = yol.read_text(encoding="utf-8")
    except OSError:
        return send_from_directory(current_app.static_folder, "index.html")
    tema = st.CFG.get("theme", "default")
    if tema not in {"default", "glass", "neo", "cyber", "material"}:
        tema = "default"
    enjekte = ('<script>window.__TEMA__=' + json.dumps(tema) +
               ';document.documentElement.setAttribute("data-theme",' + json.dumps(tema) + ');</script>')
    icerik = icerik.replace("</head>", enjekte + "</head>", 1)
    yanit = Response(icerik, mimetype="text/html; charset=utf-8")
    yanit.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    yanit.headers["Pragma"] = "no-cache"
    yanit.headers["Expires"] = "0"
    return yanit


# v5.14: video etiketleme tek yerde (ana sayfa > Video). Eski bağımsız sayfalar oraya yönlenir.
@bp.get("/video")
@bp.get("/video-etiketle")
@bp.get("/takip-onizleme")
def video_sayfasi():
    return redirect("/?tab=video")


# Kütüphaneye ekleme eğitim turu BAŞLATMAZ, etiketsiz kareleri tahmin etmez, etiket/veri setine dokunmaz.
@bp.get("/modeller")
def modeller_sayfasi():
    return redirect("/model")


@bp.get("/video-araclari")
def video_araclari_sayfasi():
    return send_from_directory(current_app.static_folder, "video_araclari.html")


@bp.get("/rapor")
def rapor_sayfasi():
    return redirect("/?tab=egitim#egitim-sonuclari")


@bp.get("/kilavuz")
def kilavuz_sayfasi():
    return send_from_directory(current_app.static_folder, "kilavuz.html")


@bp.get("/al-lab")
def al_lab_sayfasi():
    """Aktif Öğrenme Laboratuvarı (G5): yöntemleri örnek veride anlatan eğitim sayfası. Etiket/veri yazmaz;
    deney sonucunu yalnız okur (/api/deney/..., yönetici) ya da frontend/sayfalar/al-lab-sonuc.json'dan."""
    return send_from_directory(current_app.static_folder, "sayfalar/al-lab.html")


@bp.get("/al-lab/ders/<ad>")
def al_lab_ders(ad):
    dosya = atlas_dosyasi(current_app.static_folder, "ders", ad)
    if dosya is None:
        abort(404)
    return send_from_directory(current_app.static_folder, dosya)


@bp.get("/al-lab/makale/<int:no>")
def al_lab_makale(no):
    dosya = atlas_dosyasi(current_app.static_folder, "makale", no)
    if dosya is None:
        abort(404)
    return send_from_directory(current_app.static_folder, dosya)


@bp.get("/al-lab/makaleler")
def al_lab_makaleler():
    dosya = atlas_dosyasi(current_app.static_folder, "makaleler")
    if dosya is None:
        abort(404)
    return send_from_directory(current_app.static_folder, dosya)


@bp.get("/al-lab/ozgun")
def al_lab_ozgun():
    dosya = atlas_dosyasi(current_app.static_folder, "ozgun")
    if dosya is None:
        abort(404)
    return send_from_directory(current_app.static_folder, dosya)


@bp.get("/model")
def model_sayfasi():
    return redirect("/?tab=model")


@bp.get("/sahi")
def sahi_sayfasi():
    return redirect("/?tab=sahi")


@bp.get("/rehber")
def rehber_sayfasi():
    return redirect("/?tab=kilavuz")


@bp.get("/modela")
def modela_sayfasi():
    return redirect("/model")


@bp.get("/api/surum")
def surum_bilgisi():
    """Çalışan kodun sürümü ve klasörü. Sayfalar bunu gösterir: eski klasörden başlatıldıysa hemen görülsün.
    (api/takip.py silinirken bu uç da gitmişti; ortak.js menüsü her açılışta 404 alıyordu.)"""
    return jsonify(surum=VET.KOD_SURUMU, kod_klasoru=str(BASE),
                   video_etiket=str(BASE / "backend" / "isciler" / "video_etiket.py"))


@bp.get("/health")
def health():
    return jsonify(ok=True, status="healthy", configured=bool(st.CFG.get("configured")), theme=st.CFG.get("theme", "default"))
