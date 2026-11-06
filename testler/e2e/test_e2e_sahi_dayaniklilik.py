"""D3: SAHI ve kısa video işinin tarayıcı dayanıklılığı."""

import shutil
import time
from pathlib import Path

import pytest
from PIL import Image

from conftest import ROOT, SOURCE
from test_e2e_akislar import short_video


TARGET = Path.home() / "AppData/Local/Temp/abdul_e2e/d3"
SCREEN = ROOT / "docs/gece-raporu/ekran"


@pytest.fixture(scope="session")
def e2e_data_d3():
    assert SOURCE.is_dir() and "testt3" not in str(SOURCE).lower()
    TARGET.mkdir(parents=True, exist_ok=True)
    photo = next(SOURCE.glob("*.jpg"))
    with Image.open(photo) as image:
        image.convert("RGB").resize((640, 360)).save(TARGET / "sahi.jpg", quality=75)
    shutil.copy2(SOURCE / "classes.txt", TARGET / "classes.txt")
    return TARGET


def _json(response, status=200):
    assert response.status == status, (response.status, response.text()[:400])
    return response.json()


def _wait_sahi(request, url, timeout=90):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        state = _json(request.get(url + "/api/sahi/durum"))
        if not state["calisiyor"]:
            return state
        time.sleep(0.5)
    pytest.fail("SAHI işi zamanında bitmedi")


@pytest.mark.e2e
@pytest.mark.parametrize("tile,method,metric", [(256, "nms", "iou"), (512, "nmm", "ios")])
def test_sahi_parca_ve_birlestirme(e2e_server_d3, e2e_context, e2e_data_d3, tile, method, metric):
    request = e2e_context.request
    body = {"model": str(ROOT / "yolo11n.pt"), "goruntu": str(e2e_data_d3 / "sahi.jpg"),
            "tile": tile, "overlap": 0.2, "conf": 0.25, "imgsz": 320,
            "secenek": {"birlestirme": method, "metrik": metric}}
    _json(request.post(e2e_server_d3 + "/api/sahi_tahmin", data=body), 202)
    state = _wait_sahi(request, e2e_server_d3)
    assert not state["hata"], state["hata"]
    report = state["sonuc"]["rapor"]
    assert report["tile"] == tile
    assert report["tile_sayisi"] >= 1
    assert report["secenek"]["birlestirme"] == method


@pytest.mark.e2e
def test_sahi_cift_baslatma_ve_yenileme(e2e_server_d3, e2e_context, e2e_data_d3):
    request = e2e_context.request
    page = e2e_context.new_page()
    try:
        page.goto(e2e_server_d3)
        page.wait_for_timeout(700)
        if page.locator("#dlgDuzen[open]").count():
            page.locator("#duzenErtele").click()
        page.locator('button.sekme[data-sekme="sahi"]').click()
        page.locator("#sahiModel").fill(str(ROOT / "yolo11n.pt"))
        page.locator("#sahiGoruntu").fill(str(e2e_data_d3 / "sahi.jpg"))
        page.locator("#sahiTile").fill("256")
        page.locator("#sahiCalistir").click()
        page.locator("#sahiIptal").wait_for(state="visible", timeout=10000)
        duplicate = request.post(e2e_server_d3 + "/api/sahi_tahmin", data={
            "model": str(ROOT / "yolo11n.pt"), "goruntu": str(e2e_data_d3 / "sahi.jpg")})
        assert duplicate.status == 409, duplicate.text()[:300]
        page.reload()
        page.wait_for_timeout(700)
        if page.locator("#dlgDuzen[open]").count():
            page.locator("#duzenErtele").click()
        page.locator('button.sekme[data-sekme="sahi"]').click()
        state = _wait_sahi(request, e2e_server_d3)
        assert not state["hata"], state["hata"]
        page.wait_for_function("!document.querySelector('#sahiCalistir').disabled", timeout=10000)
        assert "Analiz" in page.locator("#sahiDurum").inner_text()
        SCREEN.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SCREEN / "e2e-d3-sahi-yenile.png"))
    finally:
        page.close()


@pytest.mark.e2e
def test_video_isi_iptal(e2e_server_d3, e2e_context, short_video):
    request = e2e_context.request
    video = _json(request.post(e2e_server_d3 + "/api/video/yol", data={"yol": str(short_video)}))["meta"]
    job = _json(request.post(e2e_server_d3 + f"/api/video/{video['id']}/kare_secim/baslat",
                             data={"yontem": "esit", "ayar": {"butce": 10, "pay": 0}}), 202)
    jid = job["id"]
    _json(request.post(e2e_server_d3 + f"/api/video/kare_secim/{jid}/iptal", data={}))
    end = time.monotonic() + 30
    while time.monotonic() < end:
        state = _json(request.get(e2e_server_d3 + f"/api/video/kare_secim/{jid}/durum"))
        if not state["calisiyor"]:
            break
        time.sleep(0.25)
    assert not state["calisiyor"]


@pytest.mark.e2e
def test_mobil_sahi_dugmeleri(e2e_server_d3, e2e_context):
    page = e2e_context.new_page()
    page.set_viewport_size({"width": 390, "height": 844})
    try:
        page.goto(e2e_server_d3)
        page.wait_for_timeout(700)
        if page.locator("#dlgDuzen[open]").count():
            page.locator("#duzenErtele").click()
        page.locator('button.sekme[data-sekme="sahi"]').click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for selector in ("#sahiCalistir", "#sahiModelSec", "#sahiDosyaSec"):
            assert page.locator(selector).is_visible()
            page.locator(selector).scroll_into_view_if_needed()
            assert page.locator(selector).bounding_box()["x"] < 390
        SCREEN.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SCREEN / "e2e-d3-sahi-mobil.png"), full_page=True)
    finally:
        page.close()
