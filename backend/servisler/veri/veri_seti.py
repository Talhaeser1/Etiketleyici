"""Veri setinin yüklenmesi: klasör düzeninin algılanması, görüntü kontrolü, CFG'nin kurulması ve izleyicinin başlatılması.
Refactor Adım 4'te app.py'den taşındı."""
import os
import threading
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import KUYRUK_SURUM, VERI_UZANTILAR
from backend.depolama.siniflar import read_classes
from backend.depolama.veri_klasoru import _veri_modu_bul
from backend.servisler.aktif_ogrenme import davranis as D
from backend.servisler.aktif_ogrenme.kuyruk import kuyruk_kur, roller_guncelle
from backend.servisler.aktif_ogrenme.test_seti import sayimlar, test_seti_kur
from backend.servisler.ayarlar import ayarlar_oku, durum_yaz
from backend.servisler.egitim.tur import gecersiz_olcumleri_isaretle, izleyici, tur_sonucunu_isle
from backend.servisler.ekip import etiketci as E
from backend.servisler.veri.duzen import proje_calisma, veri_klasoru_coz
from backend.servisler.veri.ice_aktar import xml_iceri_aktar
from backend.utils import ortak as O


def _veri_goruntuleri_kontrol(klasor):
    """Klasörde en az bir görüntü var mı? Yoksa kısa hata fırlatır (PAKET 1 kuralı)."""
    bulundu = next((f for f in Path(klasor).rglob("*")
                    if f.is_file() and f.suffix.lower() in VERI_UZANTILAR), None)
    if bulundu is None:
        raise ValueError(f"Klasörde görüntü bulunamadı: {klasor}")


def _veri_yolu_algila(secilen):
    # Tek klasör düzeni (servisler/veri/duzen.py): kök seçildiyse veri klasörü <kök>/<kök>_veri'dir
    p = veri_klasoru_coz(Path(secilen).resolve())
    if not p.is_dir():
        raise ValueError(f"Klasör bulunamadı: {p}")
    if (p / "images").is_dir():
        images = p / "images"
        labels = p / "labels" if (p / "labels").is_dir() else images
        kok = p
    elif p.name.lower() in ("images", "image", "img", "imgs", "gorseller"):
        images = p
        labels = p.parent / "labels" if (p.parent / "labels").is_dir() else p
        kok = p.parent
    else:
        images = p
        labels = p
        kok = p
    classes = None
    for cand in (labels / "classes.txt", kok / "classes.txt", images.parent / "classes.txt", p / "classes.txt"):
        if cand.exists():
            classes = cand
            break
    calisma = proje_calisma(p)   # yeni düzende her zaman <kök>/<kök>_calisma (yoksa oluşturulur)
    for cand in () if calisma else (kok / (kok.name + "_calisma"), labels.parent / (labels.name + "_calisma"), p.parent / (p.name + "_calisma")):
        if cand.is_dir():
            calisma = cand
            break
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    img_files = [f for f in images.rglob("*") if f.is_file() and f.suffix.lower() in exts]
    if not img_files:
        raise ValueError("Seçilen klasörde görüntü bulunamadı")
    return images, labels, classes, calisma


def veri_seti_yukle(images, labels=None, classes=None, calisma=None, device=None, kullanici=None, *, mesgul):
    """Veri klasörünü yükler; izleyici iş parçacığını (bir kez) başlatır.
    mesgul: ekran kartı meşgul mü diye soran fonksiyon; izleyicinin otomatik eğitimi kullanır (app.py'deki gpu_mesgul)."""
    if labels is None and classes is None and calisma is None:
        images, labels, classes, calisma = _veri_yolu_algila(images)
    else:
        images = Path(images).resolve()
        labels = Path(labels).resolve() if labels else images
        labels.mkdir(parents=True, exist_ok=True)
    if not images.is_dir():
        raise ValueError(f"Klasör bulunamadı: {images}")
    labels.mkdir(parents=True, exist_ok=True)
    # Yeni düzende çalışma klasörü kökün içindedir; eski düzende etiket klasörünün yanında (geriye uyumlu)
    cal = Path(calisma).resolve() if calisma else (proje_calisma(labels) or labels.parent / (labels.name + "_calisma"))
    cal.mkdir(parents=True, exist_ok=True)
    st.CFG.update(images=images, labels=labels, calisma=cal,
               classes=Path(classes).resolve() if classes else (labels / "classes.txt"),
               kullanici=(kullanici or os.environ.get("USERNAME") or os.environ.get("USER") or "varsayilan").strip(),
               davranis=D.Gunluk(cal / "davranis.jsonl"),
               etiketci=E.Depo(cal / "etiketci.json", cal / "tutarlilik"),
               port=st.CFG.get("port", 5000), configured=True)
    st.CFG["veri_modu"] = _veri_modu_bul(images, labels)

    if device is not None:
        kayitli = O.json_oku(cal / "ayarlar.json", {}) or {}
        kayitli["cihaz"] = device
        O.json_yaz(cal / "ayarlar.json", kayitli)

    st.DURUM.clear()
    st.DURUM.update(O.json_oku(cal / "durum.json", {}) or {})
    st.DURUM.pop("doldurulan", None)
    st.DURUM.setdefault("turlar", [])
    st.DURUM.setdefault("sonraki_tur", len(st.DURUM["turlar"]) + 1)
    if gecersiz_olcumleri_isaretle():   # v5.13: v5.12'de parçalı ölçülen tam kare model turları
        print("[Bilgi] Yanlış (parçalı) ölçülmüş tam kare model turları 'geçersiz ölçüm' olarak işaretlendi.")
        durum_yaz()
    if "test" not in st.DURUM:
        test_seti_kur(ayarlar_oku())
    roller_guncelle()
    xml_iceri_aktar()
    if st.DURUM.get("tahmin") and st.DURUM.get("kuyruk_surum") != KUYRUK_SURUM:
        kuyruk_kur(ayarlar_oku())
        print("[Bilgi] Öneri sırası yeni öncelik puanıyla yeniden kuruldu.")
    for f in (cal / "iptal.bayrak", cal / "is_durumu.json"):
        f.unlink(missing_ok=True)
    yarim = st.DURUM.get("aktif_is")
    if yarim:
        s = O.json_oku(cal / "turlar" / f"tur_{yarim['tur']:03d}" / "sonuc.json")
        tur_sonucunu_isle(yarim["tur"], s or {"durum": "iptal", "mesaj": "Uygulama kapandığı için tur yarıda kaldı."})
    durum_yaz()

    if not st.IZLEYICI_BASLATILDI["v"]:
        threading.Thread(target=izleyici, args=(mesgul,), daemon=True).start()
        st.IZLEYICI_BASLATILDI["v"] = True

    s = sayimlar()
    print(f"Görüntüler : {images}  ({s['toplam']} kare)")
    print(f"Etiketler  : {labels}")
    print(f"Sınıflar   : {st.CFG['classes']}  -> {read_classes()}")
    print(f"Çalışma    : {cal}")
    print(f"Test seti  : {s['test']} kare ({s['test_etiketli']} etiketli), tampon {s['tampon']} kare")
    return {"images": str(images), "labels": str(labels), "classes": str(st.CFG['classes']), "calisma": str(cal), "toplam": s['toplam']}
