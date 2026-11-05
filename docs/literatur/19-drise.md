# 19. D-RISE: nesne dedektörleri için kara kutu ısı haritası

## 1) Künye

- Başlık: Black-box Explanation of Object Detectors via Saliency Maps
- Yazarlar: Vitali Petsiuk, Rajiv Jain, Varun Manjunatha, Vlad I. Morariu, Ashutosh Mehra, Vicente Ordonez, Kate Saenko
- Yer / yıl: CVPR 2021 (arXiv yorumuna göre oral). arXiv:2006.03204, v1 5 Haziran 2020, v2 10 Haziran 2021. Lisans CC BY 4.0.
- Bağlantı: https://arxiv.org/abs/2006.03204 (2026-11-06'da açıldı; yöntem ayrıntıları arXiv HTML sürümünden okundu: https://arxiv.org/html/2006.03204v2)
- Bir cümlede: Resmin rastgele bölgelerini binlerce kez örtüp dedektörü yeniden çalıştırır; hedef kutu hangi örtmelerde "hâlâ bulunuyorsa" o örtmelerde açık kalan bölgeler önemlidir. Modelin içine bakmaz (gradyan gerekmez), yalnız giriş ve çıkışı kullanır.
- Temel aldığı yöntem: RISE (Petsiuk vd., sınıflandırıcılar için rastgele maskeleme, BMVC 2018). D-RISE bunu kutu + sınıf çıktısına uyarlar.

## 2) Yöntem adım adım

**Maske üretimi (RISE ile aynı)**
1. N adet küçük ikili ızgara üret: boyut h×w (görüntüden çok küçük). Her hücre p olasılıkla 1 (açık), yoksa 0 (örtülü).
2. Izgarayı çift doğrusal (bilinear) büyütmeyle (h+1)·C_H × (w+1)·C_W boyutuna çıkar; C_H = ⌊H/h⌋, C_W = ⌊W/w⌋ hücre boyutu.
3. Bundan (0,0) ile (C_H, C_W) arasında rastgele bir kaymayla H×W pencere kes. Sonuç yumuşak kenarlı, 0-1 arası bir maske.
4. Makaledeki ayarlar: N = 5000, p = 0,5, çoğu sonuç için 16×16 ızgara; bazı şekiller ve ortalama haritalar için 30×30. Ekte: YOLOv3 için 5000, Faster R-CNN için 2000 maske (30×30). Yazarlar p, h, w, N değerlerinin sezgisel seçildiğini açıkça söylüyor.

**Hedef ve öneri vektörleri**
- Her tespit d = [L, O, P]: L kutu köşeleri (x1, y1, x2, y2), O nesnelik (objectness, 0-1), P sınıf olasılıkları (C sınıf).
- Açıklanacak hedef d_t: kutu köşeleri, O_t = 1, sınıf vektörü tek-sıcak (one-hot). Hedefin modelden gelmesi gerekmez: elle çizilmiş (ya da modelin kaçırdığı) bir kutu da açıklanabilir. Gradyan yöntemleri bunu yapamaz.

**Benzerlik puanı (IoU × sınıf × nesnelik)**
- s(d_t, d_j) = s_L · s_P · s_O
  - s_L = IoU(L_t, L_j): konum uyumu
  - s_P = P_t ile P_j arasında kosinüs benzerliği: sınıf uyumu (P_t tek-sıcak olduğu için pratikte hedef sınıfın olasılığının normlanmış hali)
  - s_O = O_j: nesnelik (Faster R-CNN gibi nesneliği olmayan dedektörlerde atlanır)
- Çarpım bilinçli seçilmiş: mantıksal "VE" gibi davranır; terimlerden biri düşükse toplam düşer.

**Toplama**
1. N maske üret; açıklanacak tüm hedefler için d_t vektörlerini kur (tek maske geçişi tüm hedeflere hizmet eder).
2. Her maskeli resim M_i ⊙ I için dedektörü çalıştır, önerileri al.
3. Her hedef ve maske için ağırlık: w_i = max_j s(d_t, d_j^i) (o maskede hedefe en çok benzeyen öneri).
4. Isı haritası: H_t = Σ_i w_i · M_i (ağırlıklı toplam; görselleştirmede normlanır).

**Makaledeki sonuçlar (COCO, YOLOv3)**

| Yöntem | Pointing game (kutu) | Pointing game (maske) | Deletion ↓ | Insertion ↑ |
|---|---|---|---|---|
| Gradient | 0,7304 | 0,5195 | 0,0464 | 0,4561 |
| Grad-CAM | 0,5232 | 0,4209 | 0,0762 | 0,4050 |
| D-RISE | 0,9656 | 0,8458 | 0,0440 | 0,5622 |

