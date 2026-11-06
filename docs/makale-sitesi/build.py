"""Kaynak JSON verilerinden çevrimdışı site kabuklarını ve veri.js dosyasını üretir."""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
papers = json.loads((ROOT / "docs/literatur/arama/makaleler.json").read_text(encoding="utf-8"))
methods = json.loads((ROOT / "docs/literatur/arama/ozgun.json").read_text(encoding="utf-8"))

data = "// Kaynak: docs/literatur/arama/makaleler.json ve ozgun.json\n"
data += "window.MAKALELER = " + json.dumps(papers, ensure_ascii=False, separators=(",", ":")) + ";\n"
data += "window.OZGUN = " + json.dumps(methods, ensure_ascii=False, separators=(",", ":")) + ";\n"
(SITE / "js/veri.js").write_text(data, encoding="utf-8")

def shell(title, page, body, prefix="", extra=""):
    return f'''<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><link rel="stylesheet" href="{prefix}css/site.css"></head>
<body data-page="{page}" {extra}>
<header class="top"><div class="wrap top-inner"><a class="brand" href="{prefix}index.html">◉ Aktif Öğrenme Atlası</a><nav aria-label="Ana gezinme"><a href="{prefix}index.html">Makaleler</a><a href="{prefix}ozgun.html">Özgün yöntemler</a><button id="theme" class="theme" type="button">Koyu tema</button></nav></div></header>
{body}
<footer class="footer"><div class="wrap">Aktif öğrenmeyi anlaşılır kılmak için hazırlanmış çevrimdışı bir kaynak. Görseller bu site için çizilmiştir.</div></footer>
<script src="{prefix}js/veri.js"></script><script src="{prefix}js/site.js"></script></body></html>'''

index = '''<main><section class="wrap hero"><div><span class="eyebrow">Etkileşimli literatür rehberi</span><h1>Aktif Öğrenme: Bize Yarayan Makaleler</h1><p class="lead">Model her örneği etiketletmek yerine öğrenmesine en çok yardım edecek örnekleri seçer. Bu sitede makalelerin nasıl çalıştığını küçük çizimlerle deneyebilirsiniz.</p><a class="action" href="#makaleler">Makaleleri keşfet →</a></div><div class="hero-art"><span class="eyebrow">Öğrenme döngüsü</span><div class="loop" aria-label="Model, seç, etiketle, eğit döngüsü"><div class="loop-item"><span><b>◉</b>Model</span></div><div class="loop-item"><span><b>◎</b>Seç</span></div><div class="loop-item"><span><b>✎</b>Etiketle</span></div><div class="loop-item"><span><b>↗</b>Eğit</span></div></div><p class="loop-caption">Döngü tekrarlandıkça model, hangi örnekleri öğrenmesi gerektiğini daha iyi bulur.</p></div></section>
<section class="wrap section"><div class="note"><h2>Bu site nedir?</h2><p>Aktif öğrenme ile ilgili seçilmiş makalelerin kısa, Türkçe açıklamalarıdır. Özetler kaynak veri dosyasından gelir; etkileşimli çizimler yöntemin fikrini anlatır, deney sonucu değildir.</p><a href="ozgun.html">Bizim 3 özgün yöntem →</a></div></section>
<section class="wrap section" id="makaleler"><div class="section-head"><div><span class="eyebrow">Literatür</span><h2>Makaleler</h2><p id="result-count" class="meta"></p></div><input id="search" class="search" type="search" placeholder="Başlık veya yöntem ara…" aria-label="Makalelerde ara"></div>
<div class="table-shell"><table><thead><tr><th><button data-sort="baslik">Makale ↕</button></th><th><button data-sort="yil">Yıl ↕</button></th><th><button data-sort="ne_yapiyor">Ne yapıyor ↕</button></th><th><button data-sort="basari">Ne kadar başarılı ↕</button></th><th><button data-sort="yontemler">Yöntemler ↕</button></th><th><button data-sort="bize_yarari">Bize yararı ↕</button></th></tr></thead><tbody id="paper-rows"></tbody></table></div>
<div id="paper-cards" class="cards"></div></section></main>'''
(SITE / "index.html").write_text(shell("Aktif Öğrenme: Bize Yarayan Makaleler", "index", index), encoding="utf-8")

article = '''<main class="wrap"><div class="article-head"><a href="../index.html">← Makalelere dön</a><p class="eyebrow">Makale incelemesi</p><h1 id="title"></h1><p class="meta"><span id="authors"></span> · <span id="year"></span> · <span id="venue"></span></p><a id="arxiv" target="_blank" rel="noopener noreferrer">arXiv kaynağını aç ↗</a></div>
<div class="article-grid"><div class="stack"><section class="panel"><h2>Tek cümlede</h2><p id="one-line" class="lead"></p></section><section class="panel"><h2>Nasıl çalışır?</h2><p class="meta">Oynat, duraklat, adım at veya ayarı değiştir. Çizim yöntemin fikrini gösterir.</p><div id="demo"></div><ol id="steps" class="steps"></ol></section><section class="panel"><h2>Ne kadar başarılı?</h2><div id="metrics"></div><p class="meta">Sayılar kaynak JSON özetinden alınmıştır; farklı veri kümelerinin sonuçları doğrudan kıyaslanamaz.</p></section></div><aside class="stack"><section class="panel"><h2>Hangi yöntemler?</h2><p id="methods-text"></p></section><section class="panel"><h2>Bize ne faydası var?</h2><p id="benefit"></p></section></aside></div><nav id="article-nav" class="article-nav" aria-label="Makale gezinmesi"></nav></main>'''
pages = SITE / "pages"
pages.mkdir(exist_ok=True)
for path in pages.glob("*.html"):
    path.unlink()
for paper in papers:
    name = f"makale-{paper['no']:02d}.html"
    (pages / name).write_text(shell(paper["baslik"], "article", article, "../", f'data-no="{paper["no"]}"'), encoding="utf-8")

original = '''<main class="wrap"><div class="article-head"><a href="index.html">← Ana sayfa</a><p class="eyebrow">Araştırma önerileri</p><h1>Bizim 3 özgün yöntem</h1><p class="lead">Aşağıdaki fikirler literatürden esinlenerek tasarlandı. Her yöntemi adım adım deneyin ve dayandığı makaleyi açın.</p><p class="note"><strong>Henüz denenmedi.</strong> Bu fikirler için bir başarı sonucu iddia edilmiyor.</p></div><div id="methods" class="methods"></div></main>'''
(SITE / "ozgun.html").write_text(shell("Bizim 3 özgün yöntem", "methods", original), encoding="utf-8")
