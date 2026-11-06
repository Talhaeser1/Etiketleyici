"""A3: "Yenile" ve diğer iş düğmeleri ortak geri bildirimle (frontend/ortak-dugme.js -> dugmeIsle) bağlı mı?

Statik denetim: HTML/JS metni okunur, sunucu açılmaz. Son test ortak-dugme.js'i Node ile sahte bir düğmede
çalıştırır (Node yoksa atlanır).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
FE = KOK / 'frontend'
SAYFALAR = ['index.html', 'kilavuz.html', 'video_araclari.html', 'rapor.html']


def _oku(ad):
    return (FE / ad).read_text(encoding='utf-8')


def _kaynaklar():
    """Düğme bağlamalarının aranacağı bütün ön yüz metni (HTML içi betikler + .js dosyaları)."""
    return '\n'.join(p.read_text(encoding='utf-8') for p in sorted(FE.glob('*.html')) + sorted(FE.glob('*.js')))


def _bagli(kaynak, kimlik):
    return re.search(r"dugmeIsle\(\s*(?:\$|q|document\.getElementById)\(\s*['\"]#?" + re.escape(kimlik) + r"['\"]", kaynak) \
        or re.search(r"\[\s*[^\]]*['\"]#" + re.escape(kimlik) + r"['\"][^\]]*\]\s*\)\s*dugmeIsle\(", kaynak)


def _yenile_dugmeleri():
    """Bütün sayfalardaki yazısında "yenile" geçen <button>'lar: (sayfa, id ya da None, öznitelikler)."""
    bulunan = []
    for ad in SAYFALAR:
        for oz, ic in re.findall(r'<button\b([^>]*)>(.*?)</button>', _oku(ad), re.S | re.I):
            metin = re.sub(r'<[^>]+>', '', ic)
            if 'yenile' in metin.lower():
                m = re.search(r'\bid="([^"]+)"', oz)
                bulunan.append((ad, m.group(1) if m else None, oz))
    return bulunan


@pytest.mark.parametrize('sayfa', SAYFALAR)
def test_ortak_dugme_her_sayfada_yuklu(sayfa):
    html = _oku(sayfa)
    etiket = re.search(r'<script src="/static/ortak-dugme\.js"( defer)?></script>', html)
    assert etiket, f'{sayfa} ortak-dugme.js yüklemiyor'
    # defer'siz yüklenmeli: sayfanın kendi satır içi betiği dugmeIsle'yi hemen çağırıyor
    assert not etiket.group(1)
    ilk_ic_betik = re.search(r'<script>', html)
    assert ilk_ic_betik is None or etiket.start() < ilk_ic_betik.start()


def test_yenile_yazili_her_dugme_dugmeIsle_ile_bagli():
    kaynak = _kaynaklar()
    dugmeler = _yenile_dugmeleri()
    kimlikler = {k for _, k, _ in dugmeler if k}
    assert {'istYenile', 'miaVeri', 'esYenile', 'oneriModelYenile'} <= kimlikler
    for sayfa, kimlik, oz in dugmeler:
        if kimlik is None:
            assert 'data-m-yenile' in oz, f'{sayfa}: id\'siz Yenile düğmesi: {oz}'
            continue
        assert _bagli(kaynak, kimlik), f'{sayfa} #{kimlik} dugmeIsle ile bağlı değil'
    # Model sekmesindeki uyarıdan üretilen "M etiketlerini yenile" düğmesi
    assert re.search(r"\[data-m-yenile\]'\)\.forEach\(b => dugmeIsle\(b,", kaynak)


@pytest.mark.parametrize('kimlik', [
    'disEkle', 'sahiAktifModel', 'vmVeriUygula', 'vmVideoYolAc', 'ydOlustur', 'bMevcutOneri',
    'historyImport', 'dbKarsilastir', 'bHazirla', 'ac',
])
def test_geri_bildirimsiz_dugmeler_sarildi(kimlik):
    assert _bagli(_kaynaklar(), kimlik), f'#{kimlik} dugmeIsle ile bağlı değil'


def test_sarilan_dugmelerin_eski_onclick_baglamasi_kalmadi():
    """dugmeIsle onclick'i kullanır; sonradan yazılan düz `.onclick =` geri bildirimi sessizce ezerdi."""
    kaynak = _kaynaklar()
    for kimlik in ['istYenile', 'miaVeri', 'esYenile', 'oneriModelYenile', 'disEkle', 'sahiAktifModel',
                   'vmVeriUygula', 'vmVideoYolAc', 'ydOlustur', 'bMevcutOneri', 'historyImport', 'bHazirla']:
        assert not re.search(r"\(\s*['\"]#" + kimlik + r"['\"]\s*\)\.onclick\s*=", kaynak), kimlik


def test_tasarim_stilleri_ve_azaltilmis_hareket():
    css = _oku('tasarim.css')
    for sinif in ('.dugme-isliyor', '.dugme-basarili', '.dugme-hata', '.dugme-simge'):
        assert sinif in css
    hareket = re.findall(r'@media \(prefers-reduced-motion: reduce\) \{(.*?)\n\}', css, re.S)
    assert any('.dugme-simge' in b and 'animation: none' in b for b in hareket)
    blok = css[css.index('düğme geri bildirimi'):]
    assert not re.search(r'#[0-9a-fA-F]{3,8}\b', blok), 'yeni renk icat edilmemeli; tokenları kullan'


