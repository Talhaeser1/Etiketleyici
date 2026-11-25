const assert = require('node:assert/strict');
const D = require('./js/ders-active-teacher.js');
const { hesap } = D;
const near = (a, b, t = 0.006) => assert.ok(Math.abs(a - b) < t, `${a} != ${b}`);

// Kararsızlık (bit)
near(hesap.entropi(0.5), 1, 1e-9);
near(hesap.entropi(0.93), 0.37, 0.01);
near(hesap.entropi(1), 0, 1e-6);

// EMA: 0,99 × 1,00 + 0,01 × 2,00 = 1,01
near(hesap.ema(1, 2, 0.99), 1.01, 1e-9);

// Sahte etiket tablosu ve kaydırıcı (sayfadaki sayılar)
const s = (e) => hesap.sahteEtiketle(D.oyuncakKutular, e, D.oyuncakToplamGercek);
const r70 = s(0.70);
assert.equal(r70.sahte.length, 5);
assert.deepEqual([r70.dogru, r70.yanlis, r70.kacan], [4, 1, 2]);
const r40 = s(0.40);
assert.deepEqual([r40.sahte.length, r40.dogru, r40.yanlis, r40.kacan], [8, 5, 3, 1]);
// 0,91 güvenli yanlış kutu 0,92'de elenir
assert.equal(s(0.91).yanlis, 1);
assert.equal(s(0.92).yanlis, 0);

// Aktif seçim tablosu
const p = Object.fromEntries(hesap.karePuanlari(D.oyuncakKareler).map(x => [x.ad, x]));
const bek = { K1: [0.28, 1.90, 1, 1.22], K2: [0.99, 1.63, 3, 2.34], K3: [0.40, 0.92, 1, 0.99],
  K4: [0.99, 1.09, 1, 1.64], K5: [0.82, 2.77, 4, 2.83], K6: [0.33, 1.88, 1, 1.26] };
for (const [ad, [z, b, c, t]] of Object.entries(bek)) {
  near(p[ad].zorluk, z); near(p[ad].bilgi, b); assert.equal(p[ad].cesitlilik, c); near(p[ad].puan, t);
}
assert.deepEqual(hesap.insanaGidecek(D.oyuncakKareler, 2), ['K5', 'K2']);

// "Ne olur?" ve gerçekle karşılaştırma sütunları
const kare = ad => D.oyuncakKareler.find(k => k.ad === ad);
const sahteSayisi = { K1: 2, K3: 1, K4: 0, K6: 2 };
for (const [ad, n] of Object.entries(sahteSayisi)) assert.equal(hesap.sahteEtiketle(kare(ad).kutular, 0.70).sahte.length, n);
const kars = { K1: [2, 0, 0], K2: [2, 1, 1], K3: [1, 0, 0], K4: [1, 1, 1], K5: [3, 1, 0], K6: [2, 0, 0] };
for (const [ad, v] of Object.entries(kars)) {
  const k = hesap.karsilastir(kare(ad));
  assert.deepEqual([k.dogru, k.yanlis, k.kacan], v);
}

console.log('Active Teacher hesap testleri geçti');
