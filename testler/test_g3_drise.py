"""G3: D-RISE benzeri ısı haritası (backend/utils/drise.py, aciklama.isi_haritasi_hesapla, GET /api/acikla_isi/<kare>).

Saf fonksiyonlar sentetik sahte dedektörle denenir (model yok); uç 409 / 400 / yetki kuralları ve şeması sahte toplu
çıkarımla; son test proje kökündeki yolov8n.pt ile n = 50 hızlı duman (dosya yoksa atlanır; CPU'da çalışır).
"""
import hashlib
import inspect
import re
import sys
import time
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402
from backend.servisler.kalite import aciklama as AC  # noqa: E402
from backend.utils import cikarim, drise  # noqa: E402

HEDEF = [40.0, 40.0, 80.0, 80.0]   # 120×120 kırpıntıda ortadaki kutu


def sahte_dedektor(img):
    """Yalnız kutunun ortası (50-70 px) açıkken (gri değil) hedefi bulur; güven açık oranıyla artar."""
    orta = img[50:70, 50:70].astype(float)
    acik = float((np.abs(orta - drise.ORTME_DEGERI).mean(axis=2) > 20).mean())
    if acik < 0.3:
        return np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=np.int64)
    return np.array([HEDEF]), np.array([acik]), np.array([0])


def tahminci(resimler):
    return [sahte_dedektor(r) for r in resimler]


def _resim():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 40, (120, 120, 3)).astype(np.uint8)   # koyu zemin: örtme grisi 114'ten ayrışır
    img[40:80, 40:80] = 230
    return img


# ------------------------------------------------------------------ saf fonksiyonlar
def test_maske_sekli_araligi_ortalamasi_ve_seed():
    M = drise.maskeler(200, 8, 0.5, (64, 96), seed=7)
    assert M.shape == (200, 64, 96) and M.dtype == np.float32
    assert M.min() >= 0 and M.max() <= 1
    assert abs(float(M.mean()) - 0.5) < 0.05
    assert np.array_equal(M, drise.maskeler(200, 8, 0.5, (64, 96), seed=7))
    assert not np.array_equal(M, drise.maskeler(200, 8, 0.5, (64, 96), seed=8))
    # partiler hâlinde üretim tek seferlikle aynı diziyi verir
    assert np.array_equal(np.concatenate(list(drise.maske_partileri(200, 8, 0.5, (64, 96), 7, parti=16))), M)


def test_benzerlik_iou_carpi_guven_ve_sinif():
    kutular = np.array([[0, 0, 10, 10], [40, 40, 80, 80], [40, 40, 60, 80]])
    assert drise.benzerlik(HEDEF, 0, kutular, [0.9, 0.8, 0.95], [0, 0, 1]) == pytest.approx(0.8)
    assert drise.benzerlik(HEDEF, {1}, kutular, [0.9, 0.8, 0.95], [0, 0, 1]) == pytest.approx(0.5 * 0.95)
    assert drise.benzerlik(HEDEF, 2, kutular, [0.9, 0.8, 0.95], [0, 0, 1]) == 0.0
    assert drise.benzerlik(HEDEF, 0, np.zeros((0, 4)), [], []) == 0.0


def test_ortule_acik_yer_resim_ortulu_yer_gri():
    img = _resim()
    m = np.zeros((120, 120), np.float32)
    m[:, :60] = 1
    o = drise.ortule(img, m)
    assert np.array_equal(o[:, :60], img[:, :60]) and (o[:, 60:] == drise.ORTME_DEGERI).all()


def test_sahte_dedektorle_tepe_kutunun_icinde_ve_tekrarlanabilir():
    img = _resim()
    r = drise.hesapla(tahminci, img, HEDEF, {0}, n=300, izgara=6, p=0.5, seed=0, parti=32)
    h = r["harita"]
    assert r["taban"] == pytest.approx(1.0) and h.shape == (120, 120) and len(r["agirliklar"]) == 300
    y, x = np.unravel_index(np.argmax(h), h.shape)
    assert 40 <= y < 80 and 40 <= x < 80
    assert h[50:70, 50:70].mean() > h[:20, :].mean()
    r2 = drise.hesapla(tahminci, img, HEDEF, {0}, n=300, izgara=6, p=0.5, seed=0, parti=32)
    assert np.array_equal(h, r2["harita"])
    g = drise.izgaraya_indir(h, 32)
    assert g.shape == (32, 32) and g.min() == 0 and g.max() == pytest.approx(1)


