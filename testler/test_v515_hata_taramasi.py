"""v5.15 hata taraması: kod incelemesinde doğrulanan hataların regresyon testleri.

1. Eğitim turu bitince açık model seçimi eski ağırlıkta kalıyor, model ön-etiketlemesi sessizce duruyordu.
2. NMM + IOS (SAHI'de "önerilen birleştirme") kalabalıkta yan yana nesneleri zincirleme tek kutuya birleştiriyordu.
3. best.pt silerken dosya kilidi (PermissionError) "aktif model" sanılıyor, aktif yoksa 500 veriyordu.
4. Bilerek parçalı ölçülen modelin ölçüm turu her açılışta yeniden "geçersiz" işaretleniyordu.
5. Bayat aktif model kaydı, yeni modeli eğitimsiz ölçmeyi de engelliyordu.
6. İptal/hata turu "Sonraki eğitime N kare kaldı" sayacını kendi başlangıcına çekiyordu.
7. Hazır ağırlık seçimi, ayarlarda zaten olan modeli ayarlar.json'a "elle değiştirildi" diye yeniden yazıyordu.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402,F401  (blueprint'ler ve yama() için modüller yüklensin)
from backend.cekirdek import durum as st  # noqa: E402
from backend.servisler.aktif_ogrenme import model_etiket as ME  # noqa: E402
from backend.servisler.ayarlar import AYAR_TANIM  # noqa: E402
from backend.servisler.egitim import egitim_gecmisi as EG  # noqa: E402
from backend.servisler.egitim import tur as TUR  # noqa: E402
from backend.servisler.model import aktif as AKTIF  # noqa: E402
from backend.servisler.model import model_kutuphane as MK  # noqa: E402
from backend.servisler.model.sahi_engine import kutulari_birlestir  # noqa: E402


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    agirlik = tmp_path / "weights"
    agirlik.mkdir()
    (agirlik / "yolo11n.pt").write_bytes(b"hazir n")
    (agirlik / "yolo11m.pt").write_bytes(b"hazir m")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(AKTIF, "AGIRLIK_KLASORU", agirlik)
    monkeypatch.setattr(AKTIF, "BASE", tmp_path / "bos")
    return tmp_path


def _kutuphane_modeli(tmp_path, kimlik="a1b2c3d4e5f60718"):
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(b"kutuphane agirligi")
    (d / "meta.json").write_text(json.dumps({"kimlik": kimlik, "ad": "yolo11m_1/best.pt", "imgsz": 640,
                                             "genislik": 0, "sinif_adlari": ["insan", "tasit"]}), encoding="utf-8")
    return kimlik


def _egitim_turu(tmp_path, tur, icerik=b"yeni tur agirligi"):
    w = tmp_path / "calisma" / "turlar" / f"tur_{tur:03d}" / "egitim0" / "weights"
    w.mkdir(parents=True)
    (w / "best.pt").write_bytes(icerik)
    return w / "best.pt"


# 1 -------------------------------------------------------------------------------------------------------------

def test_egitim_turu_bitince_acik_secim_yeni_tura_gecer_ve_on_etiketleme_calisir(ortam):
    kimlik = _kutuphane_modeli(ortam)
    AKTIF.sec("kutuphane", kimlik)
    pt = _egitim_turu(ortam, 3)
    kayit = {"tur": 3, "durum": "tamam", "etiketli": 120, "map50": 0.8}
    st.DURUM.update(turlar=[kayit], son_basarili={"tur": 3, "agirlik": str(pt)},
                    tahmin={"tur": 3, "dizin": str(ortam / "calisma" / "turlar" / "tur_003" / "tahmin")})
    # Hata: seçim kütüphane modelinde kaldığı için tahminler "başka modelin" sayılıyordu
    assert ME.tahmin_aktif_modele_ait() is False
    TUR._aktif_modeli_ilerlet(3, kayit)
    assert AKTIF.acik_secim()["kaynak"] == "tur" and AKTIF.acik_secim()["kimlik"] == "3"
    assert ME.tahmin_aktif_modele_ait() is True


def test_olcum_turu_acik_secimi_degistirmez(ortam):
    kimlik = _kutuphane_modeli(ortam)
    AKTIF.sec("kutuphane", kimlik)
    _egitim_turu(ortam, 4)
    kayit = {"tur": 4, "durum": "tamam", "dis": {"ad": "x", "tam_kare": True}}
    st.DURUM["turlar"] = [kayit]
    TUR._aktif_modeli_ilerlet(4, kayit)
    assert AKTIF.acik_secim()["kaynak"] == "kutuphane"


def test_secim_kaydi_yoksa_kayit_olusturulmaz(ortam):
    _egitim_turu(ortam, 2)
    kayit = {"tur": 2, "durum": "tamam"}
    st.DURUM["turlar"] = [kayit]
    TUR._aktif_modeli_ilerlet(2, kayit)
    assert AKTIF.acik_secim() is None
    assert AKTIF.oku()[0]["anahtar"] == "tur:2"   # varsayılan yol zaten en yeni tura düşer


# 2 -------------------------------------------------------------------------------------------------------------

def test_nmm_ios_kalabaligi_tek_kutuya_zincirlemez():
    """8 ayrı kişi yan yana, her biri komşusuyla %50 örtüşüyor: eskiden önerilen ayarda 1 dev kutu çıkıyordu."""
    sira = [{"x1": i * 50, "y1": 0, "x2": i * 50 + 100, "y2": 100, "score": 0.9 - i * 0.01, "cls": 0} for i in range(8)]
    nmm = kutulari_birlestir(sira, "nmm", "ios", 0.5, True)
    nms = kutulari_birlestir(sira, "nms", "ios", 0.5, True)
    assert len(nmm) == len(nms) == 4
    assert max(k["x2"] - k["x1"] for k in nmm) <= 150


# 3 -------------------------------------------------------------------------------------------------------------

def test_dosya_kilidi_aktif_model_sanilmaz(tmp_path, monkeypatch):
    pt = tmp_path / "best.pt"
    pt.write_bytes(b"w")
    monkeypatch.setattr(EG, "egitim_detay", lambda *_: {"model_yolu": str(pt)})

    def kilitli(self, *a, **k):
        raise PermissionError(13, "Erişim engellendi")
    monkeypatch.setattr(Path, "unlink", kilitli)
    with pytest.raises(OSError) as hata:
        EG.agirlik_sil(tmp_path, "x", korunan=None)
    assert not isinstance(hata.value, PermissionError)   # API'nin "aktif model" dalına düşmez
    assert "başka bir program" in str(hata.value)


def test_aktif_model_korumasi_hala_permissionerror(tmp_path, monkeypatch):
    pt = tmp_path / "best.pt"
    pt.write_bytes(b"w")
    monkeypatch.setattr(EG, "egitim_detay", lambda *_: {"model_yolu": str(pt)})
    with pytest.raises(PermissionError):
        EG.agirlik_sil(tmp_path, "x", korunan=str(pt))
    assert pt.exists()


# 4 -------------------------------------------------------------------------------------------------------------

def test_bilerek_parcali_olculen_damgali_tur_gecersiz_sayilmaz(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    model = tmp_path / "kaynak.pt"
    model.write_bytes(b"kutuphanedeki model")
    kimlik = MK._ozet_sha(model)
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(model.read_bytes())
    (d / "meta.json").write_text(json.dumps({"kimlik": kimlik, "ad": "m", "imgsz": 640, "genislik": 0}), encoding="utf-8")
    for tur in (3, 5):
        w = tmp_path / "calisma" / "turlar" / f"tur_{tur:03d}" / "egitim_dis" / "weights"
        w.mkdir(parents=True)
        (w / "best.pt").write_bytes(model.read_bytes())
    monkeypatch.setattr(st, "DURUM", {"turlar": [
        {"tur": 3, "durum": "tamam", "dis": {"tam_kare": False}},                                   # v5.12 dönemi
        {"tur": 5, "durum": "tamam", "dis": {"tam_kare": False, "olcum_surumu": TUR.OLCUM_SURUMU}},  # bilerek parçalı
    ]})
    assert TUR.gecersiz_olcumleri_isaretle() == 1
    assert {t["tur"]: t["durum"] for t in st.DURUM["turlar"]} == {3: "gecersiz", 5: "tamam"}


# 4 + 5: tur_baslat -----------------------------------------------------------------------------------------------

@pytest.fixture
def baslatma(tmp_path, monkeypatch, yama):
    ayar = {k: v[1] for k, v in AYAR_TANIM.items()}
    ayar.update(model="yolo11m.pt", parca=640)
    yama("ayarlar_oku", lambda: ayar)
    yama("read_classes", lambda: ["insan", "tasit"])
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "work", images=tmp_path, labels=tmp_path))
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "IS", {"proc": None})
    for ad in ("ANALIZ", "VIDEO", "VE"):
        monkeypatch.setattr(st, ad, {"proc": None})
    yama("test_onayli", lambda: True)
    yama("MIN_ETIKETLI", 1)
    yama("goruntu_adlari", lambda: ["one.jpg", "two.jpg"])
    yama("etiketli_kume", lambda: {"one"})
    yama("rol", lambda _: "havuz")
    yama("sinif_say_liste", lambda _: [1, 0])
    yama("durum_yaz", lambda: None)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: object())
    (tmp_path / "one.txt").write_text("0 0.5 0.5 0.2 0.2\n")
    # Kullanıcının seçtiği model silinmiş: oku() uyarı döner, başlangıç ağırlığı yok
    yama("egitim_baslangici", lambda *_: {"agirlik": None, "egitilmis": False, "kaynak": "Aktif model",
                                          "neden": "Daha önce seçtiğin model artık diskte yok."})
    yeni = tmp_path / "yeni.pt"
    yeni.write_bytes(b"yeni model")
    return tmp_path, yeni


def test_bayat_secim_egitimi_durdurur_ama_yeni_modeli_olcmeyi_engellemez(baslatma):
    tmp, yeni = baslatma
    ok, msg = TUR.tur_baslat(True)
    assert not ok and "artık diskte yok" in msg
    ok, msg = TUR.tur_baslat(True, dis={"agirlik": str(yeni), "ad": "yeni", "tam_kare": False, "imgsz": 640})
    assert ok, msg
    job = json.loads((tmp / "work" / "turlar" / "tur_001" / "is.json").read_text(encoding="utf-8"))
    assert job["dis_model"] and job["epochs"] == 0
    assert Path(job["baslangic_agirlik"]).read_bytes() == b"yeni model"
    assert st.DURUM["turlar"][-1]["dis"]["olcum_surumu"] == TUR.OLCUM_SURUMU   # 4: yeni ölçüm damgalı


# 6 -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("sonuc", ["iptal", "hata"])
def test_iptal_ya_da_hata_turu_sayaci_tuketmez(tmp_path, monkeypatch, yama, sonuc):
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    yama("ayarlar_oku", lambda: {k: v[1] for k, v in AYAR_TANIM.items()})
    yama("durum_yaz", lambda: None)
    monkeypatch.setattr(st, "DURUM", {
        "turlar": [{"tur": 6, "durum": "tamam", "etiketli": 841},
                   {"tur": 7, "durum": "calisiyor", "etiketli": 898}],
        "son_baslangic_etiketli": 898})
    TUR.tur_sonucunu_isle(7, {"durum": sonuc, "mesaj": "x"})
    assert st.DURUM["son_baslangic_etiketli"] == 841
    assert st.DURUM["oto_beklet"] == sonuc   # otomatik eğitim yine bekler: sayaç kendiliğinden tur başlatmaz


# 7 -------------------------------------------------------------------------------------------------------------

def test_hazir_secim_ayarlarda_zaten_olan_modeli_yeniden_yazmaz(ortam):
    varsayilan = AKTIF.ayarlar_oku()["model"]
    AKTIF.sec("hazir", varsayilan)
    ayarlar = ortam / "calisma" / "ayarlar.json"
    assert not ayarlar.exists() or "model" not in json.loads(ayarlar.read_text(encoding="utf-8"))
    baska = "yolo11m.pt" if varsayilan != "yolo11m.pt" else "yolo11n.pt"
    AKTIF.sec("hazir", baska)
    assert json.loads(ayarlar.read_text(encoding="utf-8"))["model"] == baska


# arayüz ----------------------------------------------------------------------------------------------------------

def test_arayuz_kopya_handler_yok_turlar_tablosu_kayar_bolum_girdileri_etiketli():
    h = (KOK / "frontend" / "index.html").read_text(encoding="utf-8")
    assert h.count("$('#bIptal').onclick") == 1 and h.count("$('#bEgit').onclick") == 1
    assert '<div class="tablo-kap"><table class="turlar">' in h
    for alan in ("Eğitim", "Doğrulama", "Test", "Tampon ±"):
        assert f"<label>{alan} <input" in h


# 8: görüntü/etiket önbelleği klasöre bağlı ------------------------------------------------------------------------

def test_goruntu_ve_etiket_onbellegi_klasor_degisince_eski_listeyi_donmez(tmp_path, monkeypatch):
    """Arka plan izleyicisi listeyi eski klasörle tazeledikten hemen sonra klasör değişirse (3 sn içinde) eskiden
    eski klasörün listesi dönüyordu; test_yol_istekleri'ndeki kararsız test buydu."""
    from backend.depolama.etiketler import etiketli_kume
    from backend.depolama.goruntuler import goruntu_adlari
    a, b = tmp_path / "a", tmp_path / "b"
    for d, ad in ((a, "eski"), (b, "yeni")):
        d.mkdir()
        (d / f"{ad}.jpg").write_bytes(b"x")
        (d / f"{ad}.txt").write_text("0 .5 .5 .1 .1\n")
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(st, "CFG", dict(st.CFG, images=a, labels=a))
    assert goruntu_adlari() == ["eski.jpg"] and etiketli_kume() == {"eski"}
    st.CFG.update(images=b, labels=b)   # önbellek hâlâ taze (3 sn / 2 sn dolmadı)
    assert goruntu_adlari() == ["yeni.jpg"] and etiketli_kume() == {"yeni"}


