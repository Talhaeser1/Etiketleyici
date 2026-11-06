"""D1: sayfalardaki düğmeleri gerçek tarayıcıyla dolaşır."""

import json
from contextlib import nullcontext
from pathlib import Path
import re

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeout


REPORT_DIR = Path(__file__).resolve().parents[2] / "docs" / "gece-raporu" / "ekran"
AREAS = [
    ("etiketleme", "/", "etiketleme"),
    ("video", "/", "video"),
    ("kare", "/", "kare"),
    ("model", "/", "model"),
    ("sahi", "/", "sahi"),
    ("egitim", "/", "egitim"),
    ("rapor", "/", "rapor"),
    ("kilavuz-sekme", "/", "kilavuz"),
    ("ayarlar", "/", "ayarlar"),
    ("kilavuz", "/kilavuz", None),
    ("video-araclari", "/video-araclari", None),
    ("al-lab", "/al-lab", None),
]

BLOCKED = re.compile(r"/(?:api/)?(?:egit|train|sil|delete|dataset|veri-seti|upload|export|aktar|kaydet|save|sahi|tahmin|predict|kare-cikar|video-bol)", re.I)


def _snapshot(page):
    return page.evaluate("""() => ({
      text: document.body.innerText,
      dialog: [...document.querySelectorAll('[role=dialog],dialog')].filter(x => x.getClientRects().length).map(x => x.innerText),
      tabs: [...document.querySelectorAll('[aria-selected]')].map(x => x.getAttribute('aria-selected')),
      status: [...document.querySelectorAll('[role=status],[aria-live]')].filter(x => x.getClientRects().length).map(x => x.innerText),
      shadow: [...document.querySelectorAll('*')].filter(x => x.shadowRoot).map(x => x.shadowRoot.innerHTML),
      url: location.href
    })""")


