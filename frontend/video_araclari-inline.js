(() => {let started=false; function mount(){if(started || document.body.dataset.sekme!=="video")return;started=true;const root=document.getElementById("videoAracIcerik").attachShadow({mode:'open'});root.innerHTML="<link rel=\"stylesheet\" href=\"/static/ortak.css\"><link rel=\"stylesheet\" href=\"/static/tasarim.css\"><link rel=\"stylesheet\" href=\"/static/glass-v58.css\"><style>:host{display:block;min-width:0;color:var(--text)} .duzen{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:18px;max-width:none;margin:0;padding:0} section{padding:20px;margin-bottom:16px;border:1px solid var(--line);border-radius:18px;background:color-mix(in srgb,var(--panel) 70%,transparent)} button{cursor:pointer}input,select{max-width:100%;box-sizing:border-box} .satir{flex-wrap:wrap}canvas{width:100%;height:46px}.sekme{display:flex;gap:8px}.zaman{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:1000px){.duzen{grid-template-columns:1fr}}</style><main class=\"duzen\">\n<div>\n  <section>\n    <h2>Video seçimi</h2>\n    <label for=\"video\">Video dosyasının yolu</label>\n    <div class=\"satir\"><input type=\"text\" id=\"video\" placeholder=\"C:\\...\\Ornek-Veri-1-RGB.MP4\"><button id=\"ac\" style=\"flex:0 0 auto\">Aç</button></div>\n    <div class=\"yard\">Windows: dosyaya Shift + sağ tık › “Yol olarak kopyala”.</div>\n    <div class=\"meta\" id=\"meta\">Henüz video açılmadı.</div>\n  </section>\n  <section>\n    <h2>2. Ne yapılsın?</h2>\n    <div class=\"sekme\" role=\"tablist\">\n      <button role=\"tab\" id=\"tBol\" aria-selected=\"true\">Videoyu böl</button>\n      <button role=\"tab\" id=\"tKare\" aria-selected=\"false\">Karelere ayır</button>\n    </div>\n    <div class=\"zaman\">\n      <div><label for=\"bas\">Başlangıç</label><input type=\"text\" id=\"bas\" value=\"0:00\" inputmode=\"decimal\"></div>\n      <div><label for=\"bit\">Bitiş</label><input type=\"text\" id=\"bit\" placeholder=\"sonuna kadar\" inputmode=\"decimal\"></div>\n    </div>\n    <div class=\"yard\">dakika:saniye (1:30) ya da saniye (90). Bitişi boş bırakırsan videonun sonuna kadar.</div>\n    <div id=\"bolAyar\">\n      <label for=\"ciktiBol\">Çıktı video dosyası</label>\n      <input type=\"text\" id=\"ciktiBol\" placeholder=\"C:\\...\\parca.mp4\">\n      <div class=\"kutu\"><input type=\"checkbox\" id=\"hassas\"><label for=\"hassas\">Kare doğruluğunda kes <span class=\"kucuk\">(yeniden kodlar, yavaştır; kapalıyken hızlıdır ama başlangıç en yakın anahtar kareye yuvarlanır)</span></label></div>\n    </div>\n    <div id=\"kareAyar\" hidden>\n      <label for=\"ciktiKare\">Çıktı klasörü</label>\n      <input type=\"text\" id=\"ciktiKare\" placeholder=\"C:\\...\\kareler\">\n      <div class=\"satir\">\n        <div><label for=\"aralik\">Her kaçıncı kare</label><input type=\"number\" id=\"aralik\" min=\"1\" value=\"1\"></div>\n        <div><label for=\"bicim\">Biçim</label><select id=\"bicim\"><option value=\"jpg\">JPEG</option><option value=\"png\">PNG (kayıpsız, büyük)</option></select></div>\n      </div>\n      <div class=\"yard\" id=\"aralikYard\">1: her kare.</div>\n      <label for=\"onek\">Dosya adı öneki</label>\n      <input type=\"text\" id=\"onek\" placeholder=\"video adından\">\n      <div class=\"yard\">Adlar <code>önek_000123.jpg</code> biçiminde olur; sayı videodaki kare numarasıdır (Etiketleyici'nin adlandırması).</div>\n    </div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"uzerine\"><label for=\"uzerine\">Çıktı varsa üzerine yaz / dolu klasöre devam et</label></div>\n    <div class=\"satir\" style=\"margin-top:12px\"><button class=\"ana\" id=\"baslat\">Videoyu böl</button><button id=\"iptal\" disabled style=\"flex:0 0 auto\">İptal</button></div>\n    <div id=\"hata\"></div>\n  </section>\n</div>\n<div>\n  <section>\n    <h2>Durum</h2>\n    <div id=\"asama\" class=\"kucuk\">Bekliyor.</div>\n    <div class=\"cubuk\"><span id=\"cubuk\"></span></div>\n    <div class=\"sayilar\">\n      <div class=\"sayi\"><b id=\"sIslenen\">–</b><span id=\"sIslenenAd\">işlenen</span></div>\n      <div class=\"sayi\"><b id=\"sKalan\">–</b><span>kalan süre</span></div>\n      <div class=\"sayi\"><b id=\"sTahmin\">–</b><span id=\"sTahminAd\">tahmini çıktı</span></div>\n    </div>\n    <div id=\"sonuc\"></div>\n  </section>\n</div>\n</main>";

const theme = document.createElement('link');
theme.rel = 'stylesheet'; theme.href = '/static/arac-gomulu.css'; root.appendChild(theme);
const $ = s => root.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const sure = s => s == null ? '–' : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
const V = { bilgi: null, islem: 'bol', is: null, zaman: null };
// Bağlantı hatası: sunucuya hiç ulaşılamadı ya da bağlantı yanıt gelmeden kesildi (tarayıcının "Failed to fetch"i).
async function apiIstek(url, opt) {
  try { return await fetch(url, opt); }
  catch (e) {
    const h = new Error(`Sunucuya ulaşılamadı (${url}). Sunucu penceresi kapalı ya da yeniden başlatılmış olabilir; sunucuyu çalıştırıp sayfayı yenile.`);
    h.baglanti = true; h.cause = e; throw h;
  }
}
// Yanıt gövdesi: boşsa {}, JSON değilse null (çağıran HTTP hatasından ayrı bildirir).
async function apiJson(r, url) {
  const metin = await r.text();
  if (!metin) return {};
  try { return JSON.parse(metin); } catch { console.error('JSON olmayan yanıt', url, r.status, metin.slice(0, 200)); return null; }
}
async function api(url, govde) {
  const r = await apiIstek(url, govde === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde) });
  const j = await apiJson(r, url);
  if (!r.ok) throw new Error(j?.error || `Sunucu hatası (${r.status})${j === null ? ', yanıt JSON değil' : ''}`);
  if (j === null) throw new Error(`Sunucu yanıtı okunamadı (${url}): JSON bekleniyordu.`);
  return j;
}
function saniye(t) {   // "1:30" -> 90, "90" -> 90, "1:02:03" -> 3723, "" -> null
  t = String(t || '').trim().replace(',', '.');
  if (!t) return null;
  const p = t.split(':').map(Number);
  if (p.some(isNaN)) return NaN;
  return p.reduce((a, x) => a * 60 + x, 0);
}
function hata(m) { $('#hata').innerHTML = m ? `<div class="uyari">${esc(m)}</div>` : ''; }
function sekme(islem) {
  V.islem = islem;
  $('#tBol').setAttribute('aria-selected', islem === 'bol'); $('#tKare').setAttribute('aria-selected', islem === 'kare');
  $('#bolAyar').hidden = islem !== 'bol'; $('#kareAyar').hidden = islem !== 'kare';
  $('#baslat').textContent = islem === 'bol' ? 'Videoyu böl' : 'Karelere ayır';
  tahmin();
}
$('#tBol').onclick = () => sekme('bol'); $('#tKare').onclick = () => sekme('kare');
function tahmin() {
  const b = V.bilgi;
  const n = Math.max(1, +$('#aralik').value || 1);
  $('#aralikYard').textContent = n === 1 ? '1: her kare.' : (b ? `${n}: saniyede yaklaşık ${(b.fps / n).toFixed(1).replace('.', ',')} kare.` : `${n}: her ${n}. kare.`);
  if (!b) { $('#sTahmin').textContent = '–'; return; }
  const bas = saniye($('#bas').value) || 0, bit = saniye($('#bit').value) ?? b.sure_sn;
  const s = Math.max(0, Math.min(bit, b.sure_sn) - bas);
  if (V.islem === 'bol') { $('#sTahmin').textContent = sure(s); $('#sTahminAd').textContent = 'parça süresi'; }
  else { $('#sTahmin').textContent = Math.ceil(s * b.fps / n).toLocaleString('tr'); $('#sTahminAd').textContent = 'kare yazılacak'; }
}
for (const id of ['bas', 'bit', 'aralik']) $('#' + id).oninput = tahmin;
$('#ac').onclick = async () => {
  hata('');
  try {
    const b = await api('/api/arac/video_bilgi', { yol: $('#video').value });
    V.bilgi = b;
    $('#meta').innerHTML = `<b>${esc(b.ad)}</b><br>${b.W}×${b.H}, ${b.fps.toFixed(2).replace('.', ',')} fps, ${b.kare.toLocaleString('tr')} kare, ${sure(b.sure_sn)}`;
    const k = b.klasor.replace(/[\\/]+$/, ''), ay = /\\/.test(k) ? '\\' : '/';
    if (!$('#ciktiBol').value) $('#ciktiBol').value = `${k}${ay}${b.onek}_parca.mp4`;
    if (!$('#ciktiKare').value) $('#ciktiKare').value = `${k}${ay}${b.onek}_kareler`;
    if (!$('#onek').placeholder || $('#onek').placeholder === 'video adından') $('#onek').placeholder = b.onek;
    tahmin();
  } catch (e) { V.bilgi = null; $('#meta').textContent = 'Henüz video açılmadı.'; hata(e.message); }
};
$('#baslat').onclick = async () => {
  hata('');
  if (!$('#video').value.trim()) { hata('Önce videonun yolunu yaz.'); return; }
  const bas = saniye($('#bas').value), bit = saniye($('#bit').value);
  if (Number.isNaN(bas) || Number.isNaN(bit)) { hata('Zamanı 1:30 ya da 90 biçiminde yaz.'); return; }
  const govde = { islem: V.islem, video: $('#video').value, baslangic: bas || 0, bitis: bit, uzerine_yaz: $('#uzerine').checked,
    cikti: V.islem === 'bol' ? $('#ciktiBol').value : $('#ciktiKare').value, hassas: $('#hassas').checked,
    aralik: +$('#aralik').value || 1, bicim: $('#bicim').value, onek: $('#onek').value };
  try { const r = await api('/api/arac/baslat', govde); V.is = r.id; izle(); } catch (e) { hata(e.message); }
};
$('#iptal').onclick = () => api('/api/arac/iptal', {}).catch(e => hata(e.message));
function izle() {
  clearInterval(V.zaman); $('#baslat').disabled = true; $('#iptal').disabled = false; $('#sonuc').innerHTML = '';
  const tik = async () => {
    let d; try { d = await api('/api/arac/durum?id=' + encodeURIComponent(V.is)); } catch (e) { return; }
    const p = d.ilerleme || {}, s = d.sonuc;
    const sn = p.birim === 'sn';
    $('#asama').textContent = s ? ({ tamam: 'Bitti.', iptal: 'İptal edildi.', hata: 'Hata.' }[s.durum] || s.durum) : (p.asama_ad || 'Başlatılıyor…');
    $('#cubuk').style.width = (s && s.durum === 'tamam' ? 100 : (p.toplam ? 100 * p.islenen / p.toplam : 0)) + '%';
    $('#sIslenen').textContent = p.toplam ? (sn ? `${sure(p.islenen)} / ${sure(p.toplam)}` : `${p.islenen.toLocaleString('tr')} / ${p.toplam.toLocaleString('tr')}`) : '–';
    $('#sIslenenAd').textContent = sn ? 'kesilen süre' : 'işlenen';
    $('#sKalan').textContent = s ? '0:00' : (p.kalan_sn != null ? sure(p.kalan_sn) : '–');
    if (!d.calisiyor && s) {
      clearInterval(V.zaman); $('#baslat').disabled = false; $('#iptal').disabled = true;
      $('#sonuc').innerHTML = s.durum === 'tamam'
        ? `<div class="bilgi">${s.islem === 'bol' ? `<b>Parça hazır</b> (${sure(s.sure_sn)}).<br>${esc(s.yontem)}<br><code>${esc(s.dosya)}</code>`
            : `<b>${s.yazilan.toLocaleString('tr')} kare yazıldı</b> (kare ${s.ilk_kare}–${s.son_kare}).<br><code>${esc(s.klasor)}</code>`}</div>`
        : `<div class="${s.durum === 'iptal' ? 'bilgi' : 'uyari'}">${esc(s.mesaj || '')}</div>`;
    }
  };
  tik(); V.zaman = setInterval(tik, 800);
}
sekme('bol');

}document.addEventListener('sekme-degisti',mount);document.addEventListener('DOMContentLoaded',mount);})();
