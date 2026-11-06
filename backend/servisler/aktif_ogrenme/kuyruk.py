"""Öneri sırası (kuyruk): karelerin rolü, sınıf sayımı, öncelik bağlamı, gizli adaylar ve kuyruğun kurulması.
Refactor Adım 4'te app.py'den taşındı. model_etiket_kokleri ve oneri_kutulari döngüsel import olmasın diye
model_etiket.py yerine burada (kullanıcı kararı)."""
import random
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import GIZLI_ALT_ORAN, KUYRUK_SURUM
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiketli_kume
from backend.depolama.goruntuler import goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.ayarlar import ayarlar_oku
from backend.utils import ortak as O


def sinif_sayim(zorla=False):
    """Etiketli (ve kullanıcı onaylı) karelerdeki kutuların sınıf histogramı: {"0": 1200, "1": 95}.
    Sınıf dengesi bileşeni bunu kullanır. Etiket listesi değişmedikçe yeniden sayılmaz; değişince
    yalnızca eklenen dosyalar okunur, bütün klasör baştan taranmaz."""
    if zorla:
        st._ETK["zaman"] = 0.0
    kume = etiketli_kume() - model_etiket_kokleri()
    if not zorla and st._SINIF["surum"] == st._ETK["surum"] and st._SINIF.get("kume") is not None:
        return st._SINIF["sayim"]
    eski = None if zorla else st._SINIF.get("kume")
    sayim = dict(st._SINIF["sayim"]) if eski is not None else {}
    if eski is None:
        eski, sayim = frozenset(), {}
    for kok in kume - eski:
        for c, *_ in O.etiket_oku(st.CFG["labels"] / (kok + ".txt")):
            sayim[str(int(c))] = sayim.get(str(int(c)), 0) + 1
    if eski - kume:  # dosya silinmiş ya da M etiketi onaylanmış: güvenli yol, baştan say (nadir)
        sayim = {}
        for kok in kume:
            for c, *_ in O.etiket_oku(st.CFG["labels"] / (kok + ".txt")):
                sayim[str(int(c))] = sayim.get(str(int(c)), 0) + 1
    for i in range(len(read_classes())):
        sayim.setdefault(str(i), 0)
    st._SINIF.update(surum=st._ETK["surum"], sayim=sayim, kume=kume)
    return sayim


def oncelik_agirlik():
    agirlik, acik = P.agirlik_oku(calisma("oncelik.json"))
    return P.eski_ayarla_uyumlu(agirlik, ayarlar_oku(), acik)


def oncelik_baglam():
    """Bileşenlerin kare dışından ihtiyaç duyduğu bilgi (sınıf histogramı, sınıf listesi)."""
    return {"siniflar": read_classes(), "sinif_sayim": sinif_sayim()}


def model_etiket_kokleri():
    """Modelin toplu etiketlediği ama kullanıcının henüz kontrol etmediği kareler (kök adlar)."""
    return {Path(a).stem for a in st.DURUM.get("model_etiket", [])}


def rol(ad):
    if ad in st.ROL["test"]:
        return "test"
    if ad in st.ROL["tampon"]:
        return "tampon"
    return "havuz"


