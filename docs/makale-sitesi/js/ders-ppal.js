/* PPAL ders verisi, saf hesaplar ve yerel SVG demoları. */
(function (root) {
  'use strict';
  const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, Number(v)));
  const entropi = p => { p=clamp(p,.000001,.999999); return -p*Math.log(p)-(1-p)*Math.log(1-p); };
  const iou = (a,b) => { const x=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0])), y=Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1])); const ab=(a[2]-a[0])*(a[3]-a[1]), bb=(b[2]-b[0])*(b[3]-b[1]); return x*y/(ab+bb-x*y||1); };
  const q = (P, IoU, xi=.6) => 1-Math.pow(clamp(P),xi)*Math.pow(clamp(IoU),1-xi);
  const ema = (d, yeni, m=.99) => m*d+(1-m)*yeni;
  const w = (d, alpha=.3, beta=.2) => 1+alpha*beta*Math.log(1+(Math.exp(1/alpha)-1)*clamp(d));
  const u = (kutular, agirlik={}) => kutular.reduce((s,k)=>s+entropi(k.p)*(agirlik[k.sinif] ?? 1),0);
  const cos = (a,b) => { const dot=a.reduce((s,v,i)=>s+v*b[i],0), na=Math.hypot(...a), nb=Math.hypot(...b); return na&&nb ? clamp(dot/(na*nb),-1,1) : 0; };
  const tekYon = (a,b) => { const total=a.reduce((s,o)=>s+o.t,0); return total ? a.reduce((s,o)=>s+o.t*Math.max(0,...b.filter(x=>x.sinif===o.sinif).map(x=>cos(o.f,x.f)+1)),0)/total : 0; };
  const benzerlik = (a,b) => (tekYon(a,b)+tekYon(b,a))/2;
  const kCenter = (points,b,start=0) => { if(!points.length||b<1)return []; const selected=[Math.min(start,points.length-1)]; while(selected.length<Math.min(b,points.length)){ let best=-1, dist=-1; points.forEach((p,i)=>{ if(selected.includes(i))return; const nearest=Math.min(...selected.map(j=>Math.hypot(p.x-points[j].x,p.y-points[j].y))); if(nearest>dist){dist=nearest;best=i;} }); selected.push(best); } return selected; };
  const hesap={entropi,iou,q,ema,w,u,cos,benzerlik,kCenter};
  const adimlar=[
    ['Sorun ne?', ['Elimizde 1000 fotoğraf var, sadece 100’ünü etiketleyecek vaktimiz var.','Etiketlemek, her nesnenin çevresine kutu çizip adını yazmaktır.','Rastgele seçersek birbirine benzeyen fotoğrafları tekrar tekrar öğrenebiliriz.','PPAL, modele en çok şey öğretecek 100 fotoğrafı arar.'],'Her fotoğraf aynı değerde değildir.',[1]],
    ['Model bir kutuda ne kadar emin?', ['Model her kutu için “bu %80 araba” gibi bir olasılık söyler.','%50, yazı tura kadar kararsızdır.','YOLO gibi tek aşamalı modellerde kutu için “bu sınıf mı, değil mi?” iki seçeneği vardır (C′ = 2).'],'Kararsızlık, olasılık %50’ye yaklaştıkça artar.',[1]],
    ['Kararsızlığı ölçmek: entropi', ['Entropi modelin şaşkınlık puanıdır: H = −p·log p − (1−p)·log(1−p).','p = 0.5 iken H ≈ 0.693; p = 0.99 iken H ≈ 0.056.','Eğri tepe gibidir; tepesi %50’dedir.'],'Entropi = modelin şaşkınlık puanı.',[5]],
    ['Bir fotoğrafın puanı: kutuları topla', ['PPAL fotoğraftaki kutu entropilerini toplar; ortalama almaz.','Çok nesneli, kararsız fotoğraflar öne çıkar.','Bizim deneyimizde çok kutulu karelerin etiketleme emeği de arttı.'],'Foto puanı = kutu şaşkınlıklarının toplamı.',[4,5]],
    ['Bazı sınıflar daha zor: q', ['Eğitimde model gerçek kutuyla tahminini karşılaştırır.','P sınıf doğruluğu, IoU iki kutunun örtüşme oranıdır.','q = 1 − P^ξ · IoU^(1−ξ); makalede ξ = 0.6.','P ve IoU yüksekse q düşük, yani kolaydır.'],'Zorluk = yanlış sınıf + kötü kutu.',[2]],
    ['Sınıf zorluğunu biriktirmek: EMA', ['Her eğitim adımında sınıfın ortalama q değeri hesaplanır.','EMA: d ← m·d + (1−m)·yeni q; m = 0.99 ve başlangıç d = 1.','Sınıf bir adımda görünmezse momentumu 0.99 ile çarpılarak azaltılır.'],'Zorluk yavaş yavaş öğrenilir, bir adımla değişmez.',[2]],
    ['Zorluğu ağırlığa çevir: w', ['w = 1 + αβ·log(1 + γd), γ = e^(1/α) − 1.','Makalede α = 0.3, β = 0.2.','d = 0 ise w = 1; d = 1 ise w = 1 + β = 1.2.'],'Zor sınıf = biraz daha fazla puan.',[3]],
    ['DCUS: düzeltilmiş foto puanı', ['U(I) = Σ w_sınıf · entropi(kutu).','Kararsız kutu ve zor sınıf bir araya gelince fotoğraf öne geçer.'],'DCUS = entropi + sınıf zorluğu.',[4,5]],
    ['Aday havuzu: δ·b', ['Önce en yüksek puanlı δ·b foto aday olur; makalede δ = 4.','Benzer ardışık karelerden kaçınmak için daha geniş havuz gerekir.','δ = 1 olursa çeşitlilik seçimi için yer kalmaz.'],'Önce geniş aday listesi, sonra çeşitlilik.',[6]],
    ['İki foto ne kadar benzer? CCMS', ['Öznitelik vektörü, nesneyi anlatan sayı listesidir. Burada iki sayı ile çiziyoruz.','Kosinüs aynı yönlü oklarda 1, dik oklarda 0 olur.','Yalnız aynı sınıftaki nesneler eşleşir; yoksa katkı 0. Eşleşme puanı cos + 1’dir.','Her nesne güven t ile ağırlıklanır. S(A,B) = ½(S′(A,B) + S′(B,A)).'],'Benzerlik nesne nesne, sınıf sınıf ölçülür.',[7]],
    ['Çeşitli seçmek: k-Center-Greedy', ['Her turda seçilenlerin hepsine en uzak kalan adayı al.','Makale ardından k-means++ ile 100 tur iyileştirir; küme merkezi, kümesindeki diğerlerine toplam benzerliği en yüksek fotodur.'],'Kararsız ama birbirinden farklı.',[8]],
    ['Makalede sonuç ve bizim deney', ['Kurulum: RetinaNet + ResNet-50 (MMDetection); Pascal VOC 07+12 eğitim ve VOC07 test. İlk %5 etiket, tur başına +%2,5, 6 tur; 26 epoch ve 3 başlangıç ortalaması. δ=4, ξ=0.6, m=0.99, α=0.3, β=0.2.','Belirsizlik erken turlarda, çeşitlilik sonraki turlarda daha önemlidir.','Le ve ark. (2026) YOLOv8n video karelerinde PPAL için rastgeleye karşı yalnız +0,83 mAP50-95 buldu; fark istatistiksel olarak belirsiz. Bizim PPAL-DCUS uyarlamamız da video karelerinde rastgeleyi geçemedi. Ardışık kare benzerliği olası bir neden; CCMS yerine DINOv2 vektörüyle yaklaşım kullanıyoruz.'],'İyi yöntem, veriye ve uygulama koşullarına bağlıdır.',[1,2,3,4,5,6,7,8,9]]
  ];
  root.DersPPAL={hesap,adimlar};
  if(typeof module!=='undefined')module.exports=root.DersPPAL;
})(typeof window!=='undefined'?window:globalThis);
