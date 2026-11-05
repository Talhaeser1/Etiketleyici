"""v5.15 tek klasör düzeni ve "hep kayıt tutulsun".

Yeni düzen: testt3/{testt3_veri, testt3_calisma, testt3_egitim}. Eski (düz) düzen: resimler testt3/ içinde,
testt3_calisma yanında. Taşıma kullanıcı onaylayınca yapılır; dosya silinmez/üzerine yazılmaz, hata olursa geri alınır.
Eğitim Pipeline kayıtları (results.csv, grafikler, rapor) çalışma klasörüne de kopyalanır; taşınan bir eğitim
"Geçmiş eğitimi bul" ile bağlanınca var olan kayda bağlanır.
"""
import json
import os
import sys
from pathlib import Path

import pytest
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama import veri_klasoru as VK  # noqa: E402
from backend.servisler.egitim import egitim_gecmisi as EG  # noqa: E402
from backend.servisler.egitim import web_egitim as WE  # noqa: E402
from backend.servisler.veri import duzen as DZ  # noqa: E402
from backend.servisler.veri.veri_seti import _veri_yolu_algila  # noqa: E402


def _resim(p):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 24), (90, 90, 30)).save(p)


def _duz_veri_seti(kok, n=3):
    """Eski düzen: resimler + etiketler + classes.txt doğrudan kökte, çalışma klasörü yanında."""
    for i in range(n):
        _resim(kok / f"kare {i}.jpg")
        (kok / f"kare {i}.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
    (kok / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
    cal = kok.parent / f"{kok.name}_calisma"
    tahmin = cal / "turlar" / "tur_002" / "tahmin"
    tahmin.mkdir(parents=True)
    agirlik = cal / "turlar" / "tur_002" / "egitim0" / "weights" / "best.pt"
    agirlik.parent.mkdir(parents=True)
    agirlik.write_bytes(b"w")
    (cal / "durum.json").write_text(json.dumps({
        "son_basarili": {"tur": 2, "agirlik": str(agirlik)},
        "tahmin": {"tur": 2, "dizin": str(tahmin)},
        "turlar": [{"tur": 2, "durum": "tamam", "baslangic_agirlik": str(agirlik)}],
    }), encoding="utf-8")
    (cal / "turlar" / "tur_002" / "is.json").write_text(json.dumps({"images": str(kok), "labels": str(kok)}),
                                                         encoding="utf-8")
    (cal / "turlar" / "tur_002" / "veri.yaml").write_text(f"path: {str(cal).replace(os.sep, '/')}/parcalar\n",
                                                          encoding="utf-8")
    return cal


# tanıma ----------------------------------------------------------------------------------------------------------

def test_proje_koku_kok_veri_ve_alt_klasorden_bulunur(tmp_path):
    kok = tmp_path / "testt3"
    (kok / "testt3_veri" / "images").mkdir(parents=True)
    assert DZ.proje_koku(kok) == kok
    assert DZ.proje_koku(kok / "testt3_veri") == kok
    assert DZ.proje_koku(kok / "testt3_veri" / "images") == kok
    assert DZ.veri_klasoru_coz(kok) == kok / "testt3_veri"
    assert DZ.veri_klasoru_coz(kok / "testt3_veri") == kok / "testt3_veri"
    assert DZ.proje_calisma(kok / "testt3_veri") == kok / "testt3_calisma"
    duz = tmp_path / "duz"
    duz.mkdir()
    assert DZ.proje_koku(duz) is None and DZ.proje_calisma(duz) is None and DZ.veri_klasoru_coz(duz) == duz


def test_otomatik_algilama_yeni_duzende_calismayi_kokun_icinde_kullanir(tmp_path):
    kok = tmp_path / "testt3"
    _resim(kok / "testt3_veri" / "a.jpg")
    images, labels, _, calisma = _veri_yolu_algila(str(kok))
    assert images == kok / "testt3_veri" and labels == images and calisma == kok / "testt3_calisma"


def test_eski_duzen_degismeden_calisir(tmp_path):
    kok = tmp_path / "eski"
    cal = _duz_veri_seti(kok)
    images, labels, _, calisma = _veri_yolu_algila(str(kok))
    assert images == kok and calisma == cal


# plan --------------------------------------------------------------------------------------------------------------

def test_plan_dokunmadan_sayar(tmp_path):
    kok = tmp_path / "testt3"
    cal = _duz_veri_seti(kok)
    (kok / "notlar").mkdir()
    p = DZ.plan(kok, kok, kok)
    assert p["durum"] == "eski_duz" and p["tasinabilir"] and not p["engeller"]
    assert p["sayilar"] == {"resim": 3, "etiket": 4, "diger": 0}   # classes.txt de .txt
    assert p["calisma_kaynak"] == str(cal) and p["alt_klasorler"] == ["notlar"]
    assert (kok / "kare 0.jpg").is_file() and not (kok / "testt3_veri").exists()   # hiçbir şeye dokunmadı


def test_plan_engelleri(tmp_path):
    kok = tmp_path / "testt3"
    _duz_veri_seti(kok)
    (kok / "testt3_calisma").mkdir()
    (kok / "testt3_calisma" / "eski.txt").write_text("x")
    p = DZ.plan(kok, kok, kok)
    assert not p["tasinabilir"] and "üzerine yazılmaz" in p["engeller"][0]
    ayri = DZ.plan(kok, kok, tmp_path / "etiketler")
    assert ayri["durum"] == "desteklenmiyor" and not ayri["tasinabilir"]
    yeni = tmp_path / "yeni"
    (yeni / "yeni_veri").mkdir(parents=True)
    assert DZ.plan(yeni)["durum"] == "yeni"


# taşıma ----------------------------------------------------------------------------------------------------------

def test_tasima_dosyalari_ve_calismayi_icine_alir_yollari_duzeltir(tmp_path):
    kok = tmp_path / "testt3"
    eski_cal = _duz_veri_seti(kok)
    s = DZ.uygula(kok)
    veri, cal = kok / "testt3_veri", kok / "testt3_calisma"
    assert s["tasinan_dosya"] == 7 and s["calisma_tasindi"] and not eski_cal.exists()
    assert sorted(p.name for p in veri.iterdir()) == sorted(["classes.txt"] + [f"kare {i}.{u}" for i in range(3) for u in ("jpg", "txt")])
    durum = json.loads((cal / "durum.json").read_text(encoding="utf-8"))
    assert Path(durum["tahmin"]["dizin"]) == cal / "turlar" / "tur_002" / "tahmin"
    assert Path(durum["son_basarili"]["agirlik"]).is_file()
    assert Path(durum["turlar"][0]["baslangic_agirlik"]).is_file()
    is_ = json.loads((cal / "turlar" / "tur_002" / "is.json").read_text(encoding="utf-8"))
    assert Path(is_["images"]) == veri   # veri yolu da düzeldi
    # çakışan önek: yeni çalışma yolu (…/testt3/testt3_calisma) eski veri yolunu (…/testt3) içerir; iki kez değişmemeli
    yaml = (cal / "turlar" / "tur_002" / "veri.yaml").read_text(encoding="utf-8")
    assert yaml == f"path: {str(cal).replace(os.sep, '/')}/parcalar\n"
    kayit = json.loads((kok / DZ.KAYIT_ADI).read_text(encoding="utf-8"))
    assert kayit["durum"] == "tamam" and kayit["tasinan_dosya"] == 7


def test_tasima_yarida_kalirsa_her_sey_geri_alinir(tmp_path, monkeypatch):
    kok = tmp_path / "testt3"
    eski_cal = _duz_veri_seti(kok)
    once = sorted(p.name for p in kok.iterdir())
    gercek = os.rename
    sayac = {"n": 0}

    def bozuk(a, b):
        sayac["n"] += 1
        if sayac["n"] == 4:
            raise PermissionError(13, "Dosya başka bir programda açık")
        return gercek(a, b)
    monkeypatch.setattr(DZ.os, "rename", bozuk)
    with pytest.raises(OSError, match="geri alındı"):
        DZ.uygula(kok)
    monkeypatch.setattr(DZ.os, "rename", gercek)
    sonra = sorted(p.name for p in kok.iterdir() if p.name != DZ.KAYIT_ADI)
    assert sonra == once and eski_cal.is_dir()
    assert not (kok / "testt3_veri").exists() and not (kok / "testt3_calisma").exists()
    assert json.loads((kok / DZ.KAYIT_ADI).read_text(encoding="utf-8"))["durum"] == "geri_alindi"


def test_tasima_hedef_doluyken_reddedilir_ve_dokunmaz(tmp_path):
    kok = tmp_path / "testt3"
    _duz_veri_seti(kok)
    (kok / "testt3_calisma").mkdir()
    (kok / "testt3_calisma" / "baska.json").write_text("{}")
    with pytest.raises(ValueError, match="üzerine yazılmaz"):
        DZ.uygula(kok)
    assert (kok / "kare 0.jpg").is_file()


def test_kokte_hem_resim_hem_veri_klasoru_varsa_karisik_sayilir(tmp_path):
    """Yeni düzen kuralı <ad>_veri'yi seçer; kökteki resimler görünmez kalacağı için sessiz geçilmez."""
    kok = tmp_path / "testt3"
    _duz_veri_seti(kok)
    _resim(kok / "testt3_veri" / "baska.jpg")
    p = DZ.plan(kok)
    assert p["durum"] == "karisik" and not p["tasinabilir"] and "belirsiz" in p["engeller"][0]
    with pytest.raises(ValueError, match="belirsiz"):
        DZ.uygula(kok)
    assert (kok / "kare 0.jpg").is_file()


# API uçtan uca ---------------------------------------------------------------------------------------------------

@pytest.fixture
def api_ortam(tmp_path, monkeypatch, yama):
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "bos"))
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "ROL", {"test": set(), "tampon": set()})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(VK, "VERI_KLASORU_DOSYASI", tmp_path / "veri_klasoru.json")
    yama("gpu_mesgul", lambda: None, kaynak="backend.api.egitim_pipeline")
    return A.app.test_client(), tmp_path


