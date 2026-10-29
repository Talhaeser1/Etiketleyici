"""Açıklama (XAI) ekranının yardımcıları: kutu boyutu dizini ve bir karenin kutuları.
Refactor Adım 4'te app.py'den taşındı. /api/acikla ve /api/kirpinti route'larının içindeki hesaplama
Adım 6'da buraya çekilecek."""
import time
from pathlib import Path

import numpy as np

from backend.cekirdek import durum as st
from backend.cekirdek.config import BOYUT_ORNEK_KARE
from backend.depolama.etiketler import etiketli_kume, label_path
from backend.depolama.goruntuler import find_image, goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.kuyruk import model_etiket_kokleri, oneri_kutulari, rol
from backend.servisler.ayarlar import ayarlar_oku
from backend.utils import ortak as O
from backend.utils.bbox import _iou


def boyut_dizini():
    """Etiketli (kullanıcı onaylı) kutuların sınıf başına boyutları: {"1": [(kare, x1, y1, x2, y2), ...]}.
    'Bu kutu neden taşıt?' açıklamasında boyut kanıtı ve benzer örnekler için. Bir dakika önbellekte tutulur."""
    if time.time() - st._BOYUT["zaman"] < 60:
        return st._BOYUT["dizin"]
    kume = etiketli_kume() - model_etiket_kokleri()
    adlar = [a for a in goruntu_adlari() if Path(a).stem in kume and rol(a) != "test"][-BOYUT_ORNEK_KARE:]
    dizin, boyut_onb = {}, {}
    for a in adlar:
        try:
            W, H = boyut_onb.get("son") or O.goruntu_boyutu(find_image(a))
        except Exception:  # noqa: BLE001
            continue
        boyut_onb["son"] = (W, H)   # aynı videodan gelen kareler aynı boyuttadır
        for c, cx, cy, w, h in O.etiket_oku(label_path(a)):
            dizin.setdefault(str(int(c)), []).append((a, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H))
    st._BOYUT.update(zaman=time.time(), dizin=dizin)
    return dizin


def _kare_kutulari(ad, esik):
    """Bir karenin kutuları ve kaynağı: kullanıcının etiketi varsa o (gerçek), yoksa modelin önerisi."""
    kume = etiketli_kume() - model_etiket_kokleri()
    if Path(ad).stem in kume:
        try:
            W, H = O.goruntu_boyutu(find_image(ad))
        except Exception:  # noqa: BLE001
            return [], None
        return [((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H, int(c), None)
                for c, cx, cy, w, h in O.etiket_oku(label_path(ad))], "etiket"
    t = st.DURUM.get("tahmin")
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(ad).stem + ".json")) if t else None
    if not veri:
        return [], None
    return [(k[0], k[1], k[2], k[3], int(k[4]), k[5]) for k in oneri_kutulari(veri, ayarlar_oku()) if k[5] >= esik], "model"


ACIKLAMA_ORNEK = 3            # aynı sınıftan gösterilecek benzer örnek sayısı


