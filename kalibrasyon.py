"""
Güven kalibrasyonu (Faz 4, Modül 2).

Sorun: YOLO'nun güven puanı gerçek bir olasılık değildir. Modern ağlar genellikle aşırı güvenlidir: "0,9" dediği
kutuların %90'ı doğru çıkmaz (Guo vd., On Calibration of Modern Neural Networks, ICML 2017). Bu puanla eşik
seçmek, kararsızlık hesaplamak ya da pseudo label'a güvenmek yanıltıcıdır.

Çözüm: doğrulama karelerinde modelin kutularını gerçek etiketlerle eşleştirip (IoU >= 0,5, aynı sınıf), her kutu
için "doğru mu" bilgisini çıkarırız. Sonra güveni, gerçekleşen doğruluk oranına uyacak biçimde düzelten küçük bir
dönüşüm öğreniriz. Dönüşüm her sınıf için ayrıdır, çünkü sınıfların aşırı güveni farklı olabilir.

Ortak arayüz (yeni yöntem eklemek için bir sınıf yazıp YONTEMLER'e eklemek yeter):
    ogren(skor, dogru) -> self        skor: [n] 0-1 güven, dogru: [n] 0/1
    donustur(skor)     -> [n]          kalibre güven
    sozluk()           -> dict         JSON'a yazılacak parametreler
    sozlukten(d)       -> nesne        (sınıf metodu)

Yöntemler:
    otomatik  : VARSAYILAN. Önce sıcaklık ölçekleme denenir; doğrulama setinde güven hatası (ECE) yüksek kalır ve
                Platt belirgin biçimde daha iyi sonuç verirse o sınıf için Platt kullanılır. Gerekçe: sıcaklık yalnızca
                güvenleri 0,5'e doğru çeker ya da iter; model HER güven seviyesinde sistematik iyimserse (ör. 0,9 dediği
                kutuların %30'u doğru) bunu düzeltemez. Platt'taki kayma terimi bunu düzeltir.
    sicaklik  : Temperature Scaling, tek parametre T. Sırayı bozmaz, aşırı uyum riski en düşük.
    platt     : Platt Scaling, iki parametre (eğim, kayma). Sistematik kaymayı da düzeltir.
    izotonik  : Isotonic Regression (PAV). En esnek; çok veri ister (en az 200 örnek), yoksa sıcaklığa düşer.

Ölçüler: ECE (beklenen kalibrasyon hatası) ve MCE (en büyük kalibrasyon hatası), 15 eşit aralıkla
(Naeini vd., AAAI 2015; Guo vd. 2017).
"""
import math

import numpy as np

EPS = 1e-6
KUTU_SAYISI = 15            # ECE için güven aralığı sayısı (Guo vd. 2017 ile aynı)
MCE_MIN_ORNEK = 20          # MCE'ye yalnızca en az bu kadar örnekli aralıklar girer (gürültüyü önler)
SINIF_MIN_ORNEK = 50        # bir sınıfın kendi kalibratörü için gereken en az örnek; azsa genel kalibratör
IZOTONIK_MIN_ORNEK = 200    # izotonik regresyon bundan az örnekte aşırı uyar; sıcaklığa düşülür


def _logit(p):
    p = np.clip(np.asarray(p, dtype=np.float64), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))   # taşmayı önle


