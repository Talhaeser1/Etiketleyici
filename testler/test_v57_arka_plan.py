"""v5.7 testleri: SAHI analizi ve model indirme artık isteği bekletmeden arka planda çalışır.

Ultralytics ve sahi_engine sahte modüllerle değiştirilir; gerçek model ya da GPU gerekmez.
Çalıştırma:  python -m pytest testler/test_v57_arka_plan.py
"""
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import app as A  # noqa: E402
from backend.servisler.model.indirme import DESTEKLENEN_MODELLER  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402


def _sahte_moduller(monkeypatch, gecikme=0.0, olay=None):
    class SahteYOLO:
        names = {0: "insan"}

        def __init__(self, yol):
            self.yol = yol

    def sahi_vs_normal(model_yolu, yol, tile, overlap, conf, imgsz, model_obj=None):
        if olay is not None:
            olay.wait(5)
        time.sleep(gecikme)
        return ({"normal_kutu": 1, "sahi_kutu": 2, "tile_sayisi": 4},
                {"kutular": [{"x1": 1, "y1": 1, "x2": 5, "y2": 5, "cls": 0, "score": 0.9}]})

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=SahteYOLO))
    monkeypatch.setitem(sys.modules, "backend.servisler.model.sahi_engine", types.SimpleNamespace(sahi_vs_normal=sahi_vs_normal))


def _goruntuler(d, n):
    import cv2
    for i in range(n):
        cv2.imwrite(str(Path(d) / f"k{i}.jpg"), np.zeros((32, 32, 3), np.uint8))


def _bekle(c, sure=5):
    son = time.time() + sure
    while time.time() < son:
        d = c.get("/api/sahi/durum").get_json()
        if not d["calisiyor"]:
            return d
        time.sleep(0.05)
    raise AssertionError("SAHI işi bitmedi")


def _sifirla():
    st.SAHI_IS.update(calisiyor=False, i=0, n=0, ad=None, iptal=False, sonuc=None, hata=None)


def test_sahi_istegi_hemen_doner_ve_sonuc_durumdan_okunur(monkeypatch):
    _sifirla()
    olay = threading.Event()
    _sahte_moduller(monkeypatch, olay=olay)
    c = A.app.test_client()
    with tempfile.TemporaryDirectory() as d:
        _goruntuler(d, 3)
        bas = time.time()
        r = c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": d})
        assert r.status_code == 202 and r.get_json()["n"] == 3
        assert time.time() - bas < 2, "istek analiz bitene kadar beklememeli"
        assert c.get("/api/sahi/durum").get_json()["calisiyor"] is True
        # ikinci analiz aynı anda başlatılamaz
        assert c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": d}).status_code == 409
        olay.set()
        s = _bekle(c)
        assert s["hata"] is None
        rapor = s["sonuc"]["rapor"]
        assert rapor["goruntu_sayisi"] == 3 and rapor["sahi_kutu"] == 6 and not rapor["iptal_edildi"]
        assert (Path(d) / "sahi_rapor.json").exists()


def test_sahi_iptal_islenenleri_raporlar(monkeypatch):
    _sifirla()
    _sahte_moduller(monkeypatch, gecikme=0.15)
    c = A.app.test_client()
    with tempfile.TemporaryDirectory() as d:
        _goruntuler(d, 10)
        assert c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": d}).status_code == 202
        time.sleep(0.2)
        assert c.post("/api/sahi/iptal", json={}).get_json()["ok"] is True
        s = _bekle(c)
        rapor = s["sonuc"]["rapor"]
        assert rapor["iptal_edildi"] is True and 0 < rapor["goruntu_sayisi"] < 10


def test_sahi_gecersiz_girdi_400_ve_is_baslamaz(monkeypatch):
    _sifirla()
    _sahte_moduller(monkeypatch)
    c = A.app.test_client()
    assert c.post("/api/sahi_tahmin", json={"model": "", "goruntu": ""}).status_code == 400
    assert c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": "/yok/boyle/bir/yer"}).status_code == 400
    assert c.get("/api/sahi/durum").get_json()["calisiyor"] is False
    assert c.post("/api/sahi/iptal", json={}).get_json()["ok"] is False


def test_model_indirme_arka_planda(monkeypatch, yama):
    olay = threading.Event()

    class SahteYOLO:
        def __init__(self, yol):
            olay.wait(5)

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=SahteYOLO))
    yama("_model_var_mi", lambda mid: False)
    st.MODEL_INDIRME.clear()
    c = A.app.test_client()
    mid = DESTEKLENEN_MODELLER[0]["id"]
    bas = time.time()
    r = c.post("/api/model_indir", json={"id": mid})
    assert r.status_code == 202 and r.get_json()["durum"] == "indiriliyor"
    assert time.time() - bas < 2
    assert c.post("/api/model_indir", json={"id": mid}).get_json()["durum"] == "indiriliyor"   # ikinci kez başlatmaz
    olay.set()
    son = time.time() + 5
    while time.time() < son and c.get(f"/api/model_indir/durum?id={mid}").get_json()["durum"] == "indiriliyor":
        time.sleep(0.05)
    assert c.get(f"/api/model_indir/durum?id={mid}").get_json()["durum"] == "hazir"
    assert c.post("/api/model_indir", json={"id": "boyle-model-yok.pt"}).status_code == 400


def test_sahi_secici_flask_isparcaciginda_tk_acmaz(yama):
    """Dosya seçici ayrı süreçte açılır (subprocess). Flask iş parçacığında tkinter Windows'ta donma yapıyordu."""
    cagrilar = []
    yama("_dosya_penceresi", lambda baslik, turler: cagrilar.append(("dosya", baslik)) or "")
    yama("_klasor_penceresi", lambda baslik: cagrilar.append(("klasor", baslik)) or "/tmp")
    c = A.app.test_client()
    assert c.post("/api/sahi/girdi_sec", json={"tur": "model"}).get_json()["iptal"] is True
    assert c.post("/api/sahi/girdi_sec", json={"tur": "klasor"}).get_json()["ok"] is True
    assert [t for t, _ in cagrilar] == ["dosya", "klasor"]
    # Route Adım 6'da backend/api/sahi.py blueprint'ine taşındı (önceden app.py).
    kaynak = Path(__file__).resolve().parents[1] / "backend" / "api" / "sahi.py"
    assert "tkinter" not in kaynak.read_text(encoding="utf-8").split("def api_sahi_girdi_sec")[1].split("@bp.")[0]
