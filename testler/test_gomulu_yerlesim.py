"""Ana sayfaya gömülü video araçlarının (Model > Modelle video tarama, Video > Video kesme) yerleşim regresyonları.

Önceden: (1) bölüm başlığı tasarim.css'teki yapışkan .blok-bas'tı; bölüm tek sütuna zorlanınca başlık kaydırırken formun
üstüne biniyordu. (2) ortak.css'in bağımsız sayfa düzeni (main.duzen: 330–410 px sabit sol sütun) gölge DOM'a da
yükleniyor ve daha özgül olduğu için gömülü düzeni eziyordu; form dar bir sütuna sıkışıyordu. (3) Zaman şeridi lejantının
stili yalnızca body.arac altında tanımlıydı; gölgede renk kareleri 0 px, yazılar birleşikti.
Ekran ölçümü headless Chrome ile elle yapıldı (docs/TESTING.md); bu testler nedenleri sabitler.
"""
import re
from pathlib import Path

F = Path(__file__).resolve().parents[1] / "frontend"


def oku(ad):
    return (F / ad).read_text(encoding="utf-8")


def test_gomulu_bolumler_tek_sutun_ve_baslik_yapiskan_degil():
    html = oku("index.html")
    for kap in ("videoTaramaIcerik", "videoAracIcerik"):
        bolum = html[html.rfind("<section", 0, html.index(f'id="{kap}"')):html.index(f'id="{kap}"')]
        assert 'class="blok tek-sutun"' in bolum, kap
    css = oku("tasarim.css")
    assert "#sayfaGovde.tam section.blok.tek-sutun { grid-template-columns: minmax(0, 1fr); }" in css
    assert ".blok.tek-sutun > .blok-bas { position: static; }" in css


def test_gomulu_duzen_ortak_css_ten_ozgul_ve_kapsayiciya_gore():
    css = oku("arac-gomulu.css")
    assert "container-type:inline-size" in css
    assert re.search(r":host main\.duzen \{[^}]*max-width:none[^}]*grid-template-columns:minmax\(0,1fr\)", css)
    assert re.search(r"@container \(min-width: 1100px\) \{ :host main\.duzen \{ grid-template-columns:", css)
    # Her iki gömülü betik de bu dosyayı yükler (iç <style>'dan sonra, böylece kazanır)
    for ad in ("video_etiket-inline.js", "video_araclari-inline.js"):
        assert "/static/arac-gomulu.css" in oku(ad)


def test_zaman_seridi_lejanti_golgede_stilli():
    css = oku("arac-gomulu.css")
    assert re.search(r"^\.lejant \{ display:flex;", css, re.M)
    assert re.search(r"^\.lejant i \{ display:inline-block; width:10px; height:10px;", css, re.M)
