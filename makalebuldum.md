# Makale Bulundu — Aktif Öğrenme / Kare Seçimi Literatür (M4 derlemesi)

Bu liste, projemizde (100 etiketli karedan sonra sıradaki 100 karenin seçilmesi) hangi aktif-öğrenme makalelerinden fikir alabileceğimizi gösterir. docs/literatur/arama/M1.md, M2.md, M3.md ve docs/literatur/00-liste.md dosyaları okundu, tekrarlar birleştirildi ve bağlantısı olmayan veya konu dışı makaleler çıkarıldı. Seçilen her makalenin arXiv bağlantısı 07.11.2026 tarihinde yeniden açıldı ve başlığının kaynaktan farklı olmadığına emin olduk. Sayılar yalnız makalelerin özetlerinden alındı; özetinde sayı yoksa "makalede açık sayı yok" yazıldı.

## ANA TABLO

| # | Makale (yıl, bağlantı) | Ne yapıyor | Ne kadar başarılı (veri seti + sayı) | Hangi yöntemler | Bize yararı |
|---|---|---|---|---|---|
| 1 | TypiClust — Düşük bütçeli aktif öğrenme (2022) — https://arxiv.org/abs/2202.02794 | Düşük bütçede "tipik" kareleri seçer; yüksek bütçede belirsiz karelere geçer | CIFAR-10'da 10 etiketli örnekle %93,2 doğruluk; rastgele seçime göre %39,4 iyileştirme | Kümeleme + yoğunluk (k-en yakın komşu) ile tipiklik ölçüsü | Tam 100-etiket bütçesine uygun; sadece görüntü vektörü ister, DINOv2/CLIP ile denenebilir |
| 2 | PPAL — Plug and Play Aktif Öğrenme Nesne Algılama için (2022/CVPR 2024) — https://arxiv.org/abs/2211.11612 | İki aşamalı: zorlukla düzeltülmüş belirsizlikle aday havuz, sonra sınıfa bağlı kutu benzerliğiyle çeşitli kareler | makalede açık sayı yok | Belirsizlik (zorlukla yeniden ağırlandırılmış), çeşitlilik (sınıfa bağlı benzerlik + k-means++), tak-ve-çalışır | YOLO'na değişiklik yok; mevcut belirsizlik seçimine çeşitlilik ekler |
| 3 | CALD — Tutarlılığa Dayalı Aktif Öğrenme Nesne Algılama için (2021/CVPR-2022 Workshop) — https://arxiv.org/abs/2103.10374 | Kareyi değiştirip (ör. ayna) tekrar tahmin eder; tutarsız çıkış bilgilidir, seçilir | Faster R-CNN ile PASCAL VOC 2007/2012 ve MS COCO'da rastgele seçime göre +2,9/+2,8/+0,8 mAP | Tutarlılık (artırılmış görüntü karşılaştırması), tek model–tek çıkarım, lokal odaklı puan, mutual information | Eğitim boru hattına dokunmadan ikinci bir çıkarım yeterli; YOLO ile kolay denenebilir |
| 4 | Box-Level Active Detection / ComPAS (2023/CVPR 2023 highlight) — https://arxiv.org/abs/2303.13089 | Bütçeyi kare değil kutu sayısıyla ölçer; yalnızca bilgilendirici kutuları düzeltir, diğerlerine pseudo etiket atar | VOC0712'de %19 kutu etiketiyle %100 denetimli performans; COCO'da en fazla +4,3 mAP; %85 indirimiyle %90 performans | Kutu bazlı bütçe, ComPAS (ikilemli pseudo-etiket), input-end komite, pseudo-etiketleme | Kalabalık karelerde yalnızca şüpheli kutulara odaklanarak etiketleme süresini kısaltır |
| 5 | Not All Labels Are Equal (2021/arXiv) — https://arxiv.org/abs/2106.11921 | Belirsiz kareleri insana, kesin kareleri pseudo etiketle modele bırakarak maliyeti düşürür | PASCAL VOC07+12 ve MS COCO'da en fazla %7,7 mAP iyileştirme veya en fazla %82 etiket maliyeti indirimi | Belirsizlik + dayanıklılık, otomatik etiketleme (pseudo label), sınıf dengesi | Belirsiz kare insana, kesin kare modele fikri pilotta denenebilir; pseudo-etiket kalitesi düşük olabilir |
| 6 | FOCAL — Maliyet Bilgilendirici Video Veri Seti Aktif Öğrenme (2023/IEEE Big Data) — https://arxiv.org/abs/2311.10591 | Video etiketleme süresini ölçen veri seti; ardışık video yapısından yararlanan performans-maliyet dengesi | 126 video dizisi, 69 şehir sahnesi; FLOPS en az %77,67 azaltıldı; en iyi yöntem 113 saat daha ucuz | Conformal aktive öğrenme, sekans yapısı, sıra seçme, gerçek etiketleme-maliyet etiketleri | Video etiketleme maliyeti merkezi konu; düşük bütçe için ölçüm referansı sağlar |
| 7 | Core-Set — Aktif Öğrenme Çerçeve Yaklaşımı (2018/ICLR 2018, arXiv 2017) — https://arxiv.org/abs/1708.00489 | Etiketli karelere en uzak kareleri seçerek bütün veriyi örtmeye çalışır (açgözlü k-merkez) | makalede açık sayı yok | k-merkez (min-max) açgözlü seçim, 2-OPT garanti | Benzer karelerin tekrar seçilmesini engeller; kodda `k_merkez_sec` olarak var |
| 8 | Lokalizasyon-Bilgilendirici Aktif Öğrenme Nesne Algılama için (2018/arXiv) — https://arxiv.org/abs/1801.05124 | Lokalizasyon sıklığı ve istikrar metrikleriyle sınıflandırma-dayanak seçimi güçlendirir | PASCAL 2007/2012'de etiketli veriyi %25'e kadar azaltır; %96,5/%81,9 ortalama göreli iyileştirme | Lokalizasyon sıklığı ve istikrar, gürültü testi | Küçük bütçede değerli kareleri bulur; kutu-kararlılığı YOLO çıkışından hesaplanabilir |
| 9 | COWAL — Korelasyon-Bilgilendirici Aktif Öğrenme Video Parçalama için (2023/WACV 2024) — https://arxiv.org/abs/2311.08811 | Kareleri karşıtlıkla öğrenilmiş gizlı uzaya koyar; ardışık kare kümelerinden temsilci kareler seçer | makalede açık sayı yok | Karşıtlıkla öğrenme, embedding, ardışık kare kümeleme, belirsizlik + temsilcilik | Ardışık kare benzerliğinden temsilci kare seçimi; zamansal tutarlılık ve çeşitlilik ilhamı |
| 10 | Active Teacher — Yarı-Denetimli Nesne Algılama için (2023/arXiv) — https://arxiv.org/abs/2303.08348 | Öğretmen-öğrenci çerçevesi yinelenir; etiket seti zorluk/bilgi/çeşitlilikle büyür, pseudo etiket kalitesi artar | MS-COCO'da Faster R-CNN, %100 denetimli performansa %40 etiketli örnekle ulaşır | Yinelemeli öğretmen-öğrenci; zorluk/bilgi/çeşitlilik puanlama ve etiket setine ekleme | Az etiketle başla, akıllıca büyüt fikri; pseudo-etiket akışına model olur |
| 11 | Aktif Öğrenme Video Takip için (2019/ICML 2019) — https://arxiv.org/abs/1912.12557 | İleri-geri takip edilen tespitleri çizge içinde bağlar; eşleştirme üzerinden adversarial yaklaşımla çelişkileri bulur | makalede açık sayı yok | Yapılandırılmış tahmin, çizge/takip bağlantısı, adversarial aktive öğrenme, eşleştirme | Ardışık kare takip ilişkisini kare seçimi ve etiket yaymaya katkı sağlar |
| 12 | ProbCover — Kapsama Açısından Aktif Öğrenme (2022/NeurIPS 2022) — https://arxiv.org/abs/2205.11320 | Her kare çevresine sabit yarıçaplı top çizer; en çok örtülmemiş alanı kapan kareyi seçer | makalede açık sayı yok | Olasılık kapsamı enbüyütme; yalnızca vektörler arası uzaklık | Düşük bütçede TypiClust'tan sonra iyi raporlanan; sadece hazır vektörle çalışır, GPU maliyeti yok |
| 13 | BADGE — Çeşitli Belirsiz Gradyan Alt Sınırlarıyla Toplu Aktif Öğrenme (2020/ICLR 2020, arXiv 2019) — https://arxiv.org/abs/1906.03671 | Belirsiz ve çeşitli kareleri tek adımda seçer; gradyan uzayında büyük çeşitli vektörleri alır | makalede açık sayı yok | Gradyan embedding + k-means++ başlangıcı; belirsizlik + çeşitlilik tek adımda | Koddaki `akilli_sec` bunun bir çeşidi; gradyan yerine DINOv2/CLIP vektörüyle YOLO'ya uyarlanabilir |
| 14 | Düşük Bütçeli Aktif Öğrenme İçin Basit Bir Taban Hattu (2021/arXiv) — https://arxiv.org/abs/2110.12033 | Self-supervised vektörler üzerinde tek seferlik k-means, küme merkezine en yakın kareleri seçer | ImageNet'de %0,2 bütçede k-means seçimi son teknoloji yöntemlerini geçebiliyor | Tek seferlik self-supervised özellik çıkarma + k-means, küme merkezine en yakın örnek | Neredeyse sıfır maliyetli karşılaştırma tabanı; kodda `kume_sec("merkez")` + DINOv2 vektörü aynısı |