# 9: kütüphaneye eklerken açıkça verilen imgsz -----------------------------------------------------------------------

def test_kutuphane_acik_imgsz_args_yamldan_once_gelir_ve_celiski_not_edilir(tmp_path, monkeypatch):
    kosu = tmp_path / "train7"
    (kosu / "weights").mkdir(parents=True)
    (kosu / "weights" / "best.pt").write_bytes(b"model")
    (kosu / "args.yaml").write_text("imgsz: 1280\n", encoding="utf-8")
    (kosu / "results.csv").write_text("epoch,metrics/mAP50(B)\n1,0.5\n", encoding="utf-8")   # koşu klasörü işareti
    monkeypatch.setattr(MK, "sinif_adlari", lambda *_a, **_k: None)
    acik = MK.ekle(tmp_path / "kut1", kosu / "weights" / "best.pt", imgsz=960)
    assert acik["imgsz"] == 960 and "1280" in acik["imgsz_uyari"]
    verilmedi = MK.ekle(tmp_path / "kut2", kosu / "weights" / "best.pt")
    assert verilmedi["imgsz"] == 1280 and "imgsz_uyari" not in verilmedi
    betik = (KOK / "scripts" / "aktif_model_sec.py").read_text(encoding="utf-8")
    assert "imgsz=640" not in betik   # betik gerçek eğitim boyutunu sabit 640 ile ezmez


