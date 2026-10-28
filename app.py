"""
Etiketleyici - sürüm 4.5: model destekli etiketleme + aktif öğrenme

Akış:
  1) Dondurulmuş test seti (son %10 kare) elle etiketlenir. Eğitime hiç girmez, sadece ölçüm içindir.
  2) Tohum kareler (seyrek seçilmiş ~100 kare) elle etiketlenir.
  3) Eşik dolunca model arka planda eğitilir (ayrı süreç; arayüz donmaz).
  4) Model etiketsiz karelere ön etiket koyar; en kararsız kareler önce gösterilir. Kullanıcı düzeltir.
  5) Her "tur büyüklüğü" kadar yeni karede model yeniden eğitilir; test setinde mAP ölçülür, eğri çizilir.
  6) Durma kuralı: art arda N turda mAP artışı eşikten küçükse otomatik eğitim durur.

Çalıştırma:
    python app.py --images "C:/veri/images"
Etiketler (.txt) varsayılan olarak resimlerle AYNI klasörde durur (kare_1.jpg + kare_1.txt).
Tarayıcı: http://127.0.0.1:5000
"""
import argparse
import csv
import io
import json
import shutil
import math
import os
import random
import re
import subprocess
import sys
import threading
import statistics
import time
import zlib
import traceback
from pathlib import Path

import numpy as np

from flask import Flask, Response, abort, g, jsonify, redirect, request, send_file, send_from_directory

import davranis as D
import etiketci as E
import kalibrasyon as K
import oncelik as P
import ortak as O
import tunel as TN
import takip_onizleme as TP
import model_kutuphane as MK
import egitim_gecmisi as EGECMISI
import video_araclari as VA
import video_etiket as VET

BASE = Path(__file__).resolve().parent
# Arayüz dosyaları frontend/ klasöründe; tarayıcının gördüğü adresler değişmesin diye URL yolu /static kalır.
app = Flask(__name__, static_folder=str(BASE / "frontend"), static_url_path="/static")
# Veri kümesi seçilmeden açılış desteklenir. veri_seti_yukle() gerçek
# yollarla bu güvenli başlangıç değerlerinin üstüne yazar.
CFG = {"images": None, "labels": None, "classes": None, "etiketci": None,
       "calisma": BASE / "calisma", "configured": False, "theme": "default"}
KILIT = threading.RLock()
DURUM = {}
ROL = {"test": set(), "tampon": set()}
IS = {"proc": None, "tur": None, "log": None, "baslangic": 0.0, "iptal_zamani": None}
ANALIZ = {"proc": None, "tur": None, "log": None, "baslangic": 0.0, "hata": None}   # Kılavuz için test tahmini işi
VIDEO = {"proc": None, "id": None, "log": None, "baslangic": 0.0}                   # video testi işi (v4.3)
VE = {"proc": None, "id": None, "log": None, "baslangic": 0.0, "okunan": 0, "tasinan": 0}   # videoyu etiketle işi (v4.4)


def gpu_mesgul():
    """Ekran kartını kullanan bir iş var mı? Eğitim, analiz, video testi ve videoyu etiketle aynı anda çalışmaz.
    Döner: işin adı ya da None."""
    if globals().get("WEB_ISLER") and WEB_ISLER.active():
        return "eğitim pipeline"
    if IS["proc"] is not None:
        return "eğitim"
    if ANALIZ["proc"] is not None:
        return "Kılavuz analizi"
    if VIDEO["proc"] is not None:
        return "video testi"
    if VE["proc"] is not None:
        return "videoyu etiketle"
    return None
_ETK = {"zaman": 0.0, "kume": frozenset(), "surum": 0}   # etiket dosyası önbelleği (v3.6: donma düzeltmesi)
_MEO = {"anahtar": None, "sonuc": []}                    # model_etiketlenebilir önbelleği
_EMEK = {"anahtar": None, "sonuc": None}                  # emek özeti önbelleği
KUYRUK_SURUM = 2   # öncelik hesabının sürümü; eskiyle kurulmuş kuyruk açılışta yeniden kurulur
_SINIF = {"surum": -1, "sayim": {}}                        # etiketli kutuların sınıf histogramı (Faz 2)
_GOSTERIM = {"anahtar": None, "sonuc": {}}                 # kare başına yıldız ve sebep önbelleği
_ANALIZ_ONB = {}                                           # /api/analiz sonuç önbelleği
_ONB = {"zaman": 0.0, "adlar": []}
MIN_ETIKETLI = 10

MODELLER = ["yolo11n.pt", "yolo11s.pt", "yolo11m.pt", "yolov8n.pt", "yolov8s.pt", "yolov8m.pt"]
# ad: (tür, varsayılan, [min, max] ya da seçenekler)
AYAR_TANIM = {
    "oto_egitim": ("bool", True),
    "ilk_egitim_esigi": ("int", 100, 10, 1000000),
    "tur_buyuklugu": ("int", 50, 5, 1000000),
    "model": ("secim", "yolo11n.pt", None),
    "ilk_epoch": ("int", 100, 1, 3000),
    "tur_epoch": ("int", 30, 1, 3000),
    "patience": ("int", 10, 0, 3000),
    "batch": ("int", -1, -1, 512),
    "parca": ("secim", 640, [320, 480, 512, 640, 800, 960, 1024, 1280]),
    "ortusme": ("float", 0.2, 0.0, 0.5),
    "bos_parca_orani": ("float", 0.15, 0.0, 1.0),
    "dogrulama_orani": ("float", round(10 / 90, 4), 0.05, 0.5),   # 80/10/10 bölümünden türetilir
    "dikey_cevirme": ("float", 0.5, 0.0, 1.0),
    # Windows'ta her veri yükleyici işçisi PyTorch'u ayrıca yükler: sanal bellek hatası (WinError 1455) ve
    # yerel çökmelerin en sık sebebi. Bu yüzden Windows'ta varsayılan 0 (v4.2).
    "workers": ("int", 0 if os.name == "nt" else 4, 0, 32),
    "cihaz": ("str", ""),
    "conf_on_etiket": ("float", 0.25, 0.01, 0.99),
    "conf_aday": ("float", 0.05, 0.001, 0.99),
    "secim": ("secim", "aktif", ["aktif", "rastgele"]),
    "agirlik_u": ("float", 0.7, 0.0, 1.0),
    "agirlik_t": ("float", 0.3, 0.0, 1.0),
    "titreme": ("bool", True),
    "denetim_orani": ("float", 0.05, 0.0, 0.5),
    "plato_tur": ("int", 3, 1, 100),
    "plato_esik": ("float", 0.01, 0.0, 0.5),
    "test_orani": ("float", 0.10, 0.0, 0.5),
    "test_tampon": ("int", 10, 0, 1000000),
    "oneri_nms": ("float", 0.5, 0.3, 0.95),
    "grup_filtre": ("bool", True),
    "pq_yuksek": ("float", 0.80, 0.5, 0.99),
    "pq_dusuk": ("float", 0.55, 0.1, 0.95),
    "pq_kutu_esigi": ("float", 0.35, 0.0, 0.95),
    "oto_kabul": ("bool", False),
    "guvenli_mod": ("bool", False),
    # Veri bölümü hedefi (etiketli karelerin yüzdesi): eğitim / doğrulama / test. Varsayılan 80/10/10.
    "bolum_egitim": ("int", 80, 40, 95),
    "bolum_dogrulama": ("int", 10, 5, 40),
    "bolum_test": ("int", 10, 5, 40),
    "kalibrasyon": ("secim", "otomatik", ["otomatik", "sicaklik", "platt", "izotonik", "kapali"]),
    "kalibrasyon_kare": ("int", 80, 5, 1000),
}
AYAR_ADI = {
    "oto_egitim": "Otomatik eğitim", "ilk_egitim_esigi": "İlk eğitim eşiği", "tur_buyuklugu": "Tur büyüklüğü",
    "model": "Model", "ilk_epoch": "İlk eğitim epoch", "tur_epoch": "Tur epoch", "patience": "Erken durdurma sabrı",
    "batch": "Batch", "parca": "Parça boyutu", "ortusme": "Örtüşme", "bos_parca_orani": "Boş parça oranı",
    "dogrulama_orani": "Doğrulama oranı", "dikey_cevirme": "Dikey çevirme", "workers": "Workers", "cihaz": "Cihaz",
    "conf_on_etiket": "Ön etiket güven eşiği", "conf_aday": "Aday güven eşiği", "secim": "Seçim yöntemi",
    "agirlik_u": "Kararsızlık ağırlığı", "agirlik_t": "Titreme ağırlığı", "titreme": "Titreme",
    "denetim_orani": "Denetim oranı", "plato_tur": "Durma kuralı tur sayısı", "plato_esik": "Durma kuralı eşiği",
    "test_orani": "Test oranı", "test_tampon": "Test tamponu",
    "oneri_nms": "Kopya kutu sınırı (NMS)", "grup_filtre": "Grup kutusu filtresi",
    "pq_yuksek": "AI çok emin sınırı", "pq_dusuk": "AI emin değil sınırı",
    "pq_kutu_esigi": "Zayıf kutu eleme eşiği", "oto_kabul": "Çok eminleri otomatik kabul et",
    "guvenli_mod": "Güvenli mod", "bolum_egitim": "Eğitim payı (%)", "bolum_dogrulama": "Doğrulama payı (%)",
    "bolum_test": "Test payı (%)",
    "kalibrasyon": "Güven kalibrasyonu", "kalibrasyon_kare": "Kalibrasyon için doğrulama karesi",
}


# ================================================================ yardımcılar
def calisma(*p):
    # Web arayüzü veri kümesi seçilmeden de açılabilir. Bu durumda çalışma
    # yolu uygulama klasörü altındaki varsayılan konumdur.
    return Path(CFG.get("calisma") or BASE / "calisma").joinpath(*p)


def cfg_get(anahtar, varsayilan=None):
    """CFG sözlüğüne güvenli erişim: eksik anahtar veya None durumunda varsayilan döner."""
    try:
        deger = CFG.get(anahtar, varsayilan)
    except Exception:  # noqa: BLE001
        deger = varsayilan
    return varsayilan if deger is None else deger


def goruntu_adlari():
    simdi = time.time()
    if simdi - _ONB["zaman"] > 3:
        try:
            images = Path(CFG.get("images") or BASE / "images")
            adlar = [e.name for e in os.scandir(images)
                     if os.path.splitext(e.name)[1].lower() in O.IMG_EXTS and e.is_file()]
        except OSError:
            adlar = []
        _ONB["adlar"] = O.dogal_sirala(adlar)
        _ONB["zaman"] = simdi
    return _ONB["adlar"]


def find_image(name):
    images = CFG.get("images")
    if not images:
        abort(404)
    images = Path(images)
    p = images / name
    if p.parent != images or p.suffix.lower() not in O.IMG_EXTS or not p.exists():
        abort(404)
    return p


def label_path(img_path):
    labels = Path(CFG.get("labels") or BASE / "labels")
    return labels / (Path(img_path).stem + ".txt")


