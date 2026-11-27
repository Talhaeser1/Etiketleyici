/* MaxHerding dersi: saf hesaplar ve küçük deneme. */
(function (root) {
  'use strict';

  /* Oyuncak harita: her kare iki sayılık bir vektör (gerçekte yüzlerce sayı olur). */
  const OYUNCAK = {
    noktalar: [
      { ad: 'A', x: 1, y: 2 }, { ad: 'B', x: 2, y: 1 }, { ad: 'C', x: 2, y: 3 },
      { ad: 'D', x: 6, y: 7 }, { ad: 'E', x: 7, y: 7 }, { ad: 'F', x: 7, y: 8 },
      { ad: 'G', x: 8, y: 6 }, { ad: 'H', x: 8, y: 2 }, { ad: 'I', x: 9, y: 1 },
      { ad: 'J', x: 9, y: 3 }
    ],
    etiketliler: [0],
    sigma: 1.5
  };

  const uzaklik2 = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2;
  /* Gauss çekirdeği: aynı yer 1, uzaklaştıkça 0'a iner. */
  const cekirdek = (a, b, sigma) => Math.exp(-uzaklik2(a, b) / (2 * sigma * sigma));

  /* Her karenin şu anki kapsaması: seçilenlerden kendisine en yakın olanın çekirdek değeri. */
  const kapsamaListesi = (noktalar, secilenler, sigma) =>
    noktalar.map(n => secilenler.reduce((en, s) => Math.max(en, cekirdek(n, noktalar[s], sigma)), 0));

  const ortalama = liste => (liste.length ? liste.reduce((t, v) => t + v, 0) / liste.length : 0);
  const kapsama = (noktalar, secilenler, sigma) => ortalama(kapsamaListesi(noktalar, secilenler, sigma));

  /* kazanç(x) = ortalama_i max(0, k(x, i) − şu_anki_kapsama_i) */
  const kazanc = (noktalar, aday, mevcut, sigma) =>
    ortalama(noktalar.map((n, i) => Math.max(0, cekirdek(noktalar[aday], n, sigma) - mevcut[i])));

  /* Açgözlü seçim. Döner: her turda seçilen kare, o turdaki tüm kazançlar ve tur sonu kapsama. */
  const sec = (noktalar, butce, sigma, etiketliler = []) => {
    const secilenler = etiketliler.slice();
    const turlar = [];
    for (let t = 0; t < butce && secilenler.length < noktalar.length; t += 1) {
      const mevcut = kapsamaListesi(noktalar, secilenler, sigma);
      const kazanclar = noktalar.map((_, i) => (secilenler.includes(i) ? null : kazanc(noktalar, i, mevcut, sigma)));
      let enIyi = -1;
      kazanclar.forEach((k, i) => { if (k !== null && (enIyi < 0 || k > kazanclar[enIyi])) enIyi = i; });
      secilenler.push(enIyi);
      turlar.push({ secilen: enIyi, kazanclar, kapsama: kapsama(noktalar, secilenler, sigma) });
    }
    return { secilenler: secilenler.slice(etiketliler.length), turlar, baslangic: kapsama(noktalar, etiketliler, sigma) };
  };

  const yuzde = v => `%${Math.round(v * 100)}`;

  const hesap = { OYUNCAK, uzaklik2, cekirdek, kapsamaListesi, kapsama, kazanc, sec, yuzde };
  root.DersMaxHerding = { hesap };
  if (typeof module !== 'undefined') module.exports = root.DersMaxHerding;
  if (typeof document === 'undefined') return;

  /* Deneme: bütçe kaydırıcısı ve σ düğmeleri; seçilen kareler haritada altın renge döner. */
  const OLCEK = 24; /* haritada 1 birim = 24 piksel */
  const kur = () => {
    const kutu = document.getElementById('deneme');
    if (!kutu) return;
    const kaydirici = kutu.querySelector('#mh-butce');
    const sonuc = kutu.querySelector('.sonuc');
    const dugmeler = Array.from(kutu.querySelectorAll('[data-sigma]'));
    let sigma = OYUNCAK.sigma;
    const ciz = () => {
      const butce = Number(kaydirici.value);
      const s = sec(OYUNCAK.noktalar, butce, sigma, OYUNCAK.etiketliler);
      OYUNCAK.noktalar.forEach((n, i) => {
        const daire = kutu.querySelector(`[data-nokta="${n.ad}"]`);
        const isik = kutu.querySelector(`[data-isik="${n.ad}"]`);
        const etiketli = OYUNCAK.etiketliler.includes(i);
        const secili = s.secilenler.includes(i);
        if (isik) {
          isik.setAttribute('r', String(Math.round(sigma * OLCEK)));
          isik.setAttribute('fill-opacity', etiketli || secili ? '0.25' : '0');
        }
        if (daire && !etiketli) daire.setAttribute('class', secili ? 'f-altin s-ink' : 'f-kagit s-ink');
      });
      const adlar = s.secilenler.map(i => OYUNCAK.noktalar[i].ad).join(', ') || 'hiçbiri';
      const son = butce ? s.turlar[s.turlar.length - 1].kapsama : s.baslangic;
      sonuc.textContent = `Bütçe ${butce}: seçilenler ${adlar}. Kapsama ${yuzde(s.baslangic)} → ${yuzde(son)}.`;
    };
    kaydirici.addEventListener('input', ciz);
    dugmeler.forEach(d => d.addEventListener('click', () => {
      sigma = Number(d.dataset.sigma);
      dugmeler.forEach(x => x.setAttribute('aria-pressed', String(x === d)));
      ciz();
    }));
    ciz();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', kur);
  else kur();
})(typeof window !== 'undefined' ? window : globalThis);