def aciklama_hesapla(name, kutu, cls, norm):
    """/api/acikla hesabı: seçili kutu (x1, y1, x2, y2) ve sınıf için gözlenebilir kanıtlar. norm=True ise kutu 0-1
    normalize gelir (istemci 640 px önizleme gösterir). Döner: sinif, ozet, kanit, ornek, karsit, ayrinti. Refactor Adım 6'da
    route'un içinden taşındı; hesap aynı."""
    with st.KILIT:
        ayar = ayarlar_oku()
        siniflar = read_classes()
        t = st.DURUM.get("tahmin")
        adlar = goruntu_adlari()
    esik = float(ayar["conf_on_etiket"])
    ad = lambda c: siniflar[c] if 0 <= c < len(siniflar) else f"sınıf {c}"   # noqa: E731
    kanit, oz = [], {}
    # 1) modelin bu kutu hakkındaki görüşü ve sınıf rekabeti
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(name).stem + ".json")) if t else None
    if norm:
        # İstemci 640px önizleme gördüğü için kutuyu normalize (0-1) gönderir; karşılaştırma özgün piksel uzayında yapılır
        if veri and veri.get("w"):
            W0, H0 = veri["w"], veri["h"]
        else:
            try:
                W0, H0 = O.goruntu_boyutu(find_image(name))
            except Exception:  # noqa: BLE001
                W0 = H0 = 1
        kutu = [kutu[0] * W0, kutu[1] * H0, kutu[2] * W0, kutu[3] * H0]
    adaylar = oneri_kutulari(veri, ayar) if veri else []
    ayni = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) == cls]
    en = max(ayni, key=lambda x: x[1], default=(None, 0.0))
    if en[0] is not None and en[1] >= 0.5:
        k = en[0]
        oz["guven"] = k[5]
        metin = f"Model bu kutuya {k[5]:.2f} güvenle {ad(cls)} dedi" + (f" (ham güven {k[7]:.2f}, kalibrasyondan önce)" if len(k) > 7 else "") + "."
        kanit.append({"yon": "+" if k[5] >= esik else "-", "metin": metin})
        if len(k) > 6:
            kanit.append({"yon": "+" if k[6] >= 0.7 else ("-" if k[6] < 0.55 else "·"),
                          "metin": f"Modelin kendi etiketine güveni (kalite puanı) {k[6]:.2f}: "
                                   + ("yüksek" if k[6] >= 0.7 else "düşük" if k[6] < 0.55 else "orta") + "."})
    else:
        kanit.append({"yon": "·", "metin": f"Model bu konumda {ad(cls)} önermemişti; kutu senin ya da başka bir kaynaktan."})
    rakip = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) != cls and _iou(kutu, k) >= 0.3]
    if rakip:
        r_ = max(rakip, key=lambda x: x[0][5])[0]
        kanit.append({"yon": "-", "metin": f"Aynı yerde {ad(int(r_[4]))} adayı da var ({r_[5]:.2f} güven): model sınıf konusunda kararsız."})
    elif en[0] is not None:
        kanit.append({"yon": "+", "metin": "Aynı yerde başka sınıftan aday yok: model sınıf konusunda tereddüt etmiyor."})
    # 2) boyut kanıtı
    import numpy as np

    dizin = boyut_dizini()
    w, h = max(1.0, kutu[2] - kutu[0]), max(1.0, kutu[3] - kutu[1])
    kenar = (w * h) ** 0.5
    boyut = {}
    for c, kutular in dizin.items():
        if len(kutular) < 5:
            continue
        k_ = np.array([((b[3] - b[1]) * (b[4] - b[2])) ** 0.5 for b in kutular])
        sira = float((k_ <= kenar).mean())
        boyut[c] = {"p10": round(float(np.percentile(k_, 10))), "p90": round(float(np.percentile(k_, 90))),
                    "sira": round(sira, 2), "n": len(k_)}
    oz["boyut"] = {"kenar": round(kenar), "w": round(w), "h": round(h), "sinif": boyut}
    b_ = boyut.get(str(cls))
    if b_:
        uygun = b_["p10"] * 0.8 <= kenar <= b_["p90"] * 1.25
        kanit.append({"yon": "+" if uygun else "-",
                      "metin": f"Boyutu {round(w)}×{round(h)} px. Etiketli {ad(cls)} kutularının %80'i {b_['p10']}–{b_['p90']} px "
                               f"arasında: bu kutu {'bu aralığa uyuyor' if uygun else ('bunlardan çok küçük' if kenar < b_['p10'] else 'bunlardan çok büyük')}."})
    for c, b2 in boyut.items():
        if int(c) == cls:
            continue
        uygun2 = b2["p10"] * 0.8 <= kenar <= b2["p90"] * 1.25
        kanit.append({"yon": "-" if uygun2 else "+",
                      "metin": f"Etiketli {ad(int(c))} kutularının %80'i {b2['p10']}–{b2['p90']} px: bu kutu "
                               + ("o boyuta da uyuyor, boyut tek başına ayırt etmiyor." if uygun2 else f"{ad(int(c))} için {'çok küçük' if kenar < b2['p10'] else 'çok büyük'}.")})
    # 3) zamansal kanıt: önceki ve sonraki kare
    try:
        i = adlar.index(name)
    except ValueError:
        i = -1
    for yon_ad, j in (("Önceki", i - 1), ("Sonraki", i + 1)):
        if i < 0 or not 0 <= j < len(adlar):
            continue
        kutular, kaynak = _kare_kutulari(adlar[j], esik)
        if not kaynak:
            continue
        es = max(((k, _iou(kutu, k)) for k in kutular), key=lambda x: x[1], default=(None, 0.0))
        kim = "senin etiketinde" if kaynak == "etiket" else "modelin önerisinde"
        if es[0] is not None and es[1] >= 0.3:
            c2 = es[0][4]
            kanit.append({"yon": "+" if c2 == cls else "-",
                          "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} {ad(c2)} var."})
        else:
            kanit.append({"yon": "·", "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} bir şey yok (nesne hareket etmiş ya da yeni görünmüş olabilir)."})
    # 4) benzer örnekler
    def benzer(c, n):
        lw, lh = np.log(w), np.log(h)
        aday_ = [b for b in dizin.get(str(c), []) if b[0] != name]
        aday_.sort(key=lambda b: abs(np.log(max(1, b[3] - b[1])) - lw) + abs(np.log(max(1, b[4] - b[2])) - lh))
        return [{"ad": b[0], "kutu": [round(v) for v in b[1:]], "cls": c} for b in aday_[:n]]
    ornek = benzer(cls, ACIKLAMA_ORNEK)
    karsit = [x for c in dizin if int(c) != cls for x in benzer(int(c), 2)]
    lehte = sum(1 for k in kanit if k["yon"] == "+")
    aleyhte = sum(1 for k in kanit if k["yon"] == "-")
    ozet = (f"{lehte} kanıt {ad(cls)} lehine, {aleyhte} kanıt aleyhine. "
            + ("Model bu kararda tutarlı görünüyor." if aleyhte == 0 and lehte >= 2
               else "Bu kutuyu dikkatle kontrol et." if aleyhte >= lehte else "Kanıtların çoğu kararı destekliyor."))
    return dict(sinif=ad(cls), ozet=ozet, kanit=kanit, ornek=ornek, karsit=karsit, ayrinti=oz)