def read_classes():
    f = CFG.get("classes")
    if not f:
        # Veri kümesi henüz seçilmedi; geçici varsayılanlar dosya oluşturmaz.
        return ["insan", "tasit"]
    f = Path(f)
    if not f.exists():
        f.write_text("insan\ntasit\n", encoding="utf-8")
    return [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def etiketli_kume():
    """Etiket dosyası olan karelerin kök adları (uzantısız).

    v3.6: Sonuç 2 saniye önbellekte tutulur. v3.5'te /api/durum her 2 saniyede bu klasörü yüzlerce kez baştan
    tarıyordu (bir liste kurarken her resim için bir kez) ve bu sırada kilidi tuttuğu için kaydetme ve kare
    geçişi bekliyordu. Program kendisi etiket yazınca etiket_degisti() önbelleği hemen geçersiz kılar; klasöre
    dışarıdan eklenen dosyalar en geç 2 saniyede görülür. Dönen küme değiştirilemez (frozenset)."""
    simdi = time.time()
    if simdi - _ETK["zaman"] > 2.0:
        labels = CFG.get("labels")
        if not labels:
            _ETK.update(zaman=simdi, kume=frozenset())
            return _ETK["kume"]
        try:
            kume = frozenset(e.name[:-4] for e in os.scandir(labels)
                             if e.name.endswith(".txt") and e.name != "classes.txt" and e.is_file())
        except OSError:
            kume = frozenset()
        if kume != _ETK["kume"]:
            _ETK["surum"] += 1
        _ETK.update(zaman=simdi, kume=kume)
    return _ETK["kume"]


def etiket_degisti():
    """Program bir etiket dosyası yazdı ya da sildi: sonraki etiketli_kume() klasörü yeniden tarasın."""
    _ETK["zaman"] = 0.0


def sinif_sayim(zorla=False):
    """Etiketli (ve kullanıcı onaylı) karelerdeki kutuların sınıf histogramı: {"0": 1200, "1": 95}.
    Sınıf dengesi bileşeni bunu kullanır. Etiket listesi değişmedikçe yeniden sayılmaz; değişince
    yalnızca eklenen dosyalar okunur, bütün klasör baştan taranmaz."""
    kume = etiketli_kume() - model_etiket_kokleri()
    if not zorla and _SINIF["surum"] == _ETK["surum"] and _SINIF.get("kume") is not None:
        return _SINIF["sayim"]
    eski = _SINIF.get("kume")
    sayim = dict(_SINIF["sayim"]) if eski is not None else {}
    if eski is None:
        eski, sayim = frozenset(), {}
    for kok in kume - eski:
        for c, *_ in O.etiket_oku(CFG["labels"] / (kok + ".txt")):
            sayim[str(int(c))] = sayim.get(str(int(c)), 0) + 1
    if eski - kume:  # dosya silinmiş ya da M etiketi onaylanmış: güvenli yol, baştan say (nadir)
        sayim = {}
        for kok in kume:
            for c, *_ in O.etiket_oku(CFG["labels"] / (kok + ".txt")):
                sayim[str(int(c))] = sayim.get(str(int(c)), 0) + 1
    for i in range(len(read_classes())):
        sayim.setdefault(str(i), 0)
    _SINIF.update(surum=_ETK["surum"], sayim=sayim, kume=kume)
    return sayim


def oncelik_agirlik():
    agirlik, acik = P.agirlik_oku(calisma("oncelik.json"))
    return P.eski_ayarla_uyumlu(agirlik, ayarlar_oku(), acik)


def oncelik_baglam():
    """Bileşenlerin kare dışından ihtiyaç duyduğu bilgi (sınıf histogramı, sınıf listesi)."""
    return {"siniflar": read_classes(), "sinif_sayim": sinif_sayim()}


def model_etiket_kokleri():
    """Modelin toplu etiketlediği ama kullanıcının henüz kontrol etmediği kareler (kök adlar)."""
    return {Path(a).stem for a in DURUM.get("model_etiket", [])}


def rol(ad):
    if ad in ROL["test"]:
        return "test"
    if ad in ROL["tampon"]:
        return "tampon"
    return "havuz"


def model_secenekleri():
    # weights/ hazır ağırlıkların yeri; kökteki .pt dosyaları da eskisi gibi listelenir
    dosyalar = [*BASE.glob("*.pt"), *O.AGIRLIK_KLASORU.glob("*.pt")]
    yerel = sorted({p.name for p in dosyalar if not p.name.lower().startswith(("sam", "mobile_sam"))})
    return MODELLER + [m for m in yerel if m not in MODELLER]


# ================================================================ ayarlar ve durum
def dinamik_varsayilan():
    """Elle değiştirilmeyen eşikler güncel resim sayısına göre hesaplanır (klasöre sonradan resim eklenebilir)."""
    n = len(goruntu_adlari())
    return {"ilk_egitim_esigi": 100 if n >= 500 else max(MIN_ETIKETLI, round(n * 0.1)),
            "tur_buyuklugu": max(5, round(n * 0.05))}


def ayarlar_oku():
    ayar = {k: v[1] for k, v in AYAR_TANIM.items()}
    ayar.update(dinamik_varsayilan())
    kayitli = O.json_oku(calisma("ayarlar.json"), {}) or {}
    ayar.update({k: v for k, v in kayitli.items() if k in AYAR_TANIM})
    return ayar


def ayar_dogrula(yeni):
    ayar = ayarlar_oku()
    hatalar = []
    for k, v in (yeni or {}).items():
        if k not in AYAR_TANIM:
            continue
        tanim, ad = AYAR_TANIM[k], AYAR_ADI.get(k, k)
        tur = tanim[0]
        try:
            if tur == "bool":
                v = v if isinstance(v, bool) else str(v).strip().lower() in ("1", "true", "evet", "on", "açık", "acik")
            elif tur == "int":
                v = int(float(v))
                if not tanim[2] <= v <= tanim[3]:
                    hatalar.append(f"{ad} {tanim[2]} ile {tanim[3]} arasında olmalı.")
                    continue
            elif tur == "float":
                v = float(v)
                if v != v or not tanim[2] <= v <= tanim[3]:
                    hatalar.append(f"{ad} {tanim[2]} ile {tanim[3]} arasında olmalı.")
                    continue
            elif tur == "str":
                v = str(v).strip()[:40]
            elif tur == "secim":
                secenek = tanim[2] if tanim[2] is not None else model_secenekleri()
                if isinstance(secenek[0], int):
                    v = int(float(v))
                if v not in secenek:
                    hatalar.append(f"{ad} için geçersiz seçim.")
                    continue
        except (TypeError, ValueError):
            hatalar.append(f"{ad} sayı olmalı.")
            continue
        ayar[k] = v
    if ayar["batch"] == 0:
        hatalar.append("Batch 0 olamaz (-1 = otomatik).")
    if ayar["conf_aday"] > ayar["conf_on_etiket"]:
        hatalar.append("Aday güven eşiği, ön etiket güven eşiğinden büyük olamaz.")
    if ayar["pq_dusuk"] >= ayar["pq_yuksek"]:
        hatalar.append("'AI emin değil' sınırı, 'AI çok emin' sınırından küçük olmalı.")
    return ayar, hatalar


def durum_yaz():
    O.json_yaz(calisma("durum.json"), DURUM)


def roller_guncelle():
    ROL["test"] = set(DURUM.get("test", []))
    ROL["tampon"] = set(DURUM.get("tampon", []))


def _bloklu(havuz, sayi, blok=4):
    """Havuzu 'blok' eşit parçaya böler; her parçanın ortasından art arda kareler alır."""
    blok = max(1, min(blok, sayi))
    adet = [sayi // blok + (1 if i < sayi % blok else 0) for i in range(blok)]
    secilen, n = [], len(havuz)
    for i, k in enumerate(adet):
        bas, son = i * n // blok, (i + 1) * n // blok
        orta = max(bas, (bas + son - k) // 2)
        secilen += havuz[orta:orta + k]
    return list(dict.fromkeys(secilen))


def test_seti_hesapla(ayar, sayi=None, kaynak=None, yerlesim=None, tampon=None):
    """Test seti = zamansal olarak ayrık bir blok.
    En az 200 etiketli kare varsa: ETİKETLİ karelerin son %10'u (ek etiketleme gerekmez).
    Yoksa: tüm karelerin son %10'u (bunları elle etiketlemek gerekir).
    Her test karesinin önündeki ve arkasındaki 'tampon' kadar kare hiç kullanılmaz (ardışık kareler neredeyse
    aynı olduğu için test karelerine çok benzeyen kareler eğitime girmesin)."""
    adlar = goruntu_adlari()
    secim = DURUM.get("test_secim") or {}
    sayi = secim.get("sayi") if sayi is None else sayi
    kaynak = secim.get("kaynak") if kaynak is None else kaynak
    yerlesim = secim.get("yerlesim", "son") if yerlesim is None else yerlesim
    tampon = secim.get("tampon", ayar["test_tampon"]) if tampon is None else tampon
    if kaynak == "son":  # eski sürümlerle uyum: "son kareler" = tüm kareler + sondan
        kaynak = "tum"
    n, oran, tmp = len(adlar), ayar["test_orani"], int(tampon)
    kume = etiketli_kume() - model_etiket_kokleri()
    etiketli = [a for a in adlar if Path(a).stem in kume]
    if kaynak not in ("etiketli", "tum"):
        kaynak = "etiketli" if len(etiketli) >= 200 else "tum"
    havuz = etiketli if kaynak == "etiketli" else adlar
    # v4.4: "Videoyu etiketle" ile gelen kareler test setine girmez. Eğitimle aynı videodan test ölçmek mAP'yi şişirir.
    vset = set(DURUM.get("video_kareleri", []))
    if vset:
        havuz = [a for a in havuz if a not in vset]
    if sayi is None:
        sayi = max(1, int(round(len(havuz) * oran))) if oran > 0 else 0
    sayi = max(0, min(int(sayi), len(havuz)))
    if n == 0 or sayi == 0:
        return [], []
    if yerlesim == "bas":
        test = havuz[:sayi]
    elif yerlesim == "bloklu":
        test = _bloklu(havuz, sayi)
    else:
        test = havuz[-sayi:]
    konum = {a: i for i, a in enumerate(adlar)}
    tset = set(test)
    yakin = set()
    for a in test:  # her test karesinin ±tmp komşusu tampon (test karesine çok benzeyen kareler eğitime girmesin)
        i = konum[a]
        yakin.update(range(max(0, i - tmp), min(n, i + tmp + 1)))
    tampon = [adlar[j] for j in sorted(yakin) if adlar[j] not in tset]
    return test, tampon


def test_seti_kur(ayar):
    DURUM["test"], DURUM["tampon"] = test_seti_hesapla(ayar)
    DURUM["test_surum"] = int(DURUM.get("test_surum", 0)) + 1  # arayüz listeyi yenilesin diye
    roller_guncelle()


def test_onayli():
    return bool(DURUM.get("test_onay")) or bool(basarili_turlar())


def basarili_turlar():
    return [t for t in DURUM.get("turlar", []) if t.get("durum") == "tamam"]


def sayimlar(ayar=None):
    ayar = ayar or ayarlar_oku()
    kume = etiketli_kume()
    mk = model_etiket_kokleri()
    s = {"toplam": 0, "havuz": 0, "havuz_etiketli": 0, "test": 0, "test_etiketli": 0, "tampon": 0,
         "tampon_etiketli": 0, "model_etiketli": len(mk & kume)}
    kume = kume - mk
    for ad in goruntu_adlari():
        r = rol(ad)
        et = Path(ad).stem in kume
        s["toplam"] += 1
        if r == "havuz":
            s["havuz"] += 1
            s["havuz_etiketli"] += et
        elif r == "test":
            s["test"] += 1
            s["test_etiketli"] += et
        else:
            s["tampon"] += 1
            s["tampon_etiketli"] += et
    s["ilk_model_var"] = bool(DURUM.get("son_basarili"))
    if not s["ilk_model_var"]:
        s["sonraki_kalan"] = max(0, ayar["ilk_egitim_esigi"] - s["havuz_etiketli"])
    else:
        s["sonraki_kalan"] = max(0, ayar["tur_buyuklugu"] - (s["havuz_etiketli"] - DURUM.get("son_baslangic_etiketli", 0)))
    s["test_eksik"] = s["test"] > 0 and s["test_etiketli"] < s["test"]
    s["etiketli_toplam"] = s["havuz_etiketli"] + s["test_etiketli"] + s["tampon_etiketli"] + s["model_etiketli"]
    s["etiketsiz"] = s["toplam"] - s["etiketli_toplam"]
    t = DURUM.get("tahmin")
    s["model_etiketlenebilir"] = len(model_etiketlenebilir()) if t else 0
    s["test_surum"] = DURUM.get("test_surum", 0)
    return s


# ================================================================ kuyruk (öneri sırası)
def tohum_listesi(ayar):
    """İlk model yokken etiketlenecek kareler: havuzdan eşit aralıklarla (örn. her 9-10 karede bir)."""
    havuz = [a for a in goruntu_adlari() if rol(a) == "havuz"]
    k = min(len(havuz), int(ayar["ilk_egitim_esigi"]))
    if k <= 0:
        return []
    if k == 1:
        return [havuz[0]]
    return [havuz[i] for i in sorted({int(round(i * (len(havuz) - 1) / (k - 1))) for i in range(k)})]


def kuyruk_kur(ayar):
    """Son tahminlerden öneri sırası. Aktif seçimde sıra, oncelik.py'deki bileşenlerin ağırlıklı toplamına
    göredir; rastgele seçimde karışık sıra. Denetim kareleri ilk 'tur büyüklüğü' kadar karenin arasına serpiştirilir."""
    t = DURUM.get("tahmin")
    if not t:
        DURUM["kuyruk"], DURUM["kuyruk_skor"] = [], {}
        return
    kareler = (O.json_oku(Path(t["dizin"]) / "ozet.json", {}) or {}).get("kareler", {})
    adlar = [a for a in O.dogal_sirala(kareler) if rol(a) == "havuz"]
    if ayar["secim"] == "aktif":
        agirlik, baglam = oncelik_agirlik(), oncelik_baglam()
        skor = {a: round(P.hesapla(kareler[a], baglam, agirlik)["oncelik"], 4) for a in adlar}
        sira = sorted(adlar, key=lambda a: -skor[a])
    else:
        skor = {}
        sira = adlar[:]
        random.Random(t["tur"]).shuffle(sira)
    den = [a for a in DURUM.get("denetim", []) if a in kareler]
    dset = set(den)
    sira = [a for a in sira if a not in dset]
    b = int(ayar["tur_buyuklugu"])
    for i, a in enumerate(den):
        sira.insert(min(len(sira), int(round((i + 1) * b / (len(den) + 1))) + i), a)
    DURUM["kuyruk"], DURUM["kuyruk_skor"] = sira, skor
    DURUM["kuyruk_surum"] = KUYRUK_SURUM


# ================================================================ eğitim işi
def dogrulama_ayir(etiketli, oran):
    """Etiketli havuz kareleri -> (doğrulama, eğitim). Kare adından sabit seçilir: aynı kare her turda aynı
    kümede kalır (doğrulama kareleri hiçbir zaman eğitime sızmaz). Veri bölümü paneli de aynı kuralı kullanır."""
    dogrulama = [a for a in etiketli if O.kume_payi(a) < oran]
    if len(dogrulama) < 2:
        dogrulama = sorted(etiketli, key=O.kume_payi)[:2]
    dset = set(dogrulama)
    return dogrulama, [a for a in etiketli if a not in dset]


def sinif_say_liste(adlar):
    """Karelerdeki kutuların sınıf başına sayısı: {"0": 120, "1": 35}."""
    say = {}
    for a in adlar:
        for c, *_ in O.etiket_oku(label_path(a)):
            say[str(int(c))] = say.get(str(int(c)), 0) + 1
    return say


def egitim_baslangici(ayar, siniflar):
    """Seçili model ve sınıf sırasıyla uyumlu son eğitilmiş ağırlığı bul."""
    def uyumlu(model, names):
        if isinstance(names, dict):
            try:
                names = [names[k] for k in sorted(names, key=lambda k: int(k))]
            except (ValueError, TypeError):
                return False
        return (str(model) == str(ayar['model']) and isinstance(names, list)
                and [str(n).lower() for n in names] == [str(n).lower() for n in siniflar])

    for r in reversed(egitim_kayitlari()):
        cfg = r.get('ayarlar') or {}
        if r['durum'] != 'tamam' or not r.get('model_mevcut') or not Path(r.get('model_yolu') or '').is_file():
            continue
        names = cfg.get('siniflar')
        job = EGECMISI.oku(Path(r['kok']) / 'is.json')
        names = names or job.get('siniflar')
        if not uyumlu(cfg.get('model') or r.get('model'), names):
            continue
        return {'agirlik': r['model_yolu'], 'egitilmis': True, 'kaynak': r['id'],
                'tam_kare': bool(job.get('tam_kare', r['kaynak'] != 'aktif')),
                'imgsz': int(job.get('tam_imgsz') or cfg.get('imgsz') or cfg.get('parca') or ayar['parca']),
                'genislik': int(job.get('tam_genislik') or 0)}
    sb = DURUM.get('son_basarili') or {}
    if uyumlu(sb.get('model'), sb.get('siniflar')) and Path(sb.get('agirlik') or '').is_file():
        return {'agirlik': sb['agirlik'], 'egitilmis': True, 'kaynak': 'Önceki aktif öğrenme turu',
                'tam_kare': False, 'imgsz': ayar['parca'], 'genislik': 0}
    return {'agirlik': ayar['model'], 'egitilmis': False, 'kaynak': 'Başlangıç modeli',
            'neden': 'Seçili model ve sınıf sırasıyla uyumlu, dosyası mevcut bir tamamlanmış eğitim bulunamadı.'}


def tur_baslat(manuel, dis=None):
    """Yeni bir eğitim turu başlatır. (başarılı mı, mesaj) döner.
    dis: dışarıdan eklenen model (v4.5) {"agirlik", "ad", "tam_kare", "imgsz"}: eğitim yapılmaz, model ölçülür,
    kalibre edilir ve etiketsiz kareleri tahmin eder."""
    if IS["proc"] is not None:
        return False, "Zaten bir eğitim sürüyor."
    if ANALIZ["proc"] is not None:
        return False, "Kılavuz için test tahmini sürüyor; bir dakika içinde biter, sonra tekrar dene."
    if VIDEO["proc"] is not None:
        return False, "Video testi sürüyor (ekran kartı onda). Bitmesini bekle ya da Video testi sayfasından iptal et."
    if VE["proc"] is not None:
        return False, "Videoyu etiketle işi sürüyor (ekran kartı onda). Bitmesini bekle ya da o sayfadan iptal et."
    if not test_onayli():
        return False, "Önce test setini onayla (Model sekmesi > Test setini seç)."
    ayar = ayarlar_oku()
    siniflar = read_classes()
    adlar = goruntu_adlari()
    kume = etiketli_kume() - model_etiket_kokleri()   # kontrol edilmemiş model etiketleri eğitime girmez
    havuz = [a for a in adlar if rol(a) == "havuz"]
    etiketli = [a for a in havuz if Path(a).stem in kume]
    if len(etiketli) < MIN_ETIKETLI and not dis:
        return False, f"Eğitim için en az {MIN_ETIKETLI} etiketli kare gerekli (şu an {len(etiketli)})."
    kutu = sum(len(O.etiket_oku(CFG["labels"] / (Path(a).stem + ".txt"))) for a in etiketli)
    if kutu == 0 and not dis:
        return False, "Etiketli karelerde hiç kutu yok."

    dogrulama, egitim = dogrulama_ayir(etiketli, ayar["dogrulama_orani"])
    test = [a for a in DURUM.get("test", []) if Path(a).stem in kume]
    tahmin = [a for a in havuz if Path(a).stem not in kume]

    baslangic = egitim_baslangici(ayar, siniflar)
    sicak = baslangic['egitilmis']
    agirlik = O.yerel_model(baslangic['agirlik'])   # düz "yolo11n.pt" -> weights/ altındaki dosya (varsa)
    epochs = ayar["tur_epoch"] if sicak else ayar["ilk_epoch"]

    tur = int(DURUM.get("sonraki_tur", 1))
    DURUM["sonraki_tur"] = tur + 1
    tdir = calisma("turlar", f"tur_{tur:03d}")
    tdir.mkdir(parents=True, exist_ok=True)
    if dis:
        # Model dosyası turun içine kopyalanır (egitim_dis/weights/best.pt): model listeleri onu da bulur; asıl dosya
        # silinse ya da taşınsa da tur çalışmaya devam eder.
        hedef = tdir / "egitim_dis" / "weights" / "best.pt"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dis["agirlik"], hedef)
        agirlik, epochs, sicak = str(hedef), 0, False
    for f in (calisma("iptal.bayrak"), calisma("is_durumu.json")):
        f.unlink(missing_ok=True)
    job = {
        "tur": tur, "cikti": str(tdir), "durum_dosyasi": str(calisma("is_durumu.json")),
        "iptal_dosyasi": str(calisma("iptal.bayrak")), "images": str(CFG["images"]), "labels": str(CFG["labels"]),
        "siniflar": siniflar, "ayarlar": ayar,
        "parca_kok": str(calisma("parcalar", f"{ayar['parca']}_{ayar['ortusme']:.2f}")),
        "egitim": egitim, "dogrulama": dogrulama, "test": test, "tahmin": tahmin,
        "tum_sira": adlar, "etiketli_havuz": etiketli, "baslangic_agirlik": agirlik, "epochs": epochs,
        "sicak": sicak, "baslangic_kaynagi": baslangic['kaynak'],
        # Faz 3: öğretmen = bir önceki turun tahminleri (dosyadan okunur, yeniden çıkarım yapılmaz)
        "onceki_tahmin": str(Path(DURUM["tahmin"]["dizin"]) / "kareler") if DURUM.get("tahmin") else None,
    }
    if dis:
        job.update(dis_model=True, tam_kare=bool(dis.get("tam_kare", True)), tam_imgsz=int(dis.get("imgsz", 640)),
                   tam_genislik=int(dis.get("genislik") or 0))
    O.json_yaz(tdir / "is.json", job)
    log = open(tdir / "log.txt", "w", encoding="utf-8")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        proc = subprocess.Popen([sys.executable, "-u", str(BASE / "egitim.py"), "--is", str(tdir / "is.json")],
                                cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
    except OSError as e:
        log.close()
        return False, f"Eğitim süreci başlatılamadı: {e}"
    IS.update(proc=proc, tur=tur, log=log, baslangic=time.time(), iptal_zamani=None, guvenli=bool(ayar["guvenli_mod"]))
    mset = set(DURUM.get("model_etiket", []))
    veri = {   # Tur raporu: bu tur hangi veriyle eğitildi (sonraki turla karşılaştırmak için)
        "egitim": {"kare": len(egitim), "nesne": sinif_say_liste(egitim)},
        "dogrulama": {"kare": len(dogrulama), "nesne": sinif_say_liste(dogrulama)},
        "test": {"kare": len(test), "nesne": sinif_say_liste(test),
                 "imza": format(zlib.crc32("|".join(sorted(test)).encode("utf-8")), "08x")},
        "model_bekleyen": sum(1 for a in adlar if a in mset and Path(a).stem in etiketli_kume()),
        "etiketsiz": len([a for a in tahmin if a not in mset]), "tampon": len(DURUM.get("tampon", [])),
        "toplam": len(adlar), "hedef": [ayar["bolum_egitim"], ayar["bolum_dogrulama"], ayar["bolum_test"]],
        "guvenli": bool(ayar["guvenli_mod"]),
    }
    DURUM.setdefault("turlar", []).append({
        "veri": veri,
        "tur": tur, "durum": "calisiyor", "baslangic": time.time(), "etiketli": len(etiketli),
        "egitim_kare": len(egitim), "dogrulama_kare": len(dogrulama), "test_kare": len(test), "kutu": kutu,
        "epochs": epochs, "model": f"dış: {dis['ad']}" if dis else ayar["model"], "sicak": sicak, "secim": ayar["secim"],
        "baslangic_agirlik": agirlik, "baslangic_kaynagi": baslangic['kaynak'],
        "parca": ayar["parca"], "tetik": "dış model" if dis else ("elle" if manuel else "otomatik"),
        **({"dis": {"ad": dis["ad"], "tam_kare": bool(dis.get("tam_kare", True)), "imgsz": int(dis.get("imgsz", 640)),
                    "genislik": int(dis.get("genislik") or 0)}} if dis else {}),
    })
    DURUM["son_baslangic_etiketli"] = len(etiketli)
    DURUM["aktif_is"] = {"tur": tur}
    if manuel:
        DURUM["oto_beklet"] = None
    durum_yaz()
    print(f"[Eğitim] Tur {tur} başladı ({'sıcak başlangıç' if sicak else agirlik}, {epochs} epoch, "
          f"{len(egitim)} eğitim + {len(dogrulama)} doğrulama karesi).")
    return True, f"Tur {tur} başladı."


def tur_sonucunu_isle(tur, sonuc):
    ayar = ayarlar_oku()
    kayit = next((t for t in DURUM.get("turlar", []) if t["tur"] == tur), None)
    if kayit is None:
        kayit = {"tur": tur}
        DURUM.setdefault("turlar", []).append(kayit)
    m = sonuc.get("metrik") or {}
    kayit.update({
        "durum": sonuc.get("durum", "hata"), "bitis": time.time(), "mesaj": sonuc.get("mesaj"),
        "sure_sn": sonuc.get("sure_sn"), "epoch_yapilan": sonuc.get("epoch_yapilan"), "cihaz": sonuc.get("cihaz"),
        "batch": sonuc.get("batch"), "val_map50": sonuc.get("val_map50"),
        "map50": m.get("map50"), "map5095": m.get("map5095"), "p": m.get("p"), "r": m.get("r"),
        "sinif": m.get("sinif"), "olculen_test": m.get("test_kare"), "temiz": m.get("temiz"), "surum": "4.2",
        "kalibrasyon": m.get("kalibrasyon"), "rapor": m.get("rapor"), "tahmin_kare": sonuc.get("tahmin_kare"),
        "seviye": sonuc.get("seviye_sayim"), "log_son": sonuc.get("log_son"),
    })
    tdir = calisma("turlar", f"tur_{tur:03d}")
    if kayit["durum"] == "tamam":
        DURUM["son_basarili"] = {"tur": tur, "agirlik": sonuc["agirlik"], "model": kayit.get("model"),
                                 "siniflar": read_classes(), "parca": kayit.get("parca")}
        DURUM["tahmin"] = {"tur": tur, "dizin": str(tdir / "tahmin")}
        kareler = (O.json_oku(tdir / "tahmin" / "ozet.json", {}) or {}).get("kareler", {})
        k = math.ceil(ayar["denetim_orani"] * ayar["tur_buyuklugu"]) if ayar["denetim_orani"] > 0 else 0
        aday = O.dogal_sirala(kareler)
        DURUM["denetim"] = random.Random(tur).sample(aday, min(k, len(aday)))
        kuyruk_kur(ayar)
        DURUM["son_hata"] = None
        yenilenen = m_etiketlerini_yenile()  # kontrol bekleyen M kareler yeni modelin önerileriyle güncellenir
        if yenilenen:
            print(f"[Eğitim] {yenilenen} M etiketi yeni modelle güncellendi.")
        # Yer kazanmak için önceki tamamlanmış turların last.pt dosyalarını sil (best.pt kalır).
        for f in calisma("turlar").glob("tur_*/egitim*/weights/last.pt"):
            if not str(f).startswith(str(tdir)):
                f.unlink(missing_ok=True)
        # Durma kuralı
        olcum = [t["map50"] for t in basarili_turlar() if t.get("map50") is not None and not t.get("eski_test")]
        n = int(ayar["plato_tur"])
        if len(olcum) > n and all(olcum[-i] - olcum[-i - 1] < ayar["plato_esik"] for i in range(1, n + 1)):
            DURUM["oto_beklet"] = "plato"
        print(f"[Eğitim] Tur {tur} bitti. mAP50={kayit['map50']}")
    else:
        DURUM["oto_beklet"] = "iptal" if kayit["durum"] == "iptal" else "hata"
        son = []
        try:
            son = (tdir / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        except OSError:
            pass
        DURUM["son_hata"] = {"tur": tur, "mesaj": kayit.get("mesaj"), "log": son} if kayit["durum"] == "hata" else None
        print(f"[Eğitim] Tur {tur}: {kayit['durum']} - {kayit.get('mesaj')}")
    DURUM["aktif_is"] = None
    durum_yaz()


COKME_KODLARI = {0xC0000005: "erişim ihlali", 0xC0000409: "yığın bozulması", 0xC00000FD: "yığın taşması",
                 0xC0000374: "bellek yığını bozulması", 0xC000001D: "geçersiz işlemci komutu",
                 -11: "bellek erişim hatası (SIGSEGV)", -6: "işlem durduruldu (SIGABRT)"}   # son ikisi Linux/Mac


def log_son_satirlar(tur, n=15):
    try:
        return calisma("turlar", f"tur_{tur:03d}", "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except OSError:
        return []


def ayar_yaz_tek(k, v):
    kayitli = O.json_oku(calisma("ayarlar.json"), {}) or {}
    kayitli[k] = v
    O.json_yaz(calisma("ayarlar.json"), kayitli)


def is_kontrol():
    p = IS["proc"]
    if p is None:
        return
    if p.poll() is None:
        if IS["iptal_zamani"] and time.time() - IS["iptal_zamani"] > 30:
            p.kill()  # nazik iptal 30 sn içinde olmadıysa zorla kapat
        return
    tur = IS["tur"]
    try:
        IS["log"].close()
    except Exception:  # noqa: BLE001
        pass
    guvenliydi = IS.get("guvenli")
    IS.update(proc=None, tur=None, log=None, iptal_zamani=None, guvenli=False)
    sonuc = O.json_oku(calisma("turlar", f"tur_{tur:03d}", "sonuc.json"))
    kod = p.returncode or 0
    kod = kod if kod < 0 else kod & 0xFFFFFFFF     # Linux/Mac: negatif = sinyal (ör. -11 SIGSEGV)
    cokme = kod in COKME_KODLARI
    if not sonuc:
        son = log_son_satirlar(tur, 15)
        if cokme:
            kod_metni = f"0x{kod:08X}" if kod >= 0 else f"sinyal {-kod}"
            mesaj = (f"Eğitim süreci çöktü: {COKME_KODLARI[kod]} ({kod_metni}). Bu genellikle programdaki "
                     "bir hatadan değil; ekran kartı sürücüsü, bellek ya da veri yükleyici işçilerinden kaynaklanır.")
        else:
            mesaj = f"Eğitim süreci beklenmedik şekilde kapandı (kod {p.returncode}). Ayrıntı için turun log.txt dosyasına bak."
        sonuc = {"durum": "hata", "mesaj": mesaj, "log_son": son}
    tur_sonucunu_isle(tur, sonuc)
    if cokme and not guvenliydi:
        # Bir kez, güvenli modda (workers 0, küçük batch, AMP kapalı) kendiliğinden yeniden dene. Güvenli mod açık
        # kalır; sonraki turlar da öyle çalışır. Kullanıcı Ayarlar'dan kapatabilir.
        ayar_yaz_tek("guvenli_mod", True)
        DURUM["oto_beklet"] = None
        ok, msg = tur_baslat(manuel=False)
        DURUM["guvenli_not"] = (f"Tur {tur} çöktü. Güvenli mod açıldı ve eğitim kendiliğinden yeniden başlatıldı."
                                if ok else f"Tur {tur} çöktü; güvenli modda yeniden başlatılamadı: {msg}")
        print("[Eğitim] " + DURUM["guvenli_not"])
        durum_yaz()


def oto_tetik():
    if gpu_mesgul() or DURUM.get("oto_beklet"):
        return
    ayar = ayarlar_oku()
    if not ayar["oto_egitim"]:
        return
    s = sayimlar(ayar)
    if not test_onayli() or s["test_eksik"] or s["havuz_etiketli"] < MIN_ETIKETLI:
        return
    if s["sonraki_kalan"] == 0:
        ok, mesaj = tur_baslat(manuel=False)
        if not ok:
            DURUM["oto_beklet"] = "hata"
            DURUM["son_hata"] = {"tur": None, "mesaj": mesaj, "log": []}
            durum_yaz()


_XML_HATALI = set()


def xml_iceri_aktar():
    """Klasörde .xml etiketi olup .txt karşılığı olmayan her resim için YOLO .txt yazar (.xml olduğu gibi kalır).
    Sınıf adları classes.txt ile eşlenir ('Taşıt' = 'tasit', 'person' = 'insan' gibi); bilinmeyen ad yeni sınıf olur.
    Çok sayıda etiket birden gelince otomatik eğitim, kullanıcı kontrol edene kadar bekletilir."""
    try:
        xmller = {}
        for e in os.scandir(CFG["labels"]):
            ad = e.name.lower()
            if (ad.endswith(".xml") or ad.endswith(".json")) and e.is_file():
                xmller.setdefault(e.name.rsplit(".", 1)[0], e.path)
    except OSError:
        return 0
    if not xmller:
        return 0
    kume = etiketli_kume()
    adlar = {Path(a).stem: a for a in goruntu_adlari()}
    bekleyen = O.dogal_sirala(k for k in xmller if k in adlar and k not in kume and k not in _XML_HATALI)
    if not bekleyen:
        return 0
    siniflar = read_classes()
    anahtar = {O.sinif_anahtar(c): i for i, c in enumerate(siniflar)}
    yeni_sinif, sayi, kutu = [], 0, 0
    for k in bekleyen:
        try:
            W, H, nesneler = (O.labelme_oku(xmller[k]) if xmller[k].lower().endswith(".json") else O.voc_oku(xmller[k]))
            if W <= 0 or H <= 0:
                W, H = O.goruntu_boyutu(CFG["images"] / adlar[k])
        except Exception as e:  # noqa: BLE001
            _XML_HATALI.add(k)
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
        O.metin_yaz(CFG["labels"] / f"{k}.txt", "\n".join(satirlar) + ("\n" if satirlar else ""))
        etiket_degisti()
        sayi += 1
        kutu += len(satirlar)
    if yeni_sinif:
        CFG["classes"].write_text("\n".join(siniflar) + "\n", encoding="utf-8")
    if sayi:
        DURUM["xml_aktarim"] = {"sayi": sayi, "kutu": kutu, "yeni_siniflar": yeni_sinif, "zaman": time.time()}
        if sayi >= 5:
            DURUM["oto_beklet"] = "ice_aktarma"
        durum_yaz()
        print(f"[XML] {sayi} karenin etiketi .xml/.json dosyalarından içe aktarıldı ({kutu} kutu). Sınıflar: {siniflar}"
              + (f"  (yeni eklenen: {yeni_sinif})" if yeni_sinif else ""))
    return sayi


def test_seti_kontrol():
    """İlk başarılı turdan önce, test setindeki hiçbir kare henüz etiketlenmemişse test setini güncel resim
    listesine göre yeniden seçer (örn. klasöre sonradan 1.000 fotoğraf eklendiyse)."""
    if basarili_turlar() or DURUM.get("test_onay"):
        return  # kullanıcı onayladı ya da ölçüm başladı: test seti sabit
    ayar = ayarlar_oku()
    mevcut = DURUM.get("test", [])
    kume = etiketli_kume()
    if any(Path(a).stem in kume for a in mevcut):
        return  # test setinde etiketli kare var (elle etiketlenmiş ya da etiketlilerden seçilmiş): sabit kalsın
    yeni, _ = test_seti_hesapla(ayar)
    if yeni == mevcut:
        return
    test_seti_kur(ayar)
    durum_yaz()
    print(f"[Bilgi] Resim sayısı değişti, test seti yeniden seçildi ({len(DURUM['test'])} kare).")


def izleyici():
    while True:
        try:
            with KILIT:
                xml_iceri_aktar()
                test_seti_kontrol()
                is_kontrol()
                analiz_kontrol()
                video_kontrol()
                video_etiket_kontrol()
                oto_tetik()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(2)


# ================================================================ sayfalar
# ================================================================ etiketçi modu: yetki kapısı (v4.0)
# Etiketçinin kullanabileceği uçlar. Geri kalan her şey (eğitim, ayarlar, test seti, dışa aktarma, Kılavuz)
# yalnızca yöneticiye açıktır; arayüz düğmeleri gizlemek yetmez, sunucu da reddeder.
ETIKETCI_UCLARI = {"index", "static", "info", "image", "get_labels", "save_labels", "kuyruk", "durum",
                   "etiketci_ben", "etiketci_birak", "etiketci_zip", "acikla", "kirpinti"}
CEREZ = "etiketci"
CEREZ_OMRU = 30 * 24 * 3600


def kimlik_coz():
    """İsteği kimin yaptığı: {"rol": "yonetici"} / {"rol": "etiketci", "anahtar", "ad"} / None (erişim yok).
    Geçerli bir etiketçi anahtarı yerelde de etiketçi görünümü açar (yönetici linki deneyebilsin diye)."""
    depo = CFG.get("etiketci")
    anahtar = request.args.get("anahtar") or request.cookies.get(CEREZ)
    if depo and anahtar:
        e = depo.bul(anahtar)
        if e:
            return {"rol": "etiketci", "anahtar": anahtar, "ad": e["ad"]}
    if E.yerel_mi(request):
        return {"rol": "yonetici", "anahtar": E.YONETICI, "ad": "Yönetici"}
    return None


ERISIM_YOK_SAYFASI = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Erişim yok</title><body style="font:16px/1.6 system-ui,sans-serif;max-width:34rem;margin:15vh auto;padding:0 20px;color:#1C232A">
<h1 style="font-size:20px">Bu sayfaya erişimin yok</h1>
<p>Etiketleyici'ye girmek için sana gönderilen kişisel linki kullan. Link çalışmıyorsa erişimin kapatılmış olabilir ya da
yönetici programı yeniden başlatmış olabilir (o zaman adres değişir); kendisinden yeni linki iste.</p></body></html>"""


@app.before_request
def yetki_kapisi():
    # Yönetici (localhost) kaynaklı state-changing isteklerde CSRF/DNS-rebinding azaltımı
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and E.yerel_mi(request):
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if origin and "127.0.0.1" not in origin and "localhost" not in origin:
            return jsonify(error="Geçersiz kaynak (CSRF koruması)."), 403
    k = kimlik_coz()
    if k is None:
        if request.path.startswith("/api/"):
            return jsonify(error="Erişim yok. Kişisel linkini kullan."), 403
        return Response(ERISIM_YOK_SAYFASI, status=403, mimetype="text/html")
    g.kim = k
    if k["rol"] == "etiketci" and CFG.get("etiketci"):
        CFG["etiketci"].gorundu(k["anahtar"])
        if request.endpoint not in ETIKETCI_UCLARI:
            return jsonify(error="Bu işlem yalnızca yöneticiye açık."), 403
    return None


def etiketci_mi():
    return getattr(g, "kim", {}).get("rol") == "etiketci"


@app.get("/")
def index():
    anahtar = request.args.get("anahtar")
    if anahtar and etiketci_mi():
        # Anahtarı adres çubuğundan kaldır, çereze taşı (ekran paylaşımında görünmesin)
        yanit = redirect("/")
        yanit.set_cookie(CEREZ, anahtar, max_age=CEREZ_OMRU, httponly=True, samesite="Lax", secure=E.https_mi(request))
        return yanit
    yol = Path(app.static_folder) / "index.html"
    try:
        icerik = yol.read_text(encoding="utf-8")
    except OSError:
        return send_from_directory(app.static_folder, "index.html")
    tema = CFG.get("theme", "default")
    if tema not in {"default", "glass", "neo", "cyber", "material"}:
        tema = "default"
    enjekte = ('<script>window.__TEMA__=' + json.dumps(tema) +
               ';document.documentElement.setAttribute("data-theme",' + json.dumps(tema) + ');</script>')
    icerik = icerik.replace("</head>", enjekte + "</head>", 1)
    yanit = Response(icerik, mimetype="text/html; charset=utf-8")
    yanit.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    yanit.headers["Pragma"] = "no-cache"
    yanit.headers["Expires"] = "0"
    return yanit


@app.get("/api/info")
def info():
    """Kare listesi. Etiketçiye yalnızca onun etiketleyebileceği kareler gönderilir: test ve tampon kareleri,
    başkasında açık olan kareler ve başkasının etiketlediği kareler listede hiç yer almaz. Tutarlılık için
    ikinci kişiyi bekleyen kareler ona 'etiketsiz' görünür (kör etiketleme)."""
    k = getattr(g, "kim", {"rol": "yonetici", "ad": "", "anahtar": None})
    if not CFG.get("configured") or not CFG.get("etiketci"):
        return jsonify(configured=False, classes=read_classes(), images=[],
                       kim={"rol": k["rol"], "ad": k["ad"]}, bekle=None, theme=CFG.get("theme", "default"))
    depo = CFG["etiketci"]
    with KILIT:
        kume = etiketli_kume()
        mset = set(DURUM.get("model_etiket", []))
        test_hazir = test_onayli()
        baskasinda = depo.baskasinda(k["anahtar"]) if k["rol"] == "etiketci" else set()
        imgs = []
        for ad in goruntu_adlari():
            lab = Path(ad).stem in kume
            bekleyen = depo.veri["inceleme"].get(ad)
            r = rol(ad)
            sahip = depo.sahip(ad) if lab else None
            kayit = {"name": ad, "labeled": lab, "count": 0, "rol": r, "model": ad in mset}
            if k["rol"] == "etiketci":
                if r != "havuz" or ad in baskasinda or not test_hazir:
                    continue
                if bekleyen:
                    if bekleyen["kim"] != k["anahtar"]:
                        continue
                    kayit.update(labeled=True, model=False, inceleme=True)
                if lab and ad not in mset and sahip != k["anahtar"]:
                    if depo.ikinci_bekliyor(ad, k["anahtar"]):
                        kayit.update(labeled=False, ikili=True)   # kör ikinci etiket: asıl kutular gösterilmez
                    elif depo.ikinci_kim(ad) == k["anahtar"]:
                        kayit.update(labeled=True, ikili=True)    # ikinci etiketi bu kişi vermiş
                    else:
                        continue
            if kayit["labeled"] and not kayit.get("ikili"):
                try:
                    kayit["count"] = sum(1 for l in label_path(ad).read_text(encoding="utf-8").splitlines() if l.strip())
                except OSError:
                    pass
            if sahip and sahip != E.YONETICI:
                kayit["z"] = depo.ad(sahip)       # ziyaretçinin (etiketçinin) etiketlediği kare: "Z" rozeti
            imgs.append(kayit)
    bekle = k["rol"] == "etiketci" and not test_hazir
    return jsonify(classes=read_classes(), renkler=sinif_renkleri(), images=imgs, kim={"rol": k["rol"], "ad": k["ad"]},
                   bekle="Yönetici henüz test setini onaylamadı. Biraz sonra sayfayı yenile." if bekle else None,
                   theme=CFG.get("theme", "default"))


@app.get("/api/image/<path:name>")
def image(name):
    p = find_image(name)
    if request.args.get("orijinal") == "1":
        return send_file(p, max_age=3600)
    # Herkese 640px önizleme (q80 JPEG, disk önbellekli, ETag'lı): tünelden bağlanan ziyaretçi 4K ham
    # dosya yerine ~60 KB indirir. Kutular YOLO biçiminde (0-1 arası) tutulduğu için kayıtlı etiketler
    # çözünürlükten etkilenmez; piksel uzayındaki model önerileri istemcide gw/gh ile ölçeklenir.
    yol, etag = onizleme(p)
    if etag is None:
        return send_file(p, max_age=3600)
    if request.headers.get("If-None-Match") == f'"{etag}"':
        return "", 304
    yanit = send_file(yol, max_age=86400, mimetype="image/jpeg")
    yanit.headers["ETag"] = f'"{etag}"'
    return yanit


ONIZLEME_KALITE = 80
ONIZLEME_KENAR = 640        # uzun kenar en çok bu kadar piksel


def onizleme(p):
    """Küçültülmüş q80 JPEG önizleme üretir; bir kez üretilir, sonra diskten okunur.
    (yol, etag) döner; önizleme üretilemezse (dosya, None). Önbellek anahtarı dosya adı + tam yolun
    özetidir: farklı klasörlerdeki aynı adlı kareler birbirinin önizlemesini ezmez."""
    kaynak = Path(p)
    yol = calisma("onizleme", O.guvenli_ad(str(kaynak.resolve()), f"{ONIZLEME_KENAR}q{ONIZLEME_KALITE}") + ".jpg")
    try:
        if yol.exists() and yol.stat().st_mtime >= kaynak.stat().st_mtime:
            return yol, yol.stat().st_mtime_ns
    except OSError:
        pass
    import cv2

    img = O.goruntu_oku(kaynak)
    if img is None:
        return kaynak, None
    h, w = img.shape[:2]
    if max(w, h) > ONIZLEME_KENAR:
        r = ONIZLEME_KENAR / max(w, h)
        img = cv2.resize(img, (max(1, round(w * r)), max(1, round(h * r))), interpolation=cv2.INTER_AREA)
    ok, veri = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, ONIZLEME_KALITE])
    if not ok:
        return kaynak, None
    yol.parent.mkdir(exist_ok=True)
    gecici = yol.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    gecici.write_bytes(veri.tobytes())
    gecici.replace(yol)
    return yol, yol.stat().st_mtime_ns


def etiketci_kare_kontrol(name, k, kaydediyor=False):
    """Etiketçi bu kareyi açabilir / kaydedebilir mi? Sorun yoksa (None, ikili_mi), varsa (yanıt, None)."""
    depo = CFG["etiketci"]
    with KILIT:
        r = rol(name)
        mset = set(DURUM.get("model_etiket", []))
        test_hazir = test_onayli()
    if not test_hazir:
        return (jsonify(error="Yönetici henüz test setini onaylamadı."), 409), None
    if r != "havuz":
        return (jsonify(error="Test ve tampon kareleri yalnızca yönetici tarafından etiketlenir."), 403), None
    lab = label_path(find_image(name)).exists()
    bekleyen = depo.veri["inceleme"].get(name)
    if bekleyen and bekleyen["kim"] != k["anahtar"]:
        return (jsonify(error="Bu kare başka bir arkadaşın inceleme sırasında."), 409), None
    sahip = depo.sahip(name) if lab else None
    ikili = lab and name not in mset and sahip not in (None, k["anahtar"]) and (
        depo.ikinci_bekliyor(name, k["anahtar"]) or (depo.ikinci(name) or {}).get("kim") == k["anahtar"])
    if lab and name not in mset and sahip not in (None, k["anahtar"]) and not ikili:
        return (jsonify(error=f"Bu kareyi {depo.ad(sahip)} etiketledi."), 403), None
    ok, kimde = depo.rezerve(name, k["anahtar"])
    if not ok:
        return (jsonify(error=f"Bu kareyi şu an {depo.ad(kimde)} etiketliyor.", baskasinda=True), 409), None
    return None, ikili


@app.get("/api/labels/<path:name>")
def get_labels(name):
    p = find_image(name)
    lp = label_path(p)
    k = g.kim
    depo = CFG["etiketci"]
    ikili = False
    if k["rol"] == "etiketci":
        hata, ikili = etiketci_kare_kontrol(name, k)
        if hata:
            return hata
    boxes = []
    bekleyen = depo.veri["inceleme"].get(name) if k["rol"] == "etiketci" else None
    okunacak = depo.inceleme_yolu(name) if bekleyen and bekleyen["kim"] == k["anahtar"] else lp
    if okunacak.exists() and not ikili:
        for c, cx, cy, w, h in O.etiket_oku(okunacak):
            boxes.append({"cls": c, "cx": cx, "cy": cy, "w": w, "h": h})
    if ikili:
        ikinci = depo.ikinci(name)
        if ikinci and ikinci.get("kim") == k["anahtar"]:
            boxes = ikinci.get("kutular", [])
    with KILIT:
        r = rol(name)
        denetim = name in set(DURUM.get("denetim", []))
        t = DURUM.get("tahmin")
        ayar = ayarlar_oku()
    oneri, aday, tahmin_var, veri = [], [], False, None
    if t and r == "havuz" and not denetim and not ikili and not bekleyen:
        veri = O.json_oku(Path(t["dizin"]) / "kareler" / (p.stem + ".json"))
        if veri:
            nc = len(read_classes())
            kutular = [k for k in oneri_kutulari(veri, ayar) if 0 <= k[4] < nc]
            tahmin_var = True
            aday = kutular
            if not lp.exists():
                oneri = [k for k in kutular if k[5] >= ayar["conf_on_etiket"]]
    model = name in set(DURUM.get("model_etiket", []))
    if model and veri and boxes:
        guven_ekle(boxes, aday, veri["w"], veri["h"])
    sahip = depo.sahip(name) if lp.exists() else None
    ek = {"sahip": depo.ad(sahip) if sahip and sahip != E.YONETICI else None}
    if k["rol"] == "yonetici":
        r_ = depo.kimde(name)
        ek["acik"] = {"ad": depo.ad(r_[0]), "kalan_sn": r_[1]} if r_ and r_[0] != E.YONETICI else None
    labeled = (lp.exists() and not ikili) or bool(bekleyen) or bool(ikili and boxes)
    try:
        gw, gh = O.goruntu_boyutu(p)   # özgün çözünürlük: istemci 640px önizleme görür, öneri kutularını bununla ölçekler
    except Exception:  # noqa: BLE001
        gw = gh = None
    return jsonify(boxes=boxes, labeled=labeled, model=model and not ikili and not bekleyen, rol=r, denetim=denetim,
                   tahmin_var=tahmin_var, tahmin_tur=t["tur"] if t else None, oneri=oneri, aday=aday,
                   ikili=bool(ikili), esik=ayar["conf_on_etiket"], gizli_alt=GIZLI_ALT_ORAN * ayar["conf_on_etiket"],
                   gw=gw, gh=gh, **ek)


def guven_ekle(kutular, tahmin, W, H, iou_esik=0.7):
    """M karesinin etiket dosyasındaki kutulara modelin güvenini ekler ("m" alanı). Etiket dosyası YOLO biçiminde
    olduğu için güven taşımaz; kutu, aynı sınıftan en çok örtüşen tahmin kutusuyla eşleştirilir. Kullanıcı kutuyu
    değiştirdiyse eşleşme bulunmaz ve güven gösterilmez (kutu artık modelin değil, kullanıcınındır)."""
    for b in kutular:
        x1, y1 = (b["cx"] - b["w"] / 2) * W, (b["cy"] - b["h"] / 2) * H
        x2, y2 = (b["cx"] + b["w"] / 2) * W, (b["cy"] + b["h"] / 2) * H
        en_iyi, guven = 0.0, None
        for k in tahmin:
            if int(k[4]) != int(b["cls"]):
                continue
            ix = max(0.0, min(x2, k[2]) - max(x1, k[0]))
            iy = max(0.0, min(y2, k[3]) - max(y1, k[1]))
            kes = ix * iy
            bir = (x2 - x1) * (y2 - y1) + (k[2] - k[0]) * (k[3] - k[1]) - kes
            iou = kes / bir if bir > 0 else 0.0
            if iou > en_iyi:
                en_iyi, guven = iou, k[5]
        if guven is not None and en_iyi >= iou_esik:
            b["m"] = round(float(guven), 3)


@app.post("/api/labels/<path:name>")
def save_labels(name):
    p = find_image(name)
    k = g.kim
    depo = CFG["etiketci"]
    ikili = False
    if k["rol"] == "etiketci":
        hata, ikili = etiketci_kare_kontrol(name, k, kaydediyor=True)
        if hata:
            return hata
    govde = request.get_json(force=True) or {}
    boxes = govde.get("boxes", [])
    emek = govde.get("emek")
    # v5.6: NaN, geçersiz sınıf, kenardan taşan kutu ve tekrarlanan satır artık dosyaya yazılmaz (önceden float(nan)
    # kırpmadan geçip "nan" satırı yazılıyor, eksik alan 500 veriyordu).
    if not isinstance(boxes, list):
        return jsonify(error="boxes bir liste olmalı."), 400
    yazilan, atilan = O.etiket_temizle(boxes, len(read_classes()))
    lines = [f"{b['cls']} {b['cx']:.6f} {b['cy']:.6f} {b['w']:.6f} {b['h']:.6f}" for b in yazilan]
    if atilan:
        print(f"[Uyarı] {name}: {atilan} geçersiz/tekrarlı kutu kaydedilmedi.")
    if ikili:
        # Tutarlılık karesinin ikinci (kör) etiketi: asıl etiketin yerine geçmez, ayrı saklanır ve karşılaştırılır.
        depo.ikinci_yaz(name, k["anahtar"], yazilan)
        depo.birak(k["anahtar"], name)
        return jsonify(ok=True, count=len(lines), atilan=atilan, ikili=True)
    if k["rol"] == "etiketci" and depo.yetki(k["anahtar"]) == "inceleme":
        try:
            import hashlib
            hedef = label_path(p)
            temel = hashlib.sha256(hedef.read_bytes()).hexdigest() if hedef.exists() and name in DURUM.get("model_etiket", []) else None
            depo.inceleme_yaz(name, k["anahtar"], "\n".join(lines) + ("\n" if lines else ""), temel)
        except ValueError as e:
            depo.birak(k["anahtar"], name)
            return jsonify(error=str(e)), 409
        depo.birak(k["anahtar"], name)
        return jsonify(ok=True, count=len(lines), atilan=atilan, inceleme=True)
    # Boş dosya da yazılır: "bu görüntüde nesne yok" anlamına gelir.
    O.metin_yaz(label_path(p), "\n".join(lines) + ("\n" if lines else ""))
    etiket_degisti()
    depo.sahip_yaz(name, k["anahtar"])
    depo.birak(k["anahtar"], name)
    davranis_kaydet(name, govde.get("davranis"), yazilan)
    if isinstance(emek, dict):
        try:
            kayit = {"ad": name, "zaman": round(time.time()), "kutu": len(lines), "kim": k["anahtar"],
                     **{k: emek.get(k) for k in ("sure_sn", "eklenen", "silinen", "duzeltilen", "sinif_degisen",
                                                  "kaynak", "ilk_kutu")}}
            with open(calisma("emek.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        except (OSError, TypeError, ValueError):
            pass
    with KILIT:
        if name in DURUM.get("model_etiket", []):   # kullanıcı kontrol edip kaydetti: artık onun etiketi
            DURUM["model_etiket"] = [a for a in DURUM["model_etiket"] if a != name]
            durum_yaz()
    return jsonify(ok=True, count=len(lines), atilan=atilan)


def davranis_kaydet(ad, istemci, kutular):
    """v3.7: kullanıcı davranışı kaydı (davranis.py). Kayıt yazılamasa bile etiket kaydı başarılı sayılır."""
    if not isinstance(istemci, dict):
        return   # eski istemci (v3.6 sayfası açık kalmış): yalnızca emek.jsonl yazılır
    try:
        kim = getattr(g, "kim", None) or {}
        kullanici = f"Z:{kim['ad']}" if kim.get("rol") == "etiketci" else CFG.get("kullanici")
        CFG["davranis"].ekle(D.kayit_olustur(ad, kullanici, istemci, kutular))
    except (OSError, TypeError, ValueError) as e:
        print(f"[Uyarı] Davranış kaydı yazılamadı ({ad}): {e}")


@app.get("/api/davranis.csv")
def davranis_csv():
    return Response(D.csv_metni(CFG["davranis"].kayitlar()), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=davranis.csv"})


@app.get("/api/davranis_ozet")
def davranis_ozet():
    """Sınıf başına model kutularının akıbeti (onay / düzeltme / sınıf değişimi / silme) ve eklenen yeni kutular.
    Arayüz şimdilik göstermiyor; sonraki fazlardaki öğrenme ve hata ayıklama için."""
    kayitlar = CFG["davranis"].kayitlar()
    return jsonify(kayit=len(kayitlar), kullanici=CFG.get("kullanici"), siniflar=read_classes(),
                   sinif=D.sinif_ozeti(kayitlar), min_ornek=D.MIN_ORNEK)


def emek_kayitlari():
    try:
        return [json.loads(l) for l in calisma("emek.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError):
        return []


def emek_ozeti():
    """Son 50 kayıttan: kare başına süre ve düzeltme sayıları, kaynağa göre (model önerisi / elle).
    v3.6: dosya değişmedikçe yeniden okunmaz (eskiden her 2 saniyede bütün dosya okunuyordu)."""
    try:
        st = calisma("emek.jsonl").stat()
        anahtar = (st.st_mtime_ns, st.st_size)
    except OSError:
        return None
    if anahtar == _EMEK["anahtar"]:
        return _EMEK["sonuc"]
    _EMEK.update(anahtar=anahtar, sonuc=_emek_ozeti_hesapla())
    return _EMEK["sonuc"]


def _emek_ozeti_hesapla():
    kayit = [k for k in emek_kayitlari() if isinstance(k.get("sure_sn"), (int, float))]
    if not kayit:
        return None
    son = kayit[-50:]

    def ozet(ks):
        n = len(ks)
        return {"kare": n, "sure": round(sum(k["sure_sn"] for k in ks) / n, 1),
                "eklenen": round(sum(k.get("eklenen") or 0 for k in ks) / n, 1),
                "silinen": round(sum(k.get("silinen") or 0 for k in ks) / n, 1),
                "duzeltilen": round(sum((k.get("duzeltilen") or 0) + (k.get("sinif_degisen") or 0) for k in ks) / n, 1)}
    return {"toplam": len(kayit), "son": ozet(son),
            "model": ozet(m) if (m := [k for k in son if k.get("kaynak") in ("model", "oneri")]) else None,
            "elle": ozet(e) if (e := [k for k in son if k.get("kaynak") == "elle"]) else None}


@app.get("/api/emek.csv")
def emek_csv():
    alanlar = ["ad", "zaman", "kaynak", "sure_sn", "ilk_kutu", "kutu", "eklenen", "silinen", "duzeltilen", "sinif_degisen"]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(alanlar)
    for k in emek_kayitlari():
        w.writerow([time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(k["zaman"])) if a == "zaman" and k.get("zaman")
                    else (str(k.get(a)).replace(".", ",") if isinstance(k.get(a), float) else ("" if k.get(a) is None else k.get(a)))
                    for a in alanlar])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=emek.csv"})


_TARAMA = {"zaman": 0.0, "sonuc": None}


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
    if time.time() - _TARAMA["zaman"] < 10 and _TARAMA["sonuc"] is not None:
        return _TARAMA["sonuc"]
    kokler = {Path(a).stem for a in goruntu_adlari()}
    kume = etiketli_kume()
    eslesmeyen = []
    try:
        for e in os.scandir(CFG["labels"]):
            u = e.name.rsplit(".", 1)
            if len(u) == 2 and u[1].lower() in ("txt", "xml", "json") and e.name != "classes.txt" \
                    and u[0] not in kokler and e.is_file() and etikete_benziyor(e.path, u[1].lower()):
                eslesmeyen.append(e.name)
    except OSError:
        pass
    dis = []
    im = CFG["images"]
    for aday in {im.parent / (im.name + "_labels"), im.parent / "labels", im / "labels", im.parent / "Annotations"}:
        if aday.is_dir() and aday.resolve() != CFG["labels"].resolve():
            try:
                n = sum(1 for e in os.scandir(aday) if e.name.rsplit(".", 1)[0] in kokler
                        and e.name.rsplit(".", 1)[0] not in kume and e.name.lower().endswith((".txt", ".xml", ".json")))
            except OSError:
                n = 0
            if n:
                dis.append({"klasor": str(aday), "sayi": n})
    _TARAMA.update(zaman=time.time(), sonuc={"eslesmeyen": len(eslesmeyen), "ornek": O.dogal_sirala(eslesmeyen)[:3],
                                            "dis": dis})
    return _TARAMA["sonuc"]


_DETAY = {"anahtar": None, "sonuc": {}}


def ham_olculer(t):
    """Son turun kare başına ham ölçüleri (ozet.json). Dosya tur boyunca değişmez, bir kez okunur."""
    if _DETAY["anahtar"] != t["dizin"]:
        _DETAY.update(anahtar=t["dizin"],
                      sonuc=(O.json_oku(Path(t["dizin"]) / "ozet.json", {}) or {}).get("kareler", {}))
    return _DETAY["sonuc"]


_GIZLI = {"anahtar": None, "sonuc": {}}
GIZLI_ALT_ORAN = 0.5   # "gizli aday" = güveni eşiğin yarısı ile eşik arasında; daha düşükler çoğunlukla gürültüdür


def gizli_adaylar(t, esik):
    """Her kare için ön etiket eşiğinin hemen ALTINDA kalan aday kutular (eşiğin yarısı ile eşik arası), sınıf başına:
    {kare: {"1": [adet, en yüksek güven]}}.
    "Model bu nesneyi gördü ama eşiğin altında kaldığı için göstermedi" demektir. Bir sınıfın bulunma oranı (R)
    düşük ama AP'si iyiyse nesneler genelde buradadır: eşik onları gizliyordur. Tur ve eşik değişmedikçe yeniden
    okunmaz (her kare için tahmin dosyası bir kez okunur)."""
    anahtar = (t["dizin"], float(esik))
    if _GIZLI["anahtar"] == anahtar:
        return _GIZLI["sonuc"]
    kat = Path(t["dizin"]) / "kareler"
    sonuc = {}
    for a in ham_olculer(t):
        veri = O.json_oku(kat / (Path(a).stem + ".json"))
        if not veri:
            continue
        say = {}
        for k in oneri_kutulari(veri, ayarlar_oku()):
            if GIZLI_ALT_ORAN * esik <= k[5] < esik:
                c = str(int(k[4]))
                n, m = say.get(c, (0, 0.0))
                say[c] = (n + 1, max(m, float(k[5])))
        if say:
            sonuc[a] = {c: [n, round(m, 2)] for c, (n, m) in say.items()}
    _GIZLI.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def kuyruk_gosterim(t):
    """Kare başına kullanıcıya gösterilecek hal: yıldız + özet + sebepler (sayı yok, Modül 6) + filtre kodları."""
    kareler = ham_olculer(t)
    agirlik = oncelik_agirlik()
    esik = float(ayarlar_oku()["conf_on_etiket"])
    anahtar = (t["dizin"], _ETK["surum"], tuple(sorted(agirlik.items())), esik)
    if _GOSTERIM["anahtar"] == anahtar:
        return _GOSTERIM["sonuc"]
    baglam = oncelik_baglam()
    gizli = gizli_adaylar(t, esik)
    sonuc = {}
    ham = {}
    for a, k in kareler.items():
        g_ = P.gosterim(k, baglam, agirlik, deger=True)
        ham[a] = (g_.pop("_deger"), g_["kodlar"], g_["oncelik"])
        if a in gizli:
            g_["gizli"] = gizli[a]
        sonuc[a] = g_
    for a, gruplar in P.filtre_uyelikleri(ham).items():   # her filtre: o sorunu en çok taşıyan %20
        sonuc[a]["filtre"] = gruplar
    _GOSTERIM.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


@app.get("/api/kuyruk")
def kuyruk():
    with KILIT:
        ayar = ayarlar_oku()
        t = DURUM.get("tahmin")
        if t and DURUM.get("kuyruk"):
            return jsonify(tur=t["tur"], adlar=DURUM["kuyruk"], denetim=DURUM.get("denetim", []),
                           gosterim=kuyruk_gosterim(t), tohum=False, aktif=ayar["secim"] == "aktif")
        return jsonify(tur=None, adlar=tohum_listesi(ayar), denetim=[], gosterim={}, tohum=True, aktif=True)


@app.get("/api/durum")
def durum():
    if not CFG.get("configured") or not CFG.get("etiketci"):
        try:
            ayar = ayarlar_oku()
        except Exception:  # noqa: BLE001
            ayar = {}
        return jsonify({"etiketci": False, "configured": False, "is": None, "turlar": [], "ayarlar": ayar, "sayac": {}, "seviye": {},
                       "oto_beklet": None, "son_hata": None, "xml_aktarim": None, "tarama": None, "test_onay": False,
                       "test_secim": None, "emek": None, "etiketli_sayi": 0, "test_kaynak": "son", "tahmin_tur": None,
                       "modeller": model_secenekleri(), "model_dosyasi_var": False, "test_kilitli": False,
                       "calisma": str(CFG.get("calisma") or (BASE / "calisma")), "ekip": None, "bolum": None,
                       "guvenli_not": None, "theme": CFG.get("theme", "default")})
    if etiketci_mi():
        # Etiketçiye yalnızca etiketlemek için gerekenler: yeni model geldi mi, test seti hazır mı.
        # Klasör yolları, ayarlar ve eğitim ayrıntıları gönderilmez.
        with KILIT:
            return jsonify(etiketci=True, test_onay=test_onayli(),
                           tahmin_tur=(DURUM.get("tahmin") or {}).get("tur"),
                           is_suruyor=IS["proc"] is not None)
    with KILIT:
        ayar = ayarlar_oku()
        is_bilgi = None
        if IS["proc"] is not None:
            d = O.json_oku(calisma("is_durumu.json"), {}) or {}
            if d.get("tur") != IS["tur"]:
                d = {}
            is_bilgi = {"tur": IS["tur"], "asama": d.get("asama", "baslatiliyor"), "ilerleme": d.get("ilerleme"),
                        "mesaj": d.get("mesaj", "Başlatılıyor"), "epoch": d.get("epoch"), "epochs": d.get("epochs"),
                        "val_map50": d.get("val_map50"), "cihaz": d.get("cihaz"), "batch": d.get("batch"),
                        "gecen_sn": round(time.time() - IS["baslangic"]),
                        "iptal_istendi": IS["iptal_zamani"] is not None}
        model_yolu = BASE / O.yerel_model(ayar["model"])   # önce weights/, yoksa eskisi gibi proje kökü
        kume = etiketli_kume()
        sayac = sayimlar(ayar)
        return jsonify({
            "is": is_bilgi, "turlar": DURUM.get("turlar", []), "ayarlar": ayar, "sayac": sayac,
            "egitim_ozeti": EGECMISI.ozet(egitim_kayitlari()),
            "egitim_baslangici": egitim_baslangici(ayar, read_classes()),
            "seviye": seviye_sayimlari(), "oto_kabul_sayi": len(DURUM.get("oto_kabul_kareler", [])),
            "analiz": analiz_durumu(),
            "oto_beklet": DURUM.get("oto_beklet"), "son_hata": DURUM.get("son_hata"),
            "xml_aktarim": DURUM.get("xml_aktarim"), "tarama": etiket_taramasi(),
            "test_onay": test_onayli(), "test_secim": DURUM.get("test_secim"), "emek": emek_ozeti(),
            "etiketli_sayi": sayac["etiketli_toplam"] - sayac["model_etiketli"],
            "test_kaynak": "etiketli" if (DURUM.get("test") and all(Path(a).stem in kume for a in DURUM["test"])) else "son",
            "tahmin_tur": (DURUM.get("tahmin") or {}).get("tur"), "modeller": model_secenekleri(),
            "model_dosyasi_var": model_yolu.exists() or bool(DURUM.get("son_basarili")),
            "test_kilitli": bool(basarili_turlar()), "calisma": str(CFG["calisma"]),
            "ekip": etiketci_paneli(), "bolum": veri_bolumu(ayar), "guvenli_not": DURUM.get("guvenli_not"),
        })


# ================================================================ Eğitim Sonuçları Dashboard (v4.7)
_EGITIM_ONB = {"yol": None, "zaman": 0, "liste": []}


def egitim_kayitlari(yenile=False):
    """Sık durum sorgularında aynı CSV'leri yeniden okumayı sınırla."""
    yol = str(CFG.get("calisma") or (BASE / "calisma"))
    with KILIT:
        if yenile or _EGITIM_ONB["yol"] != yol or time.monotonic() - _EGITIM_ONB["zaman"] > 3:
            liste = EGECMISI.egitimleri_listele(yol)
            _EGITIM_ONB.update(yol=yol, zaman=time.monotonic(), liste=liste)
        return _EGITIM_ONB["liste"]


@app.get("/api/egitimler")
def api_egitimler():
    """Eğitim geçmişi listesi (dashboard). Veri kümesi seçilmemiş olsa bile güvenli boş liste döner."""
    try:
        liste = egitim_kayitlari(request.args.get("yenile") == "1")
    except Exception as e:  # noqa: BLE001
        app.logger.exception("egitimler listelenemedi: %s", e)
        return jsonify(error="Eğitim geçmişi okunamadı. Çalışma klasörünü ve günlükleri kontrol et."), 500
    return jsonify(egitimler=liste, ozet=EGECMISI.ozet(liste))


@app.post("/api/egitimler/kaynak")
def api_egitim_kaynagi():
    if not CFG.get("configured"):
        return jsonify(error="Önce veri klasörünü seç."), 400
    v = request.get_json(silent=True) or {}
    if not str(v.get("yol") or "").strip():
        return jsonify(error="Önce eski eğitim çıktı klasörünü yaz."), 400
    try:
        with KILIT:
            n = EGECMISI.kaynak_ekle(CFG["calisma"], v["yol"])
            egitim_kayitlari(True)
    except (ValueError, OSError) as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, bulunan=n)


@app.get("/api/egitim/<egitim_id>/gorsel/<dosya>")
def api_egitim_gorsel(egitim_id, dosya):
    d = EGECMISI.egitim_detay(CFG.get("calisma") or (BASE / "calisma"), egitim_id)
    if not d or dosya not in d.get("gorseller", []):
        abort(404)
    return send_file(Path(d["grafik_klasoru"]) / dosya, max_age=60)


@app.get("/api/egitim/<egitim_id>/epoch.csv")
def api_egitim_epoch_csv(egitim_id):
    d = EGECMISI.egitim_detay(CFG.get("calisma") or (BASE / "calisma"), egitim_id)
    if not d or not d.get("csv_yolu"):
        return jsonify(error="Bu eğitimin epoch kayıt dosyası bulunamadı."), 404
    return send_file(d["csv_yolu"], as_attachment=True, download_name=f"{egitim_id}_epoch.csv")


@app.get("/api/egitim/<egitim_id>")
def api_egitim_detay(egitim_id):
    try:
        calisma_klasoru = CFG.get("calisma") or (BASE / "calisma")
        detay = EGECMISI.egitim_detay(calisma_klasoru, egitim_id)
    except Exception as e:  # noqa: BLE001
        app.logger.exception("egitim detay okunamadi (%s): %s", egitim_id, e)
        detay = None
    if detay is None:
        return jsonify(error="Eğitim bulunamadı."), 404
    return jsonify(detay)


@app.get("/api/egitim/karsilastir")
def api_egitim_karsilastir():
    tur1 = request.args.get("tur1", "")
    tur2 = request.args.get("tur2", "")
    try:
        calisma_klasoru = CFG.get("calisma") or (BASE / "calisma")
        sonuc = EGECMISI.egitimleri_karsilastir(calisma_klasoru, tur1, tur2)
    except Exception as e:  # noqa: BLE001
        app.logger.exception("egitim karsilastir hatasi: %s", e)
        sonuc = {"hata": "Karşılaştırma yapılamadı"}
    return jsonify(sonuc)


def _gpu_sayi(parts, index):
    try: return float(parts[index])
    except (IndexError, ValueError): return None


@app.get("/api/sistem")
def api_sistem():
    """Basit sistem bilgisi (dashboard). psutil yoksa güvenli varsayılanlar."""
    bilgi = {"ram_kullanilan_gb": 0, "ram_toplam_gb": 0, "ram_yuzde": 0, "cpu_yuzde": 0, "gpu": []}
    try:
        import psutil
        vm = psutil.virtual_memory()
        bilgi.update(ram_kullanilan_gb=round(vm.used / (1024**3), 2),
                     ram_toplam_gb=round(vm.total / (1024**3), 2),
                     ram_yuzde=round(vm.percent, 1),
                     cpu_yuzde=round(psutil.cpu_percent(interval=0.1), 1))
    except Exception:  # noqa: BLE001
        pass
    try:
        import subprocess as _sp
        # GPU bilgisi (nvidia-smi) - opsiyonel
        out = _sp.run(["nvidia-smi", "--query-gpu=index,name,memory.used,memory.total,utilization.gpu,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
                      capture_output=True, text=True, timeout=5)
        if out.returncode == 0:
            for satir in out.stdout.strip().splitlines():
                parca = [p.strip() for p in satir.split(",")]
                if len(parca) >= 4:
                    bilgi["gpu"].append({"id": parca[0], "ad": parca[1],
                                         "vram_kullanilan_gb": round(float(parca[2]) / 1024, 2),
                                         "vram_toplam_gb": round(float(parca[3]) / 1024, 2),
                                         "kullanim_yuzde": _gpu_sayi(parca, 4),
                                         "sicaklik_c": _gpu_sayi(parca, 5),
                                         "guc_w": _gpu_sayi(parca, 6)})
    except Exception:  # noqa: BLE001
        pass
    return jsonify(bilgi)


# ================================================================ veri bölümü (v4.2)
def veri_bolumu(ayar):
    """Etiketli karelerin şu anki bölümü: eğitim / doğrulama / test / tampon + model bekleyen ve etiketsiz.
    Yüzdeler ETİKETLİ karelere göredir (yaygın 80/10/10 anlatımı gibi). Sunucu kilidi tutulurken çağrılır."""
    kume_hepsi = etiketli_kume()
    kume = kume_hepsi - model_etiket_kokleri()
    adlar = goruntu_adlari()
    havuz_et = [a for a in adlar if rol(a) == "havuz" and Path(a).stem in kume]
    dogrulama, egitim = dogrulama_ayir(havuz_et, ayar["dogrulama_orani"]) if havuz_et else ([], [])
    test = DURUM.get("test", [])
    tampon = DURUM.get("tampon", [])
    test_et = sum(1 for a in test if Path(a).stem in kume)
    tampon_et = sum(1 for a in tampon if Path(a).stem in kume)
    mset = set(DURUM.get("model_etiket", []))
    return {
        "egitim": len(egitim), "dogrulama": len(dogrulama), "test": len(test), "test_etiketli": test_et,
        "tampon": len(tampon), "tampon_etiketli": tampon_et, "etiketli": len(havuz_et) + test_et + tampon_et,
        "model_bekleyen": sum(1 for a in adlar if a in mset and Path(a).stem in kume_hepsi),
        "etiketsiz": sum(1 for a in adlar if rol(a) == "havuz" and Path(a).stem not in kume_hepsi),
        "toplam": len(adlar), "hedef": [ayar["bolum_egitim"], ayar["bolum_dogrulama"], ayar["bolum_test"]],
        "tampon_ayar": (DURUM.get("test_secim") or {}).get("tampon", ayar["test_tampon"]),
        "test_secim": DURUM.get("test_secim"), "kilitli": bool(basarili_turlar()),
    }


@app.post("/api/bolum")
def bolum_uygula():
    """Veri bölümünü uygular: {"egitim": 80, "dogrulama": 10, "test": 10, "tampon": 5}.
    Test seti etiketli karelerin test payı kadarıyla, videonun dört bölümünden (bloklu) yeniden seçilir;
    doğrulama payı, kalan etiketli havuzdan kare adına göre sabit ayrılır. Test seti değiştiği için öğrenme
    eğrisi sıfırlanır (eski turlar yeni test setiyle karşılaştırılamaz)."""
    v = request.get_json(force=True) or {}
    try:
        e, d, t = int(v["egitim"]), int(v["dogrulama"]), int(v["test"])
        tampon = int(v.get("tampon", 5))
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Eğitim, doğrulama ve test payı tam sayı olmalı (ör. 80, 10, 10)."), 400
    if e + d + t != 100:
        return jsonify(error=f"Payların toplamı 100 olmalı (şu an {e + d + t})."), 400
    if not (40 <= e <= 95 and 5 <= d <= 40 and 5 <= t <= 40):
        return jsonify(error="Eğitim %40-95, doğrulama %5-40, test %5-40 arasında olmalı."), 400
    if not 0 <= tampon <= 50:
        return jsonify(error="Tampon 0 ile 50 kare arasında olmalı."), 400
    with KILIT:
        if IS["proc"] is not None:
            return jsonify(error="Eğitim sürerken veri bölümü değiştirilemez. Önce iptal et ya da bitmesini bekle."), 409
        kume = etiketli_kume() - model_etiket_kokleri()
        etiketli = sum(1 for a in goruntu_adlari() if Path(a).stem in kume)
        sayi = max(1, round(etiketli * t / 100))
        if basarili_turlar():
            for tr in DURUM.get("turlar", []):
                if tr.get("durum") == "tamam":
                    tr["eski_test"] = True
            if DURUM.get("oto_beklet") == "plato":
                DURUM["oto_beklet"] = None
        hata = test_seti_uygula("etiketli", "bloklu", sayi, tampon)
        if hata:
            return jsonify(error=hata), 400
        for k, deger in (("bolum_egitim", e), ("bolum_dogrulama", d), ("bolum_test", t), ("test_tampon", tampon),
                         ("dogrulama_orani", round(d / (e + d), 4))):
            ayar_yaz_tek(k, deger)
        ayar = ayarlar_oku()
        bolum = veri_bolumu(ayar)
        durum_yaz()
    return jsonify(ok=True, bolum=bolum)


@app.get("/api/yollar")
def yollar():
    """Kılavuz'daki komutlar kopyala-yapıştır hazır olsun diye bu bilgisayardaki gerçek yollar (yalnızca yönetici)."""
    if not CFG.get("images"):
        return jsonify(uygulama=str(BASE), images="", labels="", calisma="", port=CFG.get("port", 5000),
                       son_tur=None, model="")
    with KILIT:
        son = (basarili_turlar() or [{}])[-1].get("tur") or (DURUM.get("turlar") or [{}])[-1].get("tur")
        return jsonify(uygulama=str(BASE), images=str(CFG["images"]), labels=str(CFG["labels"]),
                       calisma=str(CFG["calisma"]), port=CFG.get("port", 5000), son_tur=son,
                       model=ayarlar_oku()["model"])


# ================================================================ video testi (v4.3)
VIDEO_UZANTI = {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".webm", ".mts", ".wmv"}
VIDEO_MIME = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
              ".mkv": "video/x-matroska", ".avi": "video/x-msvideo", ".wmv": "video/x-ms-wmv", ".mts": "video/mp2t"}


def video_dizini(vid=None):
    kok = calisma("video_test")
    return kok / vid if vid else kok


def _video_id(vid):
    if not vid or not re.fullmatch(r"[0-9a-z_-]{6,40}", vid):
        abort(404)
    if not video_dizini(vid).is_dir():
        abort(404)
    return vid


def video_meta_olustur(yol, ad, kopya):
    """Videonun özellikleri (OpenCV ile, kareler çözülmeden): çözünürlük, fps, kare sayısı, süre."""
    import cv2

    cap = cv2.VideoCapture(str(yol))
    if not cap.isOpened():
        return None, "Video açılamadı. Dosya bozuk olabilir ya da codec desteklenmiyor (H.264 MP4 en güvenlisi)."
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC) or 0)
    cap.release()
    kod = "".join(chr((fourcc >> 8 * i) & 0xFF) for i in range(4)).strip("\x00 ") if fourcc else ""
    vid = time.strftime("%Y%m%d-%H%M%S") + "-" + format(zlib.crc32(str(yol).encode("utf-8")) & 0xFFFF, "04x")
    d = video_dizini(vid)
    d.mkdir(parents=True, exist_ok=True)
    meta = {"id": vid, "ad": ad, "yol": str(yol), "kopya": kopya, "fps": round(fps, 3), "kare": n, "W": W, "H": H,
            "sure_sn": round(n / fps, 1) if fps else None, "codec": kod, "olusturma": round(time.time())}
    O.json_yaz(d / "meta.json", meta)
    return meta, None


@app.get("/video")
def video_sayfasi():
    return send_from_directory(app.static_folder, "video.html")


@app.get("/api/video/bilgi")
def video_bilgi():
    """Sayfa açılışı: kullanılabilir modeller (başarılı turlar), önceki testler, varsayılan ayarlar, çalışan iş."""
    with KILIT:
        ayar = ayarlar_oku()
        modeller = []
        for t in reversed(basarili_turlar()):
            agirlik = sorted(calisma("turlar", f"tur_{t['tur']:03d}").glob("egitim*/weights/best.pt"))
            if agirlik:
                kal = O.json_oku(calisma("turlar", f"tur_{t['tur']:03d}", "kalibrasyon.json"), {}) or {}
                modeller.append({"tur": t["tur"], "map50": t.get("map50"), "etiketli": t.get("etiketli"),
                                 "kalibre": bool(kal.get("uygulandi"))})
        testler = []
        kok = video_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:12]:
                m = O.json_oku(d / "meta.json")
                if m:
                    m["sonuc"] = O.json_oku(d / "video_sonuc.json")
                    m["is"] = O.json_oku(d / "is.json", {}).get("video_ayar") if (d / "is.json").exists() else None
                    testler.append(m)
        mesgul = ("eğitim" if IS["proc"] is not None else "Kılavuz analizi" if ANALIZ["proc"] is not None else None)
        return jsonify(modeller=modeller, testler=testler, siniflar=read_classes(), esik=ayar["conf_on_etiket"],
                       calisan=VIDEO["id"] if VIDEO["proc"] is not None else None, mesgul=mesgul)


@app.post("/api/video/yukle")
def video_yukle():
    """Tarayıcıda seçilen videoyu bu bilgisayardaki çalışma klasörüne kopyalar (sunucu aynı bilgisayarda olduğu için
    internete çıkmaz). Büyük dosyalarda 'dosya yolu' seçeneği kopyalamadan, daha hızlı açar."""
    f = request.files.get("dosya")
    if not f or not f.filename:
        return jsonify(error="Dosya gelmedi."), 400
    uz = Path(f.filename).suffix.lower()
    if uz not in VIDEO_UZANTI:
        return jsonify(error=f"Video dosyası bekleniyordu ({', '.join(sorted(VIDEO_UZANTI))})."), 400
    gecici = video_dizini() / f"yukleniyor_{os.getpid()}_{threading.get_ident()}{uz}"
    gecici.parent.mkdir(parents=True, exist_ok=True)
    f.save(gecici)
    meta, hata = video_meta_olustur(gecici, Path(f.filename).name, kopya=True)
    if hata:
        gecici.unlink(missing_ok=True)
        return jsonify(error=hata), 400
    hedef = video_dizini(meta["id"]) / ("girdi" + uz)
    gecici.replace(hedef)
    meta["yol"] = str(hedef)
    O.json_yaz(video_dizini(meta["id"]) / "meta.json", meta)
    return jsonify(ok=True, meta=meta)


@app.post("/api/video/yol")
def video_yol():
    """Videoyu kopyalamadan, bilgisayardaki yerinden açar. Windows'ta dosyaya Shift + sağ tık > 'Yol olarak kopyala'."""
    yol = Path(str((request.get_json(force=True) or {}).get("yol", "")).strip().strip('"').strip("'"))
    if not yol.is_file():
        return jsonify(error=f"Dosya bulunamadı: {yol}"), 400
    if yol.suffix.lower() not in VIDEO_UZANTI:
        return jsonify(error="Bu bir video dosyası gibi görünmüyor."), 400
    meta, hata = video_meta_olustur(yol, yol.name, kopya=False)
    if hata:
        return jsonify(error=hata), 400
    return jsonify(ok=True, meta=meta)


@app.get("/api/video/<vid>/kaynak")
def video_kaynak(vid):
    """Orijinal video (tarayıcı oynatır). conditional=True: ileri-geri sarma için parça parça gönderim."""
    m = O.json_oku(video_dizini(_video_id(vid)) / "meta.json") or {}
    yol = Path(m.get("yol", ""))
    if not yol.is_file():
        abort(404)
    return send_file(yol, conditional=True, mimetype=VIDEO_MIME.get(yol.suffix.lower(), "application/octet-stream"))


@app.get("/api/video/<vid>/kare/<int:no>")
def video_kare(vid, no):
    """Tek bir kare (JPEG). Tarayıcı videoyu oynatamıyorsa (ör. H.265) kare kare bakmak için."""
    import cv2

    m = O.json_oku(video_dizini(_video_id(vid)) / "meta.json") or {}
    cap = cv2.VideoCapture(m.get("yol", ""))
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, no))
    ok, img = cap.read()
    cap.release()
    if not ok:
        abort(404)
    if img.shape[1] > 1920:
        img = cv2.resize(img, (1920, round(img.shape[0] * 1920 / img.shape[1])), interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return Response(jpg.tobytes(), mimetype="image/jpeg", headers={"Cache-Control": "max-age=3600"})


@app.post("/api/video/<vid>/baslat")
def video_baslat(vid):
    """Video testini başlatır: {"tur": 4, "parcali": true, "adim": 3, "bas": 0, "bit": null, "esik_alt": 0.1}."""
    _video_id(vid)
    v = request.get_json(force=True) or {}
    with KILIT:
        if VIDEO["proc"] is not None:
            return jsonify(error="Zaten bir video testi sürüyor."), 409
        if IS["proc"] is not None:
            return jsonify(error="Eğitim sürüyor; ekran kartı ona ayrıldı. Tur bitince ya da iptal edince dene."), 409
        if ANALIZ["proc"] is not None:
            return jsonify(error="Kılavuz için test tahmini sürüyor; bir dakika içinde biter."), 409
        if VE["proc"] is not None:
            return jsonify(error="Videoyu etiketle işi sürüyor; ekran kartı onda."), 409
        try:
            tur = int(v.get("tur") or (DURUM.get("son_basarili") or {}).get("tur"))
            adim = max(1, min(60, int(v.get("adim", 3))))
            bas = max(0.0, float(v.get("bas") or 0))
            bit = float(v["bit"]) if v.get("bit") not in (None, "") else None
            esik_alt = max(0.01, min(0.9, float(v.get("esik_alt", 0.1))))
        except (TypeError, ValueError):
            return jsonify(error="Ayarlar sayı olmalı (tur, adım, başlangıç, bitiş)."), 400
        agirlik = sorted(calisma("turlar", f"tur_{tur:03d}").glob("egitim*/weights/best.pt"))
        if not agirlik:
            return jsonify(error=f"Tur {tur} için model dosyası bulunamadı."), 400
        d = video_dizini(vid)
        m = O.json_oku(d / "meta.json") or {}
        kal = O.json_oku(calisma("turlar", f"tur_{tur:03d}", "kalibrasyon.json"), {}) or {}
        kayit = next((t for t in DURUM.get("turlar", []) if t["tur"] == tur), {})
        ayar = ayarlar_oku()
        for f in ("tespit.jsonl", "video_sonuc.json", "durum.json", "iptal.bayrak"):
            (d / f).unlink(missing_ok=True)
        video_ayar = {"tur": tur, "parcali": bool(v.get("parcali", True)), "adim": adim, "bas": bas, "bit": bit,
                      "esik_alt": esik_alt}
        job = {"tur": tur, "cikti": str(d), "durum_dosyasi": str(d / "durum.json"), "iptal_dosyasi": str(d / "iptal.bayrak"),
               "images": str(CFG["images"]), "labels": str(CFG["labels"]), "siniflar": read_classes(),
               "ayarlar": {**ayar, "parca": kayit.get("parca", ayar["parca"])}, "agirlik": str(agirlik[-1]),
               "video": m.get("yol"), "kalibrator": kal.get("kalibrator") if kal.get("uygulandi") else None,
               "video_ayar": video_ayar, **video_ayar}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", str(BASE / "egitim.py"), "--video", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        VIDEO.update(proc=proc, id=vid, log=log, baslangic=time.time())
    return jsonify(ok=True)


@app.post("/api/video/iptal")
def video_iptal():
    with KILIT:
        if VIDEO["proc"] is None:
            return jsonify(ok=True)
        (video_dizini(VIDEO["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


def video_kontrol():
    p = VIDEO["proc"]
    if p is None or p.poll() is None:
        return
    try:
        VIDEO["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = video_dizini(VIDEO["id"])
    if not (d / "video_sonuc.json").exists():   # süreç sonuç yazamadan öldü (ör. yerel çökme)
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        son = []
        try:
            son = (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
        except OSError:
            pass
        O.json_yaz(d / "video_sonuc.json", {"durum": "hata", "mesaj": f"Video testi süreci kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')}).",
                                            "log_son": son})
    print(f"[Video] {VIDEO['id']} bitti.")
    VIDEO.update(proc=None, id=None, log=None)


@app.get("/api/video/<vid>/durum")
def video_durum(vid):
    d = video_dizini(_video_id(vid))
    with KILIT:
        calisiyor = VIDEO["proc"] is not None and VIDEO["id"] == vid
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "video_sonuc.json"),
                   meta=O.json_oku(d / "meta.json"), ayar=(O.json_oku(d / "is.json", {}) or {}).get("video_ayar"))


@app.get("/api/video/<vid>/tespit")
def video_tespit(vid):
    """İşlenmiş karelerin kutuları, 'bas' numaralı satırdan itibaren (iş sürerken parça parça alınır)."""
    yol = video_dizini(_video_id(vid)) / "tespit.jsonl"
    bas = request.args.get("bas", 0, type=int)
    satirlar = []
    try:
        with open(yol, encoding="utf-8") as f:
            for i, satir in enumerate(f):
                if i >= bas and satir.endswith("\n"):   # yarım yazılmış son satırı atla
                    satirlar.append(json.loads(satir))
    except OSError:
        pass
    return jsonify(bas=bas, kareler=satirlar)


# ================================================================ dışarıdan model ekle (v4.5)
@app.post("/api/dis_model")
def dis_model_ekle():
    """Başka yerde eğitilmiş bir best.pt'yi ekler. İki yol: dosya (multipart, alan adı 'dosya') ya da JSON {"yol"}.
    Ek alanlar: tam_kare (varsayılan evet: kareler küçültülerek eğitilmiş model), imgsz (varsayılan 640).
    Eğitim yapılmaz: model bu uygulamanın test setinde ölçülür, güveni kalibre edilir ve etiketsiz kareleri tahmin
    eder. Sonuç normal bir tur gibi görünür (Turlar tablosu, Tur raporu, Videoyu etiketle'de model listesi)."""
    if request.files.get("dosya"):
        f = request.files["dosya"]
        alan = request.form
        ad = Path(f.filename or "best.pt").name
        gecici = calisma(f"dis_model_{os.getpid()}.pt")
        f.save(gecici)
        yol = gecici
    else:
        alan = request.get_json(force=True) or {}
        yol = Path(str(alan.get("yol", "")).strip().strip('"').strip("'"))
        ad = yol.name
        gecici = None
    try:
        if not yol.is_file():
            return jsonify(error=f"Dosya bulunamadı: {yol}"), 400
        if yol.suffix.lower() != ".pt":
            return jsonify(error="YOLO model dosyası (.pt) bekleniyordu."), 400
        tam_kare = str(alan.get("tam_kare", "1")).lower() not in ("0", "false", "hayır", "")
        try:
            imgsz = int(alan.get("imgsz", 640))
        except (TypeError, ValueError):
            return jsonify(error="imgsz sayı olmalı (ör. 640)."), 400
        if not 320 <= imgsz <= 1920:
            return jsonify(error="imgsz 320 ile 1920 arasında olmalı."), 400
        try:   # modelin eğitildiği resim genişliği: kare önce buna yumuşak küçültülür (0 = küçültme yok)
            genislik = int(alan.get("genislik", 1280) or 0)
        except (TypeError, ValueError):
            return jsonify(error="Genişlik sayı olmalı (ör. 1280; küçültme yoksa 0)."), 400
        if genislik and not 320 <= genislik <= 8000:
            return jsonify(error="Genişlik 320 ile 8000 arasında olmalı (küçültme yoksa 0)."), 400
        with KILIT:
            if gpu_mesgul():
                return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince tekrar dene."), 409
            ok, msg = tur_baslat(manuel=True, dis={"agirlik": str(yol), "ad": ad, "tam_kare": tam_kare, "imgsz": imgsz,
                                                   "genislik": genislik if tam_kare else 0})
            durum_yaz()
        if not ok:
            return jsonify(error=msg), 400
        return jsonify(ok=True, mesaj=f"{ad} eklendi: test setinde ölçülüyor ve etiketsiz kareleri tahmin ediyor.")
    finally:
        if gecici is not None:
            gecici.unlink(missing_ok=True)


# ================================================================ videoyu etiketle (v4.4)
def ve_dizini(jid=None):
    kok = calisma("video_etiket", "isler")
    return kok / jid if jid else kok


def model_listesi():
    """Başarılı turların model dosyaları (yeniden eskiye)."""
    cikti = []
    for t in reversed(basarili_turlar()):
        agirlik = sorted(calisma("turlar", f"tur_{t['tur']:03d}").glob("egitim*/weights/best.pt"))
        if agirlik:
            cikti.append({"tur": t["tur"], "map50": t.get("map50"), "map5095": t.get("map5095"),
                          "etiketli": t.get("etiketli"), "agirlik": str(agirlik[-1]), "dis": t.get("dis")})
    return cikti


AYAR_SINIR = {   # videoyu etiketle ayarları: (tür, en az, en çok)
    "benzerlik_esik": (float, 0.5, 1.0), "maks_bakis": (int, 1, 120), "guven": (float, 0.01, 0.95),
    "kayit_araligi": (int, 1, 600), "en_kisa_iz": (int, 1, 50), "atla_esik": (float, 0.5, 1.0),
    "imgsz": (int, 320, 1920), "test_pay": (int, 0, 600), "on_genislik": (int, 0, 8000),
    "bytetrack": (bool, None, None), "bosluk_doldur": (bool, None, None), "geri_bakis": (bool, None, None),
    "benzer_atla": (bool, None, None),
}


def ve_ayar_temizle(ham):
    cikti = {}
    for k, (tur, alt, ust) in AYAR_SINIR.items():
        if k not in (ham or {}):
            continue
        v = ham[k]
        if tur is bool:
            cikti[k] = bool(v)
            continue
        try:
            v = tur(v)
        except (TypeError, ValueError):
            raise ValueError(f"'{k}' sayı olmalı.")
        if not alt <= v <= ust:
            raise ValueError(f"'{k}' {alt} ile {ust} arasında olmalı.")
        cikti[k] = v
    if "imgsz" in cikti:
        cikti["imgsz"] = int(round(cikti["imgsz"] / 32)) * 32
    return cikti


def test_kare_numaralari(onek):
    """Bu videodan gelen test karelerinin video kare numaraları: test komşularını kaydetmemek için.
    Ad biçimleri: <video>_004530.jpg (kare_ayikla) ve <video>_f004530.jpg (videoyu etiketle)."""
    numara = []
    for a in DURUM.get("test", []):
        m = re.match(r"^(.*?)_f?(\d+)$", Path(a).stem)
        if m and m.group(1) == onek:
            numara.append(int(m.group(2)))
    return sorted(numara)


@app.get("/video-etiketle")
def video_etiket_sayfasi():
    return send_from_directory(app.static_folder, "video_etiket.html")


@app.get("/api/video_etiket/bilgi")
def video_etiket_bilgi():
    with KILIT:
        ayar = ayarlar_oku()
        isler = []
        kok = ve_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:8]:
                oz = O.json_oku(d / "ozet.json")
                if oz:
                    isler.append({"id": d.name, **oz})
        vk = DURUM.get("video_kareleri", [])
        onaysiz = video_kareleri_onaysiz()
        return jsonify(modeller=model_listesi(), kutuphane=MK.listele(calisma("modeller")), siniflar=read_classes(),
                       geri_alinabilir=len(onaysiz), video_kareleri_onayli=len(vk) - len(onaysiz),
                       varsayilan={**VET.VARSAYILAN, "guven": ayar["conf_on_etiket"]},
                       calisan=VE["id"] if VE["proc"] is not None else None, mesgul=gpu_mesgul(), isler=isler)


@app.post("/api/video_etiket/baslat")
def video_etiket_baslat():
    """Videoyu etiketle işini ayrı bir süreçte başlatır (web isteğinin içinde çalışmaz; sayfa donmaz).
    Gövde: {"vid": <video kimliği (/api/video/yukle ya da /api/video/yol)>, "tur": 7, "ayar": {...}}"""
    v = request.get_json(force=True) or {}
    with KILIT:
        if gpu_mesgul():
            return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince ya da iptal edince dene."), 409
        meta = O.json_oku(video_dizini(_video_id(v.get("vid"))) / "meta.json") or {}
        if not Path(meta.get("yol", "")).is_file():
            return jsonify(error="Video dosyası bulunamadı."), 400
        try:
            ayar = ve_ayar_temizle(v.get("ayar"))
        except ValueError as e:
            return jsonify(error=str(e)), 400
        kutup = str(v.get("kutuphane") or "").strip()
        if kutup:   # v4.7: Modeller sayfasından eklenen kendi best.pt'n (eğitim turu değil)
            km = next((m for m in MK.listele(calisma("modeller")) if m["kimlik"] == kutup), None)
            if km is None:
                return jsonify(error="Seçilen model kütüphanede yok."), 400
            secilen = {"tur": None, "agirlik": km["agirlik"], "ad": km["ad"]}
            if "on_genislik" not in ayar and km.get("genislik"):
                ayar["on_genislik"] = int(km["genislik"])
        else:
            modeller = {m["tur"]: m for m in model_listesi()}
            try:
                tur = int(v.get("tur") or next(iter(modeller), 0))
            except (TypeError, ValueError):
                return jsonify(error="Tur sayı olmalı."), 400
            if tur not in modeller:
                return jsonify(error="Bu tur için model dosyası yok. Modeller sayfasından kendi best.pt'ni ekleyebilirsin."), 400
            secilen = {"tur": tur, "agirlik": modeller[tur]["agirlik"], "ad": f"Tur {tur}"}
            dis = modeller[tur].get("dis")
            if "on_genislik" not in ayar and dis and dis.get("tam_kare"):
                ayar["on_genislik"] = int(dis.get("genislik") or 0)   # modelin eğitildiği resim genişliği
        onek = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(meta["yol"]).stem) or "video"
        # v4.6.2: VARSAYILAN mod "video" = sadece videoda göster. Veri setine ekleme yalnızca açıkça
        # mod="veri_seti" ve veri_setine_ekle_onay=true gönderilirse yapılır.
        mod = str(v.get("mod") or "video")
        if mod not in ("video", "veri_seti"):
            return jsonify(error="mod 'video' ya da 'veri_seti' olmalı."), 400
        if mod == "veri_seti" and v.get("veri_setine_ekle_onay") is not True:
            return jsonify(error="Veri setine ekleme için açık onay gerekli."), 400
        if mod == "veri_seti" and secilen["tur"] is None:
            return jsonify(error="Veri setine ekleme yalnızca eğitim turu modelleriyle yapılır."), 400
        tur = secilen["tur"]
        jid = time.strftime("%Y%m%d-%H%M%S")
        d = ve_dizini(jid)
        d.mkdir(parents=True, exist_ok=True)
        if mod == "video":   # iş dosyasında veri seti yolu YOK: işçi oraya yazamaz bile
            job = {"cikti": str(d), "video": meta["yol"], "agirlik": secilen["agirlik"], "tur": tur, "model_ad": secilen["ad"],
                   "siniflar": read_classes(), "ayar": ayar, "mod": "video"}
        else:
            job = {"cikti": str(d), "video": meta["yol"], "agirlik": secilen["agirlik"], "tur": tur,
                   "siniflar": read_classes(), "images": str(CFG["images"]), "onek": onek, "ayar": ayar,
                   "yasak": test_kare_numaralari(onek), "mod": "veri_seti"}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", str(BASE / "video_etiket.py"), "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        VE.update(proc=proc, id=jid, log=log, baslangic=time.time(), okunan=0, tasinan=0, mod=mod)
    return jsonify(ok=True, id=jid, mod=mod, yasak=len(job.get("yasak", [])))


@app.post("/api/video_etiket/iptal")
def video_etiket_iptal():
    with KILIT:
        if VE["proc"] is not None:
            (ve_dizini(VE["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


def video_etiket_kayit_al(d):
    """İşçinin ara klasöre (sahne/) yazdığı kareleri veri setine alır. SIRA ÖNEMLİ: kare önce 'model etiketi'
    (M, onaylanmadı) olarak işaretlenir, SONRA dosyası veri setine taşınır. Böylece kare
    hiçbir an insan onaylı görünmez ve eğitime giremez. Sunucu kilidi tutulurken çağrılır."""
    if VE.get("mod", "veri_seti") != "veri_seti" or (O.json_oku(d / "is.json", {}) or {}).get("mod") != "veri_seti":
        return 0          # v4.6.2: "videoda göster" işi veri setine ASLA kare vermez (eski işler de mod alanı olmadan alınmaz)
    yol = d / "kaydedilenler.jsonl"
    if not yol.exists():
        return 0
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yeni = [x for x in satirlar[VE["okunan"]:] if x.endswith("\n")]   # yarım yazılmış son satırı atla
    if not yeni:
        return 0
    sahne, yan = d / "sahne", calisma("video_etiket", "kutular")
    yan.mkdir(parents=True, exist_ok=True)
    m, vk = list(DURUM.get("model_etiket", [])), list(DURUM.get("video_kareleri", []))
    tasinacak = []
    for satir in yeni:
        k = json.loads(satir)
        ad = k["ad"]
        if (CFG["images"] / ad).exists() or not (sahne / "images" / ad).exists():
            continue
        m.append(ad)
        vk.append(ad)
        tasinacak.append(ad)
    DURUM["model_etiket"], DURUM["video_kareleri"] = list(dict.fromkeys(m)), list(dict.fromkeys(vk))
    durum_yaz()
    for ad in tasinacak:
        stem = Path(ad).stem
        shutil.move(str(sahne / "labels" / (stem + ".txt")), str(label_path(ad)))
        if (sahne / "kutular" / (stem + ".json")).exists():
            shutil.move(str(sahne / "kutular" / (stem + ".json")), str(yan / (stem + ".json")))
        shutil.move(str(sahne / "images" / ad), str(CFG["images"] / ad))   # resim en son: liste onu görünce her şey hazır
    VE["okunan"] += len(yeni)
    VE["tasinan"] += len(tasinacak)
    if tasinacak:
        etiket_degisti()
        _ONB["zaman"] = 0.0
    return len(tasinacak)


def video_etiket_kontrol():
    if VE["id"] is None:
        return
    d = ve_dizini(VE["id"])
    video_etiket_kayit_al(d)
    p = VE["proc"]
    if p is None or p.poll() is None:
        return
    video_etiket_kayit_al(d)   # son satırlar
    try:
        VE["log"].close()
    except Exception:  # noqa: BLE001
        pass
    if not (d / "sonuc.json").exists():   # süreç sonuç yazamadan öldü (ör. yerel çökme)
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        son = []
        try:
            son = (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        except OSError:
            pass
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')}).",
                                      "log_son": son})
    O.json_yaz(d / "alinan.json", {"alinan": VE["tasinan"]})   # sayfa, iş bittikten sonra da kesin sayıyı göstersin
    if VE.get("mod") == "video":
        print(f"[Videoda göster] {VE['id']} bitti; video: {d / 'output' / 'etiketli_video.mp4'} (veri setine hiçbir şey yazılmadı)")
    else:
        print(f"[Videoyu etiketle] {VE['id']} bitti; {VE['tasinan']} kare veri setine alındı.")
    VE.update(proc=None, id=None, log=None)


VE_DOSYA = re.compile(r"^(etiketli_video\.mp4|analiz/kutular\.jsonl|analiz/rapor\.txt)$")


@app.get("/api/video_etiket/<jid>/dosya/<path:ad>")
def video_etiket_dosya(jid, ad):
    """"Videoda göster" çıktısı (yalnızca üç izinli dosya). ?indir=1 ile indirme."""
    if not re.fullmatch(r"[0-9-]{8,20}", jid) or not VE_DOSYA.match(ad):
        abort(404)
    yol = ve_dizini(jid) / "output" / ad
    if not yol.is_file():
        abort(404)
    mime = {".mp4": "video/mp4", ".jsonl": "application/json", ".txt": "text/plain; charset=utf-8"}[yol.suffix]
    return send_file(yol, conditional=True, mimetype=mime, as_attachment=bool(request.args.get("indir")), download_name=yol.name)


def video_kareleri_onaysiz():
    """Daha önce "Videoyu etiketle" (veri setine ekle) ile gelen ve kullanıcının henüz ONAYLAMADIĞI kareler
    (hâlâ model etiketi listesinde). Onaylananlar bu listeye girmez, geri almada dokunulmaz."""
    m = set(DURUM.get("model_etiket", []))
    korunan = set(DURUM.get("test", [])) | set(DURUM.get("tampon", []))
    return [a for a in DURUM.get("video_kareleri", []) if a in m and a not in korunan]


@app.post("/api/video_etiket/geri_al")
def video_etiket_geri_al():
    """Videodan veri setine eklenmiş, onaylanmamış kareleri veri setinden ÇIKARIR. Silmez: resim, etiket ve kutu
    bilgisi <çalışma>/video_etiket/geri_alinan/<zaman>/ klasörüne taşınır (istenirse elle geri konabilir).
    Kullanıcının onayladığı (D ile ya da kaydederek) kareler ve test/tampon karelerine dokunulmaz."""
    with KILIT:
        video_etiket_kontrol()
        if VE["proc"] is not None and VE.get("mod") == "veri_seti":
            return jsonify(error="Veri setine ekleyen bir video işi sürüyor; önce bitsin ya da iptal et."), 409
        adlar = video_kareleri_onaysiz()
        if not adlar:
            return jsonify(ok=True, sayi=0, klasor=None)
        hedef = calisma("video_etiket", "geri_alinan", time.strftime("%Y%m%d-%H%M%S"))
        for alt in ("images", "labels", "kutular"):
            (hedef / alt).mkdir(parents=True, exist_ok=True)
        cikan = set(adlar)
        # ÖNCE listelerden çıkar (kare hiçbir an "etiketli ama listede değil" görünmesin), SONRA dosyaları taşı
        for anahtar in ("model_etiket", "video_kareleri", "denetim", "kuyruk", "oto_kabul_kareler"):
            if isinstance(DURUM.get(anahtar), list):
                DURUM[anahtar] = [a for a in DURUM[anahtar] if a not in cikan]
        if isinstance(DURUM.get("kuyruk_skor"), dict):
            DURUM["kuyruk_skor"] = {a: v for a, v in DURUM["kuyruk_skor"].items() if a not in cikan}
        durum_yaz()
        yan = calisma("video_etiket", "kutular")
        tasinan = 0
        for ad in adlar:
            stem = Path(ad).stem
            try:
                if label_path(ad).exists():
                    shutil.move(str(label_path(ad)), str(hedef / "labels" / (stem + ".txt")))
                if (yan / (stem + ".json")).exists():
                    shutil.move(str(yan / (stem + ".json")), str(hedef / "kutular" / (stem + ".json")))
                if (CFG["images"] / ad).exists():
                    shutil.move(str(CFG["images"] / ad), str(hedef / "images" / ad))
                    tasinan += 1
            except OSError as e:
                print(f"[Geri al] {ad} taşınamadı: {e}")
        O.json_yaz(hedef / "liste.json", {"kareler": adlar, "aciklama": "Videodan eklenmiş, onaylanmamış kareler. "
                                          "Geri koymak için images/ ve labels/ içeriğini veri setine kopyala."})
        etiket_degisti()
        _ONB["zaman"] = 0.0
        print(f"[Geri al] {tasinan} video karesi veri setinden çıkarıldı -> {hedef}")
    return jsonify(ok=True, sayi=tasinan, klasor=str(hedef))


@app.get("/api/video_etiket/durum")
def video_etiket_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,20}", jid) or not ve_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = ve_dizini(jid)
    with KILIT:
        calisiyor = VE["proc"] is not None and VE["id"] == jid
        alinan = VE["tasinan"] if calisiyor else (O.json_oku(d / "alinan.json", {}) or {}).get("alinan")
    is_ = O.json_oku(d / "is.json", {}) or {}
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   ozet=O.json_oku(d / "ozet.json"), alinan=alinan, video=is_.get("video"), tur=is_.get("tur"),
                   mod=is_.get("mod", "veri_seti"), cikti_klasoru=str(d / "output") if is_.get("mod") == "video" else None,
                   ayar={**VET.VARSAYILAN, **is_.get("ayar", {})}, yasak=len(is_.get("yasak", [])))


# ================================================================ etiketli video takip önizleme (v4.6)
# Mevcut etiketleri yalnızca OKUR. Etiket klasörüne, veri setine (images), durum dosyalarına ve kare seçimine hiçbir şey
# yazmaz; YOLO çalıştırmaz (ekran kartı kullanılmaz). Yazdığı tek yer iş klasörüdür:
#   <çalışma>/takip_onizleme/isler/<iş>/output/  (ya da kullanıcının seçtiği, etiket/veri klasörü olmayan klasör)
#     etiketli_video.mp4, analiz/benzer_kareler.json, analiz/atlanan_kareler.json, analiz/takip_raporu.txt
#     v4.6.1: + analiz/kamera_hareketi.json, analiz/bbox_hareketleri.json (kamera hareket telafisi)
# Yetki: uç adları ETIKETCI_UCLARI'nda olmadığı için tünelden gelen etiketçiye otomatik kapalıdır (yalnızca yönetici).
TAKIP = {"proc": None, "id": None, "log": None, "baslangic": 0.0}
TAKIP_DOSYA = re.compile(r"^(etiketli_video\.mp4|analiz/(benzer_kareler|atlanan_kareler|kamera_hareketi|bbox_hareketleri)\.json"
                         r"|analiz/takip_raporu\.txt)$")
TAKIP_AYAR_SINIR = {   # ayar: (tür, en az, en çok); str için en az = izinli değerler
    "yontem": (str, tuple(TP.YONTEMLER), None),
    "benzerlik_esik": (float, 0.5, 1.0), "hizalama_payi": (float, 0.0, 0.5), "maks_devam": (int, 1, 5000),
    "kayip_tolerans": (int, 0, 60), "sahne_esik": (float, 0.0, 1.0), "min_gorunur": (float, 0.1, 1.0),
    "olcek_genislik": (int, 0, 8000), "kare_ofset": (int, -100000, 100000), "video_yaz": (bool, None, None),
    # kamera hareket telafisi (v4.6.1)
    "kamera_telafisi": (bool, None, None), "kamera_modeli": (str, tuple(TP.KAMERA_MODELLERI), None),
    "kamera_nokta": (int, 200, 10000), "kamera_genislik": (int, 0, 8000), "kamera_min_inlier": (int, 6, 500),
    "maks_nesne_hizi": (float, 0.05, 5.0),
}


def takip_dizini(jid=None):
    kok = calisma("takip_onizleme", "isler")
    return kok / jid if jid else kok


def takip_ayar_temizle(ham):
    cikti = {}
    for k, (tur, alt, ust) in TAKIP_AYAR_SINIR.items():
        if k not in (ham or {}):
            continue
        v = ham[k]
        if tur is bool:
            cikti[k] = bool(v)
            continue
        if tur is str:
            if v not in alt:
                raise ValueError(f"'{k}' şunlardan biri olmalı: {', '.join(alt)}.")
            cikti[k] = v
            continue
        try:
            v = tur(v)
        except (TypeError, ValueError):
            raise ValueError(f"'{k}' sayı olmalı.")
        if not alt <= v <= ust:
            raise ValueError(f"'{k}' {alt} ile {ust} arasında olmalı.")
        cikti[k] = v
    return cikti


def takip_model_etiketleri():
    """Senin kontrol edip kaydetmediğin model etiketlerinin kök adları (M listesi). Salt okunur.
    Bunlar 'doğru etiket' sayılmaz; önizlemede referans alınmaz. Kaydedince (ya da D ile onaylayınca) listeden çıkarlar."""
    return {Path(a).stem for a in DURUM.get("model_etiket", [])}


def takip_yol(metin):
    return Path(str(metin or "").strip().strip('"').strip("'"))


def takip_kontrol():
    """Biten süreci temizler; sonuç yazamadan ölmüşse hata sonucu yazar. Sunucu kilidi tutulurken çağrılır."""
    p = TAKIP["proc"]
    if p is None or p.poll() is None:
        return
    try:
        TAKIP["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = takip_dizini(TAKIP["id"])
    if not (d / "sonuc.json").exists():
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')})."})
    TAKIP.update(proc=None, id=None, log=None)


@app.get("/api/surum")
def surum_bilgisi():
    """Çalışan kodun sürümü ve klasörü. Sayfalar bunu gösterir: eski klasörden başlatıldıysa hemen görülsün."""
    return jsonify(surum=VET.KOD_SURUMU, kod_klasoru=str(BASE),
                   video_etiket=str(BASE / "video_etiket.py"), takip_onizleme=str(BASE / "takip_onizleme.py"))


@app.get("/takip-onizleme")
def takip_sayfasi():
    return send_from_directory(app.static_folder, "takip_onizleme.html")


@app.get("/api/takip/bilgi")
def takip_bilgi():
    with KILIT:
        takip_kontrol()
        isler = []
        kok = takip_dizini()
        if kok.exists():
            for d in sorted(kok.iterdir(), reverse=True)[:8]:
                oz = O.json_oku(d / "ozet.json")
                if oz:
                    isler.append({"id": d.name, **oz})
        return jsonify(varsayilan=TP.VARSAYILAN, yontemler=list(TP.YONTEMLER.items()), kamera_modelleri=list(TP.KAMERA_MODELLERI.items()),
                       surum=TP.SURUM, kod_klasoru=str(BASE), etiket_klasor=str(CFG["labels"]), siniflar=read_classes(),
                       calisan=TAKIP["id"] if TAKIP["proc"] is not None else None, isler=isler)


@app.post("/api/takip/etiket_tara")
def takip_etiket_tara():
    """Etiket klasörünü SALT OKUNUR tarar: hangi ön eklerle kaç etiket var. Gövde: {"klasor": "...", "vid": "..."}."""
    v = request.get_json(force=True) or {}
    klasor = takip_yol(v.get("klasor"))
    if not klasor.is_dir():
        return jsonify(error=f"Klasör bulunamadı: {klasor}"), 400
    with KILIT:
        haric = takip_model_etiketleri() if klasor.resolve() == Path(CFG["labels"]).resolve() else set()
    onekler = TP.tarama_ozeti(TP.etiketleri_tara(klasor), haric)
    adlar = {o["onek"] for o in onekler}
    onerilen = None
    if v.get("vid"):   # kopyalanan videoda dosya adı 'girdi.mp4' olur; hem kopyanın hem özgün adın ön ekini dene
        meta = O.json_oku(video_dizini(_video_id(v["vid"])) / "meta.json") or {}
        onerilen = next((a for a in (TP.onek_temizle(meta.get("yol") or ""), TP.onek_temizle(meta.get("ad") or "")) if a in adlar), None)
        if onerilen is None and len(onekler) == 1:
            onerilen = onekler[0]["onek"]
    return jsonify(ok=True, onekler=onekler, onerilen=onerilen, toplam=sum(o["adet"] for o in onekler),
                   haric=sum(o["haric"] for o in onekler))


@app.post("/api/takip/baslat")
def takip_baslat():
    """Etiketli video önizleme işini ayrı bir süreçte başlatır.
    Gövde: {"vid", "etiket_klasor", "onek", "cikti_klasor", "model_etiketlerini_haric": true, "ayar": {...}}."""
    v = request.get_json(force=True) or {}
    with KILIT:
        takip_kontrol()
        if TAKIP["proc"] is not None:
            return jsonify(error="Bir takip önizleme işi sürüyor. Bitince ya da iptal edince dene."), 409
        meta = O.json_oku(video_dizini(_video_id(v.get("vid"))) / "meta.json") or {}
        if not Path(meta.get("yol", "")).is_file():
            return jsonify(error="Video dosyası bulunamadı."), 400
        klasor = takip_yol(v.get("etiket_klasor"))
        if not klasor.is_dir():
            return jsonify(error=f"Etiket klasörü bulunamadı: {klasor}"), 400
        try:
            ayar = takip_ayar_temizle(v.get("ayar"))
        except ValueError as e:
            return jsonify(error=str(e)), 400
        temel = time.strftime("%Y%m%d-%H%M%S")
        jid, say = temel, 1
        while takip_dizini(jid).exists():
            say += 1
            jid = f"{temel}-{say}"
        d = takip_dizini(jid)
        cikti = takip_yol(v.get("cikti_klasor")) if str(v.get("cikti_klasor") or "").strip() else d / "output"
        cr = cikti.resolve()
        for yasak, ad in ((klasor, "etiket klasörünün"), (CFG["labels"], "etiket klasörünün"), (CFG["images"], "veri setinin (images)")):
            yr = Path(yasak).resolve()
            if cr == yr or yr in cr.parents:
                return jsonify(error=f"Çıktı klasörü {ad} içinde olamaz; bu özellik oraya hiçbir şey yazmaz."), 400
        d.mkdir(parents=True, exist_ok=True)
        haric = []
        if v.get("model_etiketlerini_haric", True) and klasor.resolve() == Path(CFG["labels"]).resolve():
            haric = sorted(takip_model_etiketleri())   # yalnızca senin onayladığın/kaydettiğin etiketler referans olur
        job = {"is_dizini": str(d), "cikti": str(cikti), "video": meta["yol"], "etiket_klasoru": str(klasor.resolve()),
               "onek": str(v.get("onek") or "").strip(), "siniflar": read_classes(), "ayar": ayar, "haric_stemler": haric}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", str(BASE / "takip_onizleme.py"), "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        TAKIP.update(proc=proc, id=jid, log=log, baslangic=time.time())
    return jsonify(ok=True, id=jid, cikti=str(cikti))


@app.post("/api/takip/iptal")
def takip_iptal():
    with KILIT:
        if TAKIP["proc"] is not None:
            (takip_dizini(TAKIP["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


@app.get("/api/takip/durum")
def takip_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not takip_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = takip_dizini(jid)
    with KILIT:
        takip_kontrol()
        calisiyor = TAKIP["proc"] is not None and TAKIP["id"] == jid
    is_ = O.json_oku(d / "is.json", {}) or {}
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   video=is_.get("video"), cikti=is_.get("cikti"), etiket_klasoru=is_.get("etiket_klasoru"),
                   ayar={**TP.VARSAYILAN, **is_.get("ayar", {})})


@app.get("/api/takip/<jid>/dosya/<path:ad>")
def takip_dosya(jid, ad):
    """Çıktı dosyaları (yalnızca izin verilen üç ad). ?indir=1 ile indirme olarak gönderilir."""
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not TAKIP_DOSYA.match(ad):
        abort(404)
    kok = Path((O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("cikti", ""))
    yol = kok / ad
    if not kok.is_dir() or not yol.is_file():
        abort(404)
    mime = {".mp4": "video/mp4", ".json": "application/json", ".txt": "text/plain; charset=utf-8"}[yol.suffix]
    return send_file(yol, conditional=True, mimetype=mime, as_attachment=bool(request.args.get("indir")), download_name=yol.name)


# ================================================================ v4.7: modeller (kendi best.pt'n + mAP)
# Kütüphaneye ekleme eğitim turu BAŞLATMAZ, etiketsiz kareleri tahmin etmez, etiket/veri setine dokunmaz.
@app.get("/modeller")
def modeller_sayfasi():
    return redirect("/model")


@app.get("/api/modeller")
def modeller_bilgi():
    with KILIT:
        turlar = model_listesi()
        test = len(DURUM.get("test", []))
    return jsonify(kutuphane=MK.listele(calisma("modeller")), turlar=turlar, siniflar=read_classes(), test_kare=test)


@app.post("/api/modeller/ekle")
def modeller_ekle():
    v = request.get_json(force=True) or {}
    try:
        imgsz = int(v["imgsz"]) if str(v.get("imgsz") or "").strip() else None
        genislik = int(v["genislik"]) if str(v.get("genislik") or "").strip() else None
        if imgsz is not None and not 320 <= imgsz <= 1920:
            raise ValueError("imgsz 320 ile 1920 arasında olmalı.")
        if genislik and not 320 <= genislik <= 8000:
            raise ValueError("Genişlik 320 ile 8000 arasında olmalı (küçültme yoksa 0).")
        meta = MK.ekle(calisma("modeller"), v.get("yol", ""), v.get("ad"), str(v.get("kosu") or "").strip().strip('"') or None,
                       imgsz, genislik, read_classes())
    except (ValueError, KeyError) as e:
        return jsonify(error=str(e)), 400
    except OSError as e:
        return jsonify(error=f"Dosya kopyalanamadı: {e}"), 400
    return jsonify(ok=True, model=meta)


@app.post("/api/modeller/sil")
def modeller_sil():
    try:
        MK.sil(calisma("modeller"), (request.get_json(force=True) or {}).get("kimlik"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


# ================================================================ v4.7: video araçları (bölme, kareye bölme)
# Etiket klasörüne ve veri setine (images) yazmaz: çıktı yolu oralardaysa reddedilir. CPU ile çalışır.
ARAC = {"proc": None, "id": None, "log": None}


@app.get("/video-araclari")
def video_araclari_sayfasi():
    return send_from_directory(app.static_folder, "video_araclari.html")


def arac_dizini(jid=None):
    kok = calisma("araclar", "isler")
    return kok / jid if jid else kok


def arac_kontrol():
    p = ARAC["proc"]
    if p is None or p.poll() is None:
        return
    try:
        ARAC["log"].close()
    except Exception:  # noqa: BLE001
        pass
    d = arac_dizini(ARAC["id"])
    if not (d / "sonuc.json").exists():
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı (kod {p.returncode})."})
    ARAC.update(proc=None, id=None, log=None)


def _yasak_yol_mu(yol):
    yr = Path(yol).resolve()
    for k, ad in ((CFG["labels"], "etiket klasörünün"), (CFG["images"], "veri setinin (images)")):
        kr = Path(k).resolve()
        if yr == kr or kr in yr.parents:
            return f"Çıktı {ad} içinde olamaz: bu araç etiketlere ve veri setine dokunmaz."
    return None


@app.post("/api/arac/video_bilgi")
def arac_video_bilgi():
    yol = takip_yol((request.get_json(force=True) or {}).get("yol"))
    if not yol.is_file():
        return jsonify(error=f"Video bulunamadı: {yol}"), 400
    try:
        b = VA.video_bilgisi(yol)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, **b, ad=yol.name, onek=VA.onek_yap(yol.name), klasor=str(yol.parent))


@app.post("/api/arac/baslat")
def arac_baslat():
    """Gövde: {"islem": "bol" | "kare", "video", "cikti", "baslangic", "bitis", "hassas", "aralik", "bicim", "kalite", "onek",
    "uzerine_yaz"}. bol: cikti dosya yolu (.mp4/.mov/.mkv); kare: cikti klasör."""
    v = request.get_json(force=True) or {}
    islem = v.get("islem")
    if islem not in ("bol", "kare"):
        return jsonify(error="islem 'bol' ya da 'kare' olmalı."), 400
    video, cikti = takip_yol(v.get("video")), takip_yol(v.get("cikti"))
    if not video.is_file():
        return jsonify(error=f"Video bulunamadı: {video}"), 400
    if not str(v.get("cikti") or "").strip():
        return jsonify(error="Çıktı yolunu yaz."), 400
    hata = _yasak_yol_mu(cikti)
    if hata:
        return jsonify(error=hata), 400
    try:
        bas = float(v.get("baslangic") or 0)
        bit = float(v["bitis"]) if str(v.get("bitis") or "").strip() else None
        aralik = int(v.get("aralik") or 1)
        kalite = int(v.get("kalite") or 95)
    except (TypeError, ValueError):
        return jsonify(error="Başlangıç, bitiş, aralık ve kalite sayı olmalı."), 400
    if bas < 0 or (bit is not None and bit <= bas) or aralik < 1 or not 1 <= kalite <= 100:
        return jsonify(error="Bitiş başlangıçtan sonra, aralık en az 1, kalite 1-100 olmalı."), 400
    if islem == "bol":
        if cikti.suffix.lower() not in (".mp4", ".mov", ".mkv", ".avi"):
            return jsonify(error="Çıktı bir video dosyası olmalı (ör. C:\\...\\parca.mp4)."), 400
        if cikti.resolve() == video.resolve():
            return jsonify(error="Çıktı, girdi videosunun üstüne yazılamaz."), 400
        if cikti.exists() and not v.get("uzerine_yaz"):
            return jsonify(error="Bu adda bir dosya var. Başka ad ver ya da 'üzerine yaz'ı işaretle.", var=True), 409
    else:
        if cikti.exists() and not cikti.is_dir():
            return jsonify(error="Kare çıktısı bir klasör olmalı."), 400
        if cikti.is_dir() and any(cikti.iterdir()) and not v.get("uzerine_yaz"):
            return jsonify(error="Klasör boş değil. Boş bir klasör ver ya da 'devam et'i işaretle (aynı adlı kareler yenilenir).", var=True), 409
    with KILIT:
        arac_kontrol()
        if ARAC["proc"] is not None:
            return jsonify(error="Bir video aracı işi sürüyor. Bitince ya da iptal edince dene."), 409
        temel = time.strftime("%Y%m%d-%H%M%S")
        jid, say = temel, 1
        while arac_dizini(jid).exists():
            say += 1
            jid = f"{temel}-{say}"
        d = arac_dizini(jid)
        d.mkdir(parents=True, exist_ok=True)
        job = {"is_dizini": str(d), "islem": islem, "video": str(video), "cikti": str(cikti), "baslangic": bas, "bitis": bit,
               "hassas": bool(v.get("hassas")), "aralik": aralik, "bicim": "png" if v.get("bicim") == "png" else "jpg",
               "kalite": kalite, "onek": (re.sub(r"[^A-Za-z0-9_.-]+", "_", str(v.get("onek") or "")) or None)}
        O.json_yaz(d / "is.json", job)
        log = open(d / "log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", str(BASE / "video_araclari.py"), "--is", str(d / "is.json")],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        ARAC.update(proc=proc, id=jid, log=log)
    return jsonify(ok=True, id=jid)


@app.post("/api/arac/iptal")
def arac_iptal():
    with KILIT:
        if ARAC["proc"] is not None:
            (arac_dizini(ARAC["id"]) / "iptal.bayrak").write_text("1", encoding="utf-8")
    return jsonify(ok=True)


@app.get("/api/arac/durum")
def arac_durum():
    jid = request.args.get("id", "")
    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not arac_dizini(jid).is_dir():
        return jsonify(error="İş bulunamadı."), 404
    d = arac_dizini(jid)
    with KILIT:
        arac_kontrol()
        calisiyor = ARAC["proc"] is not None and ARAC["id"] == jid
    return jsonify(calisiyor=calisiyor, ilerleme=O.json_oku(d / "durum.json"), sonuc=O.json_oku(d / "sonuc.json"),
                   is_=O.json_oku(d / "is.json"))


# ================================================================ v4.7: takip önizleme, kıyaslanan kareler
_KIYAS = {}   # iş -> {(kare, iz): satır}  (bbox_hareketleri.json bir kez okunur)


def _kiyas_satirlari(jid):
    if jid not in _KIYAS:
        kok = Path((O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("cikti", ""))
        j = O.json_oku(kok / "analiz" / "bbox_hareketleri.json", {}) or {}
        _KIYAS.clear()   # bellekte tek iş tut
        _KIYAS[jid] = {"satirlar": {(r["kare"], r["iz"]): r for r in j.get("satirlar", [])},
                       "kare_boyutu": j.get("kare_boyutu_px"), "orijinal": j.get("orijinal_boyut_px")}
    return _KIYAS[jid]


def _video_karesi(yol, no):
    import cv2

    cap = cv2.VideoCapture(str(yol))
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(no))
    ok, img = cap.read()
    cap.release()
    return img if ok else None


@app.get("/api/takip/<jid>/kiyas.jpg")
def takip_kiyas_resmi(jid):
    """Bir takip kararında kıyaslanan iki bölgeden biri. ?kare=N&iz=K&taraf=ref|simdi.
    ref: referans (etiketli) karede etiket kutusu; simdi: N. karede taşınan kutu. Kutunun çevresi de gösterilir."""
    import cv2

    if not re.fullmatch(r"[0-9-]{8,24}", jid) or not takip_dizini(jid).is_dir():
        abort(404)
    try:
        kare, iz = int(request.args["kare"]), int(request.args["iz"])
    except (KeyError, ValueError):
        abort(400)
    taraf = request.args.get("taraf", "simdi")
    veri = _kiyas_satirlari(jid)
    r = veri["satirlar"].get((kare, iz))
    if r is None:
        abort(404)
    kutu = r.get("ref_kutu_px") if taraf == "ref" else (r.get("kutu_px") or r.get("tasinan_px"))
    no = r["referans_kare"] if taraf == "ref" else kare
    if not kutu:
        abort(404)
    video = (O.json_oku(takip_dizini(jid) / "is.json", {}) or {}).get("video")
    img = _video_karesi(video, no)
    if img is None:
        abort(404)
    kb = veri.get("kare_boyutu") or [img.shape[1], img.shape[0]]
    o = img.shape[1] / float(kb[0] or img.shape[1])            # analiz pikseli -> orijinal piksel
    x1, y1, x2, y2 = [v * o for v in kutu]
    w, h = x2 - x1, y2 - y1
    pay = max(w, h) * 1.5 + 40 * o
    cx1, cy1 = max(0, int(x1 - pay)), max(0, int(y1 - pay))
    cx2, cy2 = min(img.shape[1], int(x2 + pay)), min(img.shape[0], int(y2 + pay))
    parca = img[cy1:cy2, cx1:cx2].copy()
    renk = (60, 200, 60) if taraf == "ref" else ((0, 150, 255) if r.get("gosterildi") else (80, 80, 230))
    k = 360.0 / max(parca.shape[0], 1)
    parca = cv2.resize(parca, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR if k > 1 else cv2.INTER_AREA)
    p1 = (int((x1 - cx1) * k), int((y1 - cy1) * k))
    p2 = (int((x2 - cx1) * k), int((y2 - cy1) * k))
    if taraf == "ref":
        cv2.rectangle(parca, p1, p2, renk, 2)
    else:
        TP.kesikli_dikdortgen(parca, p1, p2, renk, 2, parca=7)
    ok, buf = cv2.imencode(".jpg", parca, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return app.response_class(buf.tobytes(), mimetype="image/jpeg")


# ================================================================ tur raporu (v4.2)
@app.get("/rapor")
def rapor_sayfasi():
    return redirect("/?tab=egitim#egitim-sonuclari")


@app.get("/api/rapor")
def rapor():
    with KILIT:
        return jsonify(turlar=DURUM.get("turlar", []), egitim_ozeti=EGECMISI.ozet(egitim_kayitlari()), siniflar=read_classes(), bolum=veri_bolumu(ayarlar_oku()),
                       ayarlar={k: ayarlar_oku()[k] for k in ("conf_on_etiket", "model", "tur_epoch", "ilk_epoch")})


# ================================================================ açıklanabilirlik (v4.2)
_BOYUT = {"zaman": 0.0, "dizin": {}}
BOYUT_ORNEK_KARE = 600        # boyut dağılımı için en çok bu kadar etiketli kare okunur
ACIKLAMA_ORNEK = 3            # aynı sınıftan gösterilecek benzer örnek sayısı


def boyut_dizini():
    """Etiketli (kullanıcı onaylı) kutuların sınıf başına boyutları: {"1": [(kare, x1, y1, x2, y2), ...]}.
    'Bu kutu neden taşıt?' açıklamasında boyut kanıtı ve benzer örnekler için. Bir dakika önbellekte tutulur."""
    if time.time() - _BOYUT["zaman"] < 60:
        return _BOYUT["dizin"]
    kume = etiketli_kume() - model_etiket_kokleri()
    adlar = [a for a in goruntu_adlari() if Path(a).stem in kume and rol(a) != "test"][-BOYUT_ORNEK_KARE:]
    dizin, boyut_onb = {}, {}
    for a in adlar:
        try:
            W, H = boyut_onb.get("son") or O.goruntu_boyutu(find_image(a))
        except Exception:  # noqa: BLE001
            continue
        boyut_onb["son"] = (W, H)   # aynı videodan gelen kareler aynı boyuttadır
        for c, cx, cy, w, h in O.etiket_oku(label_path(a)):
            dizin.setdefault(str(int(c)), []).append((a, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H))
    _BOYUT.update(zaman=time.time(), dizin=dizin)
    return dizin


def _iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    kes = ix * iy
    bir = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kes
    return kes / bir if bir > 0 else 0.0


def _kare_kutulari(ad, esik):
    """Bir karenin kutuları ve kaynağı: kullanıcının etiketi varsa o (gerçek), yoksa modelin önerisi."""
    kume = etiketli_kume() - model_etiket_kokleri()
    if Path(ad).stem in kume:
        try:
            W, H = O.goruntu_boyutu(find_image(ad))
        except Exception:  # noqa: BLE001
            return [], None
        return [((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H, int(c), None)
                for c, cx, cy, w, h in O.etiket_oku(label_path(ad))], "etiket"
    t = DURUM.get("tahmin")
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(ad).stem + ".json")) if t else None
    if not veri:
        return [], None
    return [(k[0], k[1], k[2], k[3], int(k[4]), k[5]) for k in oneri_kutulari(veri, ayarlar_oku()) if k[5] >= esik], "model"


@app.get("/api/acikla/<path:name>")
def acikla(name):
    """Seçili kutu için 'neden bu sınıf?' açıklaması. Modelin içine bakan (ısı haritası gibi) yöntemler ekran kartı
    gerektirir; burada modelin kararını destekleyen ya da çelişen GÖZLENEBİLİR kanıtlar toplanır:
      1) güven (kalibre ve ham), aynı yerde başka sınıf adayı var mı (sınıf rekabeti),
      2) boyut ve en-boy oranı etiketli verideki sınıflara uyuyor mu (dağılım kanıtı),
      3) önceki ve sonraki karede aynı yerde ne var (zamansal kanıt; kullanıcının etiketi varsa en güçlü kanıt),
      4) etiketli verideki en benzer örnekler (örneğe dayalı açıklama; Kim vd., Examples are not enough, NeurIPS 2016;
         Chen vd., This Looks Like That, NeurIPS 2019)."""
    try:
        kutu = [float(request.args[k]) for k in ("x1", "y1", "x2", "y2")]
        cls = int(request.args.get("cls", 0))
    except (KeyError, ValueError):
        return jsonify(error="Kutu koordinatları eksik."), 400
    with KILIT:
        ayar = ayarlar_oku()
        siniflar = read_classes()
        t = DURUM.get("tahmin")
        adlar = goruntu_adlari()
    esik = float(ayar["conf_on_etiket"])
    ad = lambda c: siniflar[c] if 0 <= c < len(siniflar) else f"sınıf {c}"   # noqa: E731
    kanit, oz = [], {}
    # 1) modelin bu kutu hakkındaki görüşü ve sınıf rekabeti
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(name).stem + ".json")) if t else None
    if request.args.get("norm") == "1":
        # İstemci 640px önizleme gördüğü için kutuyu normalize (0-1) gönderir; karşılaştırma özgün piksel uzayında yapılır
        if veri and veri.get("w"):
            W0, H0 = veri["w"], veri["h"]
        else:
            try:
                W0, H0 = O.goruntu_boyutu(find_image(name))
            except Exception:  # noqa: BLE001
                W0 = H0 = 1
        kutu = [kutu[0] * W0, kutu[1] * H0, kutu[2] * W0, kutu[3] * H0]
    adaylar = oneri_kutulari(veri, ayar) if veri else []
    ayni = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) == cls]
    en = max(ayni, key=lambda x: x[1], default=(None, 0.0))
    if en[0] is not None and en[1] >= 0.5:
        k = en[0]
        oz["guven"] = k[5]
        metin = f"Model bu kutuya {k[5]:.2f} güvenle {ad(cls)} dedi" + (f" (ham güven {k[7]:.2f}, kalibrasyondan önce)" if len(k) > 7 else "") + "."
        kanit.append({"yon": "+" if k[5] >= esik else "-", "metin": metin})
        if len(k) > 6:
            kanit.append({"yon": "+" if k[6] >= 0.7 else ("-" if k[6] < 0.55 else "·"),
                          "metin": f"Modelin kendi etiketine güveni (kalite puanı) {k[6]:.2f}: "
                                   + ("yüksek" if k[6] >= 0.7 else "düşük" if k[6] < 0.55 else "orta") + "."})
    else:
        kanit.append({"yon": "·", "metin": f"Model bu konumda {ad(cls)} önermemişti; kutu senin ya da başka bir kaynaktan."})
    rakip = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) != cls and _iou(kutu, k) >= 0.3]
    if rakip:
        r_ = max(rakip, key=lambda x: x[0][5])[0]
        kanit.append({"yon": "-", "metin": f"Aynı yerde {ad(int(r_[4]))} adayı da var ({r_[5]:.2f} güven): model sınıf konusunda kararsız."})
    elif en[0] is not None:
        kanit.append({"yon": "+", "metin": "Aynı yerde başka sınıftan aday yok: model sınıf konusunda tereddüt etmiyor."})
    # 2) boyut kanıtı
    import numpy as np

    dizin = boyut_dizini()
    w, h = max(1.0, kutu[2] - kutu[0]), max(1.0, kutu[3] - kutu[1])
    kenar = (w * h) ** 0.5
    boyut = {}
    for c, kutular in dizin.items():
        if len(kutular) < 5:
            continue
        k_ = np.array([((b[3] - b[1]) * (b[4] - b[2])) ** 0.5 for b in kutular])
        sira = float((k_ <= kenar).mean())
        boyut[c] = {"p10": round(float(np.percentile(k_, 10))), "p90": round(float(np.percentile(k_, 90))),
                    "sira": round(sira, 2), "n": len(k_)}
    oz["boyut"] = {"kenar": round(kenar), "w": round(w), "h": round(h), "sinif": boyut}
    b_ = boyut.get(str(cls))
    if b_:
        uygun = b_["p10"] * 0.8 <= kenar <= b_["p90"] * 1.25
        kanit.append({"yon": "+" if uygun else "-",
                      "metin": f"Boyutu {round(w)}×{round(h)} px. Etiketli {ad(cls)} kutularının %80'i {b_['p10']}–{b_['p90']} px "
                               f"arasında: bu kutu {'bu aralığa uyuyor' if uygun else ('bunlardan çok küçük' if kenar < b_['p10'] else 'bunlardan çok büyük')}."})
    for c, b2 in boyut.items():
        if int(c) == cls:
            continue
        uygun2 = b2["p10"] * 0.8 <= kenar <= b2["p90"] * 1.25
        kanit.append({"yon": "-" if uygun2 else "+",
                      "metin": f"Etiketli {ad(int(c))} kutularının %80'i {b2['p10']}–{b2['p90']} px: bu kutu "
                               + ("o boyuta da uyuyor, boyut tek başına ayırt etmiyor." if uygun2 else f"{ad(int(c))} için {'çok küçük' if kenar < b2['p10'] else 'çok büyük'}.")})
    # 3) zamansal kanıt: önceki ve sonraki kare
    try:
        i = adlar.index(name)
    except ValueError:
        i = -1
    for yon_ad, j in (("Önceki", i - 1), ("Sonraki", i + 1)):
        if i < 0 or not 0 <= j < len(adlar):
            continue
        kutular, kaynak = _kare_kutulari(adlar[j], esik)
        if not kaynak:
            continue
        es = max(((k, _iou(kutu, k)) for k in kutular), key=lambda x: x[1], default=(None, 0.0))
        kim = "senin etiketinde" if kaynak == "etiket" else "modelin önerisinde"
        if es[0] is not None and es[1] >= 0.3:
            c2 = es[0][4]
            kanit.append({"yon": "+" if c2 == cls else "-",
                          "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} {ad(c2)} var."})
        else:
            kanit.append({"yon": "·", "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} bir şey yok (nesne hareket etmiş ya da yeni görünmüş olabilir)."})
    # 4) benzer örnekler
    def benzer(c, n):
        lw, lh = np.log(w), np.log(h)
        aday_ = [b for b in dizin.get(str(c), []) if b[0] != name]
        aday_.sort(key=lambda b: abs(np.log(max(1, b[3] - b[1])) - lw) + abs(np.log(max(1, b[4] - b[2])) - lh))
        return [{"ad": b[0], "kutu": [round(v) for v in b[1:]], "cls": c} for b in aday_[:n]]
    ornek = benzer(cls, ACIKLAMA_ORNEK)
    karsit = [x for c in dizin if int(c) != cls for x in benzer(int(c), 2)]
    lehte = sum(1 for k in kanit if k["yon"] == "+")
    aleyhte = sum(1 for k in kanit if k["yon"] == "-")
    ozet = (f"{lehte} kanıt {ad(cls)} lehine, {aleyhte} kanıt aleyhine. "
            + ("Model bu kararda tutarlı görünüyor." if aleyhte == 0 and lehte >= 2
               else "Bu kutuyu dikkatle kontrol et." if aleyhte >= lehte else "Kanıtların çoğu kararı destekliyor."))
    return jsonify(sinif=ad(cls), ozet=ozet, kanit=kanit, ornek=ornek, karsit=karsit, ayrinti=oz,
                   not_="Bu açıklama modelin iç hesabı değil, kararını destekleyen ya da çelişen gözlenebilir kanıtlardır.")


@app.get("/api/kirpinti/<path:name>")
def kirpinti(name):
    """Açıklamadaki örnekler için küçük kırpıntı (kutu çevresiyle). Resim yarı çözünürlükte çözülür (hızlı)."""
    import cv2

    try:
        x1, y1, x2, y2 = (float(request.args[k]) for k in ("x1", "y1", "x2", "y2"))
    except (KeyError, ValueError):
        abort(400)
    veri = np.fromfile(str(find_image(name)), dtype=np.uint8)
    img = cv2.imdecode(veri, cv2.IMREAD_REDUCED_COLOR_2)
    if img is None:
        abort(404)
    x1, y1, x2, y2 = x1 / 2, y1 / 2, x2 / 2, y2 / 2
    pw, ph = max(12, (x2 - x1) * 0.5), max(12, (y2 - y1) * 0.5)
    H, W = img.shape[:2]
    a, b = int(max(0, x1 - pw)), int(max(0, y1 - ph))
    c, d = int(min(W, x2 + pw)), int(min(H, y2 + ph))
    kesit = img[b:d, a:c].copy()
    cv2.rectangle(kesit, (int(x1 - a), int(y1 - b)), (int(x2 - a), int(y2 - b)), (60, 200, 255), 1)
    olcek = 120 / max(1, kesit.shape[0])
    kesit = cv2.resize(kesit, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA if olcek < 1 else cv2.INTER_LINEAR)
    ok, jpg = cv2.imencode(".jpg", kesit, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return Response(jpg.tobytes(), mimetype="image/jpeg", headers={"Cache-Control": "max-age=86400"})


# ================================================================ etiketçi uçları (v4.0)
_EKIP = {"anahtar": None, "sonuc": {}}


def etiketci_istatistik():
    """emek.jsonl'dan kişi başına: kare sayısı, kare başına ortanca süre, model önerisini değiştirme oranı.
    Değiştirme oranı = (silinen + düzeltilen + sınıfı değişen) / modelin önerdiği kutu; yalnızca model önerili
    karelerde. Bir kişinin oranı diğerlerinden çok farklıysa o kişi ya modelin hatasını çok iyi yakalıyor ya
    da kuralları farklı uyguluyor: tutarlılık raporuyla birlikte okunmalı."""
    try:
        st = calisma("emek.jsonl").stat()
        anahtar = (st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if _EKIP["anahtar"] == anahtar:
        return _EKIP["sonuc"]
    kisi = {}
    for kayit in emek_kayitlari():
        kim = kayit.get("kim") or E.YONETICI
        k = kisi.setdefault(kim, {"kare": 0, "sure": [], "degisen": 0, "onerilen": 0})
        k["kare"] += 1
        if isinstance(kayit.get("sure_sn"), (int, float)):
            k["sure"].append(kayit["sure_sn"])
        if kayit.get("kaynak") in ("model", "oneri") and kayit.get("ilk_kutu"):
            k["onerilen"] += int(kayit["ilk_kutu"])
            k["degisen"] += sum(int(kayit.get(a) or 0) for a in ("silinen", "duzeltilen", "sinif_degisen"))
    sonuc = {kim: {"kare": v["kare"], "sure_sn": round(statistics.median(v["sure"]), 1) if v["sure"] else None,
                   "degistirme": round(v["degisen"] / v["onerilen"], 3) if v["onerilen"] else None}
             for kim, v in kisi.items()}
    _EKIP.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def _asil_kutular(kare):
    lp = label_path(kare)
    if not lp.exists():
        return []
    return [{"cls": c, "cx": cx, "cy": cy, "w": w, "h": h} for c, cx, cy, w, h in O.etiket_oku(lp)]


def etiket_linki(anahtar):
    kok = TN.DURUM.get("adres") or CFG.get("public_url") or f"http://127.0.0.1:{CFG.get('port', 5000)}"
    return f"{kok}/?anahtar={anahtar}"


def etiketci_paneli():
    """Yönetici panelindeki 'Etiketçiler' bölümünün verisi (sunucu kilidi tutulurken çağrılır)."""
    depo = CFG.get("etiketci")
    if not depo:
        return None
    ist = etiketci_istatistik()
    satir = []
    for anahtar, e in (depo.veri.get("etiketciler") or {}).items():
        ad = str((e or {}).get("ad") or anahtar)
        acik = []
        for k, v in (depo.rez.items() if hasattr(depo, "rez") else []):
            if isinstance(v, (tuple, list)) and len(v) >= 1 and v[0] == anahtar:
                acik.append(k)
        satir.append({"anahtar": anahtar, "ad": ad, "aktif": (e or {}).get("aktif", False),
                      "yetki": depo.yetki(anahtar),
                      "bekleyen": sum(v["kim"] == anahtar for v in depo.veri["inceleme"].values()),
                      "link": etiket_linki(anahtar),
                      "son_gorulme": (e or {}).get("son_gorulme"),
                      "acik_kare": acik[0] if acik else None,
                      **ist.get(anahtar, {"kare": 0, "sure_sn": None, "degistirme": None})})
    try:
        satir.sort(key=lambda r: str(r.get("ad", "")).lower())
    except Exception:  # noqa: BLE001
        pass
    try:
        tutarlilik = depo.tutarlilik(_asil_kutular)
    except Exception:  # noqa: BLE001
        tutarlilik = None
    return {"tunel": dict(TN.DURUM), "public_url": CFG.get("public_url"),
            "inceleme": [{"ad": ad, "kim": depo.ad(v["kim"]), "zaman": v["zaman"]}
                         for ad, v in sorted(depo.veri["inceleme"].items())],
            "etiketciler": satir, "yonetici": ist.get(E.YONETICI),
            "tutarlilik": tutarlilik, "ikili_oran": E.IKILI_ORAN}


@app.post("/api/etiketci_ekle")
def etiketci_ekle():
    if not CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(force=True) or {}
    ad, yetki = v.get("ad", ""), v.get("yetki", "inceleme")
    try:
        anahtar = CFG["etiketci"].ekle(ad, yetki)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, anahtar=anahtar, link=etiket_linki(anahtar))


@app.post("/api/etiketci_incele")
def etiketci_incele():
    if not CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(silent=True) or {}
    ad, karar = v.get("ad"), v.get("karar")
    if karar not in ("onayla", "reddet") or not isinstance(ad, str):
        return jsonify(error="Geçersiz inceleme isteği."), 400
    depo = CFG["etiketci"]
    with KILIT, depo.kilit:
        kayit = depo.veri["inceleme"].get(ad)
        if not kayit:
            return jsonify(error="İnceleme kaydı bulunamadı."), 404
        try:
            p = find_image(ad)
        except (OSError, ValueError):
            return jsonify(error="Görüntü bulunamadı."), 404
        hedef = label_path(p)
        if karar == "onayla":
            import hashlib
            temel = kayit.get("temel")
            if hedef.exists() and (not temel or hashlib.sha256(hedef.read_bytes()).hexdigest() != temel):
                return jsonify(error="Ana etiket zaten var. Çakışmayı çözmeden üzerine yazılamaz."), 409
            kaynak = depo.inceleme_yolu(ad)
            if not kaynak.is_file():
                return jsonify(error="İnceleme etiketi dosyası bulunamadı."), 404
            O.metin_yaz(hedef, kaynak.read_text(encoding="utf-8"))
            depo.sahip_yaz(ad, kayit["kim"])
            if ad in DURUM.get("model_etiket", []):
                DURUM["model_etiket"] = [a for a in DURUM["model_etiket"] if a != ad]
                durum_yaz()
            etiket_degisti()
        depo.inceleme_sil(ad)
    return jsonify(ok=True, karar=karar)


@app.get("/api/etiketci_incele/<path:ad>")
def etiketci_incele_oku(ad):
    depo = CFG.get("etiketci")
    if not depo or ad not in depo.veri["inceleme"]:
        return jsonify(error="İnceleme kaydı bulunamadı."), 404
    try:
        find_image(ad)
        kutular = [{"cls": c, "cx": cx, "cy": cy, "w": w, "h": h}
                   for c, cx, cy, w, h in O.etiket_oku(depo.inceleme_yolu(ad))]
    except (OSError, ValueError):
        return jsonify(error="İnceleme dosyası okunamadı."), 404
    return jsonify(ad=ad, kutular=kutular, siniflar=read_classes())


@app.post("/api/etiketci_erisim")
def etiketci_erisim():
    if not CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    v = request.get_json(force=True) or {}
    try:
        CFG["etiketci"].aktiflik(v.get("anahtar"), bool(v.get("aktif")))
    except KeyError:
        return jsonify(error="Etiketçi bulunamadı."), 404
    return jsonify(ok=True)


@app.get("/api/etiketci_ben")
def etiketci_ben():
    """Etiketçinin kendi özeti: kaç kare etiketledi, tutarlılık karelerinden kaç tane yaptı."""
    if not CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    k = g.kim
    depo = CFG["etiketci"]
    benim = [a for a, v in depo.veri["sahip"].items() if v["kim"] == k["anahtar"]]
    bekleyen = [a for a, v in depo.veri["inceleme"].items() if v["kim"] == k["anahtar"]]
    return jsonify(ad=k["ad"], rol=k["rol"], yetki=depo.yetki(k["anahtar"]), kare=len(benim), bekleyen=len(bekleyen))


@app.post("/api/etiketci_birak")
def etiketci_birak():
    """Sayfa kapanınca açık karenin ayırmasını kaldırır (tarayıcı sendBeacon ile çağırır)."""
    if not CFG.get("etiketci"):
        return jsonify(ok=True)
    CFG["etiketci"].birak(g.kim["anahtar"])
    return jsonify(ok=True)


@app.get("/api/etiketci_zip")
def etiketci_zip():
    """Kişinin etiketlediği kareler (resim + YOLO .txt + classes.txt) tek zip dosyasında. Resimler yeniden
    sıkıştırılmaz (ZIP_STORED): kalite kaybı yok, hazırlaması hızlı. Tarayıcısı klasöre doğrudan yazamayanlar için."""
    if not CFG.get("etiketci"):
        return jsonify(error="Veri kümesi seçilmemiş."), 400
    import zipfile

    k = g.kim
    depo = CFG["etiketci"]
    kareler = sorted(set(a for a, v in depo.veri["sahip"].items() if v["kim"] == k["anahtar"])
                    | set(a for a, v in depo.veri["inceleme"].items() if v["kim"] == k["anahtar"]))
    if not kareler:
        return jsonify(error="Henüz etiketlediğin kare yok."), 404
    klasor = calisma("indir")
    klasor.mkdir(exist_ok=True)
    yol = klasor / f"{E._sade(k['ad'])}.zip"
    kok = f"etiketler_{E._sade(k['ad'])}"
    siniflar = read_classes()
    yaml = "path: .\ntrain: images\nval: images\nnames:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(siniflar))
    with zipfile.ZipFile(yol, "w", zipfile.ZIP_STORED) as z:
        # Açınca tek klasör çıkar: images/ (resimler), labels/ (YOLO .txt), classes.txt, data.yaml.
        # Bu, Ultralytics'in doğrudan eğitebileceği standart YOLO düzenidir.
        z.writestr(f"{kok}/classes.txt", "\n".join(siniflar) + "\n")
        z.writestr(f"{kok}/data.yaml", yaml)
        for a in kareler:
            try:
                z.write(find_image(a), f"{kok}/images/{a}")
                kaynak = (depo.inceleme_yolu(a) if a in depo.veri["inceleme"] else label_path(a))
                z.write(kaynak, f"{kok}/labels/{Path(a).stem}.txt")
            except (OSError, Exception):  # noqa: BLE001  - silinmiş kare zip'i durdurmasın
                continue
    return send_file(yol, as_attachment=True, download_name=f"etiketlerim_{E._sade(k['ad'])}.zip")


# ================================================================ kılavuz ve analiz (v3.6)
@app.get("/kilavuz")
def kilavuz_sayfasi():
    return send_from_directory(app.static_folder, "kilavuz.html")


def _tur_dizini(tur):
    return calisma("turlar", f"tur_{int(tur):03d}")


def analiz_durumu():
    """Kılavuz için test tahmini işinin durumu (sunucu kilidi tutulurken çağrılır)."""
    if ANALIZ["proc"] is not None:
        d = O.json_oku(calisma("analiz_durumu.json"), {}) or {}
        return {"calisiyor": True, "tur": ANALIZ["tur"], "ilerleme": d.get("ilerleme"), "mesaj": d.get("mesaj", "Başlatılıyor"),
                "gecen_sn": round(time.time() - ANALIZ["baslangic"])}
    return {"calisiyor": False, "hata": ANALIZ["hata"]}


def analiz_kontrol():
    p = ANALIZ["proc"]
    if p is None or p.poll() is None:
        return
    try:
        ANALIZ["log"].close()
    except Exception:  # noqa: BLE001
        pass
    sonuc = O.json_oku(_tur_dizini(ANALIZ["tur"]) / "analiz_sonuc.json", {}) or {}
    ANALIZ["hata"] = None if sonuc.get("durum") == "tamam" else (sonuc.get("mesaj") or f"Analiz süreci kapandı (kod {p.returncode}).")
    print(f"[Kılavuz] Tur {ANALIZ['tur']} test tahmini: {sonuc.get('durum', 'hata')}")
    ANALIZ.update(proc=None, log=None)


@app.post("/api/analiz_hazirla")
def analiz_hazirla():
    """Eski (v3.5) turlarda test tahminleri saklanmıyordu: son modelle test karelerini bir kez tahmin eder.
    Kısa sürer (40 karede yaklaşık 1-2 dakika); eğitim sürerken çalışmaz."""
    with KILIT:
        if IS["proc"] is not None:
            return jsonify(error="Eğitim sürerken yapılamaz; tur bitince tekrar dene."), 409
        if ANALIZ["proc"] is not None:
            return jsonify(ok=True, mesaj="Zaten hazırlanıyor.")
        if VIDEO["proc"] is not None or VE["proc"] is not None:
            return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince tekrar dene."), 409
        sb = DURUM.get("son_basarili")
        if not sb or not Path(sb.get("agirlik", "")).exists():
            return jsonify(error="Eğitilmiş model bulunamadı. Önce bir tur eğit."), 400
        kume = etiketli_kume() - model_etiket_kokleri()
        test = [a for a in DURUM.get("test", []) if Path(a).stem in kume]
        if not test:
            return jsonify(error="Test setinde etiketli kare yok."), 400
        tur = int(sb["tur"])
        tdir = _tur_dizini(tur)
        tdir.mkdir(parents=True, exist_ok=True)
        for f in (calisma("analiz_durumu.json"), calisma("analiz_iptal.bayrak"), tdir / "analiz_sonuc.json"):
            f.unlink(missing_ok=True)
        ayar = ayarlar_oku()
        eski_is = O.json_oku(tdir / "is.json", {}) or {}
        job = {"tur": tur, "cikti": str(tdir), "durum_dosyasi": str(calisma("analiz_durumu.json")),
               "dogrulama": [a for a in eski_is.get("dogrulama", []) if Path(a).stem in kume],
               "iptal_dosyasi": str(calisma("analiz_iptal.bayrak")), "images": str(CFG["images"]),
               "labels": str(CFG["labels"]), "siniflar": read_classes(), "ayarlar": {**ayar, "parca": sb.get("parca", ayar["parca"])},
               "test": test, "agirlik": sb["agirlik"]}
        O.json_yaz(calisma("analiz_is.json"), job)
        log = open(tdir / "analiz_log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", str(BASE / "egitim.py"), "--analiz", str(calisma("analiz_is.json"))],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        ANALIZ.update(proc=proc, tur=tur, log=log, baslangic=time.time(), hata=None)
    return jsonify(ok=True, mesaj=f"Tur {tur} modeliyle test kareleri tahmin ediliyor.")


def _analiz_hesapla(tur, temiz, ayar, siniflar):
    """test_tahmin.json + güncel test etiketlerinden ayrıntılı ölçüm. Etiket ya da ayar değişmedikçe önbellekten."""
    yol = _tur_dizini(tur) / "test_tahmin.json"
    try:
        st = yol.stat()
    except OSError:
        return None
    veri = O.json_oku(yol, {}) or {}
    kareler = veri.get("kareler", {})
    imza = []
    for ad in kareler:
        try:
            imza.append(label_path(ad).stat().st_mtime_ns)
        except OSError:
            imza.append(0)
    nc = len(siniflar)
    conf = float(ayar["conf_on_etiket"])
    kal_veri = O.json_oku(_tur_dizini(tur) / "kalibrasyon.json", {}) or {}
    kal = K.SinifKalibratoru.sozlukten(kal_veri.get("kalibrator")) if kal_veri.get("uygulandi") else None
    anahtar = (tur, temiz, st.st_mtime_ns, tuple(imza), nc, float(ayar["oneri_nms"]), bool(ayar["grup_filtre"]), conf)
    if anahtar in _ANALIZ_ONB:
        return _ANALIZ_ONB[anahtar]
    tahmin, gercek = {}, {}
    for ad, k in kareler.items():
        lp = label_path(ad)
        if not lp.exists():
            continue
        gercek[ad] = O.etiket_piksel(lp, k["w"], k["h"], nc)
        a = np.asarray(k.get("k") or np.zeros((0, 6)), dtype=np.float64).reshape(-1, 6)
        b, sk, c = a[:, :4], a[:, 5], a[:, 4].astype(np.int64)
        if temiz:
            b, sk, c = O.oneri_temizle(b, sk, c, nms_iou=float(ayar["oneri_nms"]), grup=bool(ayar["grup_filtre"]))
            if kal is not None:   # öneriler bu ölçekte gösteriliyor; Kılavuz'daki eşik de aynı ölçekte olmalı
                sk = kal.donustur(sk, c)
        tahmin[ad] = (b, sk, c)
    if not gercek:
        return None
    es = O.sinif_eslesmeleri(tahmin, gercek, nc)
    m = O.olcutler(es, conf, ayrinti=True)
    if m:
        m["conf"] = conf
        m["kalibre_olcek"] = kal is not None and temiz
        m["karisiklik"] = O.karisiklik(tahmin, gercek, nc, conf=conf)
        m["karisiklik_esik"] = {f"{t:.2f}": O.karisiklik(tahmin, gercek, nc, conf=t) for t in O.ESIKLER}
        m["test_kare"] = len(gercek)
        m["kutu_ortalama"] = round(sum(len(v[1]) for v in gercek.values()) / len(gercek), 2)
    if len(_ANALIZ_ONB) > 16:
        _ANALIZ_ONB.clear()
    _ANALIZ_ONB[anahtar] = m
    return m


@app.get("/api/analiz")
def analiz():
    """Kılavuz sayfası için canlı ölçümler: sınıf başına TP/FP/FN, P, R, F1, AP, PR eğrisi, eşik eğrisi ve
    her eşik için karışıklık tablosu. Ham (temiz=0) ya da temizlenmiş öneriler (temiz=1, varsayılan)."""
    with KILIT:
        if not CFG.get("images"):
            return jsonify(hazir=False, siniflar=[], conf=0.25, oneri_nms=False, grup_filtre=False,
                           analiz={"calisiyor": False}, temiz=True, son_tur=None,
                           mesaj="Veri klasörü seçilmemiş.")
        ayar = ayarlar_oku()
        siniflar = read_classes()
        turlar = [t for t in basarili_turlar() if not t.get("eski_test")] or basarili_turlar()
        durum_ = analiz_durumu()
    temiz = request.args.get("temiz", "1") != "0"
    istek = request.args.get("tur", type=int)
    sirali = [t for t in turlar if istek is None or t["tur"] == istek]
    hedef = next((t for t in reversed(sirali) if (_tur_dizini(t["tur"]) / "test_tahmin.json").exists()), None)
    temel = {"siniflar": siniflar, "conf": ayar["conf_on_etiket"], "oneri_nms": ayar["oneri_nms"],
             "grup_filtre": ayar["grup_filtre"], "analiz": durum_, "temiz": temiz,
             "son_tur": turlar[-1]["tur"] if turlar else None}
    if hedef is None:
        return jsonify(hazir=False, **temel)
    m = _analiz_hesapla(hedef["tur"], temiz, ayar, siniflar)
    if not m:
        return jsonify(hazir=False, **temel)
    bilgi = {k: hedef.get(k) for k in ("tur", "etiketli", "map50", "map5095", "p", "r", "model", "temiz", "surum")}
    kalib = O.json_oku(_tur_dizini(hedef["tur"]) / "kalibrasyon.json", {}) or None
    return jsonify(hazir=True, tur=hedef["tur"], tur_bilgi=bilgi, metrik=m, kalibrasyon=kalib, **temel)


@app.get("/api/oncelik")
def oncelik_bilgi():
    """Öncelik bileşenlerinin listesi, ağırlıkları ve açıklamaları (Ayarlar penceresi ve rapor için)."""
    with KILIT:
        a = oncelik_agirlik()
        bilesenler = [{"ad": ad, "baslik": t["baslik"], "aciklama": t["aciklama"], "kaynak": t["kaynak"],
                       "faz": t["faz"], "aktif": t["aktif"], "guven": t["guven"],
                       "agirlik": a.get(ad, 0.0), "varsayilan": t["varsayilan"]}
                      for ad in P.SIRA for t in [P.BILESENLER[ad]]]
        return jsonify(bilesenler=bilesenler, sinif_sayim=sinif_sayim(), siniflar=read_classes())


@app.post("/api/oncelik")
def oncelik_kaydet():
    """Bileşen ağırlıklarını değiştirir: {"belirsizlik": 0.5, ...}. Sıfır = bileşeni kapat."""
    veri = request.get_json(force=True) or {}
    with KILIT:
        agirlik, _ = P.agirlik_oku(calisma("oncelik.json"))
        hata = []
        for k, v in veri.items():
            if k not in P.BILESENLER:
                hata.append(f"Bilinmeyen bileşen: {k}")
            elif not P.BILESENLER[k]["aktif"]:
                hata.append(f"{k} bu sürümde kapalı (Faz {P.BILESENLER[k]['faz']}).")
            else:
                try:
                    f = float(v)
                except (TypeError, ValueError):
                    hata.append(f"{k} sayı olmalı.")
                    continue
                if not 0 <= f <= 1:
                    hata.append(f"{k} 0 ile 1 arasında olmalı.")
                else:
                    agirlik[k] = f
        if hata:
            return jsonify(error=" ".join(hata)), 400
        if sum(agirlik.values()) <= 0:
            return jsonify(error="En az bir bileşenin ağırlığı sıfırdan büyük olmalı."), 400
        P.agirlik_yaz(calisma("oncelik.json"), agirlik)
        _GOSTERIM["anahtar"] = None
        kuyruk_kur(ayarlar_oku())
        durum_yaz()
    return jsonify(ok=True, agirlik=oncelik_agirlik())


# ---------------------------------------------------------------- sınıf yönetimi
# classes.txt YOLO biçiminde kalır (satır sırası = sınıf numarası); etiket dosyalarına dokunulmaz.
# Renkler classes.txt'ye yazılamayacağı için çalışma klasöründeki sinif_renkleri.json'da tutulur.
def sinif_renkleri():
    return O.json_oku(calisma("sinif_renkleri.json"), {}) or {}


def sinif_liste_yaniti():
    adlar, kullanim, renkler = read_classes(), O.sinif_kullanimi(CFG.get("labels")), sinif_renkleri()
    return jsonify(siniflar=[
        {"id": i, "ad": ad, "renk": renkler.get(str(i)), "kisayol": str(i + 1) if i < 9 else "",
         "dosya": kullanim.get(i, [0, 0])[0], "kutu": kullanim.get(i, [0, 0])[1]}
        for i, ad in enumerate(adlar)])


def sinif_dosyasi_yaz(adlar):
    """Önce yedek, sonra atomik yazım. (Varsayılan 'insan/tasit' listesi dosya yoksa read_classes tarafından yazılır.)"""
    f = Path(CFG["classes"])
    O.sinif_yedekle(f, calisma("yedek"))
    O.metin_yaz(f, "\n".join(adlar) + "\n")


def sinif_hazir_mi():
    if not CFG.get("configured") or not CFG.get("classes"):
        return jsonify(error="Önce bir veri klasörü seç."), 400
    return None


@app.get("/api/siniflar")
def siniflar_listele():
    hata = sinif_hazir_mi()
    return hata or sinif_liste_yaniti()


@app.post("/api/siniflar/ekle")
def sinif_ekle():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    with KILIT:
        adlar = read_classes()
        try:
            ad = O.sinif_adi_dogrula((request.get_json(silent=True) or {}).get("ad"), adlar)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        sinif_dosyasi_yaz(adlar + [ad])          # yeni id = mevcut sınıf sayısı (hiçbir id kaymaz)
    return sinif_liste_yaniti()


@app.post("/api/siniflar/yeniden_adlandir")
def sinif_yeniden_adlandir():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    with KILIT:
        adlar = read_classes()
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(adlar):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        try:
            adlar[i] = O.sinif_adi_dogrula(veri.get("ad"), adlar, haric=i)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        sinif_dosyasi_yaz(adlar)                 # numara aynı kalır; etiket dosyaları değişmez
    return sinif_liste_yaniti()


@app.post("/api/siniflar/sil")
def sinif_sil():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    with KILIT:
        adlar = read_classes()
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(adlar):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        dosya, kutu = O.sinif_kullanimi(CFG.get("labels")).get(i, [0, 0])
        if dosya:
            return jsonify(error=f"'{adlar[i]}' silinemez: {dosya} etiket dosyasında {kutu} kutuda kullanılıyor.",
                           dosya=dosya, kutu=kutu), 409
        if i != len(adlar) - 1:
            # Ortadaki satırı silmek sonraki sınıfların numarasını kaydırır; etiketler yanlış sınıfa kayardı.
            return jsonify(error=f"'{adlar[i]}' kullanılmıyor ama son sınıf değil: silmek sonraki sınıfların numarasını "
                                 "kaydırırdı. Numaralar otomatik kaydırılmaz; yalnızca son sınıf silinebilir."), 409
        sinif_dosyasi_yaz(adlar[:-1])
        renkler = sinif_renkleri()
        if renkler.pop(str(i), None) is not None:
            O.json_yaz(calisma("sinif_renkleri.json"), renkler)
    return sinif_liste_yaniti()


@app.post("/api/siniflar/renk")
def sinif_renk():
    hata = sinif_hazir_mi()
    if hata:
        return hata
    veri = request.get_json(silent=True) or {}
    renk = str(veri.get("renk") or "")
    with KILIT:
        i = veri.get("id")
        if not isinstance(i, int) or not 0 <= i < len(read_classes()):
            return jsonify(error="Geçersiz sınıf numarası."), 400
        if renk and not re.fullmatch(r"#[0-9A-Fa-f]{6}", renk):
            return jsonify(error="Renk #RRGGBB biçiminde olmalı."), 400
        renkler = sinif_renkleri()
        if renk:
            renkler[str(i)] = renk
        else:
            renkler.pop(str(i), None)            # boş renk = varsayılana dön
        calisma().mkdir(parents=True, exist_ok=True)
        O.json_yaz(calisma("sinif_renkleri.json"), renkler)
    return sinif_liste_yaniti()


@app.post("/api/ayarlar")
def ayar_kaydet():
    ayar, hatalar = ayar_dogrula(request.get_json(force=True))
    if hatalar:
        return jsonify(error=" ".join(hatalar)), 400
    with KILIT:
        eski = ayarlar_oku()
        test_degisti = ayar["test_orani"] != eski["test_orani"] or ayar["test_tampon"] != eski["test_tampon"]
        if test_degisti and basarili_turlar():
            return jsonify(error="Test seti ilk başarılı turdan sonra değiştirilemez (öğrenme eğrisi bozulur)."), 400
        # Sadece varsayılandan farklı olanlar saklanır; dokunulmayan eşikler resim sayısıyla güncellenmeye devam eder.
        varsayilan = {k: v[1] for k, v in AYAR_TANIM.items()}
        varsayilan.update(dinamik_varsayilan())
        O.json_yaz(calisma("ayarlar.json"), {k: v for k, v in ayar.items() if v != varsayilan.get(k)})
        if test_degisti:
            if ayar["test_orani"] != eski["test_orani"]:
                DURUM.pop("test_secim", None)
                DURUM["test_onay"] = False
            test_seti_kur(ayar)
        _GOSTERIM["anahtar"] = None
        kuyruk_kur(ayar)
        durum_yaz()
    return jsonify(ok=True, ayarlar=ayar)


@app.post("/api/egit")
def egit():
    with KILIT:
        ok, mesaj = tur_baslat(manuel=True)
    return (jsonify(ok=True, mesaj=mesaj), 200) if ok else (jsonify(error=mesaj), 400)


@app.post("/api/mevcut_model_oneri")
def mevcut_model_oneri():
    with KILIT:
        mesgul = gpu_mesgul()
        if mesgul:
            return jsonify(error=f"{mesgul} sürüyor. Bitmesini veya iptalin tamamlanmasını bekle."), 409
        b = egitim_baslangici(ayarlar_oku(), read_classes())
        if not b['egitilmis']:
            return jsonify(error=b['neden'] + ' Eğitim geçmişinden eski çıktı klasörünü bağlayabilirsin.'), 400
        ok, mesaj = tur_baslat(manuel=True, dis={**b, 'ad': b['kaynak']})
    return (jsonify(ok=True, mesaj='Mevcut model ölçülüyor ve etiket önerileri hazırlanıyor; yeniden eğitim yapılmayacak.'), 200) if ok else (jsonify(error=mesaj), 400)


@app.post("/api/iptal")
def iptal():
    with KILIT:
        if IS["proc"] is None:
            return jsonify(error="Çalışan bir eğitim yok."), 400
        calisma("iptal.bayrak").write_text("iptal", encoding="utf-8")
        IS["iptal_zamani"] = time.time()
    return jsonify(ok=True)


def model_etiketlenebilir():
    """Modelin önerisi olan, henüz etiketi olmayan havuz kareleri (test, tampon ve denetim kareleri hariç)."""
    t = DURUM.get("tahmin")
    if not t:
        return []
    kume, adlar = etiketli_kume(), goruntu_adlari()
    anahtar = (t["tur"], t["dizin"], id(kume), id(adlar), DURUM.get("test_surum"), tuple(DURUM.get("denetim", [])))
    if anahtar == _MEO["anahtar"]:
        return _MEO["sonuc"]
    try:  # v3.5'te her resim için ayrı ayrı dosya var mı diye bakılıyordu; klasörü bir kez listelemek yeter
        mevcut = {e.name[:-5] for e in os.scandir(Path(t["dizin"]) / "kareler") if e.name.endswith(".json")}
    except OSError:
        mevcut = set()
    den = set(DURUM.get("denetim", []))
    sonuc = [a for a in adlar if rol(a) == "havuz" and a not in den
             and Path(a).stem not in kume and Path(a).stem in mevcut]
    _MEO.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def model_etiketi_yaz(ad, dizin, esik, nc, pq_esik=None):
    """Bir kare için son modelin önerilerini etiket dosyası olarak yazar. Öneri yoksa False döner.

    Faz 3 (Smart Validation): kutunun kalite puanı (PQ) varsa ve pq_esik'in altındaysa o kutu yazılmaz.
    Model kendi etiketini sorgular: güvenmediği kutuyu kendi etiketine koymaz, böylece o kutu eğitime de
    girmez ve kullanıcının silmesi gerekmez."""
    veri = O.json_oku(Path(dizin) / "kareler" / (Path(ad).stem + ".json"))
    if not veri or not veri.get("w"):
        return False
    W, H = veri["w"], veri["h"]
    satir = [f"{int(k[4])} {(k[0] + k[2]) / 2 / W:.6f} {(k[1] + k[3]) / 2 / H:.6f} {(k[2] - k[0]) / W:.6f} "
             f"{(k[3] - k[1]) / H:.6f}" for k in oneri_kutulari(veri, ayarlar_oku())
             if k[5] >= esik and 0 <= k[4] < nc and k[2] > k[0] and k[3] > k[1]
             and (pq_esik is None or len(k) < 7 or k[6] >= pq_esik)]
    O.metin_yaz(label_path(ad), "\n".join(satir) + ("\n" if satir else ""))
    etiket_degisti()
    return True


def kare_seviyeleri():
    """Kare adı -> pseudo label seviyesi (1 çok emin, 2 orta, 3 emin değil). Faz 3 öncesi turlarda boş."""
    t = DURUM.get("tahmin")
    if not t:
        return {}
    return {a: k["seviye"] for a, k in ham_olculer(t).items() if "seviye" in k}


def seviye_sayimlari():
    """Etiketlenmeyi bekleyen kareler seviyelere göre: {1: n, 2: n, 3: n}."""
    sev = kare_seviyeleri()
    say = {1: 0, 2: 0, 3: 0}
    for a in model_etiketlenebilir():
        s_ = sev.get(a)
        if s_:
            say[s_] += 1
    return say


def oneri_kutulari(veri, ayar):
    """Bir karenin model kutuları. v3.5 modellerinin tahminleri temizlenmeden kaydedilmişti; onlara grup kutusu
    filtresi ve sınıf başına NMS burada uygulanır (yeniden eğitmeden düzelir). v3.6 tahminleri zaten temizdir."""
    k = veri.get("k", [])
    if veri.get("temiz"):
        return k
    return O.kutu_listesi_temizle(k, nms_iou=float(ayar["oneri_nms"]), grup=bool(ayar["grup_filtre"]))


def m_etiketlerini_yenile():
    """Kontrol edilmemiş M karelerini son modelin önerileri ve güncel eşikle yeniden yazar."""
    t = DURUM.get("tahmin")
    if not t:
        return 0
    ayar = ayarlar_oku()
    esik, nc, kume = ayar["conf_on_etiket"], len(read_classes()), etiketli_kume()
    vset = set(DURUM.get("video_kareleri", []))   # v4.4: videodan doldurulan kutular yeni modelin önerisiyle ezilmesin
    return sum(1 for ad in DURUM.get("model_etiket", [])
               if ad not in vset and Path(ad).stem in kume
               and model_etiketi_yaz(ad, t["dizin"], esik, nc, ayar["pq_kutu_esigi"]))


@app.post("/api/model_etiketle")
def model_etiketle():
    """'Etiketleyeyim mi?' sorusuna evet: son modelin önerilerini etiket dosyası olarak yazar. Bu kareler
    'M' (kontrol edilmedi) olarak işaretlenir; kullanıcı açıp D ile onaylayana kadar eğitimde kullanılmaz."""
    with KILIT:
        t = DURUM.get("tahmin")
        if not t:
            return jsonify(error="Önce bir modelin eğitilmesi gerekiyor."), 400
        ayar = ayarlar_oku()
        nc = len(read_classes())
        if (request.get_json(silent=True) or {}).get("yenile"):
            sayi = m_etiketlerini_yenile()
            return jsonify(ok=True, sayi=sayi, yenilendi=True)
        sev = kare_seviyeleri()
        istek_seviye = (request.get_json(silent=True) or {}).get("seviye")   # ör. [1, 2]: yalnızca bu seviyeler
        hedef = [a for a in model_etiketlenebilir()
                 if not istek_seviye or sev.get(a, 2) in istek_seviye]
        yazilan = [ad for ad in hedef
                   if model_etiketi_yaz(ad, t["dizin"], ayar["conf_on_etiket"], nc, ayar["pq_kutu_esigi"])]
        DURUM["model_etiket"] = list(dict.fromkeys(DURUM.get("model_etiket", []) + yazilan))
        durum_yaz()
    return jsonify(ok=True, sayi=len(yazilan))


@app.post("/api/oto_kabul")
def oto_kabul():
    """Modül 3, seviye 1: 'AI çok emin' kareleri doğrudan kabul eder (M işareti konmaz, eğitime girerler).

    Güvenlik önlemleri:
      - yalnızca seviye 1 kareler (pseudo label kalitesi 'AI çok emin' sınırının üstünde),
      - zayıf kutular yazılmaz (Smart Validation: PQ eşiği),
      - denetim ve test kareleri hariç (zaten model_etiketlenebilir dışında),
      - en az iki başarılı tur gerekir (ilk modelin önerileri bu kadar güvenilir değildir),
      - kabul edilen kareler 'oto_kabul_kareler' listesinde tutulur; geri alınabilir.
    """
    with KILIT:
        t = DURUM.get("tahmin")
        if not t:
            return jsonify(error="Önce bir modelin eğitilmesi gerekiyor."), 400
        if len(basarili_turlar()) < 2:
            return jsonify(error="Otomatik kabul için en az iki başarılı tur gerekiyor; "
                                 "ilk modelin önerileri bu kadar güvenilir değil."), 400
        ayar, nc, sev = ayarlar_oku(), len(read_classes()), kare_seviyeleri()
        if not sev:
            return jsonify(error="Bu turun tahminlerinde kalite puanı yok. Bir tur daha eğitince hazır olur."), 400
        hedef = [a for a in model_etiketlenebilir() if sev.get(a) == 1]
        yazilan = [a for a in hedef
                   if model_etiketi_yaz(a, t["dizin"], ayar["conf_on_etiket"], nc, ayar["pq_kutu_esigi"])]
        DURUM["oto_kabul_kareler"] = list(dict.fromkeys(DURUM.get("oto_kabul_kareler", []) + yazilan))
        DURUM.setdefault("oto_kabul_gecmis", []).append(
            {"tur": t["tur"], "zaman": time.time(), "sayi": len(yazilan)})
        durum_yaz()
    return jsonify(ok=True, sayi=len(yazilan))


@app.post("/api/oto_kabul_geri")
def oto_kabul_geri():
    """Otomatik kabul edilen karelerin etiketlerini siler (kullanıcı sonucu beğenmezse)."""
    with KILIT:
        silinen = 0
        for ad in DURUM.get("oto_kabul_kareler", []):
            try:
                label_path(ad).unlink(missing_ok=True)
                silinen += 1
            except OSError:
                pass
        DURUM["oto_kabul_kareler"] = []
        etiket_degisti()
        durum_yaz()
    return jsonify(ok=True, sayi=silinen)


@app.post("/api/test_seti")
def test_seti_sec():
    """Kullanıcı test setinin kaç kare olacağını ve nereden seçileceğini belirler; onaylanınca sabitlenir."""
    veri = request.get_json(force=True) or {}
    with KILIT:
        if basarili_turlar() and not veri.get("sifirla"):
            return jsonify(error="Test seti kilitli. Değiştirmek için 'öğrenme eğrisini sıfırla' kutusunu işaretle."), 400
        kaynak = "tum" if veri.get("kaynak") == "son" else veri.get("kaynak")
        yerlesim = veri.get("yerlesim", "son")
        if kaynak not in ("etiketli", "tum") or yerlesim not in ("son", "bas", "bloklu"):
            return jsonify(error="Geçersiz seçim."), 400
        try:
            tampon = int(veri.get("tampon", ayarlar_oku()["test_tampon"]))
        except (TypeError, ValueError):
            return jsonify(error="Tampon bir sayı olmalı."), 400
        if not 0 <= tampon <= 1000:
            return jsonify(error="Tampon 0 ile 1000 arasında olmalı."), 400
        try:
            sayi = int(veri.get("sayi"))
        except (TypeError, ValueError):
            return jsonify(error="Kare sayısı bir sayı olmalı."), 400
        hata = test_seti_uygula(kaynak, yerlesim, sayi, tampon)
        if hata:
            return jsonify(error=hata), 400
        return jsonify(ok=True, test=len(DURUM["test"]), tampon=len(DURUM["tampon"]))


def test_seti_uygula(kaynak, yerlesim, sayi, tampon):
    """Test setini seçer ve sabitler (sunucu kilidi tutulurken çağrılır). Hata varsa mesajını döner."""
    if True:
        kume = etiketli_kume() - model_etiket_kokleri()
        etiketli = sum(1 for a in goruntu_adlari() if Path(a).stem in kume)
        ust = etiketli - MIN_ETIKETLI if kaynak == "etiketli" else len(goruntu_adlari()) - 1
        if sayi < 0 or sayi > max(0, ust):
            return (f"Kare sayısı 0 ile {max(0, ust)} arasında olmalı"
                    + (f" (eğitime en az {MIN_ETIKETLI} etiketli kare kalmalı)." if kaynak == "etiketli" else "."))
        DURUM["test_secim"] = {"sayi": sayi, "kaynak": kaynak, "yerlesim": yerlesim, "tampon": tampon}
        if basarili_turlar():  # sıfırlama: eski ölçümler yeni test setiyle karşılaştırılamaz
            for t in DURUM.get("turlar", []):
                if t.get("durum") == "tamam":
                    t["eski_test"] = True
            if DURUM.get("oto_beklet") == "plato":
                DURUM["oto_beklet"] = None
        test_seti_kur(ayarlar_oku())
        DURUM["test_onay"] = True
        durum_yaz()
        return None


@app.post("/api/oto_devam")
def oto_devam():
    with KILIT:
        DURUM["oto_beklet"] = None
        DURUM["son_hata"] = None
        durum_yaz()
    return jsonify(ok=True)


@app.get("/api/egri.csv")
def egri_csv():
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["egitim_id", "tur_tipi", "durum", "model", "tarih", "hedef_epoch", "tamamlanan_epoch",
                "olcum_kaynagi", "olcum_grubu", "mAP50", "mAP50_95", "precision", "recall", "sure_sn"])
    for t in egitim_kayitlari(True):
        m = t["metrics"]
        values = [t[k] for k in ("id", "tur_tipi", "durum", "model", "tarih", "epochs", "epoch_yapilan", "olcum_kaynagi", "olcum_grubu")]
        values += [m[k] for k in ("map50", "map95", "precision", "recall")] + [t["sure_sn"]]
        w.writerow([f"{v:.4f}".replace(".", ",") if isinstance(v, float) else ("" if v is None else v) for v in values])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=ogrenme_egrisi.csv"})


# ================================================================ resim yükleme
RESIM_UZANTILAR = {".jpg", ".jpeg", ".png", ".webp"}


@app.post("/api/resim/yukle")
def api_resim_yukle():
    """Tarayıcıdan seçilen görüntüleri CFG["images"] klasörüne yükler.
    Yalnızca jpg, jpeg, png, webp kabul edilir. Etiketlere (labels) ve YOLO
    dataset yapısına dokunmaz; yalnızca resim dosyalarını kopyalar."""
    if not CFG.get("configured") or not CFG.get("images"):
        return jsonify(error="Önce veri klasörü seçilmeli."), 400
    dosyalar = request.files.getlist("dosyalar")
    if not dosyalar:
        return jsonify(error="Dosya gelmedi."), 400
    hedef = Path(CFG["images"])
    if not hedef.is_dir():
        return jsonify(error=f"Görüntü klasörü bulunamadı: {hedef}"), 500
    eklenen, atlanan, hatali = [], [], []
    for f in dosyalar:
        if not f or not f.filename:
            continue
        ad = Path(f.filename).name            # güvenlik: alt klasör olmasın
        uz = Path(ad).suffix.lower()
        if uz not in RESIM_UZANTILAR:
            hatali.append(ad)
            continue
        yol = hedef / ad
        if yol.exists():
            atlanan.append(ad)
            continue
        try:
            f.save(yol)
            eklenen.append(ad)
        except Exception as e:  # noqa: BLE001
            app.logger.exception("resim kaydedilemedi (%s): %s", ad, e)
            hatali.append(f"{ad} ({e})")
    # Görüntü adları önbelleğini sıfırla: yeni dosyalar hemen görünsün
    with KILIT:
        _ONB["zaman"] = 0.0
        # Test seti güncellemesi: resim sayısı değiştiyse kontrol et
        if eklenen:
            test_seti_kontrol()
    mesaj_parcalar = []
    if eklenen:
        mesaj_parcalar.append(f"{len(eklenen)} resim yüklendi")
    if atlanan:
        mesaj_parcalar.append(f"{len(atlanan)} zaten vardı (atlandı)")
    if hatali:
        mesaj_parcalar.append(f"{len(hatali)} hatalı/desteklenmeyen")
    mesaj = ". ".join(mesaj_parcalar) + "." if mesaj_parcalar else "Hiçbir dosya işlenmedi."
    return jsonify(ok=True, eklenen=len(eklenen), atlanan=len(atlanan),
                   hatali=len(hatali), hatali_adlar=hatali[:20], mesaj=mesaj)


# ================================================================ başlatma
IZLEYICI_BASLATILDI = {"v": False}


VERI_KLASORU_DOSYASI = BASE / "veri_klasoru.json"
VERI_UZANTILAR = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def _veri_modu_bul(images, labels):
    """images/labels yollarından düzen etiketi: yolo / ayri / ayni (gösterim için)."""
    if images == labels:
        return "ayni"
    try:
        if (images.parent == labels.parent and images.name.lower() == "images"
                and labels.name.lower() == "labels"):
            return "yolo"
    except Exception:  # noqa: BLE001
        pass
    return "ayri"


def _veri_goruntuleri_kontrol(klasor):
    """Klasörde en az bir görüntü var mı? Yoksa kısa hata fırlatır (PAKET 1 kuralı)."""
    bulundu = next((f for f in Path(klasor).rglob("*")
                    if f.is_file() and f.suffix.lower() in VERI_UZANTILAR), None)
    if bulundu is None:
        raise ValueError(f"Klasörde görüntü bulunamadı: {klasor}")


def veri_klasoru_kaydet(images, labels, mod=None):
    """Veri klasörü seçimini diske yazar; program yeniden açılınca otomatik yüklenir."""
    try:
        O.json_yaz(VERI_KLASORU_DOSYASI,
                   {"mod": mod or _veri_modu_bul(images, labels),
                    "images": str(images), "labels": str(labels)})
    except OSError:
        print("[Uyarı] Veri klasörü seçimi diske yazılamadı.")


def veri_klasoru_oku():
    """Kayıtlı veri klasörü seçimi; yoksa/boşsa None döner."""
    d = O.json_oku(VERI_KLASORU_DOSYASI, {}) or {}
    return d if d.get("images") else None


def _veri_yolu_algila(secilen):
    p = Path(secilen).resolve()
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
    calisma = None
    for cand in (kok / (kok.name + "_calisma"), labels.parent / (labels.name + "_calisma"), p.parent / (p.name + "_calisma")):
        if cand.is_dir():
            calisma = cand
            break
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    img_files = [f for f in images.rglob("*") if f.is_file() and f.suffix.lower() in exts]
    if not img_files:
        raise ValueError("Seçilen klasörde görüntü bulunamadı")
    return images, labels, classes, calisma


def veri_seti_yukle(images, labels=None, classes=None, calisma=None, device=None, kullanici=None):
    global DURUM
    if labels is None and classes is None and calisma is None:
        images, labels, classes, calisma = _veri_yolu_algila(images)
    else:
        images = Path(images).resolve()
        labels = Path(labels).resolve() if labels else images
        labels.mkdir(parents=True, exist_ok=True)
    if not images.is_dir():
        raise ValueError(f"Klasör bulunamadı: {images}")
    labels.mkdir(parents=True, exist_ok=True)
    cal = Path(calisma).resolve() if calisma else (labels.parent / (labels.name + "_calisma"))
    cal.mkdir(parents=True, exist_ok=True)
    CFG.update(images=images, labels=labels, calisma=cal,
               classes=Path(classes).resolve() if classes else (labels / "classes.txt"),
               kullanici=(kullanici or os.environ.get("USERNAME") or os.environ.get("USER") or "varsayilan").strip(),
               davranis=D.Gunluk(cal / "davranis.jsonl"),
               etiketci=E.Depo(cal / "etiketci.json", cal / "tutarlilik"),
               port=CFG.get("port", 5000), configured=True)
    CFG["veri_modu"] = _veri_modu_bul(images, labels)

    if device is not None:
        kayitli = O.json_oku(cal / "ayarlar.json", {}) or {}
        kayitli["cihaz"] = device
        O.json_yaz(cal / "ayarlar.json", kayitli)

    DURUM.clear()
    DURUM.update(O.json_oku(cal / "durum.json", {}) or {})
    DURUM.pop("doldurulan", None)
    DURUM.setdefault("turlar", [])
    DURUM.setdefault("sonraki_tur", len(DURUM["turlar"]) + 1)
    if "test" not in DURUM:
        test_seti_kur(ayarlar_oku())
    roller_guncelle()
    xml_iceri_aktar()
    if DURUM.get("tahmin") and DURUM.get("kuyruk_surum") != KUYRUK_SURUM:
        kuyruk_kur(ayarlar_oku())
        print("[Bilgi] Öneri sırası yeni öncelik puanıyla yeniden kuruldu.")
    for f in (cal / "iptal.bayrak", cal / "is_durumu.json"):
        f.unlink(missing_ok=True)
    yarim = DURUM.get("aktif_is")
    if yarim:
        s = O.json_oku(cal / "turlar" / f"tur_{yarim['tur']:03d}" / "sonuc.json")
        tur_sonucunu_isle(yarim["tur"], s or {"durum": "iptal", "mesaj": "Uygulama kapandığı için tur yarıda kaldı."})
    durum_yaz()

    if not IZLEYICI_BASLATILDI["v"]:
        threading.Thread(target=izleyici, daemon=True).start()
        IZLEYICI_BASLATILDI["v"] = True

    s = sayimlar()
    print(f"Görüntüler : {images}  ({s['toplam']} kare)")
    print(f"Etiketler  : {labels}")
    print(f"Sınıflar   : {CFG['classes']}  -> {read_classes()}")
    print(f"Çalışma    : {cal}")
    print(f"Test seti  : {s['test']} kare ({s['test_etiketli']} etiketli), tampon {s['tampon']} kare")
    return {"images": str(images), "labels": str(labels), "classes": str(CFG['classes']), "calisma": str(cal), "toplam": s['toplam']}


def main():
    ap = argparse.ArgumentParser(description="Model destekli YOLO etiketleyici (sürüm 4.5)")
    ap.add_argument("--images", help="Görüntülerin bulunduğu klasör (verilmezse web arayüzünden seçilir)")
    ap.add_argument("--labels", help="Etiket klasörü (varsayılan: resimlerle aynı klasör)")
    ap.add_argument("--classes", help="Sınıf listesi dosyası (varsayılan: etiket klasöründeki classes.txt)")
    ap.add_argument("--calisma", help="Modellerin ve tahminlerin tutulacağı klasör (varsayılan: <labels>_calisma)")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--device", help="Örn. 0 (ekran kartı) veya cpu. Boş = otomatik")
    ap.add_argument("--kullanici", help="Davranış kaydındaki kullanıcı adı (varsayılan: bilgisayardaki oturum adı)")
    ap.add_argument("--theme", choices=["default", "glass", "neo", "cyber", "material"], default="default",
                    help="Arayüz teması (varsayılan: default)")
    ap.add_argument("--tunel", action="store_true",
                    help="Arkadaşların internetten bağlanabilsin diye Cloudflare hızlı tüneli aç (cloudflared gerekir)")
    ap.add_argument("--public-url", help="Ayrı çalışan kalıcı Cloudflare tünelinin HTTPS adresi (davet linklerinde kullanılır)")
    ap.add_argument("--sam", help=argparse.SUPPRESS)   # eski komutlar bozulmasın diye kabul edilir
    ap.add_argument("--crop", help=argparse.SUPPRESS)
    a = ap.parse_args()

    if a.public_url:
        from urllib.parse import urlsplit
        u = urlsplit(a.public_url)
        if a.tunel or u.scheme != "https" or not u.hostname or u.path not in ("", "/") or u.query or u.fragment:
            ap.error("--public-url tam bir HTTPS alan adı olmalı ve --tunel ile birlikte kullanılamaz.")
        CFG["public_url"] = a.public_url.rstrip("/")

    CFG["port"] = a.port
    CFG["theme"] = a.theme or "default"
    if a.images:
        veri_seti_yukle(a.images, a.labels, a.classes, a.calisma, a.device, a.kullanici)
        # PAKET 1: komut satırıyla başlatılan seçim de kaydedilir; program yeniden
        # açılınca aynı veri klasörü --images olmadan otomatik yüklenir.
        veri_klasoru_kaydet(CFG["images"], CFG["labels"])
    else:
        kayitli = veri_klasoru_oku()
        if kayitli and Path(kayitli["images"]).is_dir():
            try:
                veri_seti_yukle(kayitli["images"], kayitli["labels"])
                print(f"[Bilgi] Kayıtlı veri klasörü yüklendi: {CFG['images']}")
            except Exception as e:  # noqa: BLE001
                print(f"[Uyarı] Kayıtlı veri klasörü açılamadı ({e}); web arayüzünden yeniden seçilecek.")
        else:
            print("[Bilgi] --images verilmedi; veri seti web arayüzünden seçilecek.")
    if a.sam or a.crop:
        print("[Bilgi] SAM kaldırıldı; --sam ve --crop yok sayılıyor.")
    if a.tunel:
        TN.baslat(BASE, a.port)
    print(f"Kod klasörü: {BASE}  (video/takip sürümü {VET.KOD_SURUMU})")
    print(f"\nTarayıcıda aç: http://127.0.0.1:{a.port}\n")
    app.run(host="127.0.0.1", port=a.port, debug=False, threaded=True)


@app.get("/api/veri_seti/durum")
def api_veri_seti_durum():
    if not CFG.get("configured") or not CFG.get("images"):
        return jsonify(configured=False)
    try:
        s = sayimlar()
    except Exception:
        s = {}
    return jsonify(configured=True, images=str(CFG["images"]), labels=str(CFG["labels"]),
                   classes=str(CFG["classes"]), calisma=str(CFG["calisma"]),
                   mod=CFG.get("veri_modu", "ayni"), toplam=s.get("toplam", 0))


def _klasor_penceresi(baslik):
    """Windows dosya gezgininden klasör seçtirir; UTF-8 güvenli (Türkçe karakter, boşluk).
    Seçilirse tam yolu, iptal edilirse boş string döner."""
    kod = ("import tkinter as tk; from tkinter import filedialog; "
           f"r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
           f"print(filedialog.askdirectory(title={str(baslik)!r})); r.destroy()")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True,
                       encoding="utf-8", timeout=180, env=env)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "Klasör seçilemedi").strip())
    return (p.stdout or "").strip().strip('"')


