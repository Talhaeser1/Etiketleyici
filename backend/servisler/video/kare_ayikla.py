"""
Videodan (ya da hazır bir kare klasöründen) etiketleme için kare seçme.

İki kullanım:
  1) VİDEODAN:  python kare_ayikla.py --video ucus1.mp4 --cikti veriseti --adet 1000
  2) KLASÖRDEN: python kare_ayikla.py --klasor kareler_10000 --cikti veriseti --adet 1000
     (ffmpeg ile çıkarılmış binlerce kareden 1000 tanesini seçer; dosyalar yeniden sıkıştırılmadan kopyalanır)

--adet verilirse tam o kadar kare seçilir. Verilmezse --fps kullanılır (saniyede kaç kare, varsayılan 2).

Seçim nasıl yapılır (en doğru kareler için üç teknik):
  1) Zaman çizgisi --adet kadar eşit pencereye bölünür; böylece kareler videonun her yerine eşit dağılır.
  2) Her pencereden EN KESKİN kare seçilir (Laplace varyansı: kenar ne kadar netse o kadar yüksek).
     Drone titreşimi ve hızlı dönüşler bulanık kare üretir; sabit aralıkla seçmek bunları da alır.
  3) Bir önceki seçilene neredeyse aynı olan kare (drone havada asılı kalmışsa) atlanır ve pencerenin bir
     sonraki en keskin, farklı karesi denenir (dHash parmak izi). Çok bulanık pencereler de atlanır.
  Atlananlar yüzünden sayı --adet'in altında kalırsa pencereler sıklaştırılıp seçim tekrarlanır; sonuç tam
  --adet kare olur (videoda o kadar farklı kare varsa).

Kareler orijinal çözünürlükte kaydedilir. Dosya adları kare sırasını taşır (ör. ucus1_004530.jpg); Etiketleyici'nin
zamana dayalı özellikleri (titreme, test tamponu) bu sıraya dayanır. secim.csv'ye her karenin zamanı ve keskinliği
yazılır.

Gereken paketler: opencv-python ve numpy (Ultralytics kuruluysa ikisi de zaten var).
"""
import argparse
import csv
import math
import shutil
import statistics
import sys
import time
from pathlib import Path

import cv2
import numpy as np

OLCU_GENISLIK = 960        # keskinlik ve benzerlik küçültülmüş gri kopyada ölçülür (4K'yı tam boy ölçmek yavaş)
RESIM_UZANTI = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
EN_COK_DENEME = 6          # sayı tutturulamazsa pencereler en çok bu kadar kez sıklaştırılır
YEDEK_KESKINLIK = 0.6      # en keskin kare öncekine benziyorsa, yedek aday en az bu oranda keskin olmalı


# ------------------------------------------------------------------ ölçüler
def keskinlik(gri):
    """Laplace varyansı: kenarların netliği. Bulanık karede düşük, net karede yüksek."""
    return float(cv2.Laplacian(gri, cv2.CV_64F).var())


def dhash(gri, boyut=8):
    """Fark özeti (difference hash): 64 bitlik parmak izi. İki karenin bit farkı küçükse kareler neredeyse aynıdır."""
    k = cv2.resize(gri, (boyut + 1, boyut), interpolation=cv2.INTER_AREA)
    return np.packbits((k[:, 1:] > k[:, :-1]).flatten())


def hamming(a, b):
    return int(np.unpackbits(np.bitwise_xor(a, b)).sum())


def olc(kare, genislik=OLCU_GENISLIK):
    gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY) if kare.ndim == 3 else kare
    h, w = gri.shape[:2]
    if w > genislik:
        gri = cv2.resize(gri, None, fx=genislik / w, fy=genislik / w, interpolation=cv2.INTER_AREA)
    return keskinlik(gri), dhash(gri)


def resim_oku(yol):
    """cv2.imread Türkçe karakterli yollarda Windows'ta başarısız olur; dosyayı bayt olarak okuyup çözeriz."""
    return cv2.imdecode(np.fromfile(str(yol), dtype=np.uint8), cv2.IMREAD_COLOR)


def resim_yaz(yol, kare, png, kalite):
    ok, veri = cv2.imencode(".png" if png else ".jpg", kare,
                            [cv2.IMWRITE_PNG_COMPRESSION, 3] if png else [cv2.IMWRITE_JPEG_QUALITY, kalite])
    if not ok:
        raise OSError(f"Kare kodlanamadı: {yol}")
    yol.write_bytes(veri.tobytes())


