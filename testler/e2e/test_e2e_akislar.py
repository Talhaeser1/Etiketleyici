"""D2: izole küçük veri ve kısa videoyla gerçek HTTP/tarayıcı akışları."""

import json
import shutil
import time
from pathlib import Path

import cv2
import pytest
from PIL import Image

from conftest import ROOT, SOURCE


TARGET = Path.home() / "AppData/Local/Temp/abdul_e2e/d2"
VIDEO_SOURCE = Path("C:/Users/Talha Eser/Downloads/HYZ_2025_Ornek_Veriler/Ornek-Veri-1-RGB.MP4")
BOX = {"cls": 0, "cx": 0.5, "cy": 0.5, "w": 0.2, "h": 0.2}
METHODS = ("cesitli", "bulanik", "tekrar", "esit", "akilli", "celisen", "az_sinif", "tipik", "kapsama", "ppal")


@pytest.fixture(scope="session")
def e2e_data_d2():
    assert SOURCE.is_dir() and VIDEO_SOURCE.is_file()
    assert "testt3" not in str(SOURCE).lower()
    TARGET.mkdir(parents=True, exist_ok=True)
    data = TARGET / "Deneme Klasörü ğüşıöç"
    data.mkdir(exist_ok=True)
    photos = sorted(SOURCE.glob("*.jpg"))[:6]
    assert len(photos) == 6
    for i, source in enumerate(photos):
        destination = data / f"ornek_{i}.jpg"
        if not destination.exists():
            with Image.open(source) as image:
                image.convert("RGB").resize((1920, 1080) if i == 0 else (320, 180)).save(destination, quality=80)
        label = data / f"ornek_{i}.txt"
        label.write_text("" if i == 1 else "0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (data / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
    one = TARGET / "tek_sinif"
    two = TARGET / "iki_sinif"
    for folder, classes in ((one, "insan\n"), (two, "insan\ntasit\n")):
        folder.mkdir(exist_ok=True)
        shutil.copy2(data / "ornek_2.jpg", folder / "ornek.jpg")
        (folder / "ornek.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
        (folder / "classes.txt").write_text(classes, encoding="utf-8")
    with Image.open(photos[0]) as image:
        high = data / "4k.jpg"
        if not high.exists():
            image.convert("RGB").resize((3840, 2160)).save(high, quality=65)
    return data


@pytest.fixture(scope="session")
def short_video():
    target = TARGET / "kisa.mp4"
    if target.is_file() and target.stat().st_size > 0:
        return target
    cap = cv2.VideoCapture(str(VIDEO_SOURCE))
    assert cap.isOpened()
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    writer = cv2.VideoWriter(str(target), cv2.VideoWriter_fourcc(*"mp4v"), 5, (320, 180))
    count = 0
    for frame_no in range(int(fps * 10)):
        ok, frame = cap.read()
        if not ok:
            break
        if frame_no % max(1, round(fps / 5)) == 0:
            writer.write(cv2.resize(frame, (320, 180)))
            count += 1
    cap.release()
    writer.release()
    assert count >= 5 and target.stat().st_size > 0
    return target


def _json(response, status=200):
    assert response.status == status, (response.status, response.text()[:400])
    return response.json()


@pytest.mark.e2e
def test_veri_etiket_kaydet_yeniden_ac(e2e_server_d2, e2e_context, e2e_data_d2):
    request = e2e_context.request
    url = e2e_server_d2
    info = _json(request.get(url + "/api/info"))
    assert any(x["name"] == "ornek_0.jpg" for x in info["images"])
    assert any(x["name"] == "4k.jpg" for x in info["images"])
    with Image.open(e2e_data_d2 / "4k.jpg") as image:
        assert image.size == (3840, 2160)
    with Image.open(e2e_data_d2 / "ornek_0.jpg") as image:
        assert image.size == (1920, 1080)
    assert (TARGET / "tek_sinif/classes.txt").read_text(encoding="utf-8").splitlines() == ["insan"]
    assert (TARGET / "iki_sinif/classes.txt").read_text(encoding="utf-8").splitlines() == ["insan", "tasit"]
    assert (e2e_data_d2 / "ornek_1.txt").read_text() == ""
    name = "ornek_0.jpg"
    _json(request.post(url + "/api/labels/" + name, data={"boxes": [BOX]}))
    assert _json(request.get(url + "/api/labels/" + name))["boxes"] == [BOX]
    page = e2e_context.new_page()
    page.add_locator_handler(page.locator("#dlgDuzen"),
                             lambda: page.locator("#duzenErtele").click())
    try:
        page.goto(url)
        page.wait_for_function("typeof S !== 'undefined' && S.images.length > 0 && S.img")
        assert page.locator("#panel-etiketleme").count() == 1
        page.evaluate("""async () => {
          await load(S.images.findIndex(im => im.name === 'ornek_1.jpg'));
          if (!S.img) throw Error(JSON.stringify({index: S.idx, names: S.images.map(x => x.name)}));
          const w = S.img.naturalWidth, h = S.img.naturalHeight;
          S.boxes = [{cls: 0, x1: w * .4, y1: h * .4, x2: w * .6, y2: h * .6}];
          setDirty(true);
          await save();
        }""")
        assert _json(request.get(url + "/api/labels/ornek_1.jpg"))["boxes"] == [BOX]
        page.reload()
        page.wait_for_function("typeof S !== 'undefined' && S.images.length > 0 && S.img")
        assert page.evaluate("""async () => {
          await load(S.images.findIndex(im => im.name === 'ornek_1.jpg'));
          return S.boxes.length === 1 && S.boxes[0].cls === 0;
        }""")
        page.screenshot(path=str(ROOT / "docs/gece-raporu/ekran/e2e-d2-etiketleme.png"))
    finally:
        page.close()


@pytest.mark.e2e
def test_aktif_model_rozetleri_ve_istek_govdeleri(e2e_server_d2, e2e_context):
    url = e2e_server_d2
    request = e2e_context.request
    models = _json(request.get(url + "/api/model/aktif"))["modeller"]
    assert models
    selected = _json(request.post(url + "/api/model/aktif", data={"anahtar": models[0]["anahtar"]}))["aktif"]
    assert selected["anahtar"] == models[0]["anahtar"]
    assert _json(request.get(url + "/api/model/aktif"))["aktif"]["yol"] == selected["yol"]
    page = e2e_context.new_page()
    captured = []
    page.add_locator_handler(page.locator("#dlgDuzen"),
                             lambda: page.locator("#duzenErtele").click())
    def intercept(route):
        captured.append((route.request.url, route.request.post_data_json))
        route.fulfill(status=202, content_type="application/json", body=json.dumps({"ok": True, "id": "20260101-000000"}))
    page.route("**/api/sahi_tahmin", intercept)
    page.route("**/api/video_etiket/baslat", intercept)
    page.route("**/api/mevcut_model_oneri", intercept)
    try:
        page.goto(url)
        page.locator(".model-rozet").first.wait_for()
        page.wait_for_function("document.querySelector('.model-rozet')?.textContent.includes('Aktif model:')")
        page.locator('[data-sekme="sahi"]').click()
        page.locator("#sahiAktifModel").click()
        page.wait_for_function("document.querySelector('#sahiModel').dataset.aktif === '1'")
        assert page.locator("#sahiModel").input_value() == selected["yol"]
        assert selected["ad"] in page.locator("#vmModelAd").inner_text()
        assert selected["ad"] in page.locator("#panel-sahi .model-rozet").inner_text()
        page.locator("#sahiGoruntu").fill("test.jpg")
        page.locator("#sahiCalistir").click(force=True)
        page.locator('[data-sekme="video"]').click()
        page.evaluate("VM.video = {id: 'd2-test-video'}; document.querySelector('#vmGoster').disabled = false")
        page.locator("#vmGoster").click()
        page.locator('[data-sekme="egitim"]').click()
        page.locator("#bMevcutOneri").click()
        page.wait_for_timeout(300)
        sahi = next(body for endpoint, body in captured if endpoint.endswith("sahi_tahmin"))
        assert sahi["aktif_model"] is True and sahi["model"] == selected["yol"]
        video = next(body for endpoint, body in captured if endpoint.endswith("video_etiket/baslat"))
        assert video["vid"] == "d2-test-video" and video["mod"] == "video" and "tur" not in video
        assert any(endpoint.endswith("mevcut_model_oneri") for endpoint, _ in captured)
        page.screenshot(path=str(ROOT / "docs/gece-raporu/ekran/e2e-d2-model.png"))
    finally:
        page.close()


@pytest.mark.e2e
def test_parmak_izi_esigi_karari_degistirir(e2e_server_d2, e2e_context):
    page = e2e_context.new_page()
    try:
        page.goto(e2e_server_d2 + '/?tab=kare')
        page.locator('#dlgDuzen').evaluate('(e) => { if (e.open) e.close(); }')
        page.locator('#kcSekme-dhash').click()
        page.wait_for_function("document.querySelector('#kcHashKarar')?.textContent?.includes('bit farklı')")
        page.locator('#kcHashEsik').fill('0')
        page.locator('#kcHashEsik').dispatch_event('input')
        assert 'FARKLI kare' in page.locator('#kcHashKarar').inner_text()
        page.locator('#kcHashEsik').fill('64')
        page.locator('#kcHashEsik').dispatch_event('input')
        assert 'AYNI kare sayılır' in page.locator('#kcHashKarar').inner_text()
    finally:
        page.close()


@pytest.mark.e2e
@pytest.mark.parametrize("method", METHODS)
def test_kare_cikarma_yontemi(e2e_server_d2, e2e_context, short_video, method):
    request = e2e_context.request
    url = e2e_server_d2
    video = _json(request.post(url + "/api/video/yol", data={"yol": str(short_video)}))["meta"]
    settings = {"butce": 1, "pay": 0, "tarama": "hizli", "on_genislik": 320}
    if method == "cesitli":
        settings["vektor_model"] = "yolo"
    result = request.post(url + f"/api/video/{video['id']}/kare_secim/baslat",
                          data={"yontem": method, "ayar": settings})
    job = _json(result, 202)
    job_id = job["id"]
    status = _json(request.get(url + f"/api/video/kare_secim/{job_id}/durum"))
    assert status["yontem"] == method
    if status["calisiyor"]:
        _json(request.post(url + f"/api/video/kare_secim/{job_id}/iptal", data={}))
    for _ in range(120):
        status = _json(request.get(url + f"/api/video/kare_secim/{job_id}/durum"))
        if not status["calisiyor"]:
            break
        time.sleep(0.25)
    assert not status["calisiyor"], method


@pytest.mark.e2e
def test_deney_100_100_baslat_durum_iptal(e2e_server_d2, e2e_context, e2e_data_d2):
    pool = TARGET / "deney_havuzu"
    pool.mkdir(exist_ok=True)
    (pool / "classes.txt").write_text("insan\n", encoding="utf-8")
    source = e2e_data_d2 / "ornek_2.jpg"
    for i in range(240):
        image = pool / f"kare_{i:03}.jpg"
        if not image.exists():
            shutil.copy2(source, image)
        label = pool / f"kare_{i:03}.txt"
        if not label.exists():
            label.write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    request = e2e_context.request
    url = e2e_server_d2
    job = _json(request.post(url + "/api/deney/baslat", data={"veri": str(pool), "on_ayar": "duman",
                         "ayar": {"tohum": 100, "butce": 100, "tampon": 0, "sure_siniri_sn": 1}}), 202)
    jid = job["id"]
    assert _json(request.get(url + "/api/deney/durum?id=" + jid))["id"] == jid
    assert _json(request.post(url + f"/api/deney/{jid}/iptal", data={}))['ok']
    for _ in range(80):
        if not _json(request.get(url + "/api/deney/durum?id=" + jid))["calisiyor"]:
            break
        time.sleep(0.25)
    else:
        pytest.fail("İptal edilen deney süresi içinde durmadı")
