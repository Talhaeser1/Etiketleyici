"""Kaynak JSON verilerinden çevrimdışı site kabuklarını ve veri.js dosyasını üretir.

Üretilenler: index.html, dersler.html, ozgun.html, pages/makale-XX.html, js/veri.js.
Ders sayfaları (dersler/ders-*.html) elle yazılır; bu betik onlara dokunmaz.
"""
import html
import json
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
papers = json.loads((ROOT / "docs/literatur/arama/makaleler.json").read_text(encoding="utf-8"))
methods = json.loads((ROOT / "docs/literatur/arama/ozgun.json").read_text(encoding="utf-8"))
by_no = {p["no"]: p for p in papers}

data = "// Kaynak: docs/literatur/arama/makaleler.json ve ozgun.json\n"
data += "window.MAKALELER = " + json.dumps(papers, ensure_ascii=False, separators=(",", ":")) + ";\n"
data += "window.OZGUN = " + json.dumps(methods, ensure_ascii=False, separators=(",", ":")) + ";\n"
(SITE / "js/veri.js").write_text(data, encoding="utf-8")

NAV = (("ozet", "index.html", "Özet"), ("dersler", "dersler.html", "Dersler"),
       ("makaleler", "index.html#makaleler", "Makaleler"), ("ozgun", "ozgun.html", "Özgün yöntemler"))


def gorsel(ad):
    """img/ altındaki görselin dosya adını bulur (Codex WebP, PNG ya da SVG üretmiş olabilir)."""
    for ext in ("webp", "png", "svg"):
        if (SITE / "img" / f"{ad}.{ext}").exists():
            return f"img/{ad}.{ext}"
    raise SystemExit(f"Eksik görsel: img/{ad}.(webp|png|svg)")


def shell(title, page, body, prefix="", extra="", aktif="", css=("site",), js=("veri", "site")):
    links = "".join(
        f'<a href="{prefix}{href}"{" aria-current=\"page\"" if key == aktif else ""}>{label}</a>' for key, href, label in NAV)
    styles = "".join(f'<link rel="stylesheet" href="{prefix}css/{name}.css">' for name in css)
    scripts = "".join(f'<script src="{prefix}js/{name}.js"></script>' for name in js)
    return f'''<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>{styles}</head>
<body data-page="{page}" {extra}>
<header class="top"><div class="wrap top-inner"><a class="brand" href="{prefix}index.html">Aktif Öğrenme Atlası</a><nav aria-label="Ana gezinme">{links}<button id="theme" class="theme" type="button">Koyu tema</button></nav></div></header>
{body}
<footer class="footer"><div class="wrap">Aktif öğrenmeyi anlaşılır kılmak için hazırlanmış çevrimdışı bir kaynak. Görseller bu site için üretilmiştir; fikri anlatır, deney sonucu göstermez.</div></footer>
{scripts}</body></html>'''


def kanit(no):
    """Başarı cümlesi yalnız makaleler.json kaydından gelir; kayıt ya da sayı yoksa bunu açıkça söyler."""
    if no is None:
        return "Bu yöntem kaynak veri dosyamızda kayıtlı değil; o yüzden burada başarı sayısı vermiyoruz."
    paper = by_no[no]
    if not paper["sayilar"]:
        return "Kaynak kayıtta bu makale için açık bir başarı sayısı yok."
    return "Makalesinde: " + html.escape(paper["basari"])


