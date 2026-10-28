/* Descriptive controls and live telemetry. No synthetic model metrics. */
(() => {
  const q = s => document.querySelector(s);
  const percent = v => v == null || !Number.isFinite(Number(v)) ? 'Ölçülmedi' : '%' + (Number(v)*100).toFixed(1).replace('.', ',');
  const text = (el,t) => { if(el && el.textContent!==t) el.textContent=t; };
  const rehber = `<h3>4K kaynak, model girdisi ve çıktı ne demek?</h3>
    <p><b>Tam kare:</b> resmin tamamı model girdi boyutuna sığdırılır. 3840 px genişlik, 640 px girdide yaklaşık 6 kat küçülür. 12 px genişliğindeki bir taşıt yaklaşık 2 px kalabilir.</p>
    <p><b>Parçalı işlem:</b> büyük görüntü küçük, örtüşen bölgelere ayrılır. Küçük nesnelerin ayrıntısı daha iyi korunabilir; daha çok işlem ve süre gerektirir. SAHI bir tahmin yöntemidir; eğitim yapmak değildir.</p>
    <table><thead><tr><th>Kaynak</th><th>Tam kare başlangıcı</th><th>SAHI başlangıcı</th></tr></thead><tbody><tr><td>1080p · 1920×1080</td><td>Hız: 640 · Ayrıntı: 960</td><td>640–768 px parça</td></tr><tr><td>4K · 3840×2160</td><td>Hız: 640 · Dengeli: 960 · Ayrıntı: 1280</td><td>1024 px parça · %20 örtüşme</td></tr></tbody></table>
    <p>Bu değerler başlangıç denemesidir; en iyi ayarı aynı doğrulama setinde karşılaştır. 1600–1920 daha çok GPU belleği ister, doğruluğu garanti etmez. Bellek yetersizse batch veya girdi boyutunu azalt.</p>
    <p><b>Girdi:</b> özgün görüntü → model içinde ölçeklenen görüntü/parça. <b>Çıktı:</b> kutular kaynak görüntünün koordinatlarına döndürülür. 4K görüntü için mutlaka 4K boyutunda eğitim gerekmez. Video çıktısının çözünürlüğü, video dışa aktarma ayarına bağlıdır. Dataset hazırlama özgün dosyaları küçültmez.</p>`;
  const guide=document.createElement('div'); guide.className='cozunurluk-rehber'; guide.innerHTML=rehber;
  q('#panel-kilavuz')?.append(guide);
  const help=document.createElement('div');help.className='cozunurluk-rehber';
  help.innerHTML=`<h3>Görüntülerine göre eğitim ayarı</h3><div class="satir"><label>Kaynak görüntülerin kaç piksel?<select id="kaynakCoz"><option value="3840">4K — 3840×2160</option><option value="1920">1080p — 1920×1080</option><option value="ozel">Başka çözünürlük / bilmiyorum</option></select></label><label>Önceliğin ne?<select id="egitimHedef"><option value="denge">Hız ve ayrıntı dengesi</option><option value="hiz">Hızlı deneme</option><option value="ayrinti">Küçük nesnelerde ayrıntı</option></select></label></div><p id="cozOneri"></p><button type="button" class="btn ana" id="cozUygula">Öneriyi eğitim girdisine uygula</button><details><summary>Tam kare, parça ve 4K’yı örnekle açıkla</summary>${rehber}</details>`;
  q('#epCikti').closest('.alan').before(help);
  function advise(){const size=q('#kaynakCoz').value, goal=q('#egitimHedef').value;const v=goal==='hiz'?640:goal==='ayrinti'?(size==='3840'?1280:960):960;help.dataset.imgsz=v;
    text(q('#cozOneri'),`${size==='ozel'?'Çözünürlüğü doğrulayarak başla. ':''}Tam kare eğitim için ${v} px başlangıç girdisi. ${goal==='ayrinti'?'Çok küçük nesnelerde SAHI ile parçalı tahmini de karşılaştır. ':''}Orijinal dosya korunur. Bu öneri henüz uygulanmadı; GPU belleği yeterliliğini kısa bir eğitimle kontrol et.`);}
  q('#kaynakCoz').onchange=advise;q('#egitimHedef').onchange=advise;advise();
  q('#cozUygula').onclick=()=>{q('#epImgsz').value=help.dataset.imgsz;text(q('#cozOneri'),`✓ Eğitim girdisi ${help.dataset.imgsz} px seçildi. Tam kare eğitim kullanılacak; özgün dosyalar değişmez.`);};
  const modelHelp=document.createElement('p');modelHelp.className='yard';modelHelp.textContent='Bu alan yeni eğitim başlatmaz. Eklediğin best.pt modelinin daha önce nasıl eğitildiğini belirtir. Kaynak 4K olsa da ön küçültme kullanmadıysan 0 bırak. Bilinmiyorsa eğitimdeki args.yaml dosyasını kontrol et.';
  q('#disMod').closest('.alan').append(modelHelp);
  const sahiHelp=document.createElement('details');sahiHelp.className='cozunurluk-rehber';sahiHelp.innerHTML='<summary>Parça boyutu, örtüşme ve çözünürlük kılavuzu</summary>'+rehber;q('#panel-sahi')?.append(sahiHelp);
  let pollBusy=false;
  window.egitimIzle=async()=>{
    if(pollBusy)return;pollBusy=true;
    try{
      const d=await api('/api/egitim_pipeline/durum');
      epUIKilitle(d.calisiyor);
      const c=d.config || {}, z=d.durum || {}, detail=z.detay || {};
      if(d.calisiyor){epDurumGuncelle(z);text(q('#egitimCanli'),`${z.mesaj || 'Başlatılıyor'} · Epoch ${detail.epoch ?? '–'}/${c.epochs ?? '–'} · Model: ${c.model} · Girdi: ${c.imgsz}px · Batch: ${c.batch===-1?'otomatik':c.batch} · Cihaz: ${c.cihaz} · Geçen: ${d.gecen_sn}s`);}
      else if(d.basarili){epDurumGuncelle({faz:'tamam',yuzde:100,mesaj:'Eğitim tamamlandı'});epMetriklerGoster(d.metrikler);epRaporGoster(d.rapor);text(q('#egitimCanli'),`Tamamlandı · ${window.EGITIM?.sure(d.gecen_sn) || d.gecen_sn+' sn'} · Model: ${d.model_yolu || '–'} · mAP50: ${percent(d.metrikler?.mAP50)}`);}
      else if(d.hata){q('#epHata').hidden=false;text(q('#epHata'),d.hata);text(q('#egitimCanli'),'İş durdu. Ayrıntı aşağıda.');}
    }catch(e){text(q('#egitimCanli'),'Eğitim durumu okunamadı: '+e.message+' · Yeniden denenecek.');}
    finally{pollBusy=false;}
  };
  let telemetryBusy=false;
  async function refresh(){if(document.hidden||telemetryBusy)return;telemetryBusy=true;
    try{
      const [d,sys]=await Promise.all([api('/api/durum'),api('/api/sistem')]);
      const a=d.ayarlar || {};
      window.EGITIM?.ozetGoster(d);
      const gpu=sys.gpu || [];
      text(q('#gpuCanli'),gpu.length?gpu.map(g=>`${g.ad} · VRAM ${g.vram_kullanilan_gb}/${g.vram_toplam_gb} GB · GPU ${g.kullanim_yuzde==null?'ölçülemedi':g.kullanim_yuzde+'%'} · ${g.sicaklik_c==null?'Sıcaklık ölçülemedi':g.sicaklik_c+' °C'} · ${g.guc_w==null?'Güç ölçülemedi':g.guc_w+' W'}`).join(' | '):'GPU telemetrisi alınamadı (NVIDIA sürücüsü veya nvidia-smi yok). Bu, CPU kullanıldığını tek başına kanıtlamaz.');
      if(d.is)text(q('#egitimCanli'),`Aktif öğrenme eğitimi · Epoch ${d.is.epoch ?? '–'}/${d.is.epochs ?? '–'} · ${d.is.mesaj || ''} · Cihaz ${d.is.cihaz || a.cihaz || '–'} · Batch ${d.is.batch ?? '–'} · ${d.is.gecen_sn}s`);
      await window.egitimIzle();
    }catch(e){text(q('#gpuCanli'),'Canlı bilgiler okunamadı: '+e.message);}
    finally{telemetryBusy=false;}
  }
  refresh();setInterval(refresh,4000);
})();
