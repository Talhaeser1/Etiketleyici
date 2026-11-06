"""Videodan seçim: yan etkisiz numpy algoritmaları; Flask/torch yüklemez.

Kare numaraları sıfır tabanlıdır. Seed aynı motor/sürümde tekrarlanabilirlik sağlar.
Yakınlık ve test dışlamaları bütçeden önce gelir; sonuç daha kısa olabilir.
"""
import bisect
import importlib.util

import numpy as np

from backend.servisler.aktif_ogrenme.oncelik import eslestir


def _girdiler(kareler, degerler):
    no = np.asarray(kareler, dtype=np.int64)
    x = np.asarray(degerler)
    if no.ndim != 1 or len(no) != len(x) or len(np.unique(no)) != len(no):
        raise ValueError("Kare numaraları tekil ve ölçülerle aynı uzunlukta olmalı.")
    if not np.isfinite(x).all():
        raise ValueError("Ölçüler sonlu sayılardan oluşmalı.")
    return no, x


def bulanik_ele(kareler, keskinlikler, yuzde=10.0):
    no, x = _girdiler(kareler, keskinlikler)
    if not 0 <= yuzde <= 100:
        raise ValueError("Bulanıklık yüzdesi 0–100 arasında olmalı.")
    at = set(np.lexsort((no, x))[:int(len(no) * yuzde / 100)].tolist())
    return [int(n) for i, n in enumerate(no) if i not in at]


def tekrar_at(kareler, hashler, min_aralik=15, hamming_esik=6):
    # Ölçüm ve Hamming uygulaması tek yerde kalır; OpenCV yalnız bu yöntemde yüklenir.
    from backend.servisler.video.kare_ayikla import hamming

    no, x = _girdiler(kareler, hashler)
    secilen, son = [], None
    for i in np.argsort(no, kind="stable"):
        if son is not None and (no[i] - no[son] < min_aralik or hamming(x[i], x[son]) < hamming_esik):
            continue
        secilen.append(int(no[i]))
        son = i
    return secilen


def kume_motoru():
    if importlib.util.find_spec("faiss") is not None:
        return "faiss"
    if importlib.util.find_spec("sklearn") is not None:
        return "sklearn"
    raise ImportError("Kurulu değil: pip install scikit-learn (veya faiss-cpu)")


def kume_sec(kareler, vektorler, keskinlikler, butce, *, temsilci="keskin", seed=42, motor="otomatik"):
    no, x = _girdiler(kareler, vektorler)
    _, sharp = _girdiler(kareler, keskinlikler)
    if temsilci not in ("keskin", "merkez"):
        raise ValueError("Temsilci keskin veya merkez olmalı.")
    if not len(no) or butce <= 0:
        return []
    x = np.ascontiguousarray(x, dtype=np.float32)
    k = min(int(butce), len(np.unique(x, axis=0)))
    motor = kume_motoru() if motor == "otomatik" else motor
    if motor == "faiss":
        import faiss
        km = faiss.Kmeans(x.shape[1], k, niter=30, nredo=1, seed=int(seed), gpu=False)
        km.train(x)
        _, labels = km.index.search(x, 1)
        labels, merkezler = labels[:, 0], km.centroids
    elif motor == "sklearn":
        from sklearn.cluster import MiniBatchKMeans
        km = MiniBatchKMeans(n_clusters=k, random_state=int(seed), n_init=3,
                            batch_size=max(256, 3 * k), reassignment_ratio=0)
        labels = km.fit_predict(x)
        merkezler = km.cluster_centers_
    else:
        raise ValueError("Bilinmeyen kümeleme motoru.")
    secilen = []
    for label in sorted(np.unique(labels)):
        idx = np.flatnonzero(labels == label)
        olcu = -sharp[idx] if temsilci == "keskin" else np.sum((x[idx] - merkezler[label]) ** 2, axis=1)
        secilen.append(int(no[idx[np.lexsort((no[idx], olcu))[0]]]))
    return secilen


def k_merkez_sec(kareler, vektorler, butce, *, seed=42):
    no, x = _girdiler(kareler, vektorler)
    if not len(no) or butce <= 0:
        return []
    x = x.astype(np.float64)
    ilk = int(np.random.default_rng(seed).integers(len(no)))
    secilen = [ilk]
    uzak = np.sum((x - x[ilk]) ** 2, axis=1)
    while len(secilen) < min(butce, len(no)):
        idx = int(np.lexsort((no, -uzak))[0])
        if uzak[idx] <= 1e-12:
            break
        secilen.append(idx)
        uzak = np.minimum(uzak, np.sum((x - x[idx]) ** 2, axis=1))
    return no[secilen].astype(int).tolist()


def akilli_sec(kareler, vektorler, puanlar, butce, *, seed=42):
    no, x = _girdiler(kareler, vektorler)
    _, puan = _girdiler(kareler, puanlar)
    if not len(no) or butce <= 0:
        return []
    if np.any(puan < 0):
        raise ValueError("Puanlar negatif olamaz.")
    x = x.astype(np.float64)
    rng = np.random.default_rng(seed)
    ilk = int(np.lexsort((no, -puan))[0])
    secilen = [ilk]
    uzak = np.sum((x - x[ilk]) ** 2, axis=1)
    while len(secilen) < min(butce, len(no)):
        agirlik = uzak * puan
        agirlik[uzak <= 1e-12] = 0
        toplam = agirlik.sum()
        if toplam <= 0:
            break
        idx = int(rng.choice(len(no), p=agirlik / toplam))
        secilen.append(idx)
        uzak = np.minimum(uzak, np.sum((x - x[idx]) ** 2, axis=1))
    return no[secilen].astype(int).tolist()