# Sıra, yöntemin bizim işimize (video kareleri, az etiket, YOLO) uygunluğuna göredir.
# Kaynak: mdler/AL_TURNUVA_50_YONTEM.md, Bölüm 0 ve 6. "no" = makaleler.json kaydı (yoksa None).
DERSLER = (
    {"slug": "shift", "ad": "SHIFT", "no": None,
     "benzetme": "Bir filmi özetlemek için her saniyeden değil, her sahneden bir fotoğraf alırsın.",
     "ne": "Videoda görüntü değiştikçe kare alır; birbirinin aynısı olan kareleri tekrar tekrar seçmez. Model eğitmeden çalışır.",
     "alt": "Sokak, oturma odası ve park sahnelerinden oluşan üç film şeridi; bazı kareler sarı çerçeveyle seçilmiş."},
    {"slug": "active-teacher", "ad": "Active Teacher (sahte etiket)", "no": 10,
     "benzetme": "Kolay soruları model kendi çözer; sen yalnız takıldığı sorulara bakarsın.",
     "ne": "Model emin olduğu kutuları kendi etiketler ve onlardan da öğrenir. İnsana yalnız zor kareler kalır.",
     "alt": "Masada iki fotoğraf yığını: soldakilerin kutuları çizilip onay işareti almış, sağdaki birkaç fotoğrafın kutularını bir kalem düzeltiyor."},
    {"slug": "ppal", "ad": "PPAL", "no": 2,
     "benzetme": "Zor derse daha çok çalışırsın, ama hep aynı soruyu çözmezsin.",
     "ne": "Önce modelin kararsız kaldığı kareleri toplar, zor sınıflara biraz daha ağırlık verir, sonra bunların içinden birbirine benzemeyenleri seçer.",
     "alt": "Bir terazi; iki kefesinde farklı nesnelerin fotoğraf kartları var, masada birbirinden farklı sahnelerin kartları duruyor."},
    {"slug": "cald", "ad": "CALD / TTA tutarlılığı", "no": 3,
     "benzetme": "Aynı soruyu iki farklı biçimde sorarsın; cevap değişiyorsa konu oturmamıştır.",
     "ne": "Kareyi aynalar ya da biraz değiştirir. Model iki görüntüde farklı şeyler söylüyorsa o kare öğreticidir.",
     "alt": "Yan yana iki benzer oda sahnesi; koltuğun kutusu ikisinde de var, kedinin kesik çizgili kutusu ikincisinde boş kalmış."},
    {"slug": "maxherding", "ad": "MaxHerding", "no": None,
     "benzetme": "Az sayıda sokak lambasını, en çok evi aydınlatacağı yerlere dikersin.",
     "ne": "Kareleri benzerliklerine göre bir haritaya dizer ve bütün havuzu en iyi temsil eden az sayıda kareyi seçer. Modele hiç sormaz.",
     "alt": "Yollarla ayrılmış bir park; üç sokak lambasının çevresinde küçük manzara kartları kümelenmiş, birkaç kart kümelerin dışında kalmış."},
)

