"""Kare Çıkarma sayfasının canlı demoları: yalnız okur, diske hiçbir şey yazmaz.

Örnek kareler aktif veri setinin görüntülerinden eşit aralıkla alınır. Ölçüler seçim işçisinin
kullandığı fonksiyonlarla yapılır (kare_ayikla.olc/keskinlik/dhash/sec, kare_secim.celiski_puanlari,
sahi_engine, YoloVektorHook); demo kendi kopyasını tutmaz. Sonuçlar bellekte önbelleklenir.
"""
import functools
import threading
from pathlib import Path

import numpy as np

from backend.servisler.video import kare_ayikla as KA
from backend.servisler.video import kare_secim as S
from backend.utils import ortak as O

ORNEK = 36               # demoda kullanılan en fazla örnek kare
KUCUK = 320              # küçük resim genişliği (px)
BULANIKLIK = (0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3)   # keskinlik demosunun Gauss sigma basamakları (küçük resim pikseli)
PARCALAR = (320, 480, 640, 960, 1280)       # SAHI demosunun parça boyutları
SERIT = 5                # çelişki demosundaki ardışık kare sayısı
_MODEL_KILIDI = threading.Lock()


def ornek_adlari(adlar, adet=ORNEK):
    """Doğal sıradaki listeden zaman çizgisine eşit yayılmış en fazla `adet` ad."""
    adlar = list(adlar)
    if len(adlar) <= adet:
        return adlar
    return [adlar[round(i * (len(adlar) - 1) / (adet - 1))] for i in range(adet)]


def imza(images, adlar):
    """Önbellek anahtarı: klasör + her dosyanın adı, boyutu, değişme zamanı."""
    kok = Path(images)
    sonuc = []
    for ad in adlar:
        try:
            s = (kok / ad).stat()
        except OSError:
            continue
        sonuc.append((ad, s.st_size, s.st_mtime_ns))
    return str(kok), tuple(sonuc)


def kucult(img, genislik=KUCUK):
    import cv2
    h, w = img.shape[:2]
    if w <= genislik:
        return img
    return cv2.resize(img, (genislik, max(1, round(h * genislik / w))), interpolation=cv2.INTER_AREA)


def jpeg(img, kalite=82):
    import cv2
    ok, veri = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, kalite])
    if not ok:
        raise ValueError("Küçük resim kodlanamadı.")
    return veri.tobytes()


def renk_vektoru(img):
    """Model yokken yedek gömme: 8x4x4 HSV renk histogramı (128 boyut, L2 normlu)."""
    import cv2
    hsv = cv2.cvtColor(kucult(img, 160), cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256]).flatten()
    return h / max(float(np.linalg.norm(h)), 1e-12)


@functools.lru_cache(maxsize=4)
def olcumler(anahtar):
    """Her örnek kare için küçük resim, keskinlik (640 px, işçiyle aynı), dHash ve renk vektörü."""
    kok, dosyalar = anahtar
    sonuc = {}
    for ad, _, _ in dosyalar:
        img = O.goruntu_oku(Path(kok) / ad)
        if img is None:
            continue
        k, h = KA.olc(img, genislik=640)
        kucuk = kucult(img)
        sonuc[ad] = {"ad": ad, "k": k, "h": h, "W": img.shape[1], "H": img.shape[0],
                     "kucuk": jpeg(kucuk), "renk": renk_vektoru(img)}
    return sonuc


def keskinlik_seviyeleri(kucuk_jpeg):
    """Küçük resim gittikçe bulanıklaşırken Laplace varyansı (aynı keskinlik() fonksiyonu)."""
    import cv2
    gri = cv2.imdecode(np.frombuffer(kucuk_jpeg, np.uint8), cv2.IMREAD_GRAYSCALE)
    seviyeler = []
    for s in BULANIKLIK:
        g = cv2.GaussianBlur(gri, (0, 0), s) if s else gri
        seviyeler.append({"sigma": s, "varyans": round(KA.keskinlik(g), 1)})
    return seviyeler


def dhash_detay(img):
    """dHash'in görünen adımları: 9x8 gri ızgara ve 64 bit (KA.dhash ile aynı ölçek ve küçültme)."""
    import cv2
    gri = cv2.cvtColor(kucult(img, 640), cv2.COLOR_BGR2GRAY)
    kucuk = cv2.resize(gri, (9, 8), interpolation=cv2.INTER_AREA)
    bitler = np.unpackbits(KA.dhash(gri)).astype(int).tolist()
    return {"gri": kucuk.astype(int).tolist(), "bitler": bitler}


