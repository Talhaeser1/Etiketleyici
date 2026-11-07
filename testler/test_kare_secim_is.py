"""Tarama, cache, kayıt ve model adaptörleri: sentetik video ve sahte model."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.isciler import kare_secim as W
from backend.servisler.video.kare_secim_is import VARSAYILAN, model_egitim_bilgisi
from backend.servisler.video.kare_vektor import uyarlanan_batch, YoloVektorHook
from backend.depolama.kare_secim import VektorOnbellek
from backend.servisler.aktif_ogrenme.oncelik import varsayilan_agirliklar


@pytest.fixture
def job(tmp_path):
    video = tmp_path / "sentetik.avi"
    v = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    assert v.isOpened()
    for i in range(12):
        img = np.zeros((240, 320, 3), np.uint8)
        cv2.rectangle(img, (i * 10, 20), (i * 10 + 40, 70), (255, 255, 255), -1)
        v.write(img)
    v.release()
    for alt in ("images", "labels", "is"):
        (tmp_path / alt).mkdir()
    return {"video": str(video), "cikti": str(tmp_path / "is"), "images": str(tmp_path / "images"),
            "labels": str(tmp_path / "labels"), "onek": "sentetik", "siniflar": ["insan", "tasit"],
            "yontem": "bulanik", "ayar": {**VARSAYILAN, "butce": 3, "pay": 1, "on_genislik": 224},
            "sahi": {"acik": False}, "guven": .25, "test_pay": 60, "yasak": [], "mevcut": [],
            "model": None, "kare": 12, "sinif_sayim": {"0": 100, "1": 10},
            "oncelik_agirlik": varsayilan_agirliklar(), "gunluk": str(tmp_path / "gunluk.jsonl"),
            "onbellek": str(tmp_path / "vektorler")}


def test_modelsiz_kareler_etiketsiz_1280_kurali_ve_gunluk(job):
    sonuc = W.secim_isini_calistir(job)
    assert sonuc["durum"] == "tamam", sonuc
    assert len(sonuc["kaydedilen"]) == 3
    d = Path(job["cikti"])
    assert not list((d / "sahne/labels").glob("*.txt"))
    img = cv2.imread(str(next((d / "sahne/images").glob("*.jpg"))))
    assert img.shape[1] == 224
    kayit = json.loads(Path(job["gunluk"]).read_text(encoding="utf-8"))
    assert kayit["seed"] == 42 and len(kayit["secilen"]) == 3
    assert len(kayit["video_sha256"]) == 64
    assert kayit["sonuc"]["kaydedilen"] == sonuc["kaydedilen"]


def test_iptal_gunluk_ve_sonuc_yazar(job):
    sonuc = W.secim_isini_calistir(job, iptal=lambda: True)
    assert sonuc["durum"] == "iptal"
    assert not sonuc["kaydedilen"]
    assert Path(job["gunluk"]).exists()


def test_test_pay_ve_mevcut_kare_secime_girmez(job):
    job.update(yasak=[5], test_pay=2, mevcut=[0])
    sonuc = W.secim_isini_calistir(job)
    assert sonuc["durum"] == "tamam"
    assert set(sonuc["secilen"]).isdisjoint({0, 3, 4, 5, 6, 7})


def test_cache_video_model_ve_bozuk_dosya(tmp_path):
    a = VektorOnbellek(tmp_path, "video1", {"model": "a"})
    a.yaz(5, [1, 0])
    assert a.oku(5).tolist() == [1, 0]
    assert VektorOnbellek(tmp_path, "video2", {"model": "a"}).oku(5) is None
    assert VektorOnbellek(tmp_path, "video1", {"model": "b"}).oku(5) is None
    (a.kok / "00000005.npy").write_bytes(b"bozuk")
    assert a.oku(5) is None


def test_oom_batch_kuculur_kayip_ve_tekrar_yok():
    cagrilar = []
    def sahte(xs):
        cagrilar.append(list(xs))
        if len(xs) > 2:
            raise RuntimeError("CUDA out of memory")
        return np.array([[x + 1, 1] for x in xs])
    x, batch = uyarlanan_batch(list(range(5)), sahte, batch=4)
    assert batch == 2 and len(x) == 5
    assert np.allclose(np.linalg.norm(x, axis=1), 1)
    assert cagrilar[1:] == [[0, 1], [2, 3], [4]]


def test_yolo_hook_ayni_model_ve_hata_sonrasi_kaldirilir():
    import torch
    class SPPF(torch.nn.Module):
        def forward(self, x):
            return x
    katman = SPPF()
    model = SimpleNamespace(model=torch.nn.Sequential(katman))
    with pytest.raises(RuntimeError, match="deneme"):
        with YoloVektorHook(model) as h:
            model.model(torch.ones(1, 3, 2, 2))
            assert np.allclose(h.al(), np.ones(3) / np.sqrt(3))
            raise RuntimeError("deneme")
    assert len(katman._forward_hooks) == 0


def test_yolo_hook_calisan_aga_baglanir():
    # Ultralytics 8.4: predict() kaynaştırılmış ağı predictor.model.model üzerinden çalıştırır; model.model'e
    # takılan kanca hiç tetiklenmez. Kanca çalışan ağdaki SPPF'e bağlanmalı.
    import torch
    class SPPF(torch.nn.Module):
        def forward(self, x):
            return x
    calisan, eski = SPPF(), SPPF()
    model = SimpleNamespace(model=torch.nn.Sequential(eski),
                            predictor=SimpleNamespace(model=SimpleNamespace(model=torch.nn.Sequential(calisan))))
    with YoloVektorHook(model) as h:
        model.predictor.model.model(torch.ones(1, 4, 2, 2))
        assert np.allclose(h.al(), np.ones(4) / 2)
        assert len(eski._forward_hooks) == 0
    assert len(calisan._forward_hooks) == 0


def test_esit_pencere_her_pencereden_bir_kare(job):
    job["yontem"] = "esit"
    sonuc = W.secim_isini_calistir(job)
    assert sonuc["durum"] == "tamam", sonuc
    assert len(sonuc["kaydedilen"]) == 3
    # 12 kare, 3 pencere: her pencereden (0-3, 4-7, 8-11) tam bir kare
    assert sorted(n // 4 for n in sonuc["secilen"]) == [0, 1, 2]
    kayit = json.loads(Path(job["gunluk"]).read_text(encoding="utf-8"))
    assert kayit["yontem"] == "esit" and kayit["puan_turu"] == "laplacian_varyansi"


def test_vektor_ikinci_calistirmada_yeniden_hesaplanmaz(job):
    cagrilar = []
    class Sahte:
        bilgi = {"model": "stub", "girdi": 224}
        def __init__(self, *args):
            pass
        def __call__(self, imgs):
            cagrilar.append(len(imgs))
            return np.array([[float(img.mean()), float(img.std())] for img in imgs])
        def bellek_bosalt(self):
            pass
    job["yontem"] = "cesitli"
    job["ayar"]["kumeleme"] = "kmerkez"
    assert W.secim_isini_calistir(job, vektor_yukle=Sahte)["durum"] == "tamam"
    assert sum(cagrilar) == 12
    job["cikti"] = str(Path(job["cikti"]).parent / "ikinci")
    assert W.secim_isini_calistir(job, vektor_yukle=Sahte)["durum"] == "tamam"
    assert sum(cagrilar) == 12


@pytest.mark.parametrize("tarama,sahi_sayisi", [("hizli", 3), ("tam", 15)])
def test_hizli_tarama_sahi_yalniz_on_etikette(job, monkeypatch, tarama, sahi_sayisi):
    agirlik = Path(job["cikti"]) / "best.pt"
    agirlik.write_bytes(b"stub")
    job.update(model={"yol": str(agirlik)}, yontem="az_sinif", sahi={"acik": True})
    job["ayar"]["tarama"] = tarama
    say = {"sahi": 0, "normal": 0}
    def kutular(img):
        assert img.shape[1] == 320
        return [dict(x1=10, y1=10, x2=30, y2=30, cls=0, score=.8)]
    def normal(m, img, **kw):
        say["normal"] += 1
        return kutular(img)
    def sahi(*args, img, **kw):
        say["sahi"] += 1
        assert kw["tile"] == 640
        return {"kutular": kutular(img)}
    monkeypatch.setattr(W, "normal_tahmin", normal)
    monkeypatch.setattr(W, "sahi_tahmin", sahi)
    r = W.secim_isini_calistir(job, model_yukle=lambda p: SimpleNamespace(names={0: "insan"}))
    assert r["durum"] == "tamam", r
    assert say["sahi"] == sahi_sayisi
    assert say["normal"] == (12 if tarama == "hizli" else 0)
    assert len(list((Path(job["cikti"]) / "sahne/labels").glob("*.txt"))) == 3


def test_egitim_metadata_hazir_varsayilani_kanit_degil(tmp_path):
    assert model_egitim_bilgisi({"kaynak": "hazir", "tam_kare": False, "imgsz": 640}, tmp_path) == {}
    d = tmp_path / "turlar/tur_001"
    d.mkdir(parents=True)
    (d / "is.json").write_text(json.dumps({"epochs": 10, "ayarlar": {"parca": 640}}))
    b = model_egitim_bilgisi({"kaynak": "tur", "kimlik": "1"}, tmp_path)
    assert b["egitim_genislik"] == b["imgsz"] == 640


@pytest.mark.parametrize("yontem", ["tipik", "kapsama", "ppal"])
def test_yeni_yontemler_video_akisi(job, yama, yontem):
    agirlik = Path(job["cikti"]) / "best.pt"
    agirlik.write_bytes(b"stub")
    job.update(model={"yol": str(agirlik)}, yontem=yontem, mevcut=[0], yasak=[10], test_pay=0)
    job["ayar"].update(min_aralik=1, hamming_esik=0, pay=0)
    yama("normal_tahmin", lambda *a, **kw: [dict(x1=10, y1=10, x2=30, y2=30, cls=0, score=.5)])
    class Hook:
        def __init__(self, _):
            self.i = 0
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def sifirla(self):
            self.i += 1
        def al(self):
            return np.array([self.i, 1], np.float32)
    yama("YoloVektorHook", Hook)
    r = W.secim_isini_calistir(job, model_yukle=lambda _: SimpleNamespace(names={0: "insan"}))
    assert r["durum"] == "tamam", r
    assert len(r["secilen"]) == 3
    assert set(r["secilen"]).isdisjoint({0, 10})


import importlib.util

@pytest.mark.skipif(importlib.util.find_spec("transformers") is None, reason="transformers kurulu değil")
def test_dinov2_gercek_vektor_boyutu():
    import numpy as np
    from backend.servisler.video.kare_vektor import GoruntuVektoru
    kareler = [np.zeros((64, 64, 3), dtype=np.uint8) for _ in range(5)]
    model = GoruntuVektoru("dinov2", "cpu")
    v = model(kareler)
    assert v.shape == (5, 384)
    assert v.dtype == np.float32
