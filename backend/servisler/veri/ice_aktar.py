"""Dışarıdan gelen etiketlerin içe alınması: Pascal VOC XML dönüştürme ve etiket klasörü taraması.
Refactor Adım 4'te app.py'den taşındı."""
import os
import re
import time
from pathlib import Path

from backend.cekirdek import durum as st
from backend.depolama.etiketler import etiket_degisti, etiketli_kume
from backend.depolama.goruntuler import goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.ayarlar import durum_yaz
from backend.utils import ortak as O


def xml_iceri_aktar():
    """Klasörde .xml etiketi olup .txt karşılığı olmayan her resim için YOLO .txt yazar (.xml olduğu gibi kalır).
    Sınıf adları classes.txt ile eşlenir ('Taşıt' = 'tasit', 'person' = 'insan' gibi); bilinmeyen ad yeni sınıf olur.
    Çok sayıda etiket birden gelince otomatik eğitim, kullanıcı kontrol edene kadar bekletilir."""
    try:
        xmller = {}
        for e in os.scandir(st.CFG["labels"]):
            ad = e.name.lower()
            if (ad.endswith(".xml") or ad.endswith(".json")) and e.is_file():
                xmller.setdefault(e.name.rsplit(".", 1)[0], e.path)
    except OSError:
        return 0
    if not xmller:
        return 0
    kume = etiketli_kume()
    adlar = {Path(a).stem: a for a in goruntu_adlari()}
    bekleyen = O.dogal_sirala(k for k in xmller if k in adlar and k not in kume and k not in st._XML_HATALI)
    if not bekleyen:
        return 0
    siniflar = read_classes()
    anahtar = {O.sinif_anahtar(c): i for i, c in enumerate(siniflar)}
    yeni_sinif, sayi, kutu = [], 0, 0
    for k in bekleyen:
        try:
            W, H, nesneler = (O.labelme_oku(xmller[k]) if xmller[k].lower().endswith(".json") else O.voc_oku(xmller[k]))
            if W <= 0 or H <= 0:
                W, H = O.goruntu_boyutu(st.CFG["images"] / adlar[k])
        except Exception as e:  # noqa: BLE001
            st._XML_HATALI.add(k)
            print(f"[XML] Okunamadı, atlandı: {Path(xmller[k]).name} ({e})")
            continue
        satirlar = []
        for ad, x1, y1, x2, y2 in nesneler:
            i = O.sinif_bul(ad, anahtar)
            if i is None:  # bilinmeyen sınıf adı: listeye ekle
                siniflar.append(ad)
                i = anahtar[O.sinif_anahtar(ad)] = len(siniflar) - 1
                yeni_sinif.append(ad)
            x1, y1, x2, y2 = max(0.0, x1), max(0.0, y1), min(float(W), x2), min(float(H), y2)
            if x2 - x1 < 1 or y2 - y1 < 1:
                continue
            satirlar.append(f"{i} {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}")
        O.metin_yaz(st.CFG["labels"] / f"{k}.txt", "\n".join(satirlar) + ("\n" if satirlar else ""))
        etiket_degisti()
        sayi += 1
        kutu += len(satirlar)
    if yeni_sinif:
        st.CFG["classes"].write_text("\n".join(siniflar) + "\n", encoding="utf-8")
    if sayi:
        st.DURUM["xml_aktarim"] = {"sayi": sayi, "kutu": kutu, "yeni_siniflar": yeni_sinif, "zaman": time.time()}
        if sayi >= 5:
            st.DURUM["oto_beklet"] = "ice_aktarma"
        durum_yaz()
        print(f"[XML] {sayi} karenin etiketi .xml/.json dosyalarından içe aktarıldı ({kutu} kutu). Sınıflar: {siniflar}"
              + (f"  (yeni eklenen: {yeni_sinif})" if yeni_sinif else ""))
    return sayi


def etikete_benziyor(yol, uzanti):
    """Dosyanın içi gerçekten etiket mi (not dosyalarını uyarıya katmamak için)?"""
    try:
        with open(yol, encoding="utf-8", errors="ignore") as f:
            bas = f.read(4096)
    except OSError:
        return False
    if uzanti == "xml":
        return "<annotation" in bas
    if uzanti == "json":
        return '"shapes"' in bas
    satir = next((l for l in bas.splitlines() if l.strip()), "")
    return bool(re.fullmatch(r"\s*\d+(\s+-?[\d.eE+-]+){4}\s*", satir)) or satir == ""


def etiket_taramasi():
    """Okunmayan etiketleri bulur: hiçbir resimle eşleşmeyen .txt/.xml/.json dosyaları ve yan klasörlerdeki etiketler."""
    if time.time() - st._TARAMA["zaman"] < 10 and st._TARAMA["sonuc"] is not None:
        return st._TARAMA["sonuc"]
    kokler = {Path(a).stem for a in goruntu_adlari()}
    kume = etiketli_kume()
    eslesmeyen = []
    try:
        for e in os.scandir(st.CFG["labels"]):
            u = e.name.rsplit(".", 1)
            if len(u) == 2 and u[1].lower() in ("txt", "xml", "json") and e.name != "classes.txt" \
                    and u[0] not in kokler and e.is_file() and etikete_benziyor(e.path, u[1].lower()):
                eslesmeyen.append(e.name)
    except OSError:
        pass
    dis = []
    im = st.CFG["images"]
    for aday in {im.parent / (im.name + "_labels"), im.parent / "labels", im / "labels", im.parent / "Annotations"}:
        if aday.is_dir() and aday.resolve() != st.CFG["labels"].resolve():
            try:
                n = sum(1 for e in os.scandir(aday) if e.name.rsplit(".", 1)[0] in kokler
                        and e.name.rsplit(".", 1)[0] not in kume and e.name.lower().endswith((".txt", ".xml", ".json")))
            except OSError:
                n = 0
            if n:
                dis.append({"klasor": str(aday), "sayi": n})
    st._TARAMA.update(zaman=time.time(), sonuc={"eslesmeyen": len(eslesmeyen), "ornek": O.dogal_sirala(eslesmeyen)[:3],
                                            "dis": dis})
    return st._TARAMA["sonuc"]
