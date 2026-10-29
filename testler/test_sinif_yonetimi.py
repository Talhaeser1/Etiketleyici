"""Sınıf yönetimi testleri (ekle / yeniden adlandır / kullanılmayanı sil / kullanılanı silmeye çalış).

Çalıştırma:
    python -m pytest testler/test_sinif_yonetimi.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as A  # noqa: E402
from backend.api.egitim_pipeline import gpu_mesgul  # noqa: E402
from backend.depolama.calisma import calisma  # noqa: E402
from backend.servisler.veri.veri_seti import veri_seti_yukle  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.utils import ortak as O  # noqa: E402


@pytest.fixture()
def veri(tmp_path):
    """3 sınıflı geçici veri seti: 0 ve 1 etiketlerde kullanılıyor, 2 kullanılmıyor."""
    d = tmp_path / "veri"
    d.mkdir()
    (d / "classes.txt").write_text("insan\ntasit\nhayvan\n", encoding="utf-8")
    (d / "a.jpg").write_bytes(b"x")
    (d / "b.jpg").write_bytes(b"x")
    (d / "a.txt").write_text("0 0.5 0.5 0.2 0.2\n1 0.3 0.3 0.1 0.1\n", encoding="utf-8")
    (d / "b.txt").write_text("1 0.5 0.5 0.2 0.2\n1 0.7 0.7 0.1 0.1\n", encoding="utf-8")
    eski = dict(st.CFG)
    veri_seti_yukle(str(d), str(d), mesgul=gpu_mesgul)
    try:
        yield d, A.app.test_client()
    finally:
        st.CFG.clear()
        st.CFG.update(eski)


def _adlar(r):
    return [c["ad"] for c in r.get_json()["siniflar"]]


def _etiketler(d):
    return {p.name: p.read_text(encoding="utf-8") for p in d.glob("*.txt") if p.name != "classes.txt"}


def test_listede_id_ad_renk_kisayol_ve_kullanim(veri):
    d, c = veri
    s = c.get("/api/siniflar").get_json()["siniflar"]
    assert [x["id"] for x in s] == [0, 1, 2]
    assert [x["kisayol"] for x in s] == ["1", "2", "3"]
    assert (s[0]["dosya"], s[0]["kutu"]) == (1, 1)
    assert (s[1]["dosya"], s[1]["kutu"]) == (2, 3)
    assert (s[2]["dosya"], s[2]["kutu"]) == (0, 0)


def test_sinif_ekle_otomatik_id_ve_yedek(veri):
    d, c = veri
    onceki = _etiketler(d)
    r = c.post("/api/siniflar/ekle", json={"ad": "  bisiklet "})
    assert r.status_code == 200
    assert _adlar(r) == ["insan", "tasit", "hayvan", "bisiklet"]
    assert r.get_json()["siniflar"][3]["id"] == 3
    assert (d / "classes.txt").read_text(encoding="utf-8") == "insan\ntasit\nhayvan\nbisiklet\n"
    assert _etiketler(d) == onceki                                    # etiketlere dokunulmadı
    yedekler = list(calisma("yedek").glob("classes_*.txt"))
    assert len(yedekler) == 1 and yedekler[0].read_text(encoding="utf-8") == "insan\ntasit\nhayvan\n"


def test_ekle_bos_ve_tekrar_eden_ad_reddedilir(veri):
    d, c = veri
    assert c.post("/api/siniflar/ekle", json={"ad": "   "}).status_code == 400
    assert c.post("/api/siniflar/ekle", json={"ad": "TASIT"}).status_code == 400
    assert (d / "classes.txt").read_text(encoding="utf-8") == "insan\ntasit\nhayvan\n"


def test_yeniden_adlandir_numaralar_ve_etiketler_degismez(veri):
    d, c = veri
    onceki = _etiketler(d)
    r = c.post("/api/siniflar/yeniden_adlandir", json={"id": 1, "ad": "araba"})
    assert r.status_code == 200
    assert _adlar(r) == ["insan", "araba", "hayvan"]
    assert _etiketler(d) == onceki
    assert (calisma("yedek")).exists()
    # çakışan ad ve geçersiz numara
    assert c.post("/api/siniflar/yeniden_adlandir", json={"id": 1, "ad": "insan"}).status_code == 400
    assert c.post("/api/siniflar/yeniden_adlandir", json={"id": 9, "ad": "x"}).status_code == 400
    # kendi adını (büyük/küçük harf farkıyla) yeniden vermek çakışma sayılmaz
    assert c.post("/api/siniflar/yeniden_adlandir", json={"id": 1, "ad": "ARABA"}).status_code == 200


def test_kullanilmayan_son_sinif_silinir(veri):
    d, c = veri
    onceki = _etiketler(d)
    r = c.post("/api/siniflar/sil", json={"id": 2})
    assert r.status_code == 200
    assert _adlar(r) == ["insan", "tasit"]
    assert (d / "classes.txt").read_text(encoding="utf-8") == "insan\ntasit\n"
    assert _etiketler(d) == onceki
    assert len(list(calisma("yedek").glob("classes_*.txt"))) == 1


def test_kullanilan_sinif_silinemez_ve_sayi_gosterilir(veri):
    d, c = veri
    r = c.post("/api/siniflar/sil", json={"id": 1})
    assert r.status_code == 409
    j = r.get_json()
    assert (j["dosya"], j["kutu"]) == (2, 3)
    assert "2 etiket dosyasında 3 kutuda" in j["error"]
    assert (d / "classes.txt").read_text(encoding="utf-8") == "insan\ntasit\nhayvan\n"   # değişmedi
    assert not calisma("yedek").exists()                                                  # tehlikeli işlem yapılmadı


def test_ortadaki_kullanilmayan_sinif_numara_kaymasin_diye_silinmez(veri):
    d, c = veri
    for dosya in ("a.txt", "b.txt"):                         # 1 numaralı sınıfı da kullanılmaz yap
        p = d / dosya
        p.write_text("".join(l + "\n" for l in p.read_text(encoding="utf-8").splitlines() if not l.startswith("1 ")),
                     encoding="utf-8")
    r = c.post("/api/siniflar/sil", json={"id": 1})
    assert r.status_code == 409 and "kaydır" in r.get_json()["error"]
    assert (d / "classes.txt").read_text(encoding="utf-8") == "insan\ntasit\nhayvan\n"


def test_renk_kaydedilir_ve_info_ile_gelir(veri):
    d, c = veri
    r = c.post("/api/siniflar/renk", json={"id": 0, "renk": "#112233"})
    assert r.status_code == 200 and r.get_json()["siniflar"][0]["renk"] == "#112233"
    assert c.get("/api/info").get_json()["renkler"] == {"0": "#112233"}
    assert c.post("/api/siniflar/renk", json={"id": 0, "renk": "kirmizi"}).status_code == 400
    assert c.post("/api/siniflar/renk", json={"id": 0, "renk": ""}).get_json()["siniflar"][0]["renk"] is None


def test_sinif_kullanimi_bozuk_satirlari_da_sayar(tmp_path):
    (tmp_path / "x.txt").write_text("2 0.5 0.5\n\nabc\n2 0.1 0.1 0.1 0.1\n", encoding="utf-8")
    assert O.sinif_kullanimi(tmp_path) == {2: [1, 2]}
