/* Aktif Öğrenme Laboratuvarı (/al-lab, G5).
 * Üst kısım saf hesap (Node testinde de çalışır): tohumlu örnek veri, altı seçim yönteminin oyuncak sürümleri,
 * deney sonucunu özetleme ve SVG grafik. Alt kısım yalnız tarayıcıda çalışır (tuval, düğmeler, deney yükleme).
 * Hiçbir etiket, ayar ya da veri yazmaz; deney sonucunu yalnız okur.
 * Oyuncak yöntemler uygulamadaki kuralları taklit eder (toplu_secim.py, kare_secim.py); kodun kendisi değildir. */
(function () {
  'use strict';

  /* ================================================================ saf yardımcılar */
  const GEN = 1.4;            // örnek verinin genişliği (yükseklik 1): tuvalin en-boy oranına yakın
  const NOKTA = 400, ETIKETLI = 20;

  function rng(tohum) {      // mulberry32: aynı tohum, aynı dizi
    let a = (tohum >>> 0) || 1;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function gauss(r) { return Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()); }
  function karistir(dizi, r) {
    for (let i = dizi.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [dizi[i], dizi[j]] = [dizi[j], dizi[i]]; }
    return dizi;
  }
  const kare = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2;
  const sinirla = (v, a, b) => Math.min(b, Math.max(a, v));
  function ikiliEntropi(p) { p = sinirla(p, 1e-6, 1 - 1e-6); return -(p * Math.log2(p) + (1 - p) * Math.log2(1 - p)); }
  const kararsizlik = p => 1 - Math.abs(2 * p - 1);   // oncelik.py "u"

  /* Örnek veri: 7 sahne grubu (farklı kalabalık) + birkaç aykırı kare. Etiketli 20 kare yalnız 4 gruptan gelir
     (gerçekte de ilk etiketlenen kareler çoğu zaman birkaç sahneden gelir). Her karenin 1–5 "kutusu" var; kutu güveni
     etiketli karelerden uzaklaştıkça 0,5'e yaklaşır (modelin görmediği sahnede kararsız kalması). */
  function veriUret(tohum) {
    const r = rng(tohum);
    const merkez = [];
    while (merkez.length < 7) {
      const m = { x: 0.12 + r() * (GEN - 0.24), y: 0.12 + r() * 0.76 };
      if (merkez.every(o => kare(o, m) > 0.17 ** 2) || merkez.length && r() < 0.02) merkez.push(m);
    }
    const boy = karistir([92, 78, 64, 54, 44, 34, 22], r);
    const noktalar = [];
    merkez.forEach((m, g) => {
      const s = 0.028 + r() * 0.035;
      for (let i = 0; i < boy[g]; i++) {
        noktalar.push({ x: sinirla(m.x + gauss(r) * s, 0.02, GEN - 0.02), y: sinirla(m.y + gauss(r) * s, 0.02, 0.98), grup: g });
      }
    });
    while (noktalar.length < NOKTA) noktalar.push({ x: 0.03 + r() * (GEN - 0.06), y: 0.03 + r() * 0.94, grup: -1 - noktalar.length });
    const adaylar = karistir(noktalar.map((_, i) => i).filter(i => noktalar[i].grup >= 0 && noktalar[i].grup < 4), r);
    const etiketli = new Set(adaylar.slice(0, ETIKETLI));
    const et = [...etiketli].map(i => noktalar[i]);
    noktalar.forEach((n, i) => {
      const d = Math.sqrt(Math.min(...et.map(e => kare(e, n))));
      const zor = Math.min(1, d / 0.45);
      const adet = n.grup < 0 ? 1 + Math.floor(r() * 2) : 1 + Math.floor(r() * 5);
      n.kutular = Array.from({ length: adet }, () => sinirla(0.96 - 0.46 * zor + gauss(r) * 0.09, 0.03, 0.99));
      const u = n.kutular.map(kararsizlik).sort((a, b) => b - a).slice(0, 3);
      n.belirsizlik = u.reduce((a, b) => a + b, 0) / u.length;
      n.U = n.kutular.reduce((a, p) => a + ikiliEntropi(p), 0);
      n.etiketli = etiketli.has(i);
    });
    return { noktalar, etiketli, havuz: noktalar.map((_, i) => i).filter(i => !etiketli.has(i)) };
  }

  /* ---------------------------------------------------------------- yöntemler */
  function secRastgele(v, butce, tohum) {
    return karistir(v.havuz.slice(), rng(tohum + 1)).slice(0, butce);
  }

  function secBelirsizlik(v, butce) {
    return v.havuz.slice().sort((a, b) => v.noktalar[b].belirsizlik - v.noktalar[a].belirsizlik || a - b).slice(0, butce);
  }

  /* Core-Set (k_merkez_sec): her adım, merkezlere en uzak havuz noktası. etiketliBaslangic=false iken uygulamadaki gibi
     tohumlu rastgele bir kareden başlar. Dönen her adım: {i, uzak, merkez} (merkez = en yakın eski merkez). */
  function secCoreSet(v, butce, etiketliBaslangic, tohum) {
    const N = v.noktalar, h = v.havuz;
    const enYakin = new Map(h.map(i => [i, { d: Infinity, m: -1 }]));
    const ekle = m => h.forEach(i => { const d = kare(N[i], N[m]), e = enYakin.get(i); if (d < e.d) { e.d = d; e.m = m; } });
    const adimlar = [];
    if (etiketliBaslangic) v.etiketli.forEach(ekle);
    else {
      const ilk = h[Math.floor(rng(tohum + 3)() * h.length)];
      adimlar.push({ i: ilk, uzak: null, merkez: -1 });
      ekle(ilk);
    }
    const secildi = new Set(adimlar.map(a => a.i));
    while (adimlar.length < Math.min(butce, h.length)) {
      let en = -1;
      h.forEach(i => { if (!secildi.has(i) && (en < 0 || enYakin.get(i).d > enYakin.get(en).d)) en = i; });
      const e = enYakin.get(en);
      adimlar.push({ i: en, uzak: Math.sqrt(e.d), merkez: e.m });
      secildi.add(en);
      ekle(en);
    }
    return adimlar;
  }
  function enBuyukBosluk(v, merkezler) {
    let en = 0;
    v.havuz.forEach(i => {
      if (merkezler.has(i)) return;
      let d = Infinity;
      merkezler.forEach(m => { d = Math.min(d, kare(v.noktalar[i], v.noktalar[m])); });
      en = Math.max(en, d);
    });
    return Math.sqrt(en);
  }

  /* Saf k-means (k-means++ başlangıç, 30 yineleme), _numpy_kmeans gibi tohumlu. */
  function kmeans(N, k, tohum) {
    const r = rng(tohum + 7);
    const m = [N[Math.floor(r() * N.length)]];
    while (m.length < k) {
      const d = N.map(n => Math.min(...m.map(c => kare(n, c))));
      let t = r() * d.reduce((a, b) => a + b, 0), i = 0;
      while (i < N.length - 1 && (t -= d[i]) > 0) i++;
      m.push(N[i]);
    }
    let merk = m.map(c => ({ x: c.x, y: c.y })), etiket = new Array(N.length).fill(0);
    for (let it = 0; it < 30; it++) {
      etiket = N.map(n => { let en = 0; merk.forEach((c, j) => { if (kare(n, c) < kare(n, merk[en])) en = j; }); return en; });
      merk = merk.map((c, j) => {
        const u = N.filter((_, i) => etiket[i] === j);
        return u.length ? { x: u.reduce((a, n) => a + n.x, 0) / u.length, y: u.reduce((a, n) => a + n.y, 0) / u.length } : c;
      });
    }
    return etiket;
  }

  /* TypiClust (_tipik_sec): gruplar (boy<5, etiketli, -boy, no) sırasıyla dolaşılır; her seferinde grubun en tipik
     kalan havuz noktası alınır ve grubun etiketli sayısı bir artar. Tipiklik = 1 / (gruptaki en yakın 20 komşuya ort. uzaklık). */
  function secTypiClust(v, butce, k, tohum) {
    const N = v.noktalar, etiket = kmeans(N, Math.min(k, N.length), tohum);
    const tip = new Array(N.length).fill(0), gruplar = [];
    for (let c = 0; c < k; c++) {
      const uyeler = N.map((_, i) => i).filter(i => etiket[i] === c);
      if (!uyeler.length) continue;
      const olcu = new Map();
      uyeler.forEach(i => {
        const d = uyeler.filter(j => j !== i).map(j => Math.sqrt(kare(N[i], N[j]))).sort((a, b) => a - b).slice(0, 20);
        olcu.set(i, d.length ? d.reduce((a, b) => a + b, 0) / d.length : 0);
      });
      const enKucuk = Math.min(...olcu.values()), enBuyuk = Math.max(...olcu.values());
      uyeler.forEach(i => { tip[i] = enBuyuk > enKucuk ? (enBuyuk - olcu.get(i)) / (enBuyuk - enKucuk) : 1; });
      const aday = uyeler.filter(i => !N[i].etiketli).sort((a, b) => olcu.get(a) - olcu.get(b) || a - b);
      const etk = uyeler.length - uyeler.filter(i => !N[i].etiketli).length;
      gruplar.push({ c, uyeler, etiketliBas: etk, etiketli: etk, aday, secilen: 0 });
    }
    const kalan = gruplar.filter(g => g.aday.length).map(g => Object.assign({}, g, { aday: g.aday.slice() }));
    const secilen = [];
    while (kalan.length && secilen.length < Math.min(butce, v.havuz.length)) {
      kalan.sort((a, b) => (a.uyeler.length < 5) - (b.uyeler.length < 5) || a.etiketli - b.etiketli || b.uyeler.length - a.uyeler.length || a.c - b.c);
      const g = kalan[0];
      secilen.push(g.aday.shift());
      g.etiketli += 1;
      gruplar.find(x => x.c === g.c).secilen += 1;
      if (!g.aday.length) kalan.shift();
    }
    return {
      secilen, etiket, tip, gruplar,
      atlanan: gruplar.filter(g => g.etiketliBas > 0 && g.secilen === 0).length,
      bos: gruplar.filter(g => g.etiketliBas === 0).length,
    };
  }

  /* ProbCover (kapsama_sec): etiketlilerin δ topları baştan örtülü; her adım en çok örtülmemiş havuz komşusu olan kare
     (eşitlikte küçük numara). Saflık: topun içindeki bütün noktalar merkezle aynı sahne grubundan mı? */
  function secProbCover(v, butce, delta) {
    const N = v.noktalar, h = v.havuz, d2 = delta * delta;
    const komsu = new Map(h.map(i => [i, h.filter(j => kare(N[i], N[j]) <= d2)]));
    const ortulu = new Set();
    v.etiketli.forEach(e => h.forEach(j => { if (kare(N[e], N[j]) <= d2) ortulu.add(j); }));
    const secilen = [], kalan = new Set(h);
    while (kalan.size && secilen.length < Math.min(butce, h.length)) {
      let en = -1, enSay = -1;
      kalan.forEach(i => {
        const s = komsu.get(i).reduce((a, j) => a + !ortulu.has(j), 0);
        if (s > enSay || (s === enSay && i < en)) { en = i; enSay = s; }
      });
      komsu.get(en).forEach(j => ortulu.add(j));
      kalan.delete(en);
      secilen.push(en);
    }
    const merkezler = [...v.etiketli, ...secilen];
    const saf = merkezler.filter(m => N.every(n => kare(n, N[m]) > d2 || n.grup === N[m].grup)).length;
    return { secilen, ortme: ortulu.size / h.length, saflik: merkezler.length ? saf / merkezler.length : 1 };
  }

  /* PPAL-DCUS (sec("ppal")): en yüksek U'lu oran×bütçe kare havuza, havuzdan tohumlu kurayla bütçe kadar. */
  function secPpal(v, butce, oran, tohum) {
    const sirali = v.havuz.slice().sort((a, b) => v.noktalar[b].U - v.noktalar[a].U || a - b);
    const havuz = sirali.slice(0, Math.min(sirali.length, oran * butce));
    return { havuz, secilen: karistir(havuz.slice(), rng(tohum + 2)).slice(0, butce) };
  }

  /* ---------------------------------------------------------------- deney sonucu (sonuc.json, al_deney.py) */
  const KOL_SIRA = ['rastgele', 'aktif', 'tipik', 'kapsama', 'ppal'];
  const KOL_AD = { rastgele: 'Rastgele', aktif: 'Mevcut öncelik (aktif)', tipik: 'TypiClust (tipik)', kapsama: 'ProbCover (kapsama)', ppal: 'PPAL-DCUS (ppal)' };
  const KOL_KISA = { rastgele: 'Rastgele', aktif: 'Aktif', tipik: 'TypiClust', kapsama: 'ProbCover', ppal: 'PPAL' };
  const sayi = x => typeof x === 'number' && isFinite(x);

  function sonucOzetle(j) {
    if (!j || typeof j !== 'object' || !Array.isArray(j.satirlar)) return null;
    const satir = j.satirlar.filter(s => s && typeof s.kol === 'string' && sayi(s.map5095));
    if (!satir.length) return null;
    const adlar = [...new Set(satir.map(s => s.kol))]
      .sort((a, b) => (KOL_SIRA.indexOf(a) + 1 || 99) - (KOL_SIRA.indexOf(b) + 1 || 99));
    const kollar = adlar.map(kol => {
      const x = satir.filter(s => s.kol === kol).map(s => s.map5095);
      const oz = (j.ozet && j.ozet[kol]) || {};
      const m = oz.map5095 || {};
      const ort = sayi(m.ortalama) ? m.ortalama : x.reduce((a, b) => a + b, 0) / x.length;
      const std = sayi(m.std) ? m.std : (x.length > 1 ? Math.sqrt(x.reduce((a, b) => a + (b - ort) ** 2, 0) / (x.length - 1)) : null);
      const f = oz.esli_fark && typeof oz.esli_fark === 'object' ? oz.esli_fark : null;
      return { kol, ad: KOL_AD[kol] || kol, kisa: KOL_KISA[kol] || kol, noktalar: x, ort, std, fark: f };
    });
    const tekrar = Math.max(...kollar.map(k => k.noktalar.length));
    return {
      durum: typeof j.durum === 'string' ? j.durum : 'bilinmiyor', kollar, tekrar,
      tabanVar: adlar.includes('rastgele'),
      yuksek: kollar.filter(k => k.kol !== 'rastgele' && k.fark && k.fark.yorum === 'rastgeleden yüksek'),
      dusuk: kollar.filter(k => k.kol !== 'rastgele' && k.fark && k.fark.yorum === 'rastgeleden düşük'),
    };
  }

  function durustlukMetni(oz) {
    const p = [];
    if (oz.durum !== 'tamam') p.push(`Deney bitmedi (durum: ${oz.durum}); yalnız tamamlanan ölçümler gösteriliyor.`);
    if (!oz.tabanVar) p.push('Rastgele kol yok; yöntemler tabana göre karşılaştırılamıyor.');
    else if (!oz.yuksek.length) p.push('Bu deneyde hiçbir yöntem rastgele seçimi açıkça geçemedi: farklar, tekrarlar arasındaki dalgalanmadan büyük değil (ayırt edilemedi).');
    else p.push(`Rastgeleden açıkça yüksek çıkan: ${oz.yuksek.map(k => k.ad).join(', ')}. Bu, tek veri setinde ${oz.tekrar} tekrarlık bir ölçümdür; başka videoda sonuç değişebilir.`);
    if (oz.dusuk.length) p.push(`Rastgeleden açıkça düşük çıkan: ${oz.dusuk.map(k => k.ad).join(', ')}.`);
    if (oz.tekrar < 3) p.push('Tekrar sayısı 3\'ten az; sonuç karar vermek için yeterli değil.');
    return p.join(' ');
  }

  const kacis = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const ondalik = (x, n = 3) => x.toLocaleString('tr-TR', { minimumFractionDigits: n, maximumFractionDigits: n });

  function grafikSvg(oz, genislik = 720) {
    const G = Math.max(340, Math.min(760, Math.round(genislik))), Y = Math.round(Math.min(380, Math.max(260, G * 0.5)));
    const sol = 52, sag = 16, ust = 18, alt = 52;
    const tum = [];
    oz.kollar.forEach(k => { tum.push(...k.noktalar, k.ort); if (k.std != null) tum.push(k.ort - k.std, k.ort + k.std); });
    let lo = Math.min(...tum), hi = Math.max(...tum);
    const pay = Math.max((hi - lo) * 0.15, 0.005);
    lo -= pay; hi += pay;
    const adim = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2].find(a => (hi - lo) / a <= 6) || 0.25;
    const yy = v => ust + (hi - v) / (hi - lo) * (Y - ust - alt);
    const bant = (G - sol - sag) / oz.kollar.length, xx = i => sol + bant * (i + 0.5);
    const o = [`<svg viewBox="0 0 ${G} ${Y}" role="img" aria-labelledby="dgBaslik"><title id="dgBaslik">Yöntem başına mAP50-95: tekrarlar ve ortalama ± standart sapma</title>`];
    for (let t = Math.ceil(lo / adim) * adim; t <= hi + 1e-12; t += adim) {
      o.push(`<line class="dg-izgara" x1="${sol}" x2="${G - sag}" y1="${yy(t).toFixed(1)}" y2="${yy(t).toFixed(1)}"/>`,
        `<text class="dg-yazi" x="${sol - 8}" y="${(yy(t) + 4).toFixed(1)}" text-anchor="end">${ondalik(t, adim < 0.01 ? 3 : 2)}</text>`);
    }
    o.push(`<line class="dg-eksen" x1="${sol}" x2="${G - sag}" y1="${Y - alt}" y2="${Y - alt}"/>`);
    const taban = oz.kollar.find(k => k.kol === 'rastgele');
    if (taban) {
      o.push(`<line class="dg-taban-cizgi" x1="${sol}" x2="${G - sag}" y1="${yy(taban.ort).toFixed(1)}" y2="${yy(taban.ort).toFixed(1)}"/>`,
        `<text class="dg-taban-yazi" x="${G - sag}" y="${(yy(taban.ort) - 6).toFixed(1)}" text-anchor="end">rastgele ortalaması</text>`);
    }
    oz.kollar.forEach((k, i) => {
      const x = xx(i), w = Math.min(30, bant * 0.36);
      if (k.std != null) {
        o.push(`<line class="dg-std" x1="${x}" x2="${x}" y1="${yy(k.ort - k.std).toFixed(1)}" y2="${yy(k.ort + k.std).toFixed(1)}"/>`,
          `<line class="dg-std" x1="${x - w / 3}" x2="${x + w / 3}" y1="${yy(k.ort - k.std).toFixed(1)}" y2="${yy(k.ort - k.std).toFixed(1)}"/>`,
          `<line class="dg-std" x1="${x - w / 3}" x2="${x + w / 3}" y1="${yy(k.ort + k.std).toFixed(1)}" y2="${yy(k.ort + k.std).toFixed(1)}"/>`);
      }
      o.push(`<line class="dg-ort" x1="${x - w}" x2="${x + w}" y1="${yy(k.ort).toFixed(1)}" y2="${yy(k.ort).toFixed(1)}"><title>${kacis(k.ad)}: ortalama ${ondalik(k.ort)}</title></line>`);
      k.noktalar.forEach((v, t) => {
        // Tekrar noktaları kolun kendi bandında, ortalama çizgisinin üstünde yan yana (dar ekranda komşu kola taşmaz)
        const dx = (t - (k.noktalar.length - 1) / 2) * Math.min(10, bant * 0.14);
        o.push(`<circle class="dg-nokta${k.kol === 'rastgele' ? ' taban' : ''}" cx="${(x + dx).toFixed(1)}" cy="${yy(v).toFixed(1)}" r="4.5"><title>${kacis(k.ad)}, tekrar ${t + 1}: ${ondalik(v)}</title></circle>`);
      });
      const kaydir = bant < 90 && i % 2 ? 15 : 0;   // dar ekranda komşu adlar çakışmasın: iki sıra
      o.push(`<text class="dg-kol" x="${x}" y="${Y - alt + 18 + kaydir}" text-anchor="middle">${kacis(k.kisa)}</text>`);
    });
    o.push(`<text class="dg-yazi" x="12" y="${ust + 4}" transform="rotate(-90 12 ${ust + 4})" text-anchor="end">mAP50-95</text>`, '</svg>');
    return o.join('');
  }

  function tabloSatirlari(oz) {
    return oz.kollar.map(k => {
      const ortStd = ondalik(k.ort) + (k.std != null ? ' ± ' + ondalik(k.std) : '');
      let fark = '–';
      if (k.kol === 'rastgele') fark = 'taban';
      else if (k.fark && sayi(k.fark.ortalama)) fark = (k.fark.ortalama >= 0 ? '+' : '−') + ondalik(Math.abs(k.fark.ortalama)) + (sayi(k.fark.std) ? ' ± ' + ondalik(k.fark.std) : '');
      const yorum = k.kol === 'rastgele' ? '' : (k.fark && k.fark.yorum ? k.fark.yorum : '–');
      return `<tr><td>${kacis(k.ad)}</td><td>${k.noktalar.length}</td><td>${ortStd}</td><td>${fark}</td><td>${kacis(yorum)}</td></tr>`;
    }).join('');
  }

  const SAF = { rng, veriUret, secRastgele, secBelirsizlik, secCoreSet, enBuyukBosluk, kmeans, secTypiClust, secProbCover,
    secPpal, ikiliEntropi, kararsizlik, sonucOzetle, durustlukMetni, grafikSvg, tabloSatirlari };
  if (typeof module !== 'undefined' && module.exports) module.exports = SAF;
  if (typeof document === 'undefined') return;

  /* ================================================================ tarayıcı */
  const $ = id => document.getElementById(id);
  const durum = { yontem: 'rastgele', tohum: 42, butce: 20, k: 40, delta: 0.07, oran: 4, csN: 0, csEtiketli: true, veri: null };
  const ADLAR = { rastgele: 'Rastgele', belirsizlik: 'Belirsizlik', coreset: 'Core-Set', typiclust: 'TypiClust', probcover: 'ProbCover', ppal: 'PPAL-DCUS' };
  let onbellek = {};   // yöntem -> sonuç (ayar değişince temizlenir)

  function renkler() {
    const s = getComputedStyle(document.body);
    const al = ad => s.getPropertyValue(ad).trim();
    return { nokta: al('--lab-nokta'), etiketli: al('--lab-etiketli'), cizgi: al('--lab-cizgi'), secilen: al('--lab-secilen'), sahne: al('--stage') || '#16222E' };
  }
  function rgba(hex, a) {
    const m = /^#?([0-9a-f]{6})$/i.exec(hex);
    if (!m) return hex;
    const n = parseInt(m[1], 16);
    return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
  }

  function hesapla() {
    const v = durum.veri, B = durum.butce, k = durum.yontem;
    if (onbellek[k]) return onbellek[k];
    let s;
    if (k === 'rastgele') s = { secilen: secRastgele(v, B, durum.tohum) };
    else if (k === 'belirsizlik') s = { secilen: secBelirsizlik(v, B) };
    else if (k === 'coreset') s = { adimlar: secCoreSet(v, B, durum.csEtiketli, durum.tohum) };
    else if (k === 'typiclust') s = secTypiClust(v, B, durum.k, durum.tohum);
    else if (k === 'probcover') s = secProbCover(v, B, durum.delta);
    else s = secPpal(v, B, durum.oran, durum.tohum);
    onbellek[k] = s;
    return s;
  }

  function tuvalHazirla() {
    const c = $('bulut'), dpr = window.devicePixelRatio || 1;
    const w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const ctx = c.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const pay = Math.max(10, Math.min(w, h) * 0.035);
    const o = Math.min((w - 2 * pay) / GEN, h - 2 * pay);
    const ox = (w - GEN * o) / 2, oy = (h - o) / 2;
    return { ctx, o, X: p => ox + p.x * o, Y: p => oy + p.y * o };
  }

  function kabuk(pts) {   // dışbükey zarf (monotone chain)
    const p = pts.slice().sort((a, b) => a.x - b.x || a.y - b.y);
    if (p.length < 3) return p;
    const cap = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
    const alt = [], ust = [];
    p.forEach(q => { while (alt.length > 1 && cap(alt[alt.length - 2], alt[alt.length - 1], q) <= 0) alt.pop(); alt.push(q); });
    p.slice().reverse().forEach(q => { while (ust.length > 1 && cap(ust[ust.length - 2], ust[ust.length - 1], q) <= 0) ust.pop(); ust.push(q); });
    return alt.slice(0, -1).concat(ust.slice(0, -1));
  }

  function ciz() {
    const v = durum.veri, N = v.noktalar, R = renkler(), s = hesapla();
    const { ctx, o, X, Y } = tuvalHazirla();
    const daire = (p, r) => { ctx.beginPath(); ctx.arc(X(p), Y(p), r, 0, 2 * Math.PI); };
    let secilen = s.secilen || [], yaricap = () => 3, renk = () => rgba(R.nokta, 0.7), ek = null;

    if (durum.yontem === 'belirsizlik') {
      renk = i => rgba(R.cizgi, 0.18 + 0.82 * N[i].belirsizlik);
      ek = 'Mavi koyulaştıkça model daha kararsız';
    } else if (durum.yontem === 'coreset') {
      const adim = s.adimlar.slice(0, durum.csN);
      secilen = adim.map(a => a.i);
      const son = adim[adim.length - 1];
      if (son && son.merkez >= 0) {
        ctx.setLineDash([5, 5]); ctx.strokeStyle = rgba(R.cizgi, 0.55); ctx.lineWidth = 1.2;
        daire(N[son.merkez], son.uzak * o); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = R.cizgi; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(X(N[son.merkez]), Y(N[son.merkez])); ctx.lineTo(X(N[son.i]), Y(N[son.i])); ctx.stroke();
      }
      ek = 'Kesik daire: son seçilen karenin uzaklığı';
    } else if (durum.yontem === 'typiclust') {
      s.gruplar.forEach(g => {
        const z = kabuk(g.uyeler.map(i => N[i]));
        if (z.length < 2) return;
        ctx.beginPath(); z.forEach((p, j) => (j ? ctx.lineTo(X(p), Y(p)) : ctx.moveTo(X(p), Y(p)))); ctx.closePath();
        const etk = g.etiketliBas > 0;
        ctx.setLineDash(etk ? [4, 4] : []);
        ctx.fillStyle = rgba(R.cizgi, etk ? 0.03 : 0.09); ctx.fill();
        ctx.strokeStyle = rgba(R.cizgi, etk ? 0.3 : 0.7); ctx.lineWidth = 1.2; ctx.stroke();
      });
      ctx.setLineDash([]);
      yaricap = i => 1.6 + 3.4 * s.tip[i];
      ek = 'Mavi çizgi: grup; kesikli grup etiketli olduğu için atlanır';
    } else if (durum.yontem === 'probcover') {
      const r = durum.delta * o;
      [...v.etiketli].forEach(i => { daire(N[i], r); ctx.fillStyle = rgba(R.etiketli, 0.07); ctx.fill(); });
      secilen.forEach(i => { daire(N[i], r); ctx.fillStyle = rgba(R.cizgi, 0.13); ctx.fill(); ctx.strokeStyle = rgba(R.cizgi, 0.6); ctx.lineWidth = 1; ctx.stroke(); });
      ek = 'Mavi daire: seçilen karenin şemsiyesi (δ)';
    } else if (durum.yontem === 'ppal') {
      const h = new Set(s.havuz);
      renk = i => (h.has(i) ? rgba(R.cizgi, 0.95) : rgba(R.nokta, 0.45));
      ek = 'Mavi: en kararsız aday havuzu';
    }

    const sec = new Set(secilen);
    v.havuz.forEach(i => { if (sec.has(i)) return; daire(N[i], yaricap(i)); ctx.fillStyle = renk(i); ctx.fill(); });
    ctx.fillStyle = R.etiketli; ctx.strokeStyle = R.sahne; ctx.lineWidth = 1.5;
    v.etiketli.forEach(i => { ctx.beginPath(); ctx.rect(X(N[i]) - 4.5, Y(N[i]) - 4.5, 9, 9); ctx.fill(); ctx.stroke(); });
    secilen.forEach(i => { daire(N[i], Math.max(5, yaricap(i) + 1.5)); ctx.fillStyle = R.secilen; ctx.fill(); ctx.strokeStyle = R.sahne; ctx.lineWidth = 2; ctx.stroke(); });

    $('lejantEk').hidden = !ek;
    $('lejantEkMetin').textContent = ek || '';
    olculeriYaz(s, secilen);
  }

  function olculeriYaz(s, secilen) {
    const v = durum.veri, N = v.noktalar, y = durum.yontem;
    let ozet = `${ADLAR[y]}: ${secilen.length} kare seçildi.`;
    if (y === 'coreset') {
      const merk = new Set([...(durum.csEtiketli ? v.etiketli : []), ...secilen]);
      const bosluk = merk.size ? enBuyukBosluk(v, merk) : null;
      $('csAdim').textContent = String(durum.csN);
      $('csUzak').textContent = bosluk == null ? '–' : ondalik(bosluk, 2);
      $('csIleri').disabled = durum.csN >= s.adimlar.length;
      const aykiri = secilen.filter(i => N[i].grup < 0).length;
      ozet += ` Bunların ${aykiri} tanesi hiçbir gruba ait olmayan aykırı kare.`;
      if (!durum.csN) ozet = 'Core-Set: henüz kare seçilmedi. “Bir sonraki kareyi seç” düğmesine bas.';
    } else if (y === 'typiclust') {
      $('tcAtlanan').textContent = String(s.atlanan);
      $('tcBos').textContent = String(s.bos);
      ozet += ` ${s.atlanan} grup etiketli olduğu için atlandı.`;
    } else if (y === 'probcover') {
      $('pcOrtme').textContent = '%' + Math.round(s.ortme * 100);
      $('pcSaflik').textContent = '%' + Math.round(s.saflik * 100);
      ozet += ` Havuzun %${Math.round(s.ortme * 100)}'i örtülü.`;
    } else if (y === 'ppal') {
      $('ppHavuz').textContent = String(s.havuz.length);
      const u = secilen.reduce((a, i) => a + N[i].U, 0) / Math.max(1, secilen.length);
      $('ppU').textContent = ondalik(u, 2);
      ozet += ` Aday havuzu ${s.havuz.length} kare.`;
    } else if (y === 'belirsizlik') {
      const gruplar = new Set(secilen.map(i => N[i].grup)).size;
      ozet += ` Seçilenler yalnız ${gruplar} farklı sahne grubundan.`;
    } else {
      const gruplar = new Set(secilen.filter(i => N[i].grup >= 0).map(i => N[i].grup)).size;
      ozet += ` Seçilenler ${gruplar} sahne grubuna dağıldı.`;
    }
    $('bulut').setAttribute('aria-label', 'Örnek veri nokta bulutu. ' + ozet);
    $('bulutOzet').textContent = ozet;
  }

  function yenidenHesapla() { onbellek = {}; ciz(); }

  function sekmeSec(yontem, odakla) {
    durum.yontem = yontem;
    document.querySelectorAll('.yontem-sekmeler [role=tab]').forEach(b => {
      const acik = b.dataset.yontem === yontem;
      b.setAttribute('aria-selected', String(acik));
      b.tabIndex = acik ? 0 : -1;
      if (acik && odakla) b.focus();
    });
    document.querySelectorAll('.yontem-kart').forEach(k => { k.hidden = k.id !== 'kart-' + yontem; });
    ciz();
  }

  function guvenGuncelle() {
    const p = Number($('guven').value) / 100;
    $('guvenDeger').value = ondalik(p, 2);
    $('guvenCubuk').style.setProperty('--p', p);
    $('puanU').textContent = ondalik(kararsizlik(p), 2);
    $('puanH').textContent = ondalik(ikiliEntropi(p), 2);
    const svg = $('entropiEgri');
    const X = q => 20 + q * 210, Y = h => 72 - h * 60;
    if (!svg.dataset.hazir) {
      let d = '';
      for (let i = 0; i <= 100; i++) d += (i ? 'L' : 'M') + X(i / 100).toFixed(1) + ' ' + Y(ikiliEntropi(i / 100)).toFixed(1);
      svg.innerHTML = `<line class="eksen" x1="20" x2="230" y1="72" y2="72"/><path class="egri" d="${d}"/>`
        + '<text x="20" y="86" text-anchor="middle">0</text><text x="125" y="86" text-anchor="middle">0,5</text>'
        + '<text x="230" y="86" text-anchor="middle">1</text><text x="125" y="9" text-anchor="middle">en kararsız</text>'
        + '<circle class="imlec" r="6"/>';
      svg.dataset.hazir = '1';
    }
    const c = svg.querySelector('.imlec');
    c.setAttribute('cx', X(p).toFixed(1)); c.setAttribute('cy', Y(ikiliEntropi(p)).toFixed(1));
  }

  function bagla() {
    const sekmeler = [...document.querySelectorAll('.yontem-sekmeler [role=tab]')];
    sekmeler.forEach((b, i) => {
      b.addEventListener('click', () => sekmeSec(b.dataset.yontem));
      b.addEventListener('keydown', e => {
        const yon = { ArrowRight: 1, ArrowLeft: -1, Home: -i, End: sekmeler.length - 1 - i }[e.key];
        if (yon === undefined) return;
        e.preventDefault();
        sekmeSec(sekmeler[(i + yon + sekmeler.length) % sekmeler.length].dataset.yontem, true);
      });
    });
    $('butce').addEventListener('input', e => {
      durum.butce = Number(e.target.value); $('butceDeger').value = String(durum.butce);
      durum.csN = Math.min(durum.csN, durum.butce); yenidenHesapla();
    });
    $('tohumDegistir').addEventListener('click', () => {
      durum.tohum += 1; $('tohumDeger').textContent = String(durum.tohum);
      durum.veri = veriUret(durum.tohum); durum.csN = 0; yenidenHesapla();
    });
    $('kSayisi').addEventListener('input', e => { durum.k = Number(e.target.value); $('kDeger').value = String(durum.k); yenidenHesapla(); });
    $('delta').addEventListener('input', e => { durum.delta = Number(e.target.value) / 100; $('deltaDeger').value = ondalik(durum.delta, 2); yenidenHesapla(); });
    $('havuzOrani').addEventListener('input', e => { durum.oran = Number(e.target.value); $('havuzDeger').value = String(durum.oran); yenidenHesapla(); });
    $('csIleri').addEventListener('click', () => { durum.csN = Math.min(durum.csN + 1, durum.butce); ciz(); });
    $('csHepsi').addEventListener('click', () => { durum.csN = durum.butce; ciz(); });
    $('csSifirla').addEventListener('click', () => { durum.csN = 0; ciz(); });
    $('csEtiketli').addEventListener('change', e => { durum.csEtiketli = e.target.checked; durum.csN = 0; yenidenHesapla(); });
    $('guven').addEventListener('input', guvenGuncelle);
    let bekle = 0;
    const yeniden = () => { cancelAnimationFrame(bekle); bekle = requestAnimationFrame(() => { ciz(); deneyCiz(); }); };
    if ('ResizeObserver' in window) new ResizeObserver(yeniden).observe($('bulut')); else window.addEventListener('resize', yeniden);
    document.addEventListener('tema-degisti', yeniden);
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', yeniden);
  }

  /* ---------------------------------------------------------------- deney bölümü */
  let sonOzet = null;
  function deneyCiz() {
    if (!sonOzet) return;
    $('deneyGrafik').innerHTML = grafikSvg(sonOzet, $('deneyGrafik').clientWidth || 720);
  }

  function deneyGoster(j, kaynak) {
    const oz = sonucOzetle(j);
    sonOzet = oz;
    $('deneyBos').hidden = !!oz;
    $('deneyTabloKap').hidden = !oz;
    $('deneyYorum').hidden = !oz;
    $('deneyKaynak').textContent = kaynak;
    if (!oz) { $('deneyGrafik').innerHTML = ''; return; }
    deneyCiz();
    $('deneyTablo').querySelector('tbody').innerHTML = tabloSatirlari(oz);
    $('deneyYorum').textContent = durustlukMetni(oz);
  }

  async function jsonAl(url) {
    const r = await fetch(url, { cache: 'no-store', credentials: 'same-origin' });
    if (!r.ok) return { durum: r.status };
    try { return { veri: await r.json() }; } catch (e) { return { bozuk: true }; }
  }

  async function deneyYukle() {
    const notlar = [];
    // 1) Sunucudan bağımsız dosya: yönetici gece deneyinin sonuc.json'ını buraya koyar. Yoksa sessizce API'ye düşülür.
    try {
      const d = await jsonAl('/static/sayfalar/al-lab-sonuc.json');
      if (d.veri) { deneyGoster(d.veri, 'Kaynak: frontend/sayfalar/al-lab-sonuc.json (sunucudan bağımsız dosya).'); return true; }
      if (d.bozuk) notlar.push('al-lab-sonuc.json okunamadı (geçerli JSON değil); sunucudaki deneye bakıldı.');
    } catch (e) { /* ağ yok: API de olmayacak, aşağıda boş durum */ }
    // 2) Sunucuda bu oturumda başlatılan son deney (yalnız yönetici; etiketçiye 403 → boş durum)
    try {
      const d = await jsonAl('/api/deney/durum');
      const id = d.veri && d.veri.id;
      if (id) {
        const s = await jsonAl('/api/deney/' + encodeURIComponent(id) + '/sonuc');
        if (s.veri) {
          const yazi = `Kaynak: sunucudaki deney ${id}${d.veri.calisiyor ? ' (hâlâ sürüyor)' : ''}.`;
          if (!sonucOzetle(s.veri)) notlar.push(`Deney ${id} başladı; henüz tamamlanan ölçüm yok.`);
          deneyGoster(s.veri, [yazi, ...notlar].join(' '));
          return true;
        }
      }
    } catch (e) { notlar.push('Sunucuya ulaşılamadı.'); }
    deneyGoster(null, notlar.join(' '));
    return true;
  }

  function kur() {
    durum.veri = veriUret(durum.tohum);
    bagla();
    guvenGuncelle();
    sekmeSec('rastgele');
    deneyYukle();
    const d = $('deneyYenile');
    if (window.dugmeIsle) window.dugmeIsle(d, deneyYukle, { yukleniyor: 'Yenileniyor…', basarili: 'Güncellendi' });
    else d.addEventListener('click', deneyYukle);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', kur); else kur();
})();
