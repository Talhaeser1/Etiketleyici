"""Uygulama ayarları: tanımlar, okuma, doğrulama, tek ayar yazma, durum.json yazma ve model seçenekleri.
Refactor Adım 4'te app.py'den taşındı (plandaki cekirdek/ayarlar.py yerine: çalışma klasörüne ve görüntü listesine
eriştiği için servis katmanında; kullanıcı kararı)."""
import os

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE, MIN_ETIKETLI, MODELLER
from backend.depolama.calisma import calisma
from backend.depolama.goruntuler import goruntu_adlari
from backend.isciler import takip_onizleme as TP
from backend.utils import ortak as O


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


def model_secenekleri():
    # weights/ hazır ağırlıkların yeri; kökteki .pt dosyaları da eskisi gibi listelenir
    dosyalar = [*BASE.glob("*.pt"), *AGIRLIK_KLASORU.glob("*.pt")]
    yerel = sorted({p.name for p in dosyalar if not p.name.lower().startswith(("sam", "mobile_sam"))})
    return MODELLER + [m for m in yerel if m not in MODELLER]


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
    O.json_yaz(calisma("durum.json"), st.DURUM)


def ayar_yaz_tek(k, v):
    kayitli = O.json_oku(calisma("ayarlar.json"), {}) or {}
    kayitli[k] = v
    O.json_yaz(calisma("ayarlar.json"), kayitli)


AYAR_SINIR = {   # videoyu etiketle ayarları: (tür, en az, en çok)
    "benzerlik_esik": (float, 0.5, 1.0), "maks_bakis": (int, 1, 120), "guven": (float, 0.01, 0.95),
    "kayit_araligi": (int, 1, 600), "en_kisa_iz": (int, 1, 50), "atla_esik": (float, 0.5, 1.0),
    "imgsz": (int, 320, 1920), "test_pay": (int, 0, 600), "on_genislik": (int, 0, 8000),
    "bytetrack": (bool, None, None), "bosluk_doldur": (bool, None, None), "geri_bakis": (bool, None, None),
    "benzer_atla": (bool, None, None),
}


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
