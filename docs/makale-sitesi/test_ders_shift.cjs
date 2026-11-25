/* SHIFT dersi saf hesap testleri: node docs/makale-sitesi/test_ders_shift.cjs */
'use strict';
const assert = require('assert');
const path = require('path');
const { hesap } = require(path.join(__dirname, 'js', 'ders-shift.js'));
const { degisim, birikim, bolumle, butceDagit, sec, shift, oyuncak } = hesap;

// Değişim = 1 − benzerlik; birikim ilk karede 0.
assert.deepStrictEqual(degisim([0.97, 0.3, 1]), [0.03, 0.7, 0]);
assert.deepStrictEqual(birikim([0.01, 0.2, 0.7]), [0, 0.01, 0.21, 0.91]);

// Oyuncak tablodaki değişim sütunu.
const d = degisim(oyuncak.benzerlikler);
assert.deepStrictEqual(d, [0.01, 0.01, 0.02, 0.01, 0.75, 0.2, 0.25, 0.15, 0.22, 0.18, 0.8, 0.08, 0.1, 0.05, 0.07]);

// Sahne kesmeleri (eşik 0,5): Park 1–5, Sokak 6–11, Mutfak 12–16.
const b = bolumle(d, oyuncak.esik);
assert.deepStrictEqual(b, [{ bas: 0, son: 4, toplam: 0.05 }, { bas: 5, son: 10, toplam: 1 }, { bas: 11, son: 15, toplam: 0.3 }]);

// Bölüm içi birikim sütunu (tablodaki sayılar).
assert.deepStrictEqual(birikim(d.slice(0, 4)), [0, 0.01, 0.02, 0.04, 0.05]);
assert.deepStrictEqual(birikim(d.slice(5, 10)), [0, 0.2, 0.45, 0.6, 0.82, 1]);
assert.deepStrictEqual(birikim(d.slice(11, 15)), [0, 0.08, 0.18, 0.23, 0.3]);

// Bütçe 6: her sahneye 1, kalan 3 değişime oranla → Park 1, Sokak 3, Mutfak 2.
assert.deepStrictEqual(butceDagit(b, 6), [1, 3, 2]);
assert.deepStrictEqual(sec(d, b[0], 1), [2]);
assert.deepStrictEqual(sec(d, b[1], 3), [6, 7, 9]);
assert.deepStrictEqual(sec(d, b[2], 2), [12, 14]);

const s = shift(oyuncak.benzerlikler, oyuncak.butce, oyuncak.esik);
assert.deepStrictEqual(s.kareler, [3, 7, 8, 10, 13, 15]);
assert.deepStrictEqual(s.pay, [1, 3, 2]);

// Kaydırıcı uçları ve tutarlılık: toplam pay = bütçe, aynı kare iki kez seçilmez, kapasite aşılmaz.
for (let butce = 1; butce <= 16; butce++) {
  const r = shift(oyuncak.benzerlikler, butce, oyuncak.esik);
  assert.strictEqual(r.pay.reduce((a, x) => a + x, 0), butce, 'bütçe ' + butce);
  assert.strictEqual(new Set(r.kareler).size, butce, 'tekrar yok ' + butce);
  r.pay.forEach((p, i) => assert.ok(p <= b[i].son - b[i].bas + 1));
}
assert.deepStrictEqual(shift(oyuncak.benzerlikler, 3, oyuncak.esik).pay, [1, 1, 1]);
assert.deepStrictEqual(shift(oyuncak.benzerlikler, 10, oyuncak.esik).pay, [1, 6, 3]);
// Bütün değişimi sıfır bölümler de eşit paylaşılır (sıfıra bölme yok).
assert.deepStrictEqual(butceDagit([{ bas: 0, son: 3, toplam: 0 }, { bas: 4, son: 7, toplam: 0 }], 4), [2, 2]);

console.log('SHIFT hesap testleri geçti');
