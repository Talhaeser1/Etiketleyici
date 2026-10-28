/* Tema (v5.12): dört görünüm — studio (AI Studio Pro), klasik (Classic Dark), uzay (Spatial), kontrol (Mission Control).
   <head> içinde eşzamanlı yüklenir: sayfa ilk boyanmadan <html data-gorunum> hazır olur, yanlış tema yanıp sönmez.
   Tercih tarayıcıda 'etiketleyici_tema' anahtarında durur. Tema seçilmemişse eski 'etiketleyici_mod' tercihi korunur:
   açık → Spatial, diğerleri → AI Studio Pro. data-mod (koyu/acik) her temada ayarlanır; tasarim.css ona dayanır.
   Menü düzeni temadan bağımsızdır (v5.12.1): <html data-menu="ust|sol">, 'etiketleyici_menu'. Varsayılan üst:
   tema değiştirmek sekmelerin yerini ve etiketleme tuvalinin genişliğini değiştirmez.
   Hiçbir veri çağrısı yapmaz; yalnızca görünüm. */
(function () {
  'use strict';
  var ANAHTAR = 'etiketleyici_tema', MOD = 'etiketleyici_mod', MENU = 'etiketleyici_menu', VARSAYILAN = 'studio';
  var MODLAR = { studio: 'koyu', klasik: 'koyu', uzay: 'acik', kontrol: 'koyu' };
  var MENULER = { ust: 1, sol: 1 };
  var kok = document.documentElement;
  function oku(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function yaz(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* gizli pencere: yalnızca bu oturum */ } }
  function duyur(ad, detay) { document.dispatchEvent(new CustomEvent(ad, { detail: detay })); }

  function uygula(t, kaydet) {
    if (!MODLAR[t]) t = VARSAYILAN;
    if (kaydet && kok.getAttribute('data-gorunum') !== t) {
      kok.classList.add('tema-geciyor');                    // temalar.css: renkler kısa bir geçişle değişir
      clearTimeout(uygula.zaman);
      uygula.zaman = setTimeout(function () { kok.classList.remove('tema-geciyor'); }, 320);
    }
    kok.setAttribute('data-gorunum', t);
    kok.setAttribute('data-mod', MODLAR[t]);
    if (kaydet) { yaz(ANAHTAR, t); yaz(MOD, MODLAR[t]); }
    duyur('tema-degisti', { tema: t });
    return t;
  }
  function menuUygula(m, kaydet) {
    if (!MENULER[m]) m = 'ust';
    kok.setAttribute('data-menu', m);
    if (kaydet) yaz(MENU, m);
    duyur('menu-degisti', { menu: m });
    return m;
  }

  var kayitli = oku(ANAHTAR);
  uygula(MODLAR[kayitli] ? kayitli : (oku(MOD) === 'acik' ? 'uzay' : VARSAYILAN), false);
  menuUygula(oku(MENU), false);
  // Başka sekmede ya da gömülü sayfada (iframe) seçim değişince bu belge de güncellenir
  window.addEventListener('storage', function (e) {
    if (e.key === ANAHTAR && MODLAR[e.newValue]) uygula(e.newValue, false);
    if (e.key === MENU) menuUygula(e.newValue, false);
  });

  window.TEMA = {
    VARSAYILAN: VARSAYILAN,
    aktif: function () { return kok.getAttribute('data-gorunum'); },
    mod: function (t) { return MODLAR[t]; },
    uygula: function (t) { return uygula(t, true); },
    menu: function () { return kok.getAttribute('data-menu'); },
    menuUygula: function (m) { return menuUygula(m, true); }
  };
})();
