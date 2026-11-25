(() => {
  'use strict';
  const papers = window.MAKALELER || [];
  const methods = window.OZGUN || [];
  const root = document.documentElement;
  const app = document.body.dataset.uygulama === '1';
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const slug = no => `makale-${String(no).padStart(2, '0')}.html`;
  const link = (kind, value) => {
    if (app) return {paper: `/al-lab/makale/${Number(value)}`, lesson: `/al-lab/ders/${value}`, home: '/al-lab', papers: '/al-lab/makaleler'}[kind];
    return {paper: `${document.body.dataset.page === 'article' ? '' : 'pages/'}${slug(value)}`, lesson: `../dersler/ders-${value}.html`, home: '../index.html', papers: 'index.html#makaleler'}[kind];
  };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  if (!app) { try { root.dataset.theme = localStorage.getItem('makale-tema') || 'light'; } catch (_) { root.dataset.theme = 'light'; } }
  const themeButton = document.querySelector('#theme');
  if (!app && themeButton) themeButton.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('makale-tema', root.dataset.theme); } catch (_) {}
    themeButton.textContent = root.dataset.theme === 'dark' ? 'Açık tema' : 'Koyu tema';
  });
  if (!app && themeButton) themeButton.textContent = root.dataset.theme === 'dark' ? 'Açık tema' : 'Koyu tema';

  const page = document.body.dataset.page;
  if (page === 'index') renderIndex();
  if (page === 'article') renderArticle();
  if (page === 'methods') renderMethods();

  function renderIndex() {
    let sortKey = 'no', direction = 1;
    const search = document.querySelector('#search');
    const tbody = document.querySelector('#paper-rows');
    const cards = document.querySelector('#paper-cards');
    const count = document.querySelector('#result-count');
    const empty = document.querySelector('#no-results');
    const shell = document.querySelector('#makaleler .table-shell');
    document.querySelector('#clear-search').addEventListener('click', () => { search.value = ''; update(); search.focus(); });
    const keys = ['baslik','yil','ne_yapiyor','basari','yontemler','bize_yarari'];
    function update() {
      const q = search.value.trim().toLocaleLowerCase('tr');
      const shown = papers.filter(p => keys.some(k => String(p[k] || '').toLocaleLowerCase('tr').includes(q)))
        .sort((a,b) => direction * (typeof a[sortKey] === 'number' ? a[sortKey]-b[sortKey] : String(a[sortKey] || '').localeCompare(String(b[sortKey] || ''),'tr')));
      count.textContent = `${shown.length} makale gösteriliyor`;
      empty.hidden = shown.length > 0;
      shell.hidden = cards.hidden = shown.length === 0;
      tbody.innerHTML = shown.map(p => `<tr><td><a href="${link('paper', p.no)}">${escape(p.baslik)}</a></td><td>${escape(p.yil)}</td><td>${escape(p.ne_yapiyor)}</td><td>${escape(p.basari || 'Makalede özetinde açık sayı yok')}</td><td>${escape(p.yontemler)}</td><td>${escape(p.bize_yarari)}</td></tr>`).join('');
      cards.innerHTML = shown.map(p => `<article class="card"><span class="tag">${escape(p.yil)}</span><h3>${escape(p.baslik)}</h3><p>${escape(p.ne_yapiyor)}</p><a href="${link('paper', p.no)}">Makaleyi incele →</a></article>`).join('');
    }
    search.addEventListener('input', update);
    document.querySelectorAll('[data-sort]').forEach(button => button.addEventListener('click', () => {
      const key = button.dataset.sort;
      direction = sortKey === key ? -direction : 1;
      sortKey = key;
      document.querySelectorAll('[data-sort]').forEach(b => b.setAttribute('aria-sort', b === button ? (direction === 1 ? 'ascending' : 'descending') : 'none'));
      update();
    }));
    update();
  }

  function renderArticle() {
    const no = Number(document.body.dataset.no);
    const p = papers.find(item => item.no === no);
    if (!p) return;
    document.title = app ? `${p.baslik} · AL Laboratuvarı · Etiketleyici` : `${p.baslik} · Aktif Öğrenme`;
    const put = (id, value) => { document.querySelector(id).textContent = value || ''; };
    put('#title',p.baslik); put('#authors',p.yazarlar); put('#year',p.yil); put('#venue',p.yer);
    put('#one-line',p.ne_yapiyor); put('#methods-text',p.yontemler); put('#benefit',p.bize_yarari);
    document.querySelector('#arxiv').href = p.baglanti;
    const ders = document.body.dataset.ders, lessonLink = document.querySelector('#lesson-link');
    if (ders && lessonLink) { lessonLink.hidden = false; lessonLink.querySelector('a').href = link('lesson', ders); }
    document.querySelector('#steps').innerHTML = p.adimlar.map(s => `<li>${escape(s)}</li>`).join('');
    const metrics = document.querySelector('#metrics');
    if (!p.sayilar.length) metrics.textContent = 'Makalede özetinde açık sayı yok.';
    else {
      metrics.innerHTML = p.sayilar.map(item => {
        const values = [...String(item.değer).matchAll(/\d+(?:[,.]\d+)?/g)].map(m => Number(m[0].replace(',','.')));
        const width = Math.min(100, Math.max(...values,0));
        return `<div class="metric"><div class="metric-label"><span>${escape(item.etiket)}</span><strong>${escape(item.değer)} ${escape(item.birim)}</strong></div><progress class="bar" value="${width}" max="100" aria-label="${escape(item.etiket)}: ${escape(item.değer)} ${escape(item.birim)}"></progress></div>`;
      }).join('');
    }
    const nav = document.querySelector('#article-nav');
    nav.innerHTML = `${no > 1 ? `<a href="${link('paper', no-1)}">← Önceki makale</a>` : '<span></span>'}<a href="${link('home')}">Ana sayfa</a>${no < papers.length ? `<a href="${link('paper', no+1)}">Sonraki makale →</a>` : '<span></span>'}`;
    document.addEventListener('keydown', e => {
      if (['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) return;
      if (e.key === 'ArrowLeft' && no > 1) location.href = link('paper', no-1);
      if (e.key === 'ArrowRight' && no < papers.length) location.href = link('paper', no+1);
    });
    mountDemo(document.querySelector('#demo'), p.adimlar, no);
  }

  function renderMethods() {
    const host = document.querySelector('#methods');
    host.innerHTML = methods.map((m,i) => {
      const refs = [...m.esin.matchAll(/Makale #([0-9]+)/g)].map(x => Number(x[1]));
      return `<article class="panel" id="yontem-${i+1}"><span class="eyebrow">Özgün yöntem</span><h2>${escape(m.ad)}</h2><p class="lead">${escape(m.fikir)}</p><p class="note"><strong>Henüz denenmedi.</strong> Beklenen sonuç değil, test edilecek bir öneridir.</p><div class="demo" id="demo-${i}"></div><h3>Adımlar</h3><ol class="steps" id="steps-${i}">${m.adimlar.map(s=>`<li>${escape(s)}</li>`).join('')}</ol><h3>Esin kaynakları</h3><div class="method-links">${refs.map(no=>`<a href="${link('paper', no)}">${escape(papers.find(p=>p.no===no)?.baslik || 'Makale')}</a>`).join('')}</div><p><strong>Gereken veri:</strong> ${escape(m.veri)}</p><p><strong>Deney:</strong> ${escape(m.deney)}</p></article>`;
    }).join('');
    methods.forEach((m,i) => mountDemo(document.querySelector(`#demo-${i}`), m.adimlar, 15+i));
  }

  function mountDemo(host, steps, kind) {
    host.innerHTML = `<div class="demo-stage" aria-label="Yöntem çizimi"></div><div class="controls"><button type="button" data-play>Oynat</button><button type="button" class="secondary" data-step>Adım at</button></div><label class="slider">Seçim ayarı: <span data-level>Orta</span><input type="range" min="0" max="2" value="1" aria-label="Seçim ayarı"></label><p class="step-readout" aria-live="polite"></p>`;
    const stage = host.querySelector('.demo-stage');
    const play = host.querySelector('[data-play]');
    const slider = host.querySelector('input');
    let step = 0, timer = null;
    const labels = ['Düşük','Orta','Yüksek'];
    const list = host.parentElement.querySelector('.steps');
    function draw() {
      stage.innerHTML = scene(kind, step, Number(slider.value));
      host.querySelector('.step-readout').textContent = steps[step];
      host.querySelector('[data-level]').textContent = labels[Number(slider.value)];
      list?.querySelectorAll('li').forEach((li,i) => li.classList.toggle('current',i === step));
    }
    function advance() { step = (step + 1) % steps.length; draw(); }
    play.addEventListener('click', () => {
      if (reduce.matches) { advance(); return; }
      if (timer) { clearInterval(timer); timer = null; play.textContent = 'Oynat'; }
      else { advance(); timer = setInterval(advance, 1200); play.textContent = 'Duraklat'; }
    });
    host.querySelector('[data-step]').addEventListener('click', advance);
    slider.addEventListener('input', draw);
    draw();
  }

  function scene(kind, step, level) {
    const C=(x,y,r,cl='point')=>`<circle class="${cl}" cx="${x}" cy="${y}" r="${r}"/>`;
    const L=(x,y,a,b,cl='wire')=>`<path class="${cl}" d="M${x} ${y} L${a} ${b}"/>`;
    const R=(x,y,w,h,cl='guide')=>`<rect class="${cl}" x="${x}" y="${y}" width="${w}" height="${h}" rx="10"/>`;
    const T=(x,y,s)=>`<text x="${x}" y="${y}">${escape(s)}</text>`;
    const chosen = (x,y)=>C(x,y,12+level*2,step ? 'choice':'muted');
    let art = '';
    switch(kind) {
      case 1: art=R(40,55,125,125)+R(205,55,125,125)+R(370,55,125,125)+[80,105,130,245,270,295,410,435,460].map((x,i)=>C(x,90+(i%3)*24,7)).join('')+chosen(105+level*7,115)+chosen(270,115)+chosen(435,115)+T(55,210,'Kümeler → tipik merkez');break;
      case 2: art=[85,220,355,490].map((x,i)=>R(x,70,88,100)+C(x+44,110,12,i===level+1?'choice':'point')+T(x+22,150,['kolay','zor','farklı','seçilen'][i])).join('')+L(175,120,210,120)+L(310,120,345,120)+T(70,210,'Belirsizlik + çeşitlilik');break;
      case 3: art=R(70,65,140,120)+R(360,65,140,120)+R(105,95,60,55)+R(405+level*9,95,60,55)+L(215,125,350,125)+T(85,210,'İlk görünüm')+T(365,210,'Değişmiş görünüm');break;
      case 4: art=R(65,50,205,155)+R(105,85,65,55)+R(180,105,60,70)+L(275,125,365,125)+R(365,80,145,90)+chosen(430,125)+T(65,230,'Tüm görsel')+T(365,195,'Yalnız kutu');break;
      case 5: art=R(50,75,125,95)+R(230,75,125,95)+R(410,75,125,95)+L(175,120,230,120)+L(355,120,410,120)+C(112,120,16,'choice')+C(292,120,16)+C(472,120,16,level===2?'choice':'point')+T(80,205,'İnsan')+T(253,205,'Model')+T(435,205,'Sahte etiket');break;
      case 6: art=[0,1,2,3,4].map(i=>R(35+i*110,80,90,85)+T(62+i*110,130,'Sahne')+R(50+i*110,175,Math.max(12,(i+level+1)*12),10,i===step?'wire':'guide')).join('')+T(45,220,'Dizi seçimi · etiketleme süresi');break;
      case 7: art=C(100,125,17,'choice')+[185,260,350,460].map((x,i)=>C(x,90+i%2*65,10,i===level+1?'choice':'point')+L(100,125,x,90+i%2*65,'guide')).join('')+T(60,220,'Etiketliden en uzak nokta');break;
      case 8: art=R(75,70,135,115)+R(110,95,60,55)+R(340,70,135,115)+R(370+level*7,90,60,55)+L(210,120,335,120)+T(75,215,'Konum karşılaştırması');break;
      case 9: art=[0,1,2,3,4].map(i=>R(32+i*112,75,95,100)+C(79+i*112,125,12,i===step?'choice':'point')).join('')+L(45,195,520,195)+T(47,225,'Benzer ardışık karelerden temsilci');break;
      case 10: art=R(40,75,150,100)+R(230,75,150,100)+R(420,75,150,100)+L(195,125,225,125)+L(385,125,415,125)+T(76,130,'Öğretmen')+T(275,130,'Aday')+T(468,130,'Öğrenci')+chosen(305,165);break;
      case 11: art=[0,1,2,3].map(i=>R(45+i*137,75,115,110)+C(95+i*137,115+i%2*22,10,i===level+1?'choice':'point')+(i?L(95+(i-1)*137,115+(i-1)%2*22,95+i*137,115+i%2*22):'')).join('')+T(55,220,'Takip çizgisindeki kopma');break;
      case 12: art=[95,205,315,425].map((x,i)=>`<circle class="guide" cx="${x}" cy="125" r="${32+level*10}"/>`+C(x,125,9,i===step?'choice':'point')).join('')+T(62,220,'Yeni alanı en çok örten aday');break;
      case 13: art=[85,160,235,310,385,460].map((x,i)=>L(285,125,x,70+i%2*110,'guide')+C(x,70+i%2*110,10,i===level+2?'choice':'point')).join('')+C(285,125,15,'choice')+T(75,225,'Belirsiz ve birbirinden farklı adaylar');break;
      case 14: art=[105,280,455].map((x,i)=>`<circle class="guide" cx="${x}" cy="125" r="${45+level*5}"/>`+C(x-20,110,7)+C(x+20,135,7)+chosen(x,125)).join('')+T(77,220,'Küme merkezine yakın örnek');break;
      case 15: art=R(55,75,130,105)+R(245,75,130,105)+R(435,75,130,105)+L(185,125,245,125)+L(375,125,435,125)+T(72,135,'Düzeltme')+T(263,135,'Komşular')+T(463,135,'Seçim')+chosen(310,165);break;
      case 16: art=R(60,75,175,110)+R(330,75,175,110)+R(95,100,75,55)+R(355+level*9,100,75,55)+L(235,125,325,125)+T(85,215,'Küçük ölçek')+T(355,215,'Büyük ölçek');break;
      case 17: art=[0,1,2,3,4].map(i=>C(70+i*105,125+(i===level+1?-48:0),10,i===level+1?'choice':'point')+(i?L(70+(i-1)*105,125+((i-1)===level+1?-48:0),70+i*105,125+(i===level+1?-48:0)):'' )).join('')+T(75,220,'Ani değişen nokta seçilir');break;
    }
    return `<svg viewBox="0 0 600 250" role="img" aria-label="Yöntemin etkileşimli çizimi; ayar ve adımla değişir">${art}</svg>`;
  }
})();
