/* Active Teacher dersi: saf hesaplar ve küçük deneme (güven eşiği kaydırıcısı). */
(function (root) {
  'use strict';
  const yuvarla = (x, b = 2) => Math.round(x * 10 ** b) / 10 ** b;

  /* İki seçenekli kararsızlık (bit): 0 = tam emin, 1 = yazı tura. */
  const entropi = p => {
    const q = Math.max(1e-9, Math.min(1 - 1e-9, Number(p)));
    return -(q * Math.log2(q) + (1 - q) * Math.log2(1 - q));
  };

  /* Eşiğin üstündeki kutular sahte etiket olur; gerçekle karşılaştırma sayılır.
     kutular: [{sinif, guven, gercek}] (gercek: kutu gerçek bir nesneye denk geliyor mu)
     toplamGercek: karede/havuzda gerçekte kaç nesne var. */
  const sahteEtiketle = (kutular, esik, toplamGercek) => {
    const sahte = kutular.filter(k => k.guven >= esik);
    const dogru = sahte.filter(k => k.gercek).length;
    const yanlis = sahte.length - dogru;
    const toplam = toplamGercek ?? kutular.filter(k => k.gercek).length;
    return { sahte, dogru, yanlis, kacan: Math.max(0, toplam - dogru), atilan: kutular.length - sahte.length };
  };

  /* Öğretmen = öğrencinin yavaş ortalaması: yeni = m·öğretmen + (1−m)·öğrenci. */
  const ema = (ogretmen, ogrenci, m = 0.99) => m * ogretmen + (1 - m) * ogrenci;

  /* Bir karenin üç ham ölçüsü (öğretmenin kutularından). */
  const olculer = kare => {
    const k = kare.kutular;
    return {
      zorluk: k.length ? k.reduce((s, x) => s + entropi(x.guven), 0) / k.length : 0,
      bilgi: k.reduce((s, x) => s + x.guven, 0),
      cesitlilik: new Set(k.map(x => x.sinif)).size
    };
  };

  /* Her ölçü havuzdaki en büyüğe bölünür (0–1), sonra üçü toplanır (0–3). */
  const karePuanlari = kareler => {
    const ham = kareler.map(olculer);
    const enb = a => Math.max(...ham.map(h => h[a]), 0) || 1;
    const zm = enb('zorluk'), bm = enb('bilgi'), cm = enb('cesitlilik');
    return kareler.map((kare, i) => ({
      ad: kare.ad, ...ham[i],
      puan: ham[i].zorluk / zm + ham[i].bilgi / bm + ham[i].cesitlilik / cm
    }));
  };

  /* En yüksek puanlı `butce` kare insana gider (adları, puan sırasıyla). */
  const insanaGidecek = (kareler, butce) =>
    karePuanlari(kareler).sort((a, b) => b.puan - a.puan).slice(0, Math.max(0, butce)).map(p => p.ad);

  /* Kare karşılaştırması: modelin kutuları gerçekle yan yana. */
  const karsilastir = kare => ({
    dogru: kare.kutular.filter(k => k.gercek).length,
    yanlis: kare.kutular.filter(k => !k.gercek).length,
    kacan: kare.kacan || 0
  });

  /* Oyuncak veri (deney sonucu değildir). */
  const oyuncakKutular = [
    { sinif: 'araba', guven: 0.97, gercek: true },
    { sinif: 'yaya', guven: 0.93, gercek: true },
    { sinif: 'köpek', guven: 0.91, gercek: false },
    { sinif: 'bisiklet', guven: 0.84, gercek: true },
    { sinif: 'araba', guven: 0.76, gercek: true },
    { sinif: 'yaya', guven: 0.62, gercek: false },
    { sinif: 'kedi', guven: 0.55, gercek: true },
    { sinif: 'araba', guven: 0.41, gercek: false }
  ];
  const oyuncakToplamGercek = 6;
  const oyuncakKareler = [
    { ad: 'K1', kutular: [{ sinif: 'araba', guven: 0.96, gercek: true }, { sinif: 'araba', guven: 0.94, gercek: true }], kacan: 0 },
    { ad: 'K2', kutular: [{ sinif: 'köpek', guven: 0.55, gercek: true }, { sinif: 'yaya', guven: 0.60, gercek: true }, { sinif: 'bisiklet', guven: 0.48, gercek: false }], kacan: 1 },
    { ad: 'K3', kutular: [{ sinif: 'yaya', guven: 0.92, gercek: true }], kacan: 0 },
    { ad: 'K4', kutular: [{ sinif: 'araba', guven: 0.51, gercek: true }, { sinif: 'araba', guven: 0.58, gercek: false }], kacan: 1 },
    { ad: 'K5', kutular: [{ sinif: 'araba', guven: 0.90, gercek: true }, { sinif: 'yaya', guven: 0.70, gercek: true }, { sinif: 'bisiklet', guven: 0.65, gercek: true }, { sinif: 'otobüs', guven: 0.52, gercek: false }], kacan: 0 },
    { ad: 'K6', kutular: [{ sinif: 'araba', guven: 0.95, gercek: true }, { sinif: 'araba', guven: 0.93, gercek: true }], kacan: 0 }
  ];

  const hesap = { yuvarla, entropi, sahteEtiketle, ema, olculer, karePuanlari, insanaGidecek, karsilastir };
  root.DersActiveTeacher = { hesap, oyuncakKutular, oyuncakToplamGercek, oyuncakKareler };
  if (typeof module !== 'undefined') module.exports = root.DersActiveTeacher;
  if (typeof document === 'undefined') return;

  const kaydirici = document.querySelector('#esik');
  const sonuc = document.querySelector('#esik-sonuc');
  if (!kaydirici || !sonuc) return;
  const yaz = () => {
    const esik = Number(kaydirici.value) / 100;
    const r = sahteEtiketle(oyuncakKutular, esik, oyuncakToplamGercek);
    sonuc.textContent = `Eşik ${esik.toFixed(2).replace('.', ',')}: ${r.sahte.length} kutu sahte etiket olur — ${r.dogru} doğru, ${r.yanlis} yanlış; ${r.kacan} gerçek nesne kaçırılır.`;
  };
  kaydirici.addEventListener('input', yaz);
  yaz();
})(typeof window !== 'undefined' ? window : globalThis);
