"""Saf ortak çıkarım: eğitim ölçeği, ad eşlemesi ve özgün piksel kutuları."""
import math
import pickle
import zipfile

import numpy as np


class _Yer:
    """Okunan .pt içindeki her sınıfın yerine geçer: hiçbir kod çalışmaz, yalnızca durum saklanır."""
    def __init__(self, *a, **k):
        pass

    def __setstate__(self, durum):
        self.__dict__["_durum"] = durum

    def __call__(self, *a, **k):
        return _Yer()


class _AdOkuyucu(pickle.Unpickler):
    def find_class(self, modul, ad):
        if (modul, ad) == ("collections", "OrderedDict"):
            import collections
            return collections.OrderedDict
        return _Yer   # torch/ultralytics sınıfları yüklenmez; bilinmeyen kod da çalıştırılmaz

    def persistent_load(self, kimlik):
        return None   # tensör verisi okunmaz


def pt_sinif_adlari(yol):
    """YOLO .pt dosyasındaki sınıf adları, torch'u yüklemeden (ms düzeyinde). Okunamazsa None.
    Eskiden her model için ayrı süreçte Ultralytics açılıyordu (model başına 4-6 sn); model listesi her
    açılışta bunu tekrarladığı için sayfa ve test takımı yavaşlıyordu."""
    try:
        with zipfile.ZipFile(yol) as z:
            ad = next((n for n in z.namelist() if n.endswith("data.pkl")), None)
            if ad is None:
                return None
            kayit = _AdOkuyucu(z.open(ad)).load()
    except Exception:  # noqa: BLE001 — bozuk ya da .pt olmayan dosya
        return None
    if not isinstance(kayit, dict):
        return None
    for anahtar in ("ema", "model"):
        m = kayit.get(anahtar)
        durum = m.__dict__.get("_durum") if isinstance(m, _Yer) else None
        parcalar_ = durum if isinstance(durum, tuple) else (durum,)
        for p in parcalar_:
            if isinstance(p, dict) and p.get("names") is not None:
                n = p["names"]
                return [str(v) for v in (n.values() if isinstance(n, dict) else n)]
    return None


def sinif_eslemesi(model_adlari, proje_siniflari):
    hedef = {str(ad).strip().lower(): i for i, ad in enumerate(proje_siniflari)}
    adlar = model_adlari.items() if isinstance(model_adlari, dict) else enumerate(model_adlari or [])
    return {int(i): hedef.get(str(ad).strip().lower()) for i, ad in adlar}


def sinif_hatasi(siniflar):
    return (f"Bu model senin sınıflarını ({', '.join(siniflar)}) bilmiyor; "
            "hazır COCO modeli olabilir. Model sekmesinden kendi eğittiğin modeli seç.")


def cikarim_ayari(meta, ayar=None):
    meta, ayar = meta or {}, ayar or {}
    tam = bool(ayar.get("tam_kare", meta.get("tam_kare", True)))
    imgsz = int(ayar.get("imgsz") or meta.get("imgsz") or 640)
    return {"tam_kare": tam, "imgsz": imgsz,
            "on_genislik": int(ayar.get("on_genislik", meta.get("genislik") or 0)),
            "parca": None if tam else imgsz,
            "conf": float(ayar.get("conf", ayar.get("guven", .25))),
            "iou": float(ayar.get("iou", ayar.get("nms_iou", .7)))}


def on_isle(img, genislik):
    h, w = img.shape[:2]
    if genislik and w > genislik:
        import cv2
        img = cv2.resize(img, (int(genislik), round(h * genislik / w)), interpolation=cv2.INTER_AREA)
    return img, (w / img.shape[1], h / img.shape[0])


def _modeli_hazirla(model, ayar):
    if isinstance(model, (str, bytes)):
        from ultralytics import YOLO
        model = YOLO(model)
    # Füzyondan önce cihazı eşitle: CPU'da/GPU'da ayrı füzyon küçük sayısal
    # farklar üretir. Modeli önceden .to() ile taşıyan işçi de aynı yolu izler.
    if hasattr(model, "to") and getattr(model, "predictor", None) is None:
        import torch
        cihaz = ayar.get("device") or (getattr(model, "overrides", {}) or {}).get("device")
        if cihaz is None:
            cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
        if str(cihaz).isdigit():
            cihaz = f"cuda:{cihaz}"
        model.to(cihaz)
    return model


