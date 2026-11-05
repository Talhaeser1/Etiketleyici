"""
Etiketli Video Önizleme (v4.6): senin doğru etiketlerini videoda görselleştirir ve etiketsiz karelerde kutuyu devam
ettirir. Bu bir OTOMATİK ETİKETLEME DEĞİLDİR; yalnızca görselleştirme ve takiptir.

KESİN KURALLAR (kodda da uygulanır):
  * labels klasörüne, veri setine hiçbir şey yazılmaz. Etiket klasörü yalnızca OKUNUR; çıktı klasörü etiket klasörünün
    içinde olamaz (main() reddeder). Yeni .txt etiketi üretilmez.
  * YOLO / Ultralytics / torch çalıştırılmaz, hiç içe aktarılmaz. Nesne araması (detection) yapılmaz.
  * "Bu karede insan/taşıt var mı?" sorusu hiç sorulmaz. Kutular yalnızca etiketten gelir ve hareketle taşınır.
  * Otomatik etiketleme koduyla (video_etiket.py, egitim.py ...) hiçbir bağı yoktur: bu dosya onları içe aktarmaz.

Akış (videoyu bir kez baştan sona okur):
  Etiket dosyası olan kare = REFERANS. Kutular o karedeki etiketlerdir (yeşil düz çizgi).
  Sonraki etiketsiz karelerde her kutu, seçilen yöntemle bir önceki kareden bu kareye TAŞINIR (turuncu kesikli):
    optik_akis (varsayılan): kutunun içindeki köşe noktalarının LK optik akışı (medyan kayma); yetmezse şablon kayması.
    kalman                 : aynı akış ölçümü sabit hızlı Kalman filtresinden geçer; ölçüm yoksa hız ile ilerler.
    basit                  : kutu, kamera kaymasıyla (tüm kare faz korelasyonu) taşınır; nesne sabit varsayılır.
  Kutunun o karede gösterilip gösterilmeyeceğine "kareler benziyor mu" sorusu karar verir: kutu bölgesi, referans
  karedeki kutu bölgesiyle SSIM ile karşılaştırılır (taşınan konumun çevresinde yalnızca küçük bir hizalama payı ile;
  bu nesne arama değil, ölçümdür). Benzerlik eşiğin altındaysa o karede kutu gösterilmez; art arda 'kayıp tolerans'
  kare benzemezse iz biter. Ardışık iki kare arasında ani kopma (sahne değişikliği) varsa tüm izler biter.
  Yeni etiketli kare gelince izler sıfırlanır ve o karenin etiketleri yeni referans olur (boş etiket dosyası = nesne yok).
Kamera hareket telafisi (v4.6.1, varsayılan AÇIK; 'kamera_telafisi': False ile eski davranış birebir):
  Drone kamerası kayınca tüm görüntü kayar; kutunun içindeki akış bu kaymayı nesne hareketi sanabilir ya da kayma büyükse
  akış hiç bulunamaz ve kutu yerinde kalırdı. Telafi açıkken her ardışık kare çifti için:
    1. ORB köşe noktaları + Hamming eşleştirme (oran testi) -> RANSAC ile kamera dönüşümü (afin: öteleme+dönme+ölçek,
       ya da homografi). İzlenen kutuların içindeki noktalar dışarıda bırakılır: hareket eden nesne kamera sanılmaz.
       ORB yetmezse faz korelasyonu (yalnızca öteleme), o da yoksa kamera hareketi 0 kabul edilir (raporda yazar).
    2. Kutu önce kamera hareketiyle taşınır (kamera hareketi).
    3. Önceki kare bu dönüşümle hizalanır; aynı LK optik akışı (ve şablon yedeği) artık yalnızca KALAN farkı ölçer:
       nesnenin kendi hareketi. Kutu boyuna göre çok büyükse güvenilmez, nesne sabit sayılır.
    4. Kutu = kamera hareketi + nesne hareketi. Benzerlik (SSIM) kararı değişmedi.
  Kalman yönteminde filtre durumu da her adımda kamera dönüşümüyle taşınır; hız nesnenin kendi hızıdır.
  Basit yöntemde kutu yalnızca kamera dönüşümüyle taşınır (nesne sabit).
Çıktı: etiketli_video.mp4 (+ analiz/: neden o kareler benzer kabul edildi / atlandı, kamera_hareketi.json,
       bbox_hareketleri.json).

Çekirdek (isle) Flask'a bağlı değildir; kare kaynağı ve yazıcı dışarıdan verilir, sentetik verilerle test edilir.
Komut satırı (sunucu bunu ayrı süreç olarak başlatır):  python takip_onizleme.py --is <is.json>
"""
import argparse
import bisect
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

SURUM = "4.7"
YONTEMLER = {"optik_akis": "Optik akış + mevcut bbox taşıma", "kalman": "Kalman filtresi", "basit": "Basit bbox hareket tahmini (kamera kayması)"}
KAMERA_MODELLERI = {"afin": "Afin (öteleme + dönme + ölçek), önerilen", "homografi": "Homografi (perspektif; eğik çekim, yakın zemin)"}
VARSAYILAN = {
    "yontem": "optik_akis",
    "benzerlik_esik": 0.90,      # kutu bölgesi SSIM eşiği; arayüzde %90
    "hizalama_payi": 0.15,       # benzerlik ölçülürken taşınan konumun çevresinde bakılan pay (kutu boyunun oranı)
    "maks_devam": 60,            # bir referanstan en fazla bu kadar kare devam edilir
    "kayip_tolerans": 3,         # art arda bu kadar kare benzemezse iz biter (o kareler gösterilmez)
    "sahne_esik": 0.40,          # ardışık iki kare SSIM'i bundan küçükse sahne değişikliği: tüm izler biter
    "min_gorunur": 0.5,          # kutunun en az bu kadarı kadrajda olmalı
    "olcek_genislik": 1920,      # analiz ve çıktı videosu bu genişlikte (0 = orijinal çözünürlük)
    "kare_ofset": 0,             # etiket dosyasındaki kare no + ofset = video kare no (0 tabanlı; bu uygulamanın adlandırması)
    "baglam": 0.0,               # bölge benzerliğinde kutunun çevresinden pay
    "video_yaz": True,
    # --- kamera hareket telafisi (v4.6.1)
    "kamera_telafisi": True,     # kapalıysa v4.6 davranışı birebir
    "kamera_modeli": "afin",     # afin | homografi
    "kamera_nokta": 1500,        # ORB nokta sayısı (kare başına)
    "kamera_genislik": 960,      # ORB bu genişlikte çalışır (hız); 0 = analiz çözünürlüğü
    "kamera_min_inlier": 15,     # RANSAC'ta en az bu kadar uyumlu eşleşme yoksa ORB sonucu kullanılmaz
    "maks_nesne_hizi": 0.5,      # kamera çıkarıldıktan sonra ölçülen nesne hareketi kare başına en fazla bu kadar kutu boyu
}
KARAR_DEVAM = "etiketi devam ettirildi"
KARAR_ATLA = "atlandı"
KARE_AD = re.compile(r"^(.*?)[_-]?f?(\d+)$")
TR_ASCII = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")


class Iptal(Exception):
    pass


