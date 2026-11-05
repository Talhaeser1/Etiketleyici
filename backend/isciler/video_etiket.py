"""
Videoyu etiketle (v4.4): best.pt ile bir videonun karelerini etiketler ve kareler arası tutarlılıkla modelin
kaçırdığı karelerdeki kutuları tamamlar.

Sorun: model aynı insanı bazı karelerde bulup bazılarında kaçırıyor (var, yok, var, yok...). Kaçırılan kareler
etiketsiz kalıyor. Çözüm, iki geçiş:

  1. geçiş (takip):    her kare modelden geçer; ByteTrack her tespite bir iz kimliği verir. Yalnızca kutular
                       saklanır (kare başına birkaç sayı), görüntü saklanmaz.
  2. geçiş (doldurma): video yeniden okunur; son 'maks_bakis + 2' kare bellekte tutulur. Bu pencere içinde
                       boşluk doldurma, geri ve ileri bakış yapılır. Bir kare pencereden çıkarken artık hiçbir
                       karar onu değiştiremez; kare o zaman (her N. kare) diske yazılır.

Boşluk doldurma (aynı iz a. ve b. karede var, aradaki boşluk <= maks_bakis):
  a) kutu, son güvenilir kutu ile b. karedeki kutu arasında doğrusal ara değerle tahmin edilir,
  b) model o karede düşük güvenle (0,05) yeniden çalıştırılır; aynı sınıftan IoU >= 0,5 kutu varsa o kullanılır,
  c) yoksa kutu bölgesi, son tespit edilen karedeki bölgeyle karşılaştırılır: drone hareketi için küçük bir
     pencerede cv2.matchTemplate ile hizalanır, sonra SSIM hesaplanır. Benzerlik >= eşik ise etiketlenir.
Geri bakış: iz t. karede başladıysa t-1, t-2, ... t-maks_bakis'e teker teker gidilir; her karede (b) ve (c)
  denenir. Benzerliğin eşiğin altına düştüğü ilk karede durulur (kişi o karede kadraja girmiştir). İz bittiğinde
  aynısı ileriye doğru yapılır.
En kısa iz: model tespiti 'en_kisa_iz'den az olan iz hiç doldurulmaz (tek karelik yanlış alarm çoğalmasın).
Benzer kareyi atla: kaydetmeden önce kare, son kaydedilenle SSIM ile karşılaştırılır; çok benzerse kaydedilmez.
  Bu yalnızca kaydetmeyi etkiler, takibi değil.

Bu dosya Flask'a ve Ultralytics'e bağlı değildir: çekirdek (isle) dışarıdan verilen 'tespit' ve 'yeniden tespit'
fonksiyonlarıyla çalışır, böylece sentetik verilerle test edilebilir. Ultralytics yalnızca main() içinde yüklenir.

Komut satırı (sunucu bunu ayrı süreç olarak başlatır):  python video_etiket.py --is <is.json>
"""
import argparse
import bisect
import hashlib
import json
import sys
import time
import traceback
from collections import deque
from pathlib import Path

import numpy as np

# Bu sayı sonuc.json'a yazılır. Sayfa, hata sonucunda bu alanı görmezse işi ESKİ bir video_etiket.py'nin çalıştırdığını
# anlar ve kullanıcıya hangi klasörden çalıştığını gösterir (durum.tmp -> durum.json PermissionError'ı eski koddandır).
KOD_SURUMU = "4.7"

VARSAYILAN = {
    "benzerlik_esik": 0.90,       # (c) SSIM eşiği; arayüzde %90
    "maks_bakis": 30,             # boşluk en fazla bu kadar kare; geri/ileri bakış en fazla bu kadar kare
    "guven": 0.25,                # yeni iz başlatma güveni (ByteTrack mevcut izlere daha düşük güvenli kutuları da bağlar)
    "kayit_araligi": 10,          # her N. kare kaydedilir
    "en_kisa_iz": 3,              # bundan az model tespiti olan iz doldurulmaz
    "bytetrack": True,
    "bosluk_doldur": True,
    "geri_bakis": True,           # geri ve ileri bakış
    "benzer_atla": True,
    "takip": False,               # Kapalıysa her karede yalnız YOLO tespiti
    "nms_iou": 0.40,
    "atla_esik": 0.95,            # son kaydedilenle SSIM bundan büyükse kare kaydedilmez
    "yeniden_guven": 0.05,        # (b) düşük güvenli yeniden tespit
    "yeniden_iou": 0.5,           # (b) yeniden tespit kutusunun tahmine IoU'su en az bu kadar
    "imgsz": 640,                 # model girdi boyutu (bizim modelimiz 640 ile eğitildi)
    "olcek_genislik": 1920,       # 2. geçişte bellekteki kareler bu genişliğe küçültülür (4K için yarıya)
    "baglam": 0.0,                # hizalama ve SSIM'de kutunun çevresinden alınan pay. 0: yalnızca kutunun kendisi.
                                  # Çevre eklenirse, zemine göre hareket eden nesnede çevre değiştiği için benzerlik düşer
                                  # (sentetik testte %15 çevreyle 0,70, çevresiz 0,997).
    "arama_payi": 0.5,            # matchTemplate arama penceresi: kutu boyunun bu oranı kadar her yöne
    "test_pay": 60,               # aynı videonun test karelerine bu kadar kare yakın kareler kaydedilmez
    "on_genislik": 0,             # >0 ise kare modele verilmeden önce bu genişliğe alan ortalamasıyla küçültülür
                                  # (modelin eğitildiği resim genişliği, ör. 1280). Doğrudan 4K -> 640 küçültme
                                  # küçük nesneleri bozar (örtüşme); bkz. egitim.py tam_tahmin.
}
KAYNAK_MODEL, KAYNAK_YENIDEN, KAYNAK_BENZERLIK = "model", "yeniden_tespit", "benzerlik"
SERIT_YOK, SERIT_MODEL, SERIT_DOLDU = "0", "1", "2"