def test_api_plan_tasi_ve_yeniden_yukle(api_ortam):
    c, tmp = api_ortam
    kok = tmp / "Veri Seti şğü"
    _duz_veri_seti(kok)
    assert c.post("/api/veri_seti/sec", json={"mod": "ayni", "yol": str(kok)}).status_code == 200
    p = c.get("/api/veri_seti/duzen").get_json()
    assert p["durum"] == "eski_duz" and p["tasinabilir"]
    r = c.post("/api/veri_seti/duzen/tasi", json={"yol": str(kok)})
    assert r.status_code == 200, r.get_json()
    veri, cal = kok / f"{kok.name}_veri", kok / f"{kok.name}_calisma"
    assert Path(st.CFG["images"]) == veri and Path(st.CFG["calisma"]) == cal
    assert Path(st.DURUM["tahmin"]["dizin"]).is_dir()   # yeniden yüklenen durum yeni yolları kullanıyor
    assert json.loads((tmp / "veri_klasoru.json").read_text(encoding="utf-8"))["images"] == str(veri)
    assert c.get("/api/veri_seti/duzen").get_json()["durum"] == "yeni"
    # kök seçmek de aynı sonucu verir
    assert c.post("/api/veri_seti/sec", json={"mod": "ayni", "yol": str(kok)}).get_json()["toplam"] == 3
    assert Path(st.CFG["images"]) == veri and Path(st.CFG["calisma"]) == cal


