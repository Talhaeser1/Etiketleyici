"""Etiketleme ekranının yardımcıları: küçük önizleme resmi, etiketçinin kare yetkisi ve model güveninin eklenmesi.
Refactor Adım 4'te app.py'den taşındı."""
import os
import threading
from pathlib import Path

from flask import jsonify

from backend.cekirdek import durum as st
from backend.cekirdek.config import ONIZLEME_KALITE, ONIZLEME_KENAR
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import label_path
from backend.depolama.goruntuler import etiketi_ortak_mi, find_image
from backend.servisler.aktif_ogrenme.kuyruk import rol
from backend.servisler.aktif_ogrenme.test_seti import test_onayli
from backend.utils import ortak as O


def onizleme(p):
    """Küçültülmüş q80 JPEG önizleme üretir; bir kez üretilir, sonra diskten okunur.
    (yol, etag) döner; önizleme üretilemezse (dosya, None). Önbellek anahtarı dosya adı + tam yolun
    özetidir: farklı klasörlerdeki aynı adlı kareler birbirinin önizlemesini ezmez."""
    kaynak = Path(p)
    yol = calisma("onizleme", O.guvenli_ad(str(kaynak.resolve()), f"{ONIZLEME_KENAR}q{ONIZLEME_KALITE}") + ".jpg")
    try:
        if yol.exists() and yol.stat().st_mtime >= kaynak.stat().st_mtime:
            return yol, yol.stat().st_mtime_ns
    except OSError:
        pass
    import cv2

    img = O.goruntu_oku(kaynak)
    if img is None:
        return kaynak, None
    h, w = img.shape[:2]
    if max(w, h) > ONIZLEME_KENAR:
        r = ONIZLEME_KENAR / max(w, h)
        img = cv2.resize(img, (max(1, round(w * r)), max(1, round(h * r))), interpolation=cv2.INTER_AREA)
    ok, veri = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, ONIZLEME_KALITE])
    if not ok:
        return kaynak, None
    yol.parent.mkdir(exist_ok=True)
    gecici = yol.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    gecici.write_bytes(veri.tobytes())
    gecici.replace(yol)
    return yol, yol.stat().st_mtime_ns


def etiketci_kare_kontrol(name, k):
    """Etiketçi bu kareyi açabilir / kaydedebilir mi? Sorun yoksa (None, ikili_mi), varsa (yanıt, None)."""
    depo = st.CFG["etiketci"]
    with st.KILIT:
        r = rol(name)
        mset = set(st.DURUM.get("model_etiket", []))
        test_hazir = test_onayli()
    if not test_hazir:
        return (jsonify(error="Yönetici henüz test setini onaylamadı."), 409), None
    if r != "havuz":
        return (jsonify(error="Test ve tampon kareleri yalnızca yönetici tarafından etiketlenir."), 403), None
    if etiketi_ortak_mi(name, kesin=True):
        # Aynı adlı (uzantısı farklı) başka bir resim aynı etiket dosyasını kullanıyor; o resim test karesi ya da
        # başkasının karesi olabilir. Rol ve sahiplik tam ada bakar, etiket dosyası köke: etiketçiye açılmaz.
        return (jsonify(error="Bu karenin etiket dosyası aynı adlı başka bir resimle ortak; yalnızca yönetici "
                              "etiketleyebilir."), 403), None
    lab = label_path(find_image(name)).exists()
    bekleyen = depo.veri["inceleme"].get(name)
    if bekleyen and bekleyen["kim"] != k["anahtar"]:
        return (jsonify(error="Bu kare başka bir arkadaşın inceleme sırasında."), 409), None
    sahip = depo.sahip(name) if lab else None
    ikili = lab and name not in mset and sahip not in (None, k["anahtar"]) and (
        depo.ikinci_bekliyor(name, k["anahtar"]) or (depo.ikinci(name) or {}).get("kim") == k["anahtar"])
    if lab and name not in mset and sahip not in (None, k["anahtar"]) and not ikili:
        return (jsonify(error=f"Bu kareyi {depo.ad(sahip)} etiketledi."), 403), None
    ok, kimde = depo.rezerve(name, k["anahtar"])
    if not ok:
        return (jsonify(error=f"Bu kareyi şu an {depo.ad(kimde)} etiketliyor.", baskasinda=True), 409), None
    return None, ikili


def guven_ekle(kutular, tahmin, W, H, iou_esik=0.7):
    """M karesinin etiket dosyasındaki kutulara modelin güvenini ekler ("m" alanı). Etiket dosyası YOLO biçiminde
    olduğu için güven taşımaz; kutu, aynı sınıftan en çok örtüşen tahmin kutusuyla eşleştirilir. Kullanıcı kutuyu
    değiştirdiyse eşleşme bulunmaz ve güven gösterilmez (kutu artık modelin değil, kullanıcınındır)."""
    for b in kutular:
        x1, y1 = (b["cx"] - b["w"] / 2) * W, (b["cy"] - b["h"] / 2) * H
        x2, y2 = (b["cx"] + b["w"] / 2) * W, (b["cy"] + b["h"] / 2) * H
        en_iyi, guven = 0.0, None
        for k in tahmin:
            if int(k[4]) != int(b["cls"]):
                continue
            ix = max(0.0, min(x2, k[2]) - max(x1, k[0]))
            iy = max(0.0, min(y2, k[3]) - max(y1, k[1]))
            kes = ix * iy
            bir = (x2 - x1) * (y2 - y1) + (k[2] - k[0]) * (k[3] - k[1]) - kes
            iou = kes / bir if bir > 0 else 0.0
            if iou > en_iyi:
                en_iyi, guven = iou, k[5]
        if guven is not None and en_iyi >= iou_esik:
            b["m"] = round(float(guven), 3)