class Iptal(Exception):
    pass


# ------------------------------------------------------------------ geometri
def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    kes = ix * iy
    bir = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kes
    return kes / bir if bir > 0 else 0.0


def ara_deger(k1, k2, t):
    """Doğrusal ara değer: t=0 -> k1, t=1 -> k2."""
    return [k1[i] + (k2[i] - k1[i]) * t for i in range(4)]


# ------------------------------------------------------------------ benzerlik
def ssim(a, b):
    """Yapısal benzerlik (Wang vd., 2004): 7x7 Gauss penceresi (sigma 1,5), 8 bit gri görüntü için sabitler.
    scikit-image gerektirmez. Çok küçük yamalar önce büyütülür (pencere anlamlı olsun)."""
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
    a, b, c, d = int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2))
    a, b, c, d = max(0, a), max(0, b), min(W, c), min(H, d)
    if c - a < 2 or d - b < 2:
        return None, (a, b)
    return img[b:d, a:c], (a, b)


def bolge_benzerligi(ref_img, ref_kutu, img, tahmin_kutu, baglam=0.0, arama_payi=0.5):
    """Referans karedeki kutu bölgesini (çevresiyle) hedef karede, tahmin edilen konumun çevresinde arar.
    Görüntüler gri ve aynı ölçekte olmalı. Döner: (SSIM, hizalanmış kutu [x1,y1,x2,y2] hedef görüntü
    koordinatında). Önce cv2.matchTemplate (TM_CCOEFF_NORMED) ile hizalanır (drone hareketi), sonra hizalanmış
    yamayla SSIM hesaplanır. Bulunamazsa (0, tahmin_kutu)."""
    import cv2

    w, h = ref_kutu[2] - ref_kutu[0], ref_kutu[3] - ref_kutu[1]
    if w < 3 or h < 3:
        return 0.0, list(tahmin_kutu)
    px, py = w * baglam, h * baglam
    sablon, (sx, sy) = _kirp(ref_img, ref_kutu[0] - px, ref_kutu[1] - py, ref_kutu[2] + px, ref_kutu[3] + py)
    if sablon is None:
        return 0.0, list(tahmin_kutu)
    th, tw = sablon.shape[:2]
    ax, ay = max(w, h) * arama_payi + 4, max(w, h) * arama_payi + 4
    pencere, (wx, wy) = _kirp(img, tahmin_kutu[0] - px - ax, tahmin_kutu[1] - py - ay,
                              tahmin_kutu[2] + px + ax, tahmin_kutu[3] + py + ay)
    if pencere is None or pencere.shape[0] < th or pencere.shape[1] < tw:
        return 0.0, list(tahmin_kutu)
    sonuc = np.nan_to_num(cv2.matchTemplate(pencere, sablon, cv2.TM_CCOEFF_NORMED), nan=-1.0)
    _, _, _, (mx, my) = cv2.minMaxLoc(sonuc)
    hedef = pencere[my:my + th, mx:mx + tw]
    s = ssim(sablon, hedef)
    # Şablonun sol üst köşesi hedefte (wx + mx, wy + my); kutu şablon içinde (ref_x1 - sx, ref_y1 - sy) konumunda
    cx = wx + mx + (ref_kutu[0] - sx) + w / 2
    cy = wy + my + (ref_kutu[1] - sy) + h / 2
    tw_, th_ = tahmin_kutu[2] - tahmin_kutu[0], tahmin_kutu[3] - tahmin_kutu[1]   # boyut: tahminin boyutu
    return s, [cx - tw_ / 2, cy - th_ / 2, cx + tw_ / 2, cy + th_ / 2]