- Süre: N = 5000 ile resim başına (tüm tespitler birlikte) YOLOv3'te yaklaşık 70 s, Faster R-CNN'de yaklaşık 170 s, NVIDIA Tesla V100 üzerinde.
- Ek bulgular: rastgele ağırlıklı modelde haritalar anlamsızlaşıyor (akıl sağlığı testi, sayı verilmemiş); modelin bağlamı (çevreyi) kullandığı ve önyargı öğrenebildiği gösteriliyor; 32 kişilik küçük bir kullanıcı çalışması var.

## 3) Bizim koda nasıl girer

**Mevcut durum**
- `backend/api/etiketleme.py` içindeki `acikla` (`GET /api/acikla/<name>`) ve `backend/servisler/kalite/aciklama.py::aciklama_hesapla` yalnız gözlenebilir kanıt topluyor (güven, sınıf rekabeti, boyut, komşu kare, benzer örnek). Docstring'de "ısı haritası gibi yöntemler ekran kartı gerektirir" notu var; D-RISE tam bu boşluğu doldurur.
- `backend/utils/cikarim.py::tahmin_et` tek kare çıkarım yapıyor ama her çağrıda `model.predict` (tek resim) çalıştırıyor; D-RISE için toplu (batch) çağrı gerekir. Bu dosya saf yardımcı katmanda olduğu için maske üretimi gibi saf numpy işler buraya, model yükleme ve zaman ölçümü servis katmanına gider.
- Kullanıcının önceki denemesi (`testt3/XAI_ARASTIRMA_CIKTI/xai/drift.jsonl`, yalnız okundu): "3x3 occlusion based target box attribution; NOT Grad-CAM", kare başına 0,33-0,47 s. Yani 9 bölmeli kaba örtme zaten denenmiş ve sonuçlar `XAI_GORSELLER/index.html` içinde "açıklama fark puanı" olarak karşılaştırılmış. D-RISE bunun daha ince ve rastgele maskeli genellemesi sayılabilir.

