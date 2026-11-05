"""Tek klasörlük veri seti düzeni ve eski (düz) düzenden taşıma.

Yeni düzen: kullanıcının seçtiği klasör (kök) her şeyi içerir.
    testt3/
      testt3_veri/      resimler + .txt etiketler + classes.txt (veri klasörü)
      testt3_calisma/   çalışma klasörü (turlar, modeller, durum.json ...)
      testt3_egitim/    Eğitim Pipeline çıktıları (her koşu kendi alt klasöründe)
Eski düzen: resimler doğrudan testt3/ içinde, çalışma klasörü yanında (testt3_calisma kardeş klasör). Eski düzen
çalışmaya devam eder; taşıma kullanıcı onaylayınca yapılır (plan() hiçbir şeye dokunmaz, uygula() taşır).

Güvenlik: hiçbir dosya silinmez ya da üzerine yazılmaz (os.rename hedef varsa hata verir); her taşıma önce
<kök>/duzen_tasima_kaydi.json'a yazılır; arada hata olursa o ana kadar yapılanlar ters sırayla geri alınır.
Bu modül Flask'a ve paylaşılan sunucu durumuna bağlı değildir; kilit ve yeniden yükleme API katmanındadır.
"""
import json
import os
import re
import time
from pathlib import Path

RESIM_UZANTILARI = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
KAYIT_ADI = "duzen_tasima_kaydi.json"
# Çalışma klasöründe eski mutlak yolların aranacağı metin dosyaları. Parça/etiket klasörlerindeki .txt'ler YOLO
# satırlarıdır (yol içermez); binlercesini okumamak için atlanır.
METIN_UZANTILARI = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".txt"}
ATLANAN_KLASORLER = {"labels", "images", "kareler"}
EN_BUYUK_METIN = 50 * 1024 * 1024


def duzen_yollari(kok):
    """Yeni düzende kökün alt klasörleri: {"veri", "calisma", "egitim"}."""
    kok = Path(kok)
    return {ad: kok / f"{kok.name}_{ad}" for ad in ("veri", "calisma", "egitim")}


def proje_koku(klasor):
    """Klasör yeni düzendeki bir veri setine aitse onun kökü, değilse None.

    Kabul edilenler: kökün kendisi (içinde <ad>_veri var), <kök>/<kök>_veri ve onun bir alt klasörü
    (ör. <kök>_veri/images, YOLO düzeni)."""
    p = Path(klasor)
    if (p / f"{p.name}_veri").is_dir():
        return p
    for c in (p, p.parent):
        if c.name == f"{c.parent.name}_veri" and c.is_dir():
            return c.parent
    return None


def veri_klasoru_coz(klasor):
    """Kullanıcı kökü seçtiyse veri klasörünü döndürür; aksi hâlde klasörün kendisini."""
    p = Path(klasor)
    kok = proje_koku(p)
    return duzen_yollari(kok)["veri"] if kok is not None and kok == p else p


def proje_calisma(klasor):
    """Yeni düzendeki bir klasörün çalışma klasörü, düzen dışındaysa None."""
    kok = proje_koku(klasor)
    return duzen_yollari(kok)["calisma"] if kok is not None else None


def egitim_cikti_varsayilani(images):
    """Pipeline çıktı klasörü boş bırakılınca: <kök>/<kök>_egitim/<tarih-saat>. Düzen dışındaysa None."""
    kok = proje_koku(images)
    return duzen_yollari(kok)["egitim"] / time.strftime("%Y%m%d-%H%M%S") if kok is not None else None


def _dolu(p):
    return p.exists() and (not p.is_dir() or any(p.iterdir()))


