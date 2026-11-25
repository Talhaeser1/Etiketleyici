"""Kök adı "classes" olan resmin etiket dosyası sınıf listesiyle (classes.txt) çakışır (2026-11-25).

Etiket dosyası kök addan türetilir: classes.png -> classes.txt. Eskiden bu kareyi kaydeden (etiketçi dahil) sınıf
listesini YOLO satırlarıyla eziyordu. Artık böyle bir resim veri setinin karesi sayılmaz: listede görünmez, adıyla
açılamaz, etiketi okunup yazılamaz.
"""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.depolama.goruntuler import goruntu_adlari  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

SINIFLAR = "araba\ninsan\n"
KUTU = {"boxes": [{"cls": 0, "cx": 0.5, "cy": 0.5, "w": 0.3, "h": 0.3}]}
CAKISANLAR = ["classes.png", "Classes.jpg", "CLASSES.bmp"]


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    img, lab, work = (tmp_path / n for n in ("images", "labels", "work"))
    for p in (img, lab, work):
        p.mkdir()
    for ad in CAKISANLAR + ["tek.png", "classes2.png", "my.classes.png"]:
        Image.new("RGB", (40, 30), "red").save(img / ad)
    (lab / "classes.txt").write_text(SINIFLAR, encoding="utf-8")
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": [], "test": []})
    monkeypatch.setattr(st, "ROL", {"test": set(), "tampon": set()})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": [], "yol": None})
    etiket_degisti()
    etiketci = A.app.test_client()
    etiketci.set_cookie("etiketci", depo.ekle("Bora", "dogrudan"))
    return A.app.test_client(), etiketci, img, lab


def _etiket_klasoru(lab):
    return {p.name: p.read_bytes() for p in lab.iterdir() if p.is_file()}


def test_cakisan_resim_listede_yok_digerleri_var(ortam):
    assert goruntu_adlari() == ["classes2.png", "my.classes.png", "tek.png"]


@pytest.mark.parametrize("ad", CAKISANLAR)
@pytest.mark.parametrize("kim", ["yonetici", "etiketci"])
def test_cakisan_kare_kaydedilemez_sinif_listesi_degismez(ortam, ad, kim):
    yonetici, etiketci, _, lab = ortam
    istemci = yonetici if kim == "yonetici" else etiketci
    once = _etiket_klasoru(lab)
    assert istemci.post(f"/api/labels/{ad}", json=KUTU).status_code == 404
    assert istemci.get(f"/api/labels/{ad}").status_code == 404
    assert istemci.get(f"/api/image/{ad}").status_code == 404
    assert _etiket_klasoru(lab) == once
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR


@pytest.mark.parametrize("kim", ["yonetici", "etiketci"])
def test_cakisan_kare_api_listesinde_gorunmez(ortam, kim):
    yonetici, etiketci, _, _ = ortam
    r = (yonetici if kim == "yonetici" else etiketci).get("/api/info")
    assert r.status_code == 200
    metin = r.get_data(as_text=True).lower()
    assert '"classes.' not in metin
    assert "classes2.png" in metin


def test_sonradan_kopyalanan_cakisan_resim_de_acilmaz(ortam):
    """Liste önbelleği tazeyken klasöre dışarıdan kopyalanan classes.webp de adıyla açılamaz."""
    yonetici, _, img, lab = ortam
    goruntu_adlari()
    Image.new("RGB", (40, 30), "red").save(img / "classes.webp")
    assert yonetici.post("/api/labels/classes.webp", json=KUTU).status_code == 404
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR


def test_benzer_adli_olagan_kareler_etkilenmez(ortam):
    yonetici, _, _, lab = ortam
    for ad in ("classes2.png", "my.classes.png", "tek.png"):
        assert yonetici.post(f"/api/labels/{ad}", json=KUTU).status_code == 200, ad
        assert (lab / (Path(ad).stem + ".txt")).exists(), ad
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR


def test_uzun_s_harfli_ad_olagan_karedir(ortam):
    """clasſes.png NTFS'te classes.txt'den ayrı bir etiket dosyasına gider; engellenmez."""
    yonetici, _, img, lab = ortam
    Image.new("RGB", (40, 30), "red").save(img / "clasſes.png")
    assert yonetici.post("/api/labels/clasſes.png", json=KUTU).status_code == 200
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR


