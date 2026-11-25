"""Açıklama (XAI) ekranının yardımcıları: kutu boyutu dizini ve bir karenin kutuları.
Refactor Adım 4'te app.py'den taşındı. /api/acikla ve /api/kirpinti route'larının içindeki hesaplama
Adım 6'da buraya çekilecek."""
import threading
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.cekirdek import durum as st
from backend.cekirdek.config import BOYUT_ORNEK_KARE
from backend.depolama.etiketler import etiketli_kume, label_path
from backend.depolama.goruntuler import etiketi_ortak_mi, find_image, goruntu_adlari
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


def _etiketci_gorur(etiketci):
    """Etiketçinin (anahtar) etiketini / model önerisini görebildiği kareler için süzgeç. Etiketçi kendi listesinde
    yalnız havuz karelerini ve onlardan kendi etiketlediklerini görür (bkz. /api/info); açıklama kanıtları da yalnız
    bunlardan alınır: test / tampon kareleri, etiketi başka resimle ortak kareler ve başkasının (yönetici, başka
    etiketçi, kör ikinci etiketin birincisi) etiketlediği kareler dışarıda kalır. Model önerileri (etiketsiz ya da
    henüz kontrol edilmemiş M kareler) etiketçiye zaten gösterildiği için görünür sayılır."""
    depo = st.CFG["etiketci"]
    kume = etiketli_kume() - model_etiket_kokleri()
    sonuc = {}

    def gorur(a):
        if a not in sonuc:
            sonuc[a] = (rol(a) == "havuz" and not etiketi_ortak_mi(a)
                        and (Path(a).stem not in kume or depo.sahip(a) == etiketci))
        return sonuc[a]
    return gorur


def aciklama_hesapla(name, kutu, cls, norm, etiketci=None):
    """/api/acikla hesabı: seçili kutu (x1, y1, x2, y2) ve sınıf için gözlenebilir kanıtlar. norm=True ise kutu 0-1
    normalize gelir (istemci 640 px önizleme gösterir). Döner: sinif, ozet, kanit, ornek, karsit, ayrinti. Refactor Adım 6'da
    route'un içinden taşındı; hesap aynı.
    etiketci=<anahtar> (etiketçi isteği): boyut istatistiği, komşu kare kanıtı ve benzer örnekler yalnız o etiketçinin
    görebildiği karelerden hesaplanır (_etiketci_gorur). None (yönetici): bütün kareler."""
    gorunur = _etiketci_gorur(etiketci) if etiketci else (lambda a: True)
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
    if etiketci:   # boyut yüzdelikleri de yalnız görünür karelerden: yoksa tek tek kutu boyutu geri çıkarılabiliyordu
        dizin = {c: [b for b in kutular if gorunur(b[0])] for c, kutular in dizin.items()}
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
        if i < 0 or not 0 <= j < len(adlar) or not gorunur(adlar[j]):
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
        aday_ = [b for b in dizin.get(str(c), []) if b[0] != name and gorunur(b[0])]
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


# ------------------------------------------------------------------ D-RISE benzeri ısı haritası (G3)
ISI_NOT = "Isı haritası modelin bu kutu için nereye duyarlı olduğunu gösterir; nedensellik kanıtı değildir."
ISI_TABAN_ESIK = 0.1          # maskesiz kırpıntıda hedefin benzerliği bunun altındaysa harita üretilmez
ISI_KIRPINTI_KAT = 3          # maskelenen bölge = kutunun uzun kenarının 3 katı (modelin gördüğü ölçekte)
ISI_KIRPINTI_EN_AZ = 64       # model pikseli; çok küçük kutuda maske hücreleri nesneden küçük kalmasın
_ISI_KILIT = threading.Lock()  # aynı anda tek ısı haritası: ekran kartı belleği paylaşılıyor


class IsiMesgul(RuntimeError):
    """Başka bir ısı haritası hesaplanıyor (uç 409 döner)."""


@lru_cache(maxsize=1)
def _isi_modeli(yol, _mtime):
    """Aktif modelin YOLO nesnesi; dosya değişince (mtime) yeniden yüklenir. Her istekte yüklemek ~1 sn sürerdi."""
    from ultralytics import YOLO

    return YOLO(yol)


