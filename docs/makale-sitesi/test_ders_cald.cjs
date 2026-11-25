/* CALD dersi saf hesap testleri: node docs/makale-sitesi/test_ders_cald.cjs */
'use strict';
const assert = require('assert');
const path = require('path');
const { hesap } = require(path.join(__dirname, 'js', 'ders-cald.js'));

const yakin = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.005, `${msg}: ${a} != ${b}`);

// IoU temel durumlar
yakin(hesap.iou([0, 0, 10, 10], [0, 0, 10, 10]), 1, 'aynı kutu');
yakin(hesap.iou([0, 0, 10, 10], [20, 20, 30, 30]), 0, 'ayrık kutular');
yakin(hesap.iou([0, 0, 10, 10], [5, 0, 15, 10]), 1 / 3, 'yarı kayık kutu');

// Aynalama: iki kez uygulanınca kutu geri gelir
assert.deepStrictEqual(hesap.aynala([100, 80, 160, 220], 640), [480, 80, 540, 220]);
assert.deepStrictEqual(hesap.aynala(hesap.aynala([12, 3, 50, 9], 640), 640), [12, 3, 50, 9]);

// Eşleştirme: eşi olmayan (kaybolan ya da yeni beliren) kutu 0 puan alır
const ciftler = hesap.eslestir([{ sinif: 'insan', kutu: [0, 0, 10, 10] }], [{ sinif: 'insan', kutu: [50, 50, 60, 60] }]);
assert.strictEqual(ciftler.length, 2);
assert.ok(ciftler.every(c => c.puan === 0));
assert.strictEqual(hesap.tutarlilik([], [], 640), 1, 'boş kare tutarlıdır');

// Sayfadaki oyuncak tablo: kare puanları (sayfada iki basamakla yazılı)
const beklenen = { Sokak: 0.91, Park: 0, Market: 0.6, Otopark: 0, 'Çiftlik': 0.98 };
for (const k of hesap.ornekKareler) yakin(hesap.tutarlilik(k.normal, k.aynali, k.genislik), beklenen[k.ad], k.ad);

// Tablodaki kutu ayrıntıları: Sokak insan 0,91; Park sınıf değişti (IoU 1,00 ama puan 0); Otopark bisiklet kayboldu
const kare = ad => hesap.ornekKareler.find(k => k.ad === ad);
const ayrinti = ad => { const k = kare(ad); return hesap.eslestir(k.normal, k.aynali.map(u => ({ sinif: u.sinif, kutu: hesap.aynala(u.kutu, k.genislik) }))); };
yakin(ayrinti('Sokak')[0].iou, 0.91, 'Sokak insan IoU');
yakin(ayrinti('Park')[0].iou, 1, 'Park IoU');
assert.strictEqual(ayrinti('Park')[0].puan, 0, 'Park sınıf değişti');
assert.strictEqual(ayrinti('Otopark')[1].aynali, null, 'Otopark bisiklet kayboldu');

// Bütçe 2: en tutarsız iki kare seçilir
assert.deepStrictEqual(hesap.sirala(hesap.ornekKareler, 2), ['Park', 'Otopark']);

// Deneme kaydırıcısı: sayfadaki örnek değerler
yakin(hesap.kaymaIou(0), 1, 'kayma 0');
yakin(hesap.kaymaIou(10), 0.78, 'kayma 10');
yakin(hesap.kaymaIou(40), 0.33, 'kayma 40');
assert.ok(hesap.yorum(0.91).includes('biliyor'));
assert.ok(hesap.yorum(0.6).includes('kararsız'));
assert.ok(hesap.yorum(0).includes('öğretici'));

console.log('CALD hesap testleri geçti');
