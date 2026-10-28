"""oncelik.py birim testleri (Faz 2 öncelik puanı, Faz 3 pseudo label kalitesi).

Çalıştırma:
    python testler/test_oncelik.py          (pytest gerekmez)
    pytest testler/test_oncelik.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.servisler.aktif_ogrenme import oncelik as P  # noqa: E402

BAGLAM = {"siniflar": ["insan", "tasit"], "sinif_sayim": {"0": 2000, "1": 50}}
AGIRLIK = P.varsayilan_agirliklar()


# ------------------------------------------------------------------ Faz 2: öncelik puanı
def test_agirlik_toplami_bire_yakin():
    assert abs(sum(AGIRLIK.values()) - 1.0) < 1e-9


def test_emin_kare_dusuk_oncelik_yuksek_yildiz():
    k = {"u": 0.05, "t": 0.0, "e": 0.1, "kopya": 0.0, "yogunluk": 0.1, "kucuk": 0.0, "n": 3,
         "sinif": {"0": 3}, "pq": 0.95, "ts": 0.0, "oynak": 0.0}
    g = P.gosterim(k, BAGLAM, AGIRLIK)
    assert g["yildiz"] == 5 and g["oncelik"] < 0.15


def test_karasiz_kare_yuksek_oncelik_dusuk_yildiz():
    k = {"u": 0.95, "t": 0.6, "e": 0.8, "kopya": 0.3, "yogunluk": 0.5, "kucuk": 0.2, "n": 9,
         "sinif": {"0": 9}, "pq": 0.3, "ts": 0.7, "oynak": 0.6}
    g = P.gosterim(k, BAGLAM, AGIRLIK)
    s = P.hesapla(k, BAGLAM, AGIRLIK)
    # Sık görülen sınıf (sınıf dengesi katkısı yok) olduğu halde öncelik yüksek, belirsizlik puanı çok yüksek
    assert g["yildiz"] <= 2 and g["oncelik"] > 0.5 and s["belirsizlik_puani"] > 0.7 and g["nedenler"]


def test_eksik_olculer_atlanir_ve_agirlik_normalize_edilir():
    """Eski turların özetinde yalnızca u, t, n var; puan yine 0-1 aralığında olmalı."""
    k = {"u": 0.5, "t": 0.5, "n": 4}
    s = P.hesapla(k, BAGLAM, AGIRLIK)
    assert 0.0 <= s["oncelik"] <= 1.0
    assert abs(s["oncelik"] - 0.5) < 1e-9   # iki bileşen de 0,5 ise sonuç 0,5


def test_sinif_dengesi_az_etiketleneni_one_alir():
    ortak = {"u": 0.2, "t": 0.0, "e": 0.2, "kopya": 0.0, "yogunluk": 0.2, "kucuk": 0.0, "n": 4}
    nadir = P.hesapla({**ortak, "sinif": {"1": 4}}, BAGLAM, AGIRLIK)["oncelik"]
    sik = P.hesapla({**ortak, "sinif": {"0": 4}}, BAGLAM, AGIRLIK)["oncelik"]
    assert nadir > sik


def test_bozuk_bilesen_sirayi_durdurmaz():
    """Bir bileşen hata verirse puan hesabı çökmemeli (diğerleriyle devam etmeli)."""
    k = {"u": 0.4, "t": 0.1, "sinif": "bozuk-veri", "n": 2}
    s = P.hesapla(k, BAGLAM, AGIRLIK)
    assert 0.0 <= s["oncelik"] <= 1.0


def test_eski_ayar_elle_verilen_agirligi_ezmez():
    a = dict(AGIRLIK, belirsizlik=0.05)
    ayar = {"agirlik_u": 0.9, "agirlik_t": 0.3, "titreme": True}
    assert P.eski_ayarla_uyumlu(a, ayar, acik={"belirsizlik"})["belirsizlik"] == 0.05
    assert P.eski_ayarla_uyumlu(a, ayar, acik=set())["belirsizlik"] == 0.9


def test_titreme_kapaliysa_agirligi_sifir():
    a = P.eski_ayarla_uyumlu(dict(AGIRLIK), {"agirlik_u": 0.7, "agirlik_t": 0.3, "titreme": False})
    assert a["titreme"] == 0.0


# ------------------------------------------------------------------ Faz 3: pseudo label kalitesi
def test_kutu_pq_iyi_kutu_yuksek_kotu_kutu_dusuk():
    iyi = P.kutu_pq(0.95, 0.25, ogretmen=True, kararlilik=0.9, cakisma=False, boyut_orani=1.0)
    kotu = P.kutu_pq(0.3, 0.25, ogretmen=False, kararlilik=None, cakisma=True, boyut_orani=5.0)
    assert iyi > 0.85 > kotu and kotu < 0.3


def test_kutu_pq_ogretmen_yokken_de_calisir():
    """İlk turda öğretmen yoktur; ağırlık kalan bileşenlere dağılır."""
    v = P.kutu_pq(0.9, 0.25, ogretmen=None, kararlilik=None, cakisma=False, boyut_orani=1.0)
    assert 0.0 <= v <= 1.0 and v > 0.7


def test_kare_pq_tek_kotu_kutu_az_kutulu_kareyi_dusurur():
    assert P.kare_pq([0.95, 0.95, 0.2]) < P.kare_pq([0.95, 0.95, 0.9])


def test_kare_pq_kalabalik_karede_tek_kutu_her_seyi_bozmaz():
    """150 iyi kutunun arasındaki tek zayıf kutu kareyi 'emin değil' yapmamalı."""
    assert P.kare_pq([0.9] * 150 + [0.1]) > 0.8


def test_bos_kare_orta_seviye():
    assert P.seviye(P.kare_pq([])) == 2


def test_seviye_sinirlari():
    assert P.seviye(0.9) == 1 and P.seviye(0.7) == 2 and P.seviye(0.4) == 3
    assert P.seviye(0.7, yuksek=0.6, dusuk=0.3) == 1   # sınırlar ayarlanabilir


def test_eslestirme_sinifa_ve_iou_ya_bakar():
    n, iou, kullanildi = P.eslestir([[0, 0, 10, 10], [50, 50, 60, 60]], [0, 0],
                                    [[0, 0, 9, 10], [50, 50, 60, 60]], [0, 1])
    assert n == 1 and iou[0] > 0.8 and iou[1] == 0.0 and kullanildi.tolist() == [True, False]


def test_anlasmazlik_sinirlari():
    assert P.anlasmazlik(0, 0, 0) == 0.0          # ikisi de boş: anlaşıyorlar
    assert P.anlasmazlik(5, 5, 5) == 0.0          # tamamen aynı
    assert P.anlasmazlik(0, 3, 3) == 1.0          # hiç ortak kutu yok
    assert 0.0 < P.anlasmazlik(2, 3, 3) < 1.0


def test_ham_olculer_tek_gecisten_turetilir():
    kutular = [[0, 0, 40, 40], [5, 5, 45, 45], [500, 500, 520, 520]]
    o = P.ham_olculer(kutular, [0.9, 0.85, 0.3], [0, 0, 1], 1000, 1000, conf=0.25)
    assert o["n"] == 3 and o["sinif"] == {"0": 2, "1": 1}
    assert 0.0 <= o["e"] <= 1.0 and 0.0 <= o["kopya"] <= 1.0 and o["kucuk"] > 0


def test_pseudo_kalite_bileseni_tersine_cevirir():
    """PQ yüksekse öncelik katkısı düşük olmalı (kaliteli etiket beklemez)."""
    yuksek = P.hesapla({"u": 0.5, "pq": 0.95, "n": 2}, BAGLAM, AGIRLIK)["deger"]["pseudo_kalite"]
    dusuk = P.hesapla({"u": 0.5, "pq": 0.2, "n": 2}, BAGLAM, AGIRLIK)["deger"]["pseudo_kalite"]
    assert yuksek < 0.1 < dusuk


# ------------------------------------------------------------------ Faz 4: tam belirsizlik puanı
def test_konum_ve_sinif_belirsizligi_ham_olculerden():
    kutular = [[0, 0, 40, 40], [200, 200, 260, 260], [205, 205, 255, 255]]   # kenarda kesik + farklı sınıf çakışması
    o = P.ham_olculer(kutular, [0.9, 0.8, 0.7], [0, 0, 1], 1000, 1000, conf=0.25)
    assert o["konum"] > 0 and o["sinif_bel"] > 0


def test_belirsizlik_puani_yalnizca_guven_bilesenlerinden():
    """Sınıf dengesi önceliği değiştirir ama belirsizlik puanını (yıldızları) değiştirmez."""
    ortak = {"u": 0.4, "t": 0.1, "e": 0.3, "n": 4}
    a = P.hesapla({**ortak, "sinif": {"1": 4}}, BAGLAM, AGIRLIK)
    b = P.hesapla({**ortak, "sinif": {"0": 4}}, BAGLAM, AGIRLIK)
    assert abs(a["belirsizlik_puani"] - b["belirsizlik_puani"]) < 1e-12 and a["oncelik"] > b["oncelik"]


# ------------------------------------------------------------------ v4.2: göreli filtreler
def test_filtre_en_cok_yuzde_yirmi_ve_esitlikte_oncelik():
    """Her kare sebebi taşısa bile (ve değerler eşit olsa bile) filtre en çok %20 seçer; eşitlikte öncelik kazanır."""
    kayit = {f"k{i}": ({"titreme": 0.5}, ["titreme"], i / 100) for i in range(100)}
    u = P.filtre_uyelikleri(kayit)
    secilen = [a for a, g in u.items() if "tutarsiz" in g]
    assert len(secilen) == 20 and set(secilen) == {f"k{i}" for i in range(80, 100)}


def test_filtre_seyrek_sorunun_hepsini_gosterir():
    kayit = {f"k{i}": ({"kopya": 0.6 if i < 5 else 0.0}, ["kopya"] if i < 5 else [], 0.0) for i in range(100)}
    assert sum("kutu" in g for g in P.filtre_uyelikleri(kayit).values()) == 5


if __name__ == "__main__":
    testler = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    hata = 0
    for t in testler:
        try:
            t()
            print("  ✓", t.__name__)
        except Exception as e:  # noqa: BLE001
            hata += 1
            print("  ✗", t.__name__, "->", e)
    print(f"{len(testler) - hata}/{len(testler)} test geçti")
    sys.exit(1 if hata else 0)
