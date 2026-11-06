/* Ortak düğme geri bildirimi (gece A3): "Yenile" gibi düğmeler basılınca hemen tepki verir.
 *
 * Kullanım:  dugmeIsle(dugme, async () => {...}, { yukleniyor: 'Yenileniyor…', basarili: 'Güncellendi' })
 *   -> düğmenin tıklamasını bağlar (onclick). Tıklanınca: renk değişir, dönen simge + "Yenileniyor…",
 *      düğme kilitlenir (aria-busy / aria-disabled; odak düğmede kalır). İş bitince:
 *        başarı        -> "Güncellendi · 14:32" (yeşil)
 *        {degismedi:true} ya da false döndü -> "Zaten güncel"
 *        hata fırlattı -> kırmızı "Olmadı" + anlaşılır mesaj (toast varsa toast, yoksa düğmenin title'ı)
 *      Birkaç saniye sonra düğme eski yazısına döner. İş sürerken ikinci tıklama işi yeniden başlatmaz.
 *   dugmeIsle.calistir(dugme, is, secenek) -> aynı işi kodla başlatır (ör. Enter tuşu).
 *   dugmeIsle.durum(dugme, { metin, kapali }) -> düğmenin "asıl" yazısını/kilidini değiştirir; geri bildirim
 *      gösterilirken çağrılırsa değişiklik geri bildirim bitince uygulanır (yazı üstüne yazılmaz).
 * Stiller: tasarim.css (.dugme-isliyor, .dugme-basarili, .dugme-hata, .dugme-simge).
 */
(() => {
  'use strict';
  const SURE = 3500;
  const SINIFLAR = ['dugme-isliyor', 'dugme-basarili', 'dugme-hata'];
  const durumlar = new WeakMap();   // düğme -> { metin, title, kapali, zaman, mesgul }
  const saat = () => new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });

  function anlasilir(e) {
    const m = String((e && e.message) || e || '').trim();
    if (!m || /failed to fetch|networkerror|load failed/i.test(m)) return 'Sunucuya ulaşılamadı; sunucu çalışıyor mu?';
    return m;
  }

  function yaz(dugme, sinif, metin, simge) {
    dugme.classList.remove(...SINIFLAR);
    if (sinif) dugme.classList.add(sinif);
    dugme.textContent = '';
    if (simge) {
      const s = document.createElement('span');
      s.className = 'dugme-simge';
      s.setAttribute('aria-hidden', 'true');
      dugme.append(s);
    }
    dugme.append(metin);
  }

  function geriAl(dugme) {
    const k = durumlar.get(dugme);
    if (!k || k.mesgul) return;
    clearTimeout(k.zaman);
    durumlar.delete(dugme);
    dugme.classList.remove(...SINIFLAR);
    dugme.textContent = k.metin;
    if (k.title) dugme.title = k.title; else dugme.removeAttribute('title');
    dugme.disabled = k.kapali;
  }

  function kilitle(dugme, acik) {
    if (acik) { dugme.setAttribute('aria-busy', 'true'); dugme.setAttribute('aria-disabled', 'true'); }
    else { dugme.removeAttribute('aria-busy'); dugme.removeAttribute('aria-disabled'); }
  }

  async function calistir(dugme, is, sec = {}) {
    if (!dugme) return undefined;
    let k = durumlar.get(dugme);
    if (k && k.mesgul) return undefined;   // iş sürüyor: ikinci tıklama yok sayılır
    if (!k) { k = { metin: dugme.textContent, title: dugme.getAttribute('title') || '', kapali: false }; durumlar.set(dugme, k); }
    clearTimeout(k.zaman);
    k.mesgul = true;
    kilitle(dugme, true);
    yaz(dugme, 'dugme-isliyor', sec.yukleniyor || 'Yenileniyor…', true);
    let sonuc, hata = null;
    try { sonuc = await is(); } catch (e) { hata = e; }
    k.mesgul = false;
    kilitle(dugme, false);
    dugme.disabled = k.kapali;
    if (hata) {
      const mesaj = anlasilir(hata);
      yaz(dugme, 'dugme-hata', sec.hata || 'Olmadı', false);
      dugme.title = mesaj;
      if (sec.mesaj !== false && typeof window.toast === 'function') window.toast(mesaj, 6000);
      console.error('Düğme işi başarısız:', k.metin, hata);
    } else if (sonuc === false || (sonuc && sonuc.degismedi)) {
      yaz(dugme, 'dugme-basarili', sec.degismedi || 'Zaten güncel', false);
    } else {
      yaz(dugme, 'dugme-basarili', `${sec.basarili || 'Güncellendi'} · ${saat()}`, false);
    }
    k.zaman = setTimeout(() => geriAl(dugme), sec.sure || SURE);
    return hata ? undefined : sonuc;
  }

  function durum(dugme, { metin, kapali } = {}) {
    if (!dugme) return;
    const k = durumlar.get(dugme);
    if (!k) {
      if (metin !== undefined) dugme.textContent = metin;
      if (kapali !== undefined) dugme.disabled = !!kapali;
      return;
    }
    if (metin !== undefined) k.metin = metin;
    if (kapali !== undefined) { k.kapali = !!kapali; if (!k.mesgul) dugme.disabled = k.kapali; }
  }

  function dugmeIsle(dugme, is, sec = {}) {
    if (!dugme) return null;
    dugme.onclick = () => calistir(dugme, is, sec);
    return dugme;
  }
  dugmeIsle.calistir = calistir;
  dugmeIsle.durum = durum;
  window.dugmeIsle = dugmeIsle;
})();