@pytest.mark.e2e
@pytest.mark.parametrize("name,path,tab", AREAS, ids=[x[0] for x in AREAS])
def test_dugmeler(e2e_server, e2e_context, name, path, tab):
    errors = []
    expected = []
    protected = []
    inventory = []
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with nullcontext(e2e_context) as context:
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(f"JS: {error}"))
        def console_message(message):
            if message.type != "error":
                return
            entry = f"Konsol: {message.text}"
            if ("Failed to load resource: the server responded with a status of 400" in entry and protected) or any(part in entry for part in ("Önce bir kutu seç", "Önce görüntü klasörünü seçin",
                                               "Video dosya yolunu yaz", "Bir .pt dosyası seç",
                                               "Veri seti hazırlanamadı", "E2E testinde işlem engellendi")):
                expected.append(entry)
            else:
                errors.append(entry)

        page.on("console", console_message)
        page.on("requestfailed", lambda request: errors.append(f"Ağ: {request.method} {request.url} {request.failure}") if not BLOCKED.search(request.url) else None)
        page.on("response", lambda response: errors.append(f"HTTP {response.status}: {response.url}") if response.status >= 400 and response.request.method == "GET" else None)
        page.on("dialog", lambda dialog: dialog.dismiss())

        def guard(route):
            request = route.request
            if request.method not in ("GET", "HEAD", "OPTIONS"):
                protected.append(f"{request.method} {request.url}")
                route.fulfill(status=400, content_type="application/json", body='{"error":"E2E testinde işlem engellendi"}')
            else:
                route.continue_()

        page.route("**/*", guard)
        response = page.goto(e2e_server + path, wait_until="domcontentloaded", timeout=30000)
        assert response.status == 200
        page.wait_for_timeout(700)
        if page.locator("#dlgDuzen[open]").count():
            page.locator("#duzenErtele").click()
        if tab:
            page.locator(f'button.sekme[data-sekme="{tab}"]').click(timeout=5000)
            page.wait_for_timeout(350)
            scope = page.locator(f"#page-{tab}")
            if not scope.count():
                scope = page.locator(f"#panel-{tab}")
            if not scope.count():
                scope = page.locator("body")
        else:
            scope = page.locator("body")
        buttons = scope.locator("button")
        descriptors = buttons.evaluate_all("""nodes => nodes.map((node, index) => ({
          index, id: node.id, text: (node.innerText || node.getAttribute('aria-label') || node.title || '').trim().replace(/\\s+/g,' ').slice(0,90),
          visible: !!node.getClientRects().length, disabled: node.disabled,
          destructive: /sil|delete|kaldır|temizle|eğit|başlat|oluştur|yükle|kaydet|uygula/i.test((node.innerText || '') + ' ' + node.id)
        }))""")
        for item in descriptors:
            if not item["visible"] or item["disabled"]:
                item["result"] = "gizli" if not item["visible"] else "devre dışı"
                inventory.append(item)
                continue
            target = scope.locator("button").nth(item["index"])
            if not target.is_visible() or not target.is_enabled():
                item["result"] = "durum değişti"
                inventory.append(item)
                continue
            before = _snapshot(page)
            try:
                target.click(timeout=2500)
                if item["id"] == "sinifYonet":
                    page.locator("#dlgSinif[open]").wait_for(state="visible", timeout=10000)
                page.wait_for_timeout(350)
                after = _snapshot(page)
                selected = target.get_attribute("aria-selected") == "true" or "on" in (target.get_attribute("class") or "").split()
                toast_visible = page.locator("#toast.show").is_visible() if page.locator("#toast.show").count() else False
                repeated_picker_error = (
                    item["id"] == "sahiKlasorSec" and "Seçici açılamadı" in page.locator("#sahiSecimBilgi").inner_text()
                ) or (
                    item["id"] == "vmLabelsSec" and "E2E testinde işlem engellendi" in page.locator("#vmHata").inner_text()
                )
                item["result"] = "geri bildirim" if before != after or toast_visible or repeated_picker_error else ("zaten seçili" if selected else "geri bildirim yok")
                if item["id"] == "ekipEkle":
                    item["toast"] = page.locator("#toast").inner_text()
            except PlaywrightTimeout as exc:
                item["result"] = f"tıklanamadı: {str(exc).splitlines()[0]}"
            except Exception as exc:
                item["result"] = f"hata: {type(exc).__name__}: {exc}"
            inventory.append(item)
            try:
                page.keyboard.press("Escape")
            except Exception:
                pass
        page.screenshot(path=str(REPORT_DIR / f"e2e-{name}.png"), full_page=True)
        page.close()
    output = REPORT_DIR / f"e2e-{name}.json"
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps({"buttons": inventory, "errors": errors, "expected": expected,
                                 "protected": protected}, ensure_ascii=False, indent=2))
    if name == "ayarlar":
        assert next(x for x in inventory if x["id"] == "ekipEkle")["result"] == "geri bildirim"
    if name == "kilavuz":
        assert next(x for x in inventory if x["id"] == "sHam")["result"] == "devre dışı"
    assert not [x for x in inventory if x["result"] == "geri bildirim yok"], f"{name}: geri bildirim yok"
    assert not errors, f"{name}: {errors[:8]}"
    assert inventory, f"{name}: düğme bulunamadı"


@pytest.mark.e2e
def test_veri_duzeni_onay_iptal(e2e_server, e2e_context):
    """Taşıma iletişim kutusunun iki yolunu da veri yazmadan sınar."""
    with nullcontext(e2e_context) as context:
        page = context.new_page()
        blocked = []

        def guard(route):
            if route.request.method != "GET":
                blocked.append(route.request.url)
                route.fulfill(status=400, content_type="application/json",
                              body='{"error":"E2E testinde işlem engellendi"}')
            else:
                route.continue_()

        page.route("**/*", guard)
        page.goto(e2e_server, wait_until="domcontentloaded")
        page.wait_for_timeout(700)
        if page.locator("#dlgDuzen[open]").count():
            page.locator("#duzenErtele").click()
        page.locator('button.sekme[data-sekme="ayarlar"]').click()
        page.locator("#duzenAc").click()
        page.locator("#dlgDuzen[open]").wait_for()
        page.locator("#duzenErtele").click()
        assert not page.locator("#dlgDuzen[open]").count()
        page.locator("#duzenAc").click()
        page.locator("#dlgDuzen[open]").wait_for()
        if page.locator("#duzenTasi").is_enabled():
            page.locator("#duzenTasi").click()
            page.wait_for_function("document.querySelector('#duzenHata').textContent.includes('E2E testinde')")
            assert any("/api/veri_seti/duzen/tasi" in url for url in blocked)
        else:
            assert page.locator("#duzenEngel").inner_text().strip()
        page.close()