IKON = {
    "etiketle": '<rect x="14" y="10" width="68" height="48" rx="4"/><rect x="28" y="24" width="26" height="22" stroke-dasharray="4 3"/><path d="M62 50l14-14 6 6-14 14-8 2z"/>',
    "egit": '<rect x="10" y="14" width="30" height="22" rx="3"/><rect x="18" y="22" width="30" height="22" rx="3"/><path d="M54 36h14m-5-5l5 5-5 5"/><circle cx="82" cy="36" r="10"/><path d="M78 36l3 3 5-6"/>',
    "sor": '<rect x="10" y="12" width="24" height="18" rx="3"/><rect x="40" y="12" width="24" height="18" rx="3"/><rect x="70" y="12" width="24" height="18" rx="3"/><path d="M18 42l3 3 6-7"/><path d="M48 38q4-5 8 0-1 3-4 4v2m0 4v.5" /><path d="M78 42l3 3 6-7"/>',
    "sec": '<rect x="10" y="20" width="18" height="14" rx="2"/><rect x="34" y="20" width="18" height="14" rx="2" stroke-width="4"/><rect x="58" y="20" width="18" height="14" rx="2"/><rect x="82" y="20" width="12" height="14" rx="2" stroke-width="4"/><path d="M43 40v14m45-14v14M36 54h60"/>',
    "tekrar": '<path d="M70 20a24 24 0 1 0 8 26"/><path d="M62 12l9 8-9 8"/>',
}
DONGU = (
    ("etiketle", "Etiketle", "Küçük bir grupla başla: örneğin 100 kare. Her nesnenin çevresine kutu çiz, adını yaz.", ""),
    ("egit", "Eğit", "Model bu karelerle ilk kez öğrenir. Henüz çok şey bilmez.", ""),
    ("sor", "Modele sor", "Model etiketsiz karelere bakar. Hangilerinde emin, hangilerinde kararsız?", " class=\"vurgu\""),
    ("sec", "Seç", "Kararsız kaldığı ve birbirine benzemeyen kareleri ayır.", " class=\"vurgu\""),
    ("tekrar", "Tekrarla", "Seçilenleri etiketle, modeli yeniden eğit. Döngü baştan başlar.", ""),
)
YOL = (
    ("Önce tekrarı ayıkla", "Her sahneden kare al; yan yana duran, neredeyse aynı kareleri birlikte seçme. (SHIFT)"),
    ("Sonra zorlananı ekle", "Model eğitilince, kararsız kaldığı kareleri öne al. (PPAL, CALD)"),
    ("Kolay işi modele bırak", "Model emin olduğu kutuları önersin; sen yalnız düzelt. (Active Teacher)"),
    ("Ölç, tahmin etme", "Her yöntemi aynı başlangıçla, rastgele seçimin yanında dene. Kazananı sonuç belirlesin."),
)


def ders_yolu(d):
    return f"dersler/ders-{d['slug']}.html"


dongu = "".join(
    f'<li{cls}><svg viewBox="0 0 104 72" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IKON[icon]}</svg><h3>{ad}</h3><p>{metin}</p></li>'
    for icon, ad, metin, cls in DONGU)
yontemler = "".join(
    f'<li><span class="yontem-sira" aria-hidden="true">{i}</span><img src="{gorsel("ders-" + d["slug"])}" width="1200" height="750" alt="{d["alt"]}">'
    f'<div><h3>{d["ad"]}</h3><p class="benzetme">{d["benzetme"]}</p><p class="kanit">{kanit(d["no"])}</p></div>'
    f'<div class="yontem-baglar"><a href="{ders_yolu(d)}">Dersi aç<span aria-hidden="true"> →</span></a>'
    + (f'<a href="pages/makale-{d["no"]:02d}.html">Makaleyi incele</a>' if d["no"] else "") + "</div></li>"
    for i, d in enumerate(DERSLER, 1))
yol = "".join(f"<li><h3>{ad}</h3><p>{metin}</p></li>" for ad, metin in YOL)
HERO_ROWS = '<ul class="ozet-satirlari"><li><b>Sorun</b><span>Etiketlemek saatler sürer. Üstelik karelerin çoğu birbirinin neredeyse aynısıdır.</span></li><li><b>Fikir</b><span>Her kare aynı değerde değildir. Modelin zorlandığı ve birbirinden farklı kareler daha çok şey öğretir.</span></li><li><b>Hedef</b><span>Aynı başarıya daha az etiketle ulaşmak.</span></li></ul>'
HERO_FIGURE = f'<figure class="hero-art"><img src="{gorsel("ana-hikaye")}" width="1200" height="750" alt="Kıvrılan bir film şeridinden seçilen kareler bir deftere, oradan dişli bir makineye gidiyor; oklar döngünün başa döndüğünü gösteriyor."><figcaption>Bütün kareler değil, seçilmiş birkaç kare etiketlenir. Çizim fikri anlatır, deney sonucu değildir.</figcaption></figure>'
DONGU_NOT = 'Bu sitedeki bütün yöntemler aynı döngüyü kullanır. Aralarındaki tek fark, “hangi kare daha öğretici?” sorusuna verdikleri cevaptır.'
YOL_NOT = 'Tek turda büyük bir sıçrama sözü veren bir yöntem yok. Makalelerdeki kazançlar başka veri ve modellerde ölçüldü. Bizim video karelerimizde şimdiye kadar hiçbir yöntem rastgele seçimi açıkça geçemedi; olası neden, ardışık karelerin birbirine çok benzemesi. Bu yüzden gerçekçi hedef aynı başarıya daha az etiketle ulaşmaktır ve kazananı turnuva deneyi gösterecek.'
SIRA_NOT = 'Sıra, yöntemin bizim işimize (video kareleri, az etiket, YOLO) ne kadar uyduğuna göredir; makalelerdeki başarı sırası değildir.'