def pencere_secimleri(olcu, en_cok=12):
    """Her bütçe için eşit pencere sınırları ve seçilen kare (kare_ayikla.sec, benzerlik/bulanık kapalı)."""
    sonuc = {}
    for n in range(1, min(en_cok, len(olcu)) + 1):
        secilen, _, _ = KA.sec(olcu, n, 0, 0)
        gruplar = KA.pencerelere_bol(olcu, n)
        sonuc[n] = {"pencereler": [[g[0], g[-1]] for g in gruplar if g], "secilen": secilen}
    return sonuc


def pca2(x):
    """numpy PCA ile 2B; eksenler 0..1 aralığına ölçeklenir."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < 2:
        return np.full((len(x), 2), .5)
    x = x - x.mean(axis=0)
    _, _, vt = np.linalg.svd(x, full_matrices=False)
    p = x @ vt[:2].T
    if p.shape[1] < 2:
        p = np.hstack([p, np.zeros((len(p), 1))])
    alt, ust = p.min(axis=0), p.max(axis=0)
    return (p - alt) / np.where(ust - alt > 1e-12, ust - alt, 1)


@functools.lru_cache(maxsize=2)
def model_yukle(yol, _degisme):
    from ultralytics import YOLO
    return YOLO(yol)


def _model(meta):
    yol = Path(meta["yol"])
    return model_yukle(str(yol), yol.stat().st_mtime_ns)


@functools.lru_cache(maxsize=2)
def _yolo_olcumleri(anahtar, model_anahtar):
    from backend.servisler.model.sahi_engine import normal_tahmin
    from backend.servisler.model import sahi_degerlendirme as SD
    from backend.depolama.etiketler import label_path
    from backend.depolama.siniflar import read_classes
    from backend.utils.cikarim import sinif_eslemesi
    from backend.servisler.video.kare_vektor import YoloVektorHook
    kok, dosyalar = anahtar
    meta = dict(model_anahtar)
    model = _model(meta)
    esleme = sinif_eslemesi(meta.get("sinif_adlari"), read_classes())
    imgs = [(ad, O.goruntu_oku(Path(kok) / ad)) for ad, _, _ in dosyalar]
    imgs = [(ad, img) for ad, img in imgs if img is not None]
    sonuc = {}
    with _MODEL_KILIDI:
        if imgs:
            normal_tahmin(model, imgs[0][1], conf=.05, meta=meta)   # ısınma: kanca füzyondan sonra takılır
        with YoloVektorHook(model) as kanca:
            for ad, img in imgs:
                kanca.sifirla()
                kutular = normal_tahmin(model, img, conf=.05, meta=meta)
                etiket_yolu = label_path(Path(kok) / ad)
                karsilastirma = None
                if etiket_yolu.is_file():
                    gercek = SD.etiket_oku(etiket_yolu, img.shape[1], img.shape[0])
                    tahmin = [{**k, "cls": esleme.get(k["cls"], -1)} for k in kutular if k["score"] >= .25]
                    td, gd = SD.kutu_durumlari(tahmin, gercek)
                    karsilastirma = {"dogru": td.count("dogru"), "yanlis": td.count("yanlis"),
                                    "kacirilan": gd.count("kacirilan")}
                sonuc[ad] = {"v": kanca.al(), "u": O.kararsizlik([k["score"] for k in kutular]),
                             "kutu": sum(k["score"] >= .25 for k in kutular), "karsilastirma": karsilastirma}
    return sonuc


def vektorler(anahtar, olcu, model_meta):
    """Çeşitli/Akıllı seç demosu için 2B noktalar. Model varsa SPPF vektörü, yoksa renk histogramı."""
    adlar = [ad for ad, _, _ in anahtar[1] if ad in olcu]
    yolo, hata = None, None
    if model_meta:
        try:
            yolo = _yolo_olcumleri(anahtar, model_anahtari(model_meta))
        except Exception as e:  # noqa: BLE001 — demo, nedeni ekranda dürüstçe yazılır
            hata = f"{type(e).__name__}: {e}"
    if yolo:
        adlar = [ad for ad in adlar if ad in yolo]
        x = [yolo[ad]["v"] for ad in adlar]
    else:
        x = [olcu[ad]["renk"] for ad in adlar]
    p = pca2(x) if adlar else np.zeros((0, 2))
    noktalar = [{"ad": ad, "x": round(float(p[i, 0]), 4), "y": round(float(p[i, 1]), 4),
                 "k": round(olcu[ad]["k"], 1),
                 "u": round(yolo[ad]["u"], 4) if yolo else None,
                 "kutu": int(yolo[ad]["kutu"]) if yolo else None,
                 "karsilastirma": yolo[ad]["karsilastirma"] if yolo else None} for i, ad in enumerate(adlar)]
    return {"tur": "yolo" if yolo else "renk", "hata": hata, "noktalar": noktalar,
            "boyut": len(x[0]) if x else 0}


def etiket_kutulari(etiket_yolu, W, H):
    """YOLO etiketini piksel köşelerine çevirir: [(sınıf, x1, y1, x2, y2), ...]."""
    return [(c, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H)
            for c, cx, cy, w, h in O.etiket_oku(etiket_yolu)]


def celiski_seridi(kutular, gizli=(), uzunluk=SERIT, komsu=1, iou_esik=0.5):
    """Tek gerçek karenin etiketlerinden kurulan `uzunluk` karelik şeridin çelişki puanları.

    Nesneler ardışık karelerde yerinde kabul edilir; `gizli` (kare sırası, kutu sırası) çiftleri modelin
    o karede kaçırdığı kutulardır. Puan, seçim işçisinin celiski_puanlari fonksiyonuyla hesaplanır."""
    gizli = set(gizli)
    tespit = [[{"cls": c, "score": 1.0, "x1": x1, "y1": y1, "x2": x2, "y2": y2}
               for j, (c, x1, y1, x2, y2) in enumerate(kutular) if (i, j) not in gizli]
              for i in range(uzunluk)]
    return [round(float(p), 4) for p in
            S.celiski_puanlari(list(range(uzunluk)), tespit, komsu=komsu, iou_esik=iou_esik, guven_esik=0)]


def serit_karesi(kutu_sayilari, en_cok=12):
    """Şerit için örnek: kutusu olan, ekranda okunacak kadar az (<= en_cok) kutulu karelerin en kalabalığı."""
    uygun = [(n, i) for i, n in enumerate(kutu_sayilari) if 0 < n <= en_cok]
    if not uygun:
        uygun = [(n, i) for i, n in enumerate(kutu_sayilari) if n > 0]
    return max(uygun)[1] if uygun else None


def model_anahtari(meta):
    """Aktif model sözlüğünün önbellek anahtarı olabilen (değişmez) kısmı."""
    return tuple(sorted((k, tuple(v) if k == "sinif_adlari" and isinstance(v, list) else v)
                        for k, v in (meta or {}).items()
                        if isinstance(v, (str, int, float, bool, type(None)))
                        or (k == "sinif_adlari" and isinstance(v, list))))


@functools.lru_cache(maxsize=32)
def sahi_sonucu(model_anahtar, yol, _degisme, parca):
    """sahi_karsilastir'ın parça boyutu başına önbelleklenmiş hâli (görüntü değişirse anahtar değişir)."""
    img = O.goruntu_oku(yol)
    if img is None:
        raise ValueError("Görüntü okunamadı.")
    return sahi_karsilastir(dict(model_anahtar), img, parca)