def test_taban_dusukse_maske_calismaz():
    say = {"n": 0}

    def bos(resimler):
        say["n"] += len(resimler)
        return [(np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=np.int64)) for _ in resimler]
    r = drise.hesapla(bos, _resim(), HEDEF, {0}, n=100)
    assert r["harita"] is None and r["taban"] == 0 and say["n"] == 1
    r = drise.hesapla(tahminci, _resim(), HEDEF, {0}, n=100, taban_esik=1.5)
    assert r["harita"] is None


def test_drise_proje_ici_import_yapmaz():
    kaynak = (KOK / "backend/utils/drise.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+backend", kaynak, re.M)
    assert "D-RISE benzeri" in drise.YONTEM


# ------------------------------------------------------------------ uç
@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    Image.fromarray(_resim()).save(img / "kare.png")
    (lab / "kare.txt").write_text("0 0.5 0.5 0.333333 0.333333\n", encoding="utf-8")
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": []})
    monkeypatch.setattr(st, "ROL", {"test": set(), "tampon": set()})
    yama("read_classes", lambda: ["nesne"])
    yama("gpu_mesgul", lambda: None, kaynak="backend.api.egitim_pipeline")
    etiket_degisti()
    sahte_pt = work / "sahte.pt"
    sahte_pt.write_bytes(b"x")
    from backend.servisler.model import aktif
    monkeypatch.setattr(aktif, "agirlik", lambda: {"yol": str(sahte_pt), "ad": "sahte", "sinif_adlari": ["nesne"],
                                                    "tam_kare": True, "imgsz": 120, "genislik": 0})
    monkeypatch.setattr(AC, "_isi_modeli", lambda yol, mtime: object())
    monkeypatch.setattr(cikarim, "toplu_tahmin", lambda model, resimler, karar, **k: tahminci(resimler))
    return A.app.test_client(), depo, lab


def test_uc_sema_ve_etiket_degismez(ortam):
    client, _, lab = ortam
    once = hashlib.sha256((lab / "kare.txt").read_bytes()).hexdigest()
    r = client.get("/api/acikla_isi/kare.png?kutu=0&n=60")
    assert r.status_code == 200, r.json
    j = r.json
    for alan in ("izgara", "sure_ms", "n_maske", "izgara_hucre", "p", "seed", "mod", "taban_benzerlik", "yontem",
                 "kirpinti", "kutu", "not_"):
        assert alan in j
    assert len(j["izgara"]) == 32 and len(j["izgara"][0]) == 32
    assert j["n_maske"] == 60 and j["yontem"] == "D-RISE benzeri, kara kutu örtme" and j["seed"] == 0
    assert j["not_"] == ("Isı haritası modelin bu kutu için nereye duyarlı olduğunu gösterir; "
                         "nedensellik kanıtı değildir.")
    assert j["kirpinti"] == [0, 0, 120, 120] and j["sure_ms"] >= 0
    # aynı seed -> aynı harita; koordinatla verilen kutu da çalışır
    j2 = client.get("/api/acikla_isi/kare.png?x1=0.3333&y1=0.3333&x2=0.6667&y2=0.6667&cls=0&norm=1&n=60").json
    assert j2["izgara"] == j["izgara"]
    assert hashlib.sha256((lab / "kare.txt").read_bytes()).hexdigest() == once


def test_varsayilan_maske_sayisi_ve_yuksek_secim(ortam):
    client, _, _ = ortam
    assert inspect.signature(drise.hesapla).parameters["n"].default == 200
    assert inspect.signature(AC.isi_haritasi_hesapla).parameters["n_maske"].default == 200
    for sorgu, beklenen in (("", 200), ("&n=500", 500)):
        r = client.get(f"/api/acikla_isi/kare.png?kutu=0{sorgu}")
        assert r.status_code == 200, r.json
        assert r.json["n_maske"] == beklenen


def test_uc_taban_dusukse_harita_yok(ortam, monkeypatch):
    client, _, _ = ortam
    monkeypatch.setattr(cikarim, "toplu_tahmin", lambda model, resimler, karar, **k:
                        [(np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=np.int64)) for _ in resimler])
    j = client.get("/api/acikla_isi/kare.png?kutu=0").json
    assert j["izgara"] is None and j["n_maske"] == 0 and "anlamlı değil" in j["mesaj"]


