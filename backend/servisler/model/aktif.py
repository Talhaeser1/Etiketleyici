"""Tek aktif model kaydı (Paket 1): "şu an hangi model seçili" sorusunun tek cevabı.

Modeller üç kaynaktan gelir ve hepsi aynı listede toplanır:
  hazir      — weights/ (ya da proje kökü) altındaki indirilmiş YOLO ağırlıkları, kimlik = dosya adı
  tur        — aktif öğrenme turlarının best.pt'leri, kimlik = tur numarası
  kutuphane  — Model sayfasından eklenen kendi best.pt'lerin, kimlik = model kütüphanesi kimliği

Yalnızca diskte gerçekten var olan modeller listelenir. Kayıt <çalışma>/aktif_model.json'dadır;
sayfalar /api/model/aktif üzerinden okur ve yazar.

Köprü (kırılmaması gereken yer): aktif öğrenme turu başlangıç ağırlığını `ayarlar.model`'den okuyor
(servisler/egitim/tur.py: egitim_baslangici). Kaynak "hazir" seçilince `ayarlar.model` de güncellenir,
böylece eski davranış aynen sürer. Tur/kütüphane modeli seçilince `ayarlar.model`e dokunulmaz;
onun yerine egitim_baslangici() aktif ağırlığı başlangıç ağırlığı olarak kullanır (bkz. egitim_agirligi).

v5.12: seçilen model TEK geçerli modeldir. Eğitim, "eğitmeden etiket öner" ve videoda etiketleme hep bu
ağırlığı kullanır; uygulama kendi uyumluluk aramasıyla diskteki başka bir best.pt'ye geçmez.
"""
import time
from pathlib import Path

from backend.cekirdek.config import AGIRLIK_KLASORU, BASE
from backend.depolama.calisma import calisma
from backend.depolama.siniflar import read_classes
from backend.utils.cikarim import sinif_eslemesi, sinif_hatasi
from backend.servisler.ayarlar import ayar_yaz_tek, ayarlar_oku
from backend.servisler.model import model_kutuphane as MK
from backend.servisler.model.listeler import model_listesi
from backend.utils import ortak as O

KAYNAKLAR = ("hazir", "tur", "kutuphane")
# "dışarıdan" yanıltıcıydı: kütüphanedeki modellerin çoğu bu uygulamanın Eğitim Pipeline'ında eğitilir
KAYNAK_ADI = {"hazir": "hazır", "tur": "eğitilmiş", "kutuphane": "kütüphane"}


def _kayit_yolu():
    return calisma("aktif_model.json")


def _hazir_dosyalar():
    """weights/ ve proje kökündeki .pt dosyaları (SAM ağırlıkları hariç, model seçenekleriyle aynı kural)."""
    bulunan = {}
    for p in [*AGIRLIK_KLASORU.glob("*.pt"), *BASE.glob("*.pt")]:
        if p.name.lower().startswith(("sam", "mobile_sam")) or p.name in bulunan:
            continue
        bulunan[p.name] = p
    return bulunan


def _kutuphane_metrik(m):
    """Kütüphane modelinin kendi eğitiminden okunan en iyi epoch ölçüleri: (mAP50, mAP50-95)."""
    en_iyi = ((m.get("egitim") or {}).get("en_iyi") or {})
    return en_iyi.get("mAP50"), en_iyi.get("mAP50_95")