# 10: yeniden adlandırma tarayıcı penceresi değil, satır içi ----------------------------------------------------------

def test_egitim_yeniden_adlandirma_satir_ici():
    js = (KOK / "frontend" / "egitim-sonuclari.js").read_text(encoding="utf-8")
    assert "prompt('" not in js and "=prompt(" not in js
    assert 'id="runAd"' in js and "run-ad-giris" in js and "'Escape'" in js and "'Enter'" in js
    assert "if(q('#runAd input'))return;" in js   # yoklama düzenlenen başlığı silmez


# 11: taşınan pipeline eğitimi kütüphanedeki kopyasıyla bulunur; ölçümler eğitim geçmişinde listelenmez ----------

def _tasinan_pipeline(tmp_path):
    work = tmp_path / "work"
    eski = tmp_path / "Downloads" / "testt1" / "models" / "yolo11m_1" / "best.pt"   # artık yok
    yaz_json = lambda p, v: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(v), encoding="utf-8"))
    yaz_json(work / "web_isler" / "pipeline_1" / "config.json", {"model": "yolo11m.pt", "epochs": 100})
    yaz_json(work / "web_isler" / "pipeline_1" / "sonuc.json",
             {"basarili": True, "model_yolu": str(eski), "sure_sn": 4655, "bitis": 1793171688,
              "metrikler": {"mAP50": 0.9513, "mAP50_95": 0.6394, "precision": 0.9067, "recall": 0.9021}})
    kut = work / "modeller" / "10c40f1840519c06"
    kut.mkdir(parents=True)
    (kut / "best.pt").write_bytes(b"ayni agirlik")
    yaz_json(kut / "meta.json", {"kimlik": "10c40f1840519c06", "kaynak": str(eski),
                                 "egitim": {"egri": [[1, 0.70, 0.38], [2, 0.90, 0.60]]}})
    return work, kut / "best.pt"


