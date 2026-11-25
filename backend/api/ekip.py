"""Ekip (etiketçi) uçları: davet, inceleme, erişim, kendi bilgisi, kare bırakma, zip.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
from pathlib import Path

from flask import Blueprint, g, jsonify, request, send_file

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiket_degisti, label_path
from backend.depolama.goruntuler import etiketi_ortak_mi, find_image
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.kuyruk import rol
from backend.servisler.ayarlar import durum_yaz
from backend.servisler.ekip import etiketci as E
from backend.servisler.ekip.panel import etiket_linki
from backend.utils import ortak as O

bp = Blueprint("ekip", __name__)


@bp.post("/api/etiketci_ekle")
def etiketci_ekle():
    if not st.CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(force=True) or {}
    ad, yetki = v.get("ad", ""), v.get("yetki", "inceleme")
    try:
        anahtar = st.CFG["etiketci"].ekle(ad, yetki)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, anahtar=anahtar, link=etiket_linki(anahtar))


@bp.post("/api/etiketci_incele")
def etiketci_incele():
    if not st.CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(silent=True) or {}
    ad, karar = v.get("ad"), v.get("karar")
    if karar not in ("onayla", "reddet") or not isinstance(ad, str):
        return jsonify(error="Geçersiz inceleme isteği."), 400
    depo = st.CFG["etiketci"]
    with st.KILIT, depo.kilit:
        kayit = depo.veri["inceleme"].get(ad)
        if not kayit:
            return jsonify(error="İnceleme kaydı bulunamadı."), 404
        try:
            p = find_image(ad)
        except (OSError, ValueError):
            return jsonify(error="Görüntü bulunamadı."), 404
        hedef = label_path(p)
        if karar == "onayla":
            if etiketi_ortak_mi(ad, kesin=True):
                # Eskiden kalmış bir inceleme kaydı: onaylanırsa aynı adlı başka resmin (ör. test karesi) etiketine yazılır.
                return jsonify(error="Bu karenin etiket dosyası aynı adlı başka bir resimle ortak; inceleme "
                                     "onaylanamaz. Reddet ya da resimlerden birini yeniden adlandır."), 409
            import hashlib
            temel = kayit.get("temel")
            if hedef.exists() and (not temel or hashlib.sha256(hedef.read_bytes()).hexdigest() != temel):
                return jsonify(error="Ana etiket zaten var. Çakışmayı çözmeden üzerine yazılamaz."), 409
            kaynak = depo.inceleme_yolu(ad)
            if not kaynak.is_file():
                return jsonify(error="İnceleme etiketi dosyası bulunamadı."), 404
            O.metin_yaz(hedef, kaynak.read_text(encoding="utf-8"))
            depo.sahip_yaz(ad, kayit["kim"])
            if ad in st.DURUM.get("model_etiket", []):
                st.DURUM["model_etiket"] = [a for a in st.DURUM["model_etiket"] if a != ad]
                durum_yaz()
            etiket_degisti()
        depo.inceleme_sil(ad)
    return jsonify(ok=True, karar=karar)


@bp.get("/api/etiketci_incele/<path:ad>")
def etiketci_incele_oku(ad):
    depo = st.CFG.get("etiketci")
    if not depo or ad not in depo.veri["inceleme"]:
        return jsonify(error="İnceleme kaydı bulunamadı."), 404
    try:
        find_image(ad)
        kutular = [{"cls": c, "cx": cx, "cy": cy, "w": w, "h": h}
                   for c, cx, cy, w, h in O.etiket_oku(depo.inceleme_yolu(ad))]
    except (OSError, ValueError):
        return jsonify(error="İnceleme dosyası okunamadı."), 404
    return jsonify(ad=ad, kutular=kutular, siniflar=read_classes())


@bp.post("/api/etiketci_erisim")
def etiketci_erisim():
    if not st.CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(force=True) or {}
    try:
        st.CFG["etiketci"].aktiflik(v.get("anahtar"), bool(v.get("aktif")))
    except KeyError:
        return jsonify(error="Etiketçi bulunamadı."), 404
    return jsonify(ok=True)


@bp.get("/api/etiketci_ben")
def etiketci_ben():
    """Etiketçinin kendi özeti: kaç kare etiketledi, tutarlılık karelerinden kaç tane yaptı."""
    if not st.CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    k = g.kim
    depo = st.CFG["etiketci"]
    benim = [a for a, v in depo.veri["sahip"].items() if v["kim"] == k["anahtar"]]
    bekleyen = [a for a, v in depo.veri["inceleme"].items() if v["kim"] == k["anahtar"]]
    return jsonify(ad=k["ad"], rol=k["rol"], yetki=depo.yetki(k["anahtar"]), kare=len(benim), bekleyen=len(bekleyen))


@bp.post("/api/etiketci_birak")
def etiketci_birak():
    """Sayfa kapanınca açık karenin ayırmasını kaldırır (tarayıcı sendBeacon ile çağırır)."""
    if not st.CFG.get("etiketci"):
        return jsonify(ok=True)
    st.CFG["etiketci"].birak(g.kim["anahtar"])
    return jsonify(ok=True)


@bp.get("/api/etiketci_zip")
def etiketci_zip():
    """Kişinin etiketlediği kareler (resim + YOLO .txt + classes.txt) tek zip dosyasında. Resimler yeniden
    sıkıştırılmaz (ZIP_STORED): kalite kaybı yok, hazırlaması hızlı. Tarayıcısı klasöre doğrudan yazamayanlar için."""
    if not st.CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    import zipfile

    k = g.kim
    depo = st.CFG["etiketci"]
    kareler = sorted(set(a for a, v in depo.veri["sahip"].items() if v["kim"] == k["anahtar"])
                    | set(a for a, v in depo.veri["inceleme"].items() if v["kim"] == k["anahtar"]))
    if not kareler:
        return jsonify(error="Henüz etiketlediğin kare yok."), 404
    klasor = calisma("indir")
    klasor.mkdir(exist_ok=True)
    yol = klasor / f"{E._sade(k['ad'])}.zip"
    kok = f"etiketler_{E._sade(k['ad'])}"
    siniflar = read_classes()
    yaml = "path: .\ntrain: images\nval: images\nnames:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(siniflar))
    with zipfile.ZipFile(yol, "w", zipfile.ZIP_STORED) as z:
        # Açınca tek klasör çıkar: images/ (resimler), labels/ (YOLO .txt), classes.txt, data.yaml.
        # Bu, Ultralytics'in doğrudan eğitebileceği standart YOLO düzenidir.
        z.writestr(f"{kok}/classes.txt", "\n".join(siniflar) + "\n")
        z.writestr(f"{kok}/data.yaml", yaml)
        for a in kareler:
            try:
                if rol(a) != "havuz" or etiketi_ortak_mi(a, kesin=True):
                    continue   # eskiden kalmış kayıt: etiket dosyası artık test karesinin / başka resmin etiketi olabilir
                z.write(find_image(a), f"{kok}/images/{a}")
                kaynak = (depo.inceleme_yolu(a) if a in depo.veri["inceleme"] else label_path(a))
                z.write(kaynak, f"{kok}/labels/{Path(a).stem}.txt")
            except (OSError, Exception):  # noqa: BLE001  - silinmiş kare zip'i durdurmasın
                continue
    return send_file(yol, as_attachment=True, download_name=f"etiketlerim_{E._sade(k['ad'])}.zip")
