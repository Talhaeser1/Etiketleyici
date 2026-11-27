/* SHIFT dersi: saf hesaplar ve küçük deneme.
   Oyuncak yorum: sahne kesmelerinden bölümle, bütçeyi bölüm içi değişime göre paylaştır,
   her bölümde biriken değişimi eşit dilimlere bölüp dilim ortasına en yakın kareyi al.
   Makalenin kesin kuralı ders notlarımızda yok; bu kod yalnız fikri gösterir. */
(function (root) {
  'use strict';
  const yuvarla = v => Math.round(v * 100) / 100;

  /* Komşu kare benzerliklerinden (SSIM, 1 = aynı) değişim: 1 − benzerlik. */
  const degisim = benzerlikler => benzerlikler.map(s => yuvarla(1 - s));

  /* Değişimi baştan biriktirir; ilk karenin birikimi 0'dır (kare sayısı = değişim sayısı + 1). */
  const birikim = degisimler => degisimler.reduce((acc, d) => { acc.push(yuvarla(acc[acc.length - 1] + d)); return acc; }, [0]);

  /* Tek adımdaki değişim eşiği aşarsa sahne kesmesi say; kareleri bölümlere ayır.
     Bölüm: { bas, son } (0 tabanlı kare sırası), toplam = bölüm içindeki değişim (kesme hariç). */
  const bolumle = (degisimler, esik) => {
    const bolumler = [];
    let bas = 0, toplam = 0;
    degisimler.forEach((d, i) => {
      if (d >= esik) { bolumler.push({ bas, son: i, toplam: yuvarla(toplam) }); bas = i + 1; toplam = 0; }
      else toplam += d;
    });
    bolumler.push({ bas, son: degisimler.length, toplam: yuvarla(toplam) });
    return bolumler;
  };

  /* Bütçeyi bölümlere paylaştır: bütçe yetiyorsa her bölüme önce 1 kare,
     kalanı bölüm içi değişime oranla (en büyük kalan yöntemi). Bir bölüme kare sayısından fazla pay verilmez. */
  const butceDagit = (bolumler, butce) => {
    const n = bolumler.length;
    const kapasite = bolumler.map(b => b.son - b.bas + 1);
    const pay = bolumler.map(() => (butce >= n ? 1 : 0));
    let kalan = Math.min(butce, kapasite.reduce((a, b) => a + b, 0)) - pay.reduce((a, b) => a + b, 0);
    while (kalan > 0) {
      const acik = bolumler.map((b, i) => i).filter(i => pay[i] < kapasite[i]);
      const agirlik = acik.reduce((s, i) => s + bolumler[i].toplam, 0);
      const oran = acik.map(i => {
        const p = agirlik > 0 ? kalan * bolumler[i].toplam / agirlik : kalan / acik.length;
        const tam = Math.floor(p + 1e-9);
        return { i, tam, artik: p - tam };
      });
      let verilen = 0;
      oran.forEach(o => { const t = Math.min(o.tam, kapasite[o.i] - pay[o.i]); pay[o.i] += t; verilen += t; });
      oran.sort((a, b) => b.artik - a.artik || a.i - b.i)
        .forEach(o => { if (verilen < kalan && pay[o.i] < kapasite[o.i]) { pay[o.i] += 1; verilen += 1; } });
      kalan -= verilen;
    }
    return pay;
  };

  /* Bir bölümden `adet` kare seç: bölüm içi birikimi eşit dilimlere böl,
     her dilimin ortasına birikimi en yakın, henüz seçilmemiş kareyi al. */
  const sec = (degisimler, bolum, adet) => {
    const ic = birikim(degisimler.slice(bolum.bas, bolum.son));
    const toplam = ic[ic.length - 1];
    const secilen = [];
    for (let k = 0; k < adet; k++) {
      const hedef = toplam * (k + 0.5) / adet;
      const aday = ic.map((c, j) => ({ j, fark: Math.abs(c - hedef) }))
        .filter(a => !secilen.includes(bolum.bas + a.j))
        .sort((a, b) => a.fark - b.fark || a.j - b.j)[0];
      if (aday) secilen.push(bolum.bas + aday.j);
    }
    return secilen.sort((a, b) => a - b);
  };

  /* Bütün akış: benzerlik → değişim → bölüm → pay → seçilen kareler (1 tabanlı kare numarası). */
  const shift = (benzerlikler, butce, esik) => {
    const d = degisim(benzerlikler);
    const bolumler = bolumle(d, esik);
    const pay = butceDagit(bolumler, butce);
    const kareler = bolumler.flatMap((b, i) => sec(d, b, pay[i])).map(i => i + 1);
    return { degisimler: d, bolumler, pay, kareler };
  };

  /* Oyuncak video: 16 kare, 3 sahne (park, sokak, mutfak). Deney sonucu değildir. */
  const oyuncak = {
    sahneler: ['Park', 'Sokak', 'Mutfak'],
    benzerlikler: [0.99, 0.99, 0.98, 0.99, 0.25, 0.80, 0.75, 0.85, 0.78, 0.82, 0.20, 0.92, 0.90, 0.95, 0.93],
    esik: 0.5,
    butce: 6
  };

  const hesap = { degisim, birikim, bolumle, butceDagit, sec, shift, oyuncak };
  root.DersSHIFT = { hesap };
  if (typeof module !== 'undefined') module.exports = root.DersSHIFT;
  if (typeof document === 'undefined') return;

  /* Deneme: bütçe kaydırıcısı hangi karelerin seçildiğini gösterir. */
  const kur = () => {
    const kutu = document.getElementById('deneme');
    if (!kutu) return;
    const giris = kutu.querySelector('input[type=range]');
    const cikti = kutu.querySelector('output');
    const kareler = kutu.querySelectorAll('[data-kare]');
    if (!giris || !cikti) return;
    const guncelle = () => {
      const butce = Number(giris.value);
      const s = shift(oyuncak.benzerlikler, butce, oyuncak.esik);
      const paylar = oyuncak.sahneler.map((ad, i) => ad + ' ' + s.pay[i]).join(', ');
      cikti.textContent = 'Bütçe ' + butce + ' kare → ' + paylar + '. Seçilen kareler: ' + s.kareler.join(', ') + '.';
      kareler.forEach(el => {
        const secili = s.kareler.includes(Number(el.dataset.kare));
        el.classList.toggle('f-altin2', secili);
        el.classList.toggle('s-altin', secili);
        el.classList.toggle('f-kagit', !secili);
        el.classList.toggle('s-cizgi', !secili);
        el.setAttribute('stroke-width', secili ? '3' : '1.5');
      });
    };
    giris.addEventListener('input', guncelle);
    guncelle();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', kur); else kur();
})(typeof window !== 'undefined' ? window : globalThis);