def test_tasinan_pipeline_egitimi_kutuphane_kopyasiyla_gorunur(tmp_path):
    work, kopya = _tasinan_pipeline(tmp_path)
    r = next(x for x in EG.egitimleri_listele(work) if x["id"] == "pipeline_1")
    assert r["model_mevcut"] and r["kutuphane_kopyasi"] and Path(r["model_yolu"]) == kopya
    assert r["durum"] == "tamam" and r["sure_sn"] == 4655 and r["metrics"]["map50"] == 0.9513
    d = EG.egitim_detay(work, "pipeline_1")
    assert [x["epoch"] for x in d["grafik_verisi"]] == [1, 2] and "taşınmış" in d["grafik_mesaji"]
    assert EG.ozet(EG.egitimleri_listele(work))["son"]["id"] == "pipeline_1"


def test_kutuphane_kopyasi_egitim_gecmisinden_silinmez(tmp_path):
    work, kopya = _tasinan_pipeline(tmp_path)
    with pytest.raises(ValueError, match="kütüphane"):
        EG.agirlik_sil(work, "pipeline_1")
    assert kopya.is_file()


def test_kaynagi_eslesmeyen_kutuphane_modeli_kayda_baglanmaz(tmp_path):
    work, kopya = _tasinan_pipeline(tmp_path)
    meta = kopya.parent / "meta.json"
    meta.write_text(json.dumps({"kimlik": "x", "kaynak": str(tmp_path / "baska.pt")}), encoding="utf-8")
    r = next(x for x in EG.egitimleri_listele(work) if x["id"] == "pipeline_1")
    assert not r["model_mevcut"] and not r["kutuphane_kopyasi"]   # tahminle eşleştirme yok


