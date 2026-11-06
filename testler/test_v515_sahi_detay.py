"""v5.15 testleri: SAHI gelişmiş seçenekleri (hepsi opsiyonel).

Gerçek sahi_engine kullanılır; ultralytics yerine görüntüdeki beyaz dikdörtgenleri "tespit eden" sahte bir model
konur. Böylece parça kenarında kesilen nesne gerçek bir modeldeki gibi yarım kutu olarak bulunur.
Çalıştırma:  python -m pytest testler/test_v515_sahi_detay.py
"""
import sys
import tempfile
import time
import types
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.servisler.model import sahi_engine as E  # noqa: E402
from backend.servisler.model import sahi_degerlendirme as D  # noqa: E402


class _Kutular(list):
    pass


class _Kutu:
    def __init__(self, x1, y1, x2, y2, skor, cls):
        self.xyxy = np.array([[x1, y1, x2, y2]], dtype=float)
        self.conf = np.array([skor])
        self.cls = np.array([cls])


class _Sonuc:
    def __init__(self, kutular):
        self.boxes = _Kutular(kutular)


class BeyazKutuModeli:
    """Beyaz (255) bölgeleri nesne sayar; skor alanla artar (tam kutu, kesik parçadan yüksek skor alır)."""
    names = {0: "arac", 1: "insan"}

    def __init__(self, yol=None):
        self.yol = yol
        self.cagri = 0

    def _bul(self, img):
        gri = img[:, :, 0] if img.ndim == 3 else img
        sayi, _, istat, _ = cv2.connectedComponentsWithStats((gri > 200).astype(np.uint8))
        out = []
        for j in range(1, sayi):
            x, y, w, h, alan = istat[j]
            cls = 1 if img[y + h // 2, x + w // 2, 1] < 100 else 0   # macenta (yeşil kanal düşük) → insan
            out.append(_Kutu(x, y, x + w, y + h, min(0.99, 0.5 + alan / 10000), cls))
        return _Sonuc(out)

    def predict(self, kaynak, imgsz=640, conf=0.25, verbose=False, **kwargs):
        self.cagri += 1
        if isinstance(kaynak, list):
            return [self._bul(k) for k in kaynak]
        return [self._bul(kaynak)]


def _sahne(yol, nesneler, W=2000, H=1000):
    img = np.zeros((H, W, 3), np.uint8)
    for x1, y1, x2, y2, *renk in nesneler:
        img[y1:y2, x1:x2] = renk[0] if renk else (255, 255, 255)
    cv2.imwrite(str(yol), img)
    return img


# ---- birleştirme -------------------------------------------------------------------------------------------

def test_kesik_kutu_nmsde_kalir_ios_ve_nmm_ile_temizlenir():
    tam = {"x1": 0, "y1": 0, "x2": 100, "y2": 50, "score": 0.9, "cls": 0}
    kesik = {"x1": 60, "y1": 0, "x2": 100, "y2": 50, "score": 0.6, "cls": 0}   # IoU 0.4, IOS 1.0
    assert len(E.kutulari_birlestir([tam, kesik], "nms", "iou", 0.5)) == 2
    assert len(E.kutulari_birlestir([tam, kesik], "nms", "ios", 0.5)) == 1
    kayma = {"x1": 80, "y1": 0, "x2": 130, "y2": 50, "score": 0.6, "cls": 0}
    birlesik = E.kutulari_birlestir([tam, kayma], "nmm", "ios", 0.3)
    assert len(birlesik) == 1 and birlesik[0]["x2"] == 130 and birlesik[0]["score"] == 0.9


def test_nmm_buyuyen_kutuyla_yeniden_eslestirir():
    """Büyük nesne hem yatay hem dikey parça kenarında kesilince (v5.15 tarayıcı kontrolünde bulundu):
    üst şerit ilk sırada gelse bile, sağ kenardaki dikey parça büyüyen kutuyla eşleşip birleşmeli."""
    serit = {"x1": 0, "y1": 0, "x2": 300, "y2": 26, "score": 0.99, "cls": 0}
    tam = {"x1": 0, "y1": 0, "x2": 300, "y2": 180, "score": 0.95, "cls": 0}     # şerit önce gelsin
    dikey = {"x1": 268, "y1": 0, "x2": 300, "y2": 180, "score": 0.90, "cls": 0}
    import itertools
    for sira in itertools.permutations([serit, dikey, tam]):
        out = E.kutulari_birlestir(list(sira), "nmm", "ios", 0.5, True)
        assert len(out) == 1 and (out[0]["x2"], out[0]["y2"]) == (300, 180), sira
    # tam kutu yokken şerit ile dikey parça yalnızca köşede kesişir: ayrı kalmaları doğru
    assert len(E.kutulari_birlestir([serit, dikey], "nmm", "ios", 0.5, True)) == 2


def test_sinif_bazli_birlestirme_farkli_siniflari_korur():
    a = {"x1": 0, "y1": 0, "x2": 50, "y2": 50, "score": 0.9, "cls": 0}
    b = {"x1": 0, "y1": 0, "x2": 50, "y2": 50, "score": 0.8, "cls": 1}
    assert len(E.kutulari_birlestir([a, b], "nms", "iou", 0.5, sinif_bazli=False)) == 1
    assert len(E.kutulari_birlestir([a, b], "nms", "iou", 0.5, sinif_bazli=True)) == 2


def test_gecersiz_secenek_hata_verir():
    for kotu in ({"birlestirme": "x"}, {"metrik": "dice"}, {"esik": 2}):
        try:
            E.secenekleri_dogrula(kotu)
        except ValueError:
            continue
        raise AssertionError(f"{kotu} kabul edilmemeliydi")


# ---- motor -------------------------------------------------------------------------------------------------

def test_parca_kenarindaki_nesne_varsayilanda_cift_akilli_birlestirmede_tek():
    # tile 1024, overlap 0.2, genişlik 2000 → parçalar x=0, 819, 976. Nesne x=1000–1060: ilk parça onu x=1024'te keser.
    with tempfile.TemporaryDirectory() as d:
        yol = Path(d) / "a.png"
        _sahne(yol, [(1000, 100, 1060, 140)])
        m = BeyazKutuModeli()
        eski = E.sahi_tahmin("m.pt", yol, 1024, 0.2, model_obj=m)
        yeni = E.sahi_tahmin("m.pt", yol, 1024, 0.2, model_obj=m,
                             secenek={"birlestirme": "nmm", "metrik": "ios", "sinif_bazli": True})
        assert eski["tile_sayisi"] == 3 and eski["kutu_sayisi"] == 2, "v5.14 davranışı: kesik parça ayrı kutu kalır"
        assert yeni["kutu_sayisi"] == 1
        k = yeni["kutular"][0]
        assert (round(k["x1"]), round(k["x2"])) == (1000, 1060)
        assert not list(Path(d).glob(".*")), "parçalar artık diske yazılmamalı"


def test_parcalar_toplu_verilir_ve_tam_kare_eklenir():
    with tempfile.TemporaryDirectory() as d:
        yol = Path(d) / "a.png"
        _sahne(yol, [(10, 10, 40, 40)])
        m = BeyazKutuModeli()
        r = E.sahi_tahmin("m.pt", yol, 512, 0.2, model_obj=m, secenek={"tam_kare": True, "metrik": "ios"})
        assert r["tile_sayisi"] == 15 and m.cagri == 3   # 15 parça → 8+7 toplu çağrı + 1 tam kare
        assert r["tam_kare_kutu"] == 1 and r["kutu_sayisi"] == 1


def test_parca_koordinati_kareye_ve_kucuk_resme_kaymadan_doner(tmp_path):
    yol = tmp_path / "konum.png"
    _sahne(yol, [(900, 450, 940, 490)], W=1280, H=720)
    r = E.sahi_tahmin("m.pt", yol, 480, 0.2, model_obj=BeyazKutuModeli(),
                      secenek={"sinif_bazli": True})
    assert r["kutu_sayisi"] >= 1
    assert any((k["x1"], k["y1"], k["x2"], k["y2"]) == (900, 450, 940, 490)
               for k in r["kutular"])
    # Demo 320 px genişliğe indirirken özgün koordinatı W/H ile ölçekler.
    k = next(k for k in r["kutular"] if k["x1"] == 900 and k["y1"] == 450)
    assert (k["x1"] / 1280 * 320, k["y1"] / 720 * 180) == (225, 112.5)


def test_kutu_durumlari_ayni_etiketi_iki_kez_dogru_saymaz():
    gercek = [{"cls": 0, "x1": 10, "y1": 10, "x2": 30, "y2": 30}]
    tahmin = [{**gercek[0], "score": 0.9}, {**gercek[0], "score": 0.8}]
    assert D.kutu_durumlari(tahmin, gercek) == (["dogru", "yanlis"], ["dogru"])
    assert D.kutu_durumlari([], gercek) == ([], ["kacirilan"])


def test_turkce_karakterli_yol_okunur():
    with tempfile.TemporaryDirectory() as d:
        klasor = Path(d) / "Görüntüler_şğ"
        klasor.mkdir()
        yol = klasor / "kare_ı.png"
        ok, buf = cv2.imencode(".png", np.full((64, 64, 3), 255, np.uint8))
        buf.tofile(str(yol))
        assert E.goruntu_oku(yol) is not None


# ---- doğruluk ----------------------------------------------------------------------------------------------

def test_eslestirme_tp_fp_fn_ve_boyut():
    g = [{"x1": 0, "y1": 0, "x2": 20, "y2": 20, "cls": 0}, {"x1": 100, "y1": 100, "x2": 300, "y2": 300, "cls": 0}]
    t = [{"x1": 1, "y1": 1, "x2": 20, "y2": 20, "cls": 0, "score": 0.9},     # doğru
         {"x1": 0, "y1": 0, "x2": 20, "y2": 20, "cls": 0, "score": 0.5},     # aynı etikete ikinci tahmin → yanlış
         {"x1": 100, "y1": 100, "x2": 300, "y2": 300, "cls": 1, "score": 0.9}]   # yanlış sınıf
    s = D.ozetle(D.eslestir(t, g))
    assert (s["tp"], s["fp"], s["fn"]) == (1, 2, 1)
    assert s["boyut"]["kucuk"] == {"etiket": 1, "bulunan": 1, "recall": 1.0}
    assert s["boyut"]["buyuk"]["recall"] == 0.0
    assert s["precision"] == round(1 / 3, 4) and s["recall"] == 0.5


def test_etiket_okuma_kutu_ve_poligon_ile_labels_klasoru():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "images" / "val").mkdir(parents=True)
        (Path(d) / "labels" / "val").mkdir(parents=True)
        g = Path(d) / "images" / "val" / "k.jpg"
        g.write_bytes(b"x")
        e = Path(d) / "labels" / "val" / "k.txt"
        e.write_text("0 0.5 0.5 0.2 0.4\n1 0.1 0.1 0.3 0.1 0.3 0.3\nbozuk satir\n", encoding="utf-8")
        assert D.etiket_yolu_bul(g) == e
        kutular = D.etiket_oku(e, 100, 200)
        assert len(kutular) == 2
        assert [round(v) for v in (kutular[0]["x1"], kutular[0]["y1"], kutular[0]["x2"], kutular[0]["y2"])] == [40, 60, 60, 140]
        assert kutular[1]["cls"] == 1 and round(kutular[1]["x2"]) == 30