def toplu_tahmin(model, resimler, karar, batch=16, **ayar):
    """Hazır (ön işlenmiş) resim listesini toplu çalıştırır; resim başına (kutular (k,4), skorlar, siniflar) numpy.
    Model sınıf numaraları döner (eşleme çağıranda). Ölçek/ön küçültme yapılmaz: çağıran resimleri zaten
    modelin göreceği boyutta verir (D-RISE kırpıntıları gibi). Bellek yetmezse parti yarıya iner."""
    model = _modeli_hazirla(model, ayar)
    cikti, k = [], 0
    while k < len(resimler):
        try:
            sonuc = model.predict(list(resimler[k:k + batch]), imgsz=karar["imgsz"], conf=karar["conf"],
                                  iou=karar["iou"], max_det=ayar.get("max_det", 100), verbose=False,
                                  **({"device": ayar["device"]} if ayar.get("device") is not None else {}))
        except Exception as e:  # noqa: BLE001
            if "out of memory" in str(e).lower() and batch > 1:
                import torch

                batch = max(1, batch // 2)
                torch.cuda.empty_cache()
                continue
            raise
        for r in sonuc:
            if r.boxes is None or len(r.boxes) == 0:
                cikti.append((np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=np.int64)))
            else:
                cikti.append((r.boxes.xyxy.cpu().numpy().astype(np.float64),
                              r.boxes.conf.cpu().numpy().astype(np.float64),
                              r.boxes.cls.cpu().numpy().astype(np.int64)))
        k += batch
    return cikti


def tahmin_et(model, img, karar, siniflar_esle=None, **ayar):
    model = _modeli_hazirla(model, ayar)
    img, (sx, sy) = on_isle(img, karar["on_genislik"])
    if karar["tam_kare"]:
        sonuc = model.predict(img, imgsz=karar["imgsz"], conf=karar["conf"], iou=karar["iou"],
                              max_det=ayar.get("max_det", 300), verbose=False,
                              **({"device": ayar["device"]} if ayar.get("device") is not None else {}))
        kutular = []
        for r in sonuc or []:
            if r.boxes is not None:
                for b in r.boxes:
                    kutular.append((int(b.cls[0]), float(b.conf[0]), *b.xyxy[0].tolist()))
    else:
        b, s, c = _parcali(model, img, karar, ayar)
        kutular = [(int(ci), float(si), *bi) for bi, si, ci in zip(b, s, c)]
    return [(c if siniflar_esle is None else siniflar_esle[c], g, x1*sx, y1*sy, x2*sx, y2*sy)
            for c, g, x1, y1, x2, y2 in kutular
            if siniflar_esle is None or siniflar_esle.get(c) is not None]


def _parcali(model, img, karar, ayar):
    batch = int(ayar.get("batch", 1))
    conf, max_det = karar["conf"], ayar.get("max_det", 300)
    H, W = img.shape[:2]
    tiles = parcalar(W, H, karar["imgsz"], ayar.get("ortusme", .2))
    kesitler = [np.ascontiguousarray(img[ty:ty + th, tx:tx + tw]) for (tx, ty, tw, th) in tiles]
    B, S, C, T, K = [], [], [], [], []
    k = 0
    while k < len(kesitler):
        try:
            sonuc = model.predict(kesitler[k:k + batch], imgsz=karar["imgsz"], conf=conf, iou=karar["iou"],
                                  max_det=max_det, verbose=False,
                                  **({"device": ayar["device"]} if ayar.get("device") is not None else {}))
        except Exception as e:  # noqa: BLE001
            if "out of memory" in str(e).lower() and batch > 1:
                import torch

                batch = max(1, batch // 2)
                torch.cuda.empty_cache()
                continue
            raise
        for j, r in enumerate(sonuc):
            tx, ty, tw, th = tiles[k + j]
            if r.boxes is None or len(r.boxes) == 0:
                continue
            xyxy = r.boxes.xyxy.cpu().numpy().astype(np.float64)
            kenar = (((tx > 0) & (xyxy[:, 0] <= 2)) | ((tx + tw < W) & (xyxy[:, 2] >= tw - 2))
                     | ((ty > 0) & (xyxy[:, 1] <= 2)) | ((ty + th < H) & (xyxy[:, 3] >= th - 2)))
            xyxy[:, [0, 2]] += tx
            xyxy[:, [1, 3]] += ty
            B.append(xyxy)
            S.append(r.boxes.conf.cpu().numpy().astype(np.float64))
            C.append(r.boxes.cls.cpu().numpy().astype(np.int64))
            T.append(np.full(len(xyxy), k + j))
            K.append(kenar)
        k += batch
    if not B:
        return np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=np.int64)
    return parca_birlestir(np.concatenate(B), np.concatenate(S), np.concatenate(C),
                             np.concatenate(T), np.concatenate(K))

def parca_konumlari(uzunluk, boyut, ortusme):
    """Bir eksen boyunca parça başlangıçları. Parçalar eşit aralıklı dağıtılır, son parça kenara dayanır.
    Gerçek örtüşme istenen örtüşmeden az olmaz."""
    if uzunluk <= boyut:
        return [0]
    adim = max(1, int(round(boyut * (1 - ortusme))))
    n = math.ceil((uzunluk - boyut) / adim) + 1
    return sorted({int(round(i * (uzunluk - boyut) / (n - 1))) for i in range(n)})

