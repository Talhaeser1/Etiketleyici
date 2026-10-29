"""Sayfa route'ları: ana uygulama (index), bağımsız HTML sayfaları, yönlendirmeler ve /health.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import json
from pathlib import Path

from flask import Blueprint, Response, current_app, jsonify, redirect, request, send_from_directory

from backend.cekirdek import durum as st
from backend.cekirdek.yetki import CEREZ, CEREZ_OMRU, etiketci_mi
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


@bp.get("/video")
def video_sayfasi():
    return send_from_directory(current_app.static_folder, "video.html")


@bp.get("/video-etiketle")
def video_etiket_sayfasi():
    return send_from_directory(current_app.static_folder, "video_etiket.html")


@bp.get("/takip-onizleme")
def takip_sayfasi():
    return send_from_directory(current_app.static_folder, "takip_onizleme.html")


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


@bp.get("/health")
def health():
    return jsonify(ok=True, status="healthy", configured=bool(st.CFG.get("configured")), theme=st.CFG.get("theme", "default"))