## MAKALE DETAYLARI

### 1. TypiClust — Düşük Bütçeli Aktif Öğrenme (2022)
- Yazarlar: Guy Hacohen, Avihu Dekel, Daphna Weinshall; ICML 2022 (PMLR 162), arXiv ön baskısı 2022
- Bağlantı: https://arxiv.org/abs/2202.02794
- Ne yapıyor: Düşük bütçede en çok bilgi verecek "tipik" (yoğun bölgenin ortasındaki) kareleri seçer; bütçe arttıkça belirsiz karelere geçer. Zıt stratejiler düşük ve yüksek bütçede ayrı ayrı önerilir.
- Başarı: CIFAR-10'da 10 etiketli örnekle %93,2 doğruluk; rastgele seçime göre %39,4 iyileştirme (makale özeti).
- Yöntemler: Kümeleme + yoğunluk (k-en yakın komşu) ile tipiklik ölçüsü; düşük bütçede tipik, yüksek bütçede atik seçimi.
- Bize yararı: Tam 100-etiket bütçesine uygun; ucuz, sadece görüntü vektörü ister, DINOv2/CLIP vektörleriyle doğrudan denenebilir.

### 2. PPAL — Plug and Play Aktif Öğrenme Nesne Algılama İçin (2022 / CVPR 2024)
- Yazarlar: Chenhongyi Yang, Lichao Huang, Elliot J. Crowley; arXiv ön baskısı 2022, CVPR 2024
- Bağlantı: https://arxiv.org/abs/2211.11612
- Ne yapıyor: İki aşamalı: önce zorluğa göre düzeltülmüş belirsizlikle aday kare havuzu oluşturur, sonra sınıfa bağlı kutu benzerliğiyle bu havuzdan çeşitli kareleri seçer. Algılayıcı mimariye ve eğitim boru hattına dokunmaz.
- Başarı: makalede açık sayı yok.
- Yöntemler: Belirsizlik (zorluk katsayısıyla yeniden ağırlandırılmış), çeşitlilik (sınıfa bağlı eşleştirme benzerliği + k-means++), tak-ve-çalışır.
- Bize yararı: YOLO'na hiç değişiklik gerekmez; deneyimizdeki belirsizlik (B) sonucuna çeşitlilik eklemek için doğrudan kullanılabilir.

