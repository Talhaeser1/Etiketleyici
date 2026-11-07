"""Eğitim kancaları: gerçek eğitime girmeden argüman ve vektör sözleşmesi."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from backend.isciler.egitim import Isci
from backend.utils import ortak as O


@pytest.mark.parametrize("ek,etki_acik,beklenen", [({}, False, {}),
    ({"seed": 17, "save_period": 2}, False, {"save_period": 2}),
    ({}, True, {"save_period": 5})])
def test_egitim_seed_save_period(tmp_path, monkeypatch, ek, etki_acik, beklenen):
    (tmp_path / "weights").mkdir()
    (tmp_path / "weights/best.pt").touch()
    cagri = {}
    class Model:
        def __init__(self, _):
            self.trainer = SimpleNamespace(save_dir=tmp_path, epoch=0)
        def add_callback(self, *a):
            pass
        def train(self, **kw):
            cagri.update(kw)
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=Model))
    w = Isci.__new__(Isci)
    w.job = {"epochs": 25 if etki_acik else 1, "baslangic_agirlik": "sahte", **ek}
    w.ayar = {"batch": 1, "workers": 0, "patience": 0, "dikey_cevirme": .5,
              "etki_tahmini": etki_acik}
    w.cihaz, w.cikti, w.P, w.bilgi = "cpu", tmp_path, 640, {}
    w.egit(tmp_path / "veri.yaml")
    assert cagri["seed"] == ek.get("seed", 42)
    assert {k: cagri[k] for k in ("save_period",) if k in cagri} == beklenen


def test_vektor_npz_sozlesmesi(tmp_path, yama):
    from backend.servisler.video import kare_vektor
    (tmp_path / "tahmin").mkdir()
    model = tmp_path / "model.pt"
    model.write_bytes(b"agirlik")
    class Hook:
        def __init__(self, _):
            self.katman = "sppf"
        def __enter__(self):
            return self
        def __exit__(self, *a):
            pass
        def sifirla(self):
            pass
        def al(self):
            return np.array([.6, .8], np.float32)
    yama("YoloVektorHook", Hook)
    yama("goruntu_oku", lambda p: np.zeros((4, 4, 3), np.uint8), kaynak="backend.utils.ortak")
    w = Isci.__new__(Isci)
    w.job = {"etiketli_havuz": ["a.jpg"], "tahmin": ["b.jpg"], "test": ["c.jpg"]}
    w.images, w.cikti = tmp_path, tmp_path
    w.tam_tahmin = lambda *a, **k: None
    w.durum = lambda *a, **k: None
    w.vektor_kaydet(None, model)
    with np.load(tmp_path / "tahmin/vektorler.npz", allow_pickle=False) as z:
        assert z["adlar"].tolist() == ["a.jpg", "b.jpg", "c.jpg"]
        assert np.allclose(np.linalg.norm(z["vektorler"], axis=1), 1)
        assert len(str(z["model_sha256"])) == 64
