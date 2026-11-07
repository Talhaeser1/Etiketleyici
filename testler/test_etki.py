"""TracInCP aritmetiği, son katman seçimi ve kapalı tur sözleşmesi."""
import numpy as np
import torch

from backend.servisler.aktif_ogrenme.etki import (checkpointler, checkpoint_ogrenme_oranlari,
                                                    onbellek_anahtari, son_katman_parametreleri,
                                                    spearman_uyumu, tracin_skor)


def test_tracin_el_hesabi_ve_isaret():
    g = np.array([[[1, 0], [-1, 0]], [[0, 2], [0, -2]]], dtype=np.float32)
    q = np.array([[2, 0], [0, 3]], dtype=np.float32)
    skor, katki = tracin_skor(q, g, [0.5, 0.25])
    np.testing.assert_allclose(skor, [2.5, -2.5])
    np.testing.assert_allclose(katki[:, 0], [1, 1.5])
    assert skor[0] > 0 > skor[1]


def test_son_conv_secimi():
    class Ag(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model = torch.nn.ModuleList([torch.nn.Conv2d(2, 2, 3), Baslik()])

    class Baslik(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.cv2 = torch.nn.ModuleList([torch.nn.Sequential(torch.nn.Conv2d(2, 2, 3), torch.nn.Conv2d(2, 4, 1))])
            self.cv3 = torch.nn.ModuleList([torch.nn.Sequential(torch.nn.Conv2d(2, 2, 3), torch.nn.Conv2d(2, 1, 1))])

    a = Ag()
    sec = son_katman_parametreleri(a)
    assert len(sec) == 4
    assert all(p is not a.model[0].weight for p in sec)
    assert spearman_uyumu([[1, 2, 3], [3, 2, 1]]) < 0.5


def test_onbellek_etiket_ve_checkpoint(tmp_path):
    cp, lab = tmp_path / "epoch1.pt", tmp_path / "kare.txt"
    cp.write_bytes(b"a")
    lab.write_text("0 0.5 0.5 0.2 0.2")
    ilk = onbellek_anahtari([cp], [lab])
    lab.write_text("0 0.4 0.5 0.2 0.2")
    ikinci = onbellek_anahtari([cp], [lab])
    cp.write_bytes(b"b")
    ucuncu = onbellek_anahtari([cp], [lab])
    assert ilk != ikinci != ucuncu


def test_son_egitim_checkpoint_ve_lr_eslesmesi(tmp_path):
    for ad, epochlar in (("egitim0", [4, 8]), ("egitim1", [0, 4, 8])):
        dizin = tmp_path / ad / "weights"
        dizin.mkdir(parents=True)
        for ep in epochlar:
            (dizin / f"epoch{ep}.pt").write_bytes(b"x")
    sec = checkpointler(tmp_path, 10)
    assert [p.parent.parent.name for p in sec] == ["egitim1", "egitim1"]
    assert [p.stem for p in sec] == ["epoch4", "epoch8"]
    assert checkpoint_ogrenme_oranlari(sec, {"5": [0.01, 0.03], "9": [0.005]}) == [0.02, 0.005]


def test_kapali_ayar_egitim_kancasi():
    from backend.servisler.ayarlar import AYAR_TANIM
    assert AYAR_TANIM["etki_tahmini"] == ("bool", False)


def test_isci_ayri_surec_import_kurali():
    import backend.isciler.etki as isci
    kaynak = open(isci.__file__, encoding="utf-8").read()
    assert "backend.cekirdek.durum" not in kaynak
    assert "backend.api" not in kaynak
    assert "from flask" not in kaynak


def test_kapali_tur_api_202(tmp_path, monkeypatch):
    import json
    import app as A
    from backend.cekirdek import durum as st
    from backend.api import aktif_ogrenme as api

    (tmp_path / "is.json").write_text(json.dumps({"ayarlar": {"etki_tahmini": False}}), encoding="utf-8")
    monkeypatch.setattr(st, "DURUM", {"tahmin": {"tur": 1}})
    monkeypatch.setattr(api, "_tur_dizini", lambda tur: tmp_path)
    cevap = A.app.test_client().get("/api/oneri_etki/kare.png")
    assert cevap.status_code == 202
    assert cevap.json["mesaj"] == "Bu tur için checkpoint kaydı yok"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["is.json"]


def test_api_hazirlik_ve_hazir_sonuc(tmp_path, monkeypatch):
    import json
    import app as A
    from backend.cekirdek import durum as st
    from backend.api import aktif_ogrenme as api

    agirlik = tmp_path / "egitim0" / "weights"
    agirlik.mkdir(parents=True)
    for ep in (3, 5):
        (agirlik / f"epoch{ep}.pt").write_bytes(str(ep).encode())
    (tmp_path / "is.json").write_text(json.dumps({"ayarlar": {"etki_tahmini": True},
        "epochs": 10, "tahmin": ["kare.png"], "egitim": [], "labels": str(tmp_path)}), encoding="utf-8")
    monkeypatch.setattr(st, "DURUM", {"tahmin": {"tur": 1}})
    monkeypatch.setattr(api, "_tur_dizini", lambda tur: tmp_path)
    monkeypatch.setattr(api, "gpu_mesgul", lambda: None)
    baslatilan = []
    monkeypatch.setattr(api.subprocess, "Popen", lambda *a, **k: baslatilan.append(a))
    istemci = A.app.test_client()
    cevap = istemci.get("/api/oneri_etki/kare.png")
    assert cevap.status_code == 202 and cevap.json["durum"] == "basladi"
    assert len(baslatilan) == 1
    etki_dir = tmp_path / "etki"
    sonuc = {"anahtar": onbellek_anahtari(list(agirlik.glob("epoch*.pt")), []), "durum": "hazir"}
    (etki_dir / next(etki_dir.glob("*.is.json")).name.replace(".is.json", ".json")).write_text(
        json.dumps(sonuc), encoding="utf-8")
    cevap = istemci.get("/api/oneri_etki/kare.png")
    assert cevap.status_code == 200 and cevap.json == sonuc
    assert len(baslatilan) == 1