### 3. CALD — Tutarlılığa Dayalı Aktif Öğrenme Nesne Algılama İçin (2021 / CVPR-2022 Workshop)
- Yazarlar: Weiping Yu, Sijie Zhu, Taojiannan Yang, Chen Chen; arXiv ön baskısı 2021, CVPR-2022 Workshop
- Bağlantı: https://arxiv.org/abs/2103.10374
- Ne yapıyor: Kareyi değiştirip (ör. yatay ayna) yeniden tahmin eder; orijinal ve değişmiş tahminler tutarsız çıkarsa o kare bilgilidir ve seçilir. Kutu regresyonu ve sınıflandırmayı tek puanla birleştirir, en bilgilendiği yerel bölgeye odaklanır.
- Başarı: Faster R-CNN tabanlı; PASCAL VOC 2007, PASCAL VOC 2012 ve MS COCO'da rastgele seçime göre sırasıyla +2,9 / +2,8 / +0,8 mAP (makale özeti).
- Yöntemler: Tutarlılık (artırılmış görüntü karşılaştırması), tek model–tek çıkarım, lokal odaklı puan, sınıf dengesi için mutual information.
- Bize yararı: Eğitim boru hattına dokunmadan sadece bir kez daha çıkış gerekir; 100 karelik küçük bütçeye uygun, YOLO ile kolay denenebilir.

