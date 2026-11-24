"""Tüm yerel sayfaları Chromium file:// ile açıp içerik ve bağlantıları denetler."""
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
PAPERS = json.loads((ROOT / "docs/literatur/arama/makaleler.json").read_text(encoding="utf-8"))
METHODS = json.loads((ROOT / "docs/literatur/arama/ozgun.json").read_text(encoding="utf-8"))
OUTPUT = SITE / "ekran"
assert OUTPUT.resolve().is_relative_to(SITE.resolve())
OUTPUT.mkdir(exist_ok=True)
for old in OUTPUT.glob("*.png"):
    old.unlink()

DERSLER = ("shift", "active-teacher", "ppal", "cald", "maxherding")
# 390 pikselde ders çizimlerindeki SVG yazısının render boyutu: hesaplanan yazı boyutu × svg genişliği / viewBox genişliği.
KUCUK_SVG_YAZISI = """() => {
  const bad = [];
  for (const svg of document.querySelectorAll('svg')) {
    const r = svg.getBoundingClientRect();
    const vb = svg.viewBox && svg.viewBox.baseVal;
    if (!r.width || !vb || !vb.width) continue;
    const scale = r.width / vb.width;
    for (const t of svg.querySelectorAll('text')) {
      const size = parseFloat(getComputedStyle(t).fontSize) * scale;
      if (size < 12 - 0.3) bad.push(`${size.toFixed(1)} px "${t.textContent.trim().slice(0, 30)}"`);
    }
  }
  return bad;
}"""
# Ana sayfa hikâyesindeki örnek sayı ("100 kare") bir başarı sonucu değil, anlatım örneğidir.
HIKAYE_SAYILARI = ["100"]
paths = [SITE / "index.html", SITE / "ozgun.html", SITE / "dersler.html"] + [SITE / "dersler" / f"ders-{slug}.html" for slug in DERSLER] + [SITE / "pages" / f"makale-{n:02d}.html" for n in range(1, 15)]
errors, broken, overflow, numbers, images, svgtext = [], [], [], [], [], []
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in (1280, 390):
        page = browser.new_page(viewport={"width": width, "height": 800}, device_scale_factor=1)
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        for path in paths:
            page.goto(path.as_uri(), wait_until="load")
            page.wait_for_timeout(150)
            body = page.locator("body").inner_text()
            if path.name in ("index.html", "ozgun.html"):
                source = json.dumps(PAPERS if path.name == "index.html" else METHODS, ensure_ascii=False)
                allowed = re.findall(r"\d+(?:[,.]\d+)?", source) + [str(len(PAPERS)), str(len(METHODS))] + HIKAYE_SAYILARI
                for value in re.findall(r"\d+(?:[,.]\d+)?", body):
                    if value not in allowed:
                        numbers.append(f"Kaynak dışı sayı {value}: {path.name}")
            if "{{" in body or "{{" in page.content():
                errors.append(f"Şablon artığı: {path.name}")
            if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                overflow.append(f"{path.name} @ {width}")
            for href in page.locator("a[href]").evaluate_all("els => els.map(a => a.href)"):
                parsed = urlparse(href)
                if parsed.scheme == "file":
                    local = Path(unquote(parsed.path.lstrip("/"))) if re.match(r"^/[A-Za-z]:", parsed.path) else Path(unquote(parsed.path))
                    if not local.exists():
                        broken.append(f"{path.name}: {href}")
            for src in page.locator("img").evaluate_all("els => els.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src)"):
                images.append(f"Yüklenmeyen görsel: {path.name}: {src}")
            if page.locator("img:not([alt]), img[alt='']").count():
                images.append(f"Alt metni olmayan görsel: {path.name}")
            if path.parent.name == "dersler":
                lesson_text = body.lower()
                if "drone" in lesson_text or "yakında" in lesson_text:
                    errors.append(f"Yasak sözcük (drone/yakında): {path.name}")
                if page.locator("main h2").count() < 5 or page.locator("main svg, main img").count() < 3:
                    errors.append(f"Ders içeriği eksik görünüyor: {path.name}")
            if path.name == "dersler.html" and page.locator(".lesson-card a[href]").count() != len(DERSLER):
                errors.append("Dersler sayfasında bağlantısız kart var")
            for button in page.locator("[data-play]").all():
                button.click()
                if button.inner_text() != "Duraklat":
                    errors.append(f"Oynat çalışmadı: {path.name}")
                button.click()
            if path.parent.name == "pages":
                paper = PAPERS[int(path.stem[-2:]) - 1]
                if page.locator("#year").inner_text() != str(paper["yil"]):
                    numbers.append(f"Yıl: {path.name}")
                shown = page.locator("#metrics .metric-label strong").all_inner_texts()
                expected = [f"{m['değer']} {m['birim']}" for m in paper["sayilar"]]
                if shown != expected:
                    numbers.append(f"Başarı sayısı: {path.name}")
                if not expected and "açık sayı yok" not in page.locator("#metrics").inner_text():
                    numbers.append(f"Eksik sayı açıklaması: {path.name}")
                # Görünen bütün rakamlar kaynak makale veya ortak menüdeki yöntem sayısından gelmeli.
                source_digits = re.findall(r"\d+(?:[,.]\d+)?", json.dumps(paper, ensure_ascii=False)) + [str(len(METHODS))]
                for value in re.findall(r"\d+(?:[,.]\d+)?", body):
                    if value not in source_digits:
                        numbers.append(f"Kaynak dışı sayı {value}: {path.name}")
            page.screenshot(path=str(OUTPUT / f"{path.stem}-{width}.png"), full_page=True, animations="disabled")
            if width == 390 and path.parent.name == "dersler":
                for step in (range(1, 13) if path.name == "ders-ppal.html" else (None,)):
                    if step:
                        page.locator("#step-nav button").nth(step - 1).click()
                    for item in page.evaluate(KUCUK_SVG_YAZISI):
                        svgtext.append(f"12 px altı SVG yazısı {item}: {path.name}")
            if path.name == "index.html":
                page.locator("#search").fill("eşleşmeyecek_bir_sözcük")
                if page.locator("#paper-rows tr").count() != 0 or not page.locator("#no-results").is_visible():
                    errors.append("Arama filtresi ya da boş sonuç durumu çalışmadı")
                page.locator("#clear-search").click()
                if page.locator("#paper-rows tr").count() != len(PAPERS):
                    errors.append("Aramayı temizle çalışmadı")
                if width >= 768:
                    page.locator('[data-sort="yil"]').click()
                    years = [int(x) for x in page.locator("#paper-rows tr td:nth-child(2)").all_inner_texts()]
                    if years != sorted(years):
                        errors.append("Yıl sıralaması çalışmadı")
                elif page.locator("#paper-cards .card:visible").count() != len(PAPERS) or page.locator("#makaleler .table-shell").is_visible():
                    errors.append("Dar ekranda makale kartları görünmüyor")
            if path.name == "makale-01.html":
                page.keyboard.press("ArrowRight")
                page.wait_for_url("**/makale-02.html")
                if not page.url.endswith("makale-02.html"):
                    errors.append("Ok tuşuyla makale geçişi çalışmadı")
            if path.name == "ders-ppal.html":
                page.locator('#step-nav button').nth(4).click()
                if not page.url.endswith('#adim-5') or page.locator('section.adim:visible').count() != 1:
                    errors.append('Ders adım gezgini çalışmadı')
                page.reload()
                if page.locator('section.adim:visible').get_attribute('id') != 'adim-5':
                    errors.append('Ders adımı yenilemede korunmadı')
                page.locator('#step-nav button').nth(2).click()
                page.locator('#demo-step-3 [data-action="p099"]').click()
                if '0.056' not in page.locator('#demo-step-3 .readout').inner_text():
                    errors.append('Entropi denemesi çalışmadı')
        page.close()
    browser.close()

print(f"sayfa={len(paths)} ekran={len(list(OUTPUT.glob('*.png')))} konsol_hatasi={len(errors)} kirik_baglanti={len(broken)} tasma={len(overflow)} sayi_uyusmazligi={len(numbers)} gorsel_sorunu={len(images)} kucuk_svg_yazisi={len(svgtext)}")
for group in (errors, broken, overflow, numbers, images, svgtext):
    for item in group[:15]:
        print(item)
assert not (errors or broken or overflow or numbers or images or svgtext)