# ---- uçtan uca (API) ---------------------------------------------------------------------------------------

def _bekle(c, sure=10):
    son = time.time() + sure
    while time.time() < son:
        d = c.get("/api/sahi/durum").get_json()
        if not d["calisiyor"]:
            return d
        time.sleep(0.05)
    raise AssertionError("SAHI işi bitmedi")


def _hazirla(monkeypatch, d):
    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=BeyazKutuModeli))
    st.SAHI_IS.update(calisiyor=False, i=0, n=0, ad=None, iptal=False, sonuc=None, hata=None, kutular=None)
    # önizleme kutuları <çalışma>/sahi_onizleme/'ye yazılır: projenin gerçek calisma/ klasörüne dokunulmasın
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=Path(d) / "calisma"))
    img_dir, lbl_dir = Path(d) / "images", Path(d) / "labels"
    img_dir.mkdir()
    lbl_dir.mkdir()
    # 1. sahne: parça kenarında araç + uzakta insan; etiketli
    _sahne(img_dir / "a.png", [(1000, 100, 1060, 140), (300, 600, 320, 640, (255, 0, 255))])
    (lbl_dir / "a.txt").write_text("0 0.515 0.12 0.03 0.04\n1 0.155 0.62 0.01 0.04\n", encoding="utf-8")
    # 2. sahne: etiketsiz
    _sahne(img_dir / "b.png", [(50, 50, 90, 90)])
    return img_dir


