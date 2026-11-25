/* MaxHerding dersinin saf hesap testleri: node docs/makale-sitesi/test_ders_maxherding.cjs */
'use strict';
const assert = require('assert');
const path = require('path');
const { hesap: h } = require(path.join(__dirname, 'js', 'ders-maxherding.js'));

const yakin = (a, b, tol = 0.0005) => assert.ok(Math.abs(a - b) < tol, `${a} != ${b}`);
const O = h.OYUNCAK;
const ad = i => O.noktalar[i].ad;

/* Çekirdek: aynı yer 1, 1 adım 0,80, 3 adım 0,14 (σ = 1,5) */
yakin(h.cekirdek({ x: 0, y: 0 }, { x: 0, y: 0 }, 1.5), 1);
yakin(h.cekirdek({ x: 0, y: 0 }, { x: 1, y: 0 }, 1.5), 0.801, 0.001);
yakin(h.cekirdek({ x: 0, y: 0 }, { x: 3, y: 0 }, 1.5), 0.135, 0.001);
assert.ok(h.cekirdek({ x: 0, y: 0 }, { x: 2, y: 0 }, 1.5) > h.cekirdek({ x: 0, y: 0 }, { x: 4, y: 0 }, 1.5));

/* Kapsama: hiç seçim yoksa 0, her şey seçiliyse 1 */
assert.strictEqual(h.kapsama(O.noktalar, [], 1.5), 0);
yakin(h.kapsama(O.noktalar, O.noktalar.map((_, i) => i), 1.5), 1);

/* Sayfadaki tablo (σ = 1,5; A etiketli; bütçe 2) */
const s = h.sec(O.noktalar, 2, O.sigma, O.etiketliler);
yakin(s.baslangic, 0.228);
assert.deepStrictEqual(s.secilenler.map(ad), ['E', 'H']);
const tur1 = { B: 0.036, C: 0.036, D: 0.278, E: 0.326, F: 0.277, G: 0.244, H: 0.232, I: 0.206, J: 0.218 };
const tur2 = { B: 0.036, C: 0.036, D: 0.020, F: 0.020, G: 0.048, H: 0.227, I: 0.204, J: 0.204 };
Object.entries(tur1).forEach(([k, v]) => yakin(s.turlar[0].kazanclar[O.noktalar.findIndex(n => n.ad === k)], v));
Object.entries(tur2).forEach(([k, v]) => yakin(s.turlar[1].kazanclar[O.noktalar.findIndex(n => n.ad === k)], v));
assert.strictEqual(s.turlar[0].kazanclar[0], null);
assert.strictEqual(s.turlar[1].kazanclar[4], null);
yakin(s.turlar[0].kapsama, 0.554);
yakin(s.turlar[1].kapsama, 0.781);
/* kazanç = kapsamadaki artış */
yakin(s.turlar[0].kapsama - s.baslangic, s.turlar[0].kazanclar[4], 1e-9);
assert.strictEqual(h.yuzde(s.turlar[1].kapsama), '%78');

/* Deneme düğmeleri: dar ve geniş σ */
assert.deepStrictEqual(h.sec(O.noktalar, 2, 0.8, O.etiketliler).secilenler.map(ad), ['E', 'H']);
assert.deepStrictEqual(h.sec(O.noktalar, 2, 3, O.etiketliler).secilenler.map(ad), ['G', 'H']);

/* Kapsama hiç azalmaz; bütçe havuzdan büyükse havuz kadar seçer */
const uzun = h.sec(O.noktalar, 20, O.sigma, O.etiketliler);
assert.strictEqual(uzun.secilenler.length, O.noktalar.length - 1);
uzun.turlar.reduce((onceki, t) => { assert.ok(t.kapsama >= onceki - 1e-12); return t.kapsama; }, uzun.baslangic);
yakin(uzun.turlar[uzun.turlar.length - 1].kapsama, 1);

console.log('MaxHerding hesap testleri geçti');
