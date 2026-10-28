"""etiketci.py birim testleri (v4.0 etiketçi modu).

Çalıştırma:
    python testler/test_etiketci.py      (pytest gerekmez)
"""
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.servisler.ekip import etiketci as E  # noqa: E402


def _depo():
    d = Path(tempfile.mkdtemp())
    return E.Depo(d / "etiketci.json", d / "tutarlilik")


def test_ekle_ve_bul():
    depo = _depo()
    a = depo.ekle("Ahmet Yılmaz")
    assert a.startswith("ahmet-yilmaz-") and len(a) > 20
    assert depo.bul(a)["ad"] == "Ahmet Yılmaz" and depo.bul("yanlis") is None


def test_ayni_isim_iki_kez_eklenemez():
    depo = _depo()
    depo.ekle("Ayşe")
    try:
        depo.ekle("ayşe")
        assert False, "hata bekleniyordu"
    except ValueError:
        pass


def test_davet_yetkisi_ve_inceleme_ana_etiketten_ayri():
    depo = _depo()
    bekleyen = depo.ekle("İnceleyen", "inceleme")
    dogrudan = depo.ekle("Doğrudan", "dogrudan")
    assert depo.yetki(bekleyen) == "inceleme" and depo.yetki(dogrudan) == "dogrudan"
    depo.inceleme_yaz("kare.jpg", bekleyen, "0 0.5 0.5 0.2 0.2\n")
    assert depo.inceleme_yolu("kare.jpg").read_text() == "0 0.5 0.5 0.2 0.2\n"
    assert depo.sahip("kare.jpg") is None
    try:
        depo.inceleme_yaz("kare.jpg", dogrudan, "")
        assert False, "başkası incelemedeki kareye yazamamalı"
    except ValueError:
        pass
    yeni = E.Depo(depo.yol, depo.tklasor)
    assert yeni.veri["inceleme"]["kare.jpg"]["kim"] == bekleyen
    yeni.inceleme_sil("kare.jpg")
    assert not yeni.inceleme_yolu("kare.jpg").exists()


def test_eski_davet_dogrudan_yetkiyle_calisir():
    depo = _depo()
    anahtar = depo.ekle("Eski")
    del depo.veri["etiketciler"][anahtar]["yetki"]
    assert depo.yetki(anahtar) == "dogrudan"


def test_erisim_kapatilinca_anahtar_gecersiz_ve_kareler_serbest():
    depo = _depo()
    a = depo.ekle("Can")
    depo.rezerve("k1.jpg", a)
    depo.aktiflik(a, False)
    assert depo.bul(a) is None and depo.kimde("k1.jpg") is None


def test_depo_diske_yazilir_ve_yeniden_okunur():
    depo = _depo()
    a = depo.ekle("Deniz")
    depo.sahip_yaz("k1.jpg", a)
    yeni = E.Depo(depo.yol, depo.tklasor)
    assert yeni.bul(a)["ad"] == "Deniz" and yeni.sahip("k1.jpg") == a


def test_ayni_kare_iki_kisiye_ayrilamaz():
    depo = _depo()
    a, b = depo.ekle("A"), depo.ekle("B")
    assert depo.rezerve("k1.jpg", a) == (True, a)
    assert depo.rezerve("k1.jpg", b) == (False, a)
    assert "k1.jpg" in depo.baskasinda(b) and "k1.jpg" not in depo.baskasinda(a)


def test_kisi_ayni_anda_tek_kare_tutar():
    depo = _depo()
    a = depo.ekle("A")
    depo.rezerve("k1.jpg", a)
    depo.rezerve("k2.jpg", a)
    assert depo.kimde("k1.jpg") is None and depo.kimde("k2.jpg")[0] == a


def test_ayirma_sure_dolunca_kalkar():
    depo = _depo()
    a, b = depo.ekle("A"), depo.ekle("B")
    depo.rezerve("k1.jpg", a)
    depo.rez["k1.jpg"] = (a, time.time() - 1)    # süre doldu
    assert depo.rezerve("k1.jpg", b) == (True, b)


