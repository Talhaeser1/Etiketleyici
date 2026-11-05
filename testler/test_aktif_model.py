"""Paket 1 — tek aktif model: kayıt, /api/model/aktif uçları ve eski model alanlarına köprüler.

Her test geçici bir çalışma klasörüyle çalışır; proje kökündeki weights/ ve ayarlar.json'a dokunulmaz
(aktif.py'nin kendi AGIRLIK_KLASORU / BASE adları geçici klasörlere yönlendirilir).
"""
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.servisler.model import aktif as AKTIF  # noqa: E402


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    """(test istemcisi, geçici kök). Hazır ağırlıklar: <tmp>/weights, çalışma klasörü: <tmp>/calisma."""
    agirlik = tmp_path / "weights"
    agirlik.mkdir()
    (agirlik / "yolo11n.pt").write_bytes(b"sahte agirlik")
    (agirlik / "yolo11m.pt").write_bytes(b"sahte agirlik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "calisma"))
    monkeypatch.setattr(st, "DURUM", {})
    # Görüntü/etiket listesi önbellekleri (3 sn / 2 sn): bu testin boş klasörü sonraki testlere sızmasın
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(AKTIF, "AGIRLIK_KLASORU", agirlik)
    monkeypatch.setattr(AKTIF, "BASE", tmp_path / "bos")
    return A.app.test_client(), tmp_path


def _kutuphane_modeli(tmp_path, kimlik="a1b2c3d4e5f60718", adlar=("insan", "tasit"), map50=0.9):
    """Model kütüphanesine elle bir kayıt koyar (MK.ekle ayrı süreçte sınıf adı okuduğu için kullanılmaz)."""
    d = tmp_path / "calisma" / "modeller" / kimlik
    d.mkdir(parents=True)
    (d / "best.pt").write_bytes(b"sahte agirlik")
    (d / "meta.json").write_text(json.dumps({
        "kimlik": kimlik, "ad": "masaustu_best", "eklenme": "2026-10-30 12:00", "imgsz": 1280, "genislik": 1920,
        "sinif_adlari": list(adlar), "egitim": {"en_iyi": {"mAP50": map50, "mAP50_95": 0.7}},
    }), encoding="utf-8")
    return d / "best.pt"


def test_secim_yokken_ayarlardaki_hazir_agirlik_aktiftir(ortam):
    c, tmp = ortam
    r = c.get("/api/model/aktif")
    assert r.status_code == 200
    j = r.get_json()
    assert j["aktif"]["anahtar"] == "hazir:yolo11n.pt" and j["aktif"]["varsayilan"] is True
    assert {m["anahtar"] for m in j["modeller"]} == {"hazir:yolo11n.pt", "hazir:yolo11m.pt"}
    assert j["uyari"] is None


def test_hazir_model_secilince_ayarlar_modeli_de_degisir(ortam):
    c, tmp = ortam
    r = c.post("/api/model/aktif", json={"anahtar": "hazir:yolo11m.pt"})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["aktif"]["kimlik"] == "yolo11m.pt"
    kayit = json.loads((tmp / "calisma" / "aktif_model.json").read_text(encoding="utf-8"))
    assert kayit["kaynak"] == "hazir" and kayit["kimlik"] == "yolo11m.pt"
    # köprü: aktif öğrenme turu başlangıç ağırlığını ayarlar.model'den okuyor
    assert json.loads((tmp / "calisma" / "ayarlar.json").read_text(encoding="utf-8"))["model"] == "yolo11m.pt"
    assert c.get("/api/model/aktif").get_json()["aktif"]["varsayilan"] is False


def test_kutuphane_modeli_secilir_ve_ayarlara_dokunulmaz(ortam):
    c, tmp = ortam
    agirlik = _kutuphane_modeli(tmp)
    r = c.post("/api/model/aktif", json={"kaynak": "kutuphane", "kimlik": "a1b2c3d4e5f60718"})
    assert r.status_code == 200, r.get_json()
    j = r.get_json()["aktif"]
    assert j["yol"] == str(agirlik) and j["map50"] == 0.9 and j["imgsz"] == 1280
    assert not (tmp / "calisma" / "ayarlar.json").exists()   # hazır ağırlık köprüsü yalnızca "hazir" içindir


def test_olmayan_model_secilemez(ortam):
    c, _ = ortam
    r = c.post("/api/model/aktif", json={"anahtar": "kutuphane:yok"})
    assert r.status_code == 400 and "bulunamadı" in r.get_json()["error"]
    assert c.post("/api/model/aktif", json={"anahtar": "uydurma:1"}).status_code == 400


def test_dosyasi_silinen_aktif_model_uyari_verir(ortam):
    c, tmp = ortam
    agirlik = _kutuphane_modeli(tmp)
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:a1b2c3d4e5f60718"}).status_code == 200
    agirlik.unlink()   # model dosyası elle silindi
    j = c.get("/api/model/aktif").get_json()
    assert j["aktif"] is None and "artık diskte yok" in j["uyari"]
    assert all(m["kaynak"] == "hazir" for m in j["modeller"])   # silinen model listede de yok


def test_modeller_ucu_birlesik_listeyi_de_dondurur(ortam):
    c, tmp = ortam
    _kutuphane_modeli(tmp)
    j = c.get("/api/modeller").get_json()
    assert {m["anahtar"] for m in j["modeller"]} == {"kutuphane:a1b2c3d4e5f60718", "hazir:yolo11n.pt", "hazir:yolo11m.pt"}
    assert j["aktif"]["anahtar"] == "hazir:yolo11n.pt"   # henüz seçim yok: varsayılan
    assert len(j["kutuphane"]) == 1   # eski alanlar duruyor


def test_secili_dis_model_egitim_baslangici_olur(ortam, yama):
    c, tmp = ortam
    agirlik = _kutuphane_modeli(tmp)
    yama("egitim_kayitlari", lambda *a: [])
    ayar = {"model": "yolo11n.pt", "parca": 640}
    from backend.servisler.egitim.tur import egitim_baslangici

    assert not egitim_baslangici(ayar, ["insan", "tasit"])["egitilmis"]   # seçim yokken eski davranış
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:a1b2c3d4e5f60718"}).status_code == 200
    b = egitim_baslangici(ayar, ["insan", "tasit"])
    assert b["egitilmis"] and b["agirlik"] == str(agirlik) and b["imgsz"] == 1280 and b["genislik"] == 1920


def test_sinif_sirasi_tutmayan_dis_model_uyariyla_kullanilir(ortam, yama):
    """v5.12: sınıf sırası tutmasa da kullanıcının açık seçimi kazanır, uyarı ile.

    Eskiden model sessizce yok sayılıp başka bir ağırlık aranıyordu; kullanıcı "seçtiğim model her yerde
    geçerli olsun" dediği için artık seçim uygulanır ve riski `sinif_uyari` anlatır.
    Ayrıntılı senaryolar: testler/test_v512_tek_model.py.
    """
    c, tmp = ortam
    _kutuphane_modeli(tmp, adlar=("tasit", "insan"))
    yama("egitim_kayitlari", lambda *a: [])
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:a1b2c3d4e5f60718"}).status_code == 200
    from backend.servisler.egitim.tur import egitim_baslangici

    b = egitim_baslangici({"model": "yolo11n.pt", "parca": 640}, ["insan", "tasit"])
    assert b["egitilmis"] is True and b["sinif_uyari"]


# ---- Videoyu etiketle: model isteğin gövdesinden değil, aktif model kaydından gelir (Paket 1)

def _video(yol):
    import cv2
    import numpy as np

    y = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 120))
    for i in range(12):
        y.write(np.full((120, 160, 3), i * 20, np.uint8))
    y.release()


