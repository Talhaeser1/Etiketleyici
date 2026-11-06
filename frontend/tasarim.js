/* Etiketleyici tasarım davranışları (v5.7)
   - Tam sayfa sekmelerde bölüm rayı: kaydırdıkça dolan çizgi + aktif bölüm
   - Bölümler ekrana girerken bir kez belirir, büyük sayılar sayarak dolar
   - Başlık kaydırınca hafifçe küçülür (CSS --kaydir)
   - Açık/koyu düğmesi (v5.12: Spatial ↔ AI Studio Pro; tema mantığı tema.js'te)
   - <details class="gomulu" data-src> ilk açılışta iframe yükler (eskiden sayfa açılınca yükleniyordu)
   Hiçbir veri çağrısı yapmaz; yalnızca görünüm. */
(function () {
  'use strict';
  const kok = document.documentElement;
  const hareketAzalt = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (!hareketAzalt.matches) kok.classList.add('hareket');

  /* ------------------------------------------------ renk modu */
  const AY = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>';
  const GUNES = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
  const koyuMu = () => {
    const m = kok.getAttribute('data-mod');
    return m ? m === 'koyu' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  };
  /* v5.12: mod artık temadan gelir (tema.js). 'acik' → Spatial, 'koyu' → AI Studio Pro; mod zaten uyuyorsa tema korunur. */
  function modUygula(m) {
    const T = window.TEMA;
    if (T && (m === 'koyu' || m === 'acik') && T.mod(T.aktif()) !== m) T.uygula(m === 'acik' ? 'uzay' : T.VARSAYILAN);
    dugmeGuncelle();
  }
  function dugmeGuncelle() {
    const d = document.getElementById('modDugme');
    if (d) { d.innerHTML = koyuMu() ? GUNES : AY; d.title = koyuMu() ? 'Açık temaya geç (Spatial)' : 'Koyu temaya geç (AI Studio Pro)'; d.setAttribute('aria-label', d.title); }
  }
  window.MOD_UYGULA = modUygula;
  document.addEventListener('tema-degisti', dugmeGuncelle);

  function modDugmesiKur() {
    const cubuk = document.getElementById('anaSekmeler');
    if (!cubuk || document.getElementById('modDugme')) return;
    // Sol menü etiketlemede yalnızca simge gösterir (temalar.css); sekme adı ipucu olarak kalsın
    cubuk.querySelectorAll('.sekme').forEach(b => { if (!b.title) b.title = b.textContent.trim(); });
    // Ayrı sayfaya giden sekme (ör. AL Laboratuvarı, a[href]) gerçek bağlantıdır: index.html'in sekme işleyicisi
    // bunu bilinmeyen sekme sayıp Etiketleme'ye geçiriyor ve adresi ?tab=etiketleme yapıyordu; işleyiciyi kaldır.
    cubuk.querySelectorAll('a.sekme[href]').forEach(a => { a.onclick = null; });
    const d = document.createElement('button');
    d.id = 'modDugme'; d.type = 'button'; d.className = 'mod-dugme';
    d.addEventListener('click', () => modUygula(koyuMu() ? 'acik' : 'koyu'));
    cubuk.appendChild(d);
    dugmeGuncelle();
  }

  /* ------------------------------------------------ bölüm rayı */
  const slug = t => t.toLocaleLowerCase('tr').replace(/[^a-z0-9çğıöşü]+/g, '-').replace(/^-|-$/g, '');

  function panelHazirla(panel) {
    if (panel.dataset.hazir === '1' || panel.id === 'panel-etiketleme') return;
    const bolumler = [...panel.children].filter(el => el.tagName === 'SECTION' && !el.hidden);
    // v5.12.1: iki bölümlük sayfada ray 220 px yer kaplayıp yalnızca iki bağlantı gösteriyordu (Ayarlar); en az üç bölüm gerekir
    if (bolumler.length < 3) { panel.dataset.hazir = '1'; return; }
    const baslik = panel.querySelector('.sayfa-bas h1')?.textContent.trim() || '';
    const govde = document.createElement('div');
    govde.className = 'panel-govde';
    while (panel.firstChild) govde.appendChild(panel.firstChild);
    const ray = document.createElement('nav');
    ray.className = 'ray';
    ray.setAttribute('aria-label', 'Sayfa bölümleri');
    const ogeler = bolumler.map((b, i) => {
      const ad = b.dataset.ray || b.querySelector('h2')?.textContent.trim().replace(/^\d+\.\s*/, '') || `Bölüm ${i + 1}`;
      if (!b.id) b.id = `${panel.id.replace('panel-', '')}-${slug(ad) || i}`;
      return `<li><a href="#${b.id}">${ad}</a></li>`;
    });
    ray.innerHTML = `<p class="ray-baslik">Bu sayfada<b>${baslik}</b></p><ol>${ogeler.join('')}</ol>`;
    ray.addEventListener('click', e => {
      const a = e.target.closest('a[href^="#"]'); if (!a) return;
      e.preventDefault();
      document.getElementById(a.getAttribute('href').slice(1))?.scrollIntoView({ behavior: hareketAzalt.matches ? 'auto' : 'smooth', block: 'start' });
    });
    panel.append(ray, govde);
    panel.classList.add('rayli');
    panel.dataset.hazir = '1';
  }

  let kaydirici = null;   // aside (tam sayfalarda kaydırılan kutu)
  function rayGuncelle() {
    const panel = document.querySelector('#sayfaGovde.tam .panel.acik.rayli');
    if (!panel || !kaydirici) return;
    const ust = kaydirici.scrollTop, yuk = kaydirici.clientHeight, top = kaydirici.scrollHeight - yuk;
    panel.style.setProperty('--kaydir', Math.min(1, ust / 320).toFixed(3));
    const bolumler = [...panel.querySelectorAll('.panel-govde > section')].filter(el => !el.hidden);
    const li = [...panel.querySelectorAll('.ray li')];
    const cizgi = kaydirici.getBoundingClientRect().top + yuk * 0.35;
    let aktif = 0;
    bolumler.forEach((b, i) => { if (b.getBoundingClientRect().top <= cizgi) aktif = i; });
    if (top > 0 && ust >= top - 4) aktif = bolumler.length - 1;
    li.forEach((l, i) => { l.classList.toggle('aktif', i === aktif); l.classList.toggle('gecildi', i < aktif); });
    const ol = panel.querySelector('.ray ol');
    if (ol) ol.style.setProperty('--ilerleme', bolumler.length > 1 ? (aktif / (bolumler.length - 1)).toFixed(3) : 1);
  }

  /* ------------------------------------------------ belirme + sayma */
  function say(el) {
    const hedef = Number(el.dataset.sayi);
    if (!isFinite(hedef) || el.dataset.sayildi === '1') return;
    el.dataset.sayildi = '1';
    if (hareketAzalt.matches || hedef === 0) return;
    const metin = el.textContent, bas = performance.now(), sure = 900;
    const adim = t => {
      const k = Math.min(1, (t - bas) / sure), e = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(hedef * e).toLocaleString('tr-TR');
      if (k < 1) requestAnimationFrame(adim); else el.textContent = metin;
    };
    requestAnimationFrame(adim);
  }
  let gozcu = null;
  function gozcuKur() {
    if (gozcu || !('IntersectionObserver' in window)) return;
    gozcu = new IntersectionObserver(girdiler => {
      for (const g of girdiler) {
        if (!g.isIntersecting) continue;
        g.target.classList.add('gorundu');
        g.target.querySelectorAll('[data-sayi]').forEach(say);
        if (g.target.classList.contains('dagilim')) continue;
        g.target.querySelectorAll('.dagilim').forEach(d => d.classList.add('gorundu'));
      }
    }, { root: kaydirici, threshold: 0.12 });
  }
  function izle() {
    if (!gozcu) { document.querySelectorAll('.panel-govde > section').forEach(s => s.classList.add('gorundu')); return; }
    document.querySelectorAll('#sayfaGovde.tam .panel.acik .panel-govde > section').forEach(s => gozcu.observe(s));
    // Sonradan doldurulan içerik: bölüm zaten görünürse hemen say
    document.querySelectorAll('#sayfaGovde.tam .panel.acik .panel-govde > section.gorundu').forEach(s => {
      s.querySelectorAll('[data-sayi]').forEach(say);
      s.querySelectorAll('.dagilim').forEach(d => d.classList.add('gorundu'));
    });
  }

  /* ------------------------------------------------ tembel iframe */
  function gomuluKur() {
    document.querySelectorAll('details.gomulu[data-src]').forEach(d => {
      if (d.dataset.bagli) return;
      d.dataset.bagli = '1';
      d.addEventListener('toggle', () => {
        if (!d.open || d.dataset.yuklendi) return;
        d.dataset.yuklendi = '1';
        const f = document.createElement('iframe');
        f.src = d.dataset.src; f.title = d.querySelector('summary')?.textContent || 'Gömülü sayfa'; f.loading = 'lazy';
        d.querySelector('.gomulu-alan').appendChild(f);
      });
    });
  }

  /* ------------------------------------------------ sekme değişince */
  function sekmeyeGir() {
    const aktif = document.querySelector('#sayfaGovde.tam .panel.acik');
    if (!aktif) return;
    panelHazirla(aktif);
    if (kaydirici) kaydirici.scrollTop = 0;
    izle();
    requestAnimationFrame(rayGuncelle);
  }

  function kur() {
    kaydirici = document.querySelector('#sayfaGovde > aside');
    modDugmesiKur();
    gomuluKur();
    gozcuKur();
    if (kaydirici) kaydirici.addEventListener('scroll', () => requestAnimationFrame(rayGuncelle), { passive: true });
    window.addEventListener('resize', () => requestAnimationFrame(rayGuncelle));
    document.addEventListener('sekme-degisti', () => requestAnimationFrame(sekmeyeGir));
    document.addEventListener('icerik-guncellendi', () => requestAnimationFrame(izle));
    sekmeyeGir();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', kur); else kur();
})();