def sahi_karsilastir(model_meta, img, parca):
    """Aynı karede normal tahmin ve SAHI tahmini (sahi_engine; seçim işçisiyle aynı ayarlar)."""
    from backend.servisler.model.sahi_engine import normal_tahmin, parca_baslangiclari, sahi_tahmin
    if parca not in PARCALAR:
        raise ValueError("Parça boyutu " + ", ".join(map(str, PARCALAR)) + " değerlerinden biri olmalı.")
    model = _model(model_meta)
    H, W = img.shape[:2]
    with _MODEL_KILIDI:
        normal = normal_tahmin(model, img, conf=.25, meta=model_meta)
        sahi = sahi_tahmin(None, None, tile=parca, overlap=.2, conf=.25, imgsz=640, model_obj=model, img=img,
                           secenek={"sinif_bazli": True})
    xs, ys = parca_baslangiclari(W, parca, .2), parca_baslangiclari(H, parca, .2)

    def kutu(k):
        return [round(k[a] / b, 5) for a, b in (("x1", W), ("y1", H), ("x2", W), ("y2", H))]

    return {"W": W, "H": H, "parca": parca, "normal": [kutu(k) for k in normal],
            "sahi": [kutu(k) for k in sahi.get("kutular", [])],
            "normal_detay": normal, "sahi_detay": sahi.get("kutular", []),
            "izgara": [[x / W, y / H, min(W, x + parca) / W, min(H, y + parca) / H] for y in ys for x in xs]}