@pytest.fixture
def video_ortami(ortam, monkeypatch):
    """(istemci, geçici kök, video kimliği): işçi süreci başlatılmaz, yazılan is.json incelenir."""
    c, tmp = ortam
    monkeypatch.setattr(st, "VE", dict(st.VE))   # testin kendi kopyası: gerçek iş durumu bozulmasın
    monkeypatch.setattr(st, "VIDEO", dict(st.VIDEO))
    video = tmp / "kisa.mp4"
    _video(video)
    r = c.post("/api/video/yol", json={"yol": str(video)})
    assert r.status_code == 200, r.get_json()
    return c, tmp, r.get_json()["meta"]["id"]


def test_video_etiket_aktif_modelle_baslar(video_ortami, monkeypatch):
    c, tmp, vid = video_ortami
    agirlik = _kutuphane_modeli(tmp)
    assert c.post("/api/model/aktif", json={"anahtar": "kutuphane:a1b2c3d4e5f60718"}).status_code == 200

    class SahteProc:
        pid = 1

        def poll(self):
            return None

    monkeypatch.setattr("subprocess.Popen", lambda *a, **k: SahteProc())
    r = c.post("/api/video_etiket/baslat", json={"vid": vid})   # gövdede model yok
    assert r.status_code == 200, r.get_json()
    is_json = json.loads((tmp / "calisma" / "video_etiket" / "isler" / r.get_json()["id"] / "is.json").read_text(encoding="utf-8"))
    assert is_json["agirlik"] == str(agirlik) and is_json["mod"] == "video"


def test_model_yokken_videoyu_etiketle_anlasilir_hata_verir(video_ortami, monkeypatch, tmp_path):
    c, tmp, vid = video_ortami
    bos = tmp_path / "bos_weights"
    bos.mkdir()
    monkeypatch.setattr(AKTIF, "AGIRLIK_KLASORU", bos)
    r = c.post("/api/video_etiket/baslat", json={"vid": vid})
    assert r.status_code == 400 and "Aktif model yok" in r.get_json()["error"]