# ------------------------------------------------------------------ etiket dosyaları (yalnızca okuma)
def onek_temizle(ad):
    """Video adından ön ek (kare ayıklama ve videoyu etiketleme adlandırmasıyla aynı kural)."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(ad).stem) or "video"


def etiketleri_tara(klasor):
    """Klasördeki <onek>_<no>.txt / <onek>_f<no>.txt etiket dosyaları. Döner: {onek: {kare_no: Path}}.
    classes.txt ve adı sayıyla bitmeyenler atlanır. Dosyalar okunmaz."""
    sonuc = {}
    for p in sorted(Path(klasor).glob("*.txt")):
        if p.name == "classes.txt":
            continue
        m = KARE_AD.match(p.stem)
        if m:
            sonuc.setdefault(m.group(1), {}).setdefault(int(m.group(2)), p)
    return sonuc


def tarama_ozeti(tara, haric=()):
    """Arayüz için: ön ek başına etiket sayısı, boş etiket sayısı, kare aralığı, hariç tutulan (model etiketi) sayısı."""
    haric = set(haric)
    ozet = []
    for onek, kareler in sorted(tara.items(), key=lambda kv: -len(kv[1])):
        bos = sum(1 for p in kareler.values() if _bos_mu(p))
        ozet.append({"onek": onek, "adet": len(kareler), "bos": bos, "ilk": min(kareler), "son": max(kareler),
                     "haric": sum(1 for p in kareler.values() if p.stem in haric)})
    return ozet


def _bos_mu(yol):
    try:
        return yol.stat().st_size <= 1
    except OSError:
        return False


def etiket_oku(yol):
    """YOLO .txt -> ([{"cls", "kutu": [x1,y1,x2,y2] normalize}], bozuk_satir_sayisi).
    5-6 sütun: kutu (güven sütunu yok sayılır). 7+ çift sayıda sütun: çokgen, çevreleyen kutuya çevrilir."""
    kutular, bozuk = [], 0
    for satir in Path(yol).read_text(encoding="utf-8", errors="replace").splitlines():
        p = satir.split()
        if not p:
            continue
        try:
            sinif = int(float(p[0]))
            v = [float(x) for x in p[1:]]
            if len(p) in (5, 6):
                cx, cy, w, h = v[:4]
                x1, y1, x2, y2 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
            elif len(p) >= 7 and len(v) % 2 == 0:
                xs, ys = v[0::2], v[1::2]
                x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
            else:
                raise ValueError
        except ValueError:
            bozuk += 1
            continue
        if x2 - x1 <= 0 or y2 - y1 <= 0:
            bozuk += 1
            continue
        kutular.append({"cls": sinif, "kutu": [x1, y1, x2, y2]})
    return kutular, bozuk


# ------------------------------------------------------------------ geometri ve benzerlik (bu dosyaya özel)
def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    kes = ix * iy
    bir = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kes
    return kes / bir if bir > 0 else 0.0


def merkez(k):
    return (k[0] + k[2]) / 2.0, (k[1] + k[3]) / 2.0


def boy(k):
    return max(k[2] - k[0], k[3] - k[1], 1.0)


def gorunur_oran(k, W, H):
    alan = max((k[2] - k[0]) * (k[3] - k[1]), 1e-9)
    ix = max(0.0, min(k[2], W) - max(k[0], 0))
    iy = max(0.0, min(k[3], H) - max(k[1], 0))
    return ix * iy / alan


def kirp_kutu(k, W, H):
    return [min(max(k[0], 0.0), W), min(max(k[1], 0.0), H), min(max(k[2], 0.0), W), min(max(k[3], 0.0), H)]


def ssim(a, b):
    """Yapısal benzerlik (Wang vd., 2004): 7x7 Gauss penceresi (sigma 1,5), 8 bit gri görüntü. Çok küçük yamalar büyütülür."""
    import cv2

    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.shape != b.shape or a.size == 0:
        return 0.0
    if min(a.shape[:2]) < 24:
        k = 24.0 / min(a.shape[:2])
        a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
        b = cv2.resize(b, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    g = lambda x: cv2.GaussianBlur(x, (7, 7), 1.5)   # noqa: E731
    mu_a, mu_b = g(a), g(b)
    s_aa, s_bb, s_ab = g(a * a) - mu_a ** 2, g(b * b) - mu_b ** 2, g(a * b) - mu_a * mu_b
    harita = ((2 * mu_a * mu_b + c1) * (2 * s_ab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (s_aa + s_bb + c2))
    return float(np.clip(harita.mean(), -1.0, 1.0))


def _kirp(img, x1, y1, x2, y2):
    H, W = img.shape[:2]
    a, b, c, d = max(0, int(round(x1))), max(0, int(round(y1))), min(W, int(round(x2))), min(H, int(round(y2)))
    if c - a < 2 or d - b < 2:
        return None, (a, b)
    return img[b:d, a:c], (a, b)


def bolge_benzerligi(ref_img, ref_kutu, img, kutu, baglam=0.0, pay=0.15):
    """Referans karedeki kutu bölgesini, bu karede TAŞINAN kutunun çevresinde (kutu boyunun 'pay' oranı kadar) karşılaştırır.
    Bu bir nesne arama değil ölçümdür: küçük bir pencerede şablon hizalanır (taşıma hatası kadar), sonra SSIM alınır.
    Döner: (SSIM, hizalanmış kutu). Bölge alınamazsa (0, kutu)."""
    import cv2

    w, h = ref_kutu[2] - ref_kutu[0], ref_kutu[3] - ref_kutu[1]
    if w < 3 or h < 3:
        return 0.0, list(kutu)
    px, py = w * baglam, h * baglam
    sablon, (sx, sy) = _kirp(ref_img, ref_kutu[0] - px, ref_kutu[1] - py, ref_kutu[2] + px, ref_kutu[3] + py)
    if sablon is None:
        return 0.0, list(kutu)
    th, tw = sablon.shape[:2]
    ax = max(w, h) * pay + 3
    pencere, (wx, wy) = _kirp(img, kutu[0] - px - ax, kutu[1] - py - ax, kutu[2] + px + ax, kutu[3] + py + ax)
    if pencere is None or pencere.shape[0] < th or pencere.shape[1] < tw:
        return 0.0, list(kutu)
    sonuc = np.nan_to_num(cv2.matchTemplate(pencere, sablon, cv2.TM_CCOEFF_NORMED), nan=-1.0)
    _, _, _, (mx, my) = cv2.minMaxLoc(sonuc)
    s = ssim(sablon, pencere[my:my + th, mx:mx + tw])
    cx = wx + mx + (ref_kutu[0] - sx) + w / 2
    cy = wy + my + (ref_kutu[1] - sy) + h / 2
    kw, kh = kutu[2] - kutu[0], kutu[3] - kutu[1]
    return s, [cx - kw / 2, cy - kh / 2, cx + kw / 2, cy + kh / 2]


def olcekle(img, genislik):
    """BGR kare -> (ölçeklenmiş BGR, gri). genislik 0 ya da kare daha darsa küçültülmez."""
    import cv2

    if genislik and img.shape[1] > genislik:
        img = cv2.resize(img, (int(genislik), round(img.shape[0] * genislik / img.shape[1])), interpolation=cv2.INTER_AREA)
    return img, cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def kucuk_gri(gri, genislik=320):
    import cv2

    k = genislik / gri.shape[1]
    return cv2.resize(gri, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gri


def kare_ssim(a, b):
    """İki küçük gri karenin SSIM'i, kamera kayması giderilmiş: önce doğrudan; düşükse cv2.phaseCorrelate ile bulunan
    öteleme geri alınıp yeniden hesaplanır, büyüğü alınır. Hızlı kamera kaydırması sahne değişikliği sayılmasın."""
    import cv2

    s0 = ssim(a, b)
    if s0 >= 0.8:
        return s0
    (dx, dy), _ = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32))
    b2 = cv2.warpAffine(b, np.float32([[1, 0, -dx], [0, 1, -dy]]), (b.shape[1], b.shape[0]), flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
    return max(s0, ssim(a, b2))


# ------------------------------------------------------------------ hareket: optik akış, Kalman, kamera kayması
def akis_adimi(g0, g1, kutu):
    """Kutuyu ardışık iki gri kare arasında bir adım kaydırır. Önce LK optik akışı (kutu içindeki köşe noktaları, ileri-geri
    tutarlılığı sınanır, medyan kayma); olmazsa cv2.matchTemplate. Döner: (yeni_kutu, yontem) ya da (None, None)."""
    import cv2

    H, W = g0.shape
    x1, y1, x2, y2 = kutu
    w, h = x2 - x1, y2 - y1
    pay = int(max(w, h)) + 16
    rx1, ry1, rx2, ry2 = max(0, int(x1) - pay), max(0, int(y1) - pay), min(W, int(x2) + pay), min(H, int(y2) + pay)
    bx1, by1 = max(rx1, int(round(x1))), max(ry1, int(round(y1)))
    bx2, by2 = min(rx2, int(round(x2))), min(ry2, int(round(y2)))
    if bx2 - bx1 < 4 or by2 - by1 < 4:
        return None, None
    r0, r1 = g0[ry1:ry2, rx1:rx2], g1[ry1:ry2, rx1:rx2]
    maske = np.zeros(r0.shape, np.uint8)
    maske[by1 - ry1:by2 - ry1, bx1 - rx1:bx2 - rx1] = 255
    p0 = cv2.goodFeaturesToTrack(r0, 40, 0.01, 2, mask=maske, blockSize=5)
    if p0 is not None and len(p0) >= 5:
        kriter = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03)
        p1, st, _ = cv2.calcOpticalFlowPyrLK(r0, r1, p0, None, winSize=(15, 15), maxLevel=3, criteria=kriter)
        if p1 is not None:
            p0r, st2, _ = cv2.calcOpticalFlowPyrLK(r1, r0, p1, None, winSize=(15, 15), maxLevel=3, criteria=kriter)
            fb = np.linalg.norm((p0 - p0r).reshape(-1, 2), axis=1)
            iyi = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 1.0)
            if iyi.sum() >= 5:
                d = (p1 - p0).reshape(-1, 2)[iyi]
                med = np.median(d, axis=0)
                mad = float(np.median(np.abs(d - med), axis=0).max())
                if mad <= max(1.5, 0.15 * max(w, h)):
                    return [x1 + med[0], y1 + med[1], x2 + med[0], y2 + med[1]], "akis"
    sablon = g0[by1:by2, bx1:bx2]
    if r1.shape[0] >= sablon.shape[0] and r1.shape[1] >= sablon.shape[1]:
        sonuc = np.nan_to_num(cv2.matchTemplate(r1, sablon, cv2.TM_CCOEFF_NORMED), nan=-1.0)
        _, mx, _, (lx, ly) = cv2.minMaxLoc(sonuc)
        if mx >= 0.5:
            dx, dy = (rx1 + lx) - bx1, (ry1 + ly) - by1
            return [x1 + dx, y1 + dy, x2 + dx, y2 + dy], "sablon"
    return None, None


class Kalman:
    """Merkez için sabit hızlı Kalman filtresi (durum: x, y, vx, vy). Ölçüm yoksa hızla ilerler (coasting)."""

    def __init__(self, cx, cy):
        import cv2

        kf = cv2.KalmanFilter(4, 2)
        kf.transitionMatrix = np.array([[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], np.float32)
        kf.measurementMatrix = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], np.float32)
        kf.processNoiseCov = np.diag([1e-2, 1e-2, 1e-1, 1e-1]).astype(np.float32)
        kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * 1.0
        kf.errorCovPost = np.eye(4, dtype=np.float32)
        kf.statePost = np.array([[cx], [cy], [0], [0]], np.float32)
        self.kf = kf

    def adim(self, olcum):
        self.kf.predict()
        if olcum is None:   # ölçüm yok: tahmini sonraki adımın başlangıcı yap
            self.kf.statePost = self.kf.statePre.copy()
            self.kf.errorCovPost = self.kf.errorCovPre.copy()
        else:
            self.kf.correct(np.array([[olcum[0]], [olcum[1]]], np.float32))
        s = self.kf.statePost.ravel()
        return float(s[0]), float(s[1])

    def kamera_uygula(self, M):
        """Kamera telafisi: konumu kamera dönüşümüyle taşır, hızı dönüşümün doğrusal kısmıyla döndürür/ölçekler.
        Böylece filtrenin hızı nesnenin kendi hızı olur, kamera kayması hıza karışmaz."""
        s = self.kf.statePost.ravel().astype(np.float64)
        x, y = nokta_donustur(M, s[0], s[1])
        v = np.asarray(M)[:2, :2] @ s[2:4]
        self.kf.statePost = np.array([[x], [y], [v[0]], [v[1]]], np.float32)


def kamera_kaymasi(k0, k1, olcek):
    """İki küçük gri kare arasındaki tüm-kare öteleme (faz korelasyonu), tam çözünürlük pikseli. Güven düşükse (0, 0, False)."""
    import cv2

    pencere = cv2.createHanningWindow((k0.shape[1], k0.shape[0]), cv2.CV_32F)
    (dx, dy), yanit = cv2.phaseCorrelate(k0.astype(np.float32), k1.astype(np.float32), pencere)
    if yanit < 0.03:
        return 0.0, 0.0, False
    return dx / olcek, dy / olcek, True


# ------------------------------------------------------------------ kamera hareket telafisi (v4.6.1)
_ORB, _ESLESTIRICI = {}, []


def orb_ozellik(gri, ayar):
    """Karenin ORB noktaları. ayar['kamera_genislik'] genişliğine küçültülmüş karede bulunur; koordinatlar analiz
    çözünürlüğüne çevrilir. Döner: {"pts": (N,2) float32, "desc": uint8 dizisi ya da None, "olcek": küçültme oranı}."""
    import cv2

    W = gri.shape[1]
    s = min(1.0, ayar["kamera_genislik"] / W) if ayar.get("kamera_genislik") else 1.0
    k = cv2.resize(gri, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1.0 else gri
    n = int(ayar["kamera_nokta"])
    if n not in _ORB:
        _ORB[n] = cv2.ORB_create(nfeatures=n, fastThreshold=10)
    kp, desc = _ORB[n].detectAndCompute(k, None)
    if desc is None or not kp:
        return {"pts": np.zeros((0, 2), np.float32), "desc": None, "olcek": s}
    return {"pts": np.float32([p.pt for p in kp]) / s, "desc": desc, "olcek": s}


def nokta_donustur(M, x, y):
    v = M @ np.array([x, y, 1.0])
    return float(v[0] / v[2]), float(v[1] / v[2])


def _makul(M, W):
    """Dönüşüm bir drone kamerası için iki kare arasında makul mü (ölçek, dönme, öteleme, perspektif)."""
    A = M[:2, :2]
    det = float(np.linalg.det(A))
    if det <= 0:
        return False
    olcek = det ** 0.5
    aci = abs(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
    return (0.8 <= olcek <= 1.25 and aci <= 20 and abs(M[0, 2]) < 0.6 * W and abs(M[1, 2]) < 0.6 * W
            and abs(M[2, 0]) < 2e-3 and abs(M[2, 1]) < 2e-3)


def kamera_hareketi(ozl0, ozl1, boyut, haric_kutular, k0, k1, ayar):
    """Önceki kareden bu kareye global kamera dönüşümü (3x3, analiz pikseli; M @ [x,y,1] = bu karedeki yer).
    haric_kutular: izlenen kutular; içlerindeki (ve çevresindeki) noktalar kullanılmaz, hareket eden nesne kamera sanılmasın.
    Sıra: ORB + RANSAC (afin ya da homografi) -> olmazsa faz korelasyonu (yalnızca öteleme) -> olmazsa birim (hareket 0).
    Döner: {"M", "yontem", "eslesme", "inlier", "inlier_orani", "dx", "dy", "aci_derece", "olcek", "guvenilir", "not"}."""
    import cv2

    H, W = boyut
    r = {"M": np.eye(3), "yontem": "bulunamadi", "eslesme": 0, "inlier": 0, "inlier_orani": None, "guvenilir": False, "not": ""}
    p0, d0 = ozl0["pts"], ozl0["desc"]
    if d0 is not None and len(p0) and haric_kutular:
        tut = np.ones(len(p0), bool)
        for k in haric_kutular:
            pad = 0.25 * max(k[2] - k[0], k[3] - k[1]) + 4
            tut &= ~((p0[:, 0] >= k[0] - pad) & (p0[:, 0] <= k[2] + pad) & (p0[:, 1] >= k[1] - pad) & (p0[:, 1] <= k[3] + pad))
        p0, d0 = p0[tut], d0[tut]
    d1 = ozl1["desc"]
    if d0 is not None and d1 is not None and len(d0) >= 2 and len(d1) >= 2:
        if not _ESLESTIRICI:
            _ESLESTIRICI.append(cv2.BFMatcher(cv2.NORM_HAMMING))
        iyi = [m[0] for m in _ESLESTIRICI[0].knnMatch(d0, d1, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
        r["eslesme"] = len(iyi)
        if len(iyi) >= max(8, int(ayar["kamera_min_inlier"])):
            a = p0[[m.queryIdx for m in iyi]]
            b = ozl1["pts"][[m.trainIdx for m in iyi]]
            esik = max(2.0, 2.5 / ozl1["olcek"])
            if ayar["kamera_modeli"] == "homografi":
                M, maske = cv2.findHomography(a, b, cv2.RANSAC, esik, maxIters=2000, confidence=0.995)
            else:
                A, maske = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=esik, maxIters=2000,
                                                       confidence=0.995)
                M = None if A is None else np.vstack([A, [0.0, 0.0, 1.0]])
            if M is not None and maske is not None:
                M = M / M[2, 2] if M[2, 2] != 0 else M
                inl = int(maske.sum())
                r.update(inlier=inl, inlier_orani=round(inl / len(iyi), 3))
                if inl >= int(ayar["kamera_min_inlier"]) and inl / len(iyi) >= 0.25 and _makul(M, W):
                    r.update(M=M, yontem="orb_" + ("homografi" if ayar["kamera_modeli"] == "homografi" else "afin"), guvenilir=True)
                else:
                    r["not"] = f"ORB sonucu güvenilmez ({inl} uyumlu / {len(iyi)} eşleşme); "
        else:
            r["not"] = f"ORB eşleşmesi az ({len(iyi)}); "
    else:
        r["not"] = "ORB noktası bulunamadı (dokusuz sahne?); "
    if not r["guvenilir"]:
        dx, dy, ok = kamera_kaymasi(k0, k1, k0.shape[1] / W)
        if ok:
            r.update(M=np.array([[1.0, 0, dx], [0, 1.0, dy], [0, 0, 1.0]]), yontem="faz_korelasyonu", guvenilir=True)
            r["not"] += "faz korelasyonu (yalnızca öteleme) kullanıldı"
        else:
            r["not"] += "kamera hareketi bulunamadı, 0 kabul edildi"
    M = r["M"]
    cx, cy = nokta_donustur(M, W / 2.0, H / 2.0)
    r.update(dx=cx - W / 2.0, dy=cy - H / 2.0, aci_derece=float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))),
             olcek=float(abs(np.linalg.det(M[:2, :2])) ** 0.5))
    return r


def kamera_ozeti(k):
    """JSON / rapor için (matris dahil, yuvarlanmış)."""
    return {"yontem": k["yontem"], "dx": _yuz(k["dx"], 2), "dy": _yuz(k["dy"], 2), "aci_derece": _yuz(k["aci_derece"], 3),
            "olcek": _yuz(k["olcek"], 4), "eslesme": k["eslesme"], "inlier": k["inlier"], "inlier_orani": k["inlier_orani"],
            "guvenilir": k["guvenilir"], "not": k["not"].strip("; "),
            "matris": [[_yuz(v, 6) for v in satir] for satir in np.asarray(k["M"]).tolist()]}


def kare_hizala(g0, M, W, H):
    """Önceki kareyi kamera dönüşümüyle bu karenin koordinatlarına taşır (kamera hareketi çıkarılmış önceki kare)."""
    import cv2

    if abs(M[2, 0]) < 1e-12 and abs(M[2, 1]) < 1e-12:
        return cv2.warpAffine(g0, M[:2].astype(np.float64), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.warpPerspective(g0, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def kutu_donustur(kutu, M, sinir=(0.9, 1.1)):
    """Kutuyu kamera dönüşümüyle taşır: merkez dönüştürülür, boyut kameranın ölçeğiyle değişir (adım başına en çok %10),
    kutu eksenlere paralel kalır (dönme kutuyu şişirmesin)."""
    cx, cy = merkez(kutu)
    nx, ny = nokta_donustur(M, cx, cy)
    k = [nokta_donustur(M, x, y) for x, y in ((kutu[0], kutu[1]), (kutu[2], kutu[1]), (kutu[2], kutu[3]), (kutu[0], kutu[3]))]
    alan = 0.5 * abs(sum(k[i][0] * k[(i + 1) % 4][1] - k[(i + 1) % 4][0] * k[i][1] for i in range(4)))
    eski = max((kutu[2] - kutu[0]) * (kutu[3] - kutu[1]), 1e-9)
    s = float(np.clip((alan / eski) ** 0.5, *sinir))
    w, h = (kutu[2] - kutu[0]) * s, (kutu[3] - kutu[1]) * s
    return [nx - w / 2, ny - h / 2, nx + w / 2, ny + h / 2]


def _kume_secimi(d):
    """Kalan hareket vektörlerinden nesneninkini seçer. Etiket kutusu nesneyi sıkı sardığı için noktaların bir kısmı
    zemindir; telafiden sonra zemin ~0 px hareket eder ve medyanı sıfıra çeker (nesne yavaş görünür). Bu yüzden
    hareket eden noktalar (>0,5 px) çoğunluktaysa ya da sıkı ve belirgin bir gruptaysa nesne onlardır; yoksa hepsi."""
    hareketli = np.linalg.norm(d, axis=1) > 0.5
    if hareketli.mean() >= 0.5:
        return d[hareketli]
    if hareketli.sum() >= 3 and hareketli.mean() >= 0.25:
        dm = d[hareketli]
        mm = np.median(dm, axis=0)
        if float(np.median(np.abs(dm - mm), axis=0).max()) <= 0.35 and float(np.hypot(*mm)) >= 1.0:
            return dm
    return d


def _tepe_alt_piksel(r, x, y):
    """Korelasyon haritasında tepe noktasının alt piksel düzeltmesi (komşularla parabol)."""
    def par(a, b, c):
        p = a - 2 * b + c
        return 0.0 if p >= 0 else float(np.clip(0.5 * (a - c) / p, -0.5, 0.5))
    dx = par(r[y, x - 1], r[y, x], r[y, x + 1]) if 0 < x < r.shape[1] - 1 else 0.0
    dy = par(r[y - 1, x], r[y, x], r[y + 1, x]) if 0 < y < r.shape[0] - 1 else 0.0
    return dx, dy


def sablon_kalani(g0, g1, kutu, tahmin, arama):
    """Nesneyi BÜTÜN olarak ölçer: önceki karedeki kutu bölgesi (şablon), bu karede kamera tahmininin çevresinde yalnızca
    'arama' piksel içinde aranır (alt piksel). Küçük ya da dokusuz kutularda nokta tabanlı akıştan güvenilirdir: kenardaki
    zemin noktaları ölçümü sıfıra çekmez. Döner: ((dx, dy) kalan, skor) ya da (None, skor)."""
    import cv2

    H, W = g0.shape
    bx1, by1 = int(round(kutu[0])), int(round(kutu[1]))
    bx2, by2 = int(round(kutu[2])), int(round(kutu[3]))
    if bx1 < 0 or by1 < 0 or bx2 > W or by2 > H or bx2 - bx1 < 4 or by2 - by1 < 4:
        return None, None
    sablon = g0[by1:by2, bx1:bx2]
    if float(sablon.std()) < 2.0:          # tamamen düz bölge: konum ölçülemez
        return None, None
    ox, oy = tahmin[0] - kutu[0], tahmin[1] - kutu[1]   # kamera tahmininin kaydırması
    r = int(np.ceil(arama)) + 2
    wx1, wy1 = int(np.floor(bx1 + ox)) - r, int(np.floor(by1 + oy)) - r
    wx2, wy2 = wx1 + (bx2 - bx1) + 2 * r + 1, wy1 + (by2 - by1) + 2 * r + 1
    if wx1 < 0 or wy1 < 0 or wx2 > W or wy2 > H:
        return None, None
    sonuc = np.nan_to_num(cv2.matchTemplate(g1[wy1:wy2, wx1:wx2], sablon, cv2.TM_CCOEFF_NORMED), nan=-1.0)
    _, skor, _, (lx, ly) = cv2.minMaxLoc(sonuc)
    if skor < 0.6:
        return None, float(skor)
    ax, ay = _tepe_alt_piksel(sonuc, lx, ly)
    toplam_x, toplam_y = wx1 + lx + ax - bx1, wy1 + ly + ay - by1
    return (toplam_x - ox, toplam_y - oy), float(skor)


def nesne_akisi(g0, g1, kutu, M, g0_hizali=None, arama=None):
    """Kutunun KENDİ hareketi (kamera çıkarılmış kalan fark). Döner: ((dx, dy), yontem) ya da (None, None).
    Ham karelerde LK: önceki karedeki noktaların başlangıç tahmini kamera dönüşümüdür (OPTFLOW_USE_INITIAL_FLOW); kalan
    = ölçülen yer - kamera tahmini. Kare kaydırılmaz (kaydırma enterpolasyonla bulanıklaştırır, alt piksel ölçümü bozar).
    Noktalar kutunun iç kısmından alınır. LK sonuç vermezse hizalanmış karelerde akis_adimi (şablon yedeği dahil).
    Kutu küçükse (uzun kenarı 40 px'ten az, drone'dan insan) önce sablon_kalani denenir: nesneyi bütün olarak ölçer."""
    import cv2

    H, W = g0.shape
    x1, y1, x2, y2 = kutu
    w, h = x2 - x1, y2 - y1
    if arama is None:
        arama = 0.5 * max(w, h)
    if max(w, h) < 40:
        kal, _ = sablon_kalani(g0, g1, kutu, kutu_donustur(kutu, M), arama)
        if kal is not None:
            return kal, "sablon_alt_piksel"
    ix, iy = (0.15 * w if w >= 12 else 0.0), (0.15 * h if h >= 12 else 0.0)   # iç bölge (küçük kutuda tamamı)
    bx1, by1 = max(0, int(round(x1 + ix))), max(0, int(round(y1 + iy)))
    bx2, by2 = min(W, int(round(x2 - ix))), min(H, int(round(y2 - iy)))
    if bx2 - bx1 >= 4 and by2 - by1 >= 4:
        r0 = g0[max(0, by1 - 3):min(H, by2 + 3), max(0, bx1 - 3):min(W, bx2 + 3)]
        maske = np.zeros(r0.shape, np.uint8)
        ox, oy = max(0, bx1 - 3), max(0, by1 - 3)
        maske[by1 - oy:by2 - oy, bx1 - ox:bx2 - ox] = 255
        p0 = cv2.goodFeaturesToTrack(r0, 40, 0.01, 2, mask=maske, blockSize=5)
        if p0 is not None and len(p0) >= 4:
            p0 = (p0.reshape(-1, 2) + [ox, oy]).astype(np.float32)
            Mf = np.asarray(M, np.float64)
            hom = np.hstack([p0, np.ones((len(p0), 1))]) @ Mf.T
            tahmin = (hom[:, :2] / hom[:, 2:3]).astype(np.float32)
            # iki karede AYNI pencere (koordinatlar ortak): eski noktalar + kamera tahminli yerleri + nesne payı
            pay = int(max(w, h)) + 24
            hep = np.vstack([p0, tahmin])
            qx1, qy1 = max(0, int(hep[:, 0].min()) - pay), max(0, int(hep[:, 1].min()) - pay)
            qx2, qy2 = min(W, int(hep[:, 0].max()) + pay + 1), min(H, int(hep[:, 1].max()) + pay + 1)
            a0, a1 = g0[qy1:qy2, qx1:qx2], g1[qy1:qy2, qx1:qx2]
            q0, qt = (p0 - [qx1, qy1]).astype(np.float32), (tahmin - [qx1, qy1]).astype(np.float32)
            kriter = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03)
            p1, st, _ = cv2.calcOpticalFlowPyrLK(a0, a1, q0.reshape(-1, 1, 2), qt.reshape(-1, 1, 2).copy(), winSize=(15, 15),
                                                 maxLevel=3, criteria=kriter, flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
            if p1 is not None:
                p0r, st2, _ = cv2.calcOpticalFlowPyrLK(a1, a0, p1, q0.reshape(-1, 1, 2).copy(), winSize=(15, 15), maxLevel=3,
                                                       criteria=kriter, flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
                fb = np.linalg.norm(q0 - p0r.reshape(-1, 2), axis=1)
                iyi = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 0.7)
                if iyi.sum() >= 4:
                    d = (p1.reshape(-1, 2) - qt)[iyi]
                    secilen = _kume_secimi(d)
                    med = np.median(secilen, axis=0)
                    mad = float(np.median(np.abs(secilen - med), axis=0).max())
                    if mad <= max(1.0, 0.1 * max(w, h)):
                        return (float(med[0]), float(med[1])), "akis"
    if g0_hizali is None:
        return None, None
    tahmin_kutu = kutu_donustur(kutu, M)
    yeni, ne = akis_adimi(g0_hizali, g1, tahmin_kutu)
    if yeni is None:
        return None, None
    return (yeni[0] - tahmin_kutu[0], yeni[1] - tahmin_kutu[1]), ne


def _iz_adimi_telafili(iz, g0, g1, ayar, kamera, g0_hizali):
    """Kamera telafili adım: kutu = kamera hareketi + (hizalanmış kareler arasındaki) nesne hareketi.
    iz["son_hareket"] = {"kamera": [dx,dy], "nesne": [dx,dy] | None, "olcum": str | None, "not": str}."""
    kutu, M, yontem = iz["kutu"], kamera["M"], ayar["yontem"]
    tahmin = kutu_donustur(kutu, M)
    (ex, ey), (tx, ty) = merkez(kutu), merkez(tahmin)
    det = {"kamera": [tx - ex, ty - ey], "nesne": None, "olcum": None, "not": ""}
    iz["son_hareket"] = det
    if yontem == "basit":
        det["nesne"] = [0.0, 0.0]
        return tahmin, "kamera telafisi (nesne sabit varsayıldı)"
    olcum, ne = nesne_akisi(g0, g1, kutu, M, g0_hizali, ayar["maks_nesne_hizi"] * boy(tahmin) + 2)
    nesne = None
    if olcum is not None:
        ndx, ndy = olcum
        sinir = ayar["maks_nesne_hizi"] * boy(tahmin)
        if float(np.hypot(ndx, ndy)) > sinir:
            det["not"] = (f"ölçülen nesne hareketi {np.hypot(ndx, ndy):.1f} px, sınır {sinir:.1f} px "
                          f"({ayar['maks_nesne_hizi']} kutu boyu); güvenilmedi, nesne sabit sayıldı")
        else:
            nesne = [ndx, ndy]
            det["olcum"] = {"akis": "optik akış", "sablon_alt_piksel": "şablon (alt piksel)"}.get(ne, "şablon kayması")
    w, h = tahmin[2] - tahmin[0], tahmin[3] - tahmin[1]
    if yontem == "kalman":
        iz["kalman"].kamera_uygula(M)
        cx, cy = iz["kalman"].adim(None if nesne is None else (tx + nesne[0], ty + nesne[1]))
        det["nesne"] = [cx - tx, cy - ty]
        if nesne is None:
            det["olcum"] = None
        return ([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                "kamera telafisi + kalman (ölçüm: " + (det["olcum"] or "yok, hızla ilerledi") + ")")
    if nesne is None:
        det["nesne"] = [0.0, 0.0]
        return tahmin, "kamera telafisi (nesne hareketi ölçülemedi, yalnızca kamera hareketiyle taşındı)"
    det["nesne"] = nesne
    return [tahmin[0] + nesne[0], tahmin[1] + nesne[1], tahmin[2] + nesne[0], tahmin[3] + nesne[1]], "kamera telafisi + " + det["olcum"]


def iz_adimi(iz, g0, g1, k0, k1, ayar, kamera=None, g0_hizali=None):
    """Bir izi önceki kareden bu kareye taşır (detection yok). Döner: (yeni_kutu, hareket_notu).
    kamera verilirse (kamera telafisi açık) kamera hareketi ayrılır; verilmezse v4.6 davranışı birebir."""
    if kamera is not None:
        return _iz_adimi_telafili(iz, g0, g1, ayar, kamera, g0_hizali)
    iz["son_hareket"] = None
    kutu = iz["kutu"]
    yontem = ayar["yontem"]
    if yontem == "basit":
        dx, dy, ok = kamera_kaymasi(k0, k1, k0.shape[1] / g0.shape[1])
        return [kutu[0] + dx, kutu[1] + dy, kutu[2] + dx, kutu[3] + dy], "kamera kayması" if ok else "kayma bulunamadı (yerinde)"
    yeni, ne = akis_adimi(g0, g1, kutu)
    if yontem == "kalman":
        cx, cy = iz["kalman"].adim(None if yeni is None else merkez(yeni))
        w, h = kutu[2] - kutu[0], kutu[3] - kutu[1]
        return [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], "kalman (ölçüm: " + (ne or "yok, hızla ilerledi") + ")"
    if yeni is None:
        return list(kutu), "akış bulunamadı (yerinde kaldı)"
    return yeni, "optik akış" if ne == "akis" else "şablon kayması"


# ------------------------------------------------------------------ çizim
def ascii_yap(s):
    return str(s).translate(TR_ASCII).encode("ascii", "replace").decode("ascii")


def kesikli_dikdortgen(img, p1, p2, renk, kalinlik, parca=9):
    import cv2

    (x1, y1), (x2, y2) = p1, p2
    for (ax, ay, bx, by) in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        uz = max(1.0, float(np.hypot(bx - ax, by - ay)))
        for s in np.arange(0, uz, parca * 2):
            e = min(uz, s + parca)
            cv2.line(img, (int(ax + (bx - ax) * s / uz), int(ay + (by - ay) * s / uz)),
                     (int(ax + (bx - ax) * e / uz), int(ay + (by - ay) * e / uz)), renk, kalinlik)


def ciz(img, cizimler, kare_no, durum_metni):
    """Kareyi yerinde çizer. cizimler: [{"ad", "kutu", "tur": "etiket" | "takip", "benzerlik"}].
    Gerçek etiket: yeşil düz çizgi. Takip (geçici): turuncu kesikli. Yazılar ASCII (OpenCV Türkçe harf çizemez)."""
    import cv2

    olcek = max(0.5, img.shape[1] / 1920.0)
    kal = max(2, int(round(3 * olcek)))
    yazi = 0.6 * olcek
    for c in cizimler:
        x1, y1, x2, y2 = [int(round(v)) for v in c["kutu"]]
        takip = c["tur"] == "takip"
        renk = (0, 150, 255) if takip else (60, 200, 60)
        if takip:
            kesikli_dikdortgen(img, (x1, y1), (x2, y2), renk, kal)
        else:
            cv2.rectangle(img, (x1, y1), (x2, y2), renk, kal)
        # Takip kutusundaki yüzde MODEL GÜVENİ DEĞİL: referans etiket bölgesine benzerlik (SSIM). "insan ~%92" model
        # tahmini sanılıyordu; artık açıkça "takip" yazılır.
        etiket = ascii_yap(c["ad"]) + (f" takip %{c['benzerlik'] * 100:.0f}" if takip and c.get("benzerlik") is not None
                                       else " takip" if takip else "")
        (tw, th), _ = cv2.getTextSize(etiket, cv2.FONT_HERSHEY_SIMPLEX, yazi, max(1, kal - 1))
        ty = y1 - 4 if y1 - th - 8 > 0 else y2 + th + 6
        cv2.rectangle(img, (x1, ty - th - 4), (x1 + tw + 6, ty + 4), renk, -1)
        cv2.putText(img, etiket, (x1 + 3, ty), cv2.FONT_HERSHEY_SIMPLEX, yazi, (0, 0, 0), max(1, kal - 1), cv2.LINE_AA)
    metin = ascii_yap(f"kare {kare_no} | {durum_metni}")
    (tw, th), _ = cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, yazi, 2)
    cv2.rectangle(img, (0, 0), (tw + 16, th + 16), (0, 0, 0), -1)
    cv2.putText(img, metin, (8, th + 8), cv2.FONT_HERSHEY_SIMPLEX, yazi, (255, 255, 255), 2, cv2.LINE_AA)
    return img


# ------------------------------------------------------------------ çekirdek akış
def _yuz(x, n=4):
    return None if x is None else round(float(x), n)


def _kutu_norm(k, W, H):
    return [_yuz((k[0] + k[2]) / 2 / W, 6), _yuz((k[1] + k[3]) / 2 / H, 6), _yuz((k[2] - k[0]) / W, 6), _yuz((k[3] - k[1]) / H, 6)]


def isle(kaynak, etiketler, ayar, yaz=None, durum=None, iptal=None, toplam=0, siniflar=None):
    """Videoyu bir kez baştan sona okur.
      kaynak()  : (kare_no, BGR kare) üretir (0 tabanlı, ardışık).
      etiketler : {video_kare_no: [{"cls", "kutu": [x1,y1,x2,y2] normalize}]} - yalnızca REFERANS (etiket dosyası olan) kareler.
      yaz(no, img_bgr, cizimler, metin): her kare için sırayla çağrılır (çıktı videosu). None ise video yazılmaz.
    Döner: {"sayac", "benzer", "atlanan", "kare_boyutu", "sure_sn"}.
      benzer : en az bir kutusu devam ettirilen kareler; atlanan: izler vardı ama hiçbir kutu gösterilmedi."""
    t0 = time.time()
    ayar = {**VARSAYILAN, **(ayar or {})}
    if ayar["yontem"] not in YONTEMLER:
        raise ValueError(f"Bilinmeyen takip yöntemi: {ayar['yontem']}")
    if ayar["kamera_modeli"] not in KAMERA_MODELLERI:
        raise ValueError(f"Bilinmeyen kamera modeli: {ayar['kamera_modeli']}")
    etiketli = sorted(etiketler)
    sayac = dict(toplam_kare=0, etiketli_kare=0, takipli_kare=0, kutu_devam=0, kutu_atlandi=0, iz_sayisi=0,
                 iz_kayboldu=0, iz_maks_devam=0, sahne_degisikligi=0, izsiz_kare=0, videoda_olmayan_etiket=0,
                 kamera_orb=0, kamera_faz=0, kamera_bulunamadi=0, nesne_hareketi_reddedildi=0)
    benzer, atlanan, kamera_kayitlari = [], [], []
    kare_boyutu, orijinal_boyut = [None, None], [None, None]
    izler, ref = [], {"no": None, "gri": None, "kucuk": None, "M": np.eye(3)}
    onceki = {"gri": None, "kucuk": None, "orb": None}
    ad = lambda c: (siniflar[c] if siniflar and 0 <= c < len(siniflar) else f"sinif_{c}")   # noqa: E731

    def ilerleme(no):
        if durum is not None:
            gecen = time.time() - t0
            hiz = sayac["toplam_kare"] / gecen if gecen > 0 else 0
            durum({"asama": "isleniyor", "asama_ad": "Kareler işleniyor", "islenen": sayac["toplam_kare"], "toplam": toplam,
                   "hiz": round(hiz, 2), "kalan_sn": round((toplam - sayac["toplam_kare"]) / hiz) if hiz and toplam else None,
                   "sayac": dict(sayac), "kare": no})

    for no, ham in kaynak():
        if iptal is not None and iptal():
            raise Iptal()
        orijinal_boyut[:] = [ham.shape[1], ham.shape[0]]
        img, gri = olcekle(ham, ayar["olcek_genislik"])
        H, W = gri.shape
        kare_boyutu[:] = [W, H]
        kucuk = kucuk_gri(gri)
        sayac["toplam_kare"] += 1
        cizimler, metin = [], "etiket yok"
        simdiki_orb = None

        if no in etiketler:                       # --- REFERANS KARE: gerçek etiketler; izler sıfırlanır
            sayac["etiketli_kare"] += 1
            kutular = [{"cls": k["cls"], "kutu": [k["kutu"][0] * W, k["kutu"][1] * H, k["kutu"][2] * W, k["kutu"][3] * H]}
                       for k in etiketler[no]]
            ref.update(no=no, gri=gri, kucuk=kucuk, M=np.eye(3))
            izler = []
            for k in kutular:
                iz = {"id": sayac["iz_sayisi"] + 1, "cls": k["cls"], "kutu": list(k["kutu"]), "ref_kutu": list(k["kutu"]), "adim": 0, "kayip": 0}
                sayac["iz_sayisi"] += 1
                if ayar["yontem"] == "kalman":
                    iz["kalman"] = Kalman(*merkez(k["kutu"]))
                izler.append(iz)
            cizimler = [{"ad": ad(k["cls"]), "kutu": k["kutu"], "tur": "etiket"} for k in kutular]
            metin = "ETIKETLI"
        elif izler and onceki["gri"] is not None:  # --- etiketsiz kare, canlı izler var: kutuları taşı
            j = bisect.bisect_right(etiketli, no)
            kayit = {"kare": no, "onceki_etiketli_kare": ref["no"], "sonraki_etiketli_kare": etiketli[j] if j < len(etiketli) else None,
                     "kare_benzerligi": {"onceki": _yuz(kare_ssim(ref["kucuk"], kucuk))},
                     "kare_farki": _yuz(float(np.mean(np.abs(kucuk.astype(np.int16) - onceki["kucuk"].astype(np.int16)))) / 255.0),
                     "kamera_hareketi": None, "karar": KARAR_ATLA, "neden": "", "kutular": []}
            ardisik = kare_ssim(onceki["kucuk"], kucuk)
            if ardisik < ayar["sahne_esik"]:       # ani kopma: eldeki izler artık geçersiz
                sayac["sahne_degisikligi"] += 1
                kayit["neden"] = (f"sahne değişikliği: {no - 1}. ve {no}. kare arası SSIM %{ardisik * 100:.1f} "
                                  f"(sahne eşiği %{ayar['sahne_esik'] * 100:.0f}); {len(izler)} iz bitti")
                atlanan.append(kayit)
                izler = []
            else:
                kamera, g0_hizali = None, None
                if ayar["kamera_telafisi"]:          # global kamera hareketi: nesnelerin dışındaki zeminden
                    if onceki["orb"] is None:
                        onceki["orb"] = orb_ozellik(onceki["gri"], ayar)
                    simdiki_orb = orb_ozellik(gri, ayar)
                    kamera = kamera_hareketi(onceki["orb"], simdiki_orb, (H, W), [iz["kutu"] for iz in izler],
                                             onceki["kucuk"], kucuk, ayar)
                    g0_hizali = kare_hizala(onceki["gri"], kamera["M"], W, H)
                    sayac[{"faz_korelasyonu": "kamera_faz", "bulunamadi": "kamera_bulunamadi"}.get(kamera["yontem"], "kamera_orb")] += 1
                    kayit["kamera_hareketi"] = kamera_ozeti(kamera)
                    kamera_kayitlari.append({"kare": no, "onceki_kare": no - 1, **kayit["kamera_hareketi"]})
                    ref["M"] = kamera["M"] @ ref["M"]       # referanstan bu kareye birikmiş kamera dönüşümü
                # Benzerlik ölçümü: kamera referanstan bu yana belirgin döndüyse ya da ölçek değiştiyse (drone dönüşü/alçalma)
                # referans kare de aynı dönüşümle hizalanır; yoksa dönmüş nesne "benzemiyor" sayılırdı. Karar kuralı aynı.
                ref_img, ref_hizali = ref["gri"], False
                if kamera is not None:
                    Mr = ref["M"]
                    if abs(np.degrees(np.arctan2(Mr[1, 0], Mr[0, 0]))) > 0.5 or abs(abs(np.linalg.det(Mr[:2, :2])) ** 0.5 - 1) > 0.01:
                        ref_img, ref_hizali = kare_hizala(ref["gri"], Mr, W, H), True
                kalan = []
                for iz in izler:
                    iz["adim"] += 1
                    eski = list(iz["kutu"])
                    yeni, hareket = iz_adimi(iz, onceki["gri"], gri, onceki["kucuk"], kucuk, ayar, kamera, g0_hizali)
                    iz["kutu"] = yeni
                    sh = iz.get("son_hareket")
                    (ex, ey), (yx, yy) = merkez(eski), merkez(yeni)
                    hd = {"kamera_telafisi": kamera is not None, "toplam_dx": _yuz(yx - ex, 2), "toplam_dy": _yuz(yy - ey, 2),
                          "kamera_dx": None, "kamera_dy": None, "nesne_dx": None, "nesne_dy": None, "nesne_olcumu": None,
                          "not": "", "bbox_karari": ""}
                    if sh is not None:
                        hd.update(kamera_dx=_yuz(sh["kamera"][0], 2), kamera_dy=_yuz(sh["kamera"][1], 2),
                                  nesne_dx=_yuz(sh["nesne"][0], 2), nesne_dy=_yuz(sh["nesne"][1], 2),
                                  nesne_olcumu=sh["olcum"], **{"not": sh["not"]})
                        if sh["not"]:
                            sayac["nesne_hareketi_reddedildi"] += 1
                    x = {"iz": iz["id"], "sinif": iz["cls"], "sinif_ad": ad(iz["cls"]), "referans_kare": ref["no"], "yontem": ayar["yontem"],
                         "hareket": hareket, "adim": iz["adim"], "kutu_px": None, "kutu_norm": None, "benzerlik": None,
                         "hizalama_sapmasi": None, "karar": KARAR_ATLA, "neden": "", "hareket_detay": hd,
                         "ref_kutu_px": [round(float(v), 1) for v in iz["ref_kutu"]], "tasinan_px": [round(float(v), 1) for v in yeni]}
                    gor = gorunur_oran(yeni, W, H)
                    if gor < ayar["min_gorunur"]:
                        x["neden"] = f"kutu kadraj dışında (görünür kısım %{gor * 100:.0f}, en az %{ayar['min_gorunur'] * 100:.0f})"
                    else:
                        tasinan = kirp_kutu(yeni, W, H)
                        rk = kutu_donustur(iz["ref_kutu"], ref["M"], (0.5, 2.0)) if ref_hizali else iz["ref_kutu"]
                        s, hizali = bolge_benzerligi(ref_img, rk, gri, tasinan, ayar["baglam"], ayar["hizalama_payi"])
                        x["benzerlik"] = _yuz(s)
                        x["hizalama_sapmasi"] = _yuz(float(np.hypot(*np.subtract(merkez(hizali), merkez(tasinan)))) / boy(tasinan))
                        if s >= ayar["benzerlik_esik"]:
                            x.update(kutu_px=[round(float(v), 1) for v in tasinan], kutu_norm=_kutu_norm(tasinan, W, H), karar=KARAR_DEVAM,
                                     neden=f"kare {ref['no']} referansıyla bölge benzerliği eşiğin üstünde; kutu {hareket} ile taşındı")
                        else:
                            x["neden"] = f"bölge benzerliği %{s * 100:.1f}, eşik %{ayar['benzerlik_esik'] * 100:.0f} altında"
                    hd["bbox_karari"] = _bbox_karari(x["karar"], hd)
                    iz["kayip"] = 0 if x["karar"] == KARAR_DEVAM else iz["kayip"] + 1
                    if iz["adim"] >= ayar["maks_devam"] and x["karar"] == KARAR_DEVAM:
                        x["neden"] += f"; iz bu karede sona erdi (en fazla {ayar['maks_devam']} kare devam)"
                        sayac["iz_maks_devam"] += 1
                    elif iz["kayip"] > ayar["kayip_tolerans"]:
                        x["neden"] += f"; iz bitti ({ayar['kayip_tolerans'] + 1} kare art arda benzemedi)"
                        sayac["iz_kayboldu"] += 1
                    else:
                        kalan.append(iz)
                    kayit["kutular"].append(x)
                izler = kalan
                devam = [x for x in kayit["kutular"] if x["karar"] == KARAR_DEVAM]
                sayac["kutu_devam"] += len(devam)
                sayac["kutu_atlandi"] += len(kayit["kutular"]) - len(devam)
                if devam:
                    sayac["takipli_kare"] += 1
                    kayit["karar"] = KARAR_DEVAM
                    benzer.append(kayit)
                else:
                    kayit["neden"] = "; ".join(dict.fromkeys(x["neden"] for x in kayit["kutular"])) or "izlenecek kutu yok"
                    atlanan.append(kayit)
                cizimler = [{"ad": x["sinif_ad"], "kutu": x["kutu_px"], "tur": "takip", "benzerlik": x["benzerlik"]} for x in devam]
                metin = f"TAKIP ({len(devam)} kutu)" if devam else "etiket yok / izler benzemiyor"
        else:
            sayac["izsiz_kare"] += 1
        onceki.update(gri=gri, kucuk=kucuk, orb=simdiki_orb)
        if yaz is not None:
            yaz(no, img, cizimler, metin)
        if sayac["toplam_kare"] % 25 == 0:
            ilerleme(no)
    sayac["videoda_olmayan_etiket"] = sum(1 for e in etiketli if e >= sayac["toplam_kare"])
    return {"sayac": sayac, "benzer": benzer, "atlanan": atlanan, "kamera": kamera_kayitlari, "kare_boyutu": kare_boyutu,
            "orijinal_boyut": orijinal_boyut, "kamera_telafisi": bool(ayar["kamera_telafisi"]), "sure_sn": round(time.time() - t0, 1)}


def _bbox_karari(karar, hd):
    if karar != KARAR_DEVAM:
        return "bbox gösterilmedi"
    if not hd["kamera_telafisi"]:
        return "bbox güncellendi (kamera telafisi kapalı)"
    if hd["nesne_olcumu"]:
        return "bbox güncellendi (kamera + nesne hareketi)"
    return "bbox güncellendi (yalnızca kamera hareketi; nesne hareketi ölçülemedi ya da sabit varsayıldı)"


# ------------------------------------------------------------------ çıktı dosyaları
def _p(x):
    return "–" if x is None else f"%{x * 100:.1f}"


def _i(x, n=1):
    return "–" if x is None else f"{x:+.{n}f}"


def _kamera_yontem_ad(km):
    ad = {"orb_afin": "ORB + afin", "orb_homografi": "ORB + homografi", "faz_korelasyonu": "faz korelasyonu, yalnızca öteleme",
          "bulunamadi": "BULUNAMADI, 0 kabul edildi"}.get(km["yontem"], km["yontem"])
    ek = f", {km['inlier']}/{km['eslesme']} uyumlu eşleşme" if km["yontem"].startswith("orb") else ""
    if km["yontem"].startswith("orb") and (abs(km["aci_derece"] or 0) >= 0.05 or abs((km["olcek"] or 1) - 1) >= 0.001):
        ek += f", dönme {km['aci_derece']:+.2f}°, ölçek {km['olcek']:.3f}"
    return ad + ek


def bbox_hareket_satirlari(sonuc):
    """bbox_hareketleri.json için düz liste: her canlı iz, her kare (gösterilen ve gösterilmeyen)."""
    satir = []
    for k in sorted(sonuc["benzer"] + sonuc["atlanan"], key=lambda r: r["kare"]):
        for x in k["kutular"]:
            hd = x.get("hareket_detay") or {}
            satir.append({"kare": k["kare"], "iz": x["iz"], "sinif": x["sinif"], "sinif_ad": x["sinif_ad"], "referans_kare": x["referans_kare"],
                          "adim": x["adim"], "kamera_hareketi": {"dx": hd.get("kamera_dx"), "dy": hd.get("kamera_dy")},
                          "nesne_hareketi": {"dx": hd.get("nesne_dx"), "dy": hd.get("nesne_dy")},
                          "toplam_hareket": {"dx": hd.get("toplam_dx"), "dy": hd.get("toplam_dy")},
                          "nesne_olcumu": hd.get("nesne_olcumu"), "hareket": x["hareket"], "benzerlik": x["benzerlik"],
                          "gosterildi": x["karar"] == KARAR_DEVAM, "karar": hd.get("bbox_karari") or x["karar"], "neden": x["neden"],
                          "not": hd.get("not") or "", "kutu_px": x["kutu_px"], "ref_kutu_px": x.get("ref_kutu_px"),
                          "tasinan_px": x.get("tasinan_px")})
    return satir


def rapor_metni(sonuc, bilgi):
    """takip_raporu.txt. bilgi: video, etiket_klasoru, onek, ayar, cikti_video, haric_sayisi."""
    s, ayar = sonuc["sayac"], bilgi["ayar"]
    L = [f"ETİKETLİ VİDEO ÖNİZLEME RAPORU (v{SURUM})", "=" * 40,
         f"Video            : {bilgi['video']}", f"Etiket klasörü   : {bilgi['etiket_klasoru']}  (ön ek: {bilgi['onek']})",
         f"Model etiketleri : {bilgi.get('haric_sayisi', 0)} kare referans alınmadı (senin onaylamadığın model etiketleri)",
         f"Analiz çözünürlüğü: {sonuc['kare_boyutu'][0]}x{sonuc['kare_boyutu'][1]}",
         f"Çıktı videosu    : {bilgi.get('cikti_video') or 'yazılmadı'}", f"Süre             : {sonuc['sure_sn']} sn", "",
         "NOT: Bu çalışma etiket klasörüne, veri setine ve etiket dosyalarına hiçbir şey yazmadı; YOLO çalıştırılmadı,",
         "     nesne aranmadı. Kutular yalnızca etiketlerden gelir ve hareketle taşınır; yalnızca çıktı videosunda görünür",
         "     (yeşil düz = gerçek etiket, turuncu kesikli = taşınan kutu).", "",
         "ÖZET", "-" * 40,
         f"Video kare sayısı        : {s['toplam_kare']}", f"Referans (etiketli) kare  : {s['etiketli_kare']}",
         f"Kutu gösterilen kare     : {s['takipli_kare']}", f"Devam ettirilen kutu     : {s['kutu_devam']}",
         f"Atlanan kutu             : {s['kutu_atlandi']}", f"Başlayan iz              : {s['iz_sayisi']}",
         f"  benzemediği için biten : {s['iz_kayboldu']}", f"  en fazla devamla biten : {s['iz_maks_devam']}",
         f"Sahne değişikliği        : {s['sahne_degisikligi']}", f"İzi olmayan kare         : {s['izsiz_kare']}", ""]
    tel = sonuc.get("kamera_telafisi", False)
    L += ["KAMERA HAREKET TELAFİSİ: " + ("AÇIK" if tel else "KAPALI (v4.6 davranışı)"), "-" * 40]
    if tel:
        kam = sonuc.get("kamera") or []
        dxs = [abs(k["dx"]) for k in kam if k["dx"] is not None]
        L += [f"Kamera hareketi hesaplanan kare : {len(kam)}  (ORB: {s.get('kamera_orb', 0)}, faz korelasyonu: {s.get('kamera_faz', 0)}, "
              f"bulunamadı: {s.get('kamera_bulunamadi', 0)})",
              f"Ortalama |dx| (kare başına)      : {np.mean(dxs):.1f} px" if dxs else "Ortalama |dx|                    : –",
              f"Güvenilmeyip reddedilen nesne hareketi: {s.get('nesne_hareketi_reddedildi', 0)}",
              f"Birimler: analiz çözünürlüğünde piksel ({sonuc['kare_boyutu'][0]} px genişlik"
              + (f"; orijinal video {sonuc['orijinal_boyut'][0]} px, orijinalde x{sonuc['orijinal_boyut'][0] / sonuc['kare_boyutu'][0]:.2f})"
                 if sonuc.get("orijinal_boyut") and sonuc["orijinal_boyut"][0] and sonuc["kare_boyutu"][0] else ")"),
              "kamera hareketi dx/dy: sahnenin bu karede bir önceki kareye göre GÖRÜNTÜDEKİ kayması. Drone sağa giderse sahne",
              "  görüntüde sola kayar (dx eksi); yukarı giderse sahne aşağı kayar (dy artı).",
              "nesne hareketi dx/dy: kamera hareketi çıkarıldıktan sonra kutunun kendi hareketi (gerçek nesne hareketi).",
              "Kutu = kamera hareketi + nesne hareketi. Kamera, izlenen kutuların DIŞINDAKİ zeminden (ORB + RANSAC) bulunur."]
    L += ["", "AYARLAR", "-" * 40]
    L += [f"{k}: {ayar[k]}" for k in ("yontem", "benzerlik_esik", "hizalama_payi", "maks_devam", "kayip_tolerans", "sahne_esik",
                                      "min_gorunur", "olcek_genislik", "kare_ofset", "baglam", "kamera_telafisi", "kamera_modeli",
                                      "kamera_nokta", "kamera_genislik", "kamera_min_inlier", "maks_nesne_hizi") if k in ayar]
    L += ["", "KARAR KURALI", "-" * 40,
          "Etiketli kare = referans. Sonraki etiketsiz karelerde kutu seçilen yöntemle bir önceki kareden bu kareye taşınır.",
          f"Taşınan kutu ancak şu koşullarda gösterilir (karar kutu bölgesine bakar):",
          f"  1. benzerlik >= %{ayar['benzerlik_esik'] * 100:.0f}: taşınan kutu bölgesinin, referans karedeki kutuyla SSIM'i",
          f"     (taşıma hatası kadar küçük bir hizalama payıyla: kutu boyunun %{ayar['hizalama_payi'] * 100:.0f}'i),",
          f"  2. kutunun en az %{ayar['min_gorunur'] * 100:.0f}'i kadrajda,",
          "  3. ardışık iki kare arasında sahne değişikliği yok.",
          f"Art arda {ayar['kayip_tolerans'] + 1} kare benzemezse iz biter; en fazla {ayar['maks_devam']} kare devam edilir.",
          "Yeni etiketli kare gelince izler sıfırlanır, o karenin etiketleri yeni referans olur.",
          "'tüm kare benzerliği' (kamera kayması giderilmiş SSIM) ve 'kare farkı' bilgi içindir.",
          "", "KARE KARE (yalnızca canlı izin olduğu kareler)", "-" * 40]
    for k in sorted(sonuc["benzer"] + sonuc["atlanan"], key=lambda r: r["kare"]):
        L += [f"Frame {k['kare']}:", f"  önceki etiketli kare (referans): {k['onceki_etiketli_kare']}",
              f"  sonraki etiketli kare: {k['sonraki_etiketli_kare'] if k['sonraki_etiketli_kare'] is not None else 'yok'}",
              f"  tüm kare benzerliği (referansa): {_p(k['kare_benzerligi']['onceki'])}  (kare farkı {_p(k['kare_farki'])})"]
        km = k.get("kamera_hareketi")
        if km:
            L += [f"  kamera hareketi: dx: {_i(km['dx'])}  dy: {_i(km['dy'])}  ({_kamera_yontem_ad(km)})"]
        if not k["kutular"]:
            L += [f"  karar: {k['karar']} — {k['neden']}", ""]
            continue
        for x in k["kutular"]:
            L.append(f"  iz {x['iz']} ({x['sinif_ad']}, {x['adim']}. adım, {x['hareket']}):")
            hd = x.get("hareket_detay") or {}
            if hd.get("kamera_telafisi"):
                L.append(f"    kamera hareketi (kutuda): dx: {_i(hd['kamera_dx'])}  dy: {_i(hd['kamera_dy'])}")
                L.append(f"    nesne hareketi: dx: {_i(hd['nesne_dx'])}  dy: {_i(hd['nesne_dy'])}"
                         + (f"  ({hd['nesne_olcumu']})" if hd.get("nesne_olcumu") else "  (ölçülmedi, nesne sabit sayıldı)"))
                if hd.get("not"):
                    L.append(f"    not: {hd['not']}")
            elif hd:
                L.append(f"    toplam hareket: dx: {_i(hd['toplam_dx'])}  dy: {_i(hd['toplam_dy'])}")
            if x["benzerlik"] is not None:
                L.append(f"    benzerlik: {_p(x['benzerlik'])}  (hizalama sapması {x['hizalama_sapmasi']:.2f} kutu boyu)")
            L.append(f"    karar: {x['karar']}" + (f" → {hd['bbox_karari']}" if hd.get("bbox_karari") else "") + f" — {x['neden']}")
        L.append("")
    return "\n".join(L) + "\n"


def analiz_yaz(analiz_dizin, sonuc, bilgi):
    """analiz/benzer_kareler.json, atlanan_kareler.json, kamera_hareketi.json, bbox_hareketleri.json, takip_raporu.txt"""
    analiz_dizin = Path(analiz_dizin)
    analiz_dizin.mkdir(parents=True, exist_ok=True)
    ust = {"video": bilgi["video"], "etiket_klasoru": bilgi["etiket_klasoru"], "onek": bilgi["onek"], "ayar": bilgi["ayar"],
           "kare_boyutu_px": sonuc["kare_boyutu"], "model_etiketi_olarak_referans_alinmayan": bilgi.get("haric_sayisi", 0),
           "aciklama": "kutu_px: analiz çözünürlüğünde [x1,y1,x2,y2]; kutu_norm: YOLO biçimi [cx,cy,w,h] (0-1). "
                       "benzerlik = taşınan kutu bölgesinin referans etiketli karedeki kutuyla SSIM'i. "
                       "kare_benzerligi / kare_farki yalnızca bilgi içindir. Hiçbir şey etiket klasörüne yazılmadı."}
    (analiz_dizin / "benzer_kareler.json").write_text(json.dumps(
        {**ust, "aciklama_kume": "En az bir kutusu devam ettirilen kareler (aynı karedeki atlanan kutular da burada, nedenleriyle).",
         "kare_sayisi": len(sonuc["benzer"]), "kareler": sonuc["benzer"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    (analiz_dizin / "atlanan_kareler.json").write_text(json.dumps(
        {**ust, "aciklama_kume": "Canlı izi olduğu hâlde hiçbir kutusu gösterilmeyen kareler (neden yazılıdır).",
         "kare_sayisi": len(sonuc["atlanan"]), "kareler": sonuc["atlanan"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    birim = {"kare_boyutu_px": sonuc["kare_boyutu"], "orijinal_boyut_px": sonuc.get("orijinal_boyut"),
             "birim": "analiz çözünürlüğünde piksel; orijinal piksel = değer x (orijinal genişlik / analiz genişliği)"}
    (analiz_dizin / "kamera_hareketi.json").write_text(json.dumps(
        {"video": bilgi["video"], "kamera_telafisi": bool(sonuc.get("kamera_telafisi")), **birim,
         "aciklama": "Her satır: önceki kareden bu kareye global kamera hareketi (yalnızca canlı izin olduğu kareler). "
                     "dx/dy: sahnenin görüntü merkezindeki kayması (drone sağa giderse sahne sola kayar, dx eksi). "
                     "aci_derece / olcek: dönme ve yakınlaşma (alçalma). matris: 3x3, [x,y,1] önceki kare -> bu kare. "
                     "yontem: orb_afin | orb_homografi | faz_korelasyonu (ORB yetmedi) | bulunamadi (0 kabul edildi). "
                     "inlier: RANSAC'ın uyumlu bulduğu eşleşme sayısı; izlenen kutuların içindeki noktalar kullanılmaz.",
         "kare_sayisi": len(sonuc.get("kamera") or []), "kareler": sonuc.get("kamera") or []}, ensure_ascii=False, indent=1), encoding="utf-8")
    satirlar = bbox_hareket_satirlari(sonuc)
    (analiz_dizin / "bbox_hareketleri.json").write_text(json.dumps(
        {"video": bilgi["video"], "kamera_telafisi": bool(sonuc.get("kamera_telafisi")), **birim,
         "aciklama": "Her canlı iz için her kare: kamera_hareketi (kutunun bulunduğu yerde kameranın etkisi), nesne_hareketi "
                     "(kamera çıkarıldıktan sonra kutunun kendi hareketi), toplam_hareket (görüntüde kutunun gittiği). "
                     "toplam = kamera + nesne. gosterildi=false ise kutu o karede çizilmedi (neden yazılı). "
                     "Telafi kapalıysa yalnızca toplam doludur. Hiçbir şey etiket klasörüne yazılmadı.",
         "satir_sayisi": len(satirlar), "satirlar": satirlar}, ensure_ascii=False, indent=1), encoding="utf-8")
    (analiz_dizin / "takip_raporu.txt").write_text(rapor_metni(sonuc, bilgi), encoding="utf-8")


# ------------------------------------------------------------------ video yazıcı
class VideoYazici:
    """mp4v ile geçici dosyaya yazar; ffmpeg varsa H.264'e çevirir (tarayıcı ve her oynatıcı açsın), yoksa mp4v kalır."""

    def __init__(self, yol, fps, boyut):
        import cv2

        self.yol, self.gecici = Path(yol), Path(yol).with_name("etiketli_video.yazilirken.mp4")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        self.w = cv2.VideoWriter(str(self.gecici), cv2.VideoWriter_fourcc(*"mp4v"), fps or 30.0, tuple(boyut))
        if not self.w.isOpened():
            raise RuntimeError("Çıktı videosu açılamadı (mp4v codec).")

    def yaz(self, img):
        self.w.write(img)

    def kapat(self):
        self.w.release()
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(self.gecici), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                "-crf", "20", "-preset", "fast", "-movflags", "+faststart", str(self.yol)], capture_output=True)
            if r.returncode == 0 and self.yol.exists():
                self.gecici.unlink(missing_ok=True)
                return "h264"
        self.yol.unlink(missing_ok=True)
        self.gecici.replace(self.yol)
        return "mp4v"

    def iptal(self):
        try:
            self.w.release()
        finally:
            self.gecici.unlink(missing_ok=True)