def test_api_is_surerken_ve_baska_klasorde_tasimaz(api_ortam, yama):
    c, tmp = api_ortam
    kok = tmp / "testt3"
    _duz_veri_seti(kok)
    c.post("/api/veri_seti/sec", json={"mod": "ayni", "yol": str(kok)})
    assert c.post("/api/veri_seti/duzen/tasi", json={"yol": str(tmp / "baska")}).status_code == 400
    yama("gpu_mesgul", lambda: "Eğitim", kaynak="backend.api.egitim_pipeline")
    assert c.post("/api/veri_seti/duzen/tasi", json={"yol": str(kok)}).status_code == 409
    assert (kok / "kare 0.jpg").is_file()


# Pipeline çıktısı ------------------------------------------------------------------------------------------------

def test_pipeline_cikti_bos_birakilinca_egitim_klasorune_yazilir(tmp_path):
    kok = tmp_path / "testt3"
    _resim(kok / "testt3_veri" / "a.jpg")
    veri = kok / "testt3_veri"
    d = WE.ayar_hazirla({"images": str(veri), "labels": str(veri), "cikti": ""}, {}, ["insan"])
    out = Path(d["cikti_klasoru"])
    assert out.parent == (kok / "testt3_egitim").resolve() and not out.exists()
    duz = tmp_path / "duz"
    _resim(duz / "a.jpg")
    with pytest.raises(ValueError, match="_egitim"):
        WE.ayar_hazirla({"images": str(duz), "labels": str(duz), "cikti": ""}, {}, ["insan"])


# hep kayıt tutulsun ----------------------------------------------------------------------------------------------

def _model_klasoru(d, icerik=b"agirlik"):
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(icerik)
    (d / "results.csv").write_text("epoch,metrics/mAP50(B),train/box_loss\n1,0.5,1.2\n2,0.8,0.9\n", encoding="utf-8")
    (d / "results.png").write_bytes(b"png")
    (d / "baska.png").write_bytes(b"png")   # listede olmayan resim kopyalanmaz
    (d.parent.parent / "egitim_raporu.txt").write_text("rapor", encoding="utf-8")
    return d


