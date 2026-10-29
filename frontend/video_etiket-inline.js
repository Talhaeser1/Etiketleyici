(() => {let started=false; function mount(){if(started || document.body.dataset.sekme!=="model")return;started=true;const root=document.getElementById("videoTaramaIcerik").attachShadow({mode:'open'});root.innerHTML="<link rel=\"stylesheet\" href=\"/static/ortak.css\"><link rel=\"stylesheet\" href=\"/static/tasarim.css\"><link rel=\"stylesheet\" href=\"/static/glass-v58.css\"><style>:host{display:block;min-width:0;color:var(--text)} .duzen{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:18px;max-width:none;margin:0;padding:0} section{padding:20px;margin-bottom:16px;border:1px solid var(--line);border-radius:18px;background:color-mix(in srgb,var(--panel) 70%,transparent)} button{cursor:pointer}input,select{max-width:100%;box-sizing:border-box} .satir{flex-wrap:wrap}canvas{width:100%;height:46px}.sekme{display:flex;gap:8px}.zaman{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:1000px){.duzen{grid-template-columns:1fr}}</style><main class=\"duzen\">\n<div>\n  <section>\n    <h2>Video seçimi</h2>\n    <label for=\"yol\">Video dosyasının yolu</label>\n    <div class=\"satir\"><input type=\"text\" id=\"yol\" placeholder='C:\\...\\video.MP4'><button id=\"yolAc\" style=\"flex:0 0 auto\">Aç</button></div>\n    <div class=\"yard\">Windows: dosyaya Shift + sağ tık › “Yol olarak kopyala”.</div>\n    <div class=\"meta\" id=\"meta\">Henüz video seçilmedi.</div>\n  </section>\n  <section>\n    <h2>Ne yapsın?</h2>\n    <div class=\"kutu\"><input type=\"radio\" name=\"mod\" id=\"modVideo\" value=\"video\" checked><label for=\"modVideo\" style=\"margin:0\"><b>Sadece videoda göster</b> <span class=\"kucuk\">— çıktı: etiketli_video.mp4. Veri setine, etiket klasörüne, etiketleyici listelerine <b>hiçbir şey yazılmaz</b>.</span></label></div>\n    <div class=\"kutu\"><input type=\"radio\" name=\"mod\" id=\"modVeri\" value=\"veri_seti\"><label for=\"modVeri\" style=\"margin:0\">Veri setine ekle <span class=\"kucuk\">(eski davranış)</span></label></div>\n    <div id=\"modUyari\" class=\"uyari\" hidden><b>Dikkat:</b> bu mod her N. kareyi veri setine ekler; kareler etiketleyicide MODEL ÖNERDİ listesine düşer ve video çıktısı vermez. Sadece videoda görmek istiyorsan üstteki seçeneği kullan.</div>\n    <div id=\"geriAlKutu\" hidden></div>\n  </section>\n  <section>\n    <h2>2. Model</h2>\n    <select id=\"model\"></select>\n    <div class=\"yard\">Kendi best.pt'ni <a href=\"/model\">Model</a> sayfasından ekleyebilirsin; ekledikten sonra burada görünür.</div>\n    <div class=\"yard\" id=\"modelYard\"></div>\n  </section>\n  <section>\n    <h2>3. Ayarlar</h2>\n    <label for=\"benzerlik\">Benzerlik eşiği: <b id=\"benzerlikDeger\">%90</b></label>\n    <input type=\"range\" id=\"benzerlik\" min=\"50\" max=\"100\" step=\"1\" value=\"90\">\n    <div class=\"yard\">Model bir karede kaçırınca kutu bölgesi son tespit edilen karedekiyle karşılaştırılır (SSIM). Bu kadar benzerse etiketlenir. Yükseltirsen daha az ama daha emin doldurur.</div>\n    <div class=\"satir\">\n      <div><label for=\"maks\">En fazla geri/ileri bakış</label><input type=\"number\" id=\"maks\" min=\"1\" max=\"120\" value=\"30\"></div>\n      <div><label for=\"guven\">Güven eşiği</label><input type=\"number\" id=\"guven\" min=\"0.01\" max=\"0.95\" step=\"0.05\" value=\"0.25\"></div>\n    </div>\n    <div class=\"satir\">\n      <div><label for=\"aralik\">Kayıt aralığı (her N. kare)</label><input type=\"number\" id=\"aralik\" min=\"1\" max=\"600\" value=\"10\"></div>\n      <div><label for=\"kisa\">En kısa iz (tespit)</label><input type=\"number\" id=\"kisa\" min=\"1\" max=\"50\" value=\"3\"></div>\n    </div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"bytetrack\" checked><label for=\"bytetrack\" style=\"margin:0\">ByteTrack ile takip <span class=\"kucuk\">(kapalıysa basit IoU eşleştirme)</span></label></div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"bosluk\" checked><label for=\"bosluk\" style=\"margin:0\">Boşluk doldurma <span class=\"kucuk\">(iz a. ve b. karede var, aradakiler)</span></label></div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"geri\" checked><label for=\"geri\" style=\"margin:0\">Geri ve ileri bakış <span class=\"kucuk\">(iz başlamadan önceki ve bittikten sonraki kareler)</span></label></div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"atla\" checked><label for=\"atla\" style=\"margin:0\">Benzer kareyi atla (SSIM) <span class=\"kucuk\">— yalnızca kaydı etkiler, takibi değil</span></label></div>\n    <div class=\"kutu\"><input type=\"checkbox\" id=\"takip\"><label for=\"takip\" style=\"margin:0\"><b>Takip (aktif)</b> <span class=\"kucuk\">— Kalman + optik akış + ECC ile nesneleri kareler arası takip et; kapalıysa sadece senin onayladığın kutular çizilir</span></label></div>\n    <details><summary class=\"kucuk\">Gelişmiş</summary>\n      <div class=\"satir\">\n        <div><label for=\"atlaEsik\">Atlama eşiği (SSIM)</label><input type=\"number\" id=\"atlaEsik\" min=\"0.5\" max=\"1\" step=\"0.01\" value=\"0.95\"></div>\n        <div><label for=\"imgsz\">Model girdi boyutu</label><input type=\"number\" id=\"imgsz\" min=\"320\" max=\"1920\" step=\"32\" value=\"640\"></div>\n      </div>\n      <label for=\"onGenislik\">Ön küçültme genişliği (px, 0 = yok)</label><input type=\"number\" id=\"onGenislik\" min=\"0\" max=\"8000\" step=\"10\" value=\"0\">\n      <div class=\"yard\">Kare modele verilmeden önce bu genişliğe yumuşak küçültülür. Modelin eğitildiği resim genişliği olmalı; dışarıdan eklenen modelde kendiliğinden dolar.</div>\n      <label for=\"testPay\">Test karelerine yakınlık payı (kare)</label><input type=\"number\" id=\"testPay\" min=\"0\" max=\"600\" value=\"60\">\n      <div class=\"yard\">Aynı videonun test karelerine bu kadar yakın kareler kaydedilmez: test karelerinin neredeyse aynısı eğitime girmesin.</div>\n    </details>\n    <div class=\"satir\" style=\"margin-top: 12px\"><button class=\"ana\" id=\"baslat\">BAŞLAT</button><button id=\"iptal\" disabled>İPTAL</button></div>\n    <div id=\"hata\"></div>\n  </section>\n</div>\n<div>\n  <section>\n    <h2>Durum</h2>\n    <div id=\"asama\" class=\"kucuk\">Bekliyor.</div>\n    <div class=\"cubuk\"><span id=\"ilerlemeCubuk\"></span></div>\n    <div class=\"sayilar\">\n      <div class=\"sayi\"><b id=\"sIslenen\">–</b><span>işlenen kare</span></div>\n      <div class=\"sayi\"><b id=\"sKaydedilen\">–</b><span>kaydedilen</span></div>\n      <div class=\"sayi\"><b id=\"sAtlanan\">–</b><span>atlanan (benzer)</span></div>\n      <div class=\"sayi\"><b id=\"sDoldurulan\">–</b><span>doldurulan kutu</span></div>\n      <div class=\"sayi\"><b id=\"sIz\">–</b><span>iz</span></div>\n      <div class=\"sayi\"><b id=\"sEta\">–</b><span>kalan süre</span></div>\n    </div>\n    <div class=\"kucuk\" id=\"ayrinti\" style=\"margin-top: 8px\"></div>\n  </section>\n  <section>\n    <h2>Zaman şeridi</h2>\n    <canvas id=\"serit\" width=\"1000\" height=\"46\" aria-label=\"Kare başına sonuç\"></canvas>\n    <div class=\"lejant\"><span><i style=\"background:var(--pos)\"></i>model buldu</span><span><i style=\"background:var(--dolgu)\"></i>dolduruldu</span><span><i style=\"background:var(--yok)\"></i>yok</span><span id=\"seritBilgi\" class=\"kucuk\"></span></div>\n    <div id=\"sonucMetin\"></div>\n  </section>\n  <section>\n    <h2>Önceki işler</h2>\n    <div id=\"isler\" class=\"kucuk\">Yok.</div>\n  </section>\n</div>\n</main>";

const theme = document.createElement('link');
theme.rel = 'stylesheet'; theme.href = '/static/arac-gomulu.css'; root.appendChild(theme);
const $ = s => root.querySelector(s);
const fmt = (v, n = 2) => v == null ? '–' : Number(v).toFixed(n).replace('.', ',');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const sure = s => s == null ? '–' : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
const V = { vid: null, meta: null, is: null, zaman: null };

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
function hata(m) { $('#hata').innerHTML = m ? `<div class="uyari">${esc(m)}</div>` : ''; }
function metaGoster(m) {
  V.vid = m.id; V.meta = m;
  $('#meta').innerHTML = `<b>${esc(m.ad)}</b><br>${m.W}×${m.H} · ${fmt(m.fps, 2)} fps · ${m.kare} kare · ${sure(m.sure_sn)}${m.codec ? ' · ' + esc(m.codec) : ''}`
    + `<br>${m.kopya ? 'Çalışma klasörüne kopyalandı.' : 'Yerinden okunuyor (kopyalanmadı).'}`;
}

// ---------------- video seçimi (yol ile; dosya kopyalanmaz)
$('#yolAc').onclick = async () => {
  hata('');
  try { metaGoster((await api('/api/video/yol', { yol: $('#yol').value })).meta); } catch (e) { hata(e.message); }
};
$('#benzerlik').oninput = () => { $('#benzerlikDeger').textContent = '%' + $('#benzerlik').value; };

// ---------------- başlat / iptal
function ayarlar() {
  return {
    benzerlik_esik: +$('#benzerlik').value / 100, maks_bakis: +$('#maks').value, guven: +$('#guven').value,
    kayit_araligi: +$('#aralik').value, en_kisa_iz: +$('#kisa').value, bytetrack: $('#bytetrack').checked,
    bosluk_doldur: $('#bosluk').checked, geri_bakis: $('#geri').checked, benzer_atla: $('#atla').checked,
    takip: $('#takip').checked,
    atla_esik: +$('#atlaEsik').value, imgsz: +$('#imgsz').value, test_pay: +$('#testPay').value, on_genislik: +$('#onGenislik').value,
  };
}
const modelSecimi = () => { const d = $('#model').value; return d.startsWith('k:') ? { kutuphane: d.slice(2) } : { tur: +d.slice(2) }; };
const secilenMod = () => ($('#modVeri').checked ? 'veri_seti' : 'video');
function modDegisti() {
  const veri = secilenMod() === 'veri_seti';
  $('#modUyari').hidden = !veri;
  $('#baslat').textContent = veri ? 'BAŞLAT (veri setine ekler)' : 'BAŞLAT (sadece video)';
  for (const id of ['aralik', 'atla', 'atlaEsik', 'testPay']) { const el = $('#' + id); if (el) el.disabled = !veri; }   // yalnızca kayıtla ilgili
}
$('#modVideo').onchange = modDegisti; $('#modVeri').onchange = modDegisti;
$('#baslat').onclick = async () => {
  hata('');
  if (!V.vid) { hata('Önce bir video seç.'); return; }
  const mod = secilenMod();
  if (mod === 'veri_seti' && !confirm('Bu mod kareleri VERİ SETİNE ekler (etiketleyicide M / MODEL ÖNERDİ olarak görünür). Emin misin?')) return;
  try {
    const r = await api('/api/video_etiket/baslat', { vid: V.vid, ...modelSecimi(), ayar: ayarlar(), mod, veri_setine_ekle_onay: mod === 'veri_seti' });
    V.is = r.id; izle();
  } catch (e) { hata(e.message); }
};
$('#iptal').onclick = async () => { try { await api('/api/video_etiket/iptal', {}); $('#asama').textContent = 'İptal ediliyor…'; } catch (e) { hata(e.message); } };

// ---------------- izleme (sayfa donmaz: iş sunucuda ayrı süreçte, burada yalnızca durum okunur)
function izle() {
  clearInterval(V.zaman);
  $('#baslat').disabled = true; $('#iptal').disabled = false;
  const tik = async () => {
    let d; try { d = await api('/api/video_etiket/durum?id=' + encodeURIComponent(V.is)); } catch (e) { return; }
    durumCiz(d);
    if (!d.calisiyor && d.sonuc) { clearInterval(V.zaman); $('#baslat').disabled = false; $('#iptal').disabled = true; bilgiYukle(); }
  };
  tik(); V.zaman = setInterval(tik, 1000);
}
function durumCiz(d) {
  const p = d.ilerleme || {}, s = d.sonuc;
  const toplam = p.toplam || 0, isl = p.islenen || 0;
  $('#asama').textContent = s && d.calisiyor ? (d.mod === 'video' ? 'Bitiyor…' : 'Bitti; kareler veri setine alınıyor…')
    : s ? ({ tamam: 'Bitti.', iptal: 'İptal edildi.', hata: 'Hata.' }[s.durum] || s.durum)
    : (p.asama_ad || 'Başlatılıyor…') + (p.gpu ? ` · ${p.gpu}` : '') + (p.hiz ? ` · ${fmt(p.hiz, 1)} kare/sn` : '');
  $('#ilerlemeCubuk').style.width = (s ? 100 : (toplam ? 100 * isl / toplam : 0)) + '%';
  const sy = s?.sayac || p;
  $('#sIslenen').textContent = s ? (sy.toplam_kare ?? '–') : (toplam ? `${isl}/${toplam}` : isl || '–');
  $('#sKaydedilen').textContent = sy.kaydedilen ?? '–';
  $('#sAtlanan').textContent = sy.atlanan ?? '–';
  $('#sDoldurulan').textContent = sy.doldurulan ?? '–';
  $('#sIz').textContent = sy.iz ?? (s?.izler ?? '–');
  $('#sEta').textContent = s ? '0:00' : (p.kalan_sn != null ? sure(p.kalan_sn) + (p.asama === 'takip' ? ' (1. aşama)' : '') : '–');
  $('#ayrinti').innerHTML = sy && sy.doldurulan != null
    ? `Doldurulanların ${sy.yeniden_tespit ?? 0} tanesi düşük güvenli yeniden tespitle, ${sy.benzerlik ?? 0} tanesi benzerlikle. `
      + `${sy.kisa_iz ?? 0} kısa iz doldurulmadı. ${sy.test_komsusu ?? 0} kare test karelerine yakın olduğu için kaydedilmedi`
      + `${sy.zaten_var ? `, ${sy.zaten_var} kare veri setinde zaten vardı` : ''}.`
      + (d.alinan != null ? ` Veri setine alınan: ${d.alinan}${d.calisiyor ? ' (sürüyor)' : ''}.` : '') : '';
  if (s) sonucCiz(s, d);
}
function sonucCiz(s, d) {
  const el = $('#sonucMetin');
  if (s.durum === 'hata') {
    // Sürüm damgası yoksa bu sonucu ESKİ bir video_etiket.py yazdı (durum.tmp -> durum.json hatası eski koddandır).
    const eski = !s.kod_surumu || /durum\.tmp/.test(s.mesaj || '');
    el.innerHTML = `<div class="uyari"><b>Hata:</b> ${esc(s.mesaj || '')}${s.log_son ? `<pre>${esc(s.log_son.join('\n'))}</pre>` : ''}`
      + (eski ? `<br><br><b>Bu işi eski kod çalıştırdı.</b> Bu hatayı veren dosya, şu an açık olan sürüm değil. `
        + `Uygulamayı kapat ve şu klasörden başlat: <code>${esc(V.kodKlasoru || '(yeni zip’i açtığın klasör)')}</code>. `
        + `Doğru klasördeysen sayfanın üstünde “Kod: … v4.7” yazar.` : '')
      + (s.kod_yolu ? `<br><span class="kucuk">İşi çalıştıran kod: ${esc(s.kod_yolu)} (v${esc(s.kod_surumu)})</span>` : '') + `</div>`;
    return;
  }
  if (s.durum === 'iptal') { el.innerHTML = `<div class="bilgi">${esc(s.mesaj || 'İptal edildi.')}</div>`; return; }
  seritCiz(s.serit || '');
  const sy = s.sayac || {};
  if (d.mod === 'video') {
    const g = s.gosterim || {}, id = encodeURIComponent(V.is), u = ad => `/api/video_etiket/${id}/dosya/${ad}`;
    el.innerHTML = `<div class="bilgi"><b>Video hazır.</b> ${g.kare ?? 0} karenin ${g.kutulu_kare ?? 0} tanesinde kutu var: `
      + `${g.model_kutu ?? 0} kutuyu model buldu (yeşil), ${g.dolgu_kutu ?? 0} kutu modelin kaçırdığı karelerde dolduruldu (turuncu kesikli). `
      + `<b>Veri setine ve etiketlere hiçbir şey yazılmadı.</b> Süre: ${sure(s.sure_sn)}.</div>`
      + (s.video_var ? (s.codec === 'h264' ? `<video controls preload="metadata" style="width:100%;margin-top:8px;border-radius:6px;background:#000" src="${u('etiketli_video.mp4')}"></video>`
        : '<div class="uyari">Video mp4v ile kodlandı (bilgisayarda ffmpeg yok); tarayıcı oynatamayabilir. İndirip VLC ile aç.</div>') : '')
      + `<div style="display:flex;gap:16px;flex-wrap:wrap;margin-top:8px;font-size:13px">`
      + (s.video_var ? `<a href="${u('etiketli_video.mp4')}?indir=1" style="font-weight:650">⬇ Videoyu indir (etiketli_video.mp4)</a>` : '')
      + `<a href="${u('analiz/rapor.txt')}" target="_blank">analiz/rapor.txt</a><a href="${u('analiz/kutular.jsonl')}" target="_blank">analiz/kutular.jsonl</a></div>`
      + (d.cikti_klasoru ? `<div class="kucuk" style="margin-top:6px">Çıktı klasörü: <code>${esc(d.cikti_klasoru)}</code></div>` : '');
    return;
  }
  el.innerHTML = `<div class="bilgi"><b>${d.alinan ?? sy.kaydedilen ?? 0} kare</b> etiketleme veri setine eklendi (“M”, kontrol edilmedi). `
    + `${sy.doldurulan ?? 0} kutu modelin kaçırdığı yerlerde kareler arası tutarlılıkla dolduruldu; bu kareler etiketleyicide <b>MODEL ÖNERDİ</b> listesinde kontrole gelir. `
    + `Hiçbiri onaylanmış sayılmaz ve bu kareler test setine girmez. Süre: ${sure(s.sure_sn)}. `
    + `<a href="/">Etiketleyici’yi aç</a></div>`;
}
function seritCiz(serit) {
  const cv = $('#serit'), W = cv.width = Math.max(300, Math.round(cv.clientWidth * devicePixelRatio)), H = cv.height = Math.round(46 * devicePixelRatio);
  const ctx = cv.getContext('2d'), n = serit.length;
  const css = getComputedStyle(document.documentElement), renk = { 0: css.getPropertyValue('--yok'), 1: css.getPropertyValue('--pos'), 2: css.getPropertyValue('--dolgu') };
  ctx.clearRect(0, 0, W, H);
  if (!n) return;
  for (let x = 0; x < W; x++) {   // bir sütuna düşen kareler: en az bir dolgu varsa mor, sonra yeşil, yoksa gri
    const a = Math.floor(x * n / W), b = Math.max(a + 1, Math.floor((x + 1) * n / W));
    const parca = serit.slice(a, b);
    ctx.fillStyle = renk[parca.includes('2') ? 2 : parca.includes('1') ? 1 : 0];
    ctx.fillRect(x, 0, 1, H);
  }
  const say = c => [...serit].filter(x => x === c).length;
  $('#seritBilgi').textContent = `${n} kare: ${say('1')} model buldu, ${say('2')} dolduruldu, ${say('0')} yok`;
  cv.onmousemove = e => { const r = cv.getBoundingClientRect(), k = Math.floor((e.clientX - r.left) / r.width * n); cv.title = `kare ${k}: ${{ 0: 'yok', 1: 'model buldu', 2: 'dolduruldu' }[serit[k]] ?? ''}`; };
}

// Seçilen modele göre ön küçültme ve uyarı: dışarıdan eklenen (tam kare) modelde eğitim genişliği; bu uygulamada
// 640 px parçalarla eğitilen modeller tam karede küçük nesneleri kaçırabilir.
function modelSecildi() {
  const deger = $('#model').value;
  if (deger.startsWith('k:')) {
    const k = (V.kutuphane || []).find(x => 'k:' + x.kimlik === deger);
    if (!k) return;
    $('#imgsz').value = k.imgsz || 640; $('#onGenislik').value = k.genislik || 0;
    const e = k.egitim && k.egitim.en_iyi;
    $('#modelYard').innerHTML = `Kendi modelin. Eğitimdeki ölçüm: ${e ? `mAP50 <b>${fmt(e.mAP50)}</b>, mAP50-95 ${fmt(e.mAP50_95)}` : 'results.csv bulunamadı'}; `
      + `girdi boyutu ${k.imgsz}. ${k.sinif_uyumu && k.sinif_uyumu.eslesmeyen.length ? `<span style="color:var(--neg)">Uygulamada olmayan sınıflar: ${esc(k.sinif_uyumu.eslesmeyen.join(', '))}</span>` : ''}`;
    return;
  }
  const m = (V.modeller || []).find(x => 't:' + x.tur === deger);
  if (!m) return;
  $('#onGenislik').value = m.dis?.tam_kare ? (m.dis.genislik || 0) : 0;
  $('#modelYard').innerHTML = m.dis
    ? (m.dis.tam_kare ? `Dışarıdan eklenen model: kare önce ${m.dis.genislik ? m.dis.genislik + " px'e küçültülür" : 'küçültülmeden verilir'}, imgsz ${m.dis.imgsz}.` : 'Dışarıdan eklenen, parçalarla eğitilmiş model.')
    : '<span style="color:var(--neg)">Bu model bu uygulamada 640 px parçalarla eğitildi; videoda tam kare çalıştırılınca küçük nesneleri (insanları) kaçırabilir. Mümkünse dışarıdan eklenen, tam kareyle eğitilmiş modeli seç.</span>';
}

// ---------------- açılış
async function bilgiYukle() {
  const b = await api('/api/video_etiket/bilgi');
  const sel = $('#model'), secili = sel.value;
  V.kutuphane = b.kutuphane || [];
  const kopt = V.kutuphane.map(k => `<option value="k:${esc(k.kimlik)}">${esc(k.ad)}${k.egitim && k.egitim.en_iyi ? ` · eğitimde mAP50 ${fmt(k.egitim.en_iyi.mAP50)}` : ''}</option>`).join('');
  sel.innerHTML = (kopt ? `<optgroup label="Kendi modellerin">${kopt}</optgroup>` : '') + (b.modeller.length ? '<optgroup label="Eğitim turları">' + b.modeller.map(m => `<option value="t:${m.tur}">Tur ${m.tur}${m.dis ? ` · dışarıdan: ${esc(m.dis.ad)}` : ''} · mAP50 ${fmt(m.map50)}${m.dis ? '' : ` · ${m.etiketli ?? '?'} etiketli kare`}</option>`).join('') + '</optgroup>'
    : '') || '<option value="">Model yok</option>';
  if (secili) sel.value = secili;
  V.modeller = b.modeller;
  sel.onchange = modelSecildi; modelSecildi();
  if (!sel.value) $('#modelYard').innerHTML = 'Henüz model yok. <a href="/model">Model</a> sayfasından kendi best.pt\'ni ekle.';
  if (!V.ayarYuklendi) {
    const v = b.varsayilan;
    $('#benzerlik').value = Math.round(v.benzerlik_esik * 100); $('#benzerlikDeger').textContent = '%' + $('#benzerlik').value;
    $('#maks').value = v.maks_bakis; $('#guven').value = v.guven; $('#aralik').value = v.kayit_araligi; $('#kisa').value = v.en_kisa_iz;
    $('#bytetrack').checked = v.bytetrack; $('#bosluk').checked = v.bosluk_doldur; $('#geri').checked = v.geri_bakis; $('#atla').checked = v.benzer_atla;
    $('#atlaEsik').value = v.atla_esik; $('#imgsz').value = v.imgsz; $('#testPay').value = v.test_pay;
    V.ayarYuklendi = true;
  }
  const ga = $('#geriAlKutu');
  if (b.geri_alinabilir) {
    ga.hidden = false;
    ga.innerHTML = `<div class="uyari"><b>${b.geri_alinabilir} kare</b> daha önce bu sayfadan veri setine eklenmiş ve henüz onaylamamışsın `
      + `(etiketleyicide MODEL ÖNERDİ). <button id="geriAl" style="margin-top:6px">Bu kareleri veri setinden çıkar</button>`
      + `<div class="kucuk" style="margin-top:4px">Silinmez: çalışma klasöründe video_etiket/geri_alinan/ altına taşınır. `
      + `${b.video_kareleri_onayli ? `Onayladığın ${b.video_kareleri_onayli} kareye dokunulmaz.` : ''}</div></div>`;
    $('#geriAl').onclick = async () => {
      if (!confirm(`${b.geri_alinabilir} onaylanmamış video karesi veri setinden çıkarılsın mı? (Yedek klasörüne taşınır.)`)) return;
      try { const r = await api('/api/video_etiket/geri_al', {}); ga.innerHTML = `<div class="bilgi">${r.sayi} kare veri setinden çıkarıldı. Yedek: <code>${esc(r.klasor || '')}</code></div>`; }
      catch (e) { hata(e.message); }
    };
  } else { ga.hidden = true; ga.innerHTML = ''; }
  modDegisti();
  if (b.mesgul && !b.calisan) hata(`Şu an ${b.mesgul} sürüyor; ekran kartı onda. Bitince başlatabilirsin.`);
  $('#isler').innerHTML = b.isler.length ? '<table>' + b.isler.map(i => `<tr><td>${esc(i.id)}</td><td>${esc((i.video || '').split(/[\\\/]/).pop())}</td>`
    + `<td>${esc({ tamam: 'tamam', iptal: 'iptal', hata: 'hata' }[i.durum] || i.durum)}</td><td>${i.mod === 'video' ? (i.gosterim ? `video · ${i.gosterim.model_kutu} model, ${i.gosterim.dolgu_kutu} dolgu` : 'video') : (i.sayac ? `veri seti · ${i.sayac.kaydedilen} kare, ${i.sayac.doldurulan} dolgu` : '')}</td>`
    + `<td><button data-is="${esc(i.id)}" style="padding:1px 8px">Göster</button></td></tr>`).join('') + '</table>' : 'Yok.';
  $('#isler').querySelectorAll('[data-is]').forEach(x => x.onclick = async () => { V.is = x.dataset.is; durumCiz(await api('/api/video_etiket/durum?id=' + encodeURIComponent(V.is))); });
  if (b.calisan && !V.zaman) { V.is = b.calisan; izle(); }
}
bilgiYukle().catch(e => hata(e.message));
document.addEventListener('sekme-degisti', () => { if(document.body.dataset.sekme === 'model') bilgiYukle().catch(e => hata(e.message)); });

}document.addEventListener('sekme-degisti',mount);document.addEventListener('DOMContentLoaded',mount);})();
