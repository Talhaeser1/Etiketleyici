/* Kare Çıkarma sayfası: başlık ve video seçimi, yöntem kartı ekleri, canlı demo tezgâhı, kaynakça.
   Demolar /api/kare_demo/* uçlarını kullanır; hepsi salt okunurdur, hiçbir dosya yazılmaz.
   İş başlatma ve durum izleme kare-secim.js'te kalır (bu dosya ona dokunmaz). */
(() => {
  const panel = document.getElementById('panel-kare');
  if (!panel) return;
  const $ = id => document.getElementById(id);
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const sayi = (n, b = 0) => Number(n).toLocaleString('tr-TR', { minimumFractionDigits: b, maximumFractionDigits: b });
  const kucuk = ad => '/api/kare_demo/kucuk/' + encodeURIComponent(ad);
  const kisa = ad => String(ad).replace(/\.[^.]+$/, '').split(/[_-]/).pop();

  /* ------------------------------------------------------------ ortak düğme geri bildirimi (A3: dugmeIsle)
     Sayfadaki `data-geri-bildirim` taşıyan düğme ve bağlantılar buradan bağlanır. Bağlantıda varsayılan
     gezinme durdurulur (href erişilebilirlik için kalır), işi verilen eylem yapar. Aynı öğe iki kez bağlanmaz. */
  function bagla(d, is, sec = {}) {
    if (!d || d.dataset.geriBagli) return d;
    d.dataset.geriBagli = '1';
    if (d.tagName === 'A') d.addEventListener('click', e => e.preventDefault());
    if (typeof window.dugmeIsle === 'function') window.dugmeIsle(d, is, sec);
    return d;
  }
  const gec = sekme => { if (typeof window.SAYFA_SEC === 'function') window.SAYFA_SEC(sekme); };
  // Sayfa değişince düğme görünmez olur: geri bildirim okunabilsin diye kısa bir an beklenir.
  function gecBagla(d, sekme) {
    if (!d) return;
    d.removeAttribute('data-sekme-git');   // sayfa içi gezinme artık dugmeIsle eyleminde
    bagla(d, () => new Promise(r => setTimeout(() => { gec(sekme); r(true); }, 150)),
      { yukleniyor: 'Geçiliyor…', basarili: 'Açıldı', mesaj: false });
  }

  /* ------------------------------------------------------------ kaynakça (yalnız doğrulanmış bağlantılar) */
  const KAYNAK = {
    laplace: { metin: 'J. L. Pech-Pacheco, G. Cristóbal, J. Chamorro-Martínez, J. Fernández-Valdivia, “Diatom autofocusing in brightfield microscopy: a comparative study”, ICPR 2000.', url: 'https://produccioncientifica.ugr.es/documentos/640d45344531f424f8822f22', tur: 'bildiri' },
    dhash: { metin: 'N. Krawetz, “Kind of Like That”, The Hacker Factor Blog, 2013.', url: 'https://www.hackerfactor.com/blog/index.php?/archives/529-Kind-of-Like-That.html', tur: 'blog yazısı' },
    dinov2: { metin: 'Oquab vd., “DINOv2: Learning Robust Visual Features without Supervision”, 2023.', url: 'https://arxiv.org/abs/2304.07193', tur: 'makale' },
    clip: { metin: 'Radford vd., “Learning Transferable Visual Models From Natural Language Supervision” (CLIP), 2021.', url: 'https://arxiv.org/abs/2103.00020', tur: 'makale' },
    coreset: { metin: 'O. Sener, S. Savarese, “Active Learning for Convolutional Neural Networks: A Core-Set Approach”, ICLR 2018.', url: 'https://arxiv.org/abs/1708.00489', tur: 'makale' },
    badge: { metin: 'Ash vd., “Deep Batch Active Learning by Diverse, Uncertain Gradient Lower Bounds” (BADGE), ICLR 2020.', url: 'https://arxiv.org/abs/1906.03671', tur: 'makale' },
    ppal: { metin: '“Plug and Play Active Learning for Object Detection” (PPAL), arXiv 2211.11612.', url: 'https://arxiv.org/abs/2211.11612', tur: 'makale' },
    zamansal: { metin: '“Temporal Coherence for Active Learning in Videos”, arXiv 1908.11757.', url: 'https://arxiv.org/abs/1908.11757', tur: 'makale' },
    aldet: { metin: '“Active Learning for Deep Detection Neural Networks”, arXiv 1911.09168.', url: 'https://arxiv.org/abs/1911.09168', tur: 'makale' },
    sinif: { metin: '“Box-Level Class-Balanced Sampling” (nesne tespitinde sınıf dengeleme), arXiv 2508.17849.', url: 'https://arxiv.org/abs/2508.17849', tur: 'makale' },
    sahi: { metin: 'Akyon vd., “Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection” (SAHI), ICIP 2022.', url: 'https://arxiv.org/abs/2202.06934', tur: 'makale' },
  };
  const KAYNAK_SIRA = Object.keys(KAYNAK);
  const atif = anahtarlar => [...anahtarlar].sort((a, b) => KAYNAK_SIRA.indexOf(a) - KAYNAK_SIRA.indexOf(b)).map(k => `<a href="#kaynak-${k}" aria-label="Kaynak ${KAYNAK_SIRA.indexOf(k) + 1}: ${esc(KAYNAK[k].tur)}">[${KAYNAK_SIRA.indexOf(k) + 1}]</a>`).join(' ');

  /* ------------------------------------------------------------ yöntem kartlarına eklenenler */
  const YONTEM = {
    cesitli: { zaman: 'İlk kez etiketlemeye başlarken, henüz model yokken.', kaynak: ['dinov2', 'clip', 'coreset'], demo: 'cesitli' },
    bulanik: { zaman: 'Hareket ya da odak kaybıyla bulanıklaşmış kareleri atmak istediğinde.', kaynak: ['laplace'], demo: 'keskinlik' },
    tekrar: { zaman: 'Birbirine çok benzeyen kareleri tekrar etiketlememek istediğinde.', kaynak: ['dhash'], demo: 'dhash' },
    esit: { zaman: 'Videoyu baştan sona, her bölümünden eşit örnekle tanımak istediğinde.', kaynak: ['laplace'], demo: 'esit' },
    akilli: { zaman: 'Bir model eğittikten sonra, her yeni etiketleme turunda.', kaynak: ['ppal', 'badge', 'coreset', 'aldet'], demo: 'akilli' },
    celisen: { zaman: 'Model bir nesneyi bir karede bulup hemen yanındaki karede kaçırıyorsa.', kaynak: ['zamansal'], demo: 'celiski' },
    az_sinif: { zaman: 'Bir sınıf (ör. taşıt) diğerlerinden çok daha az etiketlendiyse.', kaynak: ['sinif'], demo: null },
  };

  const DEMO = {
    keskinlik: { ad: 'Keskinlik', fiil: 'Bulanıklığı artır', ciz: keskinlikDemo },
    dhash: { ad: 'Parmak izi (dHash)', fiil: 'İki kareyi karşılaştır', ciz: dhashDemo },
    esit: { ad: 'Eşit pencere', fiil: 'Videoyu pencerelere böl', ciz: esitDemo },
    cesitli: { ad: 'Çeşitli seç', fiil: 'Kareleri grupla', ciz: cesitliDemo },
    akilli: { ad: 'Akıllı seç', fiil: 'Ağırlıkları değiştir', ciz: akilliDemo },
    celiski: { ad: 'Çelişenler', fiil: 'Bir kutuyu gizle', ciz: celiskiDemo },
    sahi: { ad: 'SAHI', fiil: 'Kareyi parçalara böl', ciz: sahiDemo },
  };

  function kartlariZenginlestir() {
    panel.querySelectorAll('.ks-yontem').forEach(kart => {
      const y = kart.querySelector('[data-ks-yontem]')?.dataset.ksYontem;
      const b = YONTEM[y];
      if (!b || kart.querySelector('.kc-zaman')) return;
      const aciklama = kart.querySelector('p');
      aciklama.insertAdjacentHTML('afterend', `<p class="kc-zaman"><b>Ne zaman seçmeliyim?</b> ${esc(b.zaman)}</p>`);
      const alt = document.createElement('div');
      alt.className = 'kc-kart-alt';
      alt.innerHTML = (b.demo ? `<button class="btn kc-demo-ac" type="button" data-demo="${b.demo}" aria-controls="kcTezgah" data-geri-bildirim>${esc(DEMO[b.demo].fiil)}</button>` : '')
        + `<span class="kc-atif">Kaynak ${atif(b.kaynak)}</span>`;
      kart.querySelector('.ks-eksik').before(alt);
      bagla(alt.querySelector('.kc-demo-ac'), () => demoAc(b.demo, true),
        { yukleniyor: 'Hazırlanıyor…', basarili: 'Hazır', mesaj: false });
    });
  }

  /* ------------------------------------------------------------ başlık, video seçimi, kaynakça */
  function ustKur() {
    $('kcUst').innerHTML = `
      <div class="sayfa-bas"><div><h1>Kare Çıkarma</h1>
        <p>Bir videoda binlerce kare olur; hepsini etiketlemek gerekmez. Bu sayfa hangi karelerin etiketlemeye değer olduğunu seçer.
        Her yöntemin yanında, veri setindeki gerçek karelerle çalışan küçük bir deneme var.</p></div></div>
      <div class="kc-video">
        <div class="alan"><label for="kcVideoSec">Video</label>
          <select id="kcVideoSec"><option value="">Video seçilmedi</option></select></div>
        <p class="kucuk" id="kcVideoBilgi" aria-live="polite">Video sekmesinde açtığın son videolar burada listelenir.</p>
        <a class="btn" id="kcVideoGit" href="?tab=video" data-sekme-git="video" data-geri-bildirim>Video sekmesinde yeni video aç</a>
      </div>`;
    gecBagla($('kcVideoGit'), 'video');
    $('kcVideoSec').addEventListener('change', () => {
      const meta = VIDEOLAR.find(v => v.id === $('kcVideoSec').value);
      if (meta && typeof vmVideoGoster === 'function') vmVideoGoster(meta);
    });
  }

  let VIDEOLAR = [];
  async function videolariYukle() {
    try {
      const r = await fetch('/api/video/bilgi');
      if (!r.ok) return;
      VIDEOLAR = ((await r.json()).testler || []).filter(v => v && v.id);
      const sec = $('kcVideoSec');
      sec.innerHTML = '<option value="">Video seçilmedi</option>'
        + VIDEOLAR.map(v => `<option value="${esc(v.id)}">${esc(v.ad || v.id)}</option>`).join('');
      videoGoster();
    } catch (e) { /* liste olmadan da sayfa çalışır */ }
  }

  function videoGoster() {
    const v = typeof VM !== 'undefined' ? VM.video : null;
    const sec = $('kcVideoSec');
    if (v && !VIDEOLAR.some(x => x.id === v.id)) {
      VIDEOLAR.unshift(v);
      sec.insertAdjacentHTML('beforeend', `<option value="${esc(v.id)}">${esc(v.ad || v.id)}</option>`);
    }
    sec.value = v ? v.id : '';
    $('kcVideoBilgi').textContent = v
      ? `${v.kare ?? '?'} kare · ${v.W ?? '?'}×${v.H ?? '?'} · ${v.fps ?? '?'} fps. Seçim bu videodan yapılır.`
      : 'Önce bir video seç; kare seçim düğmeleri o zaman açılır.';
  }

  function kaynaklarKur() {
    $('kcKaynaklar').innerHTML = `<section class="blok tek-sutun" data-ray="Kaynaklar" id="kcKaynakBolum">
      <div class="blok-bas"><h2>Kaynaklar</h2><p>Yöntemlerin dayandığı çalışmalar. Uygulamadaki hâlleri sadeleştirilmiştir;
      makalelerin birebir uygulaması değildir.</p></div>
      <div class="blok-icerik"><ol class="kc-kaynaklar">${KAYNAK_SIRA.map(k => `<li id="kaynak-${k}">${esc(KAYNAK[k].metin)}
        <span class="kc-tur">${esc(KAYNAK[k].tur)}</span> <a href="${esc(KAYNAK[k].url)}" target="_blank" rel="noopener">Kaynağı aç</a></li>`).join('')}</ol></div>
    </section>`;
  }

  /* ------------------------------------------------------------ tezgâh */
  const onbellek = new Map();
  function al(url) {
    if (!onbellek.has(url)) {
      onbellek.set(url, fetch(url).then(async r => {
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { onbellek.delete(url); const e = new Error(j.error || 'Demo verisi alınamadı.'); e.bos = !!j.bos; throw e; }
        return j;
      }));
    }
    return onbellek.get(url);
  }
  const durum = { demo: 'keskinlik', jeton: 0 };

  function tezgahKur() {
    const ad = Object.keys(DEMO);
    $('kcTezgah').innerHTML = `<div class="kc-tezgah">
      <div class="kc-tezgah-bas"><h3>Demo tezgâhı</h3>
        <p>Her yöntemi veri setindeki gerçek karelerle dene. Burada yaptığın hiçbir şey dosyalarına yazılmaz.</p></div>
      <div class="kc-tezgah-govde">
        <div class="kc-sekmeler" role="tablist" aria-label="Canlı demolar" aria-orientation="vertical">
          ${ad.map(k => `<button type="button" role="tab" id="kcSekme-${k}" data-demo="${k}" aria-controls="kcSahne" aria-selected="false" tabindex="-1">${esc(DEMO[k].ad)}</button>`).join('')}
        </div>
        <div class="kc-sahne-alan" id="kcSahne" role="tabpanel" tabindex="0"></div>
      </div></div>`;
    const liste = $('kcTezgah').querySelector('.kc-sekmeler');
    liste.addEventListener('click', e => { const b = e.target.closest('[data-demo]'); if (b) demoAc(b.dataset.demo); });
    liste.addEventListener('keydown', e => {
      const i = ad.indexOf(durum.demo);
      const yon = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      const hedef = yon ? ad[(i + yon + ad.length) % ad.length] : e.key === 'Home' ? ad[0] : e.key === 'End' ? ad.at(-1) : null;
      if (!hedef) return;
      e.preventDefault();
      demoAc(hedef);
      $('kcSekme-' + hedef).focus();
    });
  }

  async function demoAc(ad, kaydir) {
    durum.demo = ad;
    const jeton = ++durum.jeton;
    $('kcTezgah').querySelectorAll('[role=tab]').forEach(b => {
      const secili = b.dataset.demo === ad;
      b.setAttribute('aria-selected', String(secili));
      b.tabIndex = secili ? 0 : -1;
    });
    const sahne = $('kcSahne');
    sahne.setAttribute('aria-labelledby', 'kcSekme-' + ad);
    sahne.setAttribute('aria-busy', 'true');
    sahne.innerHTML = '<p class="kc-yukleniyor">Demo hazırlanıyor…</p>';
    if (kaydir) $('kcTezgah').scrollIntoView({ behavior: hareketAzMi() ? 'auto' : 'smooth', block: 'start' });
    try {
      const v = await al('/api/kare_demo/veri');
      if (jeton !== durum.jeton) return;
      if (!v.var) return bos(sahne, v.mesaj || 'Önce bir veri seti aç.', true);
      await DEMO[ad].ciz(sahne, v, () => jeton === durum.jeton);
    } catch (e) {
      if (jeton === durum.jeton) bos(sahne, e.message, e.bos);
    } finally {
      if (jeton === durum.jeton) sahne.removeAttribute('aria-busy');
    }
  }
  const hareketAzMi = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function bos(sahne, mesaj, veriYok) {
    sahne.innerHTML = `<div class="bos-durum">${esc(mesaj)}${veriYok
      ? '<div class="btns"><a class="btn" href="?tab=etiketleme" data-sekme-git="etiketleme" data-geri-bildirim>Veri klasörünü seç</a></div>' : ''}</div>`;
    gecBagla(sahne.querySelector('a[data-geri-bildirim]'), 'etiketleme');
  }

  // Ortak parçalar: kaydırıcı satırı ve canlı ölçü kutusu
  const kaydirici = (id, etiket, min, max, adim, deger) => `<div class="kc-kaydirici">
      <label for="${id}">${etiket}</label>
      <input type="range" id="${id}" min="${min}" max="${max}" step="${adim}" value="${deger}">
      <output for="${id}" id="${id}Deger"></output></div>`;
  const olcu = (id, etiket) => `<div class="olcu"><b id="${id}">–</b><span>${etiket}</span></div>`;
  const resimSvg = (ad, W, H, ic = '', etiket = '', bakis = `0 0 ${W} ${H}`) => `<svg class="kc-resim" viewBox="${bakis}" role="img" aria-label="${esc(etiket)}">
      <image href="${kucuk(ad)}" width="${W}" height="${H}" preserveAspectRatio="none"/>${ic}</svg>`;

  /* --- Keskinlik (Bulanık ele) */
  async function keskinlikDemo(s, v, gecerli) {
    const o = [...v.ornekler].sort((a, b) => b.k - a.k)[0];
    const d = await al('/api/kare_demo/keskinlik/' + encodeURIComponent(o.ad));
    if (!gecerli()) return;
    const sv = d.seviyeler, enCok = sv[0].varyans || 1;
    s.innerHTML = `<p class="kc-giris"><b>Laplace varyansı</b>, resimdeki kenarların ne kadar keskin olduğunu ölçen tek bir sayıdır:
        kenar bulan bir filtrenin çıktısı ne kadar dalgalıysa sayı o kadar büyük olur. Bulanık karede kenarlar yumuşar, sayı düşer.
        <b>Bulanık ele</b> videodaki en düşük puanlı %10'u atar.</p>
      <div class="kc-sahne kc-ikili">
        <figure><img src="${kucuk(o.ad)}" alt="Örnek karenin net hâli" width="320"><figcaption>Net hâli · ${sayi(sv[0].varyans)}</figcaption></figure>
        <figure><img src="${kucuk(o.ad)}" alt="Aynı karenin bulanıklaştırılmış hâli" width="320" id="kcKesResim"><figcaption id="kcKesAlt"></figcaption></figure>
      </div>
      ${kaydirici('kcKes', 'Bulanıklık', 0, sv.length - 1, 1, 3)}
      <div class="olculer kc-olculer">${olcu('kcKesSayi', 'Laplace varyansı (sağdaki)')}${olcu('kcKesOran', 'Net hâline göre kalan')}</div>
      <svg class="kc-cubuk" viewBox="0 0 ${sv.length * 40} 90" role="img" aria-label="Bulanıklık arttıkça Laplace varyansı">
        ${sv.map((x, i) => `<rect data-i="${i}" x="${i * 40 + 6}" y="${86 - 80 * x.varyans / enCok}" width="28" height="${Math.max(1, 80 * x.varyans / enCok)}" rx="3"/>`).join('')}</svg>
      <p class="kucuk">Ölçüm, ekrandaki 320 px küçük resimde yapıldı. Uygulama kareleri 640 px'te ölçer (bu karede ${sayi(d.olcum_640)});
        ölçek değişince sayı da değişir, bu yüzden kareler hep aynı ölçekte karşılaştırılır.</p>`;
    const kay = $('kcKes');
    const guncelle = () => {
      const x = sv[+kay.value];
      const img = $('kcKesResim');
      img.style.setProperty('--bulanik', (x.sigma * (img.clientWidth || 320) / 320).toFixed(2) + 'px');
      $('kcKesSayi').textContent = sayi(x.varyans);
      $('kcKesOran').textContent = '%' + sayi(100 * x.varyans / enCok);
      $('kcKesAlt').textContent = x.sigma ? `Bulanık (Gauss σ = ${sayi(x.sigma, 2)} px)` : 'Bulanıklık yok';
      $('kcKesDeger').textContent = 'σ ' + sayi(x.sigma, 2);
      kay.setAttribute('aria-valuetext', `sigma ${sayi(x.sigma, 2)} piksel, varyans ${sayi(x.varyans)}`);
      s.querySelectorAll('.kc-cubuk rect').forEach(r => r.classList.toggle('secili', +r.dataset.i === +kay.value));
    };
    kay.addEventListener('input', guncelle);
    guncelle();
  }

  /* --- dHash (Tekrar at) */
  async function dhashDemo(s, v, gecerli) {
    const ornek = v.ornekler;
    const a = ornek[Math.min(2, ornek.length - 1)].ad;
    s.innerHTML = `<p class="kc-giris">Her kare için 64 küçük işaret çıkarılır; işaretler az değiştiyse kareler benzer sayılır.</p>
      <div class="alan kc-sec"><label for="kcHashB">Karşılaştırılacak kare</label><select id="kcHashB">
        ${ornek.map((o, i) => `<option value="${esc(o.ad)}">${i === 2 ? 'Aynı kare' : esc(kisa(o.ad))}</option>`).join('')}</select></div>
      <div class="kc-sahne kc-ikili" id="kcHashSahne"></div>
      ${kaydirici('kcHashEsik', 'Benzerlik eşiği (bit)', 0, 64, 1, 6)}
      <p class="kc-hash-sonuc" id="kcHashKarar" aria-live="polite"><b>–</b></p>
      <p class="kucuk">Uygulamanın normal eşiği 6 bittir: fark 6'dan azsa kareler aynı sayılır.</p>`;
    const sec = $('kcHashB');
    sec.value = ornek[Math.min(3, ornek.length - 1)].ad;
    let son = null;
    const karar = () => {
      if (!son) return;
      const esik = +$('kcHashEsik').value;
      $('kcHashEsikDeger').textContent = esik;
      const ayni = son.fark < esik;
      const k = $('kcHashKarar');
      k.classList.toggle('ayni', ayni);
      k.querySelector('b').textContent = `${son.fark} bit farklı → ${ayni ? 'AYNI kare sayılır' : 'FARKLI kare'}`;
    };
    const yukle = async () => {
      const d = await al(`/api/kare_demo/dhash?a=${encodeURIComponent(a)}&b=${encodeURIComponent(sec.value)}`);
      if (!gecerli()) return;
      son = d;
      $('kcHashSahne').innerHTML = [d.a, d.b].map((x, i) => `<figure>
          <img src="${kucuk(x.ad)}" alt="${i ? 'İkinci' : 'Birinci'} kare" width="320">
          <div class="kc-hash-satir"><span>8×8 parmak izi</span>${bitIzgara(x.bitler, i ? d.a.bitler : d.b.bitler)}</div>
          <figcaption>${i ? 'İkinci' : 'Birinci'} kare · ${esc(kisa(x.ad))}</figcaption></figure>`).join('');
      karar();
    };
    sec.addEventListener('change', () => yukle().catch(e => bos(s, e.message)));
    $('kcHashEsik').addEventListener('input', karar);
    await yukle();
  }
  const griIzgara = g => `<svg class="kc-izgara" viewBox="0 0 9 8" role="img" aria-label="9×8 gri küçük resim">${g.map((satir, y) => satir.map((x, i) =>
    `<rect x="${i}" y="${y}" width="1" height="1" fill="rgb(${x},${x},${x})"/>`).join('')).join('')}</svg>`;
  const bitIzgara = (bit, karsi) => `<svg class="kc-izgara kc-bitler" viewBox="0 0 8 8" role="img" aria-label="64 bitlik parmak izi${karsi ? ', farklı bitler işaretli' : ''}">${bit.map((b, i) =>
    `<rect x="${i % 8 + .08}" y="${Math.floor(i / 8) + .08}" width=".84" height=".84" rx=".12" class="${b ? 'bir' : 'sifir'}${karsi && karsi[i] !== b ? ' fark' : ''}"/>`).join('')}</svg>`;

  /* --- Eşit pencere */
  async function esitDemo(s, v, gecerli) {
    const d = await al('/api/kare_demo/pencere');
    if (!gecerli()) return;
    const n = d.kareler.length, enCok = Math.max(...d.kareler.map(k => k.k), 1), butceler = Object.keys(d.secimler).map(Number);
    s.innerHTML = `<p class="kc-giris"><b>Eşit pencere</b>, videonun süresini kaç kare istiyorsan o kadar eşit parçaya (pencereye) böler
        ve her pencereden en keskin kareyi alır. Böylece videonun başından da sonundan da kare gelir. Aşağıda veri setinden
        ${n} örnek kare zaman sırasıyla diziliyor; çubuk boyu karenin keskinliği.</p>
      <div class="kc-sahne"><svg class="kc-zaman" id="kcEsitSvg" viewBox="0 0 ${n * 20} 120" role="img" aria-label="Zaman çizgisi ve pencereler"></svg></div>
      ${kaydirici('kcEsit', 'Kaç kare istiyorsun', 1, butceler.at(-1), 1, Math.min(6, butceler.at(-1)))}
      <div class="kc-seridi" id="kcEsitSecilen"></div>`;
    const kay = $('kcEsit');
    const ciz = () => {
      const b = d.secimler[kay.value];
      const secili = new Set(b.secilen);
      $('kcEsitDeger').textContent = kay.value;
      kay.setAttribute('aria-valuetext', `${kay.value} pencere, ${b.secilen.length} kare seçildi`);
      $('kcEsitSvg').innerHTML = b.pencereler.map(([ilk, son], i) =>
        `<rect class="kc-pencere${i % 2 ? ' tek' : ''}" x="${ilk * 20}" y="0" width="${(son - ilk + 1) * 20}" height="120"/>`).join('')
        + d.kareler.map((k, i) => `<rect class="kc-kare${secili.has(i) ? ' secili' : ''}" x="${i * 20 + 4}" y="${112 - 96 * k.k / enCok}" width="12" height="${96 * k.k / enCok}" rx="2"><title>${esc(k.ad)} · keskinlik ${sayi(k.k)}</title></rect>`).join('');
      $('kcEsitSecilen').innerHTML = b.secilen.map((i, j) => `<figure><img src="${kucuk(d.kareler[i].ad)}" alt="Pencere ${j + 1} için seçilen kare" width="160"><figcaption>Pencere ${j + 1} · ${sayi(d.kareler[i].k)}</figcaption></figure>`).join('');
    };
    kay.addEventListener('input', ciz);
    ciz();
  }

  /* --- Çeşitli seç: 2B nokta bulutu + tarayıcıda k-means */
  async function vektorAl(s) {
    s.innerHTML = '<p class="kc-yukleniyor">Kareler inceleniyor. Aktif model varsa ilk açılış 10–20 saniye sürebilir…</p>';
    return al('/api/kare_demo/vektor');
  }
  function gommeNotu(d) {
    const temel = d.tur === 'yolo'
      ? `Gömme (bir kareyi özetleyen sayı listesi): aktif modelin (${esc(d.model)}) SPPF katmanından ${d.boyut} sayı, PCA ile 2 boyuta indirildi.`
      : 'Aktif model yok ya da çalıştırılamadı: gömme yerine kaba bir renk histogramı kullanıldı. Benzer renkli kareler yan yana düşer.';
    return temel + (d.hata ? ' Not: ' + esc(d.hata) : '');
  }
  async function cesitliDemo(s, v, gecerli) {
    const d = await vektorAl(s);
    if (!gecerli()) return;
    const p = d.noktalar;
    if (p.length < 3) return bos(s, 'Bu demo için en az 3 örnek kare gerekir.');
    s.innerHTML = `<p class="kc-giris"><b>Çeşitli seç</b>, birbirine benzeyen kareleri aynı gruba (kümeye) koyar ve her gruptan
        en keskin kareyi alır; böylece her sahneden örnek gelir. Her nokta bir kare; yakın noktalar benzer kareler.</p>
      <div class="kc-sahne"><svg class="kc-bulut" id="kcBulut" viewBox="0 0 640 400" role="img" aria-label="Kareler ve kümeleri"></svg></div>
      ${kaydirici('kcK', 'Grup sayısı (k)', 2, Math.min(8, p.length), 1, Math.min(4, p.length))}
      <div class="kc-seridi" id="kcTemsilci"></div>
      <p class="kucuk">${gommeNotu(d)} Demo, grupları ekrandaki 2B noktalarda k-means ile kurar.
        Uygulamadaki Çeşitli seç DINOv2 ya da CLIP gömmesi ister; bunlar kurulu değilse düğme kapalı kalır.</p>`;
    const kay = $('kcK');
    const ciz = () => {
      const k = +kay.value;
      const etiket = kmeans(p, k);
      const temsil = [...Array(k).keys()].map(c => p.filter((_, i) => etiket[i] === c).sort((a, b) => b.k - a.k)[0]).filter(Boolean);
      $('kcKDeger').textContent = k;
      kay.setAttribute('aria-valuetext', `${k} grup`);
      $('kcBulut').innerHTML = bulutCiz(p, etiket, temsil.map(t => p.indexOf(t)));
      $('kcTemsilci').innerHTML = temsil.map(t => `<figure class="kume-${etiket[p.indexOf(t)] % 8}"><img src="${kucuk(t.ad)}" alt="Grubun en keskin karesi" width="160"><figcaption>Grubun seçtiği kare · ${esc(kisa(t.ad))}</figcaption></figure>`).join('');
    };
    kay.addEventListener('input', ciz);
    ciz();
  }
  const X = q => 30 + q.x * 580, Y = q => 370 - q.y * 340;
  function bulutCiz(p, etiket, oneCikan, sira) {
    return p.map((q, i) => `<circle class="kume-${(etiket ? etiket[i] : 0) % 8}" cx="${X(q)}" cy="${Y(q)}" r="5"><title>${esc(q.ad)}</title></circle>`).join('')
      + oneCikan.map((i, j) => {
        const q = p[i];
        const x = Math.min(560, Math.max(0, X(q) - 40)), y = Math.min(355, Math.max(0, Y(q) - 23));
        return `<g class="kc-oncu kume-${(etiket ? etiket[i] : 0) % 8}"><image href="${kucuk(q.ad)}" x="${x}" y="${y}" width="80" height="45" preserveAspectRatio="xMidYMid slice"/>
          <rect x="${x}" y="${y}" width="80" height="45" rx="3"/>${sira ? `<text x="${x + 6}" y="${y + 16}">${j + 1}</text>` : ''}</g>`;
      }).join('');
  }
  function kmeans(p, k) {
    let tohum = 42;
    const rastgele = () => ((tohum = (tohum * 1664525 + 1013904223) % 4294967296) / 4294967296);
    const uz = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2;
    const merkez = [p[Math.floor(rastgele() * p.length)]];
    while (merkez.length < k) {   // k-means++ başlangıcı (sabit tohum: her seferinde aynı sonuç)
      const d = p.map(q => Math.min(...merkez.map(m => uz(q, m))));
      let r = rastgele() * d.reduce((a, b) => a + b, 0);
      merkez.push(p[d.findIndex(x => (r -= x) <= 0)] || p.at(-1));
    }
    let etiket = [];
    for (let t = 0; t < 30; t++) {
      etiket = p.map(q => merkez.reduce((en, m, i) => (uz(q, m) < uz(q, merkez[en]) ? i : en), 0));
      merkez.forEach((m, i) => {
        const uye = p.filter((_, j) => etiket[j] === i);
        if (uye.length) merkez[i] = { x: uye.reduce((a, q) => a + q.x, 0) / uye.length, y: uye.reduce((a, q) => a + q.y, 0) / uye.length };
      });
    }
    return etiket;
  }

  /* --- Akıllı seç: küçük resimlerle adım adım seçim --- */
  async function akilliDemo(s, v, gecerli) {
    const d = await vektorAl(s);
    if (!gecerli()) return;
    if (d.tur !== 'yolo') {
      return bos(s, 'Akıllı seç, modelin kararsızlığına bakar; bunun için aktif bir model gerekir. '
        + (d.hata || 'Model sekmesinden bir model seç.'));
    }
    const p = d.noktalar.slice(0, 12);
    if (p.length < 2) return bos(s, 'Adım adım seçim için en az iki kare gerekir.');
    const azHareket = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let adim = 0, zamanlayici = null, sira = [];
    s.innerHTML = `<p class="kc-giris">Modelin emin olamadığı kareler seçilir; çok benzeyen kareler tekrar seçilmez.</p>
      <p class="kucuk">Kullanılan model: <b>${esc(d.model || 'bilinmiyor')}</b> · İlk ${p.length} örnek kare gösteriliyor.</p>
      <div class="kc-sahne"><div class="kc-ak-kareler" id="kcAkKareler"></div></div>
      <div class="btns kc-ak-denetim"><button class="btn" type="button" id="kcAkOynat">Oynat</button>
        <button class="btn" type="button" id="kcAkDuraklat">Duraklat</button>
        <button class="btn" type="button" id="kcAkAdim">Bir adım ilerle</button></div>
      <p class="kc-ak-aciklama" id="kcAkAciklama" aria-live="polite"></p>
      <div class="kc-iki-kaydirici">${kaydirici('kcAkU', 'Kararsızlık ne kadar önemli', 0, 2, 0.25, 1)}${kaydirici('kcAkD', 'Farklılık ne kadar önemli', 0, 2, 0.25, 1)}</div>
      <details><summary>Ayrıntı</summary><p>Demo, modelin kararsızlığını ve seçilen karelerden farklılığı birlikte değerlendirir. Seçimi anlaşılır göstermek için her adımda en yüksek puanı alır. ${gommeNotu(d)}</p></details>`;
    const dur = () => { if (zamanlayici) clearInterval(zamanlayici); zamanlayici = null; };
    const ciz = () => {
      const a = +$('kcAkU').value, b = +$('kcAkD').value;
      $('kcAkUDeger').textContent = sayi(a, 2);
      $('kcAkDDeger').textContent = sayi(b, 2);
      sira = akilliSira(p, a, b, 3);
      const secilen = sira.slice(0, Math.ceil(adim / 2));
      const yakin = new Set();
       if (adim > 0 && adim % 2 === 0) {
         p.forEach((q, i) => { if (!secilen.includes(i) && secilen.some(j => Math.hypot(q.x - p[j].x, q.y - p[j].y) < .22)) yakin.add(i); });
       }
      $('kcAkKareler').innerHTML = p.map((q, i) => {
        const no = secilen.indexOf(i) + 1;
        const durum = no ? 'secili' : yakin.has(i) ? 'atlandi' : '';
        return `<figure class="${durum}"><img src="${kucuk(q.ad)}" alt="Kare ${i + 1}" width="160">
          <figcaption>${no ? `<b class="kc-ak-no">${no}. seçilen</b>` : yakin.has(i) ? '<b>Benzer, atlanır</b>' : `Kare ${i + 1}`}</figcaption>
          <span>Modelin kararsızlığı</span><progress max="1" value="${q.u}">${sayi(q.u, 2)}</progress>
          <small>${q.karsilastirma ? `Etikete göre: ${q.karsilastirma.dogru} doğru · ${q.karsilastirma.yanlis} yanlış · ${q.karsilastirma.kacirilan} kaçırılan` : 'Etiket yok: karşılaştırılamadı'}</small></figure>`;
      }).join('');
      const son = secilen.at(-1);
      $('kcAkAciklama').textContent = adim === 0 ? 'Karelerin üstündeki çubuk uzadıkça model daha kararsızdır.'
        : adim % 2 === 1 ? `${secilen.length}. kare seçildi: ${secilen.length === 1 ? 'modelin en kararsız kaldığı kare' : 'hem kararsız hem önceki seçilenlerden farklı bir kare'}.`
          : `Seçilen kareye çok benzeyenler soluklaştı; ${yakin.size} kare tekrar seçilmeyecek.`;
    };
    const ilerle = () => { if (adim >= sira.length * 2) { dur(); return; } adim++; ciz(); };
    $('kcAkOynat').addEventListener('click', () => { if (azHareket || zamanlayici) return; ilerle(); zamanlayici = setInterval(() => { if (!gecerli()) return dur(); ilerle(); }, 1100); });
    $('kcAkDuraklat').addEventListener('click', dur);
    $('kcAkAdim').addEventListener('click', () => { dur(); ilerle(); });
    for (const id of ['kcAkU', 'kcAkD']) $(id).addEventListener('input', () => { dur(); adim = 0; ciz(); });
    if (azHareket) $('kcAkOynat').hidden = true;
    ciz();
  }
  function akilliSira(p, a, b, adet) {
    const ilk = p.reduce((en, q, i) => (q.u > p[en].u ? i : en), 0);
    const sira = [ilk];
    const uz = p.map(q => (q.x - p[ilk].x) ** 2 + (q.y - p[ilk].y) ** 2);
    while (sira.length < Math.min(adet, p.length)) {
      let en = -1, enDeger = 0;
      p.forEach((q, i) => {
         if (sira.includes(i) || sira.some(j => Math.hypot(q.x - p[j].x, q.y - p[j].y) < .22)) return;
        const deger = q.u ** a * uz[i] ** b;
        if (deger > enDeger) { en = i; enDeger = deger; }
      });
      if (en < 0) break;
      sira.push(en);
      p.forEach((q, i) => { uz[i] = Math.min(uz[i], (q.x - p[en].x) ** 2 + (q.y - p[en].y) ** 2); });
    }
    return sira;
  }

  /* --- Çelişenler */
  async function celiskiDemo(s, v, gecerli) {
    let gizli = ['2-0'];
    s.innerHTML = `<p class="kc-giris">Aynı nesne yan karelerde bulunurken ortada kaybolursa, ortadaki kareyi kontrol etmeliyiz.</p>
      <p class="kucuk"><b>Örnek canlandırma · kullanılan model: yok.</b> Tek gerçek karenin mevcut etiketleri beş kez gösteriliyor; ortadaki model kutusu bilerek kaldırılıyor. Gerçek model sonucu değildir.</p>
      <div class="kc-sahne kc-serit" id="kcSerit"></div>
      <p class="kc-celiski-sonuc" id="kcCeliskiSonuc" aria-live="polite"></p>
      <div class="btns"><button class="btn" type="button" id="kcSeritSifirla" data-geri-bildirim>Kutuyu göster / yeniden gizle</button></div>`;
    bagla($('kcSeritSifirla'), async () => { gizli = gizli.length ? [] : ['2-0']; await yukle(); },
      { yukleniyor: 'Gösteriliyor…', basarili: 'Güncellendi', mesaj: false });
    const yukle = async () => {
      const d = await al('/api/kare_demo/celiski?gizli=' + encodeURIComponent(gizli.join(',')));
      if (!gecerli()) return;
      const g = new Set(d.gizli.map(([i, j]) => i + '-' + j));
      const o = v.ornekler.find(x => x.ad === d.ad) || { W: 16, H: 9 };
      const W = 320, H = Math.round(320 * o.H / o.W);
      const hedef = d.kutular[0];
      const bakis = yakinlastir(d.kutular, W, H, Math.min(.8, Math.max(.32, (hedef[3] - hedef[1]) * 1.8, (hedef[4] - hedef[2]) * 1.5)));
      $('kcSerit').innerHTML = d.puanlar.map((puan, i) => `<figure class="${puan > 0 ? 'celiski' : ''}">
          ${resimSvg(d.ad, W, H, d.kutular.map((k, j) => !bakis.gorunur(k) || g.has(i + '-' + j) ? '' : `<rect class="kc-kutu" data-k="${i}-${j}" tabindex="0" role="button"
            aria-pressed="false" aria-label="Kare ${i + 1}, kutu ${j + 1}: gizle"
            x="${k[1] * W}" y="${k[2] * H}" width="${(k[3] - k[1]) * W}" height="${(k[4] - k[2]) * H}"/>`).join(''), `Kare ${i + 1}`, bakis.bakis)}
          <figcaption><span>${i + 1}. kare</span>
            <b>${i === 2 && g.has('2-0') ? 'ÇELİŞKİ: nesne kaçırıldı' : puan > 0 ? 'Komşusuyla farklı' : 'Tutarlı'}</b></figcaption></figure>`).join('');
      $('kcCeliskiSonuc').textContent = g.has('2-0')
        ? 'Etikette nesne var. Model bu nesneyi önceki ve sonraki karede buldu ama burada bulamadı → bu kare etiketlenmeye değer.'
        : 'Kutu geri geldi: ortadaki karede eksik nesne kalmadı.';
    };
    const degistir = k => {
      gizli = gizli.includes(k) ? gizli.filter(x => x !== k) : [...gizli, k];
      yukle().catch(e => bos(s, e.message));
    };
    $('kcSerit').addEventListener('click', e => { const r = e.target.closest('[data-k]'); if (r) degistir(r.dataset.k); });
    $('kcSerit').addEventListener('keydown', e => {
      const r = e.target.closest('[data-k]');
      if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); const k = r.dataset.k; degistir(k); requestAnimationFrame(() => s.querySelector(`[data-k="${k}"]`)?.focus()); }
    });
    await yukle();
  }

  // Kutular 4K karede çok küçük kalır: görünüm ilk kutunun çevresine (karenin %40'ı, oran korunur) yaklaşır.
  function yakinlastir(kutular, W, H, g = .4) {
    const k = kutular[0];
    const cx = Math.min(1 - g / 2, Math.max(g / 2, (k[1] + k[3]) / 2)), cy = Math.min(1 - g / 2, Math.max(g / 2, (k[2] + k[4]) / 2));
    const x0 = cx - g / 2, y0 = cy - g / 2;
    return {
      bakis: `${(x0 * W).toFixed(1)} ${(y0 * H).toFixed(1)} ${(g * W).toFixed(1)} ${(g * H).toFixed(1)}`,
      gorunur: b => b[3] > x0 && b[1] < x0 + g && b[4] > y0 && b[2] < y0 + g,   // görünmeyen kutu Tab sırasına girmez
    };
  }

  /* --- SAHI */
  async function sahiDemo(s, v, gecerli) {
    const ornek = [...v.ornekler].sort((a, b) => b.kutu - a.kutu || b.W - a.W);
    const parcalar = v.parcalar;
    s.innerHTML = `<div class="kc-giris kc-soru"><h4>Kare çıkarırken SAHI neden var?</h4>
        <p><b>SAHI</b> (parçalı tahmin) kareyi parçalara böler; küçük nesneler modelin girdisinde daha büyük görünür.
        Model de parçalarla veya büyük girdi boyutuyla eğitildiyse bu, küçük nesneleri bulmaya yardımcı olabilir.</p>
        <p>Tam kareyle eğitilmiş bir model, parçada büyüyen nesneleri tanımayabilir; yanlış kutular artabilir ve nesneler kaçırılabilir.
        Önce aşağıdaki normal ve SAHI sonuçlarının doğru / yanlış / kaçırılan sayılarına bak. Kutu sayısı tek başına başarı değildir.</p></div>
      <div class="alan kc-sec"><label for="kcSahiKare">Örnek kare</label><select id="kcSahiKare">
        ${ornek.map(o => `<option value="${esc(o.ad)}">${esc(kisa(o.ad))} · ${o.W}×${o.H} · etikette ${o.kutu} kutu</option>`).join('')}</select></div>
      <div class="kc-sahne kc-ikili" id="kcSahiSahne"></div>
      ${kaydirici('kcSahiParca', 'Parça boyutu', 0, parcalar.length - 1, 1, Math.max(0, parcalar.indexOf(640)))}
      <div class="olculer kc-olculer">${olcu('kcSahiNormal', 'Normal · doğru / yanlış / kaçırılan')}${olcu('kcSahiSahi', 'SAHI · doğru / yanlış / kaçırılan')}${olcu('kcSahiAdet', 'Parça (ayrı tahmin)')}</div>
      <div id="kcSahiUyari" class="not-uyari" role="alert" hidden><strong>Bu model senin sınıflarını tanımıyor</strong><p>Neden? Hazır model genel nesneler için eğitildi; veri setindeki sınıfların onda yok. Ne yapmalıyım? Model sekmesinden kendi eğittiğin modeli seç ya da kendi modelini ekle.</p><button type="button" class="btn" id="kcSahiModelGit">Kendi modelimi seç</button></div>
      <p class="kucuk" id="kcSahiNot"></p>`;
    const sec = $('kcSahiKare'), kay = $('kcSahiParca');
    $('kcSahiModelGit').addEventListener('click', () => document.querySelector('[data-sekme="model"]')?.click());
    const ciz = async () => {
      const parca = parcalar[+kay.value];
      $('kcSahiParcaDeger').textContent = parca + ' px';
      kay.setAttribute('aria-valuetext', parca + ' piksel parça');
      const o = ornek.find(x => x.ad === sec.value);
      const W = 320, H = Math.round(320 * o.H / o.W);
      $('kcSahiSahne').setAttribute('aria-busy', 'true');
      $('kcSahiNot').textContent = 'Model parçalara bakıyor…';
      const d = await al(`/api/kare_demo/sahi?ad=${encodeURIComponent(o.ad)}&parca=${parca}`);
      if (!gecerli() || parcalar[+kay.value] !== parca || sec.value !== o.ad) return;
      const kutular = (l, durum) => l.map((k, i) => `<rect class="kc-kutu tahmin ${durum?.[i] || ''}" x="${k[0] * W}" y="${k[1] * H}" width="${Math.max(2, (k[2] - k[0]) * W)}" height="${Math.max(2, (k[3] - k[1]) * H)}"/>`).join('');
      const etiketCiz = l => l.map(k => `<rect class="kc-kutu kacirilan" x="${k[0] * W}" y="${k[1] * H}" width="${Math.max(2, (k[2] - k[0]) * W)}" height="${Math.max(2, (k[3] - k[1]) * H)}"/>`).join('');
      const izgara = d.izgara.map(k => `<rect class="kc-parca" x="${k[0] * W}" y="${k[1] * H}" width="${(k[2] - k[0]) * W}" height="${(k[3] - k[1]) * H}"/>`).join('');
      $('kcSahiSahne').innerHTML = `<figure>${resimSvg(o.ad, W, H, etiketCiz(d.normal_kacirilan || []) + kutular(d.normal, d.normal_durum), 'Normal tahmin')}<figcaption>Normal: tüm kare 640 px'e küçülür</figcaption></figure>
        <figure>${resimSvg(o.ad, W, H, izgara + etiketCiz(d.sahi_kacirilan || []) + kutular(d.sahi, d.sahi_durum), 'SAHI tahmini')}<figcaption>SAHI: ${parca} px parçalar, %20 örtüşme</figcaption></figure>`;
      $('kcSahiSahne').removeAttribute('aria-busy');
      const say = x => x ? `${x.dogru} / ${x.yanlis} / ${x.kacirilan}` : 'Etiket yok';
      $('kcSahiNormal').textContent = say(d.normal_olcu);
      $('kcSahiSahi').textContent = say(d.sahi_olcu);
      $('kcSahiAdet').textContent = d.izgara.length;
      $('kcSahiUyari').hidden = !(d.model_kaynak === 'hazir' || d.uyum?.uyumlu === false);
      $('kcSahiNot').textContent = `Model: ${d.model} (${d.model_kaynak === 'hazir' ? 'hazır COCO' : 'senin modelin'}). Doğru: düz yeşil; yanlış: kesik kırmızı; kaçırılan: noktalı sarı. IoU ≥ 0,5. ${d.model_kaynak === 'hazir' || d.uyum?.uyumlu === false ? 'Bu model senin sınıflarını tanımıyor; bu sayılar sınıf uyumu olmadan anlamlı değil.' : ''}`;
    };
    const calistir = () => ciz().catch(e => { $('kcSahiNot').textContent = e.message; $('kcSahiSahne').removeAttribute('aria-busy'); if (e.bos) bos(s, e.message); });
    kay.addEventListener('change', calistir);
    kay.addEventListener('input', () => { $('kcSahiParcaDeger').textContent = parcalar[+kay.value] + ' px'; });
    sec.addEventListener('change', calistir);
    await ciz();
  }

  /* ------------------------------------------------------------ kurulum */
  let kuruldu = false;
  function kur() {
    if (kuruldu) return;
    kuruldu = true;
    ustKur();
    kartlariZenginlestir();
    tezgahKur();
    kaynaklarKur();
    videolariYukle();
    demoAc(durum.demo);
  }
  // Sayfa içi geçiş bağlantıları (Video sekmesindeki "Kare Çıkarma sayfasına git" dahil)
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-sekme-git]');
    if (!a || typeof window.SAYFA_SEC !== 'function') return;
    e.preventDefault();
    window.SAYFA_SEC(a.dataset.sekmeGit);
  });
  document.addEventListener('video-secildi', () => { if (kuruldu) videoGoster(); });
  document.addEventListener('sekme-degisti', e => { if (e.detail === 'kare') { kur(); videoGoster(); } });
  if (document.body.dataset.sekme === 'kare') kur();
})();