def _isi_kutusu(name, kutu, kutu_no, cls, norm):
    """Açıklanacak kutu (özgün piksel) ve sınıfı. İstemci koordinat gönderdiyse o (kaydedilmemiş düzenleme de
    açıklanabilsin), yoksa kutu_no karenin kayıtlı etiketlerinden (etiket yoksa model önerilerinden) seçilir."""
    W0, H0 = O.goruntu_boyutu(find_image(name))
    if kutu is not None:
        if norm:
            kutu = [kutu[0] * W0, kutu[1] * H0, kutu[2] * W0, kutu[3] * H0]
        return [float(v) for v in kutu], int(cls), (W0, H0)
    kutular, _ = _kare_kutulari(name, float(ayarlar_oku()["conf_on_etiket"]))
    if kutu_no is None or not 0 <= kutu_no < len(kutular):
        raise ValueError(f"Bu karede {kutu_no} numaralı kutu yok ({len(kutular)} kutu var).")
    k = kutular[kutu_no]
    return [float(v) for v in k[:4]], int(k[4]), (W0, H0)


def _isi_sahnesi(on, kutu, karar):
    """Modelin bu kutu için gördüğü sahne: tam karede ön işlenmiş karenin imgsz'ye küçültülmüşü, parçalı modelde
    kutuyu en çok içeren parça (özgün çözünürlük). Döner: (sahne, ölçek, (ox, oy) sahnenin karedeki başlangıcı)."""
    import cv2

    from backend.utils.cikarim import parcalar

    H, W = on.shape[:2]
    if karar["tam_kare"]:
        olcek = min(1.0, karar["imgsz"] / max(H, W))   # Ultralytics de aynı boyuta indirir; önden yapılır, 500 kez değil
        sahne = on if olcek == 1 else cv2.resize(on, (round(W * olcek), round(H * olcek)), interpolation=cv2.INTER_AREA)
        return np.ascontiguousarray(sahne), olcek, (0, 0)
    x1, y1, x2, y2 = kutu
    en = max(parcalar(W, H, karar["imgsz"], .2),
             key=lambda t: max(0, min(x2, t[0] + t[2]) - max(x1, t[0])) * max(0, min(y2, t[1] + t[3]) - max(y1, t[1])))
    tx, ty, tw, th = en
    return np.ascontiguousarray(on[ty:ty + th, tx:tx + tw]), 1.0, (tx, ty)