index = f'''<main>
<section class="wrap hero" aria-labelledby="baslik"><div><span class="eyebrow">Kısa özet</span><h1 id="baslik">Az etiketle çok öğrenen model</h1><p class="lead">Bir videoda binlerce kare var, ama hepsini etiketleyecek vaktimiz yok. Aktif öğrenme, modele en çok şey öğretecek kareleri bulur; yalnız onları etiketleriz.</p>
{HERO_ROWS}
<div class="eylemler"><a class="action" href="#yontemler">Yöntemleri gör</a><a class="action ikincil" href="dersler.html">Derslere başla</a></div></div>
{HERO_FIGURE}</section>

<section class="wrap section" aria-labelledby="dongu-b"><div class="section-head"><div><span class="eyebrow">Nasıl işler?</span><h2 id="dongu-b">Beş adımlık bir döngü</h2><p class="meta">Koyu işaretli iki adım işin kalbidir: hangi karenin daha öğretici olduğuna orada karar verilir.</p></div></div>
<ol class="dongu">{dongu}</ol>
<p class="dongu-not">{DONGU_NOT}</p></section>

<section class="wrap section" id="yontemler" aria-labelledby="yontem-b"><div class="section-head"><div><span class="eyebrow">Birer cümleyle</span><h2 id="yontem-b">En umut veren beş yöntem</h2><p class="meta">{SIRA_NOT}</p></div></div>
<ol class="yontemler">{yontemler}</ol></section>

<section class="wrap section" aria-labelledby="yol-b"><div class="section-head"><div><span class="eyebrow">Bizim proje için</span><h2 id="yol-b">Önerilen yol</h2><p class="meta">Tek bir yöntem seçmek yerine, her birinin iyi olduğu işi sırayla kullanırız.</p></div></div>
<ol class="yol">{yol}</ol>
<div class="note uyari yol-not"><p><strong>Dürüst not.</strong> {YOL_NOT}</p></div>
<div class="eylemler"><a class="action" href="{ders_yolu(DERSLER[0])}">İlk dersi aç: {DERSLER[0]["ad"]}</a><a class="action ikincil" href="ozgun.html">Bizim {len(methods)} özgün yöntemi gör</a></div></section>

<section class="wrap section" id="makaleler" aria-labelledby="makale-b"><div class="section-head"><div><span class="eyebrow">Ayrıntı</span><h2 id="makale-b">Makaleler</h2><p id="result-count" class="meta" aria-live="polite"></p></div><label class="arama">Makalelerde ara<input id="search" class="search" type="search" placeholder="Örnek: video, belirsizlik"></label></div>
<div class="table-shell"><table><thead><tr><th><button data-sort="baslik">Makale ↕</button></th><th><button data-sort="yil">Yıl ↕</button></th><th><button data-sort="ne_yapiyor">Ne yapıyor ↕</button></th><th><button data-sort="basari">Ne kadar başarılı ↕</button></th><th><button data-sort="yontemler">Yöntemler ↕</button></th><th><button data-sort="bize_yarari">Bize yararı ↕</button></th></tr></thead><tbody id="paper-rows"></tbody></table></div>
<div id="paper-cards" class="cards"></div>
<div id="no-results" class="bos-sonuc" hidden><h3>Bu aramayla eşleşen makale yok</h3><p>Daha kısa ya da farklı bir sözcük deneyin; örneğin yöntemin adını yazın.</p><button id="clear-search" class="action" type="button">Aramayı temizle</button></div></section></main>'''
(SITE / "index.html").write_text(shell("Aktif Öğrenme Atlası: az etiketle çok öğrenen model", "index", index, aktif="ozet"), encoding="utf-8")