def plan(kok, images=None, labels=None):
    """Taşıma planı; hiçbir şeye dokunmaz. kok: düz veri klasörü (resimler doğrudan içinde).

    images/labels: şu an yüklü klasörler (verilirse düzen bunlara göre değerlendirilir)."""
    kok = Path(kok)
    hedef = duzen_yollari(kok)
    sonuc = {"kok": str(kok), "veri_hedef": str(hedef["veri"]), "calisma_hedef": str(hedef["calisma"]),
             "calisma_kaynak": None, "sayilar": {"resim": 0, "etiket": 0, "diger": 0}, "dosya_sayisi": 0,
             "alt_klasorler": [], "engeller": [], "tasinabilir": False}
    if proje_koku(kok) is not None:
        # Kökte <ad>_veri varken bir de doğrudan resimler duruyorsa hangisinin veri olduğu belirsizdir; yeni düzen
        # kuralı <ad>_veri'yi seçer ve kökteki resimler görünmez kalır. Sessiz geçilmez, taşıma da yapılmaz.
        if any(e.is_file() and os.path.splitext(e.name)[1].lower() in RESIM_UZANTILARI for e in os.scandir(kok)):
            sonuc["durum"] = "karisik"
            sonuc["engeller"].append(f"Klasörde hem doğrudan resimler hem {hedef['veri'].name} klasörü var; hangisinin "
                                     "veri olduğu belirsiz. Kullanılan veri {0} klasörü; kökteki resimleri elle "
                                     "oraya taşı ya da {0} klasörünün adını değiştir.".format(hedef["veri"].name))
            return sonuc
        sonuc["durum"] = "yeni"
        return sonuc
    if (images and Path(images) != kok) or (labels and Path(labels) != kok):
        sonuc["durum"] = "desteklenmiyor"
        sonuc["engeller"].append("Yalnızca resimlerin ve etiketlerin aynı klasörde durduğu (düz) veri setleri "
                                 "taşınabilir. images/ + labels/ ya da ayrı etiket klasörü düzenine dokunulmaz.")
        return sonuc
    sonuc["durum"] = "eski_duz"
    if not kok.is_dir():
        sonuc["engeller"].append(f"Klasör bulunamadı: {kok}")
        return sonuc
    for e in os.scandir(kok):
        if e.is_dir():
            sonuc["alt_klasorler"].append(e.name)
        elif e.is_file() and e.name != KAYIT_ADI:
            uzanti = os.path.splitext(e.name)[1].lower()
            tur = "resim" if uzanti in RESIM_UZANTILARI else "etiket" if uzanti == ".txt" else "diger"
            sonuc["sayilar"][tur] += 1
    sonuc["dosya_sayisi"] = sum(sonuc["sayilar"].values())
    eski_cal = kok.parent / f"{kok.name}_calisma"
    if eski_cal.is_dir():
        sonuc["calisma_kaynak"] = str(eski_cal)
    if not sonuc["sayilar"]["resim"]:
        sonuc["engeller"].append("Klasörde doğrudan resim yok; taşınacak düz bir veri seti değil.")
    for ad in ("veri", "calisma"):
        if _dolu(hedef[ad]):
            sonuc["engeller"].append(f"Hedef klasör zaten var ve boş değil: {hedef[ad]}. Hiçbir şeyin üzerine yazılmaz.")
    sonuc["tasinabilir"] = not sonuc["engeller"]
    return sonuc


def _varyantlar(yol):
    """Bir Windows/POSIX yolunun dosyalarda görünebileceği biçimler: düz, JSON'da kaçışlı (\\\\), eğik çizgili."""
    duz = str(yol)
    ters = duz.replace("/", "\\")
    return [ters.replace("\\", "\\\\"), ters, ters.replace("\\", "/")]


def yollari_duzelt(klasor, ciftler):
    """klasor altındaki metin dosyalarında eski mutlak yolları yenileriyle değiştirir; değişen dosya sayısını döner.

    ciftler: [(eski, yeni), ...]. Tek geçişte değiştirilir: yeni çalışma yolu (…\\testt3\\testt3_calisma) eski veri
    yolunu (…\\testt3) içerdiği için iki ayrı geçiş onu ikinci kez bozardı. Eşleşme yol sınırında biter
    (…\\testt3_calisma, …\\testt3 araması için eşleşme sayılmaz)."""
    eslesme = {}
    for eski, yeni in ciftler:
        for e, y in zip(_varyantlar(eski), _varyantlar(yeni)):
            eslesme[e.lower()] = y
    if not eslesme:
        return 0
    desen = re.compile("(" + "|".join(re.escape(e) for e in sorted(eslesme, key=len, reverse=True)) + r")(?=[\\/\"'\s,\]}]|$)",
                       re.IGNORECASE)
    degisen = 0
    for kok_dizin, alt, dosyalar in os.walk(klasor):
        alt[:] = [a for a in alt if a not in ATLANAN_KLASORLER]
        for ad in dosyalar:
            p = Path(kok_dizin) / ad
            if p.suffix.lower() not in METIN_UZANTILARI:
                continue
            try:
                if p.stat().st_size > EN_BUYUK_METIN:
                    continue
                metin = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            yeni_metin = desen.sub(lambda m: eslesme[m.group(1).lower()], metin)
            if yeni_metin != metin:
                p.write_text(yeni_metin, encoding="utf-8", newline="")
                degisen += 1
    return degisen


