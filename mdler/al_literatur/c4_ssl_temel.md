# C4 — Yarı-denetimli + AL, temel modeller (foundation models) ve tutarlılık/komite/damıtma tabanlı seçim

Tarih: 2026-11-09. Kapsam: (a) yarı-denetimli öğrenme (SSL) + AL birleşimleri, (b) temel model / önceden eğitilmiş
öznitelik kullanan AL, (c) model anlaşmazlığı, test-zamanı artırma (TTA) tutarlılığı, bilgi damıtma ile seçim.

**Doğrulama notu:** Aşağıdaki her bağlantı bu çalışma sırasında açıldı ve başlık kontrol edildi (aksi belirtilmişse yazıldı).
Sayılar yalnızca özet (abstract) veya belirtilen tablodan alınmıştır. Göremediğim sayılar için "sayı doğrulanamadı" yazdım.
CVF (openaccess.thecvf.com) ve MDPI sayfaları bu ortamda 403 verdi; bu durumda arXiv / resmi kayıt sayfası kullanıldı.

**"70 → 80–90 mAP, yalnız +100 resimle" tahmini hakkında genel uyarı:** İncelenen hiçbir makale bu soruyu doğrudan test
etmiyor. Makalelerde bir AL turunda rastgeleye karşı raporlanan kazançlar tipik olarak **+0,6 ile +2,5 mAP puanı**
aralığında (CALD özet, ComPAS Tablo 4–5, Generative Verification Tablo 2–3, Active Teacher Tablo 1). Bu yüzden her
yöntem için tahmin "belirsiz"dir; tek bir 100 resimlik seçim adımıyla +10–20 puanlık sıçramayı destekleyen kanıt
**bulunamadı**. Asıl büyük kaldıraç seçim değil, **etiketsiz karelerin eğitimde kullanılmasıdır** (SSL) — bkz. Bölüm 4.

---

## 1. Yarı-denetimli + AL (SSL+AL)