def secenekler():
    """Diskte var olan bütün modeller, tek biçimde. Sıra: kütüphane (yeni → eski), turlar, hazır ağırlıklar."""
    liste = []
    for m in MK.listele(calisma("modeller")):
        map50, map5095 = _kutuphane_metrik(m)
        liste.append({"kaynak": "kutuphane", "kimlik": m["kimlik"], "ad": m.get("ad") or m["kimlik"],
                      "yol": m["agirlik"], "map50": map50, "map5095": map5095,
                      "imgsz": m.get("imgsz"), "genislik": m.get("genislik") or 0, "eklenme": m.get("eklenme"),
                      # Kütüphane modelleri bu uygulamanın dışında (Eğitim Pipeline ya da masaüstü) resmin TAMAMIYLA
                      # eğitilir. Ön küçültme (genislik) olmasa da tam karedir; parçalı tahmin onları bozar.
                      "tam_kare": bool(m.get("tam_kare", True)), "sinif_adlari": m.get("sinif_adlari")})
    for m in model_listesi():
        dis = m.get("dis") or {}
        liste.append({"kaynak": "tur", "kimlik": str(m["tur"]), "ad": f"Tur {m['tur']}" + (f" · {dis['ad']}" if dis.get("ad") else ""),
                      "yol": m["agirlik"], "map50": m.get("map50"), "map5095": m.get("map5095"),
                      "imgsz": dis.get("imgsz") or m.get("imgsz", 640), "genislik": int(dis.get("genislik") or m.get("genislik") or 0),
                      "tam_kare": bool(dis.get("tam_kare")), "eklenme": None, "sinif_adlari": None,
                      "olcum_turu": bool(dis)})
    for ad, p in sorted(_hazir_dosyalar().items()):
        liste.append({"kaynak": "hazir", "kimlik": ad, "ad": ad, "yol": str(p), "map50": None, "map5095": None,
                      "imgsz": 640, "genislik": 0, "tam_kare": True, "eklenme": None, "sinif_adlari": None})
    _olcum_kopyalarini_birlestir(liste)
    siniflar = read_classes()
    for m in liste:
        adlar = m.get("sinif_adlari")
        if adlar is None:
            adlar = MK.sinif_adlari(m["yol"])
        m["sinif_adlari"] = adlar
        esle = sinif_eslemesi(adlar, siniflar)
        isimler = adlar if isinstance(adlar, dict) else dict(enumerate(adlar or []))
        uyumlu = any(v is not None for v in esle.values())
        eslesen = [isimler[k] for k, v in esle.items() if v is not None]
        m["sinif_uyumu"] = {"eslesen": eslesen,
                            "eslesmeyen": [isimler[k] for k, v in esle.items() if v is None],
                            "eksik": [ad for ad in siniflar if str(ad).strip().lower() not in
                                      {str(e).strip().lower() for e in eslesen}],
                            "biliniyor": adlar is not None, "uyumlu": uyumlu,
                            "uyari": None if uyumlu else sinif_hatasi(siniflar)}
        m["anahtar"] = f"{m['kaynak']}:{m['kimlik']}"
        m["kaynak_adi"] = KAYNAK_ADI[m["kaynak"]]
    return liste


def _ayarlar(m):
    return bool(m.get("tam_kare")), int(m.get("imgsz") or 0), int(m.get("genislik") or 0)


def _olcum_kopyalarini_birlestir(liste):
    """Eğitimsiz ölçüm turu, ölçtüğü modelin birebir kopyasını kendi klasörüne koyar (turlar/tur_N/egitim_dis/).
    Kütüphanedeki model de listede olduğu için aynı best.pt iki satırda ("yolo11m…/best.pt" ve "Tur 6 · yolo11m…")
    görünüyor, seçim birinden ötekine geçince model kaybolmuş sanılıyordu.

    İçerik özeti kütüphane kimliğine eşit VE tahmin ayarları (tam kare, imgsz, ön küçültme) aynıysa tur satırı
    kütüphane satırına katılır: ad kullanıcınınki kalır, mAP uygulamanın sabit test setindeki ölçümüdür (en yeni
    tur). Ayarlar farklıysa iki satır ayrı kalır, çünkü farklı davranırlar. Hiçbir dosyaya dokunulmaz."""
    kutuphane = {m["kimlik"]: m for m in liste if m["kaynak"] == "kutuphane"}
    if not kutuphane:
        return
    kalan = []
    for m in liste:   # turlar yeniden eskiye: ilk eşleşen en yeni ölçümdür
        if m["kaynak"] == "tur" and m.get("olcum_turu"):
            try:
                k = kutuphane.get(O.dosya_ozeti(m["yol"])[:16])
            except OSError:
                k = None
            if k and _ayarlar(k) == _ayarlar(m):
                k.setdefault("birlesen_turlar", []).append(m["kimlik"])
                if k.get("olcum") != "test" and m.get("map50") is not None:
                    k.update(map50=m["map50"], map5095=m.get("map5095"), olcum="test")
                continue
        kalan.append(m)
    liste[:] = kalan


def acik_secim():
    """Kullanıcının AÇIKÇA yaptığı seçimin kaydı (dict) ya da None. Model listesini çıkarmaz: ucuz."""
    kayit = O.json_oku(_kayit_yolu(), None)
    return kayit if isinstance(kayit, dict) and kayit.get("kaynak") in KAYNAKLAR else None


def _bul(kaynak, kimlik, liste=None):
    liste = secenekler() if liste is None else liste
    for m in liste:
        if m["kaynak"] == kaynak and m["kimlik"] == str(kimlik):
            return m
    if kaynak == "tur":   # tur satırı aynı dosyalı kütüphane satırına katıldıysa seçim onu bulur
        for m in liste:
            if str(kimlik) in m.get("birlesen_turlar", []):
                return m
    return None


def oku(liste=None):
    """(aktif model ya da None, uyarı metni ya da None).

    Kayıt her okunuşta güncel listeyle doğrulanır: dosyası silinmiş model aktif kalmaz, uyarı döner.
    Hiç seçim yapılmamışsa eski varsayılan korunur: en son başarılı tur (Videoyu etiketle bunu seçiyordu),
    o da yoksa ayarlar.model'deki hazır ağırlık. Bu durumda kayıtta `varsayilan: True` olur."""
    liste = secenekler() if liste is None else liste
    kayit = O.json_oku(_kayit_yolu(), None)
    if isinstance(kayit, dict) and kayit.get("kaynak") in KAYNAKLAR:
        m = _bul(kayit["kaynak"], kayit.get("kimlik"), liste)
        if m:
            return {**m, "secildi": kayit.get("secildi"), "varsayilan": False}, None
        return None, (f"Daha önce seçtiğin model ({kayit.get('ad') or kayit.get('kimlik')}) artık diskte yok. "
                      "Listeden yeni bir model seç.")
    m = next((x for x in liste if x["kaynak"] == "tur"), None) or _bul("hazir", ayarlar_oku()["model"], liste)
    return ({**m, "secildi": None, "varsayilan": True}, None) if m else (None, None)