kartlar = "".join(
    f'<li class="lesson-card{" genis" if i == 0 else ""}"><img src="{gorsel("ders-" + d["slug"])}" width="1200" height="750" alt="{d["alt"]}">'
    f'<div class="lesson-card-body"><span class="tag">{i + 1}. ders</span><h2>{d["ad"]}</h2><p class="benzetme">{d["benzetme"]}</p><p>{d["ne"]}</p>'
    f'<a class="action" href="{ders_yolu(d)}">{d["ad"].split(" (")[0].split(" / ")[0]} dersini aç</a></div></li>'
    for i, d in enumerate(DERSLER))
lessons = f'''<main class="wrap lesson-index"><p class="eyebrow">Dersler</p><h1>Beş yöntemi sıfırdan öğren</h1><p class="lead">Her ders bir yöntemi günlük hayattan bir benzetmeyle başlatır, adım adım çizimlerle anlatır ve bizim projede ne işe yaradığını söyler. Sıra, önerilen okuma sırasıdır.</p>
<ol class="lesson-cards">{kartlar}</ol></main>'''
(SITE / "dersler.html").write_text(shell("Dersler: beş yöntemi sıfırdan öğren", "lessons", lessons, aktif="dersler", css=("site", "ders"), js=("site",)), encoding="utf-8")

article = '''<main class="wrap"><div class="article-head"><a href="../index.html#makaleler">← Makalelere dön</a><p class="eyebrow">Makale incelemesi</p><h1 id="title"></h1><p class="meta"><span id="authors"></span> · <span id="year"></span> · <span id="venue"></span></p><a id="arxiv" target="_blank" rel="noopener noreferrer">arXiv kaynağını aç ↗</a></div>
<div class="article-grid"><div class="stack"><section class="panel"><h2>Tek cümlede</h2><p id="one-line" class="lead"></p></section><section class="panel"><h2>Nasıl çalışır?</h2><p class="meta">Oynat, duraklat, adım at veya ayarı değiştir. Çizim yöntemin fikrini gösterir.</p><div id="demo"></div><ol id="steps" class="steps"></ol></section><section class="panel"><h2>Ne kadar başarılı?</h2><div id="metrics"></div><p class="meta">Sayılar kaynak JSON özetinden alınmıştır; farklı veri kümelerinin sonuçları doğrudan kıyaslanamaz.</p></section></div><aside class="stack"><section class="panel"><h2>Hangi yöntemler?</h2><p id="methods-text"></p></section><section class="panel"><h2>Bize ne faydası var?</h2><p id="benefit"></p></section><section class="panel" id="lesson-link" hidden><h2>Dersi var</h2><p>Bu yöntemi sıfırdan, çizimlerle anlatan bir ders hazır.</p><a class="action" href="">Dersi aç</a></section></aside></div><nav id="article-nav" class="article-nav" aria-label="Makale gezinmesi"></nav></main>'''
pages = SITE / "pages"
pages.mkdir(exist_ok=True)
for path in pages.glob("*.html"):
    path.unlink()
ders_no = {d["no"]: d["slug"] for d in DERSLER if d["no"]}
for paper in papers:
    name = f"makale-{paper['no']:02d}.html"
    extra = f'data-no="{paper["no"]}"' + (f' data-ders="{ders_no[paper["no"]]}"' if paper["no"] in ders_no else "")
    (pages / name).write_text(shell(html.escape(paper["baslik"]), "article", article, "../", extra, aktif="makaleler"), encoding="utf-8")