### 4. Box-Level Active Detection / ComPAS (2023 / CVPR 2023 highlight)
- Yazarlar: Mengyao Lyu, Jundong Zhou, Hui Chen, Yijie Huang, Dongdong Yu, Yaqian Li, Yandong Guo, Yuchen Guo, Liuyu Xiang, Guiguang Ding; CVPR 2023 (highlight)
- Bağlantı: https://arxiv.org/abs/2303.13089
- Ne yapıyor: Bütçeyi kare değil kutu sayısıyla ölçer; kullanıcı yalnızca bilgilendirici kutuları düzeltir, iyi öğrenilmiş kutulara model pseudo etiket atar. Komite puanıyla seçimin yapıldığı bir iş akışı önerir.
- Başarı: PASCAL VOC07+12'de tam denetimli performansın %100'üne sadece %19 kutu etiketiyle ulaşıldı; COCO'da ikinci en iyi yönteme göre en fazla +4,3 mAP iyileştirme; %85 etiket indirimiyle COCO denetimli performansının %90'ının üstüne çıkıldı (makale özeti).
- Yöntemler: Kutu bazlı bütçe, ComPAS (ikilemli pseudo-etiket stratejisi), input-end komite, pseudo-etiketleme.
- Bize yararı: Kalabalık karelerde sadece şüpheli kutulara odaklanarak etiketleme süresini kısaltır; bütçeyi korur.

### 5. Not All Labels Are Equal (2021 / arXiv)
- Yazarlar: Ismail Elezi, Zhiding Yu, Anima Anandkumar, Laura Leal-Taixe, Jose M. Alvarez; arXiv ön baskısı 2021 (arXiv sayfasında hakemli yayın yeri yok)
- Bağlantı: https://arxiv.org/abs/2106.11921
- Ne yapıyor: Belirsizliği ve dedektörün bütün sınıflardaki dayanıklılığını birleştirir; otomatik etiketlemeyle dağıtım sapmasını engeller ve performansı artırır.
- Başarı: PASCAL VOC07+12 ve MS COCO'da en fazla %7,7 mAP iyileştirme veya en fazla %82 etiket maliyeti indirimi (makale özeti).
- Yöntemler: Belirsizlik + dayanıklılık, otomatik etiketleme (pseudo label), sınıf dengesi.
- Bize yararı: Belirsiz kare insana, kesin kare modele fikri 100 karelik pilotta denenebilir; pseudo-etiket kalitesi düşük modelde düşük olabilir.

