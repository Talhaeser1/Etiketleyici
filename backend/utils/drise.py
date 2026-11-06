"""D-RISE benzeri ısı haritası: saf numpy parçalar (maske üretimi, benzerlik, birikim).

Yöntem (Petsiuk vd., "Black-box Explanation of Object Detectors via Saliency Maps", CVPR 2021; ayrıntı:
docs/literatur/19-drise.md): resmin rastgele bölgeleri yumuşak kenarlı maskelerle örtülür, dedektör her maskeli
resimde yeniden çalışır. Hedef kutu bir maskede ne kadar "hâlâ bulunuyorsa" o maske o kadar ağırlık alır;
harita = Σ ağırlık_i · maske_i.

YOLOv8/11'de ayrı nesnelik puanı yok ve NMS sonrası yalnız en yüksek sınıfın güveni geliyor. Bu yüzden ağırlık
makaledeki IoU × sınıf benzerliği × nesnelik değil, IoU × (hedef sınıftaki kutunun güveni)'dir. Ekranda bu
nedenle "D-RISE benzeri" denir.

Bu dosya proje içinden hiçbir şey import etmez (utils kuralı). Model çağrısı `tahminci` adlı bir fonksiyonla
dışarıdan verilir; servis katmanı (servisler/kalite/aciklama.py) bunu ortak çıkarımla (utils/cikarim.py) kurar.
"""
import numpy as np

ORTME_DEGERI = 114        # Ultralytics dolgu grisi: siyah leke drone karesinde modeli fazladan yanıltabilir
YONTEM = "D-RISE benzeri, kara kutu örtme"


def _ara_matris(n_cikis, n_izgara, hucre, kayma):
    """Çift doğrusal büyütmenin bir eksendeki ağırlık matrisi (n_cikis × n_izgara).

    RISE: s hücrelik ızgara (s+1)·C piksele büyütülür, sonra [0, C) aralığında rastgele kaydırılıp kesilir.
    Çıkış pikseli u'nun ızgaradaki karşılığı ((u + kayma) + 0,5) · s / ((s+1)·C) − 0,5."""
    u = np.arange(n_cikis, dtype=np.float64) + kayma
    g = (u + 0.5) * n_izgara / ((n_izgara + 1) * hucre) - 0.5
    g = np.clip(g, 0, n_izgara - 1)
    i0 = np.floor(g).astype(int)
    i1 = np.minimum(i0 + 1, n_izgara - 1)
    t = g - i0
    m = np.zeros((n_cikis, n_izgara), dtype=np.float64)
    m[np.arange(n_cikis), i0] += 1 - t
    m[np.arange(n_cikis), i1] += t
    return m


def maske_uret(rng, izgara, p, boyut):
    """Tek maske: boyut = (yükseklik, genişlik), değerler [0, 1] (float32)."""
    h, w = boyut
    g = (rng.random((izgara, izgara)) < p).astype(np.float64)
    ch, cw = int(np.ceil(h / izgara)), int(np.ceil(w / izgara))
    dy, dx = rng.integers(0, ch), rng.integers(0, cw)
    return (_ara_matris(h, izgara, ch, dy) @ g @ _ara_matris(w, izgara, cw, dx).T).astype(np.float32)


def maske_partileri(n, izgara, p, boyut, seed, parti=16):
    """N maskeyi `parti`lık dilimler hâlinde üretir (bellekte hepsi birden tutulmaz). Aynı seed → aynı maskeler."""
    rng = np.random.default_rng(seed)
    kalan = int(n)
    while kalan > 0:
        k = min(parti, kalan)
        yield np.stack([maske_uret(rng, izgara, p, boyut) for _ in range(k)])
        kalan -= k


def maskeler(n, izgara, p, boyut, seed):
    """N maskenin tamamı (n, h, w). Testler ve küçük N için; servis maske_partileri'ni kullanır."""
    parcalar = list(maske_partileri(n, izgara, p, boyut, seed, parti=max(1, int(n))))
    return parcalar[0] if parcalar else np.zeros((0, *boyut), dtype=np.float32)


def ortule(img, maske, deger=ORTME_DEGERI, fark=None):
    """Maskeli resim: açık yer (1) resim, örtülü yer (0) gri. img (h, w, 3) uint8.
    img·M + d·(1−M) = (img − d)·M + d; fark = img − d (float32) çağıran tarafından bir kez hesaplanabilir
    (500 maskede her seferinde yeniden dönüştürmek süreyi birkaç saniye uzatıyordu)."""
    if fark is None:
        fark = img.astype(np.float32) - deger
    out = fark * maske[..., None]
    out += deger + 0.5   # yuvarlama
    return out.astype(np.uint8)