original = f'''<main class="wrap"><div class="article-head"><a href="index.html">← Özete dön</a><p class="eyebrow">Araştırma önerileri</p><h1>Bizim {len(methods)} özgün yöntem</h1><p class="lead">Aşağıdaki fikirler literatürden esinlenerek tasarlandı. Her yöntemi adım adım deneyin ve dayandığı makaleyi açın.</p><p class="note uyari"><strong>Henüz denenmedi.</strong> Bu fikirler için bir başarı sonucu iddia edilmiyor.</p></div><div id="methods" class="methods"></div></main>'''
(SITE / "ozgun.html").write_text(shell(f"Bizim {len(methods)} özgün yöntem", "methods", original, aktif="ozgun"), encoding="utf-8")

# Uygulama kopyası: HTML ve bağlantılar aynı kaynak içerikten türetilir.
APP = ROOT / "frontend/sayfalar/al-lab-atlas"
STATIC = "/static/sayfalar/al-lab-atlas/"
GENERATED = "<!-- ÜRETİLDİ: docs/makale-sitesi/build.py — elle değiştirmeyin -->"
FOOTER = 'Aktif öğrenmeyi anlaşılır kılmak için hazırlanmış çevrimdışı bir kaynak. Görseller bu site için üretilmiştir; fikri anlatır, deney sonucu göstermez.'


def app_link(kind, value=""):
    if kind == "paper":
        return f"/al-lab/makale/{int(value)}"
    return {
        "home": "/al-lab", "lessons": "/al-lab#dersler", "papers": "/al-lab/makaleler",
        "methods": "/al-lab/ozgun", "lesson": f"/al-lab/ders/{value}",
        "image": STATIC + f"img/{value}",
    }[kind]


def app_shell(title, page, body, *, extra="", lesson=False, footer=None, scripts=("veri", "site")):
    nav = (("AL Laboratuvarı", app_link("home"), "home"),
           ("Dersler", app_link("lessons"), "lesson"),
           ("Yöntem tezgâhı", "/al-lab#tezgah", "bench"),
           ("Deney", "/al-lab#deney", "experiment"),
           ("Makaleler", app_link("papers"), "index"),
           ("Özgün yöntemler", app_link("methods"), "methods"))
    links = "".join(f'<a href="{href}"{" aria-current=\"page\"" if page == active else ""}>{label}</a>'
                    for label, href, active in nav)
    scripts_html = "".join(f'<script src="{STATIC}js/{name}.js"></script>' for name in scripts)
    footer_html = footer or f'<footer class="footer"><div class="wrap">{FOOTER}</div></footer>'
    return f'''<!doctype html>
{GENERATED}
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · AL Laboratuvarı · Etiketleyici</title>
<link rel="stylesheet" href="/static/ortak.css"><link rel="stylesheet" href="/static/tasarim.css">
<script src="/static/tema.js"></script><link rel="stylesheet" href="/static/temalar.css">
<link rel="stylesheet" href="{STATIC}css/site.css">{"<link rel=\"stylesheet\" href=\"" + STATIC + "css/ders.css\">" if lesson else ""}
<link rel="stylesheet" href="/static/sayfalar/al-lab-kopru.css"><script src="/static/ortak.js" defer></script></head>
<body class="atlas" data-uygulama="1" data-page="{page}" {extra}><nav id="menu" data-aktif="al-lab"></nav>
<nav class="lab-gezinme wrap" aria-label="AL Laboratuvarı">{links}</nav>
{body}
{footer_html}
{scripts_html}</body></html>'''