def _kayit_yaz(kok, veri):
    (Path(kok) / KAYIT_ADI).write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")


def uygula(kok):
    """Düz klasörü yeni düzene taşır. Plan engelliyse ValueError; taşıma yarıda kalırsa geri alıp OSError.

    Döner: {"veri", "calisma", "tasinan_dosya", "calisma_tasindi", "duzeltilen_dosya"}."""
    kok = Path(kok)
    p = plan(kok)
    if p["durum"] != "eski_duz" or not p["tasinabilir"]:
        raise ValueError(" ".join(p["engeller"]) or "Bu klasör zaten yeni düzende.")   # karışık/desteklenmeyen dahil
    hedef = duzen_yollari(kok)
    eski_cal = Path(p["calisma_kaynak"]) if p["calisma_kaynak"] else None
    dosyalar = [Path(e.path) for e in os.scandir(kok) if e.is_file() and e.name != KAYIT_ADI]
    kayit = {"tarih": time.strftime("%Y-%m-%d %H:%M:%S"), "durum": "basladi", "kok": str(kok),
             "veri": str(hedef["veri"]), "calisma_kaynak": str(eski_cal) if eski_cal else None,
             "calisma": str(hedef["calisma"]), "dosya_sayisi": len(dosyalar)}
    _kayit_yaz(kok, kayit)
    yapilan = []   # (kaynak, hedef) — geri alma ters sırayla
    olusan = []
    try:
        for d in (hedef["veri"], hedef["calisma"]):
            if not d.exists():
                d.mkdir()
                olusan.append(d)
        for f in dosyalar:
            os.rename(f, hedef["veri"] / f.name)
            yapilan.append((f, hedef["veri"] / f.name))
        if eski_cal:
            hedef["calisma"].rmdir()   # boş (plan doğruladı); rename hedefi var olmamalı
            olusan.remove(hedef["calisma"])
            os.rename(eski_cal, hedef["calisma"])
            yapilan.append((eski_cal, hedef["calisma"]))
    except OSError as e:
        hatalar = []
        for kaynak, varis in reversed(yapilan):
            try:
                os.rename(varis, kaynak)
            except OSError as e2:
                hatalar.append(f"{varis} -> {kaynak}: {e2}")
        for d in reversed(olusan):
            try:
                d.rmdir()
            except OSError:
                pass
        kayit.update(durum="geri_alindi" if not hatalar else "geri_alma_eksik", hata=str(e), geri_alinamayan=hatalar)
        _kayit_yaz(kok, kayit)
        ek = f" Geri alınamayanlar: {'; '.join(hatalar)}" if hatalar else " Yapılan her şey geri alındı."
        raise OSError(f"Taşıma yarıda kaldı ({e}). Dosya başka bir programda açık olabilir.{ek}") from e
    ciftler = ([(eski_cal, hedef["calisma"])] if eski_cal else []) + [(kok, hedef["veri"])]
    duzeltilen = yollari_duzelt(hedef["calisma"], ciftler)
    kayit.update(durum="tamam", tasinan_dosya=len(dosyalar), calisma_tasindi=bool(eski_cal), duzeltilen_dosya=duzeltilen)
    _kayit_yaz(kok, kayit)
    return {"veri": str(hedef["veri"]), "calisma": str(hedef["calisma"]), "tasinan_dosya": len(dosyalar),
            "calisma_tasindi": bool(eski_cal), "duzeltilen_dosya": duzeltilen}