def test_secenekler_kapaliyken_rapor_v514_ile_ayni(monkeypatch):
    c = A.app.test_client()
    with tempfile.TemporaryDirectory() as d:
        img_dir = _hazirla(monkeypatch, d)
        assert c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": str(img_dir)}).status_code == 202
        s = _bekle(c)
        assert s["hata"] is None
        r = s["sonuc"]["rapor"]
        assert set(r) == {"goruntu_sayisi", "normal_kutu", "sahi_kutu", "tile_sayisi", "tile", "overlap", "iptal_edildi"}
        assert r["sahi_kutu"] == 3 + 1   # a: araç çift (kesik) + insan; b: 1
        assert set(s["sonuc"]["gorseller"][0]) == {"ad", "normal_kutu", "sahi_kutu", "tile_sayisi", "tile", "overlap"}
        assert "kutular" not in s
        assert c.get("/api/sahi/onizleme?i=0").status_code == 404
        assert not (img_dir / "sahi_rapor.csv").exists()


def test_tum_secenekler_acik(monkeypatch):
    c = A.app.test_client()
    with tempfile.TemporaryDirectory() as d:
        img_dir = _hazirla(monkeypatch, d)
        govde = {"model": "m.pt", "goruntu": str(img_dir), "tile": 1024, "overlap": 0.2,
                 "secenek": {"tam_kare": True, "birlestirme": "nmm", "metrik": "ios", "sinif_bazli": True, "esik": 0.5},
                 "dogruluk": True, "iou_esik": 0.5, "onizleme": True, "detayli": True}
        assert c.post("/api/sahi_tahmin", json=govde).status_code == 202
        s = _bekle(c)
        assert s["hata"] is None, s["hata"]
        r = s["sonuc"]["rapor"]
        assert r["sahi_kutu"] == 2 + 1 and r["secenek"]["birlestirme"] == "nmm"
        dg = r["dogruluk"]
        assert dg["etiketli_goruntu"] == 1 and dg["etiketsiz_goruntu"] == 1
        assert (dg["sahi"]["tp"], dg["sahi"]["fp"], dg["sahi"]["fn"]) == (2, 0, 0)
        assert dg["sahi"]["recall"] == 1.0 and dg["sahi"]["boyut"]["orta"]["etiket"] == 1
        det = r["detay"]
        assert det["model"] == "m.pt" and det["sinif"]["arac"]["sahi"] == 2 and det["sinif"]["insan"]["sahi"] == 1
        assert sum(det["boyut"]["sahi"].values()) == 3
        satir = s["sonuc"]["gorseller"][0]
        assert satir["sahi_tp"] == 2 and "sure_ms" in satir
        assert (img_dir / "sahi_rapor.csv").read_text(encoding="utf-8").startswith("﻿ad;normal_kutu;sahi_kutu")
        # önizleme
        o = c.get("/api/sahi/onizleme?i=0&katman=normal,sahi,etiket,izgara").get_json()
        assert o["ok"] and o["resim"].startswith("data:image/jpeg;base64,") and o["etiket"] == 2 and o["n"] == 2
        assert c.get("/api/sahi/onizleme?i=5").status_code == 400
        # kutular bellekte birikmez: yalnızca satır ofsetleri; kutular çalışma klasöründeki JSONL'de
        k = st.SAHI_IS["kutular"]
        assert "kayitlar" not in k and len(k["ofsetler"]) == 2
        assert Path(k["dosya"]).parent == Path(d) / "calisma" / "sahi_onizleme" and Path(k["dosya"]).is_file()
        Path(k["dosya"]).unlink()   # dosya giderse 500 değil, açıklayıcı 410
        assert c.get("/api/sahi/onizleme?i=0").status_code == 410
        # CSV indirme
        cv = c.get("/api/sahi/csv")
        assert cv.status_code == 200 and "attachment" in cv.headers["Content-Disposition"]
        assert "a.png;" in cv.get_data(as_text=True)


def test_gecersiz_gelismis_secenek_400(monkeypatch):
    c = A.app.test_client()
    with tempfile.TemporaryDirectory() as d:
        img_dir = _hazirla(monkeypatch, d)
        for kotu in ({"secenek": {"metrik": "dice"}}, {"dogruluk": True, "iou_esik": 3},
                     {"dogruluk": True, "etiket_klasoru": str(Path(d) / "yok")}):
            r = c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": str(img_dir), **kotu})
            assert r.status_code == 400, kotu
        assert st.SAHI_IS["calisiyor"] is False