def app_body(body, prefix=""):
    """Üretilen bağımsız sayfanın yerel yollarını uygulama yollarına çevirir."""
    def replace(match):
        attr, url = match.group(1), match.group(2)
        if url.startswith("img/"):
            target = app_link("image", url[4:])
        elif url in ("index.html", "../index.html"):
            target = app_link("home")
        elif url == "../index.html#makaleler":
            target = app_link("papers")
        elif url == "ozgun.html":
            target = app_link("methods")
        elif url.startswith("dersler/ders-"):
            target = app_link("lesson", url.removeprefix("dersler/ders-").removesuffix(".html"))
        elif url.startswith("pages/makale-"):
            target = app_link("paper", url.removeprefix("pages/makale-").removesuffix(".html"))
        else:
            return match.group(0)
        return f'{attr}="{target}"'
    return re.sub(r'(href|src)="([^"]+)"', replace, body)


def lesson_body(slug):
    source = (SITE / "dersler" / f"ders-{slug}.html").read_text(encoding="utf-8")
    main = re.search(r'<main\b[\s\S]*?</main>', source)
    title = re.search(r'<title>(.*?)</title>', source)
    footer = re.search(r'<footer class="footer">[\s\S]*?</footer>', source)
    if not main or not title:
        raise SystemExit(f"Ders ana içerik/başlık eksik: {slug}")
    scripts = re.findall(r'<script src="([^"]+)"></script>', source)
    def replace(match):
        attr, url = match.group(1), match.group(2)
        if url.startswith("#") or url.startswith(("http://", "https://")):
            return match.group(0)
        routes = {"../index.html": app_link("home"), "../index.html#makaleler": app_link("papers"),
                  "../dersler.html": app_link("lessons"), "../ozgun.html": app_link("methods")}
        if url in routes:
            target = routes[url]
        elif re.fullmatch(r'ders-(?:shift|active-teacher|ppal|cald|maxherding)\.html', url):
            target = app_link("lesson", url[5:-5])
        elif re.fullmatch(r'\.\./pages/makale-\d{2}\.html', url):
            target = app_link("paper", url[-7:-5])
        elif re.fullmatch(r'\.\./(?:img|js)/[\w.-]+', url):
            target = STATIC + url[3:]
        elif re.fullmatch(r'\.\./css/[\w.-]+', url):
            raise SystemExit(f"Ders içeriğinde beklenmeyen CSS bağlantısı: {slug}: {url}")
        else:
            raise SystemExit(f"Ders bağlantısı eşlenmedi: {slug}: {url}")
        return f'{attr}="{target}"'
    content = re.sub(r'(href|src)="([^"]+)"', replace, main.group())
    footer_html = re.sub(r'(href|src)="([^"]+)"', replace, footer.group()) if footer else None
    script_names = []
    for url in scripts:
        if not re.fullmatch(r'\.\./js/[\w.-]+\.js', url):
            raise SystemExit(f"Ders betiği eşlenmedi: {slug}: {url}")
        script_names.append(Path(url).stem)
    return title.group(1), content, footer_html, tuple(script_names)


def write_app(name, content):
    path = APP / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def inject(name, content):
    path = ROOT / "frontend/sayfalar/al-lab.html"
    source = path.read_text(encoding="utf-8")
    start, end = f'<!-- ATLAS:{name} BASLA -->', f'<!-- ATLAS:{name} BITIS -->'
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) > source.index(end):
        raise SystemExit(f"AL Laboratuvarı işaretleyicisi eksik: {name}")
    before, rest = source.split(start, 1)
    _, after = rest.split(end, 1)
    updated = before + start + "\n" + content + "\n" + end + after
    path.write_bytes(updated.replace("\r\n", "\n").encode("utf-8"))