def kirpinti_jpeg(yol, x1, y1, x2, y2):
    """/api/kirpinti hesabı: kutu çevresiyle küçük JPEG kırpıntı (resim yarı çözünürlükte çözülür). Resim çözülemezse None."""
    import cv2

    veri = np.fromfile(str(yol), dtype=np.uint8)
    img = cv2.imdecode(veri, cv2.IMREAD_REDUCED_COLOR_2)
    if img is None:
        return None
    x1, y1, x2, y2 = x1 / 2, y1 / 2, x2 / 2, y2 / 2
    pw, ph = max(12, (x2 - x1) * 0.5), max(12, (y2 - y1) * 0.5)
    H, W = img.shape[:2]
    a, b = int(max(0, x1 - pw)), int(max(0, y1 - ph))
    c, d = int(min(W, x2 + pw)), int(min(H, y2 + ph))
    kesit = img[b:d, a:c].copy()
    cv2.rectangle(kesit, (int(x1 - a), int(y1 - b)), (int(x2 - a), int(y2 - b)), (60, 200, 255), 1)
    olcek = 120 / max(1, kesit.shape[0])
    kesit = cv2.resize(kesit, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA if olcek < 1 else cv2.INTER_LINEAR)
    ok, jpg = cv2.imencode(".jpg", kesit, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return jpg.tobytes()
