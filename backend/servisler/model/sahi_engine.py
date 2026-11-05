"""SAHI benzeri slicing aided hyper inference (ultralytics tabanlı, harici sahi paketi gerektirmez).

Akış (Akyon vd., ICIP 2022, Bölüm 3): görüntü örtüşen parçalara bölünür, her parça modelde ayrı taranır,
kutular orijinal koordinatlara taşınır ve birleştirilir. İsteğe bağlı olarak tam kare tahmini (FI) de eklenir.

v5.15 seçenekleri (hepsi opsiyonel; varsayılanlar v5.14 davranışının aynısıdır):
  tam_kare     : normal (tam kare) tahmin kutularını SAHI sonucuna ekler. Büyük nesneler küçük parçalara
                 sığmadığı için makalede büyük nesne AP'sini geri getiren adım budur.
  birlestirme  : "nms" (eski: kutular silinir) | "nmm" (eşleşen kutular tek kutuda birleşir, SAHI paketindeki
                 GREEDYNMM gibi). Parça kenarında ikiye bölünen nesne NMS ile iki kutu kalabilir; NMM birleştirir.
  metrik       : "iou" (kesişim / birleşim) | "ios" (kesişim / küçük kutunun alanı). Kesik parça, tam kutunun
                 içinde kaldığında IoU düşük ama IOS yüksektir; çift sayımı IOS yakalar.
  sinif_bazli  : True ise yalnızca aynı sınıftaki kutular birbirini bastırır/birleştirir.
  esik         : eşleşme eşiği (varsayılan 0.5).
"""
from typing import Dict, Any, List, Optional

import numpy as np

VARSAYILAN_SECENEK = {"tam_kare": False, "birlestirme": "nms", "metrik": "iou", "sinif_bazli": False, "esik": 0.5}
_PARCA_TOPLU = 8   # aynı anda modele verilen parça sayısı (bellek / hız dengesi)