### 6. FOCAL — Maliyet Bilgilendirici Video Veri Seti Aktif Öğrenme (2023 / IEEE Big Data)
- Yazarlar: Kiran Kokilepersaud, Yash-Yee Logan, Ryan Benkert, Chen Zhou, Mohit Prabhushankar, Ghassan AlRegib, Enrique Corona, Kunjan Singh, Mostafa Parchami; IEEE International Conference on Big Data (ana konferans makarası), 2023
- Bağlantı: https://arxiv.org/abs/2311.10591
- Ne yapıyor: Video aktif öğrenmede "etiketleme maliyeti"ni (etiketleme ve kalite güvence süresi) doğrudan ölçen FOCAL veri setini tanıtır. Ardışık video yapısından yararlanan conformity tabanlı algoritmalar önerir; performans-maliyet dengesi için sıra seçme çerçevesi sunar.
- Başarı: 126 video dizisi, 69 farklı şehir sahnesi (farklı havaışığı, aydınlatma, mevsim). Hesaplama yükü (FLOPS) en az %77,67 azaltıldı. En iyi conformity tabanlı aktive öğrenme yöntemi, en iyi geleneksel yönteme göre 113 saat daha ucuz (makale özeti).
- Yöntemler: Conformal aktive öğrenme, ardışık video yapısı (sekans yapısı), sıra seçme, gerçek etiketleme-maliyet etiketleri.
- Bize yararı: Video etiketleme maliyeti bu makalenin merkezi konusu — projenin düşük bütçe senaryosu için doğrudan ilgili. Ardışık kare/sekans seçimi için uygulanabilir.

### 7. Core-Set — Aktif Öğrenme Çerçeve Yaklaşımı (2018 / ICLR 2018, arXiv 2017)
- Yazarlar: Ozan Sener, Silvio Savarese; ICLR 2018, arXiv ön baskısı 2017
- Bağlantı: https://arxiv.org/abs/1708.00489
- Ne yapıyor: Etiketli karelerin çevresine "örtme topları" çizip bütün veriyi örtmeyi hedefler; en uzakta kalan kareleri seçerek çeşitlilik sağlar.
- Başarı: makalede açık sayı yok.
- Yöntemler: k-merkez (min-max) açgözlü seçim; 2-OPT garanti; MIP ile aykırı nokta toleransı (opsiyonel).
- Bize yararı: Video kareleri birbirine çok benzer; Core-Set aynı sahneden tekrar seçmek yerine farklı sahneleri seçer. Kodda `k_merkez_sec` olarak var.

### 8. Lokalizasyon-Bilgilendirici Aktif Öğrenme Nesne Algılama İçin (2018 / arXiv)
- Yazarlar: Chieh-Chi Kao, Teng-Yok Lee, Pradeep Sen, Ming-Yu Liu; arXiv ön baskısı 2018
- Bağlantı: https://arxiv.org/abs/1801.05124
- Ne yapıyor: İki metrik önerir: "lokalizasyon sıklığı" (teklif edilen bölge ile tahmin overlap oranı) ve "lokalizasyon istikrarı" (gürültülü girdide kutu konumunun değişimi). Bunları sınıflandırma-dayanak aktif öğrenme algoritmasına ekler.
- Başarı: PASCAL 2007 ve 2012'de etiketli veri miktarını %25'e kadar azaltabiliyor; lokalizasyon-istikrar metodu sınıflandırmaya dayalı taban hattına göre %96,5 / %81,9 ortalama göreli iyileştirme yapıyor (makale özeti).
- Yöntemler: Lokalizasyon sıklığı ve istikrar metrikleri, gürültü testi.
- Bize yararı: Küçük bütçede en çok değer veren kareleri bulmaya yardımcı; kutu konumu kararlılığı YOLO çıkışından hesaplanabilir.

### 9. COWAL — Korelasyon-Bilgilendirici Aktif Öğrenme Video Parçalama İçin (2023 / WACV 2024)
- Yazarlar: Fei Wu, Pablo Marquez-Neila, Mingyi Zheng, Hedyeh Rafii-Tari, Raphael Sznitman; arXiv ön baskısı 2023, WACV 2024
- Bağlantı: https://arxiv.org/abs/2311.08811
- Ne yapıyor: Kareleri karşıtlıkla öğrenilmiş gizli uzaya (latent space) projekte eder; sonra videonun yerel kümelerinden (ardışık karelerin kümelerinden) temsilci kareler seçer. Model belirsizliği ve video dizilerinin zaman yapısı birlikte dikkate alınır.
- Başarı: makalede açık sayı yok.
- Yöntemler: Karşıtlıkla öğrenme, gizli vektör (embedding), ardışık karelerin yerel kümeleme, belirsizlik + temsilcilik (diversity).
- Bize yararı: Ardışık kare benzerliğinden yararlanarak temsilci kare seçimi — zamansal tutarlılık ve temsilcilik için doğrudan ilham kaynağı.

