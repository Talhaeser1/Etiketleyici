/* Ortak geçmiş ve gerçek epoch kayıtları. Grafikler örnek veri üretmez. */
(() => {
  'use strict';
  const q = s => document.querySelector(s);
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const valid = v => v !== null && v !== undefined && Number.isFinite(Number(v));
  const yuzde = v => valid(v) ? '%' + (Number(v) * 100).toLocaleString('tr-TR', {maximumFractionDigits:2}) : 'Kayıt yok';
  const number = v => valid(v) ? Number(v).toLocaleString('tr-TR', {maximumFractionDigits:3}) : '—';
  const duration = v => !valid(v) ? 'Kayıt yok' : `${Math.floor(v / 3600) ? Math.floor(v / 3600) + ' sa ' : ''}${Math.floor(v % 3600 / 60)} dk ${Math.round(v % 60)} sn`;
  const date = v => v && !Number.isNaN(new Date(v).getTime()) ? new Date(v).toLocaleString('tr-TR') : 'Tarih kaydı yok';
  const source = e => e.olcum_kaynagi === 'test' ? 'Test seti' : e.olcum_kaynagi === 'dogrulama' ? 'Son epoch doğrulaması' : 'Ölçüm kaydı yok';
  const states = {tamam:'Tamamlandı', hata:'Hata', iptal:'İptal', calisiyor:'Sürüyor', bilinmiyor:'Durum kaydı eksik'};
  const metricNames = [['map50','mAP50'], ['map95','mAP50–95'], ['precision','Precision'], ['recall','Recall']];
  const store = {list:[], stamp:'', selected:null, manual:false, bekleyen:null, token:0,
                 hepsi:(()=>{try{return localStorage.getItem('egitimDosyasizGoster')==='1';}catch(e){return false;}})()};
  const card = (label, value, sub='') => `<div class="olcu"><span>${esc(label)}</span><b>${esc(value)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}</div>`;
  const title = e => e.ad || `${e.model || 'Model adı kaydedilmemiş'} · ${e.tur_tipi}`;
  const seriesColors = ['#49b8f4','#efb551','#ad8cf4','#37c8ad','#ee819d','#b4c879'];

  function graph(rows, series, caption, rate=false) {
    const data = rows.filter(r => valid(r.epoch));
    const used = series.filter(([key]) => data.some(r => valid(r[key])));
    if (!data.length || !used.length) return `<div class="run-chart"><h3>${esc(caption)}</h3><p class="bos-durum">Bu grafik için epoch kaydı bulunamadı.</p></div>`;
    const maxX = Math.max(...data.map(r => Number(r.epoch))), minX = Math.min(...data.map(r => Number(r.epoch)));
    const values = used.flatMap(([key]) => data.filter(r=>valid(r[key])).map(r=>Number(r[key])));
    const maxY = rate ? 1 : Math.max(0.000001, ...values) * 1.12;
    const W=640, H=290, L=66, R=22, T=20, B=52;
    const x = v => L + (maxX===minX ? .5 : (v-minX)/(maxX-minX)) * (W-L-R);
    const y = v => H-B - v/maxY*(H-T-B);
    let svg='';
    for (let i=0;i<=4;i++) {
      const value=maxY*i/4, yy=y(value);
      svg+=`<line class="chart-grid" x1="${L}" y1="${yy}" x2="${W-R}" y2="${yy}"/><text class="chart-label" x="${L-10}" y="${yy+5}" text-anchor="end">${esc(rate ? Math.round(value*100)+'%' : value<.01 && value>0 ? value.toExponential(1) : number(value))}</text>`;
    }
    const ticks=[...new Set([minX,Math.round((minX+maxX)/2),maxX])];
    for(const ep of ticks) svg+=`<text class="chart-label" x="${x(ep)}" y="${H-28}" text-anchor="middle">${ep}</text>`;
    svg+=`<text class="chart-label" x="${W/2}" y="${H-5}" text-anchor="middle">Epoch</text>`;
    used.forEach(([key,label],i)=>{
      let path='', connected=false;
      data.forEach(r=>{if(!valid(r[key])){connected=false;return;}path+=(connected?'L':'M')+x(r.epoch).toFixed(2)+','+y(r[key]).toFixed(2);connected=true;});
      svg+=`<path d="${path}" fill="none" stroke="${seriesColors[i]}" stroke-width="2.6" stroke-linejoin="round"/>`;
      const stride=Math.max(1,Math.ceil(data.length/250));
      data.forEach((r,j)=>{if(valid(r[key])&&(j%stride===0||j===data.length-1))svg+=`<circle cx="${x(r.epoch)}" cy="${y(r[key])}" r="${data.length===1?5:2.8}" fill="${seriesColors[i]}"><title>Epoch ${r.epoch} · ${esc(label)}: ${esc(rate?yuzde(r[key]):number(r[key]))}</title></circle>`;});
    });
    return `<figure class="run-chart"><figcaption>${esc(caption)}</figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(caption)}; ${data.length} epoch kaydı">${svg}</svg><div class="chart-legend">${used.map(([,label],i)=>`<span><svg viewBox="0 0 16 8" aria-hidden="true"><path d="M0 4H16" stroke="${seriesColors[i]}" stroke-width="3"/></svg>${esc(label)}</span>`).join('')}</div></figure>`;
  }

  function classes(e) {
    const entries=Object.entries(e.sinif_bazli || {});
    if(!entries.length) return '<p class="bos-durum">Sınıf bazında ölçüm kaydı bulunamadı. Genel sonuçlar yukarıda gösteriliyor.</p>';
    return `<div class="run-class-grid">${entries.map(([name,m])=>`<article class="run-class"><h3>${esc(name)}</h3><div class="class-map">${yuzde(m.map50)} <span>mAP50</span></div><progress value="${valid(m.map50)?m.map50:0}" max="1" aria-label="${esc(name)} mAP50"></progress><dl><div><dt>Precision</dt><dd>${yuzde(m.precision)}</dd></div><div><dt>Recall</dt><dd>${yuzde(m.recall)}</dd></div></dl></article>`).join('')}</div>`;
  }

  // "İncelenen eğitim" seçicisinin yanındaki iki düğme. Detay her yenilenişte yeniden yazıldığı için
  // düğmeler detayın içinde değil araç çubuğunda durur: hangi kayıt seçiliyse ona uygulanır.
  function araclar(e) {
    const yok=!e.model_mevcut, kopya=e.kutuphane_kopyasi;
    const silNeden=yok?'Bu kaydın model dosyası diskte yok.'
      :kopya?'Asıl dosya taşınmış; gösterilen model kütüphanedeki kopya. Onu Model sayfasından yönet.'
      :'Yalnızca ağırlık dosyası silinir: eğitim kaydı, grafikleri, results.csv ve raporu kalır. Aktif model olarak seçtiğin ağırlık silinmez.';
    q('#runToolbarActions').innerHTML=`<button class="btn" id="runRename" data-id="${esc(e.id)}" data-ad="${esc(e.ad || '')}" title="Bu eğitime kendi adını ver; diskteki dosya adı best.pt kalır.">Yeniden adlandır</button>`
      +`<button class="btn tehlike" id="runWeightDelete" data-id="${esc(e.id)}"${yok||kopya?' disabled':''} title="${esc(silNeden)}">best.pt sil</button>`;
  }

  async function detail(id, bos) {
    const token=++store.token;
    const box=q('#runDetail');
    if(!id){box.innerHTML=`<div class="bos-durum">${bos || 'Bu veri klasörüyle ilişkili eğitim kaydı bulunamadı. Aşağıdan önceki eğitim çıktını bağlayabilirsin.'}</div>`;q('#runToolbarActions').innerHTML='';q('#runCsv').hidden=true;return;}
    try {
      const e=await api('/api/egitim/'+encodeURIComponent(id));
      if(token!==store.token)return;
      const cfg=e.ayarlar || {}, split=e.veri_ozeti?.bolumler || {};
      const rows=e.grafik_verisi || [];
      araclar(e);
      const csvLink=q('#runCsv');csvLink.hidden=!e.csv_yolu;csvLink.href='/api/egitim/'+encodeURIComponent(id)+'/epoch.csv';
      const maxRow=rows.filter(r=>valid(r['metrics/mAP50-95(B)'])).reduce((a,b)=>!a||b['metrics/mAP50-95(B)']>a['metrics/mAP50-95(B)']?b:a,null);
      box.innerHTML=`<div class="run-title"><div><h3 id="runAd">${esc(e.ad || e.model || 'Eğitim sonucu')}</h3><p>${esc(e.tur_tipi)} · ${esc(date(e.tarih))}${e.tarih_tahmini?' · dosya tarihi':''}</p></div><span class="run-status ${e.durum==='tamam'?'complete':'other'}">${esc(states[e.durum] || e.durum)}</span></div>
        <p class="run-source">${esc(source(e))}${e.eski_test?' · Önceki test setine ait':''}. Bu sonuç seçili eğitim kaydına aittir.</p>
        <div class="run-metrics">${metricNames.map(([key,label])=>card(label,yuzde(e.metrics[key]))).join('')}</div>
        <div class="run-facts">${card('Tamamlanan epoch',e.epoch_yapilan ?? 'Kayıt yok',e.epochs?'Hedef üst sınır: '+e.epochs:'')}${card('Toplam işlem süresi',duration(e.sure_sn),'Hazırlama, eğitim ve test')}${card('Model girdisi',cfg.imgsz?cfg.imgsz+' px':'Kayıt yok',cfg.batch===-1?'Batch: otomatik':cfg.batch?'Batch: '+cfg.batch:'')}${card('Train / Val / Test',Object.keys(split).length?`${split.train ?? '—'} / ${split.val ?? '—'} / ${split.test ?? '—'}`:'Kayıt yok','Görüntü sayısı')}</div>
        ${e.hata?`<p class="uyari">${esc(e.hata)}</p>`:''}
        <div class="run-subheading"><h3>Epoch boyunca gelişim</h3><p>Bu grafikler eğitim ve doğrulama kayıtlarıdır. Yukarıdaki son test ölçümü ayrı değerlendirilir.${maxRow?' En yüksek doğrulama mAP50–95: epoch '+maxRow.epoch+'.':''}</p></div>
        ${e.grafik_mesaji?`<p class="bos-durum">${esc(e.grafik_mesaji)}</p>`:''}
        <div class="run-chart-grid">${graph(rows,[['metrics/mAP50(B)','mAP50'],['metrics/mAP50-95(B)','mAP50–95']],'Doğrulama başarımı',true)}${graph(rows,[['metrics/precision(B)','Precision'],['metrics/recall(B)','Recall']],'Doğrulama precision ve recall',true)}${graph(rows,[['train/box_loss','Eğitim'],['val/box_loss','Doğrulama']],'Kutu konumlandırma kaybı')}${graph(rows,[['train/cls_loss','Eğitim'],['val/cls_loss','Doğrulama']],'Sınıflandırma kaybı')}${graph(rows,[['train/dfl_loss','Eğitim'],['val/dfl_loss','Doğrulama']],'Kutu dağılımı kaybı (DFL)')}${graph(rows,[['lr/pg0','Grup 0'],['lr/pg1','Grup 1'],['lr/pg2','Grup 2']],'Öğrenme hızı')}</div>
        <div class="run-subheading"><h3>Sınıfların sonuçları</h3><p>${esc(source(e))} ölçümleri.</p></div>${classes(e)}
        <details class="gelismis"><summary>Model dosyası ve eğitim ayarları</summary><p>Başlangıç modeli: <b>${esc(e.model || 'Kayıt yok')}</b></p><p>Üretilen ağırlık: <code>${esc(e.model_yolu || 'Kayıt yok')}</code></p>${e.model_yolu&&!e.model_mevcut?'<p class="uyari">Kayıtlı model dosyası bu konumda bulunamadı.</p>':''}${e.kutuphane_kopyasi?'<p class="run-source">Asıl eğitim klasörü taşınmış; yukarıdaki dosya model kütüphanesindeki birebir kopyadır.</p>':''}<p>Eğitim sonucu burada gösterilir; etiketleme için kullanılan model ayrıca seçilir.</p><dl class="run-settings">${['cihaz','optimizer','patience','workers','lr0','seed'].map(k=>`<div><dt>${esc({cihaz:'Cihaz',optimizer:'Optimizer',patience:'Erken durdurma',workers:'Veri yükleme işçisi',lr0:'Başlangıç öğrenme hızı',seed:'Rastgelelik tohumu'}[k])}</dt><dd>${esc(cfg[k] ?? 'Kayıt yok')}</dd></div>`).join('')}</dl></details>
        ${e.gorseller?.length?`<details class="gelismis"><summary>YOLO grafikleri ve karışıklık matrisi</summary><div class="run-artifacts">${e.gorseller.map(n=>`<figure><figcaption>${esc(n)}</figcaption><img loading="lazy" alt="${esc(n)}" src="/api/egitim/${encodeURIComponent(id)}/gorsel/${encodeURIComponent(n)}"></figure>`).join('')}</div></details>`:''}
        ${e.rapor?`<details class="gelismis"><summary>Metin raporu</summary><pre class="run-report">${esc(e.rapor)}</pre></details>`:''}
        <p class="run-source">Geçmiş GPU kullanım grafiği bu kayıtta bulunmuyor. Ekrandaki canlı GPU değerleri şu anki kullanımı gösterir.</p>`;
      document.dispatchEvent(new Event('icerik-guncellendi'));
    } catch(e) {if(token===store.token){box.innerHTML=`<p class="uyari">Sonuç açılamadı: ${esc(e.message)}</p>`;}}
  }

  /* Yükleme sürerken gelen yoklama (6 sn) atlanır; zorla (force) gelen istek ise o yüklemenin bitmesini bekleyip
     yeniden yükler. Eskiden ikisi de sessizce atlanıyordu: yoklama sırasında "Yenile"ye basınca hiçbir şey olmuyordu.
     Dönüş: {degismedi:true} kayıtlar aynıysa, {hata} okunamadıysa (düğme geri bildirimi için; hata ayrıca #runError'da). */
  async function yukle(force=false) {
    if(document.body.classList.contains('etiketci-modu'))return;
    if(q('#runAd input'))return;   // ad düzenlenirken yoklama detayı yeniden çizip yazılanı silmesin
    if(store.bekleyen){
      if(!force)return store.bekleyen;
      await store.bekleyen;
      return yukle(true);
    }
    store.bekleyen=yukleIc(force);
    try{return await store.bekleyen;}finally{store.bekleyen=null;}
  }

  async function yukleIc(force) {
    try {
      const d=await api('/api/egitimler'+(force?'?yenile=1':''));
      // Yalnızca diskte best.pt'si olan kayıtlar listelenir: kullanıcı burada kendi eğittiği ya da
      // dışarıdan aldığı modelleri görmek istiyor. Uç bütün kayıtları döndürmeye devam eder (gösterge paneli).
      // "Eğitmeden etiket öner" ölçümleri (olcum) eğitim değildir: burada hiç listelenmez (Aktif öğrenme turları
      // tablosunda "(ölçüm)" olarak görünürler). Eskiden dosyası duran tek kayıt bir ölçüm olunca panel onu
      // "İncelenen eğitim" olarak açıyor, 25 sn'lik ölçüm süresini eğitim süresi gibi gösteriyordu.
      const olcumVar=(d.egitimler || []).some(e=>e.olcum);
      const tum=(d.egitimler || []).filter(e=>!e.olcum), gizlenen=tum.filter(e=>!e.model_mevcut).length, ozet=d.ozet || {};
      // Kartlar bütün kayıtları özetler, liste yalnızca dosyası duranları gösterir; bu yüzden damga
      // (stamp) tam listeden üretilir, yoksa gizlenen bir kayıt değişince kartlar eski kalıyordu.
      const list=store.hepsi?tum:tum.filter(e=>e.model_mevcut), stamp=JSON.stringify(tum)+store.hepsi;
      q('#runError').hidden=true;
      q('#runShowMissingSatir').hidden=!gizlenen&&!store.hepsi;
      q('#runShowMissingNot').textContent=`Dosyasız kayıtları da göster (${gizlenen})`;
      const degismedi=stamp===store.stamp;
      if(!force&&degismedi)return {degismedi};
      store.stamp=stamp;store.list=list;
      const tamamlanan=list.filter(e=>e.durum==='tamam');
      const last=tamamlanan.at(-1) || list.at(-1), old=store.selected;
      if(!store.manual || !list.some(e=>e.id===old))store.selected=last?.id || null;
      // Özet kartları sunucunun ozet'inden gelir: o bütün kayıtları sayar ve eğitimsiz ölçüm turlarını
      // "tamamlanan eğitim" saymaz. Eskiden kartlar aşağıdaki filtreli listeden sayıldığı için, hiçbir
      // kaydın best.pt'si diskte değilse "Tamamlanan eğitim 0 · Toplam kayıt 0 · Son eğitim Henüz yok"
      // yazıyor; aynı sayfadaki Eğitim Pipeline özeti ve tur tablosuyla çelişiyordu (ikisi de aynı
      // ozet'i kullanır). Dosyası olmayan kayıt sayısı artık "Toplam kayıt" kartının altında yazar.
      const sonEgitim=ozet.son;
      q('#dbKartlar').innerHTML=card('Tamamlanan eğitim',ozet.tamamlanan ?? 0,olcumVar?'"Eğitmeden etiket öner" ölçümleri sayılmaz':'')
        +card('Toplam kayıt',tum.length,gizlenen?`${gizlenen} kaydın best.pt dosyası diskte yok`:'')
        +card('Son eğitim',sonEgitim?title(sonEgitim):'Henüz yok')+card('Son eğitim süresi',duration(sonEgitim?.sure_sn));
      q('#runSelect').innerHTML=list.length?list.slice().reverse().map(e=>`<option value="${esc(e.id)}">${esc(title(e))} · ${esc(date(e.tarih))}</option>`).join(''):'<option value="">Eğitim kaydı bulunamadı</option>';
      q('#runSelect').value=store.selected || '';
      q('#dbListe').innerHTML=list.length?`<div class="run-table-scroll"><table><thead><tr><th>Eğitim</th><th>Durum</th><th>Ölçüm</th><th>Epoch</th><th>mAP50</th><th>Süre</th></tr></thead><tbody>${list.slice().reverse().map(e=>`<tr><td>${esc(title(e))}<small>${esc(date(e.tarih))}</small></td><td>${esc(states[e.durum] || e.durum)}</td><td>${esc(source(e))}</td><td>${e.epoch_yapilan ?? '—'} / ${e.epochs ?? '—'}</td><td>${yuzde(e.metrics.map50)}</td><td>${duration(e.sure_sn)}</td></tr>`).join('')}</tbody></table></div>`:'Kayıt bulunamadı.';
      for(const name of ['dbTur1','dbTur2'])q('#'+name).innerHTML=list.map(e=>`<option value="${esc(e.id)}">${esc(title(e))} · ${esc(e.id)}</option>`).join('');
      if(list.length>1)q('#dbTur2').selectedIndex=list.length-1;
      await detail(store.selected, gizlenen?'Diskte best.pt dosyası olan eğitim kaydı yok. Eski ölçümleri görmek için "Dosyasız kayıtları da göster" kutusunu işaretle.':'');
      return {degismedi};
    } catch(e){q('#runError').hidden=false;q('#runError').textContent='Eğitim geçmişi okunamadı: '+e.message;return {hata:'Eğitim geçmişi okunamadı: '+e.message};}
  }

  function ozetGoster(d) {
    const e=d.egitim_ozeti?.son, name=e?.model || d.ayarlar?.model || 'Model seçilmedi';
    const solModel=q('#solModel'); if(solModel) solModel.textContent=e?name+' · Eğitim tamamlandı':name;   // sol paneldeki özet kaldırıldı
    q('#canliModel').innerHTML=e?`<span class="run-eyebrow">SON TAMAMLANAN EĞİTİM</span><b>${esc(name)}</b><div class="vurgu">${yuzde(e.metrics.map50)}</div><span class="run-source">mAP50 · ${esc(source(e))}</span>${metricNames.slice(1).map(([key,label])=>`<div class="metrik-satir"><span>${label}</span><b>${yuzde(e.metrics[key])}</b></div>`).join('')}<p>${e.epoch_yapilan ?? '—'} epoch · ${duration(e.sure_sn)}</p><a class="btn" href="/?tab=egitim#egitim-sonuclari">Grafikleri incele</a>`:`<b>${esc(name)}</b><p>Bu veri klasörüne bağlı tamamlanmış eğitim bulunamadı.</p><a class="btn" href="/?tab=egitim#egitim-sonuclari">Eğitim geçmişini aç</a>`;
  }

  window.EGITIM={yukle,ozetGoster,yuzde,sure:duration};
  q('#runShowMissing').checked=store.hepsi;
  q('#runShowMissing').onchange=e=>{store.hepsi=e.target.checked;try{localStorage.setItem('egitimDosyasizGoster',store.hepsi?'1':'0');}catch(err){}store.manual=false;yukle(true);};
  q('#runSelect').onchange=()=>{store.manual=true;store.selected=q('#runSelect').value;detail(store.selected);};
  // Yenile: eğitim kayıtlarıyla birlikte model listesini de (AktifModel) tazeler; yeni eğitilen model seçicilerde görünür.
  dugmeIsle(q('#esYenile'),async()=>{
    const [r]=await Promise.all([yukle(true),window.AktifModel?window.AktifModel.yukle({zorla:true}):null]);
    if(r&&r.hata)throw new Error(r.hata);
    return r;
  });
  dugmeIsle(q('#historyImport'),async()=>{
    const status=q('#historyImportStatus');status.textContent='Kayıtlar aranıyor…';
    try{const r=await api('/api/egitimler/kaynak',{yol:q('#historyPath').value});status.textContent=r.bulunan+' eğitim kaynağı bağlandı.';store.manual=false;await yukle(true);await durumAl();}
    catch(e){status.textContent=e.message;throw e;}
  },{yukleniyor:'Aranıyor…',basarili:'Bulundu',mesaj:false});
  dugmeIsle(q('#dbKarsilastir'),async()=>{
    const a=q('#dbTur1').value,b=q('#dbTur2').value;
    if(!a||!b||a===b)throw new Error('İki farklı eğitim seç.');
    const r=await api(`/api/egitim/karsilastir?tur1=${encodeURIComponent(a)}&tur2=${encodeURIComponent(b)}`);if(r.hata)throw Error(r.hata);
    q('#dbKarsilastirSonuc').innerHTML=(r.uyari?`<p class="not-uyari">${esc(r.uyari)}</p>`:'<p>Aynı ölçüm grubundaki eğitimler.</p>')+`<table><tr><th>Metrik</th><th>Birinci eğitim</th><th>İkinci eğitim</th></tr>${metricNames.map(([k,l])=>`<tr><td>${l}</td><td>${yuzde(r.metrics1[k])}</td><td>${yuzde(r.metrics2[k])}</td></tr>`).join('')}</table>`;
  },{yukleniyor:'Karşılaştırılıyor…',basarili:'Karşılaştırıldı'});
  // Yeniden adlandırma: ad yalnızca bir etikettir, dosya adı best.pt kalır. Başlık yerinde düzenlenir (eskiden
  // tarayıcının prompt() penceresi açılıyordu): Enter ya da odaktan çıkmak kaydeder, Esc vazgeçer. Giriş kutusu
  // başlıkla aynı yazı tipi ve yükseklikte olduğu için alttaki satırlar kaymaz.
  document.addEventListener('click',e=>{
    const b=e.target.closest('#runRename'), h=q('#runAd');
    if(!b||!h||h.querySelector('input'))return;
    const onceki=h.textContent, eskiAd=b.dataset.ad||'';
    const giris=document.createElement('input');
    giris.className='run-ad-giris';giris.value=eskiAd;giris.maxLength=60;giris.placeholder=onceki;
    giris.setAttribute('aria-label','Eğitimin adı. Boş bırakırsan varsayılan başlığa döner. Enter kaydeder, Esc vazgeçer.');
    h.replaceChildren(giris);giris.focus();giris.select();
    b.disabled=true;
    let bitti=false;
    const kapat=async kaydet=>{
      if(bitti)return;
      bitti=true;
      const ad=giris.value.trim();
      if(!kaydet||ad===eskiAd){h.textContent=onceki;b.disabled=false;b.focus();return;}
      giris.disabled=true;
      try{
        const r=await api('/api/egitim/'+encodeURIComponent(b.dataset.id)+'/ad',{ad});
        toast(r.ad?'Ad kaydedildi: '+r.ad:'Ad kaldırıldı.');
        store.manual=true;store.selected=b.dataset.id;
        h.textContent=r.ad||onceki;   // yukle() detayı yeniden çizene kadar
        await yukle(true);
      }catch(err){toast('Ad kaydedilemedi: '+err.message);h.textContent=onceki;b.disabled=false;}
    };
    giris.addEventListener('keydown',ev=>{
      if(ev.key==='Enter'){ev.preventDefault();kapat(true);}
      else if(ev.key==='Escape'){ev.preventDefault();kapat(false);}
    });
    giris.addEventListener('blur',()=>kapat(true));
  });
  // Ağırlık silme: detay her yenilenişte yeniden yazıldığı için düğme olay dinleyicisi belgeye bağlanır.
  document.addEventListener('click',async e=>{
    const b=e.target.closest('#runWeightDelete');
    if(!b)return;
    const id=b.dataset.id;
    if(!confirm('Bu eğitimin best.pt dosyası silinsin mi?\n\nEğitim kaydı, grafikleri ve raporu kalır; yalnızca model dosyası silinir. Bu işlem geri alınamaz.'))return;
    b.disabled=true;
    try{
      const r=await api('/api/egitim/'+encodeURIComponent(id)+'/agirlik/sil',{});
      toast('best.pt silindi: '+r.silinen);
      if(window.AktifModel)window.AktifModel.yukle({zorla:true}).catch(()=>{});   // model listelerinden de düşsün
      store.manual=true;store.selected=id;
      await yukle(true);
    }catch(err){b.disabled=false;toast(err.message);}
  });
  document.addEventListener('sekme-degisti',()=>{if(['egitim','rapor'].includes(document.body.dataset.sekme))yukle();});
  document.addEventListener('click',e=>{const a=e.target.closest('a[href="/rapor"],a[href="/?tab=egitim#egitim-sonuclari"]');if(!a)return;e.preventDefault();sayfaSec('egitim');yukle();q('#egitim-sonuclari').scrollIntoView({block:'start'});});
  setInterval(()=>{if(!document.hidden&&document.body.dataset.sekme==='egitim')yukle();},6000);
  yukle();
})();
