"""Seçim uçları ve mevcut projeye alma akışının regresyon testleri."""
import json
import subprocess
import time
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A
from backend.api import kare_secim as API
from backend.cekirdek import durum as st
from backend.servisler.video.etiketle_is import video_etiket_kayit_al
from backend.servisler.aktif_ogrenme.kuyruk import sinif_sayim
from backend.isciler.video_etiket import kare_kaydedici

GERCEK_POPEN = subprocess.Popen


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    for alt in ("images", "labels", "calisma/video_test/video01"):
        (tmp_path / alt).mkdir(parents=True)
    video = tmp_path / "ucus.mp4"
    video.write_bytes(b"video-stub")
    (tmp_path / "calisma/video_test/video01/meta.json").write_text(json.dumps({"yol": str(video), "kare": 100}), encoding="utf-8")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=tmp_path / "images", labels=tmp_path / "labels",
                                         calisma=tmp_path / "calisma", classes=tmp_path / "classes.txt", etiketci=None))
    (tmp_path / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "VE", dict(proc=None, id=None, log=None, baslangic=0, okunan=0, tasinan=0))
    monkeypatch.setattr(st, "IS", {"proc": None})
    monkeypatch.setattr(st, "ANALIZ", {"proc": None})
    monkeypatch.setattr(st, "VIDEO", {"proc": None})
    monkeypatch.setattr(st, "SAHI_IS", dict(st.SAHI_IS, calisiyor=False))
    monkeypatch.setattr(st, "_ETK", {"zaman": 0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(st, "_SINIF", {"surum": -1, "sayim": {}})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0, "adlar": []})
    monkeypatch.setattr(API.AKTIF, "agirlik", lambda: None)
    class Proc:
        returncode = None
        def poll(self):
            return None
    monkeypatch.setattr(API.subprocess, "Popen", lambda *args, **kw: Proc())
    yield A.app.test_client(), tmp_path
    if st.VE.get("log"):
        st.VE["log"].close()


def baslat(c, **kw):
    return c.post("/api/video/video01/kare_secim/baslat", json={"yontem": "bulanik", **kw})


def test_modelsiz_baslatma_ve_iptal_yalniz_kendi_isine(ortam):
    c, tmp = ortam
    r = baslat(c)
    assert r.status_code == 202, r.json
    jid = r.json["id"]
    d = tmp / "calisma/video_etiket/isler" / jid
    job = json.loads((d / "is.json").read_text(encoding="utf-8"))
    assert job["ayar"]["on_genislik"] == 1280
    assert job["test_pay"] == 60 and job["mod"] == "veri_seti"
    assert baslat(c).status_code == 409
    assert c.post(f"/api/video/kare_secim/{jid}/iptal").status_code == 200
    assert (d / "iptal.bayrak").exists()
    assert c.get(f"/api/video/kare_secim/{jid}/durum").json["calisiyor"]
    assert c.post("/api/video/kare_secim/11111111/iptal").status_code == 404


def test_model_paket_ve_ayar_hatalari(ortam, monkeypatch):
    c, _ = ortam
    assert baslat(c, yontem="akilli").status_code == 400
    for ayar in ({"butce": 0}, {"pay": -1}, {"butce": 1.5}, {"sahi": "yanlis"}, {"test_pay": 0}):
        assert baslat(c, ayar=ayar).status_code == 400
    monkeypatch.setattr("backend.servisler.video.kare_secim_is.bagimliliklar",
                        lambda: dict(transformers=False, open_clip=False, sklearn=False, faiss=False))
    r = baslat(c, yontem="cesitli")
    assert r.status_code == 400 and "pip install transformers" in r.json["error"]


def test_egitim_ve_sahi_surerken_baslamaz(ortam):
    c, _ = ortam
    st.IS["proc"] = object()
    assert baslat(c).status_code == 409
    st.IS["proc"] = None
    st.SAHI_IS["calisiyor"] = True
    assert baslat(c).status_code == 409


def test_process_baslatma_hatasi_kilidi_tutmaz(ortam, monkeypatch):
    c, _ = ortam
    def hata(*a, **kw):
        raise OSError("deneme")
    monkeypatch.setattr(API.subprocess, "Popen", hata)
    assert baslat(c).status_code == 500
    assert st.VE["proc"] is None


@pytest.mark.parametrize("model_var", [False, True])
def test_mevcut_kaydedici_ve_aktarim_model_durumunu_korur(ortam, model_var):
    c, tmp = ortam
    jid = baslat(c).json["id"]
    d = tmp / "calisma/video_etiket/isler" / jid
    yaz = kare_kaydedici(d / "sahne", tmp / "images", "ucus", ["insan"], model_var=model_var)
    assert yaz(0, np.zeros((20, 20, 3), np.uint8), [])
    assert video_etiket_kayit_al(d) == 1
    ad = "ucus_f000000.jpg"
    assert (tmp / "images" / ad).exists()
    assert (tmp / "labels/ucus_f000000.txt").exists() == model_var
    assert (ad in st.DURUM.get("model_etiket", [])) == model_var
    assert video_etiket_kayit_al(d) == 0


