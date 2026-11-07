"""Kopya üzerinde sahte eğitimle deney sözleşmesi; gerçek eğitim başlatılmaz."""
import hashlib
from pathlib import Path

import numpy as np
import pytest

from backend.isciler import al_deney as W
from backend.servisler.aktif_ogrenme.deney import is_kur, ozetle, bolumle, ON_AYAR
from backend.utils import ortak as O


@pytest.fixture
def veri(tmp_path):
    d = tmp_path / "kaynak"
    d.mkdir()
    (d / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
    for ad in [f"kare{i:03d}" for i in range(30)] + ["test1_001", "test1_002"]:
        (d / (ad + ".jpg")).write_bytes(b"resim")
        (d / (ad + ".txt")).write_text("0 .5 .5 .1 .1\n")
    return d


def test_ortak_tohum_kopya_sonuc(veri, tmp_path, yama):
    once = {p.name: p.read_bytes() for p in veri.iterdir()}
    job = is_kur(veri, tmp_path / "deney", "kisa", tohum=5, butce=4)
    isler = []

    def sahte(j, kontrol):
        kontrol()
        isler.append(j)
        d = Path(j["cikti"])
        acik = {p.stem for p in Path(j["labels"]).glob("*.txt")}
        assert acik == {Path(ad).stem for ad in j["egitim"]+j["dogrulama"]+j["test"]}
        adlar = j["etiketli_havuz"]+j["tahmin"]+j["test"]
        (d / "tahmin").mkdir()
        O.json_yaz(d / "tahmin/ozet.json", {"kareler": {ad: {"u": .4, "U": i} for i, ad in enumerate(j["tahmin"])}})
        np.savez(d / "tahmin/vektorler.npz", adlar=adlar, vektorler=np.random.default_rng(j["seed"]).normal(size=(len(adlar), 4)))
        return {"agirlik": "sahte.pt", "metrik": {"map50": .7, "map5095": .5}}

    yama("egitim_calistir", sahte)
    sonuc = W.calistir(job)
    assert sonuc["durum"] == "tamam", sonuc
    assert len(isler) == 18 and len(sonuc["satirlar"]) == 15
    for r in range(3):
        ss = [s for s in sonuc["satirlar"] if s["tekrar"] == r]
        assert all(s["tohum"] == ss[0]["tohum"] and s["test"] == job["test"] for s in ss)
        assert all(set(s["secilen"]).isdisjoint(s["tohum"]+s["test"]+job["tampon"]) for s in ss)
    assert sonuc["tekrarlar"][0]["tohum"] != sonuc["tekrarlar"][1]["tohum"]
    assert sonuc["ozet"]["aktif"]["esli_fark"]["yorum"] == "ayırt edilemedi"
    assert len((Path(job["cikti"]) / "sonuc.csv").read_text().splitlines()) == 16
    assert once == {p.name: p.read_bytes() for p in veri.iterdir()}


def test_esli_fark_std():
    ss = [{"kol": k, "tekrar": r, "map50": v, "map5095": v}
          for k, vals in [("rastgele", [.5, .5, .5]), ("aktif", [.4, .6, .7])]
          for r, v in enumerate(vals)]
    assert ozetle(ss)["aktif"]["esli_fark"]["yorum"] == "ayırt edilemedi"


def test_esli_bootstrap_ve_kazanma():
    ss = [{"kol": k, "tekrar": r, "map50": v, "map5095": v}
          for k, vals in [("rastgele", [.5, .5, .5]), ("aktif", [.6, .7, .8])]
          for r, v in enumerate(vals)]
    fark = ozetle(ss)["aktif"]["esli_fark"]
    assert fark["ortalama"] == pytest.approx(.2)
    assert (fark["kazandi"], fark["tekrar"]) == (3, 3)
    assert fark["guven_araligi_95"] == pytest.approx([.1, .3])
    assert fark["yorum"] == "rastgeleden yüksek"
    assert fark["bootstrap"] == "eşli tekrarlar, 10000 örnekleme"


def test_tekil_havuz_ayni_ve_farkli_kare(tmp_path):
    import cv2

    img = np.tile(np.arange(90, dtype=np.uint8), (80, 1))
    adlar = ["a.png", "b.png", "c.png"]
    for ad, kare in zip(adlar, [img, img.copy(), np.fliplr(img)]):
        assert cv2.imwrite(str(tmp_path / ad), kare)
    assert W.tekil_havuz(tmp_path, adlar, lambda: None) == ["a.png", "c.png"]


def test_iki_tur_sahte_egitim(veri, tmp_path, yama):
    job = is_kur(veri, tmp_path / "iki_tur", "duman", tohum=5, butce=4, tur=2)
    isler = []

    def sahte(j, kontrol):
        kontrol()
        isler.append(j)
        d = Path(j["cikti"])
        if j["tahmin"]:
            (d / "tahmin").mkdir()
            O.json_yaz(d / "tahmin/ozet.json", {"kareler": {ad: {"U": i} for i, ad in enumerate(j["tahmin"])}})
            adlar = j["etiketli_havuz"] + j["tahmin"] + j["test"]
            np.savez(d / "tahmin/vektorler.npz", adlar=adlar, vektorler=np.arange(len(adlar) * 4).reshape(-1, 4))
        return {"agirlik": str(d / "best.pt"), "metrik": {"map50": .6, "map5095": len(j["etiketli_havuz"]) / 100}}

    yama("egitim_calistir", sahte)
    sonuc = W.calistir(job)
    assert sonuc["durum"] == "tamam", sonuc
    assert len(isler) == 5
    for kol in ("rastgele", "aktif"):
        satirlar = [s for s in sonuc["satirlar"] if s["kol"] == kol]
        assert [s["tur"] for s in satirlar] == [1, 2]
        assert [s["map5095"] for s in satirlar] == [.09, .13]
        assert set(satirlar[0]["secilen"]).isdisjoint(satirlar[1]["secilen"])
    assert isler[2]["baslangic_agirlik"] == str(Path(isler[1]["cikti"]) / "best.pt")
    assert sonuc["havuz_kare_sayisi"] == {"once": 30, "sonra": 30}


def test_iptal_ve_kaynak_icinde_cikti_yasak(veri, tmp_path):
    with pytest.raises(ValueError):
        is_kur(veri, veri / "deney", tohum=5, butce=4)
    j = is_kur(veri, tmp_path / "iptal", tohum=5, butce=4)
    (Path(j["cikti"]) / "iptal.bayrak").touch()
    assert W.calistir(j)["durum"] == "iptal"


def test_zaman_tamponu():
    ad = [f"f{i:03d}" for i in range(100)]
    havuz, test, tampon = bolumle(ad, 10)
    assert (len(havuz), len(test), len(tampon)) == (75, 15, 10)
    assert set(havuz).isdisjoint(test+tampon)


def test_tam_on_ayar_yeni_kollari_icerir():
    assert ON_AYAR["kisa"]["kollar"] == ["rastgele", "aktif", "tipik", "kapsama", "ppal"]
    assert ON_AYAR["tam"]["kollar"][-4:-1] == ["dks", "ots", "oss"]
    assert "tipik_dino" in ON_AYAR["tam"]["kollar"]


@pytest.mark.parametrize("eksik", [True, False])
def test_tipik_dino_eksik_paket_ve_sahte_vektor(veri, tmp_path, yama, monkeypatch, eksik):
    job = is_kur(veri, tmp_path / "deney", "duman", tohum=5, butce=4,
                 kollar=["rastgele", "tipik_dino"])
    import builtins
    asil_import = builtins.__import__

    def import_et(ad, *args, **kwargs):
        if eksik and ad == "transformers":
            raise ImportError("transformers yok")
        return asil_import(ad, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_et)
    cagri = []

    def sahte(j, kontrol):
        kontrol()
        cagri.append(j)
        d = Path(j["cikti"])
        (d / "tahmin").mkdir()
        adlar = j["etiketli_havuz"] + j["tahmin"] + j["test"]
        O.json_yaz(d / "tahmin/ozet.json", {"kareler": {ad: {"u": .4, "U": i} for i, ad in enumerate(j["tahmin"])}})
        np.savez(d / "tahmin/vektorler.npz", adlar=adlar,
                 vektorler=np.ones((len(adlar), 4)))
        return {"agirlik": "sahte.pt", "metrik": {"map50": .7, "map5095": .5}}

    yama("egitim_calistir", sahte)
    yama("dino_vektorleri", lambda images, adlar, kontrol: {
        ad: np.array([i, i % 3, 1., 0.]) for i, ad in enumerate(adlar)})
    sonuc = W.calistir(job)
    assert sonuc["durum"] == "tamam", sonuc
    if eksik:
        assert "transformers" in sonuc["atlanan"]["tipik_dino"]
        assert [s["kol"] for s in sonuc["satirlar"]] == ["rastgele"]
    else:
        assert [s["kol"] for s in sonuc["satirlar"]] == ["rastgele", "tipik_dino"]
        assert len(sonuc["satirlar"][1]["secilen"]) == 4


def test_yonetici_ucu_ve_mesguliyet(yama, monkeypatch, tmp_path):
    from backend import create_app
    from backend.api import deney as API
    from backend.api import egitim_pipeline
    from backend.cekirdek import durum as st
    from backend.cekirdek.yetki import ETIKETCI_UCLARI
    assert all(not a.startswith("deney.") for a in ETIKETCI_UCLARI)
    app = create_app()
    yama("gpu_mesgul", lambda: "Eğitim", kaynak="backend.api.egitim_pipeline")
    monkeypatch.setitem(st.CFG, "etiketci", None)
    r = app.test_client().post("/api/deney/baslat", json={"veri": str(tmp_path)})
    assert r.status_code == 409
    class Etiketci:
        def bul(self, _):
            return {"ad": "Test"}
        def gorundu(self, _):
            pass
    monkeypatch.setitem(st.CFG, "etiketci", Etiketci())
    c = app.test_client()
    c.set_cookie("etiketci", "test")
    for yol, metod in [("/api/deney/baslat", "post"), ("/api/deney/durum", "get"),
                        ("/api/deney/12345678/sonuc", "get"), ("/api/deney/12345678/iptal", "post")]:
        assert getattr(c, metod)(yol).status_code == 403