def kare_benzerligi(a_gri, b_gri, genislik=320):
    """İki karenin küçültülmüş gri kopyalarında SSIM ('benzer kareyi atla' için)."""
    import cv2

    k = genislik / a_gri.shape[1]
    a = cv2.resize(a_gri, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    b = cv2.resize(b_gri, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return ssim(a, b)


# ------------------------------------------------------------------ ByteTrack kapalıyken basit iz atayıcı
class BasitIzci:
    """IoU'ya göre açgözlü eşleştirme: her tespit önceki karedeki aynı sınıftan en çok örtüşen ize bağlanır.
    ByteTrack kapalıyken (ya da testlerde) iz kimliği üretmek için."""

    def __init__(self, esik=0.3, maks_kayip=30):
        self.esik, self.maks_kayip = esik, maks_kayip
        self.izler = {}       # iz -> (son kare, kutu, sınıf)
        self.sonraki = 1

    def ata(self, kare, tespitler):
        """tespitler: [(sinif, guven, kutu)] -> [(iz, sinif, guven, kutu)]"""
        canli = {i: v for i, v in self.izler.items() if kare - v[0] <= self.maks_kayip}
        ciftler = sorted(((iou(k, v[1]), i, j) for j, (c, _, k) in enumerate(tespitler)
                          for i, v in canli.items() if v[2] == c), reverse=True)
        atanan, kullanilan, cikti = {}, set(), []
        for o, i, j in ciftler:
            if o < self.esik:
                break
            if j not in atanan and i not in kullanilan:
                atanan[j] = i
                kullanilan.add(i)
        for j, (c, g, k) in enumerate(tespitler):
            iz = atanan.get(j)
            if iz is None:
                iz, self.sonraki = self.sonraki, self.sonraki + 1
            self.izler[iz] = (kare, list(k), c)
            cikti.append((iz, c, g, list(k)))
        return cikti


# ------------------------------------------------------------------ çekirdek
def _durum_yazici(yol):
    son = [0.0]

    def yaz(veri, zorla=False):
        if yol is None:
            return
        if not zorla and time.time() - son[0] < 0.5:
            return
        son[0] = time.time()
        # Windows: sayfa durum.json'u okurken dosya adını değiştirmek (rename) PermissionError [WinError 5] verir ve işi düşürürdü.
        # Bu yüzden rename yok: doğrudan yazılır (okuyan yarım dosya görürse bir sonraki yoklamada düzelir). Yazılamazsa
        # ilerleme bilgisi bu seferlik atlanır; ilerleme önemsizdir, işi düşürmez.
        for _ in range(20 if zorla else 1):
            try:
                Path(yol).write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
                return
            except OSError:
                time.sleep(0.05)
    return yaz


def isle(kare_kaynagi, tespit, yeniden_tespit, ayar, kaydet=None, durum=None, iptal=None, toplam=0,
         yasak=None, ek_durum=None, goster=None):
    """Çekirdek algoritma.

    kare_kaynagi()        -> (kare_no, BGR görüntü) üreteci; iki kez çağrılır (iki geçiş)
    tespit(img, no)       -> [(iz | None, sinif, guven, [x1,y1,x2,y2])]   (1. geçiş; iz None ise BasitIzci atar)
    yeniden_tespit(img, no) -> [(sinif, guven, kutu)]  düşük güvenli tespit (2b); img ÖLÇEKLİ kare, kutu orijinal pikselde
    kaydet(no, img, kutular) -> True/False             kutular: [{"cls","kutu","kaynak","skor"}] (orijinal piksel)
    durum(sozluk)          ilerleme bildirimi;  iptal() -> True ise Iptal
    goster(no, img, kutular, olcek) her kare için SIRAYLA (v4.6.2 "videoda göster"): img 2. geçişin ölçekli BGR karesi,
                           kutular orijinal pikselde; ölçekli kutu = kutu * olcek. Hiçbir şey kaydetmez.
    yasak                  kaydedilmeyecek kare numaraları (sıralı liste, ör. test karelerinin komşuları ±test_pay)
    Döner: özet sözlüğü (sayaçlar, şerit, izler)."""
    import cv2

    a = {**VARSAYILAN, **(ayar or {})}
    M = int(a["maks_bakis"])
    sayac = {"islenen": 0, "kaydedilen": 0, "atlanan": 0, "doldurulan": 0, "yeniden_tespit": 0, "benzerlik": 0,
             "iz": 0, "kisa_iz": 0, "test_komsusu": 0, "zaten_var": 0, "toplam_kare": 0}
    bildir = durum or (lambda *_: None)
    t0 = time.time()

    def kontrol():
        if iptal and iptal():
            raise Iptal()

    # Takip kapalıysa her karede bağımsız YOLO tespiti; interpolasyon ve etiket okuma yok.
    if not a.get("takip", True):
        boyut = None
        serit = []
        son_kare = -1
        for no, img in kare_kaynagi():
            kontrol()
            boyut = boyut or (img.shape[1], img.shape[0])
            son_kare = no
            kutular = [{"cls": int(c), "kutu": [float(v) for v in k], "kaynak": KAYNAK_MODEL, "skor": float(g)}
                       for _, c, g, k in tespit(img, no)]
            if kaydet and no % int(a["kayit_araligi"]) == 0 and not (yasak and any(abs(no - y) <= a["test_pay"] for y in yasak)):
                if kaydet(no, img, kutular):
                    sayac["kaydedilen"] += 1
            if goster is not None:
                goster(no, img, kutular, 1.0)
            sayac["islenen"] += 1
            serit.append(SERIT_MODEL if kutular else SERIT_YOK)
            gecen = time.time() - t0
            hiz = sayac["islenen"] / max(gecen, 1e-6)
            bildir({"asama": "tespit", "asama_ad": "Her karede model tespiti", **sayac, "toplam": toplam,
                    "hiz": round(hiz, 1), "kalan_sn": round((toplam - sayac["islenen"]) / hiz) if toplam and hiz else None,
                    **(ek_durum or {})})
        sayac["toplam_kare"] = son_kare + 1
        return {"sayac": sayac, "serit": "".join(serit), "izler": 0,
                "sure_sn": round(time.time() - t0, 1), "boyut": boyut}

    # ---------------- 1. geçiş: algılama + takip
    izci = BasitIzci(maks_kayip=M) if not a["bytetrack"] else None
    tespitler = {}          # kare -> [(iz, sinif, guven, kutu)]
    son_kare = -1
    boyut = None
    for no, img in kare_kaynagi():
        kontrol()
        boyut = boyut or (img.shape[1], img.shape[0])
        d = tespit(img, no)
        if any(x[0] is None for x in d):
            izci = izci or BasitIzci(maks_kayip=M)
            d = izci.ata(no, [(c, g, k) for _, c, g, k in d])
        tespitler[no] = [(int(iz), int(c), float(g), [float(v) for v in k]) for iz, c, g, k in d]
        son_kare = no
        sayac["islenen"] += 1
        gecen = time.time() - t0
        hiz = sayac["islenen"] / max(gecen, 1e-6)
        bildir({"asama": "takip", "asama_ad": "1/2 Algılama ve takip", **sayac, "toplam": toplam,
                "hiz": round(hiz, 1), "kalan_sn": round((toplam - sayac["islenen"]) / hiz) if toplam and hiz else None,
                **(ek_durum or {})})
    sayac["toplam_kare"] = son_kare + 1
    if son_kare < 0:
        return {"sayac": sayac, "serit": "", "izler": 0}

    # İzler: iz -> sıralı [(kare, kutu, sınıf)]
    izler = {}
    for no in sorted(tespitler):
        for iz, c, g, k in tespitler[no]:
            izler.setdefault(iz, []).append((no, k, c))
    sayac["iz"] = len(izler)
    W, H = boyut

    # Görevler: hangi karede ne yapılacak (2. geçişte o kare okununca)
    gorev = {}   # kare -> [(tür, iz, veri)]
    for iz, n in izler.items():
        if len(n) < a["en_kisa_iz"]:
            sayac["kisa_iz"] += 1
            continue
        if a["bosluk_doldur"]:
            for (ka, kk_a, _), (kb, kk_b, _) in zip(n, n[1:]):
                bosluk = kb - ka - 1
                if 0 < bosluk <= M:
                    gorev.setdefault(kb, []).append(("bosluk", iz, (ka, kk_a, kb, kk_b)))
                elif bosluk > M and a["geri_bakis"]:   # uzun boşluk: iz bitti ve yeniden başladı say
                    gorev.setdefault(min(ka + M, son_kare), []).append(("ileri", iz, (ka, kk_a, n)))
                    gorev.setdefault(kb, []).append(("geri", iz, (kb, kk_b, n)))
        if a["geri_bakis"]:
            gorev.setdefault(n[0][0], []).append(("geri", iz, (n[0][0], n[0][1], n)))
            gorev.setdefault(min(n[-1][0] + M, son_kare), []).append(("ileri", iz, (n[-1][0], n[-1][1], n)))

    # Kare başına son kutular: önce model tespitleri; dolgular eklenecek
    kutular = {no: [{"cls": c, "kutu": k, "kaynak": KAYNAK_MODEL, "skor": round(g, 3), "iz": iz}
                    for iz, c, g, k in d] for no, d in tespitler.items()}

    # ---------------- 2. geçiş: doldurma ve kayıt
    olcek = 1.0 if goster is not None else min(1.0, float(a["olcek_genislik"]) / W)
    pencere = deque()          # (kare, ölçekli gri, ölçekli BGR)
    bellek = {}                # kare -> (gri, bgr)
    tam = {}                   # yalnızca kaydedilecek karelerin orijinal görüntüsü
    yeniden_onb = {}
    yasak = sorted(yasak or [])
    son_kaydedilen_gri = [None]
    serit = bytearray(SERIT_YOK.encode() * (son_kare + 1))
    t1 = time.time()
    islenen2 = [0]

    def olc(k):
        return [v * olcek for v in k]

    def geri_olc(k):
        return [v / olcek for v in k]

    def var_mi(no, c, k, esik=0.5):
        return any(x["cls"] == c and iou(x["kutu"], k) >= esik for x in kutular.get(no, []))

    def yeniden(no, c, tahmin):
        if no not in yeniden_onb:
            yeniden_onb[no] = yeniden_tespit(bellek[no][1], no) if yeniden_tespit else []
        en, en_k, en_g = 0.0, None, 0.0
        for c2, g2, k2 in yeniden_onb[no]:
            if c2 == c:
                o = iou(k2, tahmin)
                if o > en:
                    en, en_k, en_g = o, k2, g2
        return (en_k, en_g) if en >= a["yeniden_iou"] else (None, 0.0)

    def benzerlik(ref_no, ref_k, no, tahmin):
        s, hiz = bolge_benzerligi(bellek[ref_no][0], olc(ref_k), bellek[no][0], olc(tahmin),
                                  a["baglam"], a["arama_payi"])
        return s, geri_olc(hiz)

    def ekle(no, c, k, kaynak, skor, iz):
        k = [max(0.0, k[0]), max(0.0, k[1]), min(float(W), k[2]), min(float(H), k[3])]
        if k[2] - k[0] < 2 or k[3] - k[1] < 2:
            return False
        if any(iou(x["kutu"], k) >= 0.3 for x in kutular.get(no, [])):
            return False  # doğrulanmış model kutusunun üstüne ikinci takip katmanı çizme
        kutular.setdefault(no, []).append({"cls": c, "kutu": k, "kaynak": kaynak, "skor": round(float(skor), 3), "iz": iz})
        sayac["doldurulan"] += 1
        sayac[kaynak] += 1
        return True

    def dene(no, c, tahmin, ref, iz):
        """(b) yeniden tespit, sonra (c) benzerlik. Döner: (kabul?, kutu, yeni_ref?)"""
        k2, g2 = yeniden(no, c, tahmin)
        if k2 is not None:
            ekle(no, c, k2, KAYNAK_YENIDEN, g2, iz)
            return True, k2, (no, k2)
        s, hiz = benzerlik(ref[0], ref[1], no, tahmin)
        if s >= a["benzerlik_esik"] and iou(hiz, tahmin) >= 0.5:
            ekle(no, c, hiz, KAYNAK_BENZERLIK, s, iz)
            return True, hiz, None
        return False, None, None

    def hiz_tahmini(n, yon):
        """İzin ucundaki hareket: ilk/son iki tespitten kare başına kutu değişimi."""
        uc = n[:2] if yon < 0 else n[-2:]
        if len(uc) < 2 or uc[1][0] == uc[0][0]:
            return [0.0] * 4
        dt = uc[1][0] - uc[0][0]
        return [(uc[1][1][i] - uc[0][1][i]) / dt for i in range(4)]

    def gorev_calistir(tur, iz, veri, simdi):
        c = izler[iz][0][2]
        if tur == "bosluk":
            ka, kk_a, kb, kk_b = veri
            ref = (ka, kk_a)
            for no in range(ka + 1, kb):
                if no not in bellek or ref[0] not in bellek:
                    continue
                tahmin = ara_deger(ref[1], kk_b, (no - ref[0]) / (kb - ref[0]))
                if var_mi(no, c, tahmin):
                    continue
                ok, _, yeni_ref = dene(no, c, tahmin, ref, iz)
                if yeni_ref:
                    ref = yeni_ref
        else:
            yon = -1 if tur == "geri" else 1
            bas, kk, n = veri
            v = hiz_tahmini(n, yon)
            ref, onceki = (bas, kk), kk
            for adim in range(1, int(a["maks_bakis"]) + 1):
                no = bas + yon * adim
                if no < 0 or no > son_kare or no not in bellek or ref[0] not in bellek:
                    break
                tahmin = [onceki[i] + v[i] * yon for i in range(4)]
                kesik = [max(0, tahmin[0]), max(0, tahmin[1]), min(W, tahmin[2]), min(H, tahmin[3])]
                alan = (tahmin[2] - tahmin[0]) * (tahmin[3] - tahmin[1])
                if alan <= 0 or (kesik[2] - kesik[0]) * (kesik[3] - kesik[1]) < 0.5 * alan:
                    break                     # kutu kadrajdan çıkıyor
                if var_mi(no, c, tahmin):
                    break                     # nesne o karede zaten var (başka izle): uzatma burada biter
                ok, kutu, yeni_ref = dene(no, c, tahmin, ref, iz)
                if not ok:
                    break                     # benzerlik eşiğin altına düştü: kişi bu karede kadraja girmiştir
                onceki = kutu
                if yeni_ref:
                    ref = yeni_ref

    def kare_bitir(no):
        """Pencereden çıkan kare: artık hiçbir karar değiştiremez. Şerit ve (gerekirse) kayıt."""
        ks = kutular.get(no, [])
        if any(x["kaynak"] != KAYNAK_MODEL for x in ks):
            serit[no] = ord(SERIT_DOLDU)
        elif ks:
            serit[no] = ord(SERIT_MODEL)
        if no in tam:
            img = tam.pop(no)
            gri = bellek[no][0]
            if a["benzer_atla"] and son_kaydedilen_gri[0] is not None and \
                    kare_benzerligi(son_kaydedilen_gri[0], gri) >= a["atla_esik"]:
                sayac["atlanan"] += 1
            elif kaydet:
                if kaydet(no, img, ks):
                    sayac["kaydedilen"] += 1
                    son_kaydedilen_gri[0] = gri
                else:
                    sayac["zaten_var"] += 1
        if goster is not None and no in bellek:
            goster(no, bellek[no][1], ks, olcek)
        bellek.pop(no, None)
        yeniden_onb.pop(no, None)

    def yasak_mi(no):
        i = bisect.bisect_left(yasak, no - a["test_pay"])
        return i < len(yasak) and yasak[i] <= no + a["test_pay"]

    for no, img in kare_kaynagi():
        kontrol()
        kucuk = cv2.resize(img, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA) if olcek < 1 else img
        gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
        bellek[no] = (gri, kucuk)
        pencere.append(no)
        if no % int(a["kayit_araligi"]) == 0:
            if yasak and yasak_mi(no):
                sayac["test_komsusu"] += 1
            else:
                tam[no] = img
        for tur, iz, veri in gorev.pop(no, []):
            gorev_calistir(tur, iz, veri, no)
        while len(pencere) > M + 2:
            kare_bitir(pencere.popleft())
        islenen2[0] += 1
        hiz = islenen2[0] / max(time.time() - t1, 1e-6)
        bildir({"asama": "doldurma", "asama_ad": "2/2 Doldurma ve kayıt", **sayac, "islenen": islenen2[0],
                "toplam": son_kare + 1, "hiz": round(hiz, 1),
                "kalan_sn": round((son_kare + 1 - islenen2[0]) / hiz) if hiz else None, **(ek_durum or {})})
    for k in sorted(gorev):                     # video sonuna kalan görevler (ileri bakış)
        for tur, iz, veri in gorev[k]:
            gorev_calistir(tur, iz, veri, k)
    while pencere:
        kare_bitir(pencere.popleft())
    return {"sayac": sayac, "serit": serit.decode(), "izler": len(izler), "sure_sn": round(time.time() - t0, 1),
            "boyut": [W, H]}


# ------------------------------------------------------------------ YOLO (yalnızca gerçek çalıştırmada)
def yolo_fonksiyonlari(agirlik, ayar, siniflar, cihaz):
    """Ultralytics ile (1) takip eden tespit, (2) düşük güvenli yeniden tespit fonksiyonları.
    İki ayrı model nesnesi: model.track() izleyici geri çağrıları kaydeder; aynı nesneyle predict() çağrılırsa
    sonuçlar da izleyiciden geçer. Yeniden tespit bu yüzden ayrı bir nesneyle yapılır."""
    from ultralytics import YOLO

    a = {**VARSAYILAN, **ayar}
    izleyen = YOLO(agirlik)
    tahminci = YOLO(agirlik) if a["takip"] else None
    adlar = izleyen.names if isinstance(izleyen.names, dict) else dict(enumerate(izleyen.names))
    hedef = {str(c).lower(): i for i, c in enumerate(siniflar)}
    esle = {int(k): hedef.get(str(v).lower(), int(k) if int(k) < len(siniflar) else None) for k, v in adlar.items()}
    bilinen = {}  # iz -> (sınıf, son güvenilir kutu)
    dusuk = min(float(a["guven"]), 0.1)    # ByteTrack'in ikinci eşleştirmesi düşük güvenli kutulara ihtiyaç duyar

    on_g = int(a.get("on_genislik") or 0) if a["takip"] else 0

    def onisle(img):
        """Eğitimdeki gibi: önce on_genislik'e INTER_AREA ile küçült. Döner: (görüntü, ölçek)."""
        if on_g and img.shape[1] > on_g:
            import cv2

            k = on_g / img.shape[1]
            return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), k
        return img, 1.0

    def cikar(r, olcek=1.0):
        if r.boxes is None or len(r.boxes) == 0:
            return [], None
        b = r.boxes
        ids = b.id.cpu().numpy().astype(int).tolist() if getattr(b, "id", None) is not None else None
        return list(zip(b.cls.cpu().numpy().astype(int).tolist(), b.conf.cpu().numpy().tolist(),
                        (b.xyxy.cpu().numpy() / olcek).tolist())), ids

    def tespit(img, no):
        img, k = onisle(img)
        if a["takip"] and a["bytetrack"]:
            r = izleyen.track(img, persist=True, tracker="bytetrack.yaml", conf=dusuk, iou=float(a["nms_iou"]),
                              imgsz=int(a["imgsz"]), agnostic_nms=False, device=cihaz, verbose=False)[0]
            d, ids = cikar(r, k)
            if ids is None:
                return []
            cikti = []
            for (c, g, k), iz in zip(d, ids):
                c2 = esle.get(c)
                if c2 is None:
                    continue
                if g >= a["guven"]:
                    bilinen[iz] = (c2, k)
                    cikti.append((iz, c2, g, k))
                elif iz in bilinen and bilinen[iz][0] == c2 and iou(bilinen[iz][1], k) >= 0.2:
                    bilinen[iz] = (c2, k)
                    cikti.append((iz, c2, g, k))
            return cikti
        r = izleyen.predict(img, conf=float(a["guven"]), iou=float(a["nms_iou"]), imgsz=int(a["imgsz"]),
                            agnostic_nms=False, device=cihaz, verbose=False)[0]
        d, _ = cikar(r, k)
        return [(None, esle[c], g, k) for c, g, k in d if esle.get(c) is not None]

    def yeniden_tespit(img_olcekli, no):
        img_olcekli, k = onisle(img_olcekli)
        olcek = img_olcekli.shape[1] / max(1, yeniden_tespit.W)
        r = tahminci.predict(img_olcekli, conf=float(a["yeniden_guven"]), iou=float(a["nms_iou"]), imgsz=int(a["imgsz"]),
                             device=cihaz, verbose=False)[0]
        d, _ = cikar(r, olcek)
        return [(esle[c], g, k) for c, g, k in d if esle.get(c) is not None]

    yeniden_tespit.W = 0
    return tespit, yeniden_tespit


def kare_kaydedici(sahne, hedef_img, onek, siniflar, *, model_var=True):
    """Mevcut video kaydedicisi; eski iş ve seçim işi aynı yordamı kullanır."""
    import cv2
    sahne, hedef_img = Path(sahne), Path(hedef_img)
    d, stem, nc = sahne.parent, onek, len(siniflar)
    for alt in ("images", "labels", "kutular"):
        (sahne / alt).mkdir(parents=True, exist_ok=True)
    def kaydet(no, img, kutular):
        ad = f"{stem}_f{no:06d}.jpg"
        if (hedef_img / ad).exists():
            return False                       # veri setinde bu ad zaten var: üzerine yazma
        for uz in (".jpg", ".jpeg", ".png"):    # aynı video karesi kare_ayikla adıyla (<video>_009976.jpg) zaten varsa
            if (hedef_img / f"{stem}_{no:06d}{uz}").exists():
                return False                   # ikinci kez ekleme (aynı kare iki farklı etiketle olmasın)
        H, W = img.shape[:2]
        satir, kaynaklar = [], []
        for x in kutular:
            x1, y1, x2, y2 = x["kutu"]
            if not 0 <= x["cls"] < nc:
                continue
            satir.append(f"{x['cls']} {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}")
            kaynaklar.append({"kaynak": x["kaynak"], "skor": x["skor"]})
        ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        if not ok:
            raise OSError("Kare JPEG olarak kodlanamadı.")
        jpg.tofile(str(sahne / "images" / ad))
        if model_var:
            (sahne / "labels" / (ad[:-4] + ".txt")).write_text("\n".join(satir) + ("\n" if satir else ""), encoding="utf-8")
        dolgu = sum(1 for k in kaynaklar if k["kaynak"] != KAYNAK_MODEL)
        (sahne / "kutular" / (ad[:-4] + ".json")).write_text(json.dumps({"kutular": kaynaklar}), encoding="utf-8")
        with open(d / "kaydedilenler.jsonl", "a", encoding="utf-8") as f:   # sunucu bu satırı okuyunca kayıt alır
            f.write(json.dumps({"ad": ad, "dolgu": dolgu, "kutu": len(satir), "kare": no, "model_var": model_var}) + "\n")
        return True

    return kaydet


def main():
    try:
        from backend.isciler.egitim import cokme_korumasi   # Windows: çökme penceresi açılmasın, yığın log'a yazılsın
        cokme_korumasi()
    except Exception:  # noqa: BLE001
        pass
    import cv2

    ap = argparse.ArgumentParser()
    ap.add_argument("--is", dest="is_yolu", required=True)
    args = ap.parse_args()
    job = json.loads(Path(args.is_yolu).read_text(encoding="utf-8"))
    d = Path(job["cikti"])
    mod = job.get("mod", "veri_seti")
    if mod == "video":                 # v4.6.2: yalnızca video çıktısı; veri setine giden yol hiç kurulmaz
        return video_goster_main(job, d)
    sahne = d / "sahne"
    for alt in ("images", "labels", "kutular"):
        (sahne / alt).mkdir(parents=True, exist_ok=True)
    yaz_durum = _durum_yazici(d / "durum.json")
    iptal_yolu = d / "iptal.bayrak"
    ayar = {**VARSAYILAN, **job.get("ayar", {})}
    log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)   # noqa: E731
    sonuc = {"durum": "hata"}
    log(f"Kod: {Path(__file__).resolve()} (sürüm {KOD_SURUMU})")
    try:
        import torch

        cihaz = 0 if torch.cuda.is_available() else "cpu"
        gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "işlemci (CPU)"
        cap = cv2.VideoCapture(job["video"])
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        cap.release()
        log(f"Videoyu etiketle | {job['video']} | {toplam} kare | model: {job['agirlik']} | cihaz: {gpu}")
        log("Ayarlar: " + json.dumps(ayar, ensure_ascii=False))
        tespit, yeniden = yolo_fonksiyonlari(job["agirlik"], ayar, job["siniflar"], cihaz)

        def kaynak():
            cap = cv2.VideoCapture(job["video"])
            no = 0
            while True:
                ok, img = cap.read()
                if not ok:
                    break
                yeniden.W = img.shape[1]
                yield no, img
                no += 1
            cap.release()

        kaydet = kare_kaydedici(sahne, job["images"], job["onek"], job["siniflar"])

        ozet = isle(kaynak, tespit, yeniden, ayar, kaydet=kaydet,
                    durum=lambda v: yaz_durum({**v, "gpu": gpu}), iptal=iptal_yolu.exists, toplam=toplam,
                    yasak=job.get("yasak", []), ek_durum={"gpu": gpu})
        sonuc = {"durum": "tamam", **ozet, "fps": fps, "ayar": ayar, "video": job["video"], "model": job["agirlik"]}
        log(f"Bitti: {json.dumps(ozet['sayac'], ensure_ascii=False)}")
    except Iptal:
        sonuc = {"durum": "iptal", "mesaj": "Kullanıcı iptal etti. O ana kadar kaydedilen kareler veri setinde kalır."}
        log(sonuc["mesaj"])
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        sonuc = {"durum": "hata", "mesaj": f"{type(e).__name__}: {e}"}
    sonuc["kod_surumu"], sonuc["kod_yolu"] = KOD_SURUMU, str(Path(__file__).resolve())
    yaz_durum({"asama": "bitti", "durum": sonuc["durum"]}, zorla=True)
    ozet_yolu = d / "ozet.json"
    ozet = {k: sonuc.get(k) for k in ("durum", "mesaj", "sayac", "izler", "sure_sn", "ayar", "video", "model", "boyut", "fps")}
    ozet_yolu.write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    return 0 if sonuc["durum"] != "hata" else 1