@pytest.mark.parametrize("ad", ["sinif_listesi.png", "Sinif_Listesi.jpg"])
@pytest.mark.parametrize("kim", ["yonetici", "etiketci"])
def test_ozel_adli_sinif_dosyasi_da_korunur(ortam, monkeypatch, ad, kim):
    """Sınıf dosyası başka adla verilmiş ve etiket klasöründeyse aynı köklü resim de kare sayılmaz."""
    yonetici, etiketci, img, lab = ortam
    ozel = lab / "sinif_listesi.txt"
    ozel.write_text(SINIFLAR, encoding="utf-8")
    monkeypatch.setitem(st.CFG, "classes", ozel)
    Image.new("RGB", (40, 30), "red").save(img / ad)
    st._ONB["zaman"] = 0.0
    assert ad not in goruntu_adlari()
    istemci = yonetici if kim == "yonetici" else etiketci
    assert istemci.post(f"/api/labels/{ad}", json=KUTU).status_code == 404
    assert ozel.read_text(encoding="utf-8") == SINIFLAR


def test_sinif_dosyasi_baska_klasordeyse_ayni_koklu_resim_olagan_karedir(ortam, monkeypatch, tmp_path):
    yonetici, _, img, lab = ortam
    ozel = tmp_path / "sinif_listesi.txt"
    ozel.write_text(SINIFLAR, encoding="utf-8")
    monkeypatch.setitem(st.CFG, "classes", ozel)
    Image.new("RGB", (40, 30), "red").save(img / "sinif_listesi.png")
    assert yonetici.post("/api/labels/sinif_listesi.png", json=KUTU).status_code == 200
    assert ozel.read_text(encoding="utf-8") == SINIFLAR
    assert (lab / "sinif_listesi.txt").exists()


def test_eski_kayittaki_cakisan_ad_otomatik_kabul_geri_alinirken_sinif_listesini_silmez(ortam):
    yonetici, _, _, lab = ortam
    (lab / "tek.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
    st.DURUM["oto_kabul_kareler"] = ["classes.png", "tek.png"]
    assert yonetici.post("/api/oto_kabul_geri").status_code == 200
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR
    assert not (lab / "tek.txt").exists()


def test_eski_kayittaki_cakisan_ad_video_geri_alinirken_sinif_listesini_tasimaz(ortam):
    yonetici, _, _, lab = ortam
    st.DURUM["video_kareleri"] = ["classes.png"]
    st.DURUM["model_etiket"] = ["classes.png"]
    r = yonetici.post("/api/video_etiket/geri_al")
    assert r.status_code == 200 and r.get_json()["sayi"] >= 1, r.get_data(as_text=True)
    assert (lab / "classes.txt").read_text(encoding="utf-8") == SINIFLAR


def test_cakisan_adli_resim_yuklenmez(ortam):
    import io
    yonetici, _, img, _ = ortam
    (img / "classes.png").rename(img / "eski.png")
    tampon = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(tampon, "PNG")
    veri = {"dosyalar": [(io.BytesIO(tampon.getvalue()), "classes.png"), (io.BytesIO(tampon.getvalue()), "yeni.png")]}
    j = yonetici.post("/api/resim/yukle", data=veri, content_type="multipart/form-data").get_json()
    assert j["eklenen"] == 1 and j["hatali"] == 1 and "classes.png" in j["hatali_adlar"][0]
    assert not (img / "classes.png").exists() and (img / "yeni.png").exists()


def test_ozel_adli_sinif_dosyasi_kisa_adla_da_ezilemez(ortam, monkeypatch):
    """Windows kısa adı (SINIF_~1) sınıf dosyasıyla aynı dosyayı açar; ad farklı olsa da kare sayılmaz."""
    import ctypes
    import os
    yonetici, etiketci, img, lab = ortam
    ozel = lab / "sinif_listesi_uzun_ad.txt"
    ozel.write_text(SINIFLAR, encoding="utf-8")
    if os.name != "nt":
        pytest.skip("kısa ad yalnız Windows'ta var")
    tampon = ctypes.create_unicode_buffer(600)
    ctypes.windll.kernel32.GetShortPathNameW(str(ozel), tampon, 600)
    kisa = Path(tampon.value).stem
    if not kisa or kisa.lower() == ozel.stem.lower():
        pytest.skip("bu diskte kısa ad üretimi kapalı")
    monkeypatch.setitem(st.CFG, "classes", ozel)
    Image.new("RGB", (40, 30), "red").save(img / f"{kisa}.png")
    for istemci in (yonetici, etiketci):
        assert istemci.post(f"/api/labels/{kisa}.png", json=KUTU).status_code == 404
    st.DURUM["oto_kabul_kareler"] = [f"{kisa}.png"]
    assert yonetici.post("/api/oto_kabul_geri").status_code == 200
    assert ozel.read_text(encoding="utf-8") == SINIFLAR
    assert sorted(p.name for p in lab.iterdir()) == ["classes.txt", ozel.name]
