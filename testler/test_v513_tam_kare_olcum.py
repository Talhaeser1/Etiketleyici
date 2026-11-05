"""v5.13: seçili tam kare modelin "Eğitmeden etiket öner"de parçalı ölçülmesi (kök neden) ve ölçüm turlarının
"tamamlanan eğitim" sayılması.

Hata: egitim_baslangici() tam_kare'yi ön küçültme genişliğinden çıkarıyordu (tam_kare = genislik > 0).
Eğitim Pipeline'ın best.pt'si 4K resmin tamamıyla, ön küçültmesiz (genislik 0) eğitilir; bu yüzden parçalı
(640 px parçalar) ölçülüyor ve etiket öneriyordu. Nesneler eğitimdekinden ~6 kat büyük göründüğü için çim
insan sanıldı, gerçek insanlar kaçtı: aynı model mAP50 0,95 yerine 0,51 ölçüldü.
"""
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.servisler.egitim import egitim_gecmisi as EG  # noqa: E402
from backend.servisler.model import aktif as AKTIF  # noqa: E402


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    agirlik = tmp_path / "weights"
    agirlik.mkdir()
    (agirlik / "yolo11m.pt").write_bytes(b"sahte agirlik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(AKTIF, "AGIRLIK_KLASORU", agirlik)
    monkeypatch.setattr(AKTIF, "BASE", tmp_path / "bos")
    return A.app.test_client(), tmp_path


def _pipeline_modeli(tmp_path, kimlik="b1b2c3d4e5f60718", meta_ek=None):
    """Eğitim Pipeline'dan eklenmiş tipik kayıt: imgsz 640, ön küçültme yok."""
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(b"sahte agirlik")
    (d / "meta.json").write_text(json.dumps({
        "kimlik": kimlik, "ad": "yolo11m_1793171688/best.pt", "imgsz": 640, "genislik": 0,
        "sinif_adlari": ["insan", "tasit"], **(meta_ek or {})}), encoding="utf-8")
    return d / "best.pt"


def _baslangic():
    from backend.servisler.egitim.tur import egitim_baslangici
    return egitim_baslangici({"model": "yolo11n.pt", "parca": 640}, ["insan", "tasit"])


def test_onkucultmesiz_kutuphane_modeli_tam_kare_olculur(ortam, yama):
    c, tmp = ortam
    agirlik = _pipeline_modeli(tmp)
    yama("egitim_kayitlari", lambda *a: [])
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:b1b2c3d4e5f60718"}).status_code == 200
    b = _baslangic()
    assert b["agirlik"] == str(agirlik)
    assert b["tam_kare"] is True and b["imgsz"] == 640 and b["genislik"] == 0
    assert b["ad"] == "yolo11m_1793171688/best.pt"


def test_parcali_isaretli_kutuphane_modeli_parcali_kalir(ortam, yama):
    c, tmp = ortam
    _pipeline_modeli(tmp, meta_ek={"tam_kare": False})
    yama("egitim_kayitlari", lambda *a: [])
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:b1b2c3d4e5f60718"}).status_code == 200
    assert _baslangic()["tam_kare"] is False


def test_olcum_turu_tamamlanan_egitim_sayilmaz():
    egitim = {"durum": "tamam", "olcum": False, "id": "pipeline_1"}
    olcum = {"durum": "tamam", "olcum": True, "id": "tur_003"}
    o = EG.ozet([egitim, olcum])
    assert o["toplam"] == 2 and o["tamamlanan"] == 1 and o["son"]["id"] == "pipeline_1"


def test_eski_parcali_olcum_turu_gecersiz_isaretlenir(tmp_path, monkeypatch):
    """Göç: kütüphanedeki tam kare modelin kopyasıyla PARÇALI ölçülmüş tur 'gecersiz' olur; ötekiler kalır."""
    from backend.servisler.egitim.tur import gecersiz_olcumleri_isaretle
    from backend.servisler.model import model_kutuphane as MK

    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    model = tmp_path / "kaynak.pt"
    model.write_bytes(b"pipeline tam kare agirligi")
    kimlik = MK._ozet_sha(model)
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(model.read_bytes())
    (d / "meta.json").write_text(json.dumps({"kimlik": kimlik, "ad": "yolo11m/best.pt", "imgsz": 640, "genislik": 0}),
                                 encoding="utf-8")
    for tur, icerik in ((2, model.read_bytes()), (3, model.read_bytes()), (4, b"parcali tur modeli")):
        w = tmp_path / "calisma" / "turlar" / f"tur_{tur:03d}" / "egitim_dis" / "weights"
        w.mkdir(parents=True)
        (w / "best.pt").write_bytes(icerik)
    monkeypatch.setattr(st, "DURUM", {"turlar": [
        {"tur": 1, "durum": "tamam", "map50": 0.4},                                   # normal eğitim turu
        {"tur": 2, "durum": "tamam", "map50": 0.95, "dis": {"tam_kare": True}},      # doğru ölçülmüş
        {"tur": 3, "durum": "tamam", "map50": 0.51, "dis": {"tam_kare": False}},     # v5.12 hatası
        {"tur": 4, "durum": "tamam", "map50": 0.6, "dis": {"tam_kare": False}},      # gerçekten parçalı model
    ]})
    assert gecersiz_olcumleri_isaretle() == 1
    durumlar = {t["tur"]: t["durum"] for t in st.DURUM["turlar"]}
    assert durumlar == {1: "tamam", 2: "tamam", 3: "gecersiz", 4: "tamam"}
    assert gecersiz_olcumleri_isaretle() == 0   # ikinci çalıştırma bir şey değiştirmez
