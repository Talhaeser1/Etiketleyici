"""v5.12 — tek best.pt: seçtiğin model her yerde geçerli, karıştıran ağırlık silinebilir.

Üç regresyon bir arada:
  1. "İncelenen eğitim" bölümündeki silme ucu yalnızca o kaydın best.pt'sini siler; kayıt, grafikler ve rapor kalır.
     Silinen ağırlık artık egitim_baslangici()'nin otomatik aramasına takılmaz ("model başka pt buluyor" şikâyeti).
  2. Kullanıcı aktif model olarak bir tur modelini seçtiyse eğitim/öneri o modelden başlar; uygulama kendi
     uyumluluk aramasıyla başka bir ağırlığa geçmez.
  3. YOLO Dataset bölümü Video Merkezi'ne taşındı (Eğitim sekmesinde yok) ve aktif öğrenme düğmeleri
     ne yaptıklarını yazıyor.
"""
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.servisler.model import aktif as AKTIF  # noqa: E402

F = KOK / "frontend"


def _oku(ad):
    return (F / ad).read_text(encoding="utf-8")


@pytest.fixture
def tur_ortami(tmp_path, monkeypatch):
    """Tamamlanmış bir aktif öğrenme turu (tur_001) olan geçici çalışma klasörü.

    Döner: (istemci, çalışma klasörü, tur_001'in best.pt yolu).
    """
    calisma = tmp_path / "calisma"
    agirlik = calisma / "turlar" / "tur_001" / "egitim" / "weights" / "best.pt"
    agirlik.parent.mkdir(parents=True)
    agirlik.write_bytes(b"sahte agirlik")
    (agirlik.parent.parent / "results.csv").write_text(
        "epoch,metrics/mAP50(B),metrics/mAP50-95(B),metrics/precision(B),metrics/recall(B)\n1,.5,.3,.4,.6\n",
        encoding="utf-8")
    turlar = [{"tur": 1, "durum": "tamam", "map50": 0.51, "map5095": 0.30, "etiketli": 814,
               "model": "yolo11n.pt", "agirlik": str(agirlik)}]
    (calisma / "durum.json").write_text(json.dumps({"turlar": turlar}), encoding="utf-8")

    hazir = tmp_path / "weights"
    hazir.mkdir()
    (hazir / "yolo11n.pt").write_bytes(b"sahte agirlik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=calisma, configured=True))
    monkeypatch.setattr(st, "DURUM", {"turlar": turlar})
    monkeypatch.setattr(st, "IS", dict(st.IS))
    monkeypatch.setattr(st, "_EGITIM_ONB", {"yol": None, "zaman": 0, "liste": []})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(AKTIF, "AGIRLIK_KLASORU", hazir)
    monkeypatch.setattr(AKTIF, "BASE", tmp_path / "bos")
    return A.app.test_client(), calisma, agirlik


# ---- 1. İncelenen eğitimin best.pt'si silinebilir

def test_incelenen_egitimin_best_pt_si_silinir(tur_ortami):
    c, calisma, agirlik = tur_ortami
    assert c.get("/api/egitim/tur_001").status_code == 200
    r = c.post("/api/egitim/tur_001/agirlik/sil")
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["silinen"] == str(agirlik)
    assert not agirlik.exists()
    # kayıt, grafikler ve results.csv yerinde: yalnızca ağırlık gitti
    d = c.get("/api/egitim/tur_001").get_json()
    assert d["model_mevcut"] is False and d["csv_yolu"]
    assert (agirlik.parent.parent / "results.csv").exists()


def test_silinen_agirlik_otomatik_baslangic_olarak_secilmez(tur_ortami):
    c, calisma, agirlik = tur_ortami
    from backend.servisler.egitim.tur import egitim_baslangici

    ayar = {"model": "yolo11n.pt", "parca": 640}
    (calisma / "turlar" / "tur_001" / "is.json").write_text(
        json.dumps({"siniflar": ["insan", "tasit"]}), encoding="utf-8")
    assert egitim_baslangici(ayar, ["insan", "tasit"])["egitilmis"] is True   # arama onu buluyordu
    assert c.post("/api/egitim/tur_001/agirlik/sil").status_code == 200
    assert egitim_baslangici(ayar, ["insan", "tasit"])["egitilmis"] is False


def test_aktif_secili_modelin_agirligi_silinemez(tur_ortami):
    c, calisma, agirlik = tur_ortami
    assert c.post("/api/model/aktif", json={"anahtar": "tur:1"}).status_code == 200
    r = c.post("/api/egitim/tur_001/agirlik/sil")
    assert r.status_code == 400
    assert "aktif" in r.get_json()["error"].lower()
    assert agirlik.exists()


def test_egitim_surerken_agirlik_silinemez(tur_ortami):
    c, calisma, agirlik = tur_ortami
    st.IS["proc"] = object()
    try:
        r = c.post("/api/egitim/tur_001/agirlik/sil")
    finally:
        st.IS["proc"] = None
    assert r.status_code == 409 and agirlik.exists()


def test_olmayan_egitimin_agirligi_silinemez(tur_ortami):
    c, _, _ = tur_ortami
    assert c.post("/api/egitim/yok_boyle/agirlik/sil").status_code == 404


def test_dosyasi_zaten_olmayan_agirlik_anlasilir_hata_verir(tur_ortami):
    c, _, agirlik = tur_ortami
    agirlik.unlink()
    r = c.post("/api/egitim/tur_001/agirlik/sil")
    assert r.status_code == 404 and "zaten yok" in r.get_json()["error"]


# ---- 2. Seçtiğin model her yerde geçerli

def test_secili_tur_modeli_egitim_baslangici_olur(tur_ortami, yama):
    c, calisma, agirlik = tur_ortami
    yama("egitim_kayitlari", lambda *a: [])   # otomatik arama hiçbir şey bulamasın
    from backend.servisler.egitim.tur import egitim_baslangici

    ayar = {"model": "yolo11n.pt", "parca": 640}
    assert egitim_baslangici(ayar, ["insan", "tasit"])["egitilmis"] is False
    assert c.post("/api/model/aktif", json={"anahtar": "tur:1"}).status_code == 200
    b = egitim_baslangici(ayar, ["insan", "tasit"])
    assert b["egitilmis"] is True and b["agirlik"] == str(agirlik)
    assert "Tur 1" in b["kaynak"]


def test_secili_model_otomatik_bulunan_agirligi_ezer(tur_ortami, yama):
    """Aktif model seçiliyken uygulamanın kendi uyumluluk araması devreye girmez."""
    c, calisma, agirlik = tur_ortami
    baska = calisma / "baska" / "best.pt"
    baska.parent.mkdir(parents=True)
    baska.write_bytes(b"sahte agirlik")
    yama("egitim_kayitlari", lambda *a: [{"id": "pipeline_9", "durum": "tamam", "model_mevcut": True,
                                          "model_yolu": str(baska), "kok": str(baska.parent),
                                          "ayarlar": {"model": "yolo11n.pt", "siniflar": ["insan", "tasit"]},
                                          "kaynak": "pipeline"}])
    from backend.servisler.egitim.tur import egitim_baslangici

    ayar = {"model": "yolo11n.pt", "parca": 640}
    assert egitim_baslangici(ayar, ["insan", "tasit"])["agirlik"] == str(baska)   # seçim yokken arama kazanır
    assert c.post("/api/model/aktif", json={"anahtar": "tur:1"}).status_code == 200
    assert egitim_baslangici(ayar, ["insan", "tasit"])["agirlik"] == str(agirlik)


def test_sinif_sirasi_tutmayan_secili_model_uyariyla_kullanilir(tur_ortami, yama):
    """Kullanıcının açık seçimi kazanır; sınıf listesi tutmuyorsa sessizce başka ağırlığa düşmek yerine uyarır."""
    c, calisma, _ = tur_ortami
    kimlik = "a1b2c3d4e5f60718"
    d = calisma / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(b"sahte agirlik")
    (d / "meta.json").write_text(json.dumps({
        "kimlik": kimlik, "ad": "masaustu_best", "eklenme": "2026-10-30 12:00", "imgsz": 1280, "genislik": 1920,
        "sinif_adlari": ["tasit", "insan"], "egitim": {"en_iyi": {"mAP50": 0.9, "mAP50_95": 0.7}},
    }), encoding="utf-8")
    yama("egitim_kayitlari", lambda *a: [])
    assert c.post("/api/model/aktif", json={"anahtar": f"kutuphane:{kimlik}"}).status_code == 200
    from backend.servisler.egitim.tur import egitim_baslangici

    b = egitim_baslangici({"model": "yolo11n.pt", "parca": 640}, ["insan", "tasit"])
    assert b["egitilmis"] is True and b["agirlik"] == str(d / "best.pt")
    assert "insan" in b["sinif_uyari"] and "tasit" in b["sinif_uyari"]


# ---- 3. Arayüz: taşınan bölüm ve anlaşılır düğmeler

def _panel(html, panel_id):
    bas = html.index(f'id="{panel_id}"')
    son = html.index('<div class="panel"', bas)
    return html[bas:son]


def test_yolo_dataset_bolumu_video_merkezinde():
    html = _oku("index.html")
    assert 'id="ydOlustur"' in _panel(html, "panel-video")
    assert 'id="ydOlustur"' not in _panel(html, "panel-egitim")
    assert 'id="ydCikti"' in _panel(html, "panel-video")


def test_aktif_ogrenme_dugmeleri_ne_yaptigini_yaziyor():
    html = _oku("index.html")
    panel = _panel(html, "panel-egitim")
    assert "Yeni tur eğit" in panel and "Eğitmeden etiket öner" in panel
    assert "Çalışan turu iptal et" in panel and "Eğitim ayarları" in panel
    assert 'id="mdDugmeNot"' in panel   # düğmelerin üstündeki "Kullanılacak model" satırı


def test_incelenen_egitimde_agirlik_silme_dugmesi_var():
    js = _oku("egitim-sonuclari.js")
    assert "/agirlik/sil" in js and "runWeightDelete" in js


# ---- 4. Eğitim kaydına ad verilir (best.pt'yi tanımak için)

def test_egitime_ad_verilir_ve_kayitta_gorunur(tur_ortami):
    c, calisma, _ = tur_ortami
    r = c.post("/api/egitim/tur_001/ad", json={"ad": "köpek modeli v2"})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["ad"] == "köpek modeli v2"
    # ad eğitim çıktısına değil, çalışma klasöründeki tek haritaya yazılır
    assert json.loads((calisma / "egitim_adlari.json").read_text(encoding="utf-8"))["tur_001"] == "köpek modeli v2"
    assert c.get("/api/egitim/tur_001").get_json()["ad"] == "köpek modeli v2"
    liste = c.get("/api/egitimler?yenile=1").get_json()["egitimler"]
    assert [e["ad"] for e in liste if e["id"] == "tur_001"] == ["köpek modeli v2"]


def test_bos_ad_kaydi_siler(tur_ortami):
    c, calisma, _ = tur_ortami
    c.post("/api/egitim/tur_001/ad", json={"ad": "deneme"})
    r = c.post("/api/egitim/tur_001/ad", json={"ad": "   "})
    assert r.status_code == 200 and r.get_json()["ad"] is None
    assert json.loads((calisma / "egitim_adlari.json").read_text(encoding="utf-8")) == {}
    assert c.get("/api/egitim/tur_001").get_json()["ad"] is None


def test_uzun_ad_kirpilir(tur_ortami):
    c, _, _ = tur_ortami
    r = c.post("/api/egitim/tur_001/ad", json={"ad": "a" * 120})
    assert r.status_code == 200 and r.get_json()["ad"] == "a" * 60


def test_olmayan_egitime_ad_verilemez(tur_ortami):
    c, _, _ = tur_ortami
    assert c.post("/api/egitim/yok_boyle/ad", json={"ad": "x"}).status_code == 404


def test_ad_silinen_agirliktan_sonra_da_okunur(tur_ortami):
    """Ağırlık silinse de kayıt listede kalır; verilen ad onunla birlikte durur."""
    c, _, _ = tur_ortami
    c.post("/api/egitim/tur_001/ad", json={"ad": "eski deneme"})
    assert c.post("/api/egitim/tur_001/agirlik/sil").status_code == 200
    assert c.get("/api/egitim/tur_001").get_json()["ad"] == "eski deneme"


def test_adlandirma_ve_silme_dugmeleri_secicinin_yaninda():
    js = _oku("egitim-sonuclari.js")
    assert "runRename" in js and "/ad" in js
    # iki düğme de "İncelenen eğitim" araç çubuğuna yazılıyor, detayın altına değil
    assert "runToolbarActions" in js


# ---- 5. Liste yalnızca diskte best.pt'si olan kayıtları gösterir

def test_egitimler_ucu_butun_kayitlari_dondurur(tur_ortami):
    """Filtre arayüzde: gösterge paneli ve özet bütün kayıtları görmeye devam eder."""
    c, _, agirlik = tur_ortami
    assert c.post("/api/egitim/tur_001/agirlik/sil").status_code == 200
    d = c.get("/api/egitimler?yenile=1").get_json()
    kayit = [e for e in d["egitimler"] if e["id"] == "tur_001"]
    assert kayit and kayit[0]["model_mevcut"] is False     # kayıt uçta duruyor
    assert not agirlik.exists()


def test_dosyasiz_kayitlar_listede_gizlenir():
    js = _oku("egitim-sonuclari.js")
    assert "model_mevcut" in js and "runShowMissing" in js
    html = _oku("index.html")
    assert 'id="runShowMissing"' in html
