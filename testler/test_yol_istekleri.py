"""Video "Yolu aç" (/api/video/yol) ve Veri kaynağı "Bu klasörleri kullan" (/api/veri_seti/sec) için regresyon testleri.

Yollar boşluk ve Türkçe karakter içerir. Geçici veriyle çalışır; kökteki veri_klasoru.json'a yazılmaz (yol geçici bir
dosyaya yönlendirilir ve gerçek dosyanın değişmediği denetlenir). Ayrıca arayüzdeki api() yardımcılarının bağlantı,
HTTP ve JSON hatalarını ayrı bildirdiği denetlenir (önceden bağlantı hatası tarayıcının çıplak "Failed to fetch"iydi).
"""
import hashlib
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama import veri_klasoru as VK  # noqa: E402


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "CFG", dict(st.CFG, calisma=tmp_path / "çalışma alanı"))
    monkeypatch.setattr(st, "DURUM", {})
    monkeypatch.setattr(st, "ROL", {"test": set(), "tampon": set()})
    # Görüntü ve etiket listesi önbellekleri (3 sn / 2 sn): önceki testin listesi bu testte görünmesin
    monkeypatch.setattr(st, "_ONB", {"zaman": 0.0, "adlar": []})
    monkeypatch.setattr(st, "_ETK", {"zaman": 0.0, "kume": frozenset(), "surum": 0})
    monkeypatch.setattr(VK, "VERI_KLASORU_DOSYASI", tmp_path / "veri_klasoru.json")
    return A.app.test_client(), tmp_path


def test_video_yolu_bosluk_ve_turkce_karakterle_acilir(ortam):
    c, tmp = ortam
    video = tmp / "Örnek Klasör ğüşıöç" / "kısa video.mp4"
    video.parent.mkdir()
    w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 120))
    for i in range(12):
        w.write(np.full((120, 160, 3), i * 20, np.uint8))
    w.release()
    r = c.post("/api/video/yol", json={"yol": str(video)})
    assert r.status_code == 200, r.get_json()
    meta = r.get_json()["meta"]
    assert meta["ad"] == "kısa video.mp4" and meta["W"] == 160 and meta["H"] == 120 and meta["kare"] == 12
    # Kaynak dosya kopyalanmaz, yerinde okunur; aynı yolla ikinci istek de başarılı
    assert c.post("/api/video/yol", json={"yol": str(video)}).status_code == 200


def test_veri_klasoru_bosluk_ve_turkce_karakterle_secilir(ortam):
    c, tmp = ortam
    klasor = tmp / "Geçici Veri Seti şğü"
    klasor.mkdir()
    for i in range(3):
        Image.new("RGB", (32, 24), (40 * i, 90, 30)).save(klasor / f"kare {i}.jpg")
    gercek = KOK / "veri_klasoru.json"
    once = hashlib.sha256(gercek.read_bytes()).hexdigest() if gercek.exists() else None
    r = c.post("/api/veri_seti/sec", json={"mod": "ayni", "yol": str(klasor)})
    assert r.status_code == 200, r.get_json()
    j = r.get_json()
    assert j["ok"] and j["toplam"] == 3 and Path(j["images"]) == klasor.resolve()
    assert c.get("/api/info").get_json()["images"][0]["name"] == "kare 0.jpg"
    assert (tmp / "veri_klasoru.json").exists()   # seçim yönlendirilen dosyaya yazıldı
    sonra = hashlib.sha256(gercek.read_bytes()).hexdigest() if gercek.exists() else None
    assert once == sonra   # kökteki gerçek veri_klasoru.json'a dokunulmadı


@pytest.mark.parametrize("ad", ["index.html", "takip_onizleme.html", "video_etiket.html", "video_araclari.html",
                                "video_etiket-inline.js", "video_araclari-inline.js"])
def test_api_yardimcisi_baglanti_http_ve_json_hatasini_ayirir(ad):
    s = (KOK / "frontend" / ad).read_text(encoding="utf-8")
    govde = s[s.index("async function api(url"):]
    govde = govde[:govde.index("\n}") + 2]
    assert "await apiIstek(url" in govde and "await apiJson(r, url)" in govde and "fetch(" not in govde
    assert "Sunucuya ulaşılamadı" in s and "JSON bekleniyordu" in s and "yanıt JSON değil" in s