# ------------------------------------------------------------------ komut satırı (ayrı süreç)
def _durum_yazici(yol):
    son = [0.0]

    def yaz(veri, zorla=False):
        if not zorla and time.time() - son[0] < 0.5:
            return
        son[0] = time.time()
        for _ in range(20 if zorla else 1):   # Windows'ta rename yok (PermissionError verirdi): doğrudan yaz, olmazsa atla
            try:
                Path(yol).write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
                return
            except OSError:
                time.sleep(0.05)
    return yaz


def main():
    import cv2

    ap = argparse.ArgumentParser(description="Etiketli Video Önizleme")
    ap.add_argument("--is", dest="is_yolu", required=True)
    args = ap.parse_args()
    job = json.loads(Path(args.is_yolu).read_text(encoding="utf-8"))
    d = Path(job["is_dizini"])
    cikti = Path(job["cikti"])
    yaz_durum = _durum_yazici(d / "durum.json")
    iptal_yolu = d / "iptal.bayrak"
    ayar = {**VARSAYILAN, **job.get("ayar", {})}
    log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)   # noqa: E731
    sonuc = {"durum": "hata"}
    yazici = None
    try:
        etiket_klasoru = Path(job["etiket_klasoru"]).resolve()
        if cikti.resolve() == etiket_klasoru or etiket_klasoru in cikti.resolve().parents:
            raise ValueError("Çıktı klasörü etiket klasörünün içinde olamaz (etiket klasörüne hiçbir şey yazılmaz).")
        tara = etiketleri_tara(etiket_klasoru)
        onek = job.get("onek") or onek_temizle(job["video"])
        if onek not in tara:
            if len(tara) == 1:
                onek = next(iter(tara))
                log(f"Uyarı: istenen ön ekli etiket yok; klasördeki tek ön ek kullanılıyor: '{onek}'")
            else:
                mevcut = ", ".join(f"'{o['onek']}' ({o['adet']})" for o in tarama_ozeti(tara)[:8]) or "hiç etiket dosyası yok"
                raise ValueError(f"'{onek}' ön ekli etiket dosyası bulunamadı. Klasördeki ön ekler: {mevcut}. Ön eki elle seç.")
        haric = set(job.get("haric_stemler") or [])
        etiketler, bozuk, haric_say, ofset = {}, 0, 0, int(ayar["kare_ofset"])
        for no, yol in tara[onek].items():
            if yol.stem in haric:      # senin onaylamadığın model etiketi: referans olmaz
                haric_say += 1
                continue
            kutular, b = etiket_oku(yol)
            bozuk += b
            etiketler[no + ofset] = kutular
        cap = cv2.VideoCapture(job["video"])
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        cap.release()
        log(f"Etiketli video önizleme | {job['video']} | {toplam} kare | referans: {len(etiketler)} kare (ön ek '{onek}'), "
            f"model etiketi olduğu için atlanan: {haric_say}, bozuk satır: {bozuk}")
        log("Ayarlar: " + json.dumps(ayar, ensure_ascii=False))
        log(f"Kod: {Path(__file__).resolve()} (sürüm {SURUM})")

        def kaynak():
            cap = cv2.VideoCapture(job["video"])
            no = 0
            while True:
                ok, img = cap.read()
                if not ok:
                    break
                yield no, img
                no += 1
            cap.release()

        def yaz(no, img, cizimler, metin):
            nonlocal yazici
            if not ayar["video_yaz"]:
                return
            if yazici is None:
                yazici = VideoYazici(cikti / "etiketli_video.mp4", fps, (img.shape[1], img.shape[0]))
            yazici.yaz(ciz(img.copy(), cizimler, no, metin))

        r = isle(kaynak, etiketler, ayar, yaz=yaz, durum=yaz_durum, iptal=iptal_yolu.exists, toplam=toplam, siniflar=job.get("siniflar"))
        codec = None
        if yazici is not None:
            yaz_durum({"asama": "video", "asama_ad": "Video kodlanıyor", "islenen": toplam, "toplam": toplam}, zorla=True)
            codec = yazici.kapat()
            yazici = None
        yaz_durum({"asama": "analiz", "asama_ad": "Analiz dosyaları yazılıyor", "islenen": toplam, "toplam": toplam}, zorla=True)
        bilgi = {"video": job["video"], "etiket_klasoru": str(etiket_klasoru), "onek": onek, "ayar": ayar, "haric_sayisi": haric_say,
                 "cikti_video": str(cikti / "etiketli_video.mp4") if ayar["video_yaz"] else None}
        analiz_yaz(cikti / "analiz", r, bilgi)
        sonuc = {"durum": "tamam", "sayac": {**r["sayac"], "bozuk_etiket_satiri": bozuk, "model_etiketi_atlanan": haric_say},
                 "sure_sn": r["sure_sn"], "video": job["video"], "onek": onek, "ayar": ayar, "fps": fps, "cikti": str(cikti), "codec": codec,
                 "video_var": bool(ayar["video_yaz"]), "kare_boyutu": r["kare_boyutu"]}
        log(f"Bitti: {json.dumps(r['sayac'], ensure_ascii=False)}")
    except Iptal:
        if yazici is not None:
            yazici.iptal()
        sonuc = {"durum": "iptal", "mesaj": "Kullanıcı iptal etti. Etiket klasörüne ve veri setine hiçbir şey yazılmamıştı."}
        log(sonuc["mesaj"])
    except Exception as e:  # noqa: BLE001
        if yazici is not None:
            yazici.iptal()
        traceback.print_exc()
        sonuc = {"durum": "hata", "mesaj": f"{type(e).__name__}: {e}"}
    yaz_durum({"asama": "bitti", "durum": sonuc["durum"]}, zorla=True)
    sonuc["kod_surumu"], sonuc["kod_yolu"] = SURUM, str(Path(__file__).resolve())
    ozet = {k: sonuc.get(k) for k in ("durum", "mesaj", "sayac", "sure_sn", "ayar", "video", "onek", "cikti", "codec", "video_var", "kod_surumu")}
    (d / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    return 0 if sonuc["durum"] != "hata" else 1


if __name__ == "__main__":
    sys.exit(main())