def parcalar(W, H, boyut, ortusme):
    """[(x, y, w, h), ...] parça listesi."""
    pw, ph = min(boyut, W), min(boyut, H)
    return [(x, y, pw, ph) for y in parca_konumlari(H, boyut, ortusme) for x in parca_konumlari(W, boyut, ortusme)]

def parca_birlestir(kutular, skorlar, siniflar, parca_no, kenarda, iou_esik=0.5, ios_tek=0.85, ios_cift=0.5, hiza=0.8):
    """Parçalardan gelen tahminleri tek görüntüde birleştirir.

    Örtüşen parçalar aynı nesneyi iki kez bulabilir; parça kenarında kesilen nesne de iki yarım kutu olarak
    gelebilir. Kural: FARKLI parçalardan gelen, aynı sınıftaki iki kutu
      - IoU >= iou_esik ise aynı nesnedir: yüksek skorlu kutu kalır,
      - parça kenarında kesilmiş kutular aynı nesnenin parçaları olabilir; birleşim kutusu alınır. v3.6'da temkinli:
          * yalnızca biri kenardaysa: kesik parça diğerinin neredeyse tamamen içinde olmalı (IoS >= ios_tek, 0,85),
          * ikisi de kenardaysa (büyük nesne iki parçaya bölünmüş): IoS >= ios_cift (0,5),
          * ve iki kutu en az bir eksende hizalı olmalı (o eksendeki örtüşme / kısa kenar >= hiza, 0,8).
        Böylece kesik bir insan, yanındaki BAŞKA bir insanla tek kutuda birleşmez (grup kutusu oluşmaz).
    Aynı parçanın kendi kutularına dokunulmaz (onları model zaten kendi içinde ayıkladı).
    Her parçadan en fazla bir kutu birleştirilir, böylece yan yana iki insan tek kutuya dönmez.
    """
    kutular = np.asarray(kutular, dtype=np.float64).reshape(-1, 4)
    n = len(kutular)
    if n == 0:
        return kutular, np.zeros(0), np.zeros(0, dtype=np.int64)
    sira = np.argsort(-np.asarray(skorlar), kind="stable")
    b = kutular[sira].copy()
    s = np.asarray(skorlar, dtype=np.float64)[sira]
    c = np.asarray(siniflar, dtype=np.int64)[sira]
    t = np.asarray(parca_no, dtype=np.int64)[sira]
    k = np.asarray(kenarda, dtype=bool)[sira]
    alan = np.clip(b[:, 2] - b[:, 0], 0, None) * np.clip(b[:, 3] - b[:, 1], 0, None)
    canli = np.ones(n, dtype=bool)
    ob, os_, oc = [], [], []
    for i in range(n):
        if not canli[i]:
            continue
        canli[i] = False
        bi = b[i].copy()
        aday = np.nonzero(canli & (c == c[i]) & (t != t[i]))[0]
        if len(aday):
            ix1 = np.maximum(b[i, 0], b[aday, 0])
            iy1 = np.maximum(b[i, 1], b[aday, 1])
            ix2 = np.minimum(b[i, 2], b[aday, 2])
            iy2 = np.minimum(b[i, 3], b[aday, 3])
            kes = np.clip(ix2 - ix1, 0, None) * np.clip(iy2 - iy1, 0, None)
            iou = kes / np.maximum(alan[i] + alan[aday] - kes, 1e-9)
            ios = kes / np.maximum(np.minimum(alan[i], alan[aday]), 1e-9)
            ox, oy = np.clip(ix2 - ix1, 0, None), np.clip(iy2 - iy1, 0, None)
            gx = np.minimum(b[i, 2] - b[i, 0], b[aday, 2] - b[aday, 0])
            gy = np.minimum(b[i, 3] - b[i, 1], b[aday, 3] - b[aday, 1])
            hizali = np.maximum(ox / np.maximum(gx, 1e-9), oy / np.maximum(gy, 1e-9)) >= hiza
            iki_kenar, tek_kenar = k[i] & k[aday], k[i] ^ k[aday]
            parcali = hizali & ((iki_kenar & (ios >= ios_cift)) | (tek_kenar & (ios >= ios_tek)))
            esles = (iou >= iou_esik) | parcali
            if esles.any():
                sec = aday[esles]
                anahtar = (iou + ios)[esles]
                gorulen = set()
                for j in sec[np.argsort(-anahtar, kind="stable")]:
                    if t[j] in gorulen:
                        continue
                    gorulen.add(int(t[j]))
                    canli[j] = False
                    if k[i] or k[j]:
                        bi[0], bi[1] = min(bi[0], b[j, 0]), min(bi[1], b[j, 1])
                        bi[2], bi[3] = max(bi[2], b[j, 2]), max(bi[3], b[j, 3])
        ob.append(bi)
        os_.append(s[i])
        oc.append(c[i])
    return np.array(ob).reshape(-1, 4), np.array(os_), np.array(oc, dtype=np.int64)
