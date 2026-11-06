"""Arka uç paketi. create_app(): Flask uygulamasını kurar (refactor Adım 5).

Bu dosya `backend` altındaki HER modül import edilirken çalışır; ayrı süreçteki işçiler de (`python -m backend.isciler...`)
onu yükler. Bu yüzden Flask, cekirdek.durum ve servisler modül düzeyinde değil create_app() içinde import edilir:
işçiler sunucunun durumunu ve Flask'ı yüklememeli.
"""


def create_app():
    """Flask uygulamasını oluşturur: frontend/ statik klasörü (/static adresi), yetki kapısı (before_request) ve
    404/500 işleyicileri. Route'lar şimdilik app.py'de bu nesneye eklenir (Adım 6'da blueprint'ler buraya kaydedilecek)."""
    from flask import Flask, Response, jsonify, request

    from backend.cekirdek import yetki as Y
    from backend.cekirdek.config import BASE
    from backend.servisler.ekip import etiketci as E

    # Ad "app" ve kök klasör proje kökü: app.py'deki eski Flask(__name__) ile aynı (app.logger adı "app" kalır).
    # Arayüz dosyaları frontend/ klasöründe; tarayıcının gördüğü adresler değişmesin diye URL yolu /static kalır.
    app = Flask("app", static_folder=str(BASE / "frontend"), static_url_path="/static", root_path=str(BASE))

    # Blueprint'ler (Adım 6). url_prefix YOK: adresler eskisiyle aynı; endpoint adları "<blueprint>.<fonksiyon>" olur
    # (cekirdek/yetki.py'deki ETIKETCI_UCLARI bu tam adları kullanır).
    from backend.api import (sayfalar, sahi, arac, egitim_pipeline, video_etiket, video, modeller, veri_seti, siniflar, davranis, ekip, egitim, aktif_ogrenme, etiketleme, kare_secim, deney, kare_demo)
    for modul in (sayfalar, sahi, arac, egitim_pipeline, video_etiket, video, modeller, veri_seti, siniflar, davranis, ekip, egitim, aktif_ogrenme, etiketleme, kare_secim, deney, kare_demo):
        app.register_blueprint(modul.bp)

    @app.before_request
    def yetki_kapisi():
        return Y.yetki_kapisi(E.yerel_mi, E.YONETICI)

    # ============================================================ Production: standart hata cevapları
    @app.errorhandler(404)
    def _hata_404(e):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error=f"İşlem adresi tanımlı değil: {request.path}. Güncel uygulamayı yeniden başlatıp sayfayı yenile.", path=request.path), 404
        return Response("Sayfa bulunamadı.", status=404, mimetype="text/plain; charset=utf-8")

    @app.errorhandler(500)
    def _hata_500(e):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error="Sunucu hatası.", detail=str(e)), 500
        return Response("Sunucu hatası.", status=500, mimetype="text/plain; charset=utf-8")

    return app
