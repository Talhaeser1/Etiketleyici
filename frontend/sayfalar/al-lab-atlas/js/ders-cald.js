/* CALD dersi: saf hesaplar ve küçük deneme.
   Kutu: [x1, y1, x2, y2] piksel. Tahmin: { sinif, kutu }.
   Ders sürümü sadedir: kutu puanı = IoU (sınıf aynıysa), sınıf değiştiyse ya da eşi yoksa 0;
   karenin puanı = en zayıf kutunun puanı (makaledeki gibi ortalama değil en kötü bölge). */
(function (root) {
  'use strict';

  function iou(a, b) {
    const w = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]));
    const h = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
    const kesisim = w * h;
    const birlesim = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kesisim;
    return birlesim > 0 ? kesisim / birlesim : 0;
  }

  /* Yatay ayna: x eksenini resim genişliğine göre ters çevirir. İki kez uygulamak kutuyu geri getirir. */
  function aynala(kutu, genislik) {
    return [genislik - kutu[2], kutu[1], genislik - kutu[0], kutu[3]];
  }

  /* Her normal tahmine, aynalı görüntüdeki (geri çevrilmiş) en çok örtüşen tahmini eş yapar.
     Bir tahmin yalnız bir kez eşlenir. Eşi olmayanlar (kaybolan ya da yeni beliren) 0 puan alır. */
  function eslestir(normal, aynaliGeri) {
    const kullanildi = new Set();
    const ciftler = normal.map(t => {
      let enIyi = -1, enIyiIou = 0;
      aynaliGeri.forEach((u, i) => {
        if (kullanildi.has(i)) return;
        const deger = iou(t.kutu, u.kutu);
        if (deger > enIyiIou) { enIyi = i; enIyiIou = deger; }
      });
      if (enIyi < 0) return { normal: t, aynali: null, iou: 0, puan: 0 };
      kullanildi.add(enIyi);
      const u = aynaliGeri[enIyi];
      return { normal: t, aynali: u, iou: enIyiIou, puan: u.sinif === t.sinif ? enIyiIou : 0 };
    });
    aynaliGeri.forEach((u, i) => {
      if (!kullanildi.has(i)) ciftler.push({ normal: null, aynali: u, iou: 0, puan: 0 });
    });
    return ciftler;
  }

  /* Karenin tutarlılık puanı (0..1): en zayıf kutunun puanı. Hiç kutu yoksa anlaşmazlık da yoktur: 1. */
  function tutarlilik(normal, aynaliHam, genislik) {
    const geri = aynaliHam.map(u => ({ sinif: u.sinif, kutu: aynala(u.kutu, genislik) }));
    const ciftler = eslestir(normal, geri);
    return ciftler.length ? Math.min(...ciftler.map(c => c.puan)) : 1;
  }

  /* Tutarlılığı en düşük kareler önce; eşitlikte sıra korunur. adet kadarını seçer. */
  function sirala(kareler, adet) {
    const puanli = kareler.map((k, i) => ({ ad: k.ad, puan: tutarlilik(k.normal, k.aynali, k.genislik), i }));
    puanli.sort((a, b) => a.puan - b.puan || a.i - b.i);
    return puanli.slice(0, adet).map(k => k.ad);
  }

  /* Oyuncak örnek: sayfadaki tablo bu verilerden hesaplanır. Aynalı tahminler aynalı resmin koordinatındadır. */
  const W = 640;
  const ornekKareler = [
    { ad: 'Sokak', genislik: W,
      normal: [{ sinif: 'insan', kutu: [100, 80, 160, 220] }, { sinif: 'araba', kutu: [300, 120, 480, 220] }],
      aynali: [{ sinif: 'insan', kutu: [478, 82, 538, 222] }, { sinif: 'araba', kutu: [160, 120, 340, 220] }] },
    { ad: 'Park', genislik: W,
      normal: [{ sinif: 'köpek', kutu: [200, 150, 300, 230] }],
      aynali: [{ sinif: 'kedi', kutu: [340, 150, 440, 230] }] },
    { ad: 'Market', genislik: W,
      normal: [{ sinif: 'insan', kutu: [250, 60, 330, 240] }],
      aynali: [{ sinif: 'insan', kutu: [290, 60, 370, 240] }] },
    { ad: 'Otopark', genislik: W,
      normal: [{ sinif: 'araba', kutu: [40, 100, 240, 200] }, { sinif: 'bisiklet', kutu: [400, 140, 470, 210] }],
      aynali: [{ sinif: 'araba', kutu: [400, 100, 600, 200] }] },
    { ad: 'Çiftlik', genislik: W,
      normal: [{ sinif: 'inek', kutu: [120, 90, 320, 230] }],
      aynali: [{ sinif: 'inek', kutu: [322, 90, 522, 230] }] }
  ];

  /* Deneme: aynalı görüntüde kutu dx piksel kayarsa (genişlik 80, yükseklik 140 olan kutu) IoU ne olur? */
  function kaymaIou(dx) {
    return iou([100, 40, 180, 180], [100 + dx, 40, 180 + dx, 180]);
  }

  function yorum(puan) {
    if (puan >= 0.8) return 'model iki görüntüde aynı şeyi söylüyor; bu kareyi büyük ihtimalle biliyor.';
    if (puan >= 0.5) return 'model biraz kararsız; kare aday listesine girebilir.';
    return 'model fikrini değiştiriyor; bu kare öğretici, etiketlemeye aday.';
  }

  const hesap = { iou, aynala, eslestir, tutarlilik, sirala, kaymaIou, yorum, ornekKareler };
  root.DersCALD = { hesap };
  if (typeof module !== 'undefined') module.exports = root.DersCALD;
  if (typeof document === 'undefined') return;

  const kaydirici = document.querySelector('#kayma');
  const sonuc = document.querySelector('#deneme-sonuc');
  const kutu = document.querySelector('#deneme-kutu');
  if (!kaydirici || !sonuc) return;
  const virgul = n => n.toFixed(2).replace('.', ',');
  function guncelle() {
    const dx = Number(kaydirici.value);
    const puan = kaymaIou(dx);
    if (kutu) kutu.setAttribute('x', String(100 + dx));
    sonuc.textContent = 'Kayma ' + dx + ' piksel → IoU ' + virgul(puan) + ': ' + yorum(puan);
  }
  kaydirici.addEventListener('input', guncelle);
  guncelle();
})(typeof window !== 'undefined' ? window : globalThis);
