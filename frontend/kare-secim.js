/* Kare Çıkarma sayfasındaki kare seçimi (video VM.video'dan gelir): ayrı durum/poll döngüsü; eski video etiketleme handler'larına dokunmaz. */
(() => {
  const panel = document.getElementById('kareSecimPanel');
  if (!panel) return;
  const $ = id => document.getElementById(id);
  const durum = { bilgi: null, id: null, timer: null, basliyor: false, sira: 0 };
  const alanlar = [...panel.querySelectorAll('[data-ks]')];
  // Video paneline ek seçenekler; etiketleme ekranının HTML'i değişmez.
  $('ksVektor').add(new Option('Aktif YOLO (SPPF-GAP)', 'yolo'));
  $('ksKume').add(new Option('TypiClust (tipik sahne)', 'tipik'));
  $('ksKume').add(new Option('ProbCover (kapsama)', 'kapsama'));
  for (const [ad, baslik, aciklama, not] of [
    ['tipik', 'Tipik seç', 'Az etiketli sahne gruplarından tipik kareler seçer.', 'Aktif model gerekir; tipiklik sahne benzerliğini ölçer.'],
    ['kapsama', 'Kapsama seç', 'Etiketli karelerin kapsamadığı sahneleri seçer.', 'Aktif model gerekir; etiketlenmiş sahneleri karşılaştırır.'],
    ['ppal', 'PPAL seç', 'Kararsız kare havuzundan örnekler seçer.', 'Aktif model gerekir; seçim modelin kararsızlığına dayanır.']]) {
    const kart = panel.querySelector('.ks-yontem').cloneNode(true);
    const btn = kart.querySelector('[data-ks-yontem]');
    btn.dataset.ksYontem = ad;
    btn.textContent = baslik;
    kart.querySelector('em').textContent = aciklama;
    kart.querySelector('.ks-oneri').textContent = not;
    panel.querySelectorAll('.ks-yontemler')[1].append(kart);
  }
  const dugmeler = [...panel.querySelectorAll('[data-ks-yontem]')];
  const modelli = ['akilli', 'celisen', 'az_sinif', 'tipik', 'kapsama', 'ppal'];
  async function istek(url, veri) {
    const r = await fetch(url, veri === undefined ? {} : { method: 'POST', headers: {'Content-Type':'application/json'}, body:JSON.stringify(veri) });
    const j = await r.json();
    if (!r.ok) { const e = new Error(j.error || 'İşlem başarısız.'); e.status = r.status; throw e; }
    return j;
  }
  function ayarlar() {
    return Object.fromEntries(alanlar.map(el => [el.dataset.ks, el.type === 'number' ? Number(el.value) : el.value]));
  }
  function guncelle() {
    const b = durum.bilgi, a = ayarlar(), p = b?.paketler || {};
    const calisiyor = !!durum.id || durum.basliyor;
    $('ksAyarlar').disabled = calisiyor;
    $('ksIptal').hidden = !durum.id;
    for (const btn of dugmeler) {
      let neden = '', eksik = '';
      const y = btn.dataset.ksYontem;
      if (modelli.includes(y) && !b?.model) neden = 'Önce bir model eğit ya da ekle';
      if (y === 'cesitli' && b) {
        const modul = a.vektor_model === 'dinov2' ? 'transformers' : 'open_clip';
        const paket = modul === 'open_clip' ? 'open_clip_torch' : modul;
        const paketler = [];
        if (a.vektor_model !== 'yolo' && !p[modul]) paketler.push(paket);
        if (a.vektor_model === 'yolo' && !b.model) neden = 'Önce bir model eğit ya da ekle';
        if (paketler.length) eksik = neden = 'Kurulu değil: pip install ' + paketler.join(' ');
      }
      if (!neden && (!b || !VM.video)) neden = 'Önce bir video seç.';
      if (!neden && !VM.veri?.configured) neden = 'Önce veri kaynağını seç ve uygula.';
      if (!neden && (calisiyor || b?.mesgul)) neden = 'İşlem sürüyor: ' + (b?.mesgul || 'kare seçimi');
      btn.disabled = !!neden;
      btn.parentElement.title = neden;
      btn.parentElement.setAttribute('aria-label', neden || btn.textContent);
      btn.closest('.ks-yontem').querySelector('.ks-eksik').textContent = eksik;
    }
    $('ksTemsilci').disabled = calisiyor || a.kumeleme !== 'kmeans';
    const s = b?.sahi;
    $('ksModelBilgi').textContent = b ? 'Aktif model: ' + (b.model?.ad || 'yok — kareler etiketsiz eklenecek') +
      (b.model ? ' · SAHI: ' + (a.sahi === 'otomatik' ? (s?.acik ? 'otomatik açık' : 'otomatik kapalı') : (a.sahi === 'acik' ? 'elle açık' : 'elle kapalı')) : '') : '';
    $('ksSahiUyari').textContent = b?.model ? s?.uyari || '' : '';
    $('ksSahiUyari').hidden = !b?.model || !s?.uyari;
  }
  async function bilgi() {
    const sira = ++durum.sira;
    try {
      const b = await istek('/api/video/kare_secim/bilgi');
      if (sira !== durum.sira) return;
      durum.bilgi = b;
      if (b.calisan && !durum.id) { durum.id = b.calisan; izle(); }
      guncelle();
    } catch (e) { if (e.status !== 403) $('ksDurum').textContent = e.message; }
  }
  function sure(sn) { return sn == null ? 'hesaplanıyor' : Math.ceil(sn / 60) + ' dk'; }
  async function izle() {
    if (!durum.id) return;
    clearTimeout(durum.timer);
    try {
      const d = await istek('/api/video/kare_secim/' + encodeURIComponent(durum.id) + '/durum');
      const p = d.ilerleme || {};
      $('ksIlerleme').hidden = false;
      if (p.yuzde == null) $('ksIlerleme').removeAttribute('value');
      else $('ksIlerleme').value = p.yuzde;
      $('ksDurum').textContent = (p.asama || 'Başlatılıyor') + (p.yuzde == null ? '' : ' · %' + p.yuzde) + ' · kalan yaklaşık ' + sure(p.kalan_sn);
      if (!d.calisiyor && d.sonuc) {
        $('ksDurum').textContent = d.sonuc.mesaj + ' Projeye eklenen: ' + d.alinan + '. Kayıt: ' + d.gunluk;
        $('ksIlerleme').hidden = true;
        durum.id = null;
        await bilgi();
        if (typeof bilgiYukle === 'function') await bilgiYukle();
        return;
      }
    } catch (e) {
      $('ksDurum').textContent = 'Durum alınamadı: ' + e.message;
      if (e.status === 404) { durum.id = null; guncelle(); return; }
    }
    durum.timer = setTimeout(izle, 1000);
  }
  dugmeler.forEach(btn => btn.addEventListener('click', async () => {
    if (durum.id || durum.basliyor || !VM.video) return;
    if (alanlar.some(el => !el.checkValidity())) { alanlar.find(el => !el.checkValidity()).reportValidity(); return; }
    durum.basliyor = true; guncelle();
    $('ksDurum').textContent = 'Kare seçimi başlatılıyor…';
    try {
      const r = await istek('/api/video/' + encodeURIComponent(VM.video.id) + '/kare_secim/baslat', {yontem:btn.dataset.ksYontem, ayar:ayarlar()});
      durum.id = r.id; izle();
    } catch (e) { $('ksDurum').textContent = e.message; }
    finally { durum.basliyor = false; guncelle(); }
  }));
  $('ksIptal').addEventListener('click', async () => {
    if (!durum.id) return;
    try {
      await istek('/api/video/kare_secim/' + encodeURIComponent(durum.id) + '/iptal', {});
      $('ksDurum').textContent = 'İptal istendi; işlenmekte olan kare tamamlanınca duracak.';
    } catch (e) { $('ksDurum').textContent = e.message; }
  });
  panel.addEventListener('change', guncelle);
  document.addEventListener('video-secildi', bilgi);
  document.addEventListener('aktif-model-degisti', bilgi);
  document.addEventListener('sekme-degisti', e => { if (e.detail === 'kare') bilgi(); });
  // Başka GPU işi bittikten sonra düğmeler sayfayı yenilemeden açılır.
  setInterval(() => { if (panel.closest('.panel')?.classList.contains('acik') && !durum.id) bilgi(); else guncelle(); }, 4000);
  bilgi();
})();
