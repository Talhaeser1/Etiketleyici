/* D-RISE benzeri ısı haritası (G3). Yalnız yönetici; etiketleme ekranında seçili kutu için, yalnız düğmeyle.
 *
 * Tetikleyici: index.html'deki #isiHesapla düğmesi (dugmeIsle). Sonuç kutusu (#isiSonuc) bu dosya tarafından
 * düğmenin altına eklenir: "Hesap süresi: X sn · N maske", dürüstlük notu, saydamlık kaydırıcısı, Kapat.
 * Veri: GET /api/acikla_isi/<kare>?kutu=<sıra>&x1..y2&cls&norm=1&n=200 -> { izgara 32×32 (0-1) | null, kirpinti, ... }
 * Bindirme: üst tuvalde (#cvUst) kırpıntı alanına yarı saydam çizilir; ustCiz() sarılır (index.html her yakınlaştırma,
 * kaydırma ve fare hareketinde onu çağırır). Etiket/kutu verisine dokunmaz; kare değişince bindirme çizilmez.
 * Küresel adlar (index.html): S, W, H, toScr, ctxUst, cvUst, api, esc, ustCiz, draw.
 */
(() => {
  'use strict';
  const dugme = document.getElementById('isiHesapla');
  if (!dugme || typeof S === 'undefined') return;
  const maskeSayisi = document.getElementById('isiMaskeSayisi');
  const NOT = 'Isı haritası modelin bu kutu için nereye duyarlı olduğunu gösterir; nedensellik kanıtı değildir.';
  let sonuc = null, katman = null, saydam = 0.55;

  const kareAdi = () => (S.idx >= 0 ? S.images[S.idx]?.name : null);

  /* 0 -> saydam, 1 -> koyu kırmızı (sarı üzerinden). Düşük değerler görüntüyü örtmesin diye alfa da değerle artar. */
  function renk(v) {
    const r = 255, g = Math.round(225 * (1 - v)), b = Math.round(40 * (1 - v));
    return [r, g, b, Math.round(255 * Math.min(1, v * 1.25))];
  }

  function katmanKur(izgara) {
    const n = izgara.length, c = document.createElement('canvas');
    c.width = n; c.height = n;
    const x = c.getContext('2d'), veri = x.createImageData(n, n);
    izgara.forEach((satir, i) => satir.forEach((v, j) => veri.data.set(renk(v), (i * n + j) * 4)));
    x.putImageData(veri, 0, 0);
    return c;
  }

  function bindir() {
    if (!sonuc || !katman || !S.img || kareAdi() !== sonuc.ad || !S.gw) return;
    const dpr = window.devicePixelRatio || 1, f = W() / S.gw, k = sonuc.kirpinti;
    const [x1, y1] = toScr(k[0] * f, k[1] * f), [x2, y2] = toScr(k[2] * f, k[3] * f);
    ctxUst.save();
    ctxUst.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctxUst.globalAlpha = saydam;
    ctxUst.imageSmoothingEnabled = true;
    ctxUst.drawImage(katman, x1, y1, x2 - x1, y2 - y1);
    ctxUst.globalAlpha = 1;
    ctxUst.setLineDash([4, 3]); ctxUst.strokeStyle = 'rgba(255,255,255,.7)'; ctxUst.lineWidth = 1;
    ctxUst.strokeRect(x1 + .5, y1 + .5, x2 - x1 - 1, y2 - y1 - 1);
    ctxUst.restore();
  }

  function kutu() {
    let el = document.getElementById('isiSonuc');
    if (el) return el;
    el = document.createElement('div');
    el.id = 'isiSonuc';
    el.className = 'isi-sonuc yalniz-yonetici';
    el.hidden = true;
    el.setAttribute('aria-live', 'polite');
    (dugme.closest('.btns') || dugme).after(el);
    return el;
  }

  function kapat() {
    sonuc = null; katman = null;
    const el = document.getElementById('isiSonuc');
    if (el) el.hidden = true;
    ustCiz();
  }

  function yaz(r) {
    const el = kutu(), sn = (r.sure_ms / 1000).toLocaleString('tr-TR', { maximumFractionDigits: 1 });
    el.innerHTML = `<div class="isi-bas"><b>Isı haritası · ${esc(r.sinif)}</b>`
      + `<button type="button" class="btn isi-kapat" aria-label="Isı haritasını kapat">Kapat</button></div>`
      + (r.izgara ? '' : `<div class="bos-durum">${esc(r.mesaj || 'Harita üretilemedi.')}</div>`)
      + `<p class="isi-sure">Hesap süresi: ${sn} sn · ${r.n_maske} maske</p>`
      + (r.izgara ? `<label class="isi-saydam">Saydamlık <input type="range" min="0.1" max="0.9" step="0.05" value="${saydam}"></label>` : '')
      + `<p class="isi-not">${esc(r.not_ || NOT)}</p>`
      + `<p class="isi-yontem">${esc(r.yontem)} · ızgara ${r.izgara_hucre}×${r.izgara_hucre}, p = ${r.p}, seed ${r.seed}, `
      + `örtme grisi ${r.ortme} · taban benzerlik ${r.taban_benzerlik.toFixed(2)} · ${esc(r.model)}${r.cihaz ? ' (' + esc(r.cihaz) + ')' : ''}</p>`;
    el.hidden = false;
    el.querySelector('.isi-kapat').addEventListener('click', kapat);
    el.querySelector('.isi-saydam input')?.addEventListener('input', e => { saydam = +e.target.value; ustCiz(); });
  }

  async function hesapla() {
    const ad = kareAdi(), b = S.boxes[S.sel];
    if (!ad || !b) throw new Error('Önce bir kutu seç.');
    const iw = S.img.naturalWidth, ih = S.img.naturalHeight;
    const q = `kutu=${S.sel}&x1=${(b.x1 / iw).toFixed(6)}&y1=${(b.y1 / ih).toFixed(6)}&x2=${(b.x2 / iw).toFixed(6)}`
      + `&y2=${(b.y2 / ih).toFixed(6)}&cls=${b.cls}&norm=1&n=${maskeSayisi.value}`;
    const r = await api('/api/acikla_isi/' + encodeURIComponent(ad) + '?' + q);
    if (kareAdi() !== ad) return { degismedi: true };
    sonuc = { ...r, ad };
    katman = r.izgara ? katmanKur(r.izgara) : null;
    yaz(r);
    ustCiz();
    return r;
  }

  /* Kare değişince eski bindirme ve sonuç kutusu gizlenir (başka karenin haritası yanlış yerde görünmesin). */
  const asilUst = window.ustCiz;
  if (typeof asilUst === 'function') {
    window.ustCiz = function (...a) {
      const s = asilUst.apply(this, a);
      if (sonuc && kareAdi() !== sonuc.ad) kapat(); else bindir();
      return s;
    };
  }
  dugmeIsle(dugme, hesapla, { yukleniyor: 'Hesaplanıyor…', basarili: 'Hesaplandı' });
})();
