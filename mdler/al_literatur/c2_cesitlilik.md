# C2: Çeşitlilik (diversity) ve hibrit AL — düşük bütçe / soğuk başlangıç odaklı

Tarama tarihi: 2026-11-09. Her arXiv sayfası açılıp başlık doğrulandı; sayılar PDF metninden (PyMuPDF ile çıkarıldı) okunarak
**tablo numarasıyla** yazıldı. Sayının yalnız şekilde (grafik) olduğu yerde "sayı doğrulanamadı (yalnız şekil)" yazıldı.
"Kazanç" = yöntem − rastgele, aynı tablodaki aynı bütçe sütunu; birimi tablonun birimi (doğruluk puanı veya AP/mAP puanı).
Farklı makalelerin sayıları **doğrudan karşılaştırılamaz** (model, ön eğitim, bütçe tanımı farklı).

## 1. Özet tablo

| Yöntem | Makale | Bağlantı | Kod | Aile | Görev ve veri | Model | Düşük bütçede rastgeleye kazanç (kaynak) | Düşük bütçe uygunluğu | YOLO'ya uyarlama | Hesap maliyeti |
|---|---|---|---|---|---|---|---|---|---|---|
| CoreSet | Sener et al., 2018, ICLR | [arXiv 1708.00489](https://arxiv.org/abs/1708.00489) | [ozansener/active_learning_coreset](https://github.com/ozansener/active_learning_coreset) | çeşitlilik | sınıflandırma; CIFAR, SVHN, Caltech | VGG16 | **Negatif**: CIFAR-10 100+100: −2.4 (SelectAL Tablo 1); YOLOv5 VOC: 0.0…−1.4 mAP50-95 (MaxHerding Tablo 1, Ek D) | Kötü (yüksek bütçe yöntemi; aykırı örnek seçer) | Kolay (görüntü düzeyi öznitelik + k-Center) | Bir ileri geçiş + O(N·b) mesafe |
| BADGE | Ash et al., 2020, ICLR | [arXiv 1906.03671](https://arxiv.org/abs/1906.03671) | [JordanAsh/badge](https://github.com/JordanAsh/badge) | hibrit (gradyan belirsizliği + k-means++) | sınıflandırma | ResNet, VGG, MLP | ≈0 veya negatif: CIFAR-10 100+100: −0.5 (SelectAL Tablo 1) | Kötü (eğitilmiş model ister) | Orta (son katman gradyanı tespitte tanımsız; kutu/sınıf başlığı için yeniden tanımlamak gerek) | Gradyan gömmesi (sınıf×öznitelik boyutu), k-means++ |
| TypiClust | Hacohen et al., 2022, ICML | [arXiv 2202.02794](https://arxiv.org/abs/2202.02794) | [avihu111/TypiClust](https://github.com/avihu111/TypiClust) | çeşitlilik (tipiklik + küme) | sınıflandırma; CIFAR-10/100, TinyImageNet, ImageNet alt kümeleri | ResNet-18 + SimCLR/SCAN | +39.4 (FlexMatch, CIFAR-10, 10 etiket; özet); +2.3 (CIFAR-10 100+100, SelectAL Tablo 1); YOLOv5 VOC: +0.2…−2.2 mAP50-95 (MaxHerding Tablo 1) | Çok iyi (soğuk başlangıçta çalışır) | Kolay ama **tespitte rastgeleyi geçemedi** (MaxHerding Ek D) | SSL ön eğitim + k-means; seçim ucuz |
| ProbCover | Yehuda et al., 2022, NeurIPS | [arXiv 2205.11320](https://arxiv.org/abs/2205.11320) | [avihu111/TypiClust](https://github.com/avihu111/TypiClust) (aynı depo) | çeşitlilik (olasılıksal kapsama) | sınıflandırma; CIFAR-10/100, TinyImageNet, ImageNet | ResNet-18 + SimCLR/DINO | Kendi makalesinde sayı doğrulanamadı (yalnız şekil); başka makalelerde: CIFAR-10 100+100 +3.3, CIFAR-100 100+100 +2.9 (SelectAL Tablo 1); CIFAR-100 200 etiket +4.4 (DCoM Tablo 1) | Çok iyi (δ seçimine duyarlı) | Kolay (görüntü gömmesi + δ-top grafiği); tespit sonucu yok | k-NN grafiği O(N²) bellek riski |
| MaxHerding (genelleştirilmiş kapsama) | Bae et al., 2024, ECCV | [arXiv 2407.12212](https://arxiv.org/abs/2407.12212) | bulunamadı (TypiClust kodu üzerine kurulu) | çeşitlilik (çekirdek tabanlı kapsama) | sınıflandırma + **tespit (YOLOv5, VOC)** | ResNet/DINO; YOLOv5 | **YOLOv5 VOC mAP50-95: +1.2 (200), +1.5 (400), +0.8 (600), +1.7 (800), +1.5 (1000)** (Ek D, Tablo 1); sınıflandırma düşük bütçe ort.: C10 +5.0, ImageNet +10.6 (UHerding Tablo 1) | Çok iyi; δ'ya ProbCover'dan daha az duyarlı | **Kolay — makalede doğrudan YOLOv5 ile denenmiş** | Çekirdek matrisi; açgözlü seçim |
| Uncertainty Herding (UHerding) | Bae et al., 2025, ICLR | [arXiv 2412.20644](https://arxiv.org/abs/2412.20644) | bulunamadı | hibrit (MaxHerding + belirsizlik, bütçeye göre kendini ayarlar) | sınıflandırma; CIFAR-10/100, TinyImageNet, DomainNet, ImageNet | ResNet-18; ön eğitimli özellik + baş | Düşük bütçe ort.: C10 +5.5, C100 +5.5, Tiny +3.1, DomainNet +7.4, ImageNet +11.2 (Tablo 1); yüksek bütçede de pozitif (+0.8…+3.0) | Çok iyi | Orta (belirsizlik kısmı için tespit belirsizliği tanımı gerek; kapsama kısmı kolay) | MaxHerding + bir ileri geçiş, sıcaklık ölçekleme |
| Cluster-Margin | Citovsky et al., 2021, NeurIPS | [arXiv 2107.14263](https://arxiv.org/abs/2107.14263) | bulunamadı | hibrit (margin + HAC küme round-robin) | çok etiketli sınıflandırma; Open Images (100K–1M toplu), CIFAR, SVHN | ResNet-101 / ResNet | Rastgeleye sayı yok; Open Images'ta bir sonraki en iyi yönteme göre %29 (100K) ve %60 (1M) daha az etiket (metin, Tablo 2) | Kötü (büyük toplu ve tohum küme için tasarlandı) | Orta (margin için görüntü düzeyi belirsizlik gerekir) | Bir kez HAC kümeleme; toplu başına ucuz |
| ALFA-Mix | Parvaneh et al., 2022, CVPR | [arXiv 2203.07034](https://arxiv.org/abs/2203.07034) | [aminparvaneh/alpha_mix_active_learning](https://github.com/aminparvaneh/alpha_mix_active_learning) | hibrit (öznitelik karıştırma ile belirsizlik + k-means) | sınıflandırma; 12 kıyaslama | ResNet, ViT | Özet: düşük veri rejiminde deneylerin %59'unda en iyi; DINO ince ayarında: CIFAR-10 %1 +1.2, CIFAR-100 %2 +11.0, ImageNet %5 +0.2 (ActiveFT Tablo 1) | Orta (rastgele başlangıç kümesi gerekir) | Orta (sınıf başlığına anchor karışımı; tespit başlığı için yeniden tanım) | Öznitelik karışımı başına ek ileri geçiş (başlık) |
| VAAL | Sinha et al., 2019, ICCV | [arXiv 1904.00370](https://arxiv.org/abs/1904.00370) | [sinhasam/vaal](https://github.com/sinhasam/vaal) | çeşitlilik (VAE + ayırt edici) | sınıflandırma, bölütleme | VGG16, DRN | DINO ince ayarında: CIFAR-10 %1 −1.3, CIFAR-100 %2 +0.3, ImageNet %5 −0.3 (ActiveFT Tablo 1) | Kötü (VAE az veriyle iyi öğrenmez) | Orta (göreve bağımsız, ama ayrı VAE eğitimi) | Ek VAE + ayırt edici eğitimi (pahalı) |
| TA-VAAL | Kim et al., 2021, CVPR | [arXiv 2002.04709](https://arxiv.org/abs/2002.04709) | [cubeyoung/TA-VAAL](https://github.com/cubeyoung/TA-VAAL) | hibrit (VAAL + kayıp tahmini) | sınıflandırma | ResNet-18 | DINO ince ayarında: CIFAR-10 %1 +0.4, CIFAR-100 %2 +10.4, ImageNet %5 0.0 (ActiveFT Tablo 1) | Kötü-orta | Zor (kayıp tahmin modülü + VAE; YOLO eğitim döngüsüne müdahale) | VAE + ayırt edici + kayıp modülü |
| BAIT | Ash et al., 2021, NeurIPS | [arXiv 2106.09675](https://arxiv.org/abs/2106.09675) | bulunamadı | hibrit (Fisher bilgisi) | sınıflandırma, regresyon | ResNet, MLP | sayı doğrulanamadı (yalnız şekil) | Kötü (eğitilmiş model + Fisher kestirimi) | Zor (Fisher matrisi tespit başlıkları için çok büyük) | Yüksek (Fisher matrisleri, bellek) |
| NoiseStability | Li et al., 2024, AAAI | [arXiv 2205.13340](https://arxiv.org/abs/2205.13340) | bulunamadı | belirsizlik + çeşitlilik (gürültüye duyarlılık yönleri) | sınıflandırma, bölütleme, regresyon, NLP | ResNet, BERT | sayı doğrulanamadı (yalnız şekil); metin: ilk döngülerde daha hızlı artış | Orta | Orta (ağırlıklara gürültü + çıktı farkı; görev bağımsız) | K=30 gürültülü ileri geçiş (makaledeki ayar) |
| CDAL | Agarwal et al., 2020, ECCV | [arXiv 2008.05723](https://arxiv.org/abs/2008.05723) | [sharat29ag/CDAL](https://github.com/sharat29ag/CDAL) | çeşitlilik (bağlamsal sınıf olasılığı çeşitliliği) | bölütleme, **tespit (VOC07+12)**, sınıflandırma | SSD-VGG16 | sayı doğrulanamadı (Şekil 4); metin: ilk ~5K örneğe kadar CoreSet düzeyinde, 8K ile 73.3 mAP (Learn Loss 10K) | Orta (ilk döngülerde avantaj yok) | Orta (sınıf olasılıkları YOLO'dan alınabilir; RL politikası ek iş) | RL politika eğitimi |
| DivProto (ENMS + DivProto) | Wu et al., 2022, CVPR | [arXiv 2204.07965](https://arxiv.org/abs/2204.07965) | bulunamadı | hibrit (entropi + örnek-içi/arası prototip çeşitliliği) | **tespit**; COCO, VOC | Faster R-CNN, RetinaNet, SSD | COCO R50: %25'te +0.81 AP, %40'ta +1.25 AP (Tablo 1); R101: +0.76 / +1.31 (Tablo 3). **VOC 2K/3K döngülerinde daha iyi değil** (metin) | Kötü (yazarlar ilk döngülerde zayıf olduğunu söylüyor) | Orta (kutu düzeyi entropi + NMS; YOLO çıktısıyla uyumlu) | Bir ileri geçiş + prototip hesabı |
| ActiveFT | Xie et al., 2023, CVPR | [arXiv 2303.14382](https://arxiv.org/abs/2303.14382) | [yichen928/ActiveFT](https://github.com/yichen928/ActiveFT) | çeşitlilik (dağılım eşleme, tek atış) | sınıflandırma, bölütleme (ADE20k) | DeiT-S (DINO ön eğitimli) | CIFAR-10 %0.5: +7.7; CIFAR-100 %1: +11.2; ImageNet %1: +5.0 (Tablo 1); ADE20k %5: +0.83 mIoU (Tablo 2) | Çok iyi (tek seferde, etiketsiz) | Kolay (sadece görüntü gömmesi; YOLO'ya dokunmaz) | Gömme + küçük optimizasyon |
| BiLAF | Lu et al., 2024, NeurIPS (arXiv başlığı "...Framework") | [arXiv 2403.10069](https://arxiv.org/abs/2403.10069) | bulunamadı | hibrit (çekirdek örnek + sınır örneği, etiketsiz) | sınıflandırma | DeiT-S (DINO) | CIFAR-10 %0.5: +3.7 (ActiveFT +7.7'nin altında); CIFAR-10 %1: +7.0; CIFAR-100 %1: +16.9; ImageNet %1: +5.7 (Tablo 1) | İyi (çok küçük bütçede ActiveFT daha iyi) | Kolay (görüntü gömmesi) | Gömme + yinelemeli gürültü temizleme |
| USL / USL-T | Wang et al., 2022, ECCV | [arXiv 2110.03006](https://arxiv.org/abs/2110.03006) | [TonyLianLong/UnsupervisedSelectiveLabeling](https://github.com/TonyLianLong/UnsupervisedSelectiveLabeling) | çeşitlilik (temsil + çeşitlilik, etiketsiz) | sınıflandırma (yarı denetimli) | SimCLR/MoCo + FixMatch vb. | CIFAR-10, 40 etiket, FixMatch: USL +7.5, USL-T +10.6; MixMatch: +18.2 / +22.6 (Tablo 4) | Çok iyi (tasarımı soğuk başlangıç) | Kolay (ilk 100 karenin seçimi için) | SSL ön eğitim; USL-T ek eğitim |
| DCoM | Mishal et al., 2024, arXiv (son sürüm başlığı "DCoM: Competence-Driven Adaptive Active Learning") | [arXiv 2407.01804](https://arxiv.org/abs/2407.01804) | bulunamadı (makale: kabul sonrası açılacak) | hibrit (dinamik kapsama + margin karışımı) | sınıflandırma; CIFAR-10/100, ImageNet alt kümeleri | ResNet-18 | CIFAR-100 (sıfırdan eğitim): 200 etiket +4.2, 1000 etiket +6.7, 23000 etiket +1.9 (Tablo 1) | Çok iyi; yüksek bütçede de ProbCover gibi çökmez | Orta (margin kısmı için görüntü düzeyi belirsizlik) | ProbCover + bir ileri geçiş |
| SelectAL | Hacohen et al., 2023, NeurIPS | [arXiv 2306.03543](https://arxiv.org/abs/2306.03543) | bulunamadı | meta (bütçeye göre düşük/rastgele/yüksek strateji seçer) | sınıflandırma; CIFAR-10/100, ImageNet-50 | ResNet-18 | CIFAR-10 100+100: +3.3 (35.1 vs 31.8); CIFAR-100 100+100: +2.9 (8.2 vs 5.3) (Tablo 1) | İyi; **orta bütçede rastgeleyi seçer** | Orta (bütçe rejimi testi için alt örnekleme + yeniden eğitim) | Çok sayıda yeniden eğitim |

## 2. Yöntem başına kısa notlar

**CoreSet** — Seçili kümenin etiketsiz havuzu en küçük yarıçapla "örtmesi" için k-Center açgözlü seçim yapar. Yüksek bütçede iyi;
düşük bütçede uç (aykırı) örnekleri seçtiği için rastgeleden kötü. Rapor edilen: SelectAL Tablo 1 CIFAR-10 100+100: 29.4 vs rastgele 31.8;
UHerding Tablo 1 düşük bütçe ort.: C10 −2.7, ImageNet −6.6. **Tespit**: MaxHerding Ek D Tablo 1 (YOLOv5, VOC, mAP50-95):
rastgele 4.4/11.9/20.7/27.2/33.4, CoreSet 4.4/11.2/19.3/26.4/33.2. Bizim senaryo için önerilmez.

**BADGE** — Son katman gradyan gömmesinde k-means++ ile hem belirsiz hem çeşitli örnek seçer. Düşük bütçede model zayıf olduğundan
gradyan anlamsız: SelectAL Tablo 1 CIFAR-10 100+100: 31.3 vs 31.8; yüksek bütçede (25k+5k) 88.1 vs 87.2 (+0.9).
YOLO'da sınıf×kutu çıktısı çok olduğu için gradyan gömmesini tanımlamak ayrı bir tasarım işi.

**TypiClust** — Öz-denetimli gömmeyi kümeler, her yeni kümeden en "tipik" (yoğun bölgedeki) örneği alır. Özet: FlexMatch + CIFAR-10 +
10 etiket: %93.2, rastgeleye göre +39.4 (özet). Denetimli 100+100: 34.1 vs 31.8 (SelectAL Tablo 1). Kendi makalesinde ana sonuçlar
yalnız şekil. **Önemli:** MaxHerding Ek D'de YOLOv5 + VOC'da rastgeleden kötü (400: 10.9 vs 11.9; 600: 18.5 vs 20.7). Bizim kodda
rastgeleyi geçememesiyle tutarlı.

**ProbCover** — Sabit δ yarıçaplı toplarla kapsanan olasılık kütlesini en büyükleyen örnekleri seçer (Max Probability Cover).
Kendi makalesinde tüm sonuçlar grafik (Şekil 4–6) → sayı doğrulanamadı. Başka makalelerde: CIFAR-10 100+100 35.1 vs 31.8;
CIFAR-100 100+100 8.2 vs 5.3; ImageNet-50 100+100 11.4 vs 9.3 (SelectAL Tablo 1–2). Yüksek bütçede rastgeleden kötü:
ImageNet-50 25k+5k 77.7 vs 79.8 (SelectAL Tablo 2); CIFAR-100 23000 etiket 56.29 vs 57.74 (DCoM Tablo 1). δ seçimi kritik.

**MaxHerding** — ProbCover'ın sert δ topu yerine yumuşak çekirdek (Gauss) ile "genelleştirilmiş kapsama"yı açgözlü en büyükler;
δ'ya daha az duyarlı. Tespit için **en doğrudan kanıt**: YOLOv5, VOC, öznitelik = sondan bir önceki katman, 5 tekrar ort.:
MaxHerding 5.6/13.4/21.5/28.9/34.9 vs rastgele 4.4/11.9/20.7/27.2/33.4 (Ek D Tablo 1). Yazarlar belirsizlik yöntemlerini tespite
uyarlamanın açık olmadığı için dahil etmediklerini yazıyor. Not: mutlak mAP'ler düşük (200–1000 görüntü, mAP50-95).

**Uncertainty Herding** — MaxHerding'in kapsamasını belirsizlik ağırlığıyla birleştirir; sıcaklık ve yarıçapı bütçeye göre ayarlar,
böylece düşük bütçede MaxHerding, yüksek bütçede belirsizlik gibi davranır. Tablo 1 (rastgeleye ortalama fark): düşük bütçe
UHerding 5.5/5.5/3.1/7.4/11.2 (C10/C100/Tiny/DomainNet/ImageNet); aynı satırda TypiClust 3.7/3.3/1.6/3.1/4.9, Coreset −2.7/−4.5/−1.4/−3.5/−6.6,
BADGE −0.5/−0.1/−0.2/1.4/2.0. Tespitte denenmedi.

**Cluster-Margin** — Önce tüm havuzu bir kez hiyerarşik kümeler; her turda en düşük margin'li örnekleri alıp kümelerden sırayla
(round-robin) seçer. Büyük toplu (100K–1M) için tasarlandı; düşük bütçe rejimi hedef değil. Sayı rastgeleye değil "bir sonraki en
iyi yönteme" göre etiket tasarrufu (%29 / %60, metin ve Tablo 2).

**ALFA-Mix** — Etiketsiz örneğin özniteliğini etiketli sınıf ankrajlarıyla karıştırır; tahmin değişiyorsa örnek "belirsiz"dir;
adaylar k-means ile çeşitlendirilir. Özet: düşük veri rejiminde deneylerin %59'unda en iyi. ActiveFT Tablo 1 (DINO + ince ayar):
CIFAR-10 %1 83.4 vs 82.2; CIFAR-100 %2 35.3 vs 24.3; ImageNet %5 64.5 vs 64.3.

**VAAL** — Etiketli/etiketsiz ayrımını öğrenen VAE + ayırt edici; ayırt edicinin "etiketsiz" dediği örnekleri seçer. Görev modelinden
bağımsız ama ayrı ağ eğitimi pahalı ve az veride zayıf: ActiveFT Tablo 1'de CIFAR-10 %1 80.9 vs 82.2.

**TA-VAAL** — VAAL'a görev modelinin kayıp tahmini (Learning Loss) bilgisini ekler. ActiveFT Tablo 1: CIFAR-10 %1 82.6 vs 82.2;
CIFAR-100 %2 34.7 vs 24.3. YOLO eğitim döngüsüne kayıp modülü eklemek gerektiğinden zor.

**BAIT** — Fisher bilgisi üzerinden model parametre kestirim hatasını en aza indiren toplu seçim. Sonuçlar yalnız şekil. Tespit
başlıklarında Fisher matrisi boyutu nedeniyle pratik değil.

**NoiseStability** — Model ağırlıklarına küçük rastgele gürültü ekler; çıktısı en çok değişen (kararsız) örnekleri seçer, gradyan
çeşitliliği de gözetir. Sonuçlar yalnız şekil; metin ilk döngülerde daha hızlı artış bildiriyor. Görev bağımsız olduğu için YOLO'da
çıktı farkı (kutu+skor) tanımlanarak uygulanabilir.

**CDAL** — Bir görüntüdeki sınıf olasılıklarının "bağlamsal" dağılımını çıkarır, bu dağılımlar arası KL ile en çeşitli kareleri seçer
(RL veya CoreSet ile). VOC07+12, SSD: ilk ~5K örneğe kadar CoreSet düzeyinde, 5K–10K arası en iyi; 8K ile 73.3 mAP (metin, Şekil 4).
Video karelerinde (Cityscapes) kullanılmış olması bizim için ilgi çekici, ama düşük bütçede avantaj göstermiyor.

**DivProto** — Tespit için: görüntü içinde entropi tabanlı NMS (ENMS) ile tekrar eden kutuları eler, görüntüler arasında sınıf
prototipleriyle çeşitlilik ve azınlık sınıfı dengesi sağlar. COCO Faster R-CNN R50: %25 29.78 vs 28.97; %40 32.87 vs 31.62 (Tablo 1).
Yazarlar VOC'da **2K ve 3K döngülerinde daha iyi olmadığını**, detektörün ilk döngülerde yetersiz eğitildiğini açıkça yazıyor.
Ayrıca CoreSet ve CDAL'ın tespitte "zayıf" kaldığını (görüntü düzeyi havuzlanmış öznitelik kullandıkları için) bildiriyor.

**ActiveFT** — Ön eğitimli (DINO) öznitelik uzayında, seçilen kümenin dağılımı tüm havuza benzesin diye parametrik "merkezler"
optimize eder; tek seferde, etiketsiz seçim. Tablo 1: CIFAR-10 %0.5 85.0 vs 77.3; CIFAR-100 %1 26.1 vs 14.9; ImageNet %1 50.1 vs 45.1.
Aynı tabloda klasik AL yöntemleri (CoreSet, VAAL, LearnLoss) rastgele başlangıç gerektirdiği için en düşük bütçede yok.

**BiLAF** — Önce sözde sınıf merkezlerini (çekirdek örnekler, çeşitlilik), sonra gürültü temizlenmiş sınır örneklerini (belirsizlik)
etiketsiz seçer. Tablo 1: CIFAR-10 %1 89.2 vs 82.2; CIFAR-100 %1 31.8 vs 14.9; ama CIFAR-10 %0.5'te 81.0 (ActiveFT 85.0, rastgele 77.3)
— en küçük bütçede sınır örnekleri henüz faydalı değil.

**USL** — Öz-denetimli gömmede yoğunluk (temsil) + uzaklık (çeşitlilik) ile ilk etiketlenecek kümeyi seçer; USL-T eğitimli sürüm.
Tablo 4, CIFAR-10, 40 etiket: FixMatch 82.9 → USL 90.4 / USL-T 93.5; MixMatch 43.4 → 61.6 / 66.0. Bizim "ilk 100 kare" seçimi
için doğrudan uygulanabilir fikir.

**DCoM** — ProbCover'ı genişletir: her etiketli örneğe kendi δ'sını verir (modelin o bölgedeki doğruluğuna göre), ve modelin
yetkinliğine göre kapsama ile margin arasında geçiş yapar. Tablo 1 (CIFAR-100, sıfırdan): 200 etiket 10.59 vs 6.39 (ProbCover 10.79);
1000: 20.21 vs 13.49; 23000: 59.60 vs 57.74 (ProbCover 56.29). Kod yok; yayın yeri doğrulanamadı.

**SelectAL** — Etiketli kümeden küçük parçalar çıkararak hangi bütçe rejiminde olunduğunu tahmin eder; düşükte ProbCover, ortada
**rastgele**, yüksekte BADGE kullanır. Tablo 1: orta bütçe (7k+1k, 9k+1k) sütunlarında hiçbir yöntem rastgeleyi anlamlı geçmiyor
(ör. CIFAR-10: rastgele 76, en iyi BADGE 76.5). Bu, "rastgele neden güçlü" sorusunun doğrudan bir açıklaması.

## 3. Bizim senaryoyla birebir örtüşenler

| Çalışma | Neden önemli | Bağlantı |
|---|---|---|
| MaxHerding, Ek D (Bae et al., ECCV 2024) | **YOLOv5 + VOC + 200–1000 görüntü** (tam bizim rejim). TypiClust ve CoreSet rastgeleden kötü, MaxHerding +0.8…+1.7 mAP50-95 (Tablo 1). Öznitelik: detektörün sondan bir önceki katmanı. | [arXiv 2407.12212](https://arxiv.org/abs/2407.12212) |
| SelectAL (Hacohen et al., NeurIPS 2023) | **100+100 bütçe** sütunu var (CIFAR-10/100, ImageNet-50). Orta bütçede hiçbir yöntem rastgeleyi geçmiyor → %70 mAP'lik bir model "orta bütçe"de olabilir; bu durumda rastgele yenilmesi zor. | [arXiv 2306.03543](https://arxiv.org/abs/2306.03543) |
| TypiClust makalesi ("Opposite Strategies Suit High and Low Budgets") | Düşük bütçede belirsizlik, yüksek bütçede tipiklik yöntemlerinin rastgeleden kötü olabileceğinin teorik/deneysel açıklaması. | [arXiv 2202.02794](https://arxiv.org/abs/2202.02794) |
| DivProto (CVPR 2022) | Tespitte çeşitlilik + entropi; yazarlar ilk (küçük) döngülerde kazanç olmadığını açıkça söylüyor; CoreSet/CDAL görüntü düzeyi özniteliklerle tespitte zayıf. | [arXiv 2204.07965](https://arxiv.org/abs/2204.07965) |
| Foundation-Assisted AL for Object Detection Annotation (Zhang et al., 2026, arXiv) | Tespitte soğuk başlangıç, düşük bütçe; uzaktan algılama verileri (DIOR, HRSC2016, DOTAv2, FAIR1M). Özette sayı yok, detektör adı özette yok → sayı doğrulanamadı. | [arXiv 2607.16671](https://arxiv.org/abs/2607.16671) |

Video karesi tekrarına (ardışık benzer kareler) özel bir çeşitlilik-AL makalesi bu taramada bulunamadı; CDAL Cityscapes video
karelerinde kullanılmış ama tekrar sorununu ayrıca incelemiyor.

## 4. Bizim proje için çıkarımlar (kısa)

1. Tespitte düşük bütçe kanıtı olan tek çeşitlilik yöntemi **MaxHerding** (YOLOv5/VOC, +0.8…+1.7 mAP50-95). TypiClust ve CoreSet
   aynı deneyde rastgeleyi geçemedi — kodumuzdaki gözlemle uyumlu.
2. Etiketsiz/tek-atış yöntemler (ActiveFT, BiLAF, USL) güçlü bir ön eğitimli gömme (DINO vb.) ile çok küçük bütçede büyük kazanç
   bildiriyor, ama hepsi sınıflandırma/bölütleme; tespitte denenmemiş. İlk 100 karenin seçimi için adaylar.
3. 100 etiket + %70 mAP noktası SelectAL'ın "orta bütçe" bölgesine düşebilir; orada rastgeleyi geçmek literatürde de zor. Bütçe
   rejimine göre geçiş yapan UHerding/DCoM/SelectAL bu nedenle tek bir sabit yöntemden daha güvenli.
4. Kapsama yöntemleri (ProbCover/MaxHerding) gömme uzayında yakın örnekleri tek top/çekirdek içinde topladığı için ardışık video
   karelerinin tekrarını doğal olarak bastırır (bu bir çıkarımdır, makalelerde video ile ölçülmemiştir).
