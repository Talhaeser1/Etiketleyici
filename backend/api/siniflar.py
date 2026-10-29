"""Sınıf yönetimi uçları: liste, ekle, yeniden adlandır, sil, renk.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import re

from flask import Blueprint, jsonify, request

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.depolama.siniflar import read_classes, sinif_dosyasi_yaz, sinif_renkleri
from backend.utils import ortak as O

bp = Blueprint("siniflar", __name__)


def sinif_liste_yaniti():
    adlar, kullanim, renkler = read_classes(), O.sinif_kullanimi(st.CFG.get("labels")), sinif_renkleri()
    return jsonify(siniflar=[
        {"id": i, "ad": ad, "renk": renkler.get(str(i)), "kisayol": str(i + 1) if i < 9 else "",
         "dosya": kullanim.get(i, [0, 0])[0], "kutu": kullanim.get(i, [0, 0])[1]}
        for i, ad in enumerate(adlar)])


def sinif_hazir_mi():
    if not st.CFG.get("configured") or not st.CFG.get("classes"):
        return jsonify(error="Önce bir veri klasörü seç."), 400
    return None


@bp.get("/api/siniflar")
def siniflar_listele():
    hata = sinif_hazir_mi()
    return hata or sinif_liste_yaniti()


@bp.post("/api/siniflar/ekle")
def sinif_ekle():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    with st.KILIT:
        adlar = read_classes()
        try:
            ad = O.sinif_adi_dogrula((request.get_json(silent=True) or {}).get("ad"), adlar)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        sinif_dosyasi_yaz(adlar + [ad])          # yeni id = mevcut sınıf sayısı (hiçbir id kaymaz)
    return sinif_liste_yaniti()


@bp.post("/api/siniflar/yeniden_adlandir")
def sinif_yeniden_adlandir():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    with st.KILIT:
        adlar = read_classes()
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(adlar):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        try:
            adlar[i] = O.sinif_adi_dogrula(veri.get("ad"), adlar, haric=i)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        sinif_dosyasi_yaz(adlar)                 # numara aynı kalır; etiket dosyaları değişmez
    return sinif_liste_yaniti()


@bp.post("/api/siniflar/sil")
def sinif_sil():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    with st.KILIT:
        adlar = read_classes()
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(adlar):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        dosya, kutu = O.sinif_kullanimi(st.CFG.get("labels")).get(i, [0, 0])
        if dosya:
            return jsonify(error=f"'{adlar[i]}' silinemez: {dosya} etiket dosyasında {kutu} kutuda kullanılıyor.",
                           dosya=dosya, kutu=kutu), 409
        if i != len(adlar) - 1:
            # Ortadaki satırı silmek sonraki sınıfların numarasını kaydırır; etiketler yanlış sınıfa kayardı.
            return jsonify(error=f"'{adlar[i]}' kullanılmıyor ama son sınıf değil: silmek sonraki sınıfların numarasını "
                                 "kaydırırdı. Numaralar otomatik kaydırılmaz; yalnızca son sınıf silinebilir."), 409
        sinif_dosyasi_yaz(adlar[:-1])
        renkler = sinif_renkleri()
        if renkler.pop(str(i), None) is not None:
            O.json_yaz(calisma("sinif_renkleri.json"), renkler)
    return sinif_liste_yaniti()


@bp.post("/api/siniflar/renk")
def sinif_renk():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    renk = str(veri.get("renk") or "")
    with st.KILIT:
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(read_classes()):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        if renk and not re.fullmatch(r"#[0-9A-Fa-f]{6}", renk):
            return jsonify(error="Renk #RRGGBB biçiminde olmalı."), 400
        renkler = sinif_renkleri()
        if renk:
            renkler[str(i)] = renk
        else:
            renkler.pop(str(i), None)            # boş renk = varsayılana dön
        calisma().mkdir(parents=True, exist_ok=True)
        O.json_yaz(calisma("sinif_renkleri.json"), renkler)
    return sinif_liste_yaniti()