def _nll(p, y):
    """Negatif log olabilirlik (ikili çapraz entropi). Kalibrasyonun en aza indirdiği ölçü."""
    p = np.clip(p, EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _altin_oran(f, a, b, adim=60):
    """Tek boyutlu, tek tepeli bir fonksiyonun en küçük noktası (altın oran araması). scipy gerektirmez."""
    oran = (math.sqrt(5) - 1) / 2
    c, d = b - oran * (b - a), a + oran * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(adim):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - oran * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + oran * (b - a)
            fd = f(d)
    return (a + b) / 2


# ------------------------------------------------------------------ yöntemler
class Kimlik:
    """Dönüşüm yok (kalibrasyon kapalı ya da veri yetersiz)."""
    ad = "kimlik"

    def ogren(self, skor, dogru):
        return self

    def donustur(self, skor):
        return np.asarray(skor, dtype=np.float64)

    def sozluk(self):
        return {"yontem": self.ad}

    @classmethod
    def sozlukten(cls, d):
        return cls()


class Sicaklik(Kimlik):
    """Temperature Scaling: p' = sigmoid(logit(p) / T).
    T > 1 güvenleri 0,5'e doğru çeker (aşırı güvenli model), T < 1 uçlara iter (çekingen model).
    Tek parametre olduğu için az veriyle bile güvenle öğrenilir ve sınıf içindeki sırayı korur, yani AP değişmez."""
    ad = "sicaklik"

    def __init__(self, T=1.0):
        self.T = float(T)

    def ogren(self, skor, dogru):
        z, y = _logit(skor), np.asarray(dogru, dtype=np.float64)
        logT = _altin_oran(lambda lt: _nll(_sigmoid(z / math.exp(lt)), y), math.log(0.05), math.log(20.0))
        self.T = float(math.exp(logT))
        return self

    def donustur(self, skor):
        return _sigmoid(_logit(skor) / self.T)

    def sozluk(self):
        return {"yontem": self.ad, "T": round(self.T, 6)}

    @classmethod
    def sozlukten(cls, d):
        return cls(d.get("T", 1.0))


class Platt(Kimlik):
    """Platt Scaling: p' = sigmoid(a * logit(p) + b). Lojistik regresyon, Newton yöntemiyle (birkaç adım).
    Sıcaklıktan farkı b kaymasıdır: model her güvende sistematik olarak iyimserse onu da düzeltir."""
    ad = "platt"

    def __init__(self, a=1.0, b=0.0):
        self.a, self.b = float(a), float(b)

    def ogren(self, skor, dogru, adim=100, l2=1e-3):
        z, y = _logit(skor), np.asarray(dogru, dtype=np.float64)
        X = np.c_[z, np.ones_like(z)]
        w = np.array([1.0, 0.0])

        def kayip(w_):
            return _nll(_sigmoid(X @ w_), y) + 0.5 * l2 * float(w_ @ w_)

        k = kayip(w)
        for _ in range(adim):
            p = _sigmoid(X @ w)
            g = X.T @ (p - y) / len(y) + l2 * w
            H = (X * (p * (1 - p))[:, None]).T @ X / len(y) + l2 * np.eye(2)
            yon = np.linalg.solve(H, g)
            # Sönümlü Newton: kayıp azalana kadar adımı yarıya indir (uç güvenlerde saf Newton ıraksar)
            t = 1.0
            while t > 1e-4:
                w_yeni = w - t * yon
                k_yeni = kayip(w_yeni)
                if k_yeni <= k:
                    break
                t /= 2
            if t <= 1e-4:
                break
            w, k = w_yeni, k_yeni
            if np.abs(t * yon).max() < 1e-7:
                break
        self.a, self.b = float(max(w[0], 1e-3)), float(w[1])   # a > 0: sıra korunur
        return self

    def donustur(self, skor):
        return _sigmoid(self.a * _logit(skor) + self.b)

    def sozluk(self):
        return {"yontem": self.ad, "a": round(self.a, 6), "b": round(self.b, 6)}

    @classmethod
    def sozlukten(cls, d):
        return cls(d.get("a", 1.0), d.get("b", 0.0))


class Izotonik(Kimlik):
    """Isotonic Regression (havuzlayarak komşu ihlallerini düzelt, PAV). Güvene göre artan, en esnek dönüşüm.
    Çok veri ister; az veride basamaklı ve aşırı uyumlu olur. Sonuç parçalı doğrusal ara değerlemeyle uygulanır."""
    ad = "izotonik"

    def __init__(self, x=None, y=None):
        self.x = np.asarray(x if x is not None else [0.0, 1.0], dtype=np.float64)
        self.y = np.asarray(y if y is not None else [0.0, 1.0], dtype=np.float64)

    def ogren(self, skor, dogru):
        o = np.argsort(skor, kind="stable")
        s, d = np.asarray(skor, dtype=np.float64)[o], np.asarray(dogru, dtype=np.float64)[o]
        # PAV: her blok (ortalama, ağırlık, sol uç, sağ uç)
        blok = []
        for si, di in zip(s, d):
            blok.append([di, 1.0, si, si])
            while len(blok) > 1 and blok[-2][0] > blok[-1][0]:
                y2, w2, _, r2 = blok.pop()
                y1, w1, l1, _ = blok.pop()
                blok.append([(y1 * w1 + y2 * w2) / (w1 + w2), w1 + w2, l1, r2])
        xs = [(b[2] + b[3]) / 2 for b in blok]
        ys = [b[0] for b in blok]
        self.x = np.r_[0.0, xs, 1.0]
        self.y = np.clip(np.r_[ys[0], ys, ys[-1]], EPS, 1 - EPS)
        return self

    def donustur(self, skor):
        return np.interp(np.asarray(skor, dtype=np.float64), self.x, self.y)

    def sozluk(self):
        # Çok blok olabilir; JSON'u şişirmemek için en çok 64 noktaya seyreltilir (eğri şekli korunur).
        k = np.unique(np.linspace(0, len(self.x) - 1, min(len(self.x), 64)).astype(int))
        return {"yontem": self.ad, "x": [round(float(v), 5) for v in self.x[k]],
                "y": [round(float(v), 5) for v in self.y[k]]}

    @classmethod
    def sozlukten(cls, d):
        return cls(d.get("x"), d.get("y"))


YONTEMLER = {c.ad: c for c in (Kimlik, Sicaklik, Platt, Izotonik)}
VARSAYILAN_YONTEM = "otomatik"
SECENEKLER = ("otomatik", "sicaklik", "platt", "izotonik", "kimlik")
OTOMATIK_ECE_ESIGI = 0.03     # sıcaklıktan sonra ECE bunun altındaysa sıcaklık yeterli sayılır
OTOMATIK_IYILESME = 0.8       # Platt, sıcaklığın ECE'sinin en fazla %80'ini veriyorsa seçilir (belirgin iyileşme)


# ------------------------------------------------------------------ sınıf başına kalibratör
class SinifKalibratoru:
    """Her sınıf için ayrı bir kalibratör; örneği az olan sınıf genel kalibratörü kullanır.
    'Taşıt' ile 'insan'ın aşırı güveni farklıdır: tek bir dönüşüm ikisini birden düzeltemez."""

    def __init__(self, yontem=VARSAYILAN_YONTEM, sinif=None, genel=None, ornek=None, secim=None):
        self.yontem = yontem if yontem in SECENEKLER else VARSAYILAN_YONTEM
        self.secim = secim or {}          # otomatik modda hangi sınıfa hangi yöntem seçildi (rapor için)
        self.sinif = sinif or {}          # {"0": kalibratör}
        self.genel = genel or Kimlik()
        self.ornek = ornek or {}          # {"0": n, "genel": n}

    def _yeni(self, n):
        y = self.yontem
        if y == "izotonik" and n < IZOTONIK_MIN_ORNEK:
            y = "sicaklik"
        return YONTEMLER[y]()

    def _ogren_tek(self, skor, dogru, anahtar):
        """Tek bir sınıf (ya da genel) için kalibratör. Otomatik modda sıcaklık ile Platt karşılaştırılır;
        karşılaştırma yalnızca bu veride (doğrulama seti) yapılır, test setine bakılmaz."""
        if self.yontem != "otomatik":
            return self._yeni(len(skor)).ogren(skor, dogru)
        ts = Sicaklik().ogren(skor, dogru)
        e_ts = ece_mce(ts.donustur(skor), dogru)["ece"]
        if e_ts is None or e_ts <= OTOMATIK_ECE_ESIGI:
            self.secim[anahtar] = "sicaklik"
            return ts
        pl = Platt().ogren(skor, dogru)
        e_pl = ece_mce(pl.donustur(skor), dogru)["ece"]
        if e_pl is not None and e_pl < OTOMATIK_IYILESME * e_ts:
            self.secim[anahtar] = "platt"
            return pl
        self.secim[anahtar] = "sicaklik"
        return ts

    def ogren(self, skor, dogru, sinif):
        skor, dogru, sinif = (np.asarray(skor, dtype=np.float64), np.asarray(dogru, dtype=np.float64),
                              np.asarray(sinif, dtype=np.int64))
        self.ornek = {"genel": int(len(skor))}
        if len(skor) >= 2 and 0 < dogru.sum() < len(dogru):
            self.genel = self._ogren_tek(skor, dogru, "genel")
        for c in np.unique(sinif):
            m = sinif == c
            self.ornek[str(int(c))] = int(m.sum())
            dc = dogru[m]
            if m.sum() >= SINIF_MIN_ORNEK and 0 < dc.sum() < len(dc):
                self.sinif[str(int(c))] = self._ogren_tek(skor[m], dc, str(int(c)))
        return self

    def donustur(self, skor, sinif):
        skor = np.asarray(skor, dtype=np.float64)
        sinif = np.asarray(sinif, dtype=np.int64)
        cikti = self.genel.donustur(skor) if len(skor) else skor.copy()
        for c, kal in self.sinif.items():
            m = sinif == int(c)
            if m.any():
                cikti[m] = kal.donustur(skor[m])
        return np.clip(cikti, 0.0, 1.0)

    def sozluk(self):
        return {"yontem": self.yontem, "genel": self.genel.sozluk(), "secim": self.secim,
                "sinif": {c: k.sozluk() for c, k in self.sinif.items()}, "ornek": self.ornek}

    @classmethod
    def sozlukten(cls, d):
        if not d:
            return cls("kimlik")

        def yap(x):
            return YONTEMLER.get((x or {}).get("yontem"), Kimlik).sozlukten(x or {})

        return cls(d.get("yontem", VARSAYILAN_YONTEM), {c: yap(v) for c, v in (d.get("sinif") or {}).items()},
                   yap(d.get("genel")), d.get("ornek"), d.get("secim"))


# ------------------------------------------------------------------ ölçüler
def guvenilirlik(skor, dogru, kutu=KUTU_SAYISI):
    """Güvenilirlik diyagramı verisi: her güven aralığında ortalama güven, gerçek doğruluk ve örnek sayısı.
    İyi kalibre bir modelde her aralıkta ortalama güven ≈ doğruluk (köşegen)."""
    skor = np.asarray(skor, dtype=np.float64)
    dogru = np.asarray(dogru, dtype=np.float64)
    kenar = np.linspace(0, 1, kutu + 1)
    idx = np.clip(np.digitize(skor, kenar[1:-1]), 0, kutu - 1)
    sonuc = []
    for i in range(kutu):
        m = idx == i
        n = int(m.sum())
        sonuc.append({"alt": round(float(kenar[i]), 4), "ust": round(float(kenar[i + 1]), 4), "n": n,
                      "guven": round(float(skor[m].mean()), 4) if n else None,
                      "dogruluk": round(float(dogru[m].mean()), 4) if n else None})
    return sonuc


def ece_mce(skor, dogru, kutu=KUTU_SAYISI, mce_min=MCE_MIN_ORNEK):
    """ECE = Σ (n_k / n) |doğruluk_k - güven_k|,   MCE = max_k |doğruluk_k - güven_k| (yeterli örnekli aralıklarda)."""
    skor = np.asarray(skor, dtype=np.float64)
    if len(skor) == 0:
        return {"ece": None, "mce": None, "n": 0}
    ece, mce = 0.0, 0.0
    for b in guvenilirlik(skor, dogru, kutu):
        if not b["n"]:
            continue
        fark = abs(b["dogruluk"] - b["guven"])
        ece += b["n"] / len(skor) * fark
        if b["n"] >= mce_min:
            mce = max(mce, fark)
    return {"ece": round(ece, 4), "mce": round(mce, 4), "n": int(len(skor))}


def ozet_metin(T):
    """Sıcaklığın insan diliyle anlamı (Model sekmesi ve Kılavuz için)."""
    if T is None:
        return None
    if T > 1.15:
        return "Model aşırı güvenliydi; güvenleri gerçek doğruluğa göre aşağı çekildi."
    if T < 0.87:
        return "Model çekingendi; güvenleri gerçek doğruluğa göre yukarı çekildi."
    return "Modelin güvenleri zaten gerçek doğruluğa yakındı; çok az düzeltme gerekti."


# ------------------------------------------------------------------ eşleştirmeden örnek çıkarma
def ornekler(tahmin, gercek, nc, min_skor=0.05):
    """Kalibrasyon verisi: her tahmin kutusu için (güven, doğru mu, sınıf).
    Doğru = aynı sınıftan bir gerçek kutuyla IoU >= 0,5 (her gerçek kutu en fazla bir kez, yüksek güven önce).
    Bu, mAP50'nin TP tanımıyla aynıdır; ortak.sinif_eslesmeleri ile hesaplanır, kod tekrarı yok."""
    from backend.utils import ortak as O

    es = O.sinif_eslesmeleri(tahmin, gercek, nc)
    s_l, d_l, c_l = [], [], []
    for c, (_n_gt, skor, tp) in es.items():
        m = skor >= min_skor
        s_l.append(skor[m])
        d_l.append(tp[m, 0].astype(np.float64))
        c_l.append(np.full(int(m.sum()), int(c)))
    if not s_l:
        return np.zeros(0), np.zeros(0), np.zeros(0, dtype=np.int64)
    return np.concatenate(s_l), np.concatenate(d_l), np.concatenate(c_l)