def roller_guncelle():
    st.ROL["test"] = set(st.DURUM.get("test", []))
    st.ROL["tampon"] = set(st.DURUM.get("tampon", []))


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
    t = st.DURUM.get("tahmin")
    if not t:
        st.DURUM["kuyruk"], st.DURUM["kuyruk_skor"] = [], {}
        return
    kareler = (O.json_oku(Path(t["dizin"]) / "ozet.json", {}) or {}).get("kareler", {})
    adlar = [a for a in O.dogal_sirala(kareler) if rol(a) == "havuz"]
    if ayar["secim"] in ("aktif", "celisen", "az_sinif"):
        agirlik, baglam = oncelik_agirlik(), oncelik_baglam()
        bilesen = {"celisen": "ogretmen_ogrenci", "az_sinif": "sinif_dengesi"}.get(ayar["secim"])
        skor = {a: round((P.hesapla(kareler[a], baglam, agirlik)["deger"].get(bilesen) or 0)
                         if bilesen else P.hesapla(kareler[a], baglam, agirlik)["oncelik"], 4) for a in adlar}
        sira = sorted(adlar, key=lambda a: -skor[a])
    else:
        skor = {}
        sira = adlar[:]
        random.Random(t["tur"]).shuffle(sira)
    st.DURUM["kuyruk_secim"] = {"yontem": ayar["secim"], "ayar": {}, "neden": {}}
    if ayar["secim"] in ("tipik", "kapsama", "ppal"):
        import numpy as np
        from backend.servisler.aktif_ogrenme.toplu_secim import sec
        etiketli = etiketli_kume() - model_etiket_kokleri()
        adlar = [a for a in adlar if Path(a).stem not in etiketli]
        agirlik, baglam = oncelik_agirlik(), oncelik_baglam()
        skor = {a: round(P.hesapla(kareler[a], baglam, agirlik)["oncelik"], 4) for a in adlar}
        sira = sorted(adlar, key=lambda a: -skor[a])
        try:
            xs, ev = None, None
            if ayar["secim"] != "ppal":
                with np.load(Path(t["dizin"]) / "vektorler.npz", allow_pickle=False) as z:
                    v = dict(zip(z["adlar"].tolist(), z["vektorler"]))
                xs = np.asarray([v[a] for a in adlar])
                ev = np.asarray([x for a, x in v.items() if Path(a).stem in etiketli and rol(a) == "havuz"])
            elif any("U" not in kareler[a] for a in adlar):
                raise ValueError("Bu turun entropi toplamları yok; yeniden tahmin gerekli.")
            ilk, neden = sec(ayar["secim"], adlar, xs, ev, {a: kareler[a].get("U", 0) for a in adlar},
                             int(ayar["tur_buyuklugu"]), t["tur"], ayar)
            sira = ilk + [a for a in sira if a not in set(ilk)]
            st.DURUM["kuyruk_secim"].update(ayar={k: ayar.get(k) for k in ("kapsama_derece", "ppal_havuz")}, neden=neden)
        except (OSError, KeyError, ValueError) as e:
            st.DURUM["kuyruk_secim"].update(yontem="aktif", neden_yok=str(e))
    den = [a for a in st.DURUM.get("denetim", []) if a in kareler]
    dset = set(den)
    sira = [a for a in sira if a not in dset]
    b = int(ayar["tur_buyuklugu"])
    for i, a in enumerate(den):
        sira.insert(min(len(sira), int(round((i + 1) * b / (len(den) + 1))) + i), a)
    st.DURUM["kuyruk"], st.DURUM["kuyruk_skor"] = sira, skor
    st.DURUM["kuyruk_surum"] = KUYRUK_SURUM


def ham_olculer(t):
    """Son turun kare başına ham ölçüleri (ozet.json). Dosya tur boyunca değişmez, bir kez okunur."""
    if st._DETAY["anahtar"] != t["dizin"]:
        st._DETAY.update(anahtar=t["dizin"],
                      sonuc=(O.json_oku(Path(t["dizin"]) / "ozet.json", {}) or {}).get("kareler", {}))
    return st._DETAY["sonuc"]


def gizli_adaylar(t, esik):
    """Her kare için ön etiket eşiğinin hemen ALTINDA kalan aday kutular (eşiğin yarısı ile eşik arası), sınıf başına:
    {kare: {"1": [adet, en yüksek güven]}}.
    "Model bu nesneyi gördü ama eşiğin altında kaldığı için göstermedi" demektir. Bir sınıfın bulunma oranı (R)
    düşük ama AP'si iyiyse nesneler genelde buradadır: eşik onları gizliyordur. Tur ve eşik değişmedikçe yeniden
    okunmaz (her kare için tahmin dosyası bir kez okunur)."""
    anahtar = (t["dizin"], float(esik))
    if st._GIZLI["anahtar"] == anahtar:
        return st._GIZLI["sonuc"]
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
    st._GIZLI.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def kuyruk_gosterim(t):
    """Kare başına kullanıcıya gösterilecek hal: yıldız + özet + sebepler (sayı yok, Modül 6) + filtre kodları."""
    kareler = ham_olculer(t)
    agirlik = oncelik_agirlik()
    esik = float(ayarlar_oku()["conf_on_etiket"])
    anahtar = (t["dizin"], st._ETK["surum"], tuple(sorted(agirlik.items())), esik)
    if st._GOSTERIM["anahtar"] == anahtar:
        return st._GOSTERIM["sonuc"]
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
    st._GOSTERIM.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def oneri_kutulari(veri, ayar):
    """Bir karenin model kutuları. v3.5 modellerinin tahminleri temizlenmeden kaydedilmişti; onlara grup kutusu
    filtresi ve sınıf başına NMS burada uygulanır (yeniden eğitmeden düzelir). v3.6 tahminleri zaten temizdir."""
    k = veri.get("k", [])
    if veri.get("temiz"):
        return k
    return O.kutu_listesi_temizle(k, nms_iou=float(ayar["oneri_nms"]), grup=bool(ayar["grup_filtre"]))