def test_uc_gpu_mesgulken_409(ortam, yama):
    client, _, _ = ortam
    yama("gpu_mesgul", lambda: "Eğitim", kaynak="backend.api.egitim_pipeline")
    r = client.get("/api/acikla_isi/kare.png?kutu=0")
    assert r.status_code == 409 and "İş bitince deneyin." in r.json["error"]


def test_uc_baska_harita_hesaplanirken_409(ortam):
    client, _, _ = ortam
    assert AC._ISI_KILIT.acquire(blocking=False)
    try:
        assert client.get("/api/acikla_isi/kare.png?kutu=0").status_code == 409
    finally:
        AC._ISI_KILIT.release()


def test_uc_kutu_yoksa_400_ve_yalniz_yonetici(ortam):
    client, depo, _ = ortam
    assert client.get("/api/acikla_isi/kare.png").status_code == 400
    assert client.get("/api/acikla_isi/kare.png?kutu=5").status_code == 400
    misafir = A.app.test_client()
    misafir.set_cookie("etiketci", depo.ekle("Bora", "dogrudan"))
    assert misafir.get("/api/acikla_isi/kare.png?kutu=0").status_code == 403
    from backend.cekirdek.yetki import ETIKETCI_UCLARI
    assert "etiketleme.acikla_isi" not in ETIKETCI_UCLARI


def test_arayuz_dugmesi_ve_durust_not():
    html = (KOK / "frontend/index.html").read_text(encoding="utf-8")
    js = (KOK / "frontend/sayfalar/isi-haritasi.js").read_text(encoding="utf-8")
    assert 'id="isiHesapla"' in html and '<script src="/static/sayfalar/isi-haritasi.js" defer></script>' in html
    assert re.search(r"dugmeIsle\(dugme, hesapla", js) and "getElementById('isiHesapla')" in js
    assert "Hesap süresi: ${sn} sn · ${r.n_maske} maske" in js
    assert re.search(r'<select id="isiMaskeSayisi">\s*<option value="200" selected>', html)
    assert all(f'<option value="{n}">' in html for n in (500, 1000, 2000))
    assert "getElementById('isiMaskeSayisi')" in js and "&n=${maskeSayisi.value}" in js
    assert "nedensellik kanıtı değildir" in js
    assert "style=" not in js and ".style." not in js


# ------------------------------------------------------------------ gerçek küçük model (duman)
def test_gercek_yolov8n_ile_n50_duman():
    pt = KOK / "yolov8n.pt"
    if not pt.exists():
        pytest.skip("yolov8n.pt yok")
    pytest.importorskip("ultralytics")
    from ultralytics import YOLO
    from ultralytics.utils import ASSETS
    from backend.utils import ortak as O

    img = O.goruntu_oku(Path(ASSETS) / "bus.jpg")
    if img is None:
        pytest.skip("Ultralytics örnek resmi yok")
    model = YOLO(str(pt))
    karar = {"imgsz": 640, "conf": 0.01, "iou": 0.7}
    b, s, c = cikarim.toplu_tahmin(model, [img], karar, device="cpu")[0]
    if not (c == 0).any():
        pytest.skip("Örnek resimde insan bulunamadı")
    i = int(np.argmax(np.where(c == 0, s, 0)))
    x1, y1, x2, y2 = b[i]
    H, W = img.shape[:2]
    kx, ky = int(min(max(0, (x1 + x2) / 2 - 160), W - 320)), int(min(max(0, (y1 + y2) / 2 - 160), H - 320))
    kirp = np.ascontiguousarray(img[ky:ky + 320, kx:kx + 320])
    hedef = [x1 - kx, y1 - ky, x2 - kx, y2 - ky]
    k2 = {**karar, "imgsz": 320}
    t0 = time.perf_counter()
    r = drise.hesapla(lambda L: cikarim.toplu_tahmin(model, L, k2, device="cpu"), kirp, hedef, {0}, n=50, seed=0)
    sure = time.perf_counter() - t0
    assert r["taban"] > 0.1 and r["harita"].shape == (320, 320) and len(r["agirliklar"]) == 50
    assert np.isfinite(r["harita"]).all() and sure < 120
    print(f"yolov8n CPU, 320 px kırpıntı, 50 maske: {sure:.2f} sn")