**Önerilen yerleşim (öneri, kod yazılmadı)**
- Yeni servis fonksiyonu: `backend/servisler/kalite/aciklama.py` içinde `isi_haritasi_hesapla(name, kutu, cls, norm, n_maske)`; `aciklama_hesapla` dokunulmadan kalır. Kutu normalize gelirse aynı `norm` dönüşümü yeniden kullanılır (kopya yazılmaz, küçük bir yardımcıya çıkarılabilir).
- Yeni uç: `GET /api/acikla_isi/<name>?x1..y2&cls&norm&n=` (etiketleme blueprint'i, url_prefix yok). Etiketçi kullanabilecekse `ETIKETCI_UCLARI` listesine `etiketleme.acikla_isi` eklenmeli, yoksa 403 döner.
- Uç PNG (yarı saydam kaplama) ya da küçük bir ızgara matrisi (örn. 32×32 değer, JSON) döndürür; istemci kendi tuvalinde boyar. JSON daha küçük ve tema uyumlu.
- Yanıtta mutlaka: `sure_ms`, `n_maske`, `izgara`, `p`, `taban_benzerlik` (maskesiz kırpıntıda hedefin s değeri), `yontem: "D-RISE benzeri, kara kutu örtme"`.
- Model: etiketleme ekranında hangi aktif model kullanılıyorsa (`backend/servisler/model/aktif.py`) o; GPU'da ayrı bir işlem kilidi gerekir, çünkü eğitim aynı 6 GB'ı kullanıyor olabilir. Eğitim sürüyorsa uç 409 dönüp "eğitim bitince deneyin" demeli.

**Kaç maske**
- Varsayılan N = 500 (hızlı önizleme), düğmede "ayrıntılı" seçeneğiyle N = 2000. Makalenin 5000'i 4K karede etkileşimli kullanım için fazla. RISE ailesinde gürültü yaklaşık 1/√N ile azalır; 500 maskede harita lekeli olur, bu yanıtta açıkça yazılmalı.
- Izgara: kırpıntı üzerinde 8×8 ya da 12×12. Küçük nesnede 16×16 hücreler nesneden küçük kalıp "benek" üretir (makale de ince ızgaranın benek ürettiğini ve daha çok maske gerektirdiğini söylüyor).
- p = 0,5 (makale değeri).

**Kırpıntıyla hızlandırma (makalede yok, bizim uyarlamamız)**
- 4K karede hedef kutu genelde küçük. Bütün kareyi maskelemek yerine kutunun çevresinden bağlam payıyla (örn. kutu kenarının 3 katı, en az 320 px) bir kırpıntı al, maskeleri yalnız bu kırpıntıya uygula, modeli kırpıntı üzerinde imgsz = 320 ya da 640 ile çalıştır.
- Hedef kutu kırpıntı koordinatlarına taşınır; IoU orada hesaplanır.
- İki seçenek var, farkı dürüstçe yazılmalı:
  1. **Yalnız kırpıntıyı çalıştır** (hızlı): model nesneyi farklı ölçekte görür; açıklama "bu kırpıntıdaki tespitin" açıklamasıdır, tam kare kararının değil. Önce maskesiz kırpıntıda hedef bulunuyor mu bakılır (taban_benzerlik); bulunmuyorsa harita üretilmez.
  2. **Maskeli kırpıntıyı tam kareye geri yapıştır** (sadık ama yavaş): model yine 4K kareyi (ya da parçalı çıkarımı) görür, yalnız kutu çevresi değişir. SAHI/parçalı modda yalnız kutuyu içeren parça yeniden çalıştırılabilir; bu, iki seçeneğin arası ve en makul varsayılan.
- Örtme değeri: makale çarpma kullanır (örtülen yer siyah). Drone karelerinde siyah leke modeli yanıltabilir; Ultralytics'in dolgu grisi (114) ya da bulanık resim de denenebilir. Bu makalenin önerisi değil; seçilen değer yanıtta yazılmalı.

**YOLOv8/YOLO11 için uyarlama gereği**
- YOLOv8 ve YOLO11 çapasız (anchor-free) ve ayrı nesnelik puanı yok: s_O atlanır (makale Faster R-CNN için de böyle yapıyor).
- `model.predict` NMS sonrası her kutu için yalnız en yüksek sınıfın güvenini verir; tam sınıf olasılık vektörü yok. Pratik yaklaşım: s_P = eşleşen kutunun hedef sınıftaki güveni (düşük conf eşiği, örn. 0,01, ve NMS'i sınıfa göre bırakmak). Tam kosinüs benzerliği için ham kafa çıktısı (NMS öncesi tensör) kullanılmalı; bu ek iş ve Ultralytics sürümüne bağlı.
- Basit uygulama ağırlığı: w_i = max_j IoU(hedef, kutu_j) · güven_j(hedef sınıf).

## 4) Maliyet (RTX 3050 6 GB)

Kesin ölçüm yapılmadı; aşağıdakiler tahmindir ve ilk iş olarak ölçülmelidir.

- Varsayım: YOLOv8n, 640×640, FP16, toplu çalıştırmada saf ileri geçiş kare başına yaklaşık 2-4 ms; `model.predict` üzerinden (ön/son işlem, NMS, Python yükü) tek tek çağrılırsa 8-15 ms. Kullanıcının 3x3 örtme denemesinde 10 geçiş 0,33-0,47 s sürmüş, yani o boru hattında geçiş başına yaklaşık 33-47 ms (büyük kare ön işlemi dahil). Bu, "tek tek predict" yolunun yavaş olduğunu gösteriyor.
- Maske üretimi ve uygulama GPU'da torch ile yapılırsa ihmal edilebilir; CPU'da numpy ile 640×640×N maske birkaç saniye ekleyebilir.

| N maske | Toplu, saf ileri geçiş (~3 ms) | Tek tek predict (~10 ms) | Önceki denemedeki hız (~40 ms) |
|---|---|---|---|
| 250 | ~1 s | ~2,5 s | ~10 s |
| 500 | ~1,5 s | ~5 s | ~20 s |
| 1000 | ~3 s | ~10 s | ~40 s |
| 2000 | ~6 s | ~20 s | ~80 s |
| 5000 | ~15 s | ~50 s | ~200 s |

- Kırpıntıyı 320 px'te çalıştırmak piksel sayısını 4'te birine indirir; nano modelde süre doğrusal düşmez (sabit yük baskın) ama yaklaşık 2 kat kazanç beklenebilir.
- Bellek: 640×640×3 FP16 bir resim ~2,4 MB; 32'lik toplu iş girişte ~80 MB, modelle birlikte 6 GB'ın çok altında. Eğitim aynı anda çalışıyorsa sorun çıkar.
- Sonuç: kırpıntı + toplu iş + N = 500 ile birkaç saniye hedeflenebilir; bu yüzden özellik yalnız düğmeyle çalışmalı ve süre ekranda yazılmalı.

## 5) MYO paragrafı

D-RISE (Petsiuk vd., CVPR 2021), bir nesne dedektörünün belirli bir kutu kararını açıklamak için modelin iç yapısına erişmeden çalışan bir yöntemdir. Görüntünün rastgele bölgeleri binlerce farklı maskeyle örtülür, dedektör her maskeli görüntüde yeniden çalıştırılır ve hedef kutunun ne kadar korunduğu, konum (IoU), sınıf benzerliği ve nesnelik puanının çarpımıyla ölçülür. Hedef korunurken açık kalan bölgeler ağırlıklandırılarak toplanır ve ısı haritası elde edilir. Projede bu yöntem, etiketleme ekranında seçili kutu için isteğe bağlı bir "neden bu kutu?" görseli olarak planlanmıştır. 4K drone karelerinde süreyi kısaltmak için maskeler yalnız kutu çevresindeki kırpıntıya uygulanacak, maske sayısı ve hesap süresi kullanıcıya gösterilecektir. Bu harita, modelin hangi bölgelere duyarlı olduğunu gösterir; nedensel bir kanıt değildir ve rastgele maskelere bağlı olarak her çalıştırmada küçük farklar gösterebilir.

## 6) Etkileşimli demo fikri

- Etiketleme ekranında açıklama panelinde (mevcut `/api/acikla` kanıtlarının altında) "Isı haritası (yaklaşık X s)" düğmesi. Tahmini süre, önceki ölçümlerden (son çalıştırma süresi) gösterilir.
- Çalışırken ilerleme: maskeler partiler halinde işlenir, her 100 maskede ara harita gönderilebilir (harita giderek netleşir; kullanıcı yakınsamayı görür). Basit sürümde tek seferlik yanıt + yükleme göstergesi yeterli.
- Kaplama: seçili kutu çevresinde yarı saydam ısı haritası, saydamlık kaydırıcısı, "kapat" düğmesi. Etiket ve kutu verisi değişmez (salt görselleştirme).
- Karşılaştırma modu: aynı kutuyu iki sınıfa göre açıkla (örn. "araba" ile "kamyon"); iki harita yan yana, sınıf karışıklığı anlaşılır.
- Elle çizilmiş ama modelin bulmadığı kutu için: "Model bu kutuyu maskesiz kırpıntıda da bulamıyor (taban benzerlik 0,0x); harita anlamlı değil" mesajı. Bu, makalenin "kaçırılan nesneyi açıklama" fikrinin dürüst sınırıdır.
- Küçük metin: "N = 500 maske, 8×8 ızgara, p = 0,5, süre 2,8 s, kırpıntı 3× bağlam. Rastgele maskelerle hesaplanır; tekrar çalıştırınca küçük farklar normaldir."

## 7) Riskler ve dürüstlük notu

- **Yaklaşık sonuç**: Harita Monte Carlo tahminidir; az maskeyle lekeli ve tekrarlanamaz olur. Tohum (seed) sabitlenip yanıtta yazılmalı.
- **Nedensellik değil duyarlılık**: Harita "örtünce kararın bozulduğu yerleri" gösterir. Örtme, modelin hiç görmediği yapay girdiler (siyah lekeler) üretir; düşüş kısmen bu dağılım dışı etkiden olabilir.
- **Kırpıntı uyarlaması makalede yok**: Kırpıntı yalnız çalıştırılırsa açıklanan şey tam kare kararından farklı olabilir. Yanıtta hangi modun kullanıldığı yazılmalı.
- **YOLOv8/YOLO11 farkı**: Nesnelik yok, NMS sonrası tam sınıf vektörü yok; benzerlik puanı makaledekiyle birebir aynı değil. "D-RISE benzeri" denmeli, "D-RISE" denmemeli.
- **Süre tahminleri ölçülmedi**: Tablo varsayımlara dayanıyor. Makalenin kendi sayısı V100'de YOLOv3 için ~70 s/5000 maske; bizim tahminlerimiz ilk uygulamada ölçülerek düzeltilmeli.
- **GPU paylaşımı**: Eğitim, video etiketleme ve kare seçim işçileri aynı 6 GB'ı kullanabilir; açıklama ucu onlarla çakışmamalı ve çakışmayı gizlememeli.
- **Kural uyumu**: Bu özellik etiket yazmaz, etiket değiştirmez. Video önizlemede kullanılmamalı (video önizleme çıkarım çalıştırmaz kuralı).
- **Makalenin kendi sınırları**: tek veri kümesi (COCO), iki dedektör, küçük kullanıcı çalışması, parametreler sezgisel; ayrı bir "sınırlılıklar" bölümü yok. Drone/küçük nesne verisinde değerlendirilmemiş.
- **Önceki deneme bağlamı**: Kullanıcının pilot deneyinde örtme XAI ile seçim (D) mAP50-95 0,564, belirsizlik (B) 0,592 verdi; tek tohum olduğu için XAI'nin aktif öğrenmeye katkısı kanıtlanmış değil. Bu özellik seçim aracı değil, etiketçiye açıklama aracı olarak sunulmalı.