def test_egitim_gecmisi_paneli_olcumleri_listelemez():
    js = (KOK / "frontend" / "egitim-sonuclari.js").read_text(encoding="utf-8")
    assert "filter(e=>!e.olcum)" in js
    assert "kopya?' disabled'" in js or "yok||kopya?' disabled'" in js


# 12: aynı best.pt model listesinde tek satır; eski "dış:" adı ------------------------------------------------------

def _olcum_turu_kopyasi(tmp_path, tur, icerik, imgsz=640):
    w = tmp_path / "calisma" / "turlar" / f"tur_{tur:03d}" / "egitim_dis" / "weights"
    w.mkdir(parents=True)
    (w / "best.pt").write_bytes(icerik)
    return {"tur": tur, "durum": "tamam", "map50": 0.951, "map5095": 0.645,
            "dis": {"ad": "yolo11m_1/best.pt", "tam_kare": True, "imgsz": imgsz, "genislik": 0}}


def _kutuphane_icerikli(tmp_path, icerik, imgsz=640):
    from backend.utils import ortak as O
    tmp = tmp_path / "gecici.pt"
    tmp.write_bytes(icerik)
    kimlik = O.dosya_ozeti(tmp)[:16]
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(icerik)
    (d / "meta.json").write_text(json.dumps({"kimlik": kimlik, "ad": "yolo11m_1/best.pt", "imgsz": imgsz, "genislik": 0,
                                             "egitim": {"en_iyi": {"mAP50": 0.942}}}), encoding="utf-8")
    return kimlik


