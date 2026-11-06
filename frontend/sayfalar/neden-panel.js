/* "Bu kareyi neden önerdim?" paneli (G2). Yalnız yönetici; etiketleme ekranında, önerilen (kuyruktaki) karede.
 *
 * Tetikleyici: index.html'deki #nedenAc düğmesi (dugmeIsle). Panel (#neden-panel) bu dosya tarafından
 * "Bu görüntüdeki kutular" bölümünün altına eklenir; Etiketleme ekranının yerleşimi değişmez.
 * Veri: GET /api/oneri_neden/<kare>  ->  { bilesenler, olculmeyen, secim, baslik, benzerler, vektor, bos }
 *   (a) ağır basan öncelik bileşenleri: yatay çubuk (<progress>, satır içi stil yok) + katkı yüzdesi
 *   (b) modelin öznitelik uzayında en çok benzeyen 6 etiketli kare: küçük resim + benzerlik sayısı (iki ondalık);
 *       tıklanınca o kare ana ekranın kendi load() fonksiyonuyla açılır.
 * index.html'in satır içi betiğindeki küresel adları kullanır: S, byName, load, api, esc, nedenGuncelle.
 * Kare değişince panelin güncel kalması için nedenGuncelle() sarılır (index.html her kare açılışında onu çağırır).
 */
(() => {
  'use strict';
  const dugme = document.getElementById('nedenAc');
  if (!dugme || typeof S === 'undefined') return;

  const yuzde = v => `%${Math.round(v * 100)}`;
  const kareAdi = () => (S.idx >= 0 ? S.images[S.idx]?.name : null);
  const kuyrukta = ad => !!ad && !!S.kuyruk && !S.kuyruk.tohum && (S.kuyruk.adlar || []).includes(ad);

  function panel() {
    let el = document.getElementById('neden-panel');
    if (el) return el;
    el = document.createElement('section');
    el.id = 'neden-panel';
    el.className = 'blok neden-panel yalniz-yonetici';
    el.hidden = true;
    el.setAttribute('aria-live', 'polite');
    (dugme.closest('section') || dugme.parentElement).after(el);
    return el;
  }

  function bilesenHtml(r) {
    if (!r.bilesenler.length) return '<div class="bos-durum">Bu kare için öncelik ölçüsü yok (son tahmin turunda değil).</div>';
    const satir = b => `<li title="${esc(b.kaynak ? 'Kaynak: ' + b.kaynak : '')}">`
      + `<span class="np-ad">${esc(b.baslik)}</span>`
      + `<progress max="1" value="${b.katki}" aria-label="${esc(b.baslik)} katkısı ${yuzde(b.katki)}"></progress>`
      + `<b class="np-deger">${yuzde(b.katki)}</b><span class="np-ham">Ham değer: ${b.deger.toLocaleString('tr-TR', { maximumFractionDigits: 4 })}${b.kaynak ? ' · Kaynak: ' + esc(b.kaynak) : ''}</span></li>`;
    return `<ul class="np-cubuklar">${r.bilesenler.map(satir).join('')}</ul>`
      + (r.olculmeyen.length ? `<p class="kucuk">Bu turda ölçülmedi: ${r.olculmeyen.map(esc).join(', ')}.</p>` : '');
  }

  function benzerHtml(r) {
    if (!r.benzerler.length) return `<div class="bos-durum">${esc(r.bos || 'Benzer kare bulunamadı.')}</div>`;
    const kart = b => `<button type="button" class="np-kare" data-ad="${esc(b.ad)}" title="${esc(b.ad)} karesini aç">`
      + `<img loading="lazy" alt="${esc(b.ad)}" src="/api/image/${encodeURIComponent(b.ad)}">`
      + `<span>${b.benzerlik.toFixed(2)} benzerlik</span></button>`;
    return `<div class="np-kareler">${r.benzerler.map(kart).join('')}</div>`
      + (r.vektor?.not ? `<p class="kucuk">${esc(r.vektor.not)}</p>` : '');
  }

  function ciz(r) {
    const el = panel();
    el.innerHTML = `<div class="np-bas"><h2>Bu kareyi neden önerdim?</h2>`
      + `<button type="button" class="btn np-kapat" aria-label="Paneli kapat">Kapat</button></div>`
      + (r.secim ? `<p class="np-secim"><b>${esc(r.secim.yontem)}:</b> ${esc(r.secim.metin)}</p>` : '')
      + `<h3>Öncelik puanında ağır basanlar</h3>${bilesenHtml(r)}`
      + `<h3>${esc(r.baslik)}</h3>${benzerHtml(r)}`;
    el.dataset.ad = r.ad;
    el.hidden = false;
    dugme.setAttribute('aria-expanded', 'true');
    el.querySelector('.np-kapat').addEventListener('click', kapat);
    el.querySelectorAll('.np-kare').forEach(b => b.addEventListener('click', () => {
      const i = byName.get(b.dataset.ad);
      if (i === undefined) { toast('Bu kare listede yok.'); return; }
      load(i);
    }));
  }

  function kapat() {
    const el = document.getElementById('neden-panel');
    if (el) el.hidden = true;
    dugme.setAttribute('aria-expanded', 'false');
  }

  async function ac() {
    const ad = kareAdi();
    if (!ad) throw new Error('Önce bir kare aç.');
    const r = await api('/api/oneri_neden/' + encodeURIComponent(ad));
    if (kareAdi() !== ad) return { degismedi: true };   // bu arada başka kareye geçildi
    ciz(r);
    return r;
  }

  /* Kare değişince: düğme yalnız kuyruktaki karede görünür; açık panel yeni kareye geçmez, kapanır. */
  function guncelle() {
    const ad = kareAdi();
    dugme.hidden = !kuyrukta(ad);
    const el = document.getElementById('neden-panel');
    if (el && !el.hidden && el.dataset.ad !== ad) kapat();
  }

  dugme.setAttribute('aria-controls', 'neden-panel');
  dugme.setAttribute('aria-expanded', 'false');
  dugmeIsle(dugme, ac, { yukleniyor: 'Hesaplanıyor…', basarili: 'Açıldı' });
  const asil = window.nedenGuncelle;
  if (typeof asil === 'function') {
    window.nedenGuncelle = function (...a) { const s = asil.apply(this, a); guncelle(); return s; };
  }
  guncelle();
})();