def build_app():
    APP.mkdir(parents=True, exist_ok=True)
    for path in APP.rglob("*.html"):
        path.unlink()
    write_app("README.md", "# Üretilen Atlas kopyası\n\nBu klasör `python docs/makale-sitesi/build.py` ile üretilir; dosyaları elle değiştirmeyin.\n\nİçerik: beş ders, 14 makale incelemesi, aranabilir makale tablosu, özgün yöntemler, CSS, JS ve görseller. Sayfaları `/al-lab/ders/<ad>`, `/al-lab/makale/<no>`, `/al-lab/makaleler` ve `/al-lab/ozgun` rotaları sunar. Kaynak: `docs/makale-sitesi/` ve makale verileri için `docs/literatur/arama/makaleler.json`.\n")
    css = (SITE / "css/site.css").read_text(encoding="utf-8")
    start, end = "/* BELIRTEC-BASLA */", "/* BELIRTEC-BITIS */"
    if css.count(start) != 1 or css.count(end) != 1 or css.index(start) > css.index(end):
        raise SystemExit("site.css belirteç işaretleyicileri eksik")
    css = css[:css.index(start)] + css[css.index(end) + len(end):]
    write_app("css/site.css", "/* ÜRETİLDİ: docs/makale-sitesi/build.py — elle değiştirmeyin */\n" + css)
    for folder, pattern in (("css", "ders.css"), ("js", "*.js"), ("img", "*.webp")):
        for source in (SITE / folder).glob(pattern):
            destination = APP / folder / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source.name == "veri.js":
                content = source.read_text(encoding="utf-8")
                destination.write_text(content.replace("drone havada asılı kalınca", "kamera sabitken"), encoding="utf-8")
            else:
                shutil.copyfile(source, destination)
    paper_section = re.search(r'<section class="wrap section" id="makaleler"[\s\S]*?</section>', index).group()
    paper_section = app_body(paper_section).replace('<h2 id="makale-b">', '<h1 id="makale-b">').replace('</h2><p id="result-count"', '</h1><p id="result-count"')
    write_app("makaleler.html", app_shell("Makaleler", "index", f'<main>{paper_section}</main>'))
    write_app("ozgun.html", app_shell(f"Bizim {len(methods)} özgün yöntem", "methods", app_body(original)))
    for paper in papers:
        extra = f'data-no="{paper["no"]}"' + (f' data-ders="{ders_no[paper["no"]]}"' if paper["no"] in ders_no else "")
        write_app(f'makale/{paper["no"]:02d}.html', app_shell(paper["baslik"], "article", app_body(article), extra=extra))
    for lesson in DERSLER:
        title, body, footer, scripts = lesson_body(lesson["slug"])
        write_app(f'ders/{lesson["slug"]}.html', app_shell(title, "lesson", body, lesson=True, footer=footer, scripts=scripts))

    summary = f'<div class="atlas-ozet">{app_body(HERO_ROWS)}{app_body(HERO_FIGURE)}</div>'
    summary += '<div class="atlas-dongu"><h3>Beş adımlık bir döngü</h3><ol>' + dongu + '</ol>'
    summary += f'<p class="atlas-dongu-not">{DONGU_NOT}</p></div>'
    inject("ozet", summary)
    methods_fragment = f'<div class="atlas-yontemler"><p class="atlas-sira-not">{SIRA_NOT}</p><ol>' + app_body(yontemler) + '</ol></div>'
    methods_fragment += '<div class="atlas-yol"><h3>Önerilen yol</h3><ol>' + yol + '</ol></div>'
    methods_fragment += f'<p class="atlas-durust"><strong>Dürüst not.</strong> {YOL_NOT}</p>'
    methods_fragment += '<p><a class="atlas-bag" href="/al-lab/ozgun">Özgün yöntemleri gör</a></p>'
    inject("yontemler", methods_fragment)
    paper_items = "".join(f'<li><a href="{app_link("paper", p["no"])}">{html.escape(p["yazarlar"].split(",")[0].split()[-1])} vd., {p["yil"]} — {html.escape(p["baslik"])}</a><span>{html.escape(p["ne_yapiyor"])}</span></li>' for p in papers)
    inject("makaleler", '<ol class="atlas-makaleler">' + paper_items + '</ol><a class="atlas-bag" href="/al-lab/makaleler">Tabloda ara ve karşılaştır</a>')


build_app()