def sec(kaynak, kimlik):
    """Aktif modeli değiştirir. Model bulunamazsa ValueError. Yeni kaydı döner."""
    if kaynak not in KAYNAKLAR:
        raise ValueError(f"Model kaynağı 'hazir', 'tur' ya da 'kutuphane' olmalı (verilen: {kaynak!r}).")
    m = _bul(kaynak, kimlik)
    if m is None:
        raise ValueError("Seçilen model bulunamadı (dosyası silinmiş olabilir). Listeyi yenile.")
    kayit = {"kaynak": m["kaynak"], "kimlik": m["kimlik"], "ad": m["ad"], "yol": m["yol"],
             "secildi": time.strftime("%Y-%m-%d %H:%M")}
    yol = _kayit_yolu()
    yol.parent.mkdir(parents=True, exist_ok=True)   # veri klasörü yeni seçildiyse çalışma klasörü henüz olmayabilir
    O.json_yaz(yol, kayit)
    # Köprü: aktif öğrenme başlangıç ağırlığını ayarlar.model'den okuyor. Değer zaten oysa yazılmaz: Ayarlar
    # kaydı yalnızca varsayılandan farklı değerleri saklar, buradan ikinci kez yazmak varsayılana eşit modeli
    # kalıcı bir "elle değiştirildi" kaydına çeviriyordu.
    if m["kaynak"] == "hazir" and ayarlar_oku()["model"] != m["kimlik"]:
        ayar_yaz_tek("model", m["kimlik"])
    return {**m, "secildi": kayit["secildi"], "varsayilan": False}


def agirlik():
    """Aktif modelin diskteki ağırlık yolu (dict) ya da None. Servisler bunu kullanır."""
    m, _ = oku()
    return m


EGITILMIS_KAYNAKLAR = ("tur", "kutuphane")   # bu veri setiyle eğitilmiş, sıcak başlangıç olabilen modeller


def egitim_agirligi(siniflar, okunan=None):
    """Kullanıcının AÇIKÇA seçtiği model, aktif öğrenme turunun başlangıç ağırlığıdır. Seçim yoksa None.

    v5.12: seçim her yerde geçerli. Eskiden yalnızca kütüphane modelleri kabul ediliyordu; tur modeli
    seçilince egitim_baslangici() kendi uyumluluk aramasını yapıp diskte bulduğu başka bir best.pt'ye
    geçebiliyordu ("ben bir model seçiyorum, uygulama başka pt'ler buluyor"). Artık tur ağırlıkları da
    doğrudan kabul edilir; aynı tek model eğitimde, etiket önerisinde ve videoda kullanılır.

    Hazır ağırlıklar burada dönmez: onlar ayarlar.model köprüsünden geçer ve "eğitilmiş" sayılmaz.
    Sınıf adları biliniyor ve uygulamanınkilerle tutmuyorsa model yine kullanılır, ama `sinif_uyari`
    doldurulur: sessizce başka bir ağırlığa düşmek kullanıcının seçimini görünmez biçimde eziyordu.
    Tur ağırlıklarının sınıf listesi kayıtlı olmadığı için onlarda uyarı üretilmez.
    /api/durum her saniye bu yolu geçtiği için önce küçük kayıt dosyasına bakılır, model listesi ancak
    gerekiyorsa çıkarılır. okunan: çağıran oku()'yu zaten yaptıysa onun sonucu (listeyi ikinci kez çıkarmamak için)."""
    kayit = acik_secim()
    if not kayit or kayit["kaynak"] not in EGITILMIS_KAYNAKLAR:
        return None
    m, _ = okunan if okunan is not None else oku()
    if not m or m["kaynak"] not in EGITILMIS_KAYNAKLAR or not Path(m["yol"]).is_file():
        return None
    adlar = m.get("sinif_adlari")
    uyari = None
    if adlar and [str(a).lower() for a in adlar] != [str(s).lower() for s in siniflar]:
        uyari = (f"Seçtiğin model şu sınıflarla eğitilmiş: {', '.join(str(a) for a in adlar)}. "
                 f"Uygulamada şu an şu sınıflar var: {', '.join(str(s) for s in siniflar)}. "
                 "Eğitim yine bu modelden başlar; sınıf sıraları tutmuyorsa sonuçlar bozulabilir.")
    return {**m, "sinif_uyari": uyari}
