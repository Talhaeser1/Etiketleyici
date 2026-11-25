"""Dondurulmuş test seti: seçimi, kurulması, onayı, eğitim/doğrulama ayrımı ve sayımlar.
Refactor Adım 4'te app.py'den taşındı. basarili_turlar döngüsel import olmasın diye egitim/tur.py yerine burada
(kullanıcı kararı)."""
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import MIN_ETIKETLI
from backend.depolama.etiketler import etiketli_kume
from backend.depolama.goruntuler import goruntu_adlari
from backend.servisler.aktif_ogrenme.kuyruk import model_etiket_kokleri, rol, roller_guncelle
from backend.servisler.aktif_ogrenme.model_etiket import model_etiketlenebilir
from backend.servisler.ayarlar import ayarlar_oku, durum_yaz
from backend.utils import ortak as O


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
    secim = st.DURUM.get("test_secim") or {}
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
    vset = set(st.DURUM.get("video_kareleri", []))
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
    st.DURUM["test"], st.DURUM["tampon"] = test_seti_hesapla(ayar)
    st.DURUM["test_surum"] = int(st.DURUM.get("test_surum", 0)) + 1  # arayüz listeyi yenilesin diye
    roller_guncelle()


def test_onayli():
    return bool(st.DURUM.get("test_onay")) or bool(basarili_turlar())


def basarili_turlar():
    return [t for t in st.DURUM.get("turlar", []) if t.get("durum") == "tamam"]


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
    s["ilk_model_var"] = bool(st.DURUM.get("son_basarili"))
    if not s["ilk_model_var"]:
        s["sonraki_kalan"] = max(0, ayar["ilk_egitim_esigi"] - s["havuz_etiketli"])
    else:
        s["sonraki_kalan"] = max(0, ayar["tur_buyuklugu"] - (s["havuz_etiketli"] - st.DURUM.get("son_baslangic_etiketli", 0)))
    s["test_eksik"] = s["test"] > 0 and s["test_etiketli"] < s["test"]
    s["etiketli_toplam"] = s["havuz_etiketli"] + s["test_etiketli"] + s["tampon_etiketli"] + s["model_etiketli"]
    s["etiketsiz"] = s["toplam"] - s["etiketli_toplam"]
    t = st.DURUM.get("tahmin")
    s["model_etiketlenebilir"] = len(model_etiketlenebilir()) if t else 0
    s["test_surum"] = st.DURUM.get("test_surum", 0)
    return s


def oto_egitim_kosulu(ayar=None):
    """Otomatik eğitimin başlaması için veriyle ilgili koşullar şu an sağlanıyor mu? (tur.oto_tetik bunu kullanır;
    ekran kartının meşguliyeti ve `oto_beklet` beklemesi ayrıca oto_tetik'te denetlenir.)"""
    ayar = ayar or ayarlar_oku()
    if not ayar["oto_egitim"]:
        return False
    s = sayimlar(ayar)
    if not test_onayli() or s["test_eksik"] or s["havuz_etiketli"] < MIN_ETIKETLI:
        return False
    return s["sonraki_kalan"] == 0


def dogrulama_ayir(etiketli, oran):
    """Etiketli havuz kareleri -> (doğrulama, eğitim). Kare adından sabit seçilir: aynı kare her turda aynı
    kümede kalır (doğrulama kareleri hiçbir zaman eğitime sızmaz). Veri bölümü paneli de aynı kuralı kullanır."""
    dogrulama = [a for a in etiketli if O.kume_payi(a) < oran]
    if len(dogrulama) < 2:
        dogrulama = sorted(etiketli, key=O.kume_payi)[:2]
    dset = set(dogrulama)
    return dogrulama, [a for a in etiketli if a not in dset]


def test_seti_kontrol():
    """İlk başarılı turdan önce, test setindeki hiçbir kare henüz etiketlenmemişse test setini güncel resim
    listesine göre yeniden seçer (örn. klasöre sonradan 1.000 fotoğraf eklendiyse)."""
    if basarili_turlar() or st.DURUM.get("test_onay"):
        return  # kullanıcı onayladı ya da ölçüm başladı: test seti sabit
    ayar = ayarlar_oku()
    mevcut = st.DURUM.get("test", [])
    kume = etiketli_kume()
    if any(Path(a).stem in kume for a in mevcut):
        return  # test setinde etiketli kare var (elle etiketlenmiş ya da etiketlilerden seçilmiş): sabit kalsın
    yeni, _ = test_seti_hesapla(ayar)
    if yeni == mevcut:
        return
    test_seti_kur(ayar)
    durum_yaz()
    print(f"[Bilgi] Resim sayısı değişti, test seti yeniden seçildi ({len(st.DURUM['test'])} kare).")


def test_seti_uygula(kaynak, yerlesim, sayi, tampon):
    """Test setini seçer ve sabitler (sunucu kilidi tutulurken çağrılır). Hata varsa mesajını döner."""
    if True:
        kume = etiketli_kume() - model_etiket_kokleri()
        etiketli = sum(1 for a in goruntu_adlari() if Path(a).stem in kume)
        ust = etiketli - MIN_ETIKETLI if kaynak == "etiketli" else len(goruntu_adlari()) - 1
        if sayi < 0 or sayi > max(0, ust):
            return (f"Kare sayısı 0 ile {max(0, ust)} arasında olmalı"
                    + (f" (eğitime en az {MIN_ETIKETLI} etiketli kare kalmalı)." if kaynak == "etiketli" else "."))
        st.DURUM["test_secim"] = {"sayi": sayi, "kaynak": kaynak, "yerlesim": yerlesim, "tampon": tampon}
        if basarili_turlar():  # sıfırlama: eski ölçümler yeni test setiyle karşılaştırılamaz
            for t in st.DURUM.get("turlar", []):
                if t.get("durum") == "tamam":
                    t["eski_test"] = True
            if st.DURUM.get("oto_beklet") == "plato":
                st.DURUM["oto_beklet"] = None
        test_seti_kur(ayarlar_oku())
        st.DURUM["test_onay"] = True
        if not st.DURUM.get("oto_beklet") and oto_egitim_kosulu():
            # Test setini onaylamak eğitim başlatma izni değildir. Koşullar onay anında zaten sağlanıyorsa (ör. hazır
            # etiketli veri seti) izleyici 2 sn içinde sorulmadan uzun bir eğitim başlatıyordu (2026-11-25). Otomatik
            # eğitim, kullanıcı "Otomatik eğitimi sürdür" diyene ya da eğitimi elle başlatana kadar bekler
            # (.xml içe aktarmadaki "ice_aktarma" beklemesiyle aynı düzenek).
            st.DURUM["oto_beklet"] = "test_onay"
        durum_yaz()
        return None