def celiski_puanlari(kareler, tespitler, *, komsu=2, iou_esik=0.5, guven_esik=0.25):
    """Her komşu çifti için iki taraftaki eşleşmeyen kutular / toplam kutular.

    Merkez kare boşken komşular doluysa da hatayı yakalar. Sınır komşusu yoksa
    o karşılaştırma yapılmaz; tracker veya iz kimliği oluşturmaz.
    """
    def kutular(liste):
        tut = [t for t in liste if t["score"] >= guven_esik]
        return [[t[k] for k in ("x1", "y1", "x2", "y2")] for t in tut], [t["cls"] for t in tut]

    veriler = {int(n): kutular(t) for n, t in zip(kareler, tespitler)}
    sonuc = []
    for no in kareler:
        b, c = veriler[int(no)]
        eksik = toplam = 0
        for kom in (int(no) - komsu, int(no) + komsu):
            if kom not in veriler:
                continue
            bk, ck = veriler[kom]
            n, _, _ = eslestir(b, c, bk, ck, esik=iou_esik)
            toplam += len(b) + len(bk)
            eksik += len(b) + len(bk) - 2 * n
        sonuc.append(eksik / max(1, toplam))
    return np.asarray(sonuc)


def az_sinif_puanlari(tespitler, sinif_sayilari, *, alfa=0.5):
    sayim = {int(c): max(0, int(n)) for c, n in sinif_sayilari.items()}
    en_cok = max(1, max(sayim.values(), default=0))
    return np.asarray([sum((1 - abs(2 * float(t["score"]) - 1)) *
                          (en_cok / max(1, sayim.get(int(t["cls"]), 0))) ** alfa
                          for t in liste) for liste in tespitler])


def yakinlik_uygula(sirali_kareler, butce, *, pay=15, test_kareleri=(), test_pay=60, mevcut_kareler=()):
    if butce <= 0:
        return []
    test = sorted(set(int(n) for n in test_kareleri))
    mevcut = set(int(n) for n in mevcut_kareler)
    secilen, sirali = [], []
    for no in map(int, sirali_kareler):
        if no in mevcut:
            continue
        i = bisect.bisect_left(test, no - test_pay)
        if i < len(test) and test[i] <= no + test_pay:
            continue
        i = bisect.bisect_left(sirali, no - pay)
        if i < len(sirali) and sirali[i] <= no + pay:
            continue
        secilen.append(no)
        bisect.insort(sirali, no)
        if len(secilen) == butce:
            break
    return secilen


def esit_pencere_sirasi(kareler, keskinlikler, butce, *, pay=15, test_kareleri=(), test_pay=60, mevcut_kareler=()):
    """Eşit pencere: kareler bütçe kadar eşit zaman penceresine bölünür (kare_ayikla.pencerelere_bol) ve her
    pencereden yakınlık kurallarını geçen en keskin kare alınır. Böylece bir pencerenin en keskin karesi komşu
    pencereninkine çok yakınsa yerine aynı pencerenin sıradaki karesi gelir. Sıranın sonuna kalan kareler
    keskinlik sırasıyla eklenir (aday kalmayan pencereler yüzünden bütçe dolmazsa kullanılır)."""
    from backend.servisler.video.kare_ayikla import pencerelere_bol

    no, k = _girdiler(kareler, keskinlikler)
    if not len(no) or butce <= 0:
        return []
    duzen = np.argsort(no, kind="stable")
    no, k = no[duzen], k[duzen]
    kural = dict(pay=pay, test_kareleri=test_kareleri, test_pay=test_pay, mevcut_kareler=mevcut_kareler)
    secilen = []
    for grup in pencerelere_bol([{"zaman": float(n)} for n in no], min(int(butce), len(no))):
        aday = [int(no[i]) for i in sorted(grup, key=lambda i: (-k[i], no[i]))]
        secilen = yakinlik_uygula(secilen + aday, len(secilen) + 1, **kural)
    tut = set(secilen)
    return secilen + [int(no[i]) for i in np.lexsort((no, -k)) if int(no[i]) not in tut]


def sahi_karari(egitim_bilgisi, secim="otomatik"):
    if secim not in ("otomatik", "acik", "kapali"):
        raise ValueError("SAHI otomatik, acik veya kapali olmalı.")
    bilgi = egitim_bilgisi or {}
    imgsz, genislik = bilgi.get("imgsz"), bilgi.get("egitim_genislik")
    olcek = float(imgsz) / float(genislik) if imgsz and genislik else None
    biliniyor = olcek is not None and olcek > 0
    return {"acik": secim == "acik" or (secim == "otomatik" and biliniyor and abs(olcek - 1) <= 0.05),
            "olcek": olcek, "secim": secim,
            "uyari": "" if biliniyor else "Modelin nasıl eğitildiği bilinmiyor; SAHI elle seçilmeli"}