def iou(kutu, kutular):
    """Bir kutu ile kutu dizisi arasındaki IoU (x1, y1, x2, y2)."""
    k = np.asarray(kutular, dtype=np.float64).reshape(-1, 4)
    if not len(k):
        return np.zeros(0)
    ix = np.clip(np.minimum(kutu[2], k[:, 2]) - np.maximum(kutu[0], k[:, 0]), 0, None)
    iy = np.clip(np.minimum(kutu[3], k[:, 3]) - np.maximum(kutu[1], k[:, 1]), 0, None)
    kes = ix * iy
    a = max(0.0, kutu[2] - kutu[0]) * max(0.0, kutu[3] - kutu[1])
    b = np.clip(k[:, 2] - k[:, 0], 0, None) * np.clip(k[:, 3] - k[:, 1], 0, None)
    return kes / np.maximum(a + b - kes, 1e-9)


def benzerlik(hedef, sinif, kutular, skorlar, siniflar):
    """max_j IoU(hedef, kutu_j) · güven_j, yalnız hedef sınıftaki kutular üzerinde. sinif tek sayı ya da küme
    (modelde birden çok sınıf aynı proje sınıfına eşlenebilir). Uygun kutu yoksa 0."""
    hedefler = {int(sinif)} if np.isscalar(sinif) else {int(s) for s in sinif}
    c = np.asarray(siniflar, dtype=np.int64).reshape(-1)
    uygun = np.isin(c, list(hedefler))
    if not uygun.any():
        return 0.0
    k = np.asarray(kutular, dtype=np.float64).reshape(-1, 4)[uygun]
    s = np.asarray(skorlar, dtype=np.float64).reshape(-1)[uygun]
    return float(np.max(iou(hedef, k) * s))


def topla(agirliklar, maskeler_):
    """Σ w_i · M_i (h, w). Bir partinin katkısı; servis partiler boyunca toplar."""
    return np.tensordot(np.asarray(agirliklar, dtype=np.float64), np.asarray(maskeler_, dtype=np.float64), axes=1)


def izgaraya_indir(harita, n=32):
    """Haritayı n×n blok ortalamasına indirir ve 0-1 aralığına normalize eder (JSON yanıtı küçük kalsın)."""
    h, w = harita.shape
    ys = np.linspace(0, h, n + 1).astype(int)
    xs = np.linspace(0, w, n + 1).astype(int)
    kucuk = np.array([[harita[ys[i]:max(ys[i + 1], ys[i] + 1), xs[j]:max(xs[j + 1], xs[j] + 1)].mean()
                       for j in range(n)] for i in range(n)])
    alt, ust = float(kucuk.min()), float(kucuk.max())
    return (kucuk - alt) / (ust - alt) if ust > alt else np.zeros_like(kucuk)


def hesapla(tahminci, img, hedef, sinif, n=200, izgara=8, p=0.5, seed=0, parti=16, ortme=ORTME_DEGERI, taban_esik=0.0):
    """D-RISE benzeri harita.

    tahminci : f(list[np.ndarray]) -> list[(kutular (k,4), skorlar (k,), siniflar (k,))], resim başına bir öğe
    img      : (h, w, 3) uint8 kırpıntı; hedef: kırpıntı koordinatlarında (x1, y1, x2, y2)
    Döner: {"harita": (h, w) float64 ham birikim / (N·p), "taban": maskesiz benzerlik, "agirliklar": (N,)}
    Taban 0 ya da taban_esik'in altındaysa maskeler hiç çalıştırılmaz (harita anlamsız olurdu, süre boşa giderdi)."""
    taban = benzerlik(hedef, sinif, *tahminci([img])[0])
    sonuc = {"taban": taban, "harita": None, "agirliklar": np.zeros(0)}
    if taban <= 0 or taban < taban_esik:
        return sonuc
    boyut = img.shape[:2]
    harita = np.zeros(boyut, dtype=np.float64)
    agirliklar = []
    fark = img.astype(np.float32) - ortme
    for M in maske_partileri(n, izgara, p, boyut, seed, parti):
        cikti = tahminci([ortule(img, m, ortme, fark) for m in M])
        w = [benzerlik(hedef, sinif, *c) for c in cikti]
        harita += topla(w, M)
        agirliklar.extend(w)
    sonuc.update(harita=harita / max(1e-9, n * p), agirliklar=np.asarray(agirliklar))
    return sonuc