### 10. Active Teacher — Yarı-Denetimli Nesne Algılama İçin (2023 / arXiv)
- Yazarlar: Peng Mi, Jianghang Lin, Yiyi Zhou, Yunhang Shen, Gen Luo, Xiaoshuai Sun, Liujuan Cao, Rongrong Fu, Qiang Xu, Rongrong Ji; arXiv ön baskısı 2023
- Bağlantı: https://arxiv.org/abs/2303.08348
- Ne yapıyor: Teacher-student çerçevesini yinelemeli hale getirir; etiket seti kısmen başlar, zorluk/bilgi/çeşitlilik faktörlerine göre büyür; sözde etiket kalitesini artırır.
- Başarı: MS-COCO'da Faster-RCNN, %100 denetimli performansa %40 etiketli örnekle ulaşıyor (makale özeti).
- Yöntemler: Yinelemeli teacher-student; etiketsiz örnekleri zorluk/bilgi/çeşitlilik ile puanlama ve etiket setine ekleme.
- Bize yararı: "Az etiketle başla, sonra akıllıca büyüt" fikri; projenin kuyruk ve sözde etiket akışına model olur.

### 11. Aktif Öğrenme Video Takip İçin (2019 / ICML 2019)
- Yazarlar: Sima Behpour; ICML 2019 (s. 563-572), arXiv ön baskısı 2019
- Bağlantı: https://arxiv.org/abs/1912.12557
- Ne yapıyor: Videodaki nesne takibi gibi karmaşık tahmin problemleri için aktif öğrenme. İleri-geri takip edilen tespitleri bir çizge (graf) içinde bağlar; eşleştirme üzerinden adversarial bir yaklaşım önerir, bu sayede hesaplama maliyeti düşük tutulur.
- Başarı: makalede açık sayı yok.
- Yöntemler: Yapılandırılmış tahmin, çizge/takip bağlantısı, adversarial aktive öğrenme, eşleştirme.
- Bize yararı: Ardışık karelerdeki takip ilişkisini aktif kare seçimine katkı sağlayabilir; etiketleri ardışık kareler arasında yayma fikrine ilişkin.

### 12. ProbCover — Kapsama Açısından Aktif Öğrenme (2022 / NeurIPS 2022)
- Yazarlar: Ofer Yehuda, Avihu Dekel, Guy Hacohen, Daphna Weinshall; NeurIPS 2022, arXiv ön baskısı 2022
- Bağlantı: https://arxiv.org/abs/2205.11320
- Ne yapıyor: Her kare çevresine sabit yarıçaplı bir top çizer; en çok "örtülmemiş" komşuyu kapsayan kareyi seçerek az bütçede kapsamayı en büyük yapar.
- Başarı: makalede açık sayı yok.
- Yöntemler: Olasılık kapsamı (probability coverage) enbüyütme; yalnızca vektörler arası uzaklık ister.
- Bize yararı: Düşük bütçe için TypiClust'tan sonra gelen, ondan iyi raporlanan yöntem; yalnızca hazır vektörlerle çalışır, GPU maliyeti yok denecek kadar az.

### 13. BADGE — Çeşitli Belirsiz Gradyan Alt Sınırlarıyla Toplu Aktif Öğrenme (2020 / ICLR 2020, arXiv 2019)
- Yazarlar: Jordan T. Ash, Chicheng Zhang, Akshay Krishnamurthy, John Langford, Alekh Agarwal; ICLR 2020, arXiv ön baskısı 2019
- Bağlantı: https://arxiv.org/abs/1906.03671
- Ne yapıyor: Hem belirsiz hem birbirinden farklı kareleri, k-means++ başlangıç kuralıyla tek adımda seçer; gradyan uzayında "büyük ve çeşitli" vektörleri alır.
- Başarı: makalede açık sayı yok.
- Yöntemler: Gradyan embedding + k-means++ seeding; belirsizlik ve çeşitliliği tek adımda dengeleme.
- Bize yararı: Koddaki `akilli_sec` bunun bir çeşidi; gradyan vektörü yerine DINOv2/CLIP vektörüyle YOLO'ya uyarlanabilir, YOLO'ya dokunmadan uygulanabilir.

