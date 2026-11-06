// Ortak üst sekme çubuğu (v5.2): ana sekmeler (Kare Çıkarma gece B ile eklendi). Her sayfada aynı görünür.
// Ana sayfa (index.html) sekmeleri sayfa yenilemeden değiştirir; diğer sayfalar ilgili adrese gider.
(function () {
  const SEKMELER = [
    ['etiketleme', 'Etiketleme'], ['video', 'Video'], ['kare', 'Kare Çıkarma'], ['model', 'Model'],
    ['sahi', 'SAHI'],
    ['egitim', 'Eğitim'], ['rapor', 'Raporlar'],
    ['kilavuz', 'Kılavuz'], ['ayarlar', 'Ayarlar'],
    // Üçüncü öğe: ana sayfanın sekmesi değil, ayrı sayfa (gerçek bağlantı; SAYFA_SEC çağrılmaz)
    ['al-lab', 'AL Laboratuvarı', '/al-lab'],
  ];
  // Bağımsız sayfaların hangi sekmeye ait olduğu (aktif sekme doğru vurgulansın diye)
  const YOL_SEKME = {
    '/takip-onizleme': 'video', '/video-etiketle': 'video', '/video': 'video',
    '/video-araclari': 'video', '/rapor': 'rapor', '/kilavuz': 'kilavuz',
    '/rehber': 'kilavuz', '/modeller': 'model', '/modela': 'model', '/al-lab': 'al-lab',
  };
  const isaret = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
    + '<rect x="4.5" y="6.5" width="15" height="11" rx="1.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>'
    + '<circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/></svg>';

  // Paket 2: gömülü (iframe) modda üst menüyü gizle — sayfa kendi içinde açılmış gibi görünsün
  const GOMULU = new URLSearchParams(location.search).get('embed') === '1';
  if (GOMULU) {
    document.addEventListener('DOMContentLoaded', () => {
      const n = document.getElementById('menu');
      if (n) n.style.display = 'none';
      document.body.style.paddingTop = '0';
    });
  }

  function kur() {
    const n = document.getElementById('menu');
    if (!n) return;
    const anaSayfa = document.body.dataset.anaSayfa === '1';
    let aktif = n.dataset.aktif || YOL_SEKME[location.pathname];
    if (anaSayfa) {
      const q = new URLSearchParams(location.search).get('tab') || (location.hash || '').replace('#', '');
      aktif = q || 'etiketleme';
    }
    if (!aktif) aktif = YOL_SEKME[location.pathname] || '';
    n.classList.add('ust-menu');
    n.setAttribute('aria-label', 'Ana sekmeler');
    n.innerHTML = '<a class="marka" href="/">' + isaret + 'Etiketleyici</a>'
      + SEKMELER.map(([t, ad, yol]) => '<a class="git" data-sekme="' + t + '" href="' + (yol || '/?tab=' + t) + '"'
          + (yol ? ' data-sayfa="1"' : '')
          + (t === aktif ? ' aria-current="page"' : '') + '>' + ad + '</a>').join('')
      + '<span class="bosluk"></span><span class="surum" id="menuSurum"></span>';
    if (anaSayfa) {
      n.querySelectorAll('[data-sekme]:not([data-sayfa])').forEach(a => a.addEventListener('click', e => {
        e.preventDefault();
        if (typeof window.SAYFA_SEC === 'function') window.SAYFA_SEC(a.dataset.sekme);
      }));
    }
    fetch('/api/surum').then(r => (r.ok ? r.json() : null)).then(j => {
      if (j) { const s = document.getElementById('menuSurum'); if (s) { s.textContent = 'v' + j.surum; s.title = 'Çalışan kod: ' + j.kod_klasoru; } }
    }).catch(() => {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', kur); else kur();
})();
