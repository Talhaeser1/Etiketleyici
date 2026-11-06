/* Tek aktif model (Paket 1): bütün sayfalar modeli buradan okur ve buradan değiştirir.
 *
 * Kaynak: GET/POST /api/model/aktif. Seçim değişince:
 *   - `aktif-model-degisti` olayı document üzerinde tetiklenir (gölge DOM'daki bölümler de duyar),
 *   - BroadcastChannel ile açık diğer sekmeler/pencereler haber alır (bağımsız /video-etiketle sayfası dâhil).
 * Kullanım:  AktifModel.bagla(selectElemani)   -> listeyi doldurur, seçimi uygular, değişince kaydeder.
 *            AktifModel.yukle() / .yukle({ zorla: true }) / .sec(anahtar) / .veri() / .etiket(model)
 * Anahtar biçimi: "<kaynak>:<kimlik>", ör. "tur:7", "kutuphane:9f3…", "hazir:yolo11n.pt".
 */
(() => {
  const OLAY = 'aktif-model-degisti';
  const GRUP = [[['tur', 'kutuphane'], 'Senin eğittiğin modeller'], [['hazir'], 'Hazır modeller (genel nesneler, COCO)']];
  const yayin = 'BroadcastChannel' in window ? new BroadcastChannel('aktif-model') : null;
  const D = { modeller: [], aktif: null, uyari: null, yuklendi: false };
  let bekleyen = null;
  // Her okuma/seçim bir sıra numarası alır; yalnızca en yenisinin yanıtı uygulanır. Eskiden başka sekmeden
  // gelen haber `bekleyen`i sıfırlayıp yeni istek açıyordu; yavaş kalan eski yanıt sonra dönünce eski seçimi
  // ekrana geri yazıyordu.
  let sira = 0;

  async function istek(url, govde) {
    let r;
    try { r = await fetch(url, govde === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde) }); }
    catch (e) { throw new Error('Sunucuya ulaşılamadı; sunucu çalışıyor mu?'); }
    const metin = await r.text();
    let j = null;
    try { j = metin ? JSON.parse(metin) : {}; } catch { j = null; }
    if (!r.ok) {
      const h = new Error((j && j.error) || `Sunucu hatası (${r.status})`);
      h.yetki = r.status === 403;   // etiketçi: model uçları yönetici uçlarıdır, sessizce geçilir
      throw h;
    }
    if (j === null) throw new Error('Sunucu yanıtı okunamadı (JSON bekleniyordu).');
    return j;
  }

  function uygula(j, duyur) {
    D.modeller = j.modeller || [];
    D.aktif = j.aktif || null;
    D.uyari = j.uyari || null;
    D.yuklendi = true;
    document.dispatchEvent(new CustomEvent(OLAY, { detail: D }));
    if (duyur && yayin) yayin.postMessage('degisti');
  }

  /** Aktif modeli ve seçenekleri sunucudan okur. Aynı anda birden çok çağrı tek isteğe iner.
   *  zorla: yolda bir okuma olsa da yeni istek açılır (Yenile düğmesi, model ekleme, başka sekmeden haber).
   *  Eskiden Yenile'ye sayfa açılışındaki ya da yoklamadaki okuma sürerken basılınca o eski isteğin sözü
   *  döndürülüyordu: yeni eklenen .pt listede çıkmıyor, düğme "çalışmıyor" görünüyordu. */
  function yukle({ zorla = false } = {}) {
    if (bekleyen && !zorla) return bekleyen;
    const benim = ++sira;
    bekleyen = istek('/api/model/aktif')
      .then(j => { if (benim === sira) { bekleyen = null; uygula(j, false); } return D; })
      .catch(e => { if (benim === sira) bekleyen = null; throw e; });
    return bekleyen;
  }

  /** Aktif modeli değiştirir ("<kaynak>:<kimlik>") ve diğer sayfalara haber verir. */
  async function sec(anahtar) {
    const j = await istek('/api/model/aktif', { anahtar });
    sira++; bekleyen = null;   // yolda kalmış eski bir okuma bu seçimin üstüne yazmasın
    uygula(j, true);
    return D.aktif;
  }

  const yuzde = v => v == null ? null : '%' + (v * 100).toFixed(1).replace('.', ',');

  /** " · mAP50 %95,1" — kütüphane modelinde sayı modelin KENDİ eğitiminin doğrulama ölçümüdür (results.csv'deki en
   *  iyi epoch), turlarda ise bu uygulamanın sabit test seti. İkisi aynı etiketle yazılınca aynı best.pt üst çubukta
   *  %94,2, "Son model" satırında 0,95 görünüyor ve tutarsız sanılıyordu. */
  function olcu(m) {
    const p = yuzde(m.map50);
    // olcum === 'test': aynı dosyanın ölçüm turu varsa kütüphane satırı uygulamanın test ölçümünü gösterir
    return p ? ` · ${m.kaynak === 'kutuphane' && m.olcum !== 'test' ? 'doğrulama ' : ''}mAP50 ${p}` : '';
  }

  /** Rozet / başlık metni: "Tur 7 · mAP50 %95,1", "best.pt · doğrulama mAP50 %94,2". */
  function etiket(m) {
    if (!m) return 'Model seçilmedi';
    return (m.kaynak === 'hazir' ? 'Hazır model: ' : 'Senin modelin: ') + m.ad + olcu(m);
  }

  function secenekMetni(m) {
    return m.ad + olcu(m) + (m.kaynak === 'tur' ? '' : ` (${m.kaynak_adi})`) +
      (m.kaynak === 'hazir' ? ' · Senin sınıflarını bilmez' : m.sinif_uyumu && !m.sinif_uyumu.uyumlu ? ' ⚠ sınıfların uymuyor' : '');
  }

  /** <select>'i güncel listeyle doldurur ve aktif modeli seçili yapar. */
  function doldur(sel) {
    if (!sel) return;
    sel.innerHTML = '';
    for (const [kaynaklar, baslik] of GRUP) {
      const uyan = D.modeller.filter(m => kaynaklar.includes(m.kaynak));
      if (!uyan.length) continue;
      const g = document.createElement('optgroup');
      g.label = baslik;
      for (const m of uyan) {
        const o = document.createElement('option');
        o.value = m.anahtar;
        o.textContent = secenekMetni(m);
        g.appendChild(o);
      }
      sel.appendChild(g);
    }
    if (!D.modeller.length) {
      const o = document.createElement('option');
      o.value = ''; o.textContent = 'Kullanılabilir model yok';
      sel.appendChild(o);
    }
    sel.value = D.aktif ? D.aktif.anahtar : '';
  }

  /** <select>'i aktif modele bağlar: doldurur, değişince kaydeder, başka sayfa değiştirirse tazeler. */
  function bagla(sel, { degisti } = {}) {
    if (!sel) return;
    const tazele = () => { doldur(sel); if (degisti) degisti(D.aktif, D); };
    sel.addEventListener('change', async () => {
      const eski = D.aktif ? D.aktif.anahtar : '';
      if (!sel.value || sel.value === eski) return;
      sel.disabled = true;
      try { await sec(sel.value); }
      catch (e) { sel.value = eski; (window.toast || alert)('Model seçilemedi: ' + e.message); }
      finally { sel.disabled = false; }
    });
    document.addEventListener(OLAY, tazele);
    if (D.yuklendi) tazele(); else yukle().catch(sessiz);
  }

  function rozetleriYaz() {
    document.querySelectorAll('.model-rozet').forEach(el => {
      // null (false değil): `false?.dataset.aktif` TypeError atıyordu ve SAHI dışındaki rozetler hiç yazılmıyordu
      const sahi = el.parentElement.id === 'panel-sahi' ? document.getElementById('sahiModel') : null;
      if (sahi?.dataset.aktif === '1' && D.aktif) sahi.value = D.aktif.yol;
      el.textContent = sahi && sahi.dataset.aktif !== '1' ? 'SAHI modeli: ' + (sahi.value || 'seçilmedi') : 'Aktif model: ' + etiket(D.aktif);
      el.title = D.uyari || D.aktif?.sinif_uyumu?.uyari || '';
      const panel = el.parentElement;
      let kutu = panel.querySelector(':scope > .model-uyum-uyari');
      if (!kutu) {
        kutu = document.createElement('div');
        kutu.className = 'model-uyum-uyari not-uyari';
        kutu.setAttribute('role', 'alert');
        kutu.innerHTML = '<strong></strong><p></p><button type="button" class="btn">Kendi modelimi seç</button>';
        kutu.querySelector('button').addEventListener('click', () => document.querySelector('[data-sekme="model"]')?.click());
        el.after(kutu);
      }
      const m = sahi && sahi.dataset.aktif !== '1'
        ? D.modeller.find(v => v.yol === sahi.value || v.ad === sahi.value) : D.aktif;
      const uyum = m?.sinif_uyumu;
      const eksik = (uyum?.eslesmeyen?.length || 0) + (uyum?.eksik?.length || 0);
      const uyumsuz = m && (m.kaynak === 'hazir' || uyum?.uyumlu === false || eksik);
      kutu.hidden = !uyumsuz || panel.id === 'panel-model';
      if (uyumsuz) {
        const kismi = uyum?.uyumlu && eksik && m.kaynak !== 'hazir';
        kutu.querySelector('strong').textContent = kismi ? 'Bazı sınıflar eşleşmiyor' : 'Bu model senin sınıflarını tanımıyor';
        kutu.querySelector('p').textContent = kismi
          ? 'Neden? Model yalnız bazı sınıflarınla eşleşiyor. Ne yapmalıyım? Model sekmesinden bütün sınıfları tanıyan modeli seç ya da kendi modelini ekle.'
          : (m.kaynak === 'hazir' ? 'Neden? Hazır model genel nesneler için eğitildi; senin sınıfların onda yok. '
            : 'Neden? Model bu veri setinin sınıflarını bilmiyor. ') +
            'Ne yapmalıyım? Model sekmesinden kendi eğittiğin modeli seç ya da kendi modelini ekle.';
      }
    });
  }
  document.addEventListener(OLAY, rozetleriYaz);
  document.addEventListener('DOMContentLoaded', () => {
    ['panel-etiketleme', 'panel-video', 'kareSecimPanel', 'panel-sahi', 'panel-model', 'panel-egitim'].forEach(id => {
      const kap = document.getElementById(id);
      if (kap) { const el = document.createElement('span'); el.className = 'model-rozet'; kap.prepend(el); }
    });
    document.getElementById('sahiModel')?.addEventListener('input', rozetleriYaz);
    document.getElementById('sahiAktifModel')?.addEventListener('click', () => setTimeout(rozetleriYaz, 0));
    rozetleriYaz();
  });
  const sessiz = e => { if (!e.yetki) console.error('Aktif model okunamadı:', e); };

  if (yayin) yayin.onmessage = () => { yukle({ zorla: true }).catch(() => {}); };
  window.AktifModel = { OLAY, veri: () => D, yukle, sec, bagla, doldur, etiket, yuzde };
  document.addEventListener('DOMContentLoaded', () => yukle().catch(sessiz));
})();