def test_model_yenile_aktif_model_listesini_zorla_tazeler():
    js = _oku('model-secici.js')
    assert 'function yukle({ zorla = false } = {})' in js
    assert 'if (bekleyen && !zorla) return bekleyen;' in js
    html = _oku('index.html')
    govde = html[html.index('async function modelSayfasiYenile'):]
    govde = govde[:govde.index('\n}\n')]
    assert 'window.AktifModel.yukle({ zorla: true })' in govde
    assert 'ydModellerYukle(true)' in govde
    assert 'degismedi' in govde
    es = _oku('egitim-sonuclari.js')
    assert "dugmeIsle(q('#esYenile')" in es and 'AktifModel.yukle({zorla:true})' in es


NODE_BETIK = r"""
const fs = require('fs');
class Liste { constructor() { this.s = new Set(); } add(...a) { a.forEach(x => this.s.add(x)); }
  remove(...a) { a.forEach(x => this.s.delete(x)); } contains(x) { return this.s.has(x); } }
function dugme(metin) {
  return { textContent: metin, classList: new Liste(), oz: {}, disabled: false, cocuk: [],
    setAttribute(k, v) { this.oz[k] = String(v); }, getAttribute(k) { return k in this.oz ? this.oz[k] : null; },
    removeAttribute(k) { delete this.oz[k]; }, get title() { return this.oz.title || ''; }, set title(v) { this.oz.title = v; },
    append(...p) { for (const x of p) { if (typeof x === 'string') this.textContent += x; else this.cocuk.push(x); } } };
}
global.window = global;
global.document = { createElement: () => ({ setAttribute() {} }) };
const zamanlayicilar = [];
global.setTimeout = (f) => { zamanlayicilar.push(f); return zamanlayicilar.length; };
global.clearTimeout = () => {};
console.error = () => {};
const mesajlar = []; global.toast = (m) => mesajlar.push(m);
eval(fs.readFileSync(process.argv[2], 'utf8'));
(async () => {
  const sonuc = {};
  const b = dugme('Yenile');
  let calisma = 0, bitir;
  dugmeIsle(b, () => { calisma++; return new Promise(r => { bitir = r; }); });
  const ilk = b.onclick();
  sonuc.isliyor = { metin: b.textContent, sinif: b.classList.contains('dugme-isliyor'), mesgul: b.getAttribute('aria-busy'), simge: b.cocuk.length };
  b.onclick();                       // ikinci tıklama işi yeniden başlatmamalı
  sonuc.calisma = calisma;
  bitir(); await ilk;
  sonuc.basari = { metin: b.textContent, sinif: b.classList.contains('dugme-basarili'), mesgul: b.getAttribute('aria-busy') };
  zamanlayicilar.splice(0).forEach(f => f());
  sonuc.geri = { metin: b.textContent, sinifYok: !b.classList.contains('dugme-basarili') };
  const z = dugme('Yenile'); dugmeIsle(z, async () => ({ degismedi: true })); await z.onclick();
  sonuc.degismedi = z.textContent;
  const h = dugme('Yenile'); dugmeIsle(h, async () => { throw new Error('Model listesi alınamadı'); }); await h.onclick();
  sonuc.hata = { metin: h.textContent, sinif: h.classList.contains('dugme-hata'), title: h.title, toast: mesajlar[0] };
  const d = dugme('Yeni modelle yenile'); dugmeIsle(d, async () => { dugmeIsle.durum(d, { metin: 'Öneriler hazırlanıyor…', kapali: true }); });
  await d.onclick();
  sonuc.durumSirasinda = { metin: d.textContent, kapali: d.disabled };
  zamanlayicilar.splice(0).forEach(f => f());
  sonuc.durumSonra = { metin: d.textContent, kapali: d.disabled };
  process.stdout.write(JSON.stringify(sonuc));
})();
"""


def test_dugmeIsle_davranisi_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('node yok')
    betik = tmp_path / 'dene.js'
    betik.write_text(NODE_BETIK, encoding='utf-8')
    cikti = subprocess.run([node, str(betik), str(FE / 'ortak-dugme.js')], capture_output=True, text=True,
                           encoding='utf-8', timeout=30)
    assert cikti.returncode == 0, cikti.stderr
    s = json.loads(cikti.stdout)
    assert s['isliyor'] == {'metin': 'Yenileniyor…', 'sinif': True, 'mesgul': 'true', 'simge': 1}
    assert s['calisma'] == 1
    assert s['basari']['sinif'] and s['basari']['mesgul'] is None
    assert re.fullmatch(r'Güncellendi · \d\d:\d\d', s['basari']['metin'])
    assert s['geri'] == {'metin': 'Yenile', 'sinifYok': True}
    assert s['degismedi'] == 'Zaten güncel'
    assert s['hata'] == {'metin': 'Olmadı', 'sinif': True, 'title': 'Model listesi alınamadı', 'toast': 'Model listesi alınamadı'}
    # durum(): geri bildirim ekrandayken asıl yazı ezilmez, kilit hemen uygulanır; bitince yeni yazı gelir
    assert s['durumSirasinda']['kapali'] is True and s['durumSirasinda']['metin'].startswith('Güncellendi')
    assert s['durumSonra'] == {'metin': 'Öneriler hazırlanıyor…', 'kapali': True}