def isi_haritasi_hesapla(name, kutu=None, cls=0, norm=False, n_maske=200, seed=0, kutu_no=None, izgara=8, p=0.5):
    """/api/acikla_isi hesabı: seçili kutu için D-RISE benzeri ısı haritası (backend/utils/drise.py).

    Model: aktif model (servisler/model/aktif.py), ortak çıkarım ayarıyla (utils/cikarim.py: ön küçültme, tam kare
    ya da parçalı). Model kareyi bugün nasıl görüyorsa öyle çalıştırılır (tam karede imgsz'ye küçültülmüş bütün kare,
    parçalıda kutuyu içeren parça); maskeler yalnız kutunun çevresindeki bölgeye (kutunun 3 katı, en az 64 model
    pikseli) uygulanır, sahnenin geri kalanı olduğu gibi kalır. N maske toplu çıkarımla çalıştırılır. Dosya yazmaz.
    Döner: izgara (32×32, 0-1) ya da None, kırpıntı ve kutu (özgün piksel), süre ve ayarlar.
    ValueError: model/kutu yok; IsiMesgul: başka harita hesaplanıyor."""
    from backend.servisler.model import aktif
    from backend.utils import drise
    from backend.utils.cikarim import cikarim_ayari, on_isle, sinif_eslemesi, toplu_tahmin

    m = aktif.agirlik()
    if not m or not Path(m["yol"]).is_file():
        raise ValueError("Seçili model yok. Model sekmesinden bir model seç.")
    siniflar = read_classes()
    adlar = m.get("sinif_adlari")
    kutu, cls, (W0, H0) = _isi_kutusu(name, kutu, kutu_no, cls, norm)
    # Sınıf adları bilinmeyen modelde numaralar proje sınıflarıyla aynı sayılır
    model_siniflari = ({mc for mc, pc in sinif_eslemesi(adlar, siniflar).items() if pc == cls}
                       if adlar is not None else {cls})
    ad_ = siniflar[cls] if 0 <= cls < len(siniflar) else f"sınıf {cls}"
    if not model_siniflari:
        raise ValueError(f"Seçili model ({m['ad']}) '{ad_}' sınıfını bilmiyor; harita hesaplanamaz.")
    cihaz = str(ayarlar_oku().get("cihaz") or "").strip()
    if not _ISI_KILIT.acquire(blocking=False):
        raise IsiMesgul("Başka bir ısı haritası hesaplanıyor. Bitince tekrar dene.")
    try:
        img = O.goruntu_oku(find_image(name))
        if img is None:
            raise ValueError("Görüntü okunamadı.")
        karar = cikarim_ayari(m, {"conf": 0.01})
        on, (sx, sy) = on_isle(img, karar["on_genislik"])
        k_on = [kutu[0] / sx, kutu[1] / sy, kutu[2] / sx, kutu[3] / sy]
        sahne, olcek, (ox, oy) = _isi_sahnesi(on, k_on, karar)
        sh, sw = sahne.shape[:2]
        # sahne (model pikseli) koordinatlarında kutu ve çevresindeki maskelenecek bölge
        x1, y1, x2, y2 = ((k_on[0] - ox) * olcek, (k_on[1] - oy) * olcek, (k_on[2] - ox) * olcek, (k_on[3] - oy) * olcek)
        kenar = max(ISI_KIRPINTI_KAT * max(x2 - x1, y2 - y1), ISI_KIRPINTI_EN_AZ)
        kw, kh = int(min(sw, round(kenar))), int(min(sh, round(kenar)))
        kx = int(min(max(0, round((x1 + x2) / 2 - kw / 2)), sw - kw))
        ky = int(min(max(0, round((y1 + y2) / 2 - kh / 2)), sh - kh))
        kirp = np.ascontiguousarray(sahne[ky:ky + kh, kx:kx + kw])
        hedef = [x1 - kx, y1 - ky, x2 - kx, y2 - ky]
        model = _isi_modeli(str(m["yol"]), Path(m["yol"]).stat().st_mtime_ns)
        k2 = dict(karar)   # aynı imgsz: letterbox modelin bugünkü tahminiyle aynı
        ek = {"device": cihaz} if cihaz else {}

        def tahminci(parcalar_):
            """Maskeli bölgeyi sahneye geri yapıştırır, sahneyi çalıştırır; kutuları bölge koordinatına taşır."""
            sahneler = []
            for prc in parcalar_:
                s_ = sahne.copy()
                s_[ky:ky + kh, kx:kx + kw] = prc
                sahneler.append(s_)
            return [(b - [kx, ky, kx, ky], g, c) for b, g, c in toplu_tahmin(model, sahneler, k2, batch=16, **ek)]
        t0 = time.perf_counter()
        sonuc = drise.hesapla(tahminci, kirp, hedef, model_siniflari,
                              n=n_maske, izgara=izgara, p=p, seed=seed, taban_esik=ISI_TABAN_ESIK)
        sure_ms = round((time.perf_counter() - t0) * 1000)
        cihaz_adi = str(getattr(getattr(model, "device", None), "type", "") or "") or cihaz
    finally:
        _ISI_KILIT.release()
    taban = round(float(sonuc["taban"]), 4)
    harita_var = taban >= ISI_TABAN_ESIK and sonuc["harita"] is not None
    gx = lambda v: round((v / olcek + ox) * sx)   # noqa: E731  sahne -> özgün piksel
    gy = lambda v: round((v / olcek + oy) * sy)   # noqa: E731
    sahne_adi = "tam kare" if karar["tam_kare"] else "kutuyu içeren parça"
    return {
        "izgara": np.round(drise.izgaraya_indir(sonuc["harita"]), 3).tolist() if harita_var else None,
        "mesaj": None if harita_var else "Model bu kutuyu maskesiz karede de bulamıyor; harita anlamlı değil.",
        "kirpinti": [gx(kx), gy(ky), gx(kx + kw), gy(ky + kh)],
        "kutu": [round(v, 1) for v in kutu], "boyut": [W0, H0], "sinif": ad_,
        "sure_ms": sure_ms, "n_maske": int(n_maske) if harita_var else 0, "istenen_maske": int(n_maske),
        "izgara_hucre": izgara, "p": p, "seed": seed, "ortme": drise.ORTME_DEGERI,
        "mod": (f"model {sahne_adi} {sw}×{sh} piksel gördü; yalnız kutu çevresindeki {kw}×{kh} bölge maskelendi"),
        "taban_benzerlik": taban, "yontem": drise.YONTEM, "model": m["ad"], "cihaz": cihaz_adi or None,
        "not_": ISI_NOT,
    }
