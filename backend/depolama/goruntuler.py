"""Veri setindeki görüntü dosyalarının listesi ve bulunması. Refactor Adım 4'te app.py'den taşındı."""
import os
import time
from pathlib import Path

from flask import abort

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.utils import ortak as O


def goruntu_adlari():
    """Görüntü klasöründeki resim adları (doğal sıralı). 3 sn önbellekte; önbellek KLASÖRE bağlıdır.

    Eskiden önbellek yalnızca zamana bakıyordu. Arka plan izleyicisi (2 sn'de bir) listeyi eski klasörle
    tazeledikten hemen sonra veri klasörü değişirse, 3 sn boyunca yeni klasör için eski klasörün listesi
    dönüyordu (testlerde arada bir düşen test_veri_klasoru_bosluk_ve_turkce_karakterle_secilir de buydu)."""
    simdi = time.time()
    images = Path(st.CFG.get("images") or BASE / "images")
    onb = st._ONB
    if simdi - onb["zaman"] > 3 or onb.get("yol") != images:
        try:
            adlar = [e.name for e in os.scandir(images)
                     if os.path.splitext(e.name)[1].lower() in O.IMG_EXTS and e.is_file()
                     and not sinif_dosyasiyla_cakisir(e.name)]
        except OSError:
            adlar = []
        onb.update(adlar=O.dogal_sirala(adlar), zaman=simdi, yol=images)
    return onb["adlar"]


def find_image(name):
    images = st.CFG.get("images")
    if not images:
        abort(404)
    images = Path(images)
    p = images / name
    if p.parent != images or p.suffix.lower() not in O.IMG_EXTS or not p.exists() or sinif_dosyasiyla_cakisir(name, kesin=True):
        abort(404)
    # Kare adı diskteki dosya adıyla HARFİ HARFİNE aynı olmalı. Windows'ta "A.PNG" ve "a.png" aynı dosyayı açar
    # (kısa 8.3 adlar da öyle); ama sahiplik, test/tampon rolü ve inceleme kayıtları adı düz metin olarak karşılaştırır.
    # Eskiden etiketçi adın harfini değiştirerek bu korumaları atlıyor, başkasının ve test setinin etiketini
    # ezebiliyordu (2026-11-25). Bir karenin tek geçerli adı vardır: klasör listesindeki ad.
    if name not in goruntu_adlari() and not _diskte_tam_adla_var(images, name):
        abort(404)
    return p


def etiket_koku(ad):
    """Etiket dosyası çakışması için karşılaştırma anahtarı: uzantısız ad, harf büyüklüğünden bağımsız.
    Windows'ta Foto.txt ile foto.txt aynı dosyadır. Anahtar bilerek geniş tutulur (ı/I/i, ß/ss de eşleşir): yanlış
    eşleşme yalnız o kareyi etiketçiye kapatır, kaçırılan eşleşme ise korumayı deler."""
    return os.path.splitext(ad)[0].upper().casefold()


def sinif_dosyasiyla_cakisir(ad, kesin=False):
    """Bu resmin etiket dosyası sınıf listesi (classes.txt) olur mu? (classes.png, Classes.jpg ...)

    Etiket dosyası kök addan türetilir; kökü "classes" olan resmi kaydetmek sınıf listesini YOLO satırlarıyla
    eziyordu (2026-11-25). Böyle bir resim veri setinin karesi sayılmaz: listeye girmez, adıyla açılamaz.
    Etiketleyebilmek için resmin adı değiştirilmelidir.
    "classes" kökü her zaman ayrılmıştır (veri seti açılırken labels/classes.txt sınıf listesi sayılır). Sınıf dosyası
    başka adla verildiyse (--classes labels/sinif_listesi.txt) ve etiket klasöründeyse o kök de çakışır.
    kesin=True: ada ek olarak etiket yolunun sınıf dosyasıyla AYNI DOSYA olup olmadığına da bakılır (Windows kısa
    adı SINIF_~1.png -> SINIF_~1.txt = sinif_listesi.txt). Dosyaya dokunan erişim denetimleri bunu kullanır; liste
    taraması her ad için diske gitmesin diye kullanmaz."""
    kok = os.path.splitext(ad)[0]
    if kok.lower() == "classes":
        return True
    sinif = st.CFG.get("classes")
    if not sinif or Path(sinif).stem.lower() == "classes":
        return False
    sinif = Path(sinif)
    etiketler = Path(st.CFG.get("labels") or BASE / "labels")
    if kesin:
        try:
            if os.path.samefile(etiketler / (kok + ".txt"), sinif):
                return True
        except (OSError, ValueError):
            pass
    return (sinif.suffix.lower() == ".txt" and etiket_koku(sinif.name) == etiket_koku(ad)
            and os.path.normcase(os.path.abspath(sinif.parent)) == os.path.normcase(os.path.abspath(etiketler)))


def etiketi_ortak_kokler():
    """Birden çok resmin paylaştığı etiket kökleri (etiket_koku anahtarlarıyla). Görüntü listesiyle birlikte
    önbellekte tutulur; liste yenilenince yeniden hesaplanır."""
    adlar = goruntu_adlari()
    onb = st._ONB
    if onb.get("ortak_kaynak") is not adlar:
        sayim = {}
        for a in adlar:
            kok = etiket_koku(a)
            sayim[kok] = sayim.get(kok, 0) + 1
        onb["ortak"] = frozenset(k for k, n in sayim.items() if n > 1)
        onb["ortak_kaynak"] = adlar
    return onb["ortak"]


def etiketi_ortak_mi(name, kesin=False):
    """Bu karenin etiket dosyasını başka bir resim de kullanıyor mu? (aynı ad, farklı uzantı: ortak.png + ortak.jpg)

    Etiket dosyası kök addan türetilir (<kök>.txt); rol ve sahiplik kayıtları ise tam ada bakar. Aynı köklü iki resim
    varsa biri test karesi ya da başkasının karesi iken öteki "sahipsiz havuz karesi" görünür ve aynı etiket dosyasını
    açar (2026-11-25).
    kesin=True: önbellekte eş görünmüyorsa klasöre doğrudan bakılır. Liste önbelleği 3 sn bayat kalabilir; eş dosya
    klasöre dışarıdan kopyalandığında o sürede koruma delinmesin diye erişim denetimleri bunu kullanır."""
    kok = etiket_koku(name)
    if kok in etiketi_ortak_kokler():
        return True
    if not kesin:
        return False
    try:
        es = sum(1 for e in os.scandir(st.CFG.get("images"))
                 if os.path.splitext(e.name)[1].lower() in O.IMG_EXTS and etiket_koku(e.name) == kok)
    except (OSError, TypeError):
        return False
    return es > 1


def _diskte_tam_adla_var(images, name):
    """Önbellekteki liste bayat olabilir (yeni yüklenen kare 3 sn listede görünmez): klasöre doğrudan bakılır."""
    try:
        return any(e.name == name for e in os.scandir(images))
    except OSError:
        return False
