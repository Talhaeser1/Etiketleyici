const assert = require('node:assert/strict');
const { hesap } = require('./js/ders-ppal.js');
const near = (a, b) => assert.ok(Math.abs(a - b) < 0.001, `${a} ≠ ${b}`);
near(hesap.entropi(.5), Math.log(2));
near(hesap.entropi(.99), .0560015);
near(hesap.iou([0, 0, 2, 2], [1, 0, 3, 2]), 1/3);
near(hesap.q(1, 1, .6), 0);
near(hesap.ema(1, .2, .99), .992);
near(hesap.w(1, .3, .2), 1.2);
near(hesap.u([{p:.5, sinif:'kedi'}], {kedi:1.2}), Math.log(2)*1.2);
near(hesap.benzerlik([{sinif:'kedi',f:[1,0],t:1}], [{sinif:'kedi',f:[1,0],t:1}]), 2);
assert.deepEqual(hesap.kCenter([{x:0,y:0},{x:1,y:0},{x:10,y:0}], 2, 0), [0,2]);
console.log('PPAL hesap testleri geçti');

// Diğer derslerin saf hesap testleri kendi dosyalarındadır; hepsi buradan çalışır.
for (const ders of ['shift', 'active_teacher', 'cald', 'maxherding']) require(`./test_ders_${ders}.cjs`);
