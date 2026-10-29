"""Davet yetkileri, inceleme onayı ve etiketsiz kare akışı."""
from pathlib import Path
import sys

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A
from backend.depolama.etiketler import etiket_degisti
from backend.cekirdek import durum as st
from backend.servisler.ekip import etiketci as E


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    for ad in ("kare.png", "ikinci.png", "test.png"):
        Image.new("RGB", (40, 30), "red").save(img / ad)
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": ["test.png"]})
    monkeypatch.setattr(st, "ROL", {"test": {"test.png"}, "tampon": set()})
    yama("read_classes", lambda: ["nesne"])
    etiket_degisti()
    return A.app.test_client(), depo, lab


def _guest(client, anahtar):
    client.set_cookie("etiketci", anahtar)
    return client


def test_inceleme_onay_ve_dogrudan_kayit(ortam):
    client, depo, lab = ortam
    a = depo.ekle("Ayşe", "inceleme")
    b = depo.ekle("Bora", "dogrudan")
    ayse = _guest(A.app.test_client(), a)
    bora = _guest(A.app.test_client(), b)
    assert [i["name"] for i in ayse.get("/api/info").json["images"]] == ["ikinci.png", "kare.png"]
    kutu = {"boxes": [{"cls": 0, "cx": 0.5, "cy": 0.5, "w": 0.2, "h": 0.2}]}
    assert ayse.post("/api/labels/kare.png", json=kutu).json["inceleme"]
    assert not (lab / "kare.txt").exists()
    assert "kare.png" in depo.veri["inceleme"]
    assert bora.get("/api/labels/kare.png").status_code == 409
    assert ayse.get("/api/labels/kare.png").json["boxes"][0]["cls"] == 0
    assert client.get("/api/etiketci_incele/kare.png").json["kutular"]
    assert ayse.get("/api/etiketci_incele/kare.png").status_code == 403
    assert client.post("/api/etiketci_incele", json={"ad": "kare.png", "karar": "onayla"}).status_code == 200
    assert (lab / "kare.txt").exists() and not depo.veri["inceleme"]
    assert depo.sahip("kare.png") == a
    assert bora.post("/api/labels/ikinci.png", json=kutu).status_code == 200
    assert (lab / "ikinci.txt").exists() and depo.sahip("ikinci.png") == b


def test_reddetme_ve_cakisma_korumasi(ortam):
    client, depo, lab = ortam
    anahtar = depo.ekle("Deniz", "inceleme")
    deniz = _guest(A.app.test_client(), anahtar)
    assert deniz.post("/api/labels/kare.png", json={"boxes": []}).status_code == 200
    (lab / "kare.txt").write_text("elle yazıldı\n")
    sonuc = client.post("/api/etiketci_incele", json={"ad": "kare.png", "karar": "onayla"})
    assert sonuc.status_code == 409 and (lab / "kare.txt").read_text() == "elle yazıldı\n"
    assert client.post("/api/etiketci_incele", json={"ad": "kare.png", "karar": "reddet"}).status_code == 200
    assert not depo.veri["inceleme"] and (lab / "kare.txt").read_text() == "elle yazıldı\n"


def test_model_etiketi_inceleme_sonrasi_onaylanir(ortam):
    client, depo, lab = ortam
    anahtar = depo.ekle("Ece", "inceleme")
    ece = _guest(A.app.test_client(), anahtar)
    (lab / "kare.txt").write_text("0 0.5 0.5 0.1 0.1\n")
    st.DURUM["model_etiket"] = ["kare.png"]
    etiket_degisti()
    kutu = {"boxes": [{"cls": 0, "cx": 0.4, "cy": 0.4, "w": 0.2, "h": 0.2}]}
    assert ece.post("/api/labels/kare.png", json=kutu).status_code == 200
    assert (lab / "kare.txt").read_text() == "0 0.5 0.5 0.1 0.1\n"
    assert client.post("/api/etiketci_incele", json={"ad": "kare.png", "karar": "onayla"}).status_code == 200
    assert (lab / "kare.txt").read_text() == "0 0.400000 0.400000 0.200000 0.200000\n"
    assert "kare.png" not in st.DURUM["model_etiket"]