def test_pipeline_bitince_kayitlar_calisma_klasorune_kopyalanir_ve_kullanilir(tmp_path):
    model = _model_klasoru(tmp_path / "cikti" / "models" / "yolo11m_1")
    root = tmp_path / "work" / "web_isler" / "pipeline_1"
    root.mkdir(parents=True)
    cfg = {"cikti_klasoru": str(tmp_path / "cikti"), "model": "yolo11m.pt"}
    (root / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    sonuc = {"basarili": True, "model_yolu": str(model / "best.pt"), "metrikler": {"mAP50": 0.9}}
    WE._kayitlari_sakla(sonuc, cfg, root)
    (root / "sonuc.json").write_text(json.dumps(sonuc), encoding="utf-8")
    kayit = root / EG.KAYIT_KLASORU
    assert sorted(p.name for p in kayit.iterdir()) == ["egitim_raporu.txt", "results.csv", "results.png"]
    import shutil
    shutil.rmtree(tmp_path / "cikti")   # çıktı klasörü silindi/taşındı: grafikler kayıttan gelir
    d = EG.egitim_detay(tmp_path / "work", "pipeline_1")
    assert len(d["grafik_verisi"]) == 2 and d["gorseller"] == ["results.png"] and d["rapor"] == "rapor"


def test_tasinan_egitim_baglaninca_var_olan_kayda_baglanir(tmp_path):
    from backend.servisler.model.model_kutuphane import _ozet_sha
    work = tmp_path / "work"
    eski = tmp_path / "Downloads" / "cikti" / "models" / "yolo11m_1793171688" / "best.pt"
    root = work / "web_isler" / "pipeline_1"
    root.mkdir(parents=True)
    (root / "config.json").write_text(json.dumps({"model": "yolo11m.pt"}), encoding="utf-8")
    (root / "sonuc.json").write_text(json.dumps({"basarili": True, "model_yolu": str(eski), "metrikler": {"mAP50": 0.95}}),
                                     encoding="utf-8")
    yeni = _model_klasoru(tmp_path / "Projeler" / "cikti" / "models" / "yolo11m_1793171688", b"ayni agirlik")
    kimlik = _ozet_sha(yeni / "best.pt")
    kut = work / "modeller" / kimlik
    kut.mkdir(parents=True)
    (kut / "best.pt").write_bytes(b"ayni agirlik")
    (kut / "meta.json").write_text(json.dumps({"kimlik": kimlik, "kaynak": str(eski)}), encoding="utf-8")
    assert next(r for r in EG.egitimleri_listele(work) if r["id"] == "pipeline_1")["kutuphane_kopyasi"]
    assert EG.kaynak_ekle(work, str(tmp_path / "Projeler" / "cikti")) == 1
    assert not (work / "egitim_kaynaklari.json").exists()   # ikinci, kopya bir kayıt açılmadı
    liste = EG.egitimleri_listele(work)
    assert len(liste) == 1
    r = liste[0]
    assert r["model_mevcut"] and not r["kutuphane_kopyasi"] and Path(r["model_yolu"]) == yeni / "best.pt"
    assert (root / EG.KAYIT_KLASORU / "results.csv").is_file()
    assert len(EG.egitim_detay(work, "pipeline_1")["grafik_verisi"]) == 2


def test_icerigi_farkli_ayni_adli_klasor_baglanmaz(tmp_path):
    work = tmp_path / "work"
    eski = tmp_path / "Downloads" / "cikti" / "models" / "yolo11m_1" / "best.pt"
    root = work / "web_isler" / "pipeline_1"
    root.mkdir(parents=True)
    (root / "config.json").write_text("{}", encoding="utf-8")
    (root / "sonuc.json").write_text(json.dumps({"basarili": True, "model_yolu": str(eski)}), encoding="utf-8")
    kut = work / "modeller" / "0123456789abcdef"
    kut.mkdir(parents=True)
    (kut / "best.pt").write_bytes(b"kutuphane")
    (kut / "meta.json").write_text(json.dumps({"kimlik": "0123456789abcdef", "kaynak": str(eski)}), encoding="utf-8")
    _model_klasoru(tmp_path / "Baska" / "cikti" / "models" / "yolo11m_1", b"farkli agirlik")
    EG.kaynak_ekle(work, str(tmp_path / "Baska" / "cikti"))
    assert not (work / EG.TASIMALAR_DOSYASI).exists()   # eşleşmedi: ayrı bir aktarım kaydı olarak eklendi
    assert (work / "egitim_kaynaklari.json").exists()


def test_arayuz_duzen_penceresi_ve_dugme():
    h = (KOK / "frontend" / "index.html").read_text(encoding="utf-8")
    assert '<dialog id="dlgDuzen"' in h and 'id="avkDuzen"' in h
    assert "'/api/veri_seti/duzen'" in h and "'/api/veri_seti/duzen/tasi'" in h
    assert "duzenErtele:" in h and "etiketci-modu" in h