def test_aktarim_sirasinda_eski_ad_ve_test_yakinligi_tekrar_kontrol(ortam):
    c, tmp = ortam
    jid = baslat(c).json["id"]
    d = tmp / "calisma/video_etiket/isler" / jid
    yaz = kare_kaydedici(d / "sahne", tmp / "images", "ucus", ["insan"], model_var=False)
    for n in (0, 100, 300):
        yaz(n, np.zeros((20, 20, 3), np.uint8), [])
    (tmp / "labels/ucus_000000.txt").write_text("var olan")
    st.DURUM["test"] = ["ucus_000101.jpg"]
    assert video_etiket_kayit_al(d) == 1
    assert (tmp / "images/ucus_f000300.jpg").exists()
    assert (tmp / "labels/ucus_000000.txt").read_text() == "var olan"


def test_sinif_sayimi_ayni_dosya_icerigi_degistiginde_guncel(ortam):
    _, tmp = ortam
    p = tmp / "labels/a.txt"
    p.write_text("0 0.5 0.5 0.2 0.2\n")
    assert sinif_sayim(zorla=True)["0"] == 1
    p.write_text("1 0.5 0.5 0.2 0.2\n")
    assert sinif_sayim(zorla=True) == {"0": 0, "1": 1}


def test_yetkisiz_uzak_istek(ortam):
    c, _ = ortam
    r = c.post("/api/video/video01/kare_secim/baslat", json={"yontem": "bulanik"}, environ_base={"REMOTE_ADDR": "203.0.113.1"})
    assert r.status_code == 403


def test_secim_surerken_sahi_baslamaz(ortam):
    import cv2
    c, tmp = ortam
    cv2.imwrite(str(tmp / "images/k.jpg"), np.zeros((32, 32, 3), np.uint8))
    assert baslat(c).status_code == 202
    r = c.post("/api/sahi_tahmin", json={"model": "m.pt", "goruntu": str(tmp / "images")})
    assert r.status_code == 409 and "kare seçimi" in r.json["error"]


def test_api_gercek_ayri_isciyle_projeye_ekler(ortam, monkeypatch):
    import cv2
    c, tmp = ortam
    video = tmp / "ucus.avi"
    v = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    assert v.isOpened()
    for i in range(8):
        img = np.zeros((240, 320, 3), np.uint8)
        img[:, i * 20:i * 20 + 10] = 255
        v.write(img)
    v.release()
    (tmp / "calisma/video_test/video01/meta.json").write_text(json.dumps({"yol": str(video), "kare": 8}), encoding="utf-8")
    monkeypatch.setattr(API.subprocess, "Popen", GERCEK_POPEN)
    r = baslat(c, ayar={"butce": 3, "pay": 0})
    assert r.status_code == 202
    jid = r.json["id"]
    proc = st.VE["proc"]
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            d = c.get(f"/api/video/kare_secim/{jid}/durum").json
            if not d["calisiyor"]:
                break
            time.sleep(.1)
        assert not d["calisiyor"], d
        assert d["sonuc"]["durum"] == "tamam", d
        assert d["alinan"] == 3
        assert len(list((tmp / "images").glob("*.jpg"))) == 3
        assert not list((tmp / "labels").glob("*.txt"))
        assert st.VE["proc"] is None and st.VE.get("is_turu") is None
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=10)


def test_panel_kare_cikarma_sekmesinde_ve_turkce_metinler():
    # Gece B: bölüm Video sekmesinden Kare Çıkarma sekmesine (panel-kare) taşındı; id'ler ve metinler aynı.
    root = Path(__file__).resolve().parents[1]
    html = (root / "frontend/index.html").read_text(encoding="utf-8")
    kare = html.split('id="panel-kare"')[1].split('id="panel-model"')[0]
    video = html.split('id="panel-video"')[1].split('id="panel-kare"')[0]
    assert kare.count('id="kareSecimPanel"') == 1 and 'id="kareSecimPanel"' not in video
    assert html.count('id="kareSecimPanel"') == 1
    for y in ("cesitli", "bulanik", "tekrar", "esit", "akilli", "celisen", "az_sinif"):
        assert kare.count(f'data-ks-yontem="{y}"') == 1
    assert "★ Önerilen" in kare and "Önerilen: en bulanık %10" in kare


def test_esit_yontemi_baslatilir(ortam):
    c, tmp = ortam
    r = baslat(c, yontem="esit")
    assert r.status_code == 202, r.json
    job = json.loads((tmp / "calisma/video_etiket/isler" / r.json["id"] / "is.json").read_text(encoding="utf-8"))
    assert job["yontem"] == "esit"