### 14. Düşük Bütçeli Aktif Öğrenme İçin Basit Bir Taban Hattu (2021 / arXiv)
- Yazarlar: Kossar Pourahmadi, Parsa Nooralinejad, Hamed Pirsiavash; arXiv ön baskısı 2021 (hakemli yayın yeri sayfada yok)
- Bağlantı: https://arxiv.org/abs/2110.12033
- Ne yapıyor: Kendi kendine öğrenmiş (self-supervised) vektörler üzerinde k-means yapıp küme merkezine en yakın kareleri seçmek, düşük bütçede karmaşık yöntemleri yakalar.
- Başarı: ImageNet'in %0,2'si etiketlenebilen düşük bütçe; bu ayarda k-means seçimi son teknoloji aktif öğrenme yöntemlerini geçebiliyor (makale özeti).
- Yöntemler: Tek seferlik self-supervised özellik çıkarımı + k-means; küme merkezine en yakın örnek seçimi.
- Bize yararı: Neredeyse sıfır maliyetli karşılaştırma tabanı olarak çok uygun; kodda `kume_sec(..., temsilci="merkez")` + DINOv2 vektörü (`kare_vektor.py`) bu yöntemin aynısıdır.

## ELENENLER

- Learning Loss (1905.03677): ek kayıp modülünü 100 kareyle güvenle eğitmek zor; YOLO eğitim boru hattına müdahale ister.
- Probabilistik Modelleme (2103.16130): özel çıkış katmanı gerekir, YOLO'ya doğrudan taşınamaz.
- MI-AOD (2104.02324): iki karşıt sınıflandırıcılı özel mimari; YOLO taşıması zor.
- Brust et al. (1809.09875): özetde net sayı yok; YOLO uyumu kanıtlanmadı.
- Sıfır Maliyetli Aktif Öğrenme (2212.04211): yalnız kare puan sıralaması önerir, projeye yönelik net sonuç yok.
- Making Your First Choice / İlk Seçim (2210.02442): ilk 100 kare için yazıldı; bizde 100 zaten etiketli.
- Foundation Model Kümeleme (2402.02561): tıbbi görüntü (pnömtoraks) deneyleri, projemizden uzak.
- Genelleştirilmiş Kapsam / MaxHerding (2407.12212): ProbCover'ın iyileştirilmiş hali, net sayı yok.
- TCM (2403.03728): iki aşamalı sezgisel strateji; TypiClust + ProbCover daha basit.
- Aktif Öğrenme: Bir Gerçek Kontrolü (2403.14800): uyarı makalesi, doğrudan uygulanabilir yöntem önermez.
- SSL-AL Bariyeri / 3D (2501.15449): LiDAR tabanlı 3D nesne tespiti, 2D kare projesine uygun değil.
- Uzaktan Algılama SSOD (2402.18958): uydu/hava görüntüsü farklığı; sadece %1 iyileşme raporu.
- Ölçeklenebilir Aktif Öğrenme Nesne Algılama (2004.04699): endüstriyel araç videosu, büyük bütçeye yönelik.
- Zamansal Tutarlılık (1908.11757): video için uygun ama özetde net sayı yok; COWAL ve takip makalesi öncelikli.
- OmViD (2508.13983) ve StepAL (2507.22059): video aksiyon/cerrahi odaklı; kare düzeyi nesne tespitine az hizmet.
- Video Aksiyon Yarı-Denetimli Aktif Öğrenme (2312.07169): aksiyon tespiti odaklı, nesne tespitindenaz.
- Influence Functions (1703.04730), TracIn (2002.08484), D-RISE (2006.03204): XAI/arayüz açıklaması, kare seçimi değil (ikincil).
- HiCAL (DOI 10.1109/TGRS.2025.3576980): açık erişim yok, özet okunamadı, içerik doğrulanamadı.

DURUM: BİTTİ