def _dosya_penceresi(baslik, turler):
    """Dosya seçtirir (tkinter ayrı süreçte: Flask iş parçacığında Tk açmak Windows'ta donma/çökme yapar).
    turler: [(ad, "*.jpg *.png"), ...]. Seçilirse tam yol, iptal edilirse boş string."""
    kod = ("import tkinter as tk; from tkinter import filedialog; "
           f"r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
           f"print(filedialog.askopenfilename(title={str(baslik)!r}, filetypes={list(turler)!r})); r.destroy()")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True,
                       encoding="utf-8", timeout=180, env=env)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "Dosya seçilemedi").strip())
    return (p.stdout or "").strip().strip('"')


@app.post("/api/klasor_sec")
def api_klasor_sec():
    """Genel klasör seçici (PAKET 1): veri klasörü ayarında kullanılır."""
    veri = request.get_json(silent=True) or {}
    baslik = str(veri.get("baslik") or "Klasör seç")[:120]
    try:
        yol = _klasor_penceresi(baslik)
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 500
    if not yol:
        return jsonify(ok=False, iptal=True)
    return jsonify(ok=True, yol=str(Path(yol).resolve()))


@app.post("/api/veri_seti/sec")
def api_veri_seti_sec():
    """Veri klasörü seçimi (PAKET 1). Üç düzen:
    yolo  → seçilen klasörde images/ + labels/ alt klasörleri vardır
    ayri  → görüntü ve etiket klasörleri ayrı seçilir (images + labels alanları)
    ayni  → görüntüler ve etiketler aynı klasördedir
    mod verilmezse eski davranış korunur: tek yol verilirse otomatik algılanır,
    hiçbir şey verilmezse dosya penceresi açılır."""
    if gpu_mesgul() or (globals().get("WEB_ISLER") and WEB_ISLER.active("dataset")):
        return jsonify(error="İş sürerken veri kaynağı değiştirilemez. Önce işi bitir veya iptal et."), 409
    veri = request.get_json(silent=True) or {}
    mod = (veri.get("mod") or "").strip().lower()
    yol = (veri.get("yol") or "").strip()
    images_yol = (veri.get("images") or "").strip()
    labels_yol = (veri.get("labels") or "").strip()

    try:
        if mod == "yolo":
            kok = yol or images_yol
            if not kok:
                return jsonify(error="Önce klasör seç."), 400
            kok_p = Path(kok).expanduser()
            if not kok_p.is_dir():
                return jsonify(error=f"Klasör bulunamadı: {kok}"), 400
            img_dir = kok_p / "images"
            if not img_dir.is_dir():
                return jsonify(error="Seçilen klasörde 'images' alt klasörü yok "
                                     "(YOLO düzeni: klasör içinde images/ ve labels/ olmalı)."), 400
            _veri_goruntuleri_kontrol(img_dir)
            labels_dir = kok_p / "labels" if (kok_p / "labels").is_dir() else img_dir
            info = veri_seti_yukle(str(img_dir), str(labels_dir))
        elif mod == "ayni":
            kok = yol or images_yol
            if not kok:
                return jsonify(error="Önce klasör seç."), 400
            kok_p = Path(kok).expanduser()
            if not kok_p.is_dir():
                return jsonify(error=f"Klasör bulunamadı: {kok}"), 400
            _veri_goruntuleri_kontrol(kok_p)
            info = veri_seti_yukle(str(kok_p), str(kok_p))
        elif mod == "ayri":
            if not images_yol or not labels_yol:
                return jsonify(error="Görüntü ve etiket klasörlerinin ikisini de seç."), 400
            img_p, lbl_p = Path(images_yol).expanduser(), Path(labels_yol).expanduser()
            if not img_p.is_dir():
                return jsonify(error=f"Görüntü klasörü bulunamadı: {images_yol}"), 400
            if not lbl_p.is_dir():
                return jsonify(error=f"Etiket klasörü bulunamadı: {labels_yol}"), 400
            _veri_goruntuleri_kontrol(img_p)
            info = veri_seti_yukle(str(img_p), str(lbl_p))
        else:
            # eski davranış (geriye uyumluluk): otomatik algıla / pencere aç
            if not yol:
                try:
                    yol = _klasor_penceresi("Veri seti klasörü seç")
                except Exception as e:  # noqa: BLE001
                    return jsonify(error=str(e)), 500
            if not yol:
                return jsonify(error="Klasör seçilmedi"), 400
            info = veri_seti_yukle(yol, veri.get("labels"), veri.get("classes"),
                                  veri.get("calisma"), veri.get("device"), veri.get("kullanici"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 400

    # PAKET 1: seçim kalıcı olarak kaydedilir (program kapansa da kalır)
    veri_klasoru_kaydet(CFG["images"], CFG["labels"], mod or None)
    return jsonify(ok=True, configured=True, mod=CFG.get("veri_modu", "ayni"), **info)


@app.post("/api/sahi/girdi_sec")
def api_sahi_girdi_sec():
    veri = request.get_json(silent=True) or {}
    tur = veri.get("tur", "dosya")
    try:
        if tur == "klasor":
            secilen = _klasor_penceresi("SAHI görüntü klasörü seç")
        elif tur == "model":
            secilen = _dosya_penceresi("YOLO .pt modeli seç", [("YOLO modelleri", "*.pt"), ("Tüm dosyalar", "*.*")])
        else:
            secilen = _dosya_penceresi("SAHI görüntüsü seç", [("Görüntüler", "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"),
                                                              ("Tüm dosyalar", "*.*")])
    except Exception as e:  # noqa: BLE001
        return jsonify(error=f"Dosya seçici açılamadı: {e}"), 500
    if not secilen:
        return jsonify(ok=False, iptal=True)
    return jsonify(ok=True, yol=str(Path(secilen).resolve()))


# SAHI analizi arka planda çalışır (v5.7). Eskiden bütün klasör tek bir istek içinde işleniyordu; istek
# dakikalarca açık kaldığı için arayüz donmuş görünüyordu ve ilerleme/iptal yoktu.
SAHI_IS = {"calisiyor": False, "i": 0, "n": 0, "ad": None, "iptal": False, "sonuc": None, "hata": None, "baslangic": 0.0}
SAHI_KILIT = threading.Lock()


def _sahi_onizleme(model_obj, yol, sahi):
    import base64
    import cv2
    kare = cv2.imread(str(yol))
    if kare is None:
        return None
    adlar = getattr(model_obj, "names", {})
    for kutu in sahi.get("kutular", []):
        x1, y1, x2, y2 = (int(v) for v in (kutu["x1"], kutu["y1"], kutu["x2"], kutu["y2"]))
        cv2.rectangle(kare, (x1, y1), (x2, y2), (40, 210, 110), 2)
        sinif = adlar.get(kutu["cls"], str(kutu["cls"])) if isinstance(adlar, dict) else str(kutu["cls"])
        cv2.putText(kare, f"{sinif} {kutu['score']:.2f}", (x1, max(18, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 210, 110), 2)
    h, w = kare.shape[:2]
    if w > 1400:
        kare = cv2.resize(kare, (1400, int(h * 1400 / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", kare, [cv2.IMWRITE_JPEG_QUALITY, 86])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode("ascii") if ok else None


def _sahi_calistir(model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz):
    try:
        from ultralytics import YOLO
        from sahi_engine import sahi_vs_normal
        model_obj = YOLO(O.yerel_model(model_yolu))   # düz ad önce weights/ altında aranır
        detaylar, ilk_sahi = [], None
        for k, yol in enumerate(goruntuler):
            with SAHI_KILIT:
                if SAHI_IS["iptal"]:
                    break
                SAHI_IS.update(i=k, ad=yol.name)
            rapor, sahi = sahi_vs_normal(model_yolu, str(yol), tile, overlap, conf, imgsz, model_obj=model_obj)
            detaylar.append({"ad": yol.name, **rapor})
            if ilk_sahi is None:
                ilk_sahi = (yol, sahi)
        iptal = SAHI_IS["iptal"]
        rapor = {
            "goruntu_sayisi": len(detaylar),
            "normal_kutu": sum(x["normal_kutu"] for x in detaylar),
            "sahi_kutu": sum(x["sahi_kutu"] for x in detaylar),
            "tile_sayisi": sum(x["tile_sayisi"] for x in detaylar),
            "tile": tile, "overlap": overlap, "iptal_edildi": iptal,
        }
        sonuc_dosyasi = (girdi if girdi.is_dir() else goruntuler[0].parent) / "sahi_rapor.json"
        try:
            sonuc_dosyasi.write_text(json.dumps({"rapor": rapor, "gorseller": detaylar}, ensure_ascii=False, indent=2), encoding="utf-8")
            rapor_yolu = str(sonuc_dosyasi)
        except OSError:
            app.logger.warning("SAHI raporu diske yazilamadi: %s", sonuc_dosyasi)
            rapor_yolu = "Rapor dosyası yazılamadı; sonuçlar ekranda gösteriliyor."
        onizleme = _sahi_onizleme(model_obj, *ilk_sahi) if ilk_sahi else None
        sonuc = {"ok": True, "rapor": rapor, "gorseller": detaylar, "onizleme": onizleme, "rapor_yolu": rapor_yolu}
        with SAHI_KILIT:
            SAHI_IS.update(calisiyor=False, i=len(detaylar), sonuc=sonuc)
    except Exception as e:  # noqa: BLE001
        app.logger.exception("SAHI analizi başarısız")
        with SAHI_KILIT:
            SAHI_IS.update(calisiyor=False, hata=str(e))


@app.post("/api/sahi_tahmin")
def api_sahi_tahmin():
    """SAHI analizini başlatır ve hemen döner; ilerleme /api/sahi/durum ile izlenir."""
    veri = request.get_json(silent=True) or {}
    model_yolu = str(veri.get("model", "")).strip()
    girdi_metin = str(veri.get("goruntu", "")).strip()
    if not model_yolu or not girdi_metin:
        return jsonify(error="Model .pt dosyası ve görüntü/klasör yolu gerekli."), 400
    girdi = Path(girdi_metin).expanduser()
    try:
        tile = int(veri.get("tile", 1024))
        overlap = float(veri.get("overlap", 0.2))
        conf = float(veri.get("conf", 0.25))
        imgsz = int(veri.get("imgsz", 640))
    except (TypeError, ValueError):
        return jsonify(error="Tile, overlap ve confidence değerleri sayısal olmalı."), 400
    if not 256 <= tile <= 4096 or not 0 <= overlap <= 0.5 or not 0.01 <= conf <= 0.99 or not 320 <= imgsz <= 1920:
        return jsonify(error="Ayar sınırları: tile 256–4096, overlap 0–0.5, confidence 0.01–0.99, imgsz 320–1920."), 400

    uzantilar = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    girdi = girdi.resolve()
    if girdi.is_dir():
        goruntuler = sorted(p for p in girdi.rglob("*") if p.is_file() and p.suffix.lower() in uzantilar)
    elif girdi.is_file() and girdi.suffix.lower() in uzantilar:
        goruntuler = [girdi]
    else:
        return jsonify(error="Görüntü yolu bulunamadı veya desteklenmeyen dosya türü."), 400
    if not goruntuler:
        return jsonify(error="Seçilen klasörde desteklenen görüntü bulunamadı."), 400
    with SAHI_KILIT:
        if SAHI_IS["calisiyor"]:
            return jsonify(error="Bir SAHI analizi zaten sürüyor. Bitmesini bekleyin ya da iptal edin."), 409
        SAHI_IS.update(calisiyor=True, i=0, n=len(goruntuler), ad=None, iptal=False, sonuc=None, hata=None,
                       baslangic=time.time())
    threading.Thread(target=_sahi_calistir, args=(model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz),
                     daemon=True).start()
    return jsonify(ok=True, basladi=True, n=len(goruntuler)), 202


@app.get("/api/sahi/durum")
def api_sahi_durum():
    with SAHI_KILIT:
        d = dict(SAHI_IS)
    d["gecen_sn"] = round(time.time() - d.pop("baslangic")) if d["calisiyor"] else None
    return jsonify(d)


@app.post("/api/sahi/iptal")
def api_sahi_iptal():
    with SAHI_KILIT:
        if not SAHI_IS["calisiyor"]:
            return jsonify(ok=False, mesaj="Süren bir SAHI analizi yok.")
        SAHI_IS["iptal"] = True
    return jsonify(ok=True, mesaj="İptal istendi; işlenmekte olan görüntü bitince durur.")


@app.get("/api/sahi_oneri")
def api_sahi_oneri():
    try:
        from sahi_analiz import sahi_onerisi
        return jsonify(ok=True, **sahi_onerisi(int(request.args.get("w", 0)), int(request.args.get("h", 0)),
                                               float(request.args.get("kucuk_oran", 0.0))))
    except Exception as e:
        return jsonify(error=str(e)), 400


# ================================================================ Paket 3: desteklenen YOLO modelleri (Model Yönetimi)
DESTEKLENEN_MODELLER = [
    {"id": "yolo11n.pt", "ad": "YOLO11n (nano)", "boyut": "6,2 MB", "hiz": "En hızlı", "vram": "~2 GB"},
    {"id": "yolo11s.pt", "ad": "YOLO11s (small)", "boyut": "19,2 MB", "hiz": "Hızlı", "vram": "~3 GB"},
    {"id": "yolo11m.pt", "ad": "YOLO11m (medium)", "boyut": "40,5 MB", "hiz": "Orta", "vram": "~5 GB"},
    {"id": "yolov8n.pt", "ad": "YOLOv8n (nano)", "boyut": "6,2 MB", "hiz": "En hızlı", "vram": "~2 GB"},
    {"id": "yolov8s.pt", "ad": "YOLOv8s (small)", "boyut": "22,5 MB", "hiz": "Hızlı", "vram": "~3 GB"},
    {"id": "yolov8m.pt", "ad": "YOLOv8m (medium)", "boyut": "52,0 MB", "hiz": "Orta", "vram": "~5 GB"},
]


def _model_var_mi(model_id):
    """Model dosyası bu bilgisayarda mevcut mu? (weights/, BASE, cwd ve ultralytics cache)."""
    adaylar = [O.AGIRLIK_KLASORU / model_id, Path(model_id), BASE / model_id]
    try:
        import ultralytics
        adaylar.append(Path(ultralytics.__file__).resolve().parent.parent / model_id)
    except Exception:  # noqa: BLE001
        pass
    return any(p.exists() for p in adaylar)


@app.get("/api/desteklenen_modeller")
def api_desteklenen_modeller():
    """Model Yönetimi (YOLO11) sekmesi için desteklenen modeller ve kurulu durumları."""
    return jsonify(modeller=[{**m, "var": _model_var_mi(m["id"])} for m in DESTEKLENEN_MODELLER])


MODEL_INDIRME = {}   # id -> {"durum": "indiriliyor" | "hazir" | "hata", "mesaj": str}
MODEL_INDIRME_KILIT = threading.Lock()


def _model_indir_calistir(model_id):
    try:
        from ultralytics import YOLO
        YOLO(model_id)   # indirme tetiklenir
        durum = {"durum": "hazir", "mesaj": f"{model_id} indirildi ve hazır."}
    except Exception as e:  # noqa: BLE001
        app.logger.exception("Model indirilemedi: %s", model_id)
        durum = {"durum": "hata", "mesaj": f"İndirme başarısız: {e}"}
    with MODEL_INDIRME_KILIT:
        MODEL_INDIRME[model_id] = durum


@app.post("/api/model_indir")
def api_model_indir():
    """Desteklenen bir YOLO modelini arka planda indirir (v5.7: istek artık indirme bitene kadar beklemez).
    Durum /api/model_indir/durum?id=... ile izlenir."""
    veri = request.get_json(silent=True) or {}
    model_id = str(veri.get("id", "")).strip()
    if model_id not in {m["id"] for m in DESTEKLENEN_MODELLER}:
        return jsonify(error="Desteklenmeyen model."), 400
    if _model_var_mi(model_id):
        return jsonify(ok=True, id=model_id, durum="hazir", mesaj=f"{model_id} zaten hazır.")
    with MODEL_INDIRME_KILIT:
        if (MODEL_INDIRME.get(model_id) or {}).get("durum") == "indiriliyor":
            return jsonify(ok=True, id=model_id, durum="indiriliyor", mesaj=f"{model_id} zaten indiriliyor.")
        MODEL_INDIRME[model_id] = {"durum": "indiriliyor", "mesaj": f"{model_id} indiriliyor…"}
    threading.Thread(target=_model_indir_calistir, args=(model_id,), daemon=True).start()
    return jsonify(ok=True, id=model_id, durum="indiriliyor", mesaj=f"{model_id} indiriliyor…"), 202


@app.get("/api/model_indir/durum")
def api_model_indir_durum():
    model_id = request.args.get("id", "")
    with MODEL_INDIRME_KILIT:
        d = dict(MODEL_INDIRME.get(model_id) or {})
    if not d:
        d = {"durum": "hazir" if _model_var_mi(model_id) else "yok", "mesaj": ""}
    return jsonify(id=model_id, **d)


@app.get("/api/gpu_oneri")
def api_gpu_oneri():
    """GPU VRAM'ine göre güvenli imgsz önerisi (büyük değer belleği doldurabilir).
    Başarısız olursa güvenli varsayılan 640 döner."""
    try:
        import torch
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            vram = props.total_memory / (1024 ** 3)
            if vram >= 12:
                imgsz = 1280
            elif vram >= 8:
                imgsz = 960
            elif vram >= 6:
                imgsz = 640
            else:
                imgsz = 512
            return jsonify(ok=True, gpu=props.name, vram_gb=round(vram, 1),
                          onerilen_imgsz=imgsz,
                          mesaj=f"{props.name} ({vram:.1f} GB VRAM) için güvenli imgsz: {imgsz}")
        return jsonify(ok=True, gpu=None, vram_gb=0, onerilen_imgsz=640,
                      mesaj="GPU bulunamadı; CPU için güvenli imgsz: 640")
    except Exception as e:  # noqa: BLE001
        return jsonify(ok=True, gpu=None, vram_gb=0, onerilen_imgsz=640,
                      mesaj=f"GPU bilgisi alınamadı ({e}); güvenli varsayılan imgsz: 640")


@app.get("/model")
def model_sayfasi():
    return redirect("/?tab=model")


@app.get("/sahi")
def sahi_sayfasi():
    return redirect("/?tab=sahi")


@app.get("/rehber")
def rehber_sayfasi():
    return redirect("/?tab=kilavuz")


@app.get("/modela")
def modela_sayfasi():
    return redirect("/model")


# ================================================================ Production: standart hata cevapları ve sağlık kontrolü
@app.errorhandler(404)
def _hata_404(e):
    if request.path.startswith("/api/"):
        return jsonify(ok=False, error=f"İşlem adresi tanımlı değil: {request.path}. Güncel uygulamayı yeniden başlatıp sayfayı yenile.", path=request.path), 404
    return Response(ERISIM_YOK_SAYFASI if False else "Sayfa bulunamadı.", status=404, mimetype="text/plain; charset=utf-8")


@app.errorhandler(500)
def _hata_500(e):
    if request.path.startswith("/api/"):
        return jsonify(ok=False, error="Sunucu hatası.", detail=str(e)), 500
    return Response("Sunucu hatası.", status=500, mimetype="text/plain; charset=utf-8")


@app.get("/health")
def health():
    return jsonify(ok=True, status="healthy", configured=bool(CFG.get("configured")), theme=CFG.get("theme", "default"))


# ================================================================ Dataset sağlık analizi (salt okunur)
@app.get("/api/dataset/saglik")
def api_dataset_saglik():
    if not CFG.get("configured") or not CFG.get("images"):
        return jsonify(ok=False, error="Veri kümesi seçilmemiş."), 400
    images_dir = Path(CFG["images"])
    labels_dir = Path(CFG["labels"]) if CFG.get("labels") else images_dir
    classes = read_classes()
    exts = O.IMG_EXTS if hasattr(O, "IMG_EXTS") else {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    img_files = []
    try:
        for e in os.scandir(images_dir):
            if e.is_file() and Path(e.name).suffix.lower() in exts:
                img_files.append(e.name)
    except OSError:
        img_files = []
    img_stems = {Path(n).stem for n in img_files}
    txt_files = []
    try:
        for e in os.scandir(labels_dir):
            if e.is_file() and e.name.lower().endswith(".txt") and e.name != "classes.txt":
                txt_files.append(e.name)
    except OSError:
        txt_files = []
    txt_stems = {Path(n).stem for n in txt_files}

    eksik_label = sorted(img_stems - txt_stems)
    yetim_txt = sorted(txt_stems - img_stems)
    bozuk_txt = []
    fazla_sinif = 0
    kutu_toplam = 0
    for name in txt_files:
        stem = Path(name).stem
        if stem not in img_stems:
            continue
        try:
            with open(labels_dir / name, encoding="utf-8", errors="replace") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    parca = satir.split()
                    if len(parca) != 5:
                        bozuk_txt.append(name)
                        break
                    try:
                        c = int(parca[0])
                        vals = [float(x) for x in parca[1:]]
                    except ValueError:
                        bozuk_txt.append(name)
                        break
                    if any(v < 0 or v > 1 for v in vals) or c < 0 or c >= len(classes):
                        if c >= len(classes):
                            fazla_sinif += 1
                        bozuk_txt.append(name)
                        break
                    kutu_toplam += 1
        except OSError:
            bozuk_txt.append(name)

    # bozuk resim kontrolü (PIL ile)
    bozuk_resim = []
    try:
        from PIL import Image as _PILImage
        for name in img_files:
            try:
                with _PILImage.open(images_dir / name) as im:
                    im.verify()
            except Exception:  # noqa: BLE001
                bozuk_resim.append(name)
    except Exception:  # noqa: BLE001
        bozuk_resim = []

    # YAML kontrolü
    yaml_var = False
    for cand in (labels_dir / "data.yaml", images_dir.parent / "data.yaml", labels_dir.parent / "data.yaml"):
        if cand.exists():
            yaml_var = True
            break

    # Sağlık puanı
    toplam = len(img_files)
    sorun_sayisi = len(eksik_label) + len(yetim_txt) + len(set(bozuk_txt)) + len(bozuk_resim) + fazla_sinif
    if toplam == 0:
        puan = 0
        renk = "kirmizi"
    else:
        oran = sorun_sayisi / max(1, toplam)
        if oran == 0 and yaml_var:
            puan = 100
            renk = "yesil"
        elif oran < 0.1:
            puan = 80
            renk = "sari"
        else:
            puan = max(0, 100 - int(oran * 100))
            renk = "kirmizi"

    oneriler = []
    if eksik_label:
        oneriler.append(f"{len(eksik_label)} görüntüde etiket (.txt) eksik.")
    if yetim_txt:
        oneriler.append(f"{len(yetim_txt)} etiket dosyası görüntüyle eşleşmiyor (yetim).")
    if bozuk_txt:
        oneriler.append(f"{len(set(bozuk_txt))} etiket dosyası bozuk/geçersiz.")
    if bozuk_resim:
        oneriler.append(f"{len(bozuk_resim)} görüntü dosyası bozuk.")
    if fazla_sinif:
        oneriler.append(f"{fazla_sinif} kutu geçersiz sınıf indeksi içeriyor.")
    if not yaml_var:
        oneriler.append("data.yaml bulunamadı.")
    if not oneriler:
        oneriler.append("Dataset sağlıklı görünüyor.")

    return jsonify(ok=True, toplam_goruntu=toplam, toplam_etiket=len(txt_files), kutu_toplam=kutu_toplam,
                   eksik_label=eksik_label[:50], yetim_txt=yetim_txt[:50], bozuk_txt=sorted(set(bozuk_txt))[:50],
                   bozuk_resim=bozuk_resim[:50], fazla_sinif=fazla_sinif, yaml_var=yaml_var,
                   puan=puan, renk=renk, oneriler=oneriler)


from web_egitim import WebIsler
WEB_ISLER = WebIsler(app, globals())

if __name__ == "__main__":
    main()