def test_ikili_kareler_belirlenimci_ve_yaklasik_yuzde_bes():
    adlar = [f"kare_{i:06d}.jpg" for i in range(4000)]
    secilen = [a for a in adlar if E.ikili_mi(a)]
    assert secilen == [a for a in adlar if E.ikili_mi(a)]          # her çağrıda aynı
    assert 0.035 < len(secilen) / len(adlar) < 0.065


def test_ikinci_etiket_bekleme_mantigi():
    depo = _depo()
    a, b = depo.ekle("A"), depo.ekle("B")
    kare = next(f"k{i}.jpg" for i in range(1000) if E.ikili_mi(f"k{i}.jpg"))
    depo.sahip_yaz(kare, a)
    assert depo.ikinci_bekliyor(kare, b) and not depo.ikinci_bekliyor(kare, a)
    depo.ikinci_yaz(kare, b, [])
    assert not depo.ikinci_bekliyor(kare, b)


def test_uyum_ayni_kutular_tam_uyum():
    k = [{"cls": 0, "cx": .5, "cy": .5, "w": .1, "h": .1}]
    assert E.uyum(k, k) == {"f1": 1.0, "iou": 1.0, "n1": 1, "n2": 1}


def test_uyum_ikisi_bos_tam_uyum_biri_bos_sifir():
    k = [{"cls": 0, "cx": .5, "cy": .5, "w": .1, "h": .1}]
    assert E.uyum([], [])["f1"] == 1.0 and E.uyum(k, [])["f1"] == 0.0


def test_uyum_farkli_sinif_eslesmez():
    a = [{"cls": 0, "cx": .5, "cy": .5, "w": .1, "h": .1}]
    b = [{"cls": 1, "cx": .5, "cy": .5, "w": .1, "h": .1}]
    assert E.uyum(a, b)["f1"] == 0.0


def test_uyum_eksik_kutu_f1_dusurur_kayma_iou_dusurur():
    a = [{"cls": 0, "cx": .3, "cy": .3, "w": .1, "h": .1}, {"cls": 1, "cx": .7, "cy": .7, "w": .1, "h": .1}]
    b = [{"cls": 0, "cx": .31, "cy": .3, "w": .1, "h": .1}]
    u = E.uyum(a, b)
    assert abs(u["f1"] - 2 / 3) < 1e-3 and 0.7 < u["iou"] < 1.0


def test_tutarlilik_raporu():
    depo = _depo()
    a, b = depo.ekle("Ali"), depo.ekle("Banu")
    kare = next(f"k{i}.jpg" for i in range(1000) if E.ikili_mi(f"k{i}.jpg"))
    kutu = [{"cls": 0, "cx": .5, "cy": .5, "w": .1, "h": .1}]
    depo.sahip_yaz(kare, a)
    depo.ikinci_yaz(kare, b, kutu)
    r = depo.tutarlilik(lambda _k: kutu)
    assert r["kare"] == 1 and r["ortalama"] == 1.0 and r["ciftler"][0]["kisiler"] == ["Ali", "Banu"]


def _istek(adres, basliklar=None):
    return SimpleNamespace(remote_addr=adres, headers=basliklar or {}, scheme="http")


def test_yonetici_yalnizca_yerel_ve_vekilsiz():
    assert E.yerel_mi(_istek("127.0.0.1"))
    assert not E.yerel_mi(_istek("127.0.0.1", {"Cf-Connecting-Ip": "85.1.2.3"}))   # tünelden gelen
    assert not E.yerel_mi(_istek("192.168.1.20"))                                 # ağdaki başka bilgisayar


def test_https_algilama():
    assert E.https_mi(_istek("127.0.0.1", {"X-Forwarded-Proto": "https"}))
    assert E.https_mi(_istek("127.0.0.1", {"Cf-Visitor": '{"scheme":"https"}'}))
    assert not E.https_mi(_istek("127.0.0.1"))


if __name__ == "__main__":
    testler = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    hata = 0
    for t in testler:
        try:
            t()
            print("  ✓", t.__name__)
        except Exception as e:  # noqa: BLE001
            hata += 1
            print("  ✗", t.__name__, "->", repr(e))
    print(f"{len(testler) - hata}/{len(testler)} test geçti")
    sys.exit(1 if hata else 0)