### 1.1 Active Teacher
| Alan | Değer |
|---|---|
| Makale | Active Teacher for Semi-Supervised Object Detection — Mi et al., CVPR 2022 |
| Bağlantı | https://arxiv.org/abs/2303.08348 (CVF: https://openaccess.thecvf.com/content/CVPR2022/html/Mi_Active_Teacher_for_Semi-Supervised_Object_Detection_CVPR_2022_paper.html — arama sonucunda görüldü, doğrudan açılış 403) |
| Kod | https://github.com/HunterJ-Lin/ActiveTeacher |
| Aile | yarı-denetimli+AL (hibrit puan) |
| Ne yapar | Öğretmen-öğrenci (Unbiased Teacher tarzı) yarı-denetimli eğitimi tekrarlı hâle getirir; her turda öğretmenin tahminlerinden üç puan (zorluk = kutu sınıf entropisi ortalaması, bilgi = en yüksek güvenlerin toplamı, çeşitlilik = görüntüdeki farklı sınıf sayısı) normalize edilip L1 ile toplanır ve en yüksekler etiketlenir. |
| Görev ve veri | Tespit; MS-COCO |
| Model | Faster R-CNN |
| Rapor edilen sonuç | COCO %5 etiket: Active Teacher 30.07 vs Unbiased Teacher 28.27; %10: 32.58 vs 31.50; %20: 35.49 vs 34.88 (mAP50:95, Tablo 1). Özet: %40 etiketle tam denetimli performansa ulaşır. |
| Rastgeleye kazanç | Tablo 1'deki karşılaştırma rastgele seçimli Unbiased Teacher'a göre: +1.80 / +1.08 / +0.61. (Tablo 4'teki "Baseline" satırı 27.84/31.39/34.26 olup açıkça "random" diye adlandırılmamıştır.) |
| Düşük bütçe | Orta. Puanlar öğretmen tahminlerine dayanır; 100 resimle eğitilmiş zayıf öğretmende soğuk başlangıç riski var. Yarısı rastgele, yarısı aktif başlatılır. |
| YOLO'ya uyarlama | Puanlama kısmı kolay (yalnız tahmin kutuları + sınıf olasılıkları gerekir). SSL kısmı orta-zor: Ultralytics'te hazır öğretmen-öğrenci (EMA + sahte etiket) döngüsü yok. |
| Hesap maliyeti | Havuz üzerinde tek ileri geçiş (öğretmen). SSL eğitimi normal eğitimin birkaç katı. |

Not: Tablo 1'de **SSL'in kendi etkisi** (denetimli 18.47 → Unbiased Teacher 28.27, %5 COCO) seçim kazancından (+1.8) çok daha büyük. Bu, bizim için en önemli bulgu.
70→80–90 (+100 resim): **belirsiz**; seçim kazancı tek başına ~+1–2 puan düzeyinde raporlanmış.

### 1.2 ComPAS (Box-Level Active Detection)
| Alan | Değer |
|---|---|
| Makale | Box-Level Active Detection — Lyu et al., CVPR 2023 (highlight) |
| Bağlantı | https://arxiv.org/abs/2303.13089 |
| Kod | https://github.com/lyumengyao/blad |
| Aile | yarı-denetimli+AL / komite (girdi-tarafı artırma komitesi = TTA tutarlılığı) |
| Ne yapar | Resmin artırılmış görünümlerinden bir "komite" kurar; her kutu için sınıflandırma ve konum anlaşmazlığının çarpımıyla puanlar, en tartışmalı **kutuları** insana sorar; emin olunan kutular EMA "başkan" modelinden sahte etiket olarak alınır. |
| Görev ve veri | Tespit; VOC0712, COCO |
| Model | Faster R-CNN R50 (mmdetection) |
| Rapor edilen sonuç | Özet: VOC0712'de kutuların %19'u ile tam denetimli performansın %100'ü; COCO'da ikinci en iyiye göre +4.3 mAP'e kadar. İlk AL turu: VOC rastgele 71.10 vs sComPAS 73.57 (Tablo 4); COCO rastgele 24.13 vs 26.25 (Tablo 5). |
| Rastgeleye kazanç | İlk turda ≈ +2.5 (VOC, Tablo 4), ≈ +2.1 (COCO, Tablo 5) |
| Düşük bütçe | Kutu düzeyinde bütçe (3K başlangıç kutusu + 1K/tur, VOC); resim sayısına doğrudan çevrilemez. Kısmi etiketli resim gerektirir. |
| YOLO'ya uyarlama | Zor: kısmi (kutu düzeyi) etiketli resimlerle eğitim ve sahte etiket birleştirme Ultralytics kayıp fonksiyonunda yok. TTA komite puanı ise kolay (Ultralytics `augment=True`). |
| Hesap maliyeti | Havuz için birkaç artırılmış ileri geçiş + EMA model. |

70→80–90: **belirsiz**. Ancak "kolay kutuları sahte etiketle, zorları insana sor" fikri video kareleri için çok uygun.

### 1.3 ALWOD
| Alan | Değer |
|---|---|
| Makale | ALWOD: Active Learning for Weakly-Supervised Object Detection — Wang et al., ICCV 2023 |
| Bağlantı | https://arxiv.org/abs/2309.07914 |
| Kod | https://github.com/seqam-lab/ALWOD |
| Aile | yarı/zayıf-denetimli+AL / komite (öğretmen-öğrenci anlaşmazlığı) |
| Ne yapar | Çok az tam etiketli + çok sayıda yalnız etiket-adı (tag) olan resimle başlar, yardımcı resim üretici ile ısındırır; öğretmen (EMA) tahminleri sahte doğru kabul edilip öğrencinin sınıf başına AP'si hesaplanır (1 − AP = anlaşmazlık), öğretmen entropisiyle çarpılır. Etiketçi model kutularını seçip düzeltir. |
| Görev ve veri | Tespit; VOC2007, COCO2014, RealPizza10 |
| Model | Faster R-CNN / Sparse DETR (VGG16, R50, Swin-T) |
| Rapor edilen sonuç | VOC07 AP50 69.1 (R50, Faster R-CNN), COCO AP50 39.8 (Tablo 1). Bütçe: 5 tur × 50 resim (VOC, ≈%5 etiket). |
| Rastgeleye kazanç | Tabloda rastgele satırı yok; yalnız Şekil 6'da — **sayı doğrulanamadı** |
| Düşük bütçe | **İyi** — tasarım tam bizim rejime yakın (50 resim/tur, 50 başlangıç). |
| YOLO'ya uyarlama | Puan kısmı orta (EMA öğretmen + resim başına AP hesabı, YOLO tahminleriyle yapılabilir). Zayıf-denetimli eğitim kısmı zor. |
| Hesap maliyeti | İki model (öğrenci + EMA öğretmen) ileri geçişi + resim başına AP. |

70→80–90: **belirsiz**. Bütçe ölçeği en yakın makale; ancak seçim etkisi ile zayıf-denetim etkisi ayrıştırılmış sayı olarak verilmemiş.

### 1.4 Not All Labels Are Equal (Elezi)
| Alan | Değer |
|---|---|
| Makale | Not All Labels Are Equal: Rationalizing the Labeling Costs for Training Object Detection — Elezi et al., CVPR 2022 |
| Bağlantı | https://arxiv.org/abs/2106.11921 (CVPR kaydı: https://research.nvidia.com/labs/dvl/publication/elezi22cvpr — arama sonucunda görüldü) |
| Kod | arXiv: "kabulden sonra yayınlanacak"; resmi depo **doğrulanamadı** |
| Aile | yarı-denetimli+AL (otomatik etiketleme) / tutarlılık |
| Ne yapar | Belirsizlik + sağlamlık (artırmaya karşı tutarlılık) puanıyla seçer; seçilmeyen resimlerde güvenilir tahminleri otomatik etiket olarak eğitime katar (dağılım kaymasını azaltmak için). |
| Görev ve veri | Tespit; VOC07+12, MS-COCO |
| Model | sayı doğrulanamadı (özette belirtilmemiş) |
| Rapor edilen sonuç | Özet: AL taban yöntemlerine göre **+7.7 mAP'e kadar** iyileşme veya **%82'ye kadar** etiket maliyeti azalması. |
| Rastgeleye kazanç | Özetteki karşılaştırma "AL taban yöntemleri"ne göre; rastgeleye özel sayı doğrulanamadı |
| Düşük bütçe | Orta; otomatik etiketin işe yaraması için modelin belli bir doğrulukta olması gerekir. |
| YOLO'ya uyarlama | Orta: sahte etiketleri ayrı bir etiket klasörü olarak YOLO eğitimine eklemek mümkün (mimari değişikliği gerekmez). |
| Hesap maliyeti | Artırılmış ileri geçişler + otomatik etiketli ek eğitim verisi. |

70→80–90: **belirsiz** ("+7.7'ye kadar" en iyi durum ve büyük bütçe için).

### 1.5 MUS-CDB
| Alan | Değer |
|---|---|
| Makale | MUS-CDB: Mixed Uncertainty Sampling with Class Distribution Balancing for Active Annotation in Aerial Object Detection — Liang et al., IEEE TGRS 2023 |
| Bağlantı | https://arxiv.org/abs/2212.02804 |
| Kod | https://github.com/ZJW700/MUS-CDB |
| Aile | hibrit (belirsizlik + sınıf dengesi) + yarı-denetimli kayıp |
| Ne yapar | Nesne ve resim düzeyindeki belirsizliği karıştırarak **nesne** düzeyinde sorgular, azınlık sınıflarını öne çıkarır; etiketsiz resim bölgelerini kullanan bir eğitim kaybı ekler. |
| Görev ve veri | Döndürülmüş kutulu hava görüntüsü tespiti; DOTA-v1.0, DOTA-v2.0 |
| Model | ReDet, KLD, SASM |
| Rapor edilen sonuç | Özet: diğer AL yöntemlerine benzer mAP ile **etiket maliyetinde ~%75 tasarruf**. |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | Orta; çok sayıda küçük nesne olan büyük sahneler için tasarlanmış. |
| YOLO'ya uyarlama | Orta: sınıf dengeleme puanı kolay; nesne düzeyi kısmi etiketleme ve etiketsiz bölge kaybı zor. |
| Hesap maliyeti | Tek ileri geçiş + nesne puanları. |

70→80–90: **belirsiz**. Sınıf dengesi fikri, nadir sınıflı veri setlerinde değerli.

### 1.6 SSOD-AT (Active Teaching, uzaktan algılama)
| Alan | Değer |
|---|---|
| Makale | Boosting Semi-Supervised Object Detection in Remote Sensing Images With Active Teaching — Zhang et al., IEEE GRSL 2024 |
| Bağlantı | https://arxiv.org/abs/2402.18958 |
| Kod | yok (sayfada resmi depo görülmedi) |
| Aile | yarı-denetimli+AL (hibrit: belirsizlik + prototip çeşitliliği) |
| Ne yapar | Öğretmen-öğrenci ağında RoI karşılaştırma modülü hem sahte etiket üretir hem resim belirsizliğini puanlar; sınıf prototipi ölçütü seçilen resimler arasındaki tekrarı azaltır. |
| Görev ve veri | Tespit; DOTA, DIOR |
| Model | sayfada belirtilmemiş (öğretmen-öğrenci) |
| Rapor edilen sonuç | Özet: AL sürecinin çoğu durumunda en iyi önceki yönteme göre **~%1** iyileşme. |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | belirsiz |
| YOLO'ya uyarlama | Orta-zor (SSL döngüsü gerekir); prototip tabanlı tekrar azaltma kısmı kolay. |
| Hesap maliyeti | Öğretmen + öğrenci ileri geçişi. |

70→80–90: **belirsiz**. Prototip tabanlı tekrar azaltma, ardışık video kareleri için ilgili.

### 1.7 Semi-Supervised Active Learning for Object Detection (kararlılık tabanlı)
| Alan | Değer |
|---|---|
| Makale | Semi-Supervised Active Learning for Object Detection — Chen, Yang, Hua; Electronics (MDPI) 12(2):375, 2023 |
| Bağlantı | https://www.mdpi.com/2079-9292/12/2/375 — **açılamadı (403)**; başlık ve içerik yalnız arama özetlerinden (Bohrium kaydı, MDPI hakem raporu) doğrulandı. arXiv kaydı bulunamadı. |
| Kod | doğrulanamadı |
| Aile | yarı-denetimli+AL (kararlılık / tutarlılık) |
| Ne yapar | Etiketsiz resimleri sınıflandırma ve konum kararlılığına göre puanlar; kararsız örnekleri insana, kararlı örnekleri sahte etikete gönderir (kararlılık birleştirme puanı SAS + dinamik eşik DAT). |
| Görev ve veri | Tespit; PASCAL VOC |
| Model | Faster R-CNN + FPN, ResNet-50 |
| Rapor edilen sonuç | sayı doğrulanamadı |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | belirsiz |
| YOLO'ya uyarlama | Orta: kararlılık TTA ile hesaplanabilir; sahte etiketleri etiket dosyası olarak eklemek mümkün. |
| Hesap maliyeti | Artırılmış ileri geçişler. |

70→80–90: **belirsiz**. Kanıt zayıf (dergi düzeyi, sayılar görülemedi).

### 1.8 MI-AOD
| Alan | Değer |
|---|---|
| Makale | Multiple Instance Active Learning for Object Detection — Yuan et al., CVPR 2021 (arXiv sayfasında venue yok; GitHub README "CVPR 2021" diyor) |
| Bağlantı | https://arxiv.org/abs/2104.02324 |
| Kod | https://github.com/yuantn/MI-AOD |
| Aile | komite (iki sınıflandırıcı anlaşmazlığı) + etiketsiz veriyi kullanan eğitim |
| Ne yapar | İki örnek sınıflandırıcıyı etiketli veride eğitir; etiketsiz resimlerde aralarındaki anlaşmazlığı maksimize/minimize ederek örnek belirsizliğini öğrenir; resmi "örnek torbası" olarak ele alıp belirsizliği yeniden ağırlıklar. |
| Görev ve veri | Tespit; VOC07+12, COCO |
| Model | RetinaNet (SSD yapılandırması da var) |
| Rapor edilen sonuç | Özette sayı yok — **sayı doğrulanamadı** |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | Orta (VOC'ta ilk set ≈%5 resim). |
| YOLO'ya uyarlama | Zor: ikinci sınıflandırma başlığı ve özel eğitim döngüsü gerekir. |
| Hesap maliyeti | Ek başlık + çok aşamalı eğitim. |

70→80–90: **belirsiz**.

### 1.9 Consistent-Teacher (yalnız arka plan)
Consistent-Teacher (CVPR 2023) yarı-denetimli tespit yöntemidir; **aktif seçim içerdiği doğrulanamadı**. "Consistent-Teacher + AL" adıyla yayımlanmış bir makale bulamadım. Active Teacher'daki gibi bir SSL çatısı olarak kullanılabilir; bu bir öneri, kanıt değil.

---

## 2. Temel model / önceden eğitilmiş öznitelik kullanan AL

### 2.1 Revisiting AL in the Era of Vision Foundation Models (DropQuery)
| Alan | Değer |
|---|---|
| Makale | Revisiting Active Learning in the Era of Vision Foundation Models — Gupte et al., TMLR 2024 |
| Bağlantı | https://arxiv.org/abs/2401.14555 |
| Kod | https://github.com/sanketx/AL-foundation-models |
| Aile | temel-model (DINOv2, OpenCLIP öznitelikleri) / hibrit |
| Ne yapar | Donmuş temel model öznitelikleriyle: başlangıç havuzunu küme merkezlerinden seçer, dropout belirsizliğiyle aday kümesi kurar, sonra kümeleyerek çeşitli alt küme seçer (DropQuery). |
| Görev ve veri | **Sınıflandırma** (CIFAR100, ImageNet-100, Food101, DomainNet, biyomedikal); tespit yok |
| Model | Donmuş DINOv2/OpenCLIP + doğrusal sınıflandırıcı |
| Rapor edilen sonuç | CIFAR100 t=1: rastgele 48.1 vs DQc 72.6; ImageNet-100 t=2: 76.5 vs 89.4 (Tablo 3). Küme-merkezi başlatmanın avantajı t=1'de büyük, t=8–16'da sıfıra yakın (Tablo 1). |
| Rastgeleye kazanç | Sınıflandırma doğruluğunda büyük (ör. +24.5 CIFAR100 t=1) — mAP değil |
| Düşük bütçe | **Çok iyi** — soğuk başlangıcı temel model öznitelikleri çözer. |
| YOLO'ya uyarlama | Kolay (seçim YOLO'dan bağımsız; DINOv2 öznitelikleriyle kümeleme). Ancak tespite aktarımı kanıtlanmamış. |
| Hesap maliyeti | Havuzda bir kez DINOv2/CLIP özniteliği çıkarma. |

70→80–90: **belirsiz** (tespit için test edilmemiş). Önemli ders: temel model tabanlı başlangıç avantajı etiket arttıkça kayboluyor.

### 2.2 OFDS — Single-Pass Object-Focused Data Selection
| Alan | Değer |
|---|---|
| Makale | Single-Pass Object-Focused Data Selection — Popp et al., arXiv 2024 (v2 2025) |
| Bağlantı | https://arxiv.org/abs/2412.10032 |
| Kod | sayfada resmi depo yok |
| Aile | temel-model (Grounding DINO + SAM 2) / çeşitlilik |
| Ne yapar | Grounding DINO sınıf adlarıyla nesneleri bulur, SAM 2 nesne öznitelikleri çıkarır; her sınıf için nesne özniteliklerini kümeler ve her kümeden bir nesne içeren resmi seçer — eğitimsiz, tek geçişte. AL için başlangıç seti olarak da kullanılır. |
| Görev ve veri | Tespit + segmentasyon; PASCAL VOC (dengeli ve dengesiz), Cityscapes, LoveDA |
| Model | Seçilen veriyle Faster R-CNN (R18), Deformable DETR (ablasyon) |
| Rapor edilen sonuç | Metin: dengesiz VOC'ta rastgele ve tüm taban yöntemlerden iyi; **tam (dengeli) VOC'ta rastgele ile eşit**. Sayısal tablo değerleri görülemedi — **sayı doğrulanamadı**. |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | **Çok iyi** (model eğitmeden seçim; soğuk başlangıç yok). |
| YOLO'ya uyarlama | Kolay (seçim modelden bağımsız); sınıf adları açık-sözlük dedektörün tanıyacağı türden olmalı. |
| Hesap maliyeti | Havuzda bir kez Grounding DINO + SAM 2 (6 GB GPU'da yavaş ama mümkün olabilir; doğrulanmadı). |

70→80–90: **belirsiz**. "Dengeli veride rastgele ile eşit" bulgusu bizim gözlemimizi (rastgele güçlü) destekliyor.

### 2.3 AL Meets Foundation Models (Burges, ICCV 2025)
| Alan | Değer |
|---|---|
| Makale | Active Learning Meets Foundation Models: Fast Remote Sensing Data Annotation for Object Detection — Burges et al., ICCV 2025 |
| Bağlantı | https://iccv.thecvf.com/virtual/2025/poster/2468 ve https://mlanthology.org/iccv/2025/burges2025iccv-active (PDF 403 verdi; başlık arama/kayıt sayfalarından doğrulandı) |
| Kod | https://github.com/mburges-cvl/ICCV_AL4FM (arama sonucundan; açılarak doğrulanmadı) |
| Aile | temel-model (SAM) / hibrit |
| Ne yapar | SAM maskelerinden kutu üretip belirsizlik ve çeşitlilik örneklemesinde kullanır; soğuk başlangıçta zayıf dedektör kutularını SAM kutularıyla değiştirir (Dynamic Box Switching). |
| Görev ve veri | Uzaktan algılama tespiti; birkaç veri seti + kullanıcı çalışması |
| Model | sayı/ad doğrulanamadı |
| Rapor edilen sonuç | Özet: geleneksel AL örneklemesine göre etiket çabası azalır ve tespit iyileşir — **sayı doğrulanamadı** |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | İyi (özellikle soğuk başlangıç hedeflenmiş). |
| YOLO'ya uyarlama | Orta: SAM ön işlemi bağımsız; kutu değiştirme mantığı seçim kodunda yapılabilir. |
| Hesap maliyeti | Tüm havuzda SAM çalıştırma (ağır). |

70→80–90: **belirsiz**.

### 2.4 Foundation-Assisted AL for Object Detection Annotation
| Alan | Değer |
|---|---|
| Makale | Foundation-Assisted Active Learning for Object Detection Annotation — Zhang et al., arXiv 2026 (hakemli yayın yeri yok) |
| Bağlantı | https://arxiv.org/abs/2607.16671 |
| Kod | yok |
| Aile | temel-model (UPN+SAM2, DINOv2) / hibrit |
| Ne yapar | Referans konumlandırma kaynağı (UPN+SAM2) ile dedektör tahminlerini eşleştirip belirsizlik çıkarır; DINOv2 + SAM2 maskeleriyle nesne merkezli çeşitlilik örneklemesi; gürültülü dedektör kutularını referans kutularla değiştirir. |
| Görev ve veri | Uzaktan algılama tespiti; DIOR, HRSC2016, DOTAv2, FAIR1M |
| Model | özette belirtilmemiş |
| Rapor edilen sonuç | Özet: çoğu bütçede "üstün veya benzer", düşük bütçede daha iyi soğuk başlangıç — **sayı doğrulanamadı** |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | İyi (hedef). |
| YOLO'ya uyarlama | Orta. |
| Hesap maliyeti | SAM2 + DINOv2 + dedektör, ağır. |

70→80–90: **belirsiz** (yeni, hakemsiz).

### 2.5 USL — Unsupervised Selective Labeling
| Alan | Değer |
|---|---|
| Makale | Unsupervised Selective Labeling for More Effective Semi-Supervised Learning — Wang, Lian, Yu; ECCV 2022 |
| Bağlantı | https://arxiv.org/abs/2110.03006 |
| Kod | sayfada resmi depo bağlantısı görülmedi |
| Aile | temel-model (öz-denetimli öznitelik) + yarı-denetimli |
| Ne yapar | Etiketsiz verinin öz-denetimli öznitelik uzayında temsilî ve çeşitli küme prototiplerini tek seferde seçer; sonra FixMatch gibi SSL ile eğitir. |
| Görev ve veri | Sınıflandırma; CIFAR-10, ImageNet-1K |
| Model | FixMatch vb. |
| Rapor edilen sonuç | Özet: AL'e göre 8–25 kat etiket verimliliği; CIFAR-10 %0.08 etiketle FixMatch'e +%10, ImageNet %0.2 etiketle +%14 doğruluk. |
| Rastgeleye kazanç | Özetteki %10 / %14 FixMatch (rastgele etiketli) tabanına göre — doğruluk, mAP değil |
| Düşük bütçe | **Çok iyi** (tam olarak aşırı düşük bütçe için). |
| YOLO'ya uyarlama | Seçim kolay (DINOv2 öznitelikleriyle aynı fikir); tespite aktarım kanıtlanmamış. |
| Hesap maliyeti | Öznitelik çıkarma + kümeleme. |

70→80–90: **belirsiz**. Mesaj: "seçim + SSL" birlikte kullanıldığında kazanç büyüyor.

### 2.6 CSVAL — Cold start AL
| Alan | Değer |
|---|---|
| Makale | Making Your First Choice: To Address Cold Start Problem in Vision Active Learning — Chen et al., arXiv 2022 |
| Bağlantı | https://arxiv.org/abs/2210.02442 |
| Kod | https://github.com/c-liangyu/CSVAL |
| Aile | temel-model (kontrastif öz-denetimli öznitelik) / çeşitlilik |
| Ne yapar | Kontrastif öğrenme öznitelikleri + sahte küme etiketleriyle ilk sorguyu sınıf çeşitli ve aykırı değerlerden arındırılmış seçer. |
| Görev ve veri | Sınıflandırma; CIFAR-10-LT + 3 tıbbi veri seti |
| Model | sınıflandırıcı |
| Rapor edilen sonuç | Özette sayı yok — **sayı doğrulanamadı** |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | Hedef tam olarak ilk tur. |
| YOLO'ya uyarlama | Kolay (modelden bağımsız seçim). |
| Hesap maliyeti | Öz-denetimli ön eğitim veya hazır öznitelik. |

70→80–90: **belirsiz** (ilk turla ilgili; bizim ikinci-100 adımımıza doğrudan uymaz).

---

## 3. Anlaşmazlık / TTA tutarlılığı / damıtma tabanlı seçim

### 3.1 CALD — Consistency-based AL for Object Detection
| Alan | Değer |
|---|---|
| Makale | Consistency-based Active Learning for Object Detection — Yu et al., CVPR 2022 Workshop |
| Bağlantı | https://arxiv.org/abs/2103.10374 |
| Kod | https://github.com/we1pingyu/CALD |
| Aile | tutarlılık (artırma/TTA) |
| Ne yapar | Orijinal ve artırılmış resmin tahminlerini karşılaştırır; kutu ve sınıf tutarsızlığı yüksek resimleri seçer, sınıf dağılımı dengesini de gözetir. |
| Görev ve veri | Tespit; VOC07, VOC12, COCO |
| Model | Faster R-CNN (RetinaNet de denenmiş — sayfada değil, makalede; doğrulanmadı) |
| Rapor edilen sonuç | Özet: rastgeleye göre ortalama **+2.9 / +2.8 / +0.8 mAP** (VOC07 / VOC12 / COCO). |
| Rastgeleye kazanç | +2.9 (VOC07), +2.8 (VOC12), +0.8 (COCO) — özet |
| Düşük bütçe | Orta; tutarlılık zayıf modelde de ölçülebilir ama gürültülü. |
| YOLO'ya uyarlama | **Kolay**: Ultralytics TTA (çevirme + ölçek) ile ikinci tahmin alınır, IoU/sınıf tutarsızlığı hesaplanır; mimari değişikliği yok. |
| Hesap maliyeti | Havuz başına 2–3 ileri geçiş. |

70→80–90: **belirsiz**; raporlanan ortalama kazanç +3 puanın altında.

### 3.2 Localization-Aware AL (lokalizasyon kararlılığı)
| Alan | Değer |
|---|---|
| Makale | Localization-Aware Active Learning for Object Detection — Kao et al., arXiv 2018 (ACCV 2018 olduğu biliniyor ama sayfada yok — doğrulanmadı) |
| Bağlantı | https://arxiv.org/abs/1801.05124 |
| Kod | doğrulanamadı |
| Aile | tutarlılık (gürültü eklenmiş girdide kutu kararlılığı) |
| Ne yapar | Resme gürültü ekleyip kutuların ne kadar kaydığını (lokalizasyon kararlılığı) ve RPN-sınıflandırıcı kutu uyumunu (sıkılık) ölçer, sınıflandırma belirsizliğiyle birleştirir. |
| Görev ve veri | Tespit; PASCAL 2007, 2012 |
| Model | Faster R-CNN (özette ad yok; doğrulanmadı) |
| Rapor edilen sonuç | Özet: etiketli veri ihtiyacında %25'e kadar azalma; sınıflandırma-tabanlı tabana göre ortalama göreli iyileşme %96.5 (VOC07) ve %81.9 (VOC12). |
| Rastgeleye kazanç | Göreli ölçü; mAP puanı farkı **doğrulanamadı** |
| Düşük bütçe | Orta. |
| YOLO'ya uyarlama | Kolay (kararlılık kısmı; gürültülü kopyalarla tahmin). |
| Hesap maliyeti | Birkaç gürültülü ileri geçiş. |

70→80–90: **belirsiz**.

### 3.3 Classification Committee for Active Deep Object Detection
| Alan | Değer |
|---|---|
| Makale | Classification Committee for Active Deep Object Detection — Zhao et al., arXiv 2023 |
| Bağlantı | https://arxiv.org/abs/2308.08476 |
| Kod | resmi depo doğrulanamadı |
| Aile | komite |
| Ne yapar | Ana dedektörün yanında birden çok sınıflandırıcıdan oluşan komite kurar; komite anlaşmazlığıyla belirsiz nesneleri ve resimleri seçer. |
| Görev ve veri | Tespit; VOC, COCO |
| Model | özette belirtilmemiş |
| Rapor edilen sonuç | Özette sayı yok — **sayı doğrulanamadı** |
| Rastgeleye kazanç | sayı doğrulanamadı |
| Düşük bütçe | belirsiz |
| YOLO'ya uyarlama | Orta-zor (ek sınıflandırma başlıkları). |
| Hesap maliyeti | Ek başlıklar, tek gövde geçişi. |

70→80–90: **belirsiz**.

### 3.4 Generative Verification
| Alan | Değer |
|---|---|
| Makale | Generative Verification: Rethinking the Uncertainty Signal for Active Learning of Object Detection — Zhang & Gong, arXiv 2026 (hakemsiz) |
| Bağlantı | https://arxiv.org/abs/2609.20262 |
| Kod | yok |
| Aile | komite (dedektör vs bağımsız üretken doğrulayıcı) / damıtılmış dış model |
| Ne yapar | Her tespitin kırpıntısını ImageNet ile ön eğitilmiş CAFormer ile kodlar, koşullu difüzyon modeli sınıfı 10 kez yeniden üretir; dedektörle uyuşmazlık + güven birleşik puanı yüksek resimleri seçer. |
| Görev ve veri | Tespit; VOC07, VOC07+12, MS-COCO |
| Model | SSD300 (VGG-16) |
| Rapor edilen sonuç | VOC07 2k: rastgele 67.06 vs 67.93; 3k: 69.38 vs 70.00. COCO 5k: 29.17 vs 30.33; 6k: 30.27 vs 31.53 (mAP50, Tablo 2–3). |
| Rastgeleye kazanç | +0.87 / +0.62 (VOC07), +1.16 / +1.26 (COCO) |
| Düşük bütçe | Kötü/belirsiz: bütçeler 1k resim/tur; doğrulayıcı da ayrıca eğitilmeli. |
| YOLO'ya uyarlama | Orta (dedektörden bağımsız, kırpıntı üzerinde çalışır) ama altyapı ağır. |
| Hesap maliyeti | Tespit başına 10 difüzyon üretimi × 20 adım — **çok yüksek**. |

70→80–90: **hayır olası değil / belirsiz** — raporlanan kazanç ≈ +1 puan.

### 3.5 BiB — AL for Weakly-supervised Object Detection
| Alan | Değer |
|---|---|
| Makale | Active Learning Strategies for Weakly-supervised Object Detection — Vo et al., ECCV 2022 |
| Bağlantı | https://arxiv.org/abs/2207.12112 |
| Kod | https://github.com/huyvvo/BiB |
| Aile | zayıf-denetimli+AL / çeşitlilik (hata kalıbı) |
| Ne yapar | Zayıf etiketli (yalnız resim etiketi) dedektörün tipik hatalarını ("box-in-box") hedefleyip bu tür resimleri tam etiket için seçer. |
| Görev ve veri | Tespit; VOC07, COCO |
| Model | Fast R-CNN / MIST (zayıf) |
| Rapor edilen sonuç | Özet: VOC07'de resimlerin %10'u tam etiketle tam denetimli Fast R-CNN'in %97'si; COCO'da sınıf başına ~10 resimle (≈%1) zayıf–tam farkının %70'inden fazlası kapanır. |
| Rastgeleye kazanç | sayı doğrulanamadı (özette yok) |
| Düşük bütçe | İyi (sınıf başına ~10 resim). |
| YOLO'ya uyarlama | Zor (zayıf-denetimli dedektör gerekir). |
| Hesap maliyeti | Orta. |

70→80–90: **belirsiz**; senaryomuz zayıf-denetimli değil.

### 3.6 Damıtma (KD) ve farklı boyutlu dedektörler arası anlaşmazlık — boşluk
- "Büyük dedektör (ör. YOLO11x) ile küçük dedektör (YOLO11n) arasındaki anlaşmazlıkla seçim" yapan, **tespit için hakemli bir makale bulamadım** (iki ayrı arama). En yakınlar: ALWOD (aynı boyutlu EMA öğretmen–öğrenci, 1.3), ComPAS (artırma komitesi, 1.2), Generative Verification (dış doğrulayıcı, 3.4).
- Damıtma tabanlı AL: Peng et al., "Active Learning for Lane Detection: A Knowledge Distillation Approach", ICCV 2021 — şerit tespiti; CVF sayfası 403 verdiği için yalnız arama sonucundan görüldü, **sayılar doğrulanamadı**.
- Bu, deneysel olarak denenebilir bir boşluktur; ancak başarı kanıtı yoktur.

---

## 4. Bizim senaryoyla birebir / doğrudan ilgili bulgular

| Kaynak | Neden ilgili | Doğrulanmış bulgu |
|---|---|---|
| Active Teacher (1.1), Tablo 1 | Düşük etiket oranında SSL'in etkisi seçimden çok büyük | COCO %5: denetimli 18.47 → SSL (Unbiased Teacher) 28.27 → +aktif seçim 30.07. Kazancın büyük kısmı etiketsiz veriyi kullanmaktan. |
| OFDS (2.2) | "Rastgele neden güçlü" | Metin: dengeli tam VOC'ta temel model tabanlı seçim rastgele ile **eşit**; kazanç yalnız sınıf dengesiz verilerde. |
| Revisiting AL (2.1), Tablo 1 | Başlangıç seçiminin etkisi kalıcı mı | Küme-merkezi başlangıç avantajı ilk turda büyük, 8–16 turda sıfıra yakın. |
| ALWOD (1.3) | Bütçe ölçeği bize en yakın | 50 resim başlangıç + 5×50 resim/tur, VOC07. Rastgele karşılaştırması yalnız şekilde (sayı doğrulanamadı). |
| SSAL for Video Action Detection — Singh et al., AAAI 2024, https://arxiv.org/abs/2312.07169, kod: https://github.com/AKASH2907/semi-sup-active-learning | Video + SSL + AL birleşimi (eylem tespiti, nesne değil) | Veri: UCF-101-24, JHMDB-21, Youtube-VOS; özette sayı yok — sayı doğrulanamadı. |
| YOLO + düşük bütçe + ardışık kare tekrarı | — | Bu üçünü birlikte inceleyen makale **bulunamadı**. |

---

## 5. Sonuç ve öneri (yorum — kanıt değil)
1. Bu literatürde tek bir seçim turunun rastgeleye kazancı tutarlı olarak **≈+0.6 … +2.5 mAP**. 70→80–90'a +100 resimle çıkışı seçim yöntemi tek başına sağladığına dair **kanıt yok** (tüm yöntemler: belirsiz).
2. Ölçülmüş en büyük kaldıraç **etiketsiz karelerin SSL/sahte etiketle eğitime katılmasıdır** (Active Teacher Tablo 1; ComPAS ve Elezi de seçimi sahte etiketle birlikte kullanıyor). Video karelerinde etiketsiz havuz büyük ve benzer olduğu için bu yön en umut verici.
3. YOLO'ya en ucuz eklenebilecek seçim sinyali **TTA tutarlılığı** (CALD tarzı; Ultralytics `augment=True`), sonra **EMA öğretmen–öğrenci anlaşmazlığı** (ALWOD tarzı).
4. Temel model öznitelikleri (DINOv2 / Grounding DINO+SAM2) en çok **soğuk başlangıç ve sınıf dengesizliğinde** işe yarıyor; dengeli veride rastgeleyi geçmeyebilir (OFDS).

## En iyi 5 aday (bizim senaryo için)
1. **Active Teacher** — SSL + basit 3 puan; kazancın asıl kaynağını (SSL) gösteriyor. Kod var.
2. **ComPAS (Box-Level Active Detection)** — TTA komitesi + kolay kutuları sahte etiketleme; ilk turda rastgeleye +2.1/+2.5 (Tablo 4–5). Kod var.
3. **CALD** — YOLO'ya en kolay uyarlanan tutarlılık puanı; VOC07'de rastgeleye +2.9 (özet). Kod var.
4. **ALWOD** — bütçe ölçeği bize en yakın (50 resim/tur), öğretmen–öğrenci anlaşmazlığı. Kod var.
5. **OFDS / DINOv2 tabanlı seçim (USL, DropQuery fikri)** — eğitimsiz, soğuk başlangıçsız; nadir sınıf varsa değerli, dengeli veride rastgeleyle eşit olabilir.