# ------------------------------------------------------------------ v4.6.2: sadece videoda göster
def video_goster_main(job, d):
    """Model (best.pt) videoyu tarar, kutuları (model tespiti + kareler arası doldurma) VİDEONUN ÜZERİNE çizer.
    KESİN: veri setine, etiket klasörüne, etiketleyici listelerine HİÇBİR ŞEY yazılmaz. kaydet fonksiyonu hiç verilmez;
    iş dosyasında veri seti yolu bile yoktur. Yazılan tek yer: <iş>/output/ (etiketli_video.mp4 + analiz/)."""
    import cv2
    from backend.isciler import takip_onizleme as TP   # yalnızca video yazıcı (etikete dokunmaz)

    cikti = d / "output"
    (cikti / "analiz").mkdir(parents=True, exist_ok=True)
    yaz_durum = _durum_yazici(d / "durum.json")
    iptal_yolu = d / "iptal.bayrak"
    ayar = {**VARSAYILAN, **job.get("ayar", {}), "benzer_atla": False,
              "labels": job.get("labels", ""), "onek": job.get("onek", ""), "siniflar": job.get("siniflar", [])}
    log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)   # noqa: E731
    log(f"Kod: {Path(__file__).resolve()} (sürüm {KOD_SURUMU}) | mod: SADECE VİDEODA GÖSTER (hiçbir şey kaydedilmez)")
    sonuc = {"durum": "hata"}
    goster, jsonl = None, None
    siniflar = job.get("siniflar") or []
    ad = lambda c: siniflar[c] if 0 <= c < len(siniflar) else f"sinif_{c}"   # noqa: E731
    sayim = {"kare": 0, "kutulu_kare": 0, "model_kutu": 0, "dolgu_kutu": 0}
    try:
        agirlik = Path(job["agirlik"])
        if not agirlik.is_file():
            raise FileNotFoundError(f"Seçili model bulunamadı: {agirlik}")
        with open(agirlik, "rb") as model_dosyasi:
            model_sha256 = hashlib.file_digest(model_dosyasi, "sha256").hexdigest()
        if job.get("model_sha256") and model_sha256 != job["model_sha256"]:
            raise ValueError("Seçili model iş oluşturulduktan sonra değişti; işlem durduruldu.")
        import torch

        cihaz = 0 if torch.cuda.is_available() else "cpu"
        gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "işlemci (CPU)"
        cap = cv2.VideoCapture(job["video"])
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        cap.release()
        log(f"Videoda göster | {job['video']} | {toplam} kare | model: {job['agirlik']} | cihaz: {gpu}")
        log("Ayarlar: " + json.dumps(ayar, ensure_ascii=False))
        tespit, yeniden = yolo_fonksiyonlari(job["agirlik"], ayar, siniflar, cihaz)

        def kaynak():
            cap = cv2.VideoCapture(job["video"])
            no = 0
            while True:
                if job.get("maks_kare") is not None and no >= int(job["maks_kare"]):
                    break
                ok, img = cap.read()
                if not ok:
                    break
                yeniden.W = img.shape[1]
                yield no, img
                no += 1
            cap.release()

        jsonl = open(cikti / "analiz" / "kutular.jsonl", "w", encoding="utf-8")
        goster = _video_gosterici(cikti, fps, ad, sayim, jsonl, TP)
        ozet = isle(kaynak, tespit, yeniden, ayar, kaydet=None, durum=lambda v: yaz_durum({**v, "gpu": gpu, "mod": "video"}),
                    iptal=iptal_yolu.exists, toplam=toplam, ek_durum={"gpu": gpu, "mod": "video"}, goster=goster)
        jsonl.close()
        yaz_durum({"asama": "video", "asama_ad": "Video kodlanıyor", "islenen": toplam, "toplam": toplam, "mod": "video"}, zorla=True)
        codec = goster.kapat()
        (cikti / "analiz" / "rapor.txt").write_text(_video_rapor(job, ozet, sayim, ayar, codec), encoding="utf-8")
        sonuc = {"durum": "tamam", **ozet, "mod": "video", "fps": fps, "ayar": ayar, "video": job["video"], "model": job["agirlik"],
                 "model_sha256": model_sha256,
                 "gosterim": sayim, "codec": codec, "video_var": codec is not None, "cikti_klasoru": str(cikti)}
        log(f"Bitti: {json.dumps(sayim, ensure_ascii=False)} | video: {cikti / 'etiketli_video.mp4'}")
    except Iptal:
        sonuc = {"durum": "iptal", "mod": "video", "mesaj": "İptal edildi. Hiçbir şey kaydedilmedi."}
        log(sonuc["mesaj"])
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        sonuc = {"durum": "hata", "mod": "video", "mesaj": f"{type(e).__name__}: {e}"}
    finally:
        if jsonl is not None and not jsonl.closed:
            jsonl.close()
    if sonuc["durum"] != "tamam" and goster is not None:
        try:
            goster.iptal()
        except Exception:  # noqa: BLE001
            pass
    sonuc["kod_surumu"], sonuc["kod_yolu"] = KOD_SURUMU, str(Path(__file__).resolve())
    yaz_durum({"asama": "bitti", "durum": sonuc["durum"], "mod": "video"}, zorla=True)
    ozet = {k: sonuc.get(k) for k in ("durum", "mesaj", "sayac", "izler", "sure_sn", "ayar", "video", "model", "model_sha256", "boyut", "fps", "mod",
                                      "gosterim", "codec", "video_var")}
    (d / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    return 0 if sonuc["durum"] != "hata" else 1


def _video_gosterici(cikti, fps, ad, sayim, jsonl, TP):
    """isle()'nin goster kancası: her kareyi sırayla çizip videoya yazar. Model tespiti: yeşil düz çizgi + güven;
    doldurulan (modelin kaçırdığı, kareler arası tutarlılıkla bulunan): turuncu kesikli."""
    durum = {"yazici": None}

    def goster(no, img, kutular, olcek):
        if durum["yazici"] is None:
            durum["yazici"] = TP.VideoYazici(cikti / "etiketli_video.mp4", fps, (img.shape[1], img.shape[0]))
        import cv2
        cizim, satir = img.copy(), []
        for x in kutular:
            k = [v * olcek for v in x["kutu"]]
            model = x["kaynak"] == KAYNAK_MODEL
            renk = (255, 0, 0) if x["cls"] == 0 else (0, 255, 255) if x["cls"] == 1 else (60, 200, 60)
            cv2.rectangle(cizim, (round(k[0]), round(k[1])), (round(k[2]), round(k[3])), renk, 2)
            satir.append({"sinif": ad(x["cls"]), "kaynak": x["kaynak"],
                          "skor": x["skor"] if model else None, "kutu_px": [round(v, 1) for v in x["kutu"]]})
            sayim["model_kutu" if model else "dolgu_kutu"] += 1
        sayim["kare"] += 1
        sayim["kutulu_kare"] += bool(kutular)
        durum["yazici"].yaz(cizim)
        if satir:
            jsonl.write(json.dumps({"kare": no, "kutular": satir}, ensure_ascii=False) + "\n")

    def kapat():
        return durum["yazici"].kapat() if durum["yazici"] is not None else None

    def iptal():
        if durum["yazici"] is not None:
            durum["yazici"].iptal()

    goster.kapat, goster.iptal = kapat, iptal
    return goster


def _video_rapor(job, ozet, sayim, ayar, codec):
    s = ozet["sayac"]
    return "\n".join([
        "VİDEODA GÖSTER RAPORU", "=" * 40,
        f"Video  : {job['video']}", f"Model  : {job['agirlik']}", f"Süre   : {ozet.get('sure_sn')} sn",
        f"Çıktı  : etiketli_video.mp4 ({'H.264' if codec == 'h264' else 'mp4v: VLC ile aç' if codec else 'yazılmadı'})", "",
        "NOT: Bu iş veri setine, etiket klasörüne ve etiketleyici listelerine HİÇBİR ŞEY yazmadı.",
        "     Kutular yalnızca bu videonun üzerinde. Yeşil düz = model buldu (yanında güven), turuncu kesikli = model o karede",
        "     kaçırdı, kareler arası tutarlılıkla dolduruldu.", "",
        f"Video kare sayısı     : {sayim['kare']}", f"Kutu çizilen kare     : {sayim['kutulu_kare']}",
        f"Model kutusu          : {sayim['model_kutu']}", f"Doldurulan kutu       : {sayim['dolgu_kutu']}",
        f"  yeniden tespitle    : {s.get('yeniden_tespit', 0)}", f"  benzerlikle (SSIM)  : {s.get('benzerlik', 0)}",
        f"İz (takip edilen nesne): {s.get('iz', 0)}  (çok kısa olduğu için doldurulmayan: {s.get('kisa_iz', 0)})", "",
        "Ayarlar: " + json.dumps({k: ayar[k] for k in ("guven", "benzerlik_esik", "maks_bakis", "en_kisa_iz", "bytetrack",
                                                      "bosluk_doldur", "geri_bakis", "imgsz", "olcek_genislik", "on_genislik")},
                                ensure_ascii=False),
        "Kare kare kutular: analiz/kutular.jsonl (kare, sınıf, kaynak: model / yeniden_tespit / benzerlik, güven, kutu).", ""])


if __name__ == "__main__":
    sys.exit(main())
