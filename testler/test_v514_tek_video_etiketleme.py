"""v5.14: video etiketleme tek yerde ve basit.

Kullanıcı isteği: Model sayfasındaki "Modelle video tarama", Video Merkezi'ndeki takip önizlemesi ("mevcut
etiketlerle izle") ve takip/doldurma seçenekleri kaldırıldı. Tek akış: Video > İşlem > Videoyu etiketle;
aktif model her karede çalışır, kutular videonun üstüne çizilir. Veri setine hiçbir şey yazılmaz.
"""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402

F = KOK / "frontend"


def test_model_sayfasinda_video_tarama_yok_video_sayfasinda_tek_dugme():
    html = (F / "index.html").read_text(encoding="utf-8")
    assert "videoTaramaIcerik" not in html and "video_etiket-inline.js" not in html
    assert "/api/takip/" not in html and "vmTakip" not in html
    video = html[html.index('id="panel-video"'):html.index('id="panel-model"')]
    assert 'id="vmGoster"' in video and "Videoyu etiketle" in video
    assert "/api/video_etiket/baslat" in html
    for ad in ("video_etiket-inline.js", "video_etiket.html", "takip_onizleme.html", "video.html"):
        assert not (F / ad).exists(), ad


def test_takip_uclari_kaldirildi_eski_sayfalar_video_sekmesine_yonlenir():
    c = A.app.test_client()
    assert c.get("/api/takip/bilgi").status_code == 404
    for yol in ("/video", "/video-etiketle", "/takip-onizleme"):
        r = c.get(yol)
        assert r.status_code == 302 and r.headers["Location"].endswith("/?tab=video"), yol


def test_surum_ucu_takip_ile_birlikte_kaybolmadi():
    # ortak.js menüsü /api/surum'u okur; uç silinen api/takip.py içindeydi ve her sayfa açılışı 404 alıyordu.
    r = A.app.test_client().get("/api/surum")
    assert r.status_code == 200
    j = r.get_json()
    assert j["surum"] and Path(j["kod_klasoru"]) == KOK


def test_video_isi_takipsiz_baslar():
    kod = (KOK / "backend" / "api" / "video_etiket.py").read_text(encoding="utf-8")
    assert 'ayar["takip"] = False' in kod
