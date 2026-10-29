"""Yetki: istek kimliği (yönetici / etiketçi), etiketçinin kullanabileceği uçlar ve her istekten önceki kapı.
Refactor Adım 5'te app.py'den taşındı. Yerel istek kontrolü (servisler.ekip.etiketci.yerel_mi) ve yönetici anahtarı
parametre olarak gelir: cekirdek yalnızca utils'i import eder; bağlamayı backend.create_app() yapar."""
from flask import Response, g, jsonify, request

from backend.cekirdek import durum as st


# ================================================================ etiketçi modu: yetki kapısı (v4.0)
# Etiketçinin kullanabileceği uçlar. Geri kalan her şey (eğitim, ayarlar, test seti, dışa aktarma, Kılavuz)
# yalnızca yöneticiye açıktır; arayüz düğmeleri gizlemek yetmez, sunucu da reddeder.
# Adlar blueprint endpoint adlarıdır ("<blueprint>.<fonksiyon>", Adım 6). Yeni bir etiketçi ucu eklenirse buraya yaz.
ETIKETCI_UCLARI = {
    "static", "sayfalar.index",
    "etiketleme.info", "etiketleme.image", "etiketleme.get_labels", "etiketleme.save_labels", "etiketleme.kuyruk",
    "etiketleme.durum", "etiketleme.acikla", "etiketleme.kirpinti",
    "ekip.etiketci_ben", "ekip.etiketci_birak", "ekip.etiketci_zip",
}
CEREZ = "etiketci"
CEREZ_OMRU = 30 * 24 * 3600


def kimlik_coz(yerel_mi, yonetici):
    """İsteği kimin yaptığı: {"rol": "yonetici"} / {"rol": "etiketci", "anahtar", "ad"} / None (erişim yok).
    Geçerli bir etiketçi anahtarı yerelde de etiketçi görünümü açar (yönetici linki deneyebilsin diye).
    yerel_mi, yonetici: servisler.ekip.etiketci.yerel_mi ve YONETICI (create_app verir; cekirdek servis import etmez)."""
    depo = st.CFG.get("etiketci")
    anahtar = request.args.get("anahtar") or request.cookies.get(CEREZ)
    if depo and anahtar:
        e = depo.bul(anahtar)
        if e:
            return {"rol": "etiketci", "anahtar": anahtar, "ad": e["ad"]}
    if yerel_mi(request):
        return {"rol": "yonetici", "anahtar": yonetici, "ad": "Yönetici"}
    return None


ERISIM_YOK_SAYFASI = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Erişim yok</title><body style="font:16px/1.6 system-ui,sans-serif;max-width:34rem;margin:15vh auto;padding:0 20px;color:#1C232A">
<h1 style="font-size:20px">Bu sayfaya erişimin yok</h1>
<p>Etiketleyici'ye girmek için sana gönderilen kişisel linki kullan. Link çalışmıyorsa erişimin kapatılmış olabilir ya da
yönetici programı yeniden başlatmış olabilir (o zaman adres değişir); kendisinden yeni linki iste.</p></body></html>"""


def yetki_kapisi(yerel_mi, yonetici):
    """Her istekten önce (create_app before_request olarak bağlar). None dönerse istek devam eder."""
    # Yönetici (localhost) kaynaklı state-changing isteklerde CSRF/DNS-rebinding azaltımı
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and yerel_mi(request):
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if origin and "127.0.0.1" not in origin and "localhost" not in origin:
            return jsonify(error="Geçersiz kaynak (CSRF koruması)."), 403
    k = kimlik_coz(yerel_mi, yonetici)
    if k is None:
        if request.path.startswith("/api/"):
            return jsonify(error="Erişim yok. Kişisel linkini kullan."), 403
        return Response(ERISIM_YOK_SAYFASI, status=403, mimetype="text/html")
    g.kim = k
    if k["rol"] == "etiketci" and st.CFG.get("etiketci"):
        st.CFG["etiketci"].gorundu(k["anahtar"])
        if request.endpoint not in ETIKETCI_UCLARI:
            return jsonify(error="Bu işlem yalnızca yöneticiye açık."), 403
    return None


def etiketci_mi():
    return getattr(g, "kim", {}).get("rol") == "etiketci"