def test_olcum_turu_kopyasi_kutuphane_satirina_katilir_secim_kaybolmaz(ortam):
    kimlik = _kutuphane_icerikli(ortam, b"ayni agirlik")
    st.DURUM["turlar"] = [_olcum_turu_kopyasi(ortam, 6, b"ayni agirlik")]
    liste = AKTIF.secenekler()
    kut = [m for m in liste if m["kaynak"] in ("kutuphane", "tur")]
    assert len(kut) == 1 and kut[0]["anahtar"] == f"kutuphane:{kimlik}"
    assert kut[0]["map50"] == 0.951 and kut[0]["olcum"] == "test" and kut[0]["birlesen_turlar"] == ["6"]
    assert kut[0]["kaynak_adi"] == "kütüphane"
    # kullanıcı daha önce "Tur 6"yı seçmişti: seçim kaybolmaz, aynı dosyanın satırına çözülür
    (ortam / "calisma" / "aktif_model.json").write_text(json.dumps({"kaynak": "tur", "kimlik": "6"}), encoding="utf-8")
    m, uyari = AKTIF.oku()
    assert uyari is None and m["anahtar"] == f"kutuphane:{kimlik}"
    assert AKTIF.sec("tur", 6)["anahtar"] == f"kutuphane:{kimlik}"


def test_ayarlari_ya_da_icerigi_farkli_kopya_ayri_kalir(ortam):
    _kutuphane_icerikli(ortam, b"ayni agirlik", imgsz=1280)
    st.DURUM["turlar"] = [_olcum_turu_kopyasi(ortam, 6, b"ayni agirlik", imgsz=640),
                          _olcum_turu_kopyasi(ortam, 7, b"baska agirlik")]
    kaynaklar = sorted(m["anahtar"].split(":")[0] for m in AKTIF.secenekler() if m["kaynak"] != "hazir")
    assert kaynaklar == ["kutuphane", "tur", "tur"]


def test_eski_dis_adi_egitimsiz_olcum_olarak_gosterilir(tmp_path):
    work = tmp_path / "work"
    tur = work / "turlar" / "tur_002"
    tur.mkdir(parents=True)
    (tur / "sonuc.json").write_text(json.dumps({"durum": "tamam"}), encoding="utf-8")
    (work / "durum.json").write_text(json.dumps({"turlar": [{"tur": 2, "durum": "tamam", "baslangic": 1, "model": "dış: tur_003",
                                                              "dis": {"ad": "tur_003"}}]}), encoding="utf-8")
    assert EG.egitimleri_listele(work)[0]["model"] == "Eğitimsiz ölçüm: tur_003"
    assert json.loads((work / "durum.json").read_text(encoding="utf-8"))["turlar"][0]["model"] == "dış: tur_003"   # kayda dokunulmadı


def test_dosya_ozeti_kutuphane_kimligiyle_ayni_ve_degisince_yenilenir(tmp_path):
    from backend.utils import ortak as O
    p = tmp_path / "m.pt"
    p.write_bytes(b"bir")
    assert O.dosya_ozeti(p)[:16] == MK._ozet_sha(p)
    ilk = O.dosya_ozeti(p)
    p.write_bytes(b"iki farkli")
    assert O.dosya_ozeti(p) != ilk