def ilerleme(i, toplam, t0, etiket):
    if toplam and i % max(1, toplam // 20) == 0:
        print(f"  {etiket}: %{100 * i // toplam:3d}  ({time.time() - t0:.0f} sn)", flush=True)


# ------------------------------------------------------------------ 1. adım: bütün kareleri ölç
def videoyu_olc(yol, baslangic, bitis):
    """Videoyu bir kez baştan sona okur, her kare için (kare no, zaman, keskinlik, parmak izi) çıkarır.
    Kareler bellekte tutulmaz; yalnızca ölçüler tutulur (9.000 kare için birkaç MB)."""
    cap = cv2.VideoCapture(str(yol))
    if not cap.isOpened():
        sys.exit("Video açılamadı. Yolda Türkçe karakter varsa klasörü değiştir; codec desteklenmiyorsa ffmpeg ile mp4'e çevir.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Video: {W}x{H}, {fps:.2f} fps, {toplam} kare, {toplam / fps / 60:.1f} dakika")
    if baslangic > 0:
        cap.set(cv2.CAP_PROP_POS_MSEC, baslangic * 1000)
    olcu, t0, i = [], time.time(), 0
    print("1/2 Kareler ölçülüyor (keskinlik ve benzerlik)...")
    while True:
        ok, kare = cap.read()
        if not ok:
            break
        no = int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1
        zaman = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
        if zaman <= 0 and no > 0:
            zaman = no / fps                  # bazı dosyalar zaman damgası vermez
        if bitis is not None and zaman > bitis:
            break
        k, h = olc(kare)
        olcu.append({"no": no, "zaman": zaman, "k": k, "h": h})
        i += 1
        ilerleme(i, toplam, t0, "ölçüm")
    cap.release()
    return olcu, fps


def klasoru_olc(klasor):
    """Hazır kareleri (ad sırasıyla) ölçer. Sıra = zaman sırası kabul edilir."""
    import re

    def dogal(s):
        return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

    dosyalar = sorted((p for p in Path(klasor).iterdir() if p.suffix.lower() in RESIM_UZANTI), key=lambda p: dogal(p.name))
    if not dosyalar:
        sys.exit(f"Klasörde resim yok: {klasor}")
    print(f"Klasör: {len(dosyalar)} resim")
    print("1/2 Resimler ölçülüyor (keskinlik ve benzerlik)...")
    olcu, t0 = [], time.time()
    for i, p in enumerate(dosyalar, 1):
        kare = resim_oku(p)
        if kare is None:
            print(f"  okunamadı, atlandı: {p.name}")
            continue
        k, h = olc(kare)
        olcu.append({"no": i - 1, "zaman": float(i - 1), "k": k, "h": h, "yol": p})
        ilerleme(i, len(dosyalar), t0, "ölçüm")
    return olcu


# ------------------------------------------------------------------ 2. adım: seçim
def pencerelere_bol(olcu, pencere):
    t_bas, t_son = olcu[0]["zaman"], olcu[-1]["zaman"]
    uzun = max(t_son - t_bas, 1e-9)
    gruplar = [[] for _ in range(pencere)]
    for i, o in enumerate(olcu):
        gruplar[min(pencere - 1, int((o["zaman"] - t_bas) / uzun * pencere))].append(i)
    return gruplar


def tipik_keskinlik(olcu, pencere):
    """'Ulaşılabilir' keskinlik: her pencerenin en keskin karesinin ortancası. Bütün karelerin ortancası
    kullanılmaz; titreşimli videoda karelerin çoğu bulanık olabilir ve ortanca da bulanık çıkar."""
    return statistics.median(max(olcu[i]["k"] for i in g) for g in pencerelere_bol(olcu, pencere) if g)


def sec(olcu, pencere, benzerlik, bulanik, tipik=None):
    """Zaman çizgisini 'pencere' kadar eşit parçaya böler, her parçadan en keskin ve öncekine benzemeyen
    kareyi seçer. Döner: (seçilen sıra numaraları, atlanan benzer pencere, atlanan bulanık pencere)."""
    gruplar = pencerelere_bol(olcu, pencere)
    if tipik is None:
        tipik = tipik_keskinlik(olcu, pencere)
    secilen, benzer, bulanik_say, son_h = [], 0, 0, None
    for g in gruplar:
        if not g:
            continue
        aday = sorted(g, key=lambda i: -olcu[i]["k"])
        if bulanik > 0 and olcu[aday[0]]["k"] < bulanik * tipik:
            bulanik_say += 1
            continue
        bulundu = None
        en_iyi = olcu[aday[0]]["k"]
        for i in aday:   # en keskinden başla; öncekine çok benziyorsa sıradakini dene
            if olcu[i]["k"] < YEDEK_KESKINLIK * en_iyi:
                break    # bulanık bir kare yalnızca "farklı göründüğü" için seçilmesin (bulanıklık izi değiştirir)
            if benzerlik <= 0 or son_h is None or hamming(olcu[i]["h"], son_h) >= benzerlik:
                bulundu = i
                break
        if bulundu is None:
            benzer += 1
            continue
        secilen.append(bulundu)
        son_h = olcu[bulundu]["h"]
    return secilen, benzer, bulanik_say


def esit_azalt(secilen, adet):
    """Fazla seçildiyse zaman çizgisine eşit yayılarak 'adet' taneye indirir."""
    if len(secilen) <= adet:
        return secilen
    return [secilen[int(round(j * (len(secilen) - 1) / (adet - 1)))] for j in range(adet)] if adet > 1 else secilen[:1]


def adet_kadar_sec(olcu, adet, benzerlik, bulanik):
    """Tam 'adet' kare seçer. Benzer ya da bulanık diye atlanan pencereler sayıyı düşürürse pencereler
    sıklaştırılır ve seçim tekrarlanır; fazla gelirse eşit yayılarak azaltılır."""
    pencere = adet
    tipik = tipik_keskinlik(olcu, adet)   # ilk bölmeden ölçülür; pencereler sıklaşınca ölçü düşmesin
    for deneme in range(EN_COK_DENEME):
        secilen, benzer, bul = sec(olcu, min(pencere, len(olcu)), benzerlik, bulanik, tipik)
        if len(secilen) >= adet or pencere >= len(olcu):
            break
        pencere = min(len(olcu), math.ceil(pencere * adet / max(1, len(secilen))) + 1)
        print(f"  {len(secilen)} kare çıktı ({benzer} benzer, {bul} bulanık pencere atlandı); pencereler sıklaştırılıyor...")
    return esit_azalt(secilen, adet), benzer, bul


# ------------------------------------------------------------------ 3. adım: yazma
def videodan_yaz(yol, olcu, secilen, cikti, onek, png, kalite):
    """Videoyu ikinci kez okur ve yalnızca seçilen kareleri kaydeder. (Kareye atlamak, sıkıştırılmış videoda
    yavaş ve bazen yanlış kare verir; baştan sona okumak her zaman doğru kareyi verir.)"""
    hedef = {olcu[i]["no"]: i for i in secilen}
    son_no = max(hedef)
    cap = cv2.VideoCapture(str(yol))
    yazilan, t0, okunan = {}, time.time(), 0
    print(f"2/2 Seçilen {len(secilen)} kare kaydediliyor...")
    while True:
        ok, kare = cap.read()
        if not ok:
            break
        no = int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1
        okunan += 1
        if no in hedef:
            ad = f"{onek}_{no:06d}.{'png' if png else 'jpg'}"
            resim_yaz(cikti / ad, kare, png, kalite)
            yazilan[hedef[no]] = ad
        ilerleme(okunan, son_no + 1, t0, "kayıt")
        if no >= son_no:
            break
    cap.release()
    return yazilan


def klasorden_yaz(olcu, secilen, cikti):
    print(f"2/2 Seçilen {len(secilen)} kare kopyalanıyor (yeniden sıkıştırma yok, kalite kaybı yok)...")
    yazilan = {}
    for i in secilen:
        p = olcu[i]["yol"]
        shutil.copy2(p, cikti / p.name)
        yazilan[i] = p.name
    return yazilan


# ------------------------------------------------------------------ ana akış
def main():
    ap = argparse.ArgumentParser(description="Videodan ya da kare klasöründen etiketleme için en iyi kareleri seçer.")
    kaynak = ap.add_mutually_exclusive_group(required=True)
    kaynak.add_argument("--video", help="video dosyası (mp4, mov, avi ...)")
    kaynak.add_argument("--klasor", help="hazır kare klasörü (ör. ffmpeg ile çıkarılmış 10.000 kare)")
    ap.add_argument("--cikti", required=True, help="seçilen karelerin yazılacağı klasör (yoksa oluşturulur)")
    ap.add_argument("--adet", type=int, default=None, help="tam olarak kaç kare istiyorsun (ör. 1000)")
    ap.add_argument("--fps", type=float, default=2.0, help="--adet verilmezse: saniyede kaç kare (varsayılan 2)")
    ap.add_argument("--ad", default=None, help="dosya adı öneki (varsayılan: video dosyasının adı)")
    ap.add_argument("--png", action="store_true", help="kayıpsız PNG (çok yer kaplar); varsayılan JPEG")
    ap.add_argument("--kalite", type=int, default=95, help="JPEG kalitesi 1-100 (varsayılan 95)")
    ap.add_argument("--benzerlik", type=int, default=5,
                    help="seçilen kare öncekinden en az kaç bit farklı olmalı (0-64; 0 = kapalı; varsayılan 5)")
    ap.add_argument("--bulanik", type=float, default=0.25,
                    help="tipik keskinliğin bu oranının altındaki kareler hiç seçilmez (0 = kapalı; varsayılan 0,25)")
    ap.add_argument("--baslangic", type=float, default=0.0, help="videoda bu saniyeden başla (kalkışı atlamak için)")
    ap.add_argument("--bitis", type=float, default=None, help="videoda bu saniyede bitir")
    a = ap.parse_args()

    t0 = time.time()
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    if a.video:
        if not Path(a.video).exists():
            sys.exit(f"Video bulunamadı: {a.video}")
        olcu, _ = videoyu_olc(a.video, a.baslangic, a.bitis)
    else:
        if not Path(a.klasor).is_dir():
            sys.exit(f"Klasör bulunamadı: {a.klasor}")
        if Path(a.klasor).resolve() == cikti.resolve():
            sys.exit("--cikti, --klasor ile aynı olamaz; seçilenler yeni bir klasöre kopyalanır.")
        olcu = klasoru_olc(a.klasor)
    if not olcu:
        sys.exit("Hiç kare okunamadı.")

    if a.adet:
        if a.adet <= 0:
            sys.exit("--adet sıfırdan büyük olmalı.")
        if a.adet >= len(olcu):
            print(f"Uyarı: istenen {a.adet} kare, eldeki {len(olcu)} karenin hepsi demek; hepsi alınıyor.")
            secilen, benzer, bul = list(range(len(olcu))), 0, 0
        else:
            secilen, benzer, bul = adet_kadar_sec(olcu, a.adet, a.benzerlik, a.bulanik)
    else:
        sure = olcu[-1]["zaman"] - olcu[0]["zaman"]
        if a.klasor:
            sys.exit("Klasör modunda --adet ver (ör. --adet 1000).")
        pencere = max(1, int(sure * a.fps))
        print(f"Hedef: saniyede {a.fps:g} kare -> en çok {pencere} kare")
        secilen, benzer, bul = sec(olcu, pencere, a.benzerlik, a.bulanik)

    onek = a.ad or (Path(a.video).stem if a.video else None)
    yazilan = videodan_yaz(a.video, olcu, secilen, cikti, onek, a.png, a.kalite) if a.video \
        else klasorden_yaz(olcu, secilen, cikti)

    with open(cikti / "secim.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["dosya", "kaynak_sira", "zaman_sn" if a.video else "kaynak_dosya", "keskinlik"])
        for i in secilen:
            if i in yazilan:
                o = olcu[i]
                w.writerow([yazilan[i], o["no"], round(o["zaman"], 3) if a.video else o["yol"].name, round(o["k"], 1)])
    print(f"\nBitti ({time.time() - t0:.0f} sn): {len(olcu)} kareden {len(yazilan)} kare seçildi.")
    if a.adet and len(yazilan) < a.adet:
        print(f"  Not: {a.adet} istendi ama kaynakta bu kadar farklı kare yok; --benzerlik 0 ile benzerleri de alabilirsin.")
    print(f"  son seçimde atlanan pencere: {benzer} benzer (drone yerinde duruyor), {bul} çok bulanık")
    print(f"  klasör: {cikti.resolve()}")


if __name__ == "__main__":
    main()