def secenekleri_dogrula(secenek: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Eksik alanları varsayılanla doldurur, geçersiz değerde ValueError verir."""
    s = dict(VARSAYILAN_SECENEK)
    s.update({k: v for k, v in (secenek or {}).items() if k in VARSAYILAN_SECENEK and v is not None})
    s["tam_kare"] = bool(s["tam_kare"])
    s["sinif_bazli"] = bool(s["sinif_bazli"])
    s["birlestirme"] = str(s["birlestirme"]).lower()
    s["metrik"] = str(s["metrik"]).lower()
    s["esik"] = float(s["esik"])
    if s["birlestirme"] not in ("nms", "nmm"):
        raise ValueError("birlestirme 'nms' veya 'nmm' olmalı.")
    if s["metrik"] not in ("iou", "ios"):
        raise ValueError("metrik 'iou' veya 'ios' olmalı.")
    if not 0.05 <= s["esik"] <= 0.95:
        raise ValueError("Birleştirme eşiği 0.05–0.95 arasında olmalı.")
    return s


def goruntu_oku(yol):
    """Türkçe karakterli Windows yollarında da çalışan okuma (cv2.imread bu yollarda None döner)."""
    import cv2
    try:
        veri = np.fromfile(str(yol), dtype=np.uint8)
    except OSError:
        return None
    if veri.size == 0:
        return None
    return cv2.imdecode(veri, cv2.IMREAD_COLOR)


def parca_baslangiclari(uzunluk: int, tile: int, overlap: float) -> List[int]:
    """Parça başlangıçları; son parça kenara yaslanır. v5.14 hesabıyla birebir aynı."""
    adim = max(1, int(tile * (1 - overlap)))
    xs = list(range(0, max(1, uzunluk - tile + 1), adim))
    if not xs or xs[-1] + tile < uzunluk:
        xs.append(max(0, uzunluk - tile))
    return sorted(set(xs))


def _eslesme_kutu(ref, b, idx, metrik):
    """ref kutusu (x1,y1,x2,y2) ile b[idx] kutuları arasındaki IoU ya da IOS."""
    x1, y1, x2, y2 = b[idx, 0], b[idx, 1], b[idx, 2], b[idx, 3]
    alan_ref = max(0.0, ref[2] - ref[0]) * max(0.0, ref[3] - ref[1])
    alan = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    kes = (np.clip(np.minimum(ref[2], x2) - np.maximum(ref[0], x1), 0, None)
           * np.clip(np.minimum(ref[3], y2) - np.maximum(ref[1], y1), 0, None))
    payda = np.minimum(alan_ref, alan) if metrik == "ios" else alan_ref + alan - kes
    return kes / np.maximum(payda, 1e-9)


def _eslesme(b, i, rest, metrik):
    return _eslesme_kutu(b[i], b, rest, metrik)


def _nms(boxes, scores, iou_esik=0.5):
    """Sınıftan bağımsız IoU-NMS (v5.14 ile aynı; geriye dönük uyumluluk için korunur)."""
    if not boxes:
        return []
    b = np.asarray(boxes, dtype=float)
    s = np.asarray(scores, dtype=float)
    sira = np.argsort(-s, kind="stable")
    tut = []
    while len(sira) > 0:
        i = sira[0]
        tut.append(int(i))
        if len(sira) == 1:
            break
        rest = sira[1:]
        sira = rest[_eslesme(b, i, rest, "iou") < iou_esik]
    return tut


# NMM'de büyüyen birleşik kutu, ilk eşleşmeden sonra yalnızca büyük ölçüde (bu oranda) örttüğü kutuları yutar.
# Parça kenarında kesilen büyük nesnenin dikey parçası, yatay parçalarla büyüyen kutunun tamamen içindedir (≈1).
# Kalabalıkta yan yana duran ayrı nesneler ise büyüyen kutuya ancak yarı yarıya girer (≈0,5): eskiden eşik
# büyüyen kutuya da kullanıcı eşiğiyle uygulandığı için zincirleme birleşip 8 kişiyi tek dev kutu yapıyordu.
NMM_BUYUME_ESIGI = 0.8


def kutulari_birlestir(kutular: List[Dict[str, Any]], birlestirme="nms", metrik="iou", esik=0.5,
                       sinif_bazli=False) -> List[Dict[str, Any]]:
    """Kutu listesini (x1,y1,x2,y2,score,cls) NMS ya da NMM ile birleştirir.

    NMS: en yüksek skorlu kutu kalır, eşleşenler silinir.
    NMM: en yüksek skorlu kutu, eşleşen kutuların hepsini kapsayacak şekilde büyütülür (birleşim kutusu);
         skor en yüksek skordur, sınıf en yüksek skorlu kutunun sınıfıdır.
    """
    if not kutular:
        return []
    b = np.asarray([[k["x1"], k["y1"], k["x2"], k["y2"]] for k in kutular], dtype=float)
    s = np.asarray([k["score"] for k in kutular], dtype=float)
    c = np.asarray([k["cls"] for k in kutular])
    alan = np.clip(b[:, 2] - b[:, 0], 0, None) * np.clip(b[:, 3] - b[:, 1], 0, None)
    sira = np.lexsort((-alan, -s))   # önce skor, eşitse büyük kutu (tam kutu, kesik parçadan önce gelsin)
    cikti = []
    while len(sira) > 0:
        i, kalan = sira[0], sira[1:]
        ref = b[i].copy()
        tur_esik = esik   # ilk tur: kutunun kendisiyle standart eşik; sonraki turlar: büyüyen kutuyla sıkı eşik
        while len(kalan):
            eslesen = _eslesme_kutu(ref, b, kalan, metrik) >= tur_esik
            if sinif_bazli:
                eslesen &= c[kalan] == c[i]
            if not eslesen.any():
                break
            if birlestirme == "nmm":
                # birleşik kutu büyüdükçe yeniden karşılaştır: iki ayrı parça kenarında (yatay + dikey) kesilen
                # büyük nesnenin parçaları, ilk kutuyla değil büyüyen kutuyla eşleşir
                grup = kalan[eslesen]
                ref = np.array([min(ref[0], b[grup, 0].min()), min(ref[1], b[grup, 1].min()),
                                max(ref[2], b[grup, 2].max()), max(ref[3], b[grup, 3].max())])
                kalan = kalan[~eslesen]
                tur_esik = max(esik, NMM_BUYUME_ESIGI)
            else:
                kalan = kalan[~eslesen]
                break
        cikti.append({"x1": float(ref[0]), "y1": float(ref[1]), "x2": float(ref[2]), "y2": float(ref[3]),
                      "score": float(s[i]), "cls": int(c[i])})
        sira = kalan
    return cikti


def _sonuctan_kutular(r, dx=0, dy=0):
    out = []
    if r is None or getattr(r, "boxes", None) is None:
        return out
    for bb in r.boxes:
        bx1, by1, bx2, by2 = bb.xyxy[0].tolist()
        out.append({"x1": bx1 + dx, "y1": by1 + dy, "x2": bx2 + dx, "y2": by2 + dy,
                    "score": float(bb.conf[0]), "cls": int(bb.cls[0])})
    return out


def on_kucult(img, genislik=0):
    """Seçim işinde kaydedilecek/tahmin edilecek kareyi aynı ölçekte tutar."""
    if genislik and img.shape[1] > genislik:
        import cv2
        k = genislik / img.shape[1]
        return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return img


def normal_tahmin(model, img, conf=0.25, imgsz=640, meta=None, ayar=None):
    """Ortak çıkarımın SAHI sözlük biçimi; koordinatlar özgün kare üzerindedir."""
    from backend.utils.cikarim import cikarim_ayari, tahmin_et
    karar = cikarim_ayari(meta, {"conf": conf, **({"imgsz": imgsz} if meta is None else {}), **(ayar or {})})
    return [{"cls": c, "score": g, "x1": x1, "y1": y1, "x2": x2, "y2": y2}
            for c, g, x1, y1, x2, y2 in tahmin_et(model, img, karar)]


def sahi_tahmin(model_yolu, goruntu_yolu, tile=1024, overlap=0.2, conf=0.25, imgsz=640, model_obj=None,
                secenek=None, img=None, tam_kare_kutular=None, batch=None):
    """Görüntüyü tile'lara böler, her tile'da YOLO çalıştırır, koordinatları birleştirir.

    v5.15: parçalar diske yazılmadan bellekten, toplu (batch) olarak modele verilir. Eskiden her parça görüntünün
    yanına geçici .jpg olarak yazılıyordu: hem yavaştı hem de JPEG yeniden sıkıştırması sonucu hafifçe değiştiriyordu.
    """
    s = secenekleri_dogrula(secenek)
    if img is None:
        img = goruntu_oku(goruntu_yolu)
    if img is None:
        return {"hata": "görüntü okunamadı"}
    H, W = img.shape[:2]
    if model_obj is None:
        from ultralytics import YOLO
        model_obj = YOLO(str(model_yolu))
    xs = parca_baslangiclari(W, tile, overlap)
    ys = parca_baslangiclari(H, tile, overlap)

    parcalar = []
    for y in ys:
        for x in xs:
            x2, y2 = min(W, x + tile), min(H, y + tile)
            if x2 - x < 32 or y2 - y < 32:
                continue
            parcalar.append((x, y, img[y:y2, x:x2]))

    ham = []
    toplu = max(1, int(batch or _PARCA_TOPLU))
    for k in range(0, len(parcalar), toplu):
        grup = parcalar[k:k + toplu]
        sonuclar = model_obj.predict([p[2] for p in grup], imgsz=imgsz, conf=conf, verbose=False) or []
        for (x, y, _), r in zip(grup, sonuclar):
            ham.extend(_sonuctan_kutular(r, x, y))

    tam_kare_eklendi = 0
    if s["tam_kare"]:
        if tam_kare_kutular is None:
            tam_kare_kutular = normal_tahmin(model_obj, img, conf, imgsz)
        ham.extend(dict(k) for k in tam_kare_kutular)
        tam_kare_eklendi = len(tam_kare_kutular)

    taban = {"tile_sayisi": len(xs) * len(ys), "tile": tile, "overlap": overlap, "boyut": [W, H],
             "ham_kutu": len(ham), "tam_kare_kutu": tam_kare_eklendi, "secenek": s}
    if not ham:
        return {"kutu_sayisi": 0, "kutular": [], **taban}

    if s == VARSAYILAN_SECENEK:
        # v5.14 yolu: sınıftan bağımsız IoU-NMS (sonuçlar eski sürümle aynı kalsın)
        tut = _nms([[k["x1"], k["y1"], k["x2"], k["y2"]] for k in ham], [k["score"] for k in ham], s["esik"])
        kutular = [ham[i] for i in tut]
    else:
        kutular = kutulari_birlestir(ham, s["birlestirme"], s["metrik"], s["esik"], s["sinif_bazli"])
    return {"kutu_sayisi": len(kutular), "kutular": kutular, **taban}


def sahi_vs_normal(model_yolu, goruntu_yolu, tile=1024, overlap=0.2, conf=0.25, imgsz=640, model_obj=None,
                   secenek=None, meta=None):
    """Normal YOLO vs SAHI karşılaştırması. Görüntü bir kez okunur, normal tahmin FI için yeniden kullanılır."""
    if model_obj is None:
        from ultralytics import YOLO
        model_obj = YOLO(str(model_yolu))
    img = goruntu_oku(goruntu_yolu)
    if img is None:
        rapor = {"normal_kutu": 0, "sahi_kutu": 0, "tile_sayisi": 0, "tile": tile, "overlap": overlap,
                 "hata": "görüntü okunamadı"}
        return rapor, {"hata": "görüntü okunamadı", "kutular": [], "normal_kutular": []}
    normal = normal_tahmin(model_obj, img, conf, imgsz, meta=meta)
    sahi_sonuc = sahi_tahmin(model_yolu, goruntu_yolu, tile, overlap, conf, imgsz, model_obj=model_obj,
                             secenek=secenek, img=img, tam_kare_kutular=normal)
    sahi_sonuc["normal_kutular"] = normal
    rapor = {
        "normal_kutu": len(normal),
        "sahi_kutu": sahi_sonuc.get("kutu_sayisi", 0),
        "tile_sayisi": sahi_sonuc.get("tile_sayisi", 0),
        "tile": tile,
        "overlap": overlap,
    }
    return rapor, sahi_sonuc
