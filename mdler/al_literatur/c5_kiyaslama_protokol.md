# C5 — Eleştirel kıyaslamalar (benchmark) ve deney protokolü

**Konu:** Rastgele seçim neden çoğu zaman yenilemiyor, adil bir AL turnuvası nasıl kurulur?
**Tarama tarihi:** 2026-11-09. Her makale bağlantısı açılarak başlığı doğrulandı (arXiv özeti veya PDF metni indirilip okundu).
Sayılar yalnız makale özeti, tablo veya metinden alındı; kaynağı parantez içinde yazıldı. Görülmeyen sayı için "sayı doğrulanamadı" yazıldı.

> Not: PDF'ler `pdftotext` ile metne çevrilip okundu. Çok sütunlu tablolarda satır kayması olabilir; böyle yerler "(metin çıkarımı, hizalama kontrol edildi)" diye işaretlendi.

---

## 1. Kısa sonuç (bizim 100+100 YOLO senaryosu için)

1. **Rastgele, iyi ayarlanmış eğitimle çok güçlü.** Güçlü artırma (augmentation) ve düzenlileştirme eklendiğinde AL yöntemlerinin rastgeleye üstünlüğü büyük ölçüde kayboluyor (Munjal 2022, Mittal 2019, Beck 2021).
2. **Tespitte kazanç sınıflandırmadan küçük:** VOC07+12/SSD'de en iyi yöntemler rastgeleyi yaklaşık 1–1.5 mAP puanı geçiyor (Gashi 2024, Tablo 11); YOLOv8n + video karelerinde PPAL'ın 20% bütçedeki farkı istatistiksel olarak sıfırdan ayrılamadı (Le 2026).
3. **Tekrar eden/benzer kareler (video) uncertainty-only yöntemleri rastgelenin altına itiyor**; çeşitlilik (diversity) bileşeni şart (Beck 2021 bulgu 4; Gashi 2024 Öneri 4).
4. **Düşük bütçede "tipik" örnekler, yüksek bütçede "belirsiz" örnekler** iyi çalışıyor (Hacohen 2022). 100+100 rejimi tespit için düşük bütçe sayılır.
5. **3 tekrar yetmez:** Aynı yöntem, tohuma (seed) göre rastgeleden anlamlı iyi de anlamlı kötü de çıkabiliyor (Werner 2024). GPU modeli bile sıralamayı değiştirebiliyor (Ji 2023).

---

## 2. Kıyaslama makaleleri (benchmark) — tek tek

### 2.1 Munjal et al. 2022 — Towards Robust and Reproducible Active Learning Using Neural Networks

| Alan | Değer |
|---|---|
| Makale | P. Munjal et al., CVPR 2022 (arXiv'de "Accepted at CVPR 2022") |
| Bağlantı | https://arxiv.org/abs/2002.09564 |
| Kod | https://github.com/PrateekMunjal/TorchAL (açıldı) |
| Görev / veri | Sınıflandırma; CIFAR-10, CIFAR-100, ImageNet |
| Model | VGG16 (CIFAR), ResNeXt-50 (ImageNet) |
| Karşılaştırılan | Random, Coreset, DBAL, BALD, VAAL, QBC, UC |

**Bulgular (sayılar kaynaklı):**
- Aynı ayarda bile literatürdeki rastgele taban çizgisi farklı: CIFAR-10 %20 etikette iki çalışmanın rastgele sonucu arasında ~%13 fark (Giriş bölümü).
- 5 başlangıç kümesi × 5 ağırlık tohumu = yöntem başına 25 model; yöntemler arası **%1–2 standart sapma** → "şans eseri daha iyi görünmek mümkün" (Bölüm 6.1, Şekil 1–2).
- İstatistik: Kolmogorov–Smirnov (normallik), Levene (varyans eşitliği; 6 deneyin 4'ünde reddedildi) → **Kruskal–Wallis + Games–Howell** post-hoc. α=0.05'te **hiçbir AL yöntemi rastgeleyi tutarlı biçimde geçmedi**; QBC 6 deneyin 4'ünde, Coreset 2/6, DBAL 2/6, BALD 1/6 rastgeleden iyi (Bölüm 6.2, Tablo 1).
- Düzenlileştirmenin etkisi (Tablo 3, 50 denemenin en iyisi; etiket oranı metinden okunamadı): CIFAR-10 rastgele 69.16 → +SWA+RA 82.16 → +SS+SWA+RA 84.45; CIFAR-100 34.73 → 39.44 → 48.92.
- Güçlü düzenlileştirilmiş rastgele (RSB-SR) CIFAR-10'da %20 veriyle, düzenlileştirilmemiş rastgelenin %40 verideki sonucundan ~%3 daha yüksek (Bölüm 7 metni).
- ImageNet %25 etikette (Ek Tablo 5, metin çıkarımı): RA+SWA yokken Random 66.52 / Coreset 67.8 / VAAL 67.08; RA+SWA ile Random 69.2 / Coreset 70.12 / VAAL 69.37 → fark düzenlileştirme ile ~1 puana iniyor.
- Doğrulama kümesi boyutu (%2/%5/%10): belirgin eğilim yok ama erken turlarda oynaklık büyük (rastgele %47.5 / %43.4 / %46.7, Tablo 2).
- Mimari değişince "AL > rastgele" sonucu değişebiliyor (Tablo 4, aktarılabilirlik).

**Önerileri (Bölüm 9):** (i) farklı mimari ve bütçe boyutuyla tekrar et; (ii) RA & SWA gibi güçlü düzenlileştirme kullan ve **güçlü düzenlileştirilmiş rastgeleyi** taban al; (iii) seçilen kümenin başka mimariye aktarılabilirliğini test et; (iv) ortak platform; (v) yapılandırma dosyasını paylaş; (vi) eğitim/doğrulama/test/AL indeks kümelerini paylaş.

### 2.2 Lüth et al. 2023 — Navigating the Pitfalls of Active Learning Evaluation

| Alan | Değer |
|---|---|
| Makale | C. T. Lüth et al., NeurIPS 2023 |
| Bağlantı | https://arxiv.org/abs/2301.10625 |
| Kod | https://github.com/IML-DKFZ/realistic-al (açıldı) |
| Görev / veri | Sınıflandırma; CIFAR-10/100, CIFAR-10 LT (dengesizlik 50), ISIC-2019, MIO-TCD |
| Model | ResNet-18; standart, Self-SL ön eğitimli ve Semi-SL (FixMatch) eğitim |

**Beş tuzak (P1–P5):** P1 veri dağılımı (hep dengeli, tek alan), P2 başlangıç bütçesi tek, P3 sorgu boyutu değişmiyor, P4 sınıflandırıcı ayarı tam-etiket ayarından kopyalanıyor (AL'yi olduğundan iyi gösteriyor), P5 Self-SL / Semi-SL ile karşılaştırma yok.

**Protokol:** Bütçeler 5×C, 25×C, 100×C (C = sınıf sayısı; CIFAR-100'de 5×C, 10×C, 50×C). Doğrulama kümesi = başlangıç bütçesinin 5 katı. Öğrenme oranı, weight decay ve artırma yalnız başlangıç bütçesi üzerinde bir kez ayarlanıyor. 3 tekrar (farklı tohum ve train/val bölmesi).

**Bulgular (metin):**
- **BADGE en sağlam:** test edilen hiçbir ayarda rastgelenin altına düşmedi.
- Entropy küçük bütçede soğuk başlangıç (cold start) sorunu yaşadı ve MIO-TCD'de rastgelenin altında kaldı; BALD kararsız; Core-Set Self-SL ile MIO-TCD'de rastgelenin altında.
- İyi ayarlanmış rastgele, CIFAR-10/100'de birçok yeni AL yönteminin **orijinal makalelerde raporlanan** sonuçlarını geçti.
- Dengesiz verilerde AL kazancı genelde daha büyük; ama en kötü durumlar (rastgele altı) da burada çıktı.
- Self-SL ön eğitimi + AL: düşük bütçede performansı artırdı ve eğitimi stabilize etti. Semi-SL (FixMatch) dengesiz/gerçek veride genellenmedi ve maliyeti yüksek (makalede ~80× ve ~400× eğitim süresi çarpanı geçiyor).
- Kesin puan farkları özet/metinde verilmedi → **sayı doğrulanamadı**.

### 2.3 Ji et al. 2023 — Randomness Is the Root of All Evil: More Reliable Evaluation of Deep Active Learning

| Alan | Değer |
|---|---|
| Makale | Y. Ji et al., WACV 2023 |
| Bağlantı | https://openaccess.thecvf.com/content/WACV2023/papers/Ji_Randomness_Is_the_Root_of_All_Evil_More_Reliable_Evaluation_WACV_2023_paper.pdf (PDF açıldı, başlık doğrulandı) |
| Kod | https://github.com/intellisec/eval-al (açıldı) |
| Görev / veri | Sınıflandırma; CIFAR-10/100; başlangıç 1.000, sorgu 2.000 |
| Yöntemler | BADGE, BALD, Core-Set, Entropy, ISAL, LC, LLOSS, Random |

**Yöntem:** Her tur sonrası çift-kuyruklu **eşleştirilmiş t-testi** ve "ikili ceza matrisi" (pair-wise penalty matrix, PPM). Rastgelelik kaynakları (başlangıç kümesi tohumu, ağırlık tohumu, GPU, deterministik işlemler) ayrı ayrı sabitleniyor.

**Bulgular:**
- **Tohum, sıralamayı değiştiriyor:** Bir başlangıç tohumunda BADGE en iyi (ceza ≈0.01), diğer iki tohumda Entropy ile eşit; bir tohumda Entropy BADGE'i hafif geçiyor, diğerinde tersi (Bölüm 2.2, Şekil 3–4).
- **GPU modeli bile sıralamayı değiştiriyor** (deterministik ayara rağmen). Bir GPU'da sıralama: LC (≈0.01) < Entropy (0.04) < BADGE (0.08) < BALD (0.10) < LLOSS (0.28) < Core-Set (0.53) < Random (0.67) (düşük ceza = iyi; Bölüm 3.1).
- Alt-örnekleme (subset sampling) kullanmak sıralamayı değiştirebiliyor.

**Önerileri:** Topluluk-kabul görmüş omurga (CIFAR için ResNet18); optimizer'ı sabitle (SGD öneriliyor); SGD'de öğrenme oranını pragmatik olarak 0.1'e sabitle; artırmayı tüm yöntemlerde aynı uygula (basit çevirme+kırpma taban); **turlar arası ağırlıkları devam ettir ("warm start")** ve tüm yöntemlere **aynı tohum ve aynı başlangıç kümesi** ver; deneyleri çok kez tekrarla, varyans kazançtan büyükse deterministik işlemleri zorunlu kıl; donanım/yazılımı sabitle; alt-örneklemeyi yalnız yöntemin parçasıysa kullan; birden çok veri kümesinde (dengesiz, küçük) dene.

> Çelişki notu: Ji "warm start" (ince ayar) önerirken Gashi 2024 ve Le 2026 her turda sıfırdan / aynı ön eğitimli ağırlıktan başlatıyor; Beck 2021 farkın yalnız erken turlarda olduğunu buldu (aşağıda).

### 2.4 Lu et al. — Pool-based AL yeniden kıyaslama (ikili/tablo verisi)

| Alan | Değer |
|---|---|
| Makale | P.-Y. Lu et al. Önce "Re-Benchmarking Pool-Based Active Learning for Binary Classification" (arXiv 2023); v3 başlığı: "An Expanded Benchmark that Rediscovers and Affirms the Edge of Uncertainty Sampling for Active Learning in Tabular Datasets", **TMLR 06/2025** (PDF ilk sayfasından doğrulandı) |
| Bağlantı | https://arxiv.org/abs/2306.08954 |
| Kod | https://github.com/ariapoy/active-learning-benchmark (açıldı) |
| Görev | Tablo verisi, ikili sınıflandırma (görüntü değil) |

**Bulgu (özet):** LAL'ın üstünlüğü çürütüldü; **margin skorlu belirsizlik örneklemesi (uncertainty sampling)** çoğu veri kümesinde rekabetçi. Önceki kıyaslamalar arası çelişkinin bir kısmı yanlış yapılandırma ve model uyumsuzluğundan. Ji et al. 2023'ün "tüm yöntemlerde aynı başlangıç kümesi" önerisini uyguluyorlar. Puan farkı: **sayı doğrulanamadı** (özette yok).

### 2.5 Hacohen et al. 2022 — Active Learning on a Budget: Opposite Strategies Suit High and Low Budgets

| Alan | Değer |
|---|---|
| Makale | G. Hacohen, A. Dekel, D. Weinshall, ICML 2022 |
| Bağlantı | https://arxiv.org/abs/2202.02794 |
| Kod | https://github.com/avihu111/TypiClust (açıldı) |
| Görev / veri | Sınıflandırma; CIFAR-10/100, TinyImageNet, ImageNet-50/100/200 |

**Ana fikir:** "Faz geçişi": düşük bütçede **tipik** (yoğun bölgedeki) örnekler, yüksek bütçede **atipik/belirsiz** örnekler daha faydalı. Bu, belirsizlik yöntemlerinin düşük bütçede neden rastgeleyi geçemediğini (soğuk başlangıç) açıklıyor.
**Protokol:** Tur başına sınıf başına ortalama 1–10 örnek (B = M veya 5M, M = sınıf sayısı), 5 tur, CIFAR'da 10, ImageNet'te 3 tekrar, standart hata gölgesi (Şekil 4).
**Sonuç:** Düşük bütçede diğer AL yöntemleri "rastgele ile eşit veya daha kötü"; TypiClust büyük farkla önde (Bölüm 4.2.1, Şekil 4 — kesin puan farkı metinde değil). Özetteki tek sayı: CIFAR-10'da TypiClust ile seçilmiş **10 etiket + yarı-denetimli yöntem → %93.2 doğruluk, rastgeleye göre +39.4 puan** (Özet).
**Uyarı:** Tipiklik için kümelerde >20 örnek gerekiyor (Ek); düşük bütçe tanımı göreve göre değişir.

### 2.6 Mittal et al. 2019 — Parting with Illusions about Deep Active Learning

| Alan | Değer |
|---|---|
| Makale | S. Mittal et al., arXiv 2019 (hakemli yayın yeri sayfada yok) |
| Bağlantı | https://arxiv.org/abs/1912.05361 |
| Kod | yok (sayfada verilmemiş) |
| Görev / veri | Sınıflandırma CIFAR-10/100 (+ semantik bölütleme doğrulaması); WRN-28 |

**Bulgular (metin, Bölüm 3.2):**
- Başlangıç 5.000, tur başı 2.500, 6 tur. **Artırma yokken** Learning-Loss (LL) rastgeleyi **3.2 puan** geçiyor; **artırma eklenince tüm AL yöntemleri 0.4 puan aralığında** birbirine eşit (Bölüm 3.2.2, Şekil 2).
- Yarı-denetimli (UDA) + 5K rastgele etiket ≈ AL yöntemlerinin 20K etiketle ulaştığı sonuç (Şekil 4–5). En iyi SSL+AL (SSL-LL), SSL-Random'u 6 tur sonunda yalnız **0.7 puan** geçiyor; CIFAR-100'de sıralama tamamen değişiyor.
- **Düşük bütçe** (CIFAR-10 250, CIFAR-100 500 etiketle başla/tur; 7 tur): hiçbir AL yöntemi rastgeleyi tutarlı geçmedi; bazıları belirgin şekilde altında (Bölüm 3.2.4).
**Önerilen protokol (Bölüm 5):** (1) daha çok veri kümesi; (2) güncel mimari + güncel artırma; (3) her zaman SSL ile doğrudan karşılaştırma; (4) düşük bütçe rejimini de değerlendir.
**Yazarların hipotezi:** AL seçimi etiketli kümenin dağılımını gerçek dağılımdan saptırıyor (örnekleme yanlılığı); bu zarar "ilginç örnek" faydasından büyük.

### 2.7 Beck et al. 2021 — Effective Evaluation of Deep Active Learning on Image Classification Tasks

| Alan | Değer |
|---|---|
| Makale | N. Beck et al., arXiv 2021 (yayın yeri sayfada yok) |
| Bağlantı | https://arxiv.org/abs/2106.15324 |
| Kod | DISTIL: https://github.com/decile-team/distil (PDF dipnotunda; açıldı) |
| Görev / veri | Sınıflandırma; CIFAR-10/100, SVHN, (F)MNIST; ResNet-18, VGG-11 |

**Bulgular (Giriş "takeaways" + Bölüm 4):**
1. Artırma ile çoğu AL yöntemi **2×–4× etiket verimliliği** sağlıyor (aynı doğruluk için rastgelenin ihtiyacının 1/2–1/4'ü). En iyi yöntemlerin verimliliği CIFAR-100'de 1.3×, SVHN/FMNIST'te 3×, MNIST'te 4.5× (Bölüm 4.1). → **Bu çalışma AL lehine:** büyük havuz + sınıflandırma koşulunda AL işe yarıyor.
2. SGD, Adam'dan tutarlı olarak daha iyi.
3. Artırma + SGD ile **BADGE, basit belirsizlikten (entropy, least confidence) anlamlı üstün değil**; artırma yokken BADGE önde (Şekil 2). Artırma doğruluğu ~10 puan artırıyor.
4. **Yapay tekrar (aynı örneği çoğaltma veya artırılmış yakın kopya) eklendikçe entropy kötüleşiyor, BADGE dayanıklı kalıyor**; yazarlar açıkça "video kareleri gibi çok tekrar içeren verilerde BADGE gibi bir yöntem mantıklı" diyor (bulgu 4, Şekil 4).
5. Sınıf başına örnek azaldıkça AL'nin rastgeleye üstünlük payı küçülüyor.
6. Başlangıç kümesinin (rastgele vs temsilci) ve makul AL tur boyutunun (1000/3000/6000) etkisi birkaç turdan sonra yok denecek kadar az (Tablo 1).
7. İnce ayar (fine-tune) vs sıfırdan eğitim: fark **yalnız erken turlarda** (ince ayar kötü), sonra kayboluyor.
8. AL döngüsündeki en pahalı adım yeniden eğitim; alt küme seçimi (DSS) ile ~3× hızlanma, ihmal edilebilir kayıp.

### 2.8 Zhan et al. 2022 — A Comparative Survey of Deep Active Learning

| Alan | Değer |
|---|---|
| Makale | X. Zhan et al., arXiv 2022 (yayın yeri sayfada yok) |
| Bağlantı | https://arxiv.org/abs/2203.13450 (tam metin https://ar5iv.labs.arxiv.org/html/2203.13450 üzerinden okundu) |
| Kod | DeepAL+: https://github.com/SineZHAN/deepALplus (açıldı) |
| Görev / veri | Sınıflandırma; MNIST, FashionMNIST, EMNIST, SVHN, CIFAR-10/100, CIFAR-10-imb, TinyImageNet, tıbbi (PneumoniaMNIST vb.) |

**Bulgular (Tablo 1, metrik AUBC = bütçe eğrisi altındaki alan):**
- Belirsizlik yöntemleri (LeastConf … CEAL) rastgeleye göre ortalama **~%1–3 daha yüksek AUBC**; aralarındaki farklar eşleştirilmiş t-testinde anlamsız (p > 0.05).
- MNIST: Random 0.9570, Entropy 0.9723, Margin 0.9733, WAAL 0.9890 (Tablo 1). FashionMNIST: Random 0.8313, WAAL 0.8703.
- BADGE çok veri kümesinde "tutarlı olarak görece iyi". Temsil/çeşitlilik yöntemleri (KMeans, KCenter, VAAL) belirsizliğe göre pek avantaj göstermedi, zaman/bellek maliyeti yüksek.
- VarRatio PneumoniaMNIST'te rastgelenin altında.
- Batch boyutu (500/1000/2000) Entropy için az etkili; daha çok epoch genelde yardımcı (CIFAR-10'da Random AUBC ~0.66 → ~0.80, Şekil 2).

### 2.9 Werner et al. 2024 — A Cross-Domain Benchmark for Active Learning (CDALBench)

| Alan | Değer |
|---|---|
| Makale | T. Werner et al., NeurIPS 2024 (Datasets & Benchmarks; Hildesheim deposu "NeurIPS 2024 conference paper") |
| Bağlantı | https://arxiv.org/abs/2408.00426 (PDF açıldı) |
| Kod | https://github.com/wernerth94/A-Cross-Domain-Benchmark-for-Active-Learning (açıldı) |
| Görev / veri | Görüntü (USPS, CIFAR-10, FMNIST), metin, tablo, yarı-denetimli kodlanmış veriler |

**Bulgular:**
- **Deney başına 50 tekrar.** 100 koşudan rastgele 3'lü/5'li çekimlerde margin sampling bazen rastgeleden **anlamlı kötü**, bazen anlamlı iyi çıkıyor; gerçek ortalama ise rastgelenin üstünde (Şekil 1, Bölüm 4).
- Tüm alanlar ortalamasında ilk 3: margin, Galaxy, BADGE (ortalama sıra 4.8, 4.9, 5.1; metin, Bölüm 7.2). **Görüntü alanı aykırı:** orada margin değil **least confidence** önde (metin).
- Tablo 3 (metin çıkarımı, satır hizası düzeltilerek): normal veride ortalama sıra — Random 9.2, Coreset 9.3, **TypiClust 11.4 (sonuncu)**. Yani orta/yüksek bütçe karışımında TypiClust ve Coreset rastgelenin gerisinde.
- İstatistik: sıra ortalamaları + Wilcoxon işaretli sıra testi / eşleştirilmiş t-testi (α=0.05), kritik fark diyagramları.
- Eğitim: normal veride turlar arası ince ayar (en az 1 epoch + sabır 2 erken durdurma), kodlanmış veride sıfırdan eğitim.

### 2.10 Gashi et al. 2024 — Deep Active Learning: A Reality Check

| Alan | Değer |
|---|---|
| Makale | E. Gashi, J. Deng, I. Elezi, arXiv 2024 |
| Bağlantı | https://arxiv.org/abs/2403.14800 (PDF açıldı) |
| Kod | sayfada/PDF'te bulunamadı |
| Görev / veri | Sınıflandırma (CIFAR-10/100, Caltech-101, Caltech-256) + **tespit (VOC07+12, SSD)** |

**Protokol:** Tur başı 1.000 görüntü, **her turda sıfırdan eğitim**, 5 deneme ortalaması ± std, tüm yöntemlere aynı başlangıç bölmesi ve tohum, aynı hiperparametre.
**Altı öneri:** (1) "Entropy is all you need" — tek-modelli hiçbir yöntem entropiyi kesin geçmedi, bazıları rastgelenin altında; (2) orta boy tur bütçesi (küçük tur → zor örneklere yanlılık; büyük tur → kolay örneklere); (3) **sıfırdan eğit** (2. ve 3. turlarda sıfırdan eğitim ince ayarı ortalama **4 puan** geçti, sonra fark kayboldu); (4) **çeşitlilik önemli**; (5) tespitte AL kullan ama kazancı sınıflandırmadaki kadar büyük bekleme; (6) SSL ile birleştir.
**Tekrar deneyi:** CIFAR-10'da her örnek 2× / 5× çoğaltılınca çeşitlilik içermeyen belirsizlik yöntemi **rastgelenin altına düştü**; çeşitlilik ekleyen sürüm rastgeleyi anlamlı geçti (Şekil 3, Bölüm 4.3.3).
**Tespit sonucu (Tablo 11, VOC07+12, SSD, mAP %):**

| Etiketli | Random | Entropy | LLAL | Core-Set | BALD | VarRatio |
|---|---|---|---|---|---|---|
| 2k | 60.95 | 61.23 | 60.95 | **62.36** | 61.23 | 60.89 |
| 4k | 66.39 | 66.94 | 66.90 | **67.63** | 66.92 | 67.12 |
| 7k | 69.17 | 70.48 | **70.49** | 70.16 | 69.43 | 69.26 |

→ Rastgeleye kazanç: 2k'da Core-Set **+1.41**, 7k'da LLAL/Entropy **~+1.3** mAP puanı.

### 2.11 Feng et al. 2022 — ALBench: A Framework for Evaluating Active Learning in Object Detection

| Alan | Değer |
|---|---|
| Makale | Z. Feng et al., arXiv 2022 |
| Bağlantı | https://arxiv.org/abs/2207.13339 |
| Kod | https://github.com/modelai/ALBench (PDF dipnotunda; açıldı) |
| Görev / veri | Tespit; VOC07 trainval→test, VOC12 train→val |
| Model | SSD300 (VGG16), mxnet; tur başı 100 epoch |

**Protokol:** Başlangıç 1.000 rastgele görüntü, tur başı +1.000, 4 tur. Literatür tablosu (Tablo 1): tespit AL makaleleri başlangıç 50–5K, tur 50–2.340 arası tamamen farklı ayarlar kullanıyor → karşılaştırma yapılamıyor.
**Sonuç (Tablo 2, mAP %; metin çıkarımı, satırlar taban mAP'e göre eşlendi):**

| Veri | Yöntem | Taban | iter1 | iter4 |
|---|---|---|---|---|
| VOC07 | Random | 52.50 | 56.78 | 66.48 |
| VOC07 | Entropy | 52.50 | 56.35 | 66.57 |
| VOC07 | ALDD | 52.50 | 54.79 | 66.93 |
| VOC07 | CALD | 52.50 | **59.97** | **68.50** |
| VOC12 | Random | 48.29 | 53.48 | 62.09 |
| VOC12 | CALD | 48.29 | **55.93** | 62.51 |

→ CALD, rastgeleyi iter1'de +3.19 (VOC07) / +2.45 (VOC12), iter4'te +2.02 / +0.42 puan geçiyor. Entropy ≈ Random. ALDD ilk iki turda rastgelenin altında. Sınıf bazında CALD bazı sınıflarda (at, kedi, koyun, köpek) rastgeleden kötü.
**Yazarların açıklaması:** VOC özenle seçilmiş/temizlenmiş, yüksek kaliteli; bu yüzden rastgele örnekler zaten iyi.
**Protokol kusuru (dikkat!):** Her turda **en iyi model test kümesindeki mAP'e göre seçiliyor** (Bölüm 4.1) ve tek koşu raporlanıyor → bu sonuçlar iyimser; bizim protokolde bunu tekrarlamamalıyız.

### 2.12 Le et al. 2026 — A Controlled Benchmark of Active Learning Strategies for Class-Imbalanced Waste Detection on SortWaste with YOLO  (**bizim senaryoya en yakın**)

| Alan | Değer |
|---|---|
| Makale | T. T. Le, T. N. Chu, M. H. Nguyen, IJACSA Cilt 17 Sayı 10, 2026 |
| Bağlantı | https://thesai.org/Downloads/Volume17No10/Paper_123-A_Controlled_Benchmark_of_Active_Learning_Strategies.pdf (PDF açıldı, başlık doğrulandı; arXiv yok) |
| Kod | sayfada bulunamadı |
| Görev / veri | Tespit; SortWaste (video kareleri, 200 karelik sahneler, sınıf dengesizliği ~21×), 3.705 eğitim görüntüsü |
| Model | **YOLOv8n**, COCO ön eğitimli, 640 px |
| Yöntemler | Random, PPAL, Rarity-Aware, Entropy (ENMS + DivProto) |

**Protokol (Bölüm III-B, yapılandırma tablosu):** 6 eşleştirilmiş tohum (çalıştırmadan önce sabitlendi); başlangıç %5 = 185 görüntü (tüm yöntemlere aynı); bütçeler %5→%20, adım %2.5 (185…741 görüntü); **her bütçede aynı COCO ön eğitimli ağırlıktan, warm start yok**; 100 epoch/bütçe, AdamW, sabit artırma (Mosaic 1.0, flip 0.5, HSV, ölçek 0.5), erken durdurma yok, `last.pt` ile değerlendirme; sabit resmî val/test; birincil metrik mAP@50:95 bütçe eğrisi altındaki normalize alan (nAUBC); eşleştirilmiş t-aralıkları. Ayrıca "kutu sayısı bütçesi" ve zamansal yoğunlaşma (seçilen karelerin aynı sahneden gelmesi) analizi.

**Sonuç (Özet):**
- nAUBC: PPAL 0.2831 ± 0.0079, Entropy 0.2780 ± 0.0063, **Random 0.2705 ± 0.0057**, Rarity-Aware 0.2661 ± 0.0057.
- %20'de mAP@50:95: PPAL 30.00, Entropy 29.67, Random 29.17, Rarity-Aware 28.17 → **farkların güven aralığı sıfırı içeriyor** (anlamsız).
- nAUBC farkı Random'a göre: PPAL +0.0126 [0.0032, 0.0220], Entropy +0.0075 [0.0020, 0.0129] (çoklu karşılaştırma düzeltmesi yok).
- Kazancın yaklaşık yarısı tek nadir sınıftan (PETOil: PPAL kazancının %46'sı, Entropy'nin %53'ü).
- **AL yöntemleri daha çok kutulu ve zamansal olarak yoğunlaşmış kareler seçti; kutu sayısı bütçesine göre ölçülünce kazanç küçüldü.** → Görüntü başına bütçe AL'yi kayırıyor olabilir.

---

## 3. Tespit (detection) özelinde diğer kaynaklar

| Kaynak | Bağlantı | Ne işe yarar |
|---|---|---|
| Garcia et al. 2023, "Ten Years of Active Learning Techniques and Object Detection: A Systematic Review", Applied Sciences 13(19):10667 | https://www.mdpi.com/2076-3417/13/19/10667 (MDPI otomatik erişime 403 verdi; künye arama sonucu + DOAJ kaydından, DOI 10.3390/app131910667) | 2010–2022 arası 852 makale tarandı, 60'ı dahil edildi (arama özeti). Örnekleme stratejileri ve mimarilerin haritası; kıyaslama sayısı yok. |
| Yasin et al. 2024, "A Component-based Systematic Review of Pool-based Active Learning for 2D Object Detection", IJIC 14(2) | https://ijic.utm.my/index.php/ijic/article/view/448 (açıldı) | Tespit AL yöntemlerini bileşenlere ayırıyor; özette sayı yok → sayı doğrulanamadı. |
| Kassem Sbeyti et al. 2025, "Streamlining the Development of Active Learning Methods in Real-World Object Detection" | https://arxiv.org/abs/2508.19906 (açıldı) | Otonom sürüş verisinde tek dedektör eğitimi 282 GPU saate çıkabiliyor; **AL yöntem sıralaması doğrulama kümesine göre ciddi değişiyor**. Eğitmeden yöntem eleme için nesne-tabanlı küme benzerliği (OSS) metriği; EfficientDet ve YOLOv3 ile. Rastgeleye karşı sayı özette yok. |
| Yang et al. 2024, PPAL (Plug and Play AL for Object Detection), CVPR 2024 | https://arxiv.org/abs/2211.11612 — kod https://github.com/ChenhongyiYang/PPAL | Mimariye dokunmadan çalışan iki aşamalı tespit AL'si (zorluk-ağırlıklı belirsizlik + k-Means++ çeşitlilik). Le 2026'da YOLOv8n ile en iyi çıkan yöntem. |

> "Liang et al. AL for object detection survey" adıyla doğrulanabilir bir makale bulamadım; yerine yukarıdaki iki sistematik derleme kondu.

---

## 4. Kıyaslamaların güçlü bulduğu (klasik olmayabilecek) ~6 yöntem

| Yöntem | Makale | Bağlantı / Kod | Aile | Ne yapar | Görev ve veri | Model | Rapor edilen sonuç (kaynak) | Rastgeleye kazanç | Düşük bütçe | YOLO'ya uyarlama | Hesap maliyeti |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Margin** | Lu et al. TMLR 2025; Bahri et al. arXiv 2022 "Is margin all you need?"; Werner NeurIPS 2024 | arXiv 2306.08954; arXiv 2210.03822; arXiv 2408.00426 | belirsizlik | En yüksek iki sınıf olasılığı arasındaki fark en küçük olanı seç | Tablo/metin/görüntü sınıflandırma (69 OpenML veri kümesi Bahri'de) | MLP, GBDT, CNN | Bahri: margin çoğu ayarda SOTA'ya eşit/üstün (özet); Werner: tüm alanlarda ilk 3'te (ort. sıra 4.8) | sayı doğrulanamadı (özet/metinde puan yok) | Soğuk başlangıçta zayıf olabilir (Hacohen) | Kolay: kutu sınıf skorlarından görüntü skoruna toplama gerekir | 1 ileri geçiş |
| **Least Confidence / Entropy** | Werner 2024; Gashi 2024; Ji 2023 | yukarıda | belirsizlik | En düşük maksimum olasılık / en yüksek entropi | Görüntü sınıflandırma; VOC07+12 tespit (Gashi) | ResNet, SSD | Gashi Tablo 11: 7k'da Entropy 70.48 vs Random 69.17 | +1.31 mAP (VOC, 7k) | Erken turda rastgele altı (Lüth: Entropy cold-start) | Kolay (Ultralytics skorlarından) | 1 ileri geçiş |
| **BADGE** | Ash et al. ICLR 2020 | arXiv 1906.03671 — https://github.com/JordanAsh/badge | hibrit | Son katman gradyan gömmesinde k-means++ ile hem belirsiz hem çeşitli küme seç | Görüntü sınıflandırma | ResNet | Lüth: hiçbir ayarda rastgele altına düşmeyen tek yöntem; Beck: tekrar arttıkça entropiyi geçiyor | sayı doğrulanamadı | İyi (Lüth düşük bütçe dahil) | Orta: tespitte "gradyan gömmesi" tanımı gerekir (kutu bazlı sınıf kaybı gradyanı veya özellik gömmesi) | Gömme + k-means++ (havuz büyüklüğüne bağlı) |
| **TypiClust** | Hacohen et al. ICML 2022 | arXiv 2202.02794 — https://github.com/avihu111/TypiClust | çeşitlilik (tipiklik) | Öz-denetimli gömmede kümele, her büyük kümeden en tipik (yoğun) örneği seç | Görüntü sınıflandırma | ResNet + SimCLR/DINO | Özet: 10 etiket + SSL ile CIFAR-10 %93.2, rastgeleye +39.4 | +39.4 puan (SSL'li, sınıflandırma) | **Çok iyi** (tasarım amacı) — ama Werner'de karma bütçede sonuncu | Kolay: model bağımsız, gömme dışarıdan (DINO vb.) | Öz-denetimli gömme + k-means |
| **ProbCover** | Yehuda et al. NeurIPS 2022 | arXiv 2205.11320 — kod TypiClust deposunda | çeşitlilik (kaplama) | Gömme uzayında δ yarıçaplı topları en çok kaplayan örnekleri seç | Görüntü sınıflandırma | ResNet + SimCLR | Özette sayı yok → sayı doğrulanamadı | sayı doğrulanamadı | Çok iyi (düşük bütçe için tasarlandı) | Kolay: model bağımsız | Gömme + graf |
| **Core-Set (k-Center)** | Sener & Savarese 2018 (bu taramada açılmadı); kıyas: Gashi 2024 | — | çeşitlilik | Etiketli kümeye en uzak örnekleri açgözlü seç | VOC07+12 tespit (Gashi) | SSD | Gashi Tablo 11: 2k'da 62.36 vs 60.95 | +1.41 mAP (VOC, 2k) | Erken turlarda tespitte en iyisi (Gashi) | Kolay: backbone özellikleri | Mesafe matrisi (havuz²) |
| **PPAL** | Yang et al. CVPR 2024 | arXiv 2211.11612 — https://github.com/ChenhongyiYang/PPAL | hibrit (tespit) | Sınıf-zorluk ağırlıklı belirsizlik + çoklu-nesne görüntü benzerliğiyle k-Means++ | Tespit; COCO, VOC; Le 2026'da SortWaste | Çeşitli dedektörler; Le 2026'da YOLOv8n | Le 2026: nAUBC 0.2831 vs Random 0.2705; %20'de 30.00 vs 29.17 (anlamsız) | +0.83 mAP@50:95 (%20, CI sıfırı içeriyor) | Orta | Orta (Le 2026 YOLOv8n adaptörü yazmış) | 1 ileri geçiş + görüntü-arası benzerlik |

---

## 5. Rastgele neden bu kadar güçlü? (kaynaklı nedenler)

| Neden | Açıklama | Kaynak |
|---|---|---|
| **Tekrar / yakın kopya (video kareleri)** | Belirsizlik skoru yüksek bir kare seçilince yanındaki neredeyse aynı kareler de seçiliyor; bilgi eklemiyor. Tekrar arttıkça entropy kötüleşiyor, rastgelenin altına iniyor. | Beck 2021 (bulgu 4, Şekil 4); Gashi 2024 (Bölüm 4.3.3); Le 2026 (zamansal yoğunlaşma) |
| **Soğuk başlangıç / düşük bütçe** | Az veriyle eğitilmiş modelin belirsizliği güvenilmez; düşük bütçede tipik örnekler daha faydalı. | Hacohen 2022; Mittal 2019 (Bölüm 3.2.4); Lüth 2023 (Entropy cold start) |
| **Örnekleme yanlılığı** | AL seçimi etiketli kümeyi gerçek dağılımdan uzaklaştırıyor; rastgele dağılımı beklenen değerde koruyor. | Mittal 2019 (Bölüm 5, hipotez); Le 2026 (giriş) |
| **Güçlü artırma / düzenlileştirme** | Artırma zaten çeşitlilik ekliyor; yöntemler arası fark 0.4 puana iniyor. | Mittal 2019 (Bölüm 3.2.2); Munjal 2022 (Tablo 3, Bölüm 7); Beck 2021 |
| **Eğitim gürültüsü (tohum, GPU)** | %1–2 std; tohum ve donanım sıralamayı değiştiriyor; 3 tekrar yanıltıcı. | Munjal 2022; Ji 2023; Werner 2024 |
| **Kötü ayarlanmış taban çizgisi** | Literatürde rastgele zayıf eğitilip AL kazancı şişiriliyor; iyi ayarlı rastgele raporlanan AL sonuçlarını geçiyor. | Munjal 2022; Lüth 2023 (P4) |
| **Temiz/seçilmiş veri kümesi** | VOC gibi elle seçilmiş veride rastgele örnekler zaten kaliteli. | Feng 2022 (ALBench Bölüm 3–4) |
| **Sınıf dengesizliği** | İki yönlü: AL nadir sınıfı yakalarsa büyük kazanç (Lüth: dengesizde kazanç genelde büyük; Le 2026: kazancın ~yarısı tek nadir sınıftan), yakalamazsa rastgele altı. | Lüth 2023; Le 2026 |
| **Bütçe birimi** | Görüntü sayısıyla ölçülünce AL çok kutulu kareleri seçip "gizli" fazla etiket alıyor; kutu sayısıyla ölçülünce kazanç küçülüyor. | Le 2026 (Özet, RQ3) |
| **Sınıf başına az örnek** | Sınıf başına örnek az ise AL'nin rastgeleyi geçme payı küçük. | Beck 2021 (bulgu 5) |

---

## 6. Önerilen turnuva protokolü (bizim projeye uyarlanmış)

Aşağıdaki her madde en az bir kaynağa dayanıyor; köşeli parantez içinde kaynak var.

1. **Tohum ve tekrar:** En az 5–6 eşleştirilmiş tohum (kaynaklar 3'ün yetersiz olduğunu gösteriyor) [Werner 2024; Le 2026: 6 tohum; Gashi 2024: 5]. Tohumları çalıştırmadan önce yapılandırmaya yaz [Le 2026]. Her tohumda **tüm yöntemler aynı başlangıç 100 kareyi** alır [Ji 2023; Lu 2025; Le 2026].
2. **Eşleştirilmiş istatistik:** Rastgeleye karşı her yöntem için tohum-eşleştirilmiş fark + %95 güven aralığı (eşleştirilmiş t veya Wilcoxon işaretli sıra); çok yöntem varsa Holm/Bonferroni düzeltmesi. Normallik şüpheliyse Kruskal–Wallis + post-hoc [Munjal 2022; Ji 2023; Werner 2024; Le 2026]. "Güven aralığı sıfırı içeriyorsa kazanç yok" de [Le 2026].
3. **Metrik:** mAP50 ve mAP50-95 birlikte; hem son nokta hem bütçe eğrisi altındaki alan (AUBC/nAUBC) [Zhan 2022; Le 2026]. Sınıf bazında AP de raporla [Feng 2022; Le 2026].
4. **Bütçe birimi:** Görüntü sayısı + **kutu sayısı** (etiketleme maliyeti) ikisini de raporla [Le 2026].
5. **Eğitim şeması:** Her turda **aynı COCO ön eğitimli YOLO ağırlığından** yeniden eğit (warm start yok); düşük bütçede ince ayar erken turlarda zararlı [Gashi 2024 Öneri 3; Beck 2021 bulgu 7; Le 2026]. (Ji 2023 warm start öneriyor; tutarlılık için tek şemayı seç ve tüm yöntemlere aynı uygula.)
6. **Sabit eğitim tarifi:** Aynı epoch, optimizer, artırma (Ultralytics varsayılanı) ve erken durdurma politikası tüm yöntemlerde aynı; artırmayı **kapatma** — AL'yi güçlü bir rastgeleye karşı ölç [Munjal 2022; Mittal 2019; Ji 2023]. Hiperparametreyi yalnız başlangıç kümesinde bir kez ayarla [Lüth 2023 P4].
7. **Doğrulama/test ayrımı:** Model seçimi ve erken durdurma **asla test kümesiyle** yapılmaz [ALBench'in kusuru; Gashi 2024 giriş]. Video verisinde val/test **sahne bazında** ayrılır (komşu kareler sızmasın) [Le 2026: SortWaste sahne-bazlı bölme]. Ya sabit son epoch (`last.pt`) [Le 2026] ya da ayrı doğrulama kümesi kullan; doğrulama küçükse erken turlar oynak [Munjal 2022 Tablo 2; Kassem Sbeyti 2025: sıralama doğrulama kümesine göre değişiyor].
8. **Bütçe rejimleri:** 100+100'ün yanında en az bir orta bütçe (ör. 100+200 veya 300+300) dene; yöntem sıralaması bütçeyle tersine dönebilir [Hacohen 2022; Lüth 2023 P2/P3].
9. **Taban çizgileri:** Random her zaman; ayrıca basit **çeşitlilik-farkında rastgele** (sahne/zaman katmanlı rastgele) ve SSL/ön eğitim taban çizgisini değerlendir [Mittal 2019; Lüth 2023 P5; Gashi 2024 Öneri 4].
10. **Belirleyicilik:** GPU/sürücü/kütüphane sürümlerini kaydet, deterministik modu aç; varyans kazançtan büyükse sonuç ilan etme [Ji 2023].
11. **Tekrarlanabilirlik:** Yapılandırma dosyası ve seçilen indeks kümeleri (her tur, her tohum) kaydedilir [Munjal 2022 (v)–(vi)].
12. **Birden çok veri kümesi:** Kendi videomuz + VOC07 + COCO alt kümesi; tek veride kazanılan sonuç genellenmeyebilir [Mittal 2019; Werner 2024; Lüth 2023].

---

## 7. Bizim senaryoyla birebir örtüşen kaynaklar

| Kaynak | Örtüşme |
|---|---|
| **Le et al. 2026 (IJACSA)** | YOLOv8n + video kareleri + düşük bütçe (185→741 görüntü) + 6 tohum. PPAL ve Entropy+çeşitlilik rastgeleyi AUBC'de hafif geçti; %20 son noktada anlamsız. **Bizim "yöntemler rastgeleyi açıkça geçemedi" gözlemimizle tutarlı.** |
| **Beck et al. 2021** | Tekrar oranı arttıkça entropy düşüyor, BADGE dayanıklı; video karesi örneğini açıkça veriyor. |
| **Gashi et al. 2024** | Çoğaltılmış veride çeşitliliksiz belirsizlik rastgele altı; VOC07+12 tespitte kazanç ~1–1.4 mAP. |
| **Hacohen 2022 / Yehuda 2022** | Düşük bütçede tipiklik/kaplama; belirsizlik yöntemlerinin soğuk başlangıç sorununu açıklıyor. Bizdeki TypiClust/ProbCover'ın da kazanamaması, Werner 2024'te TypiClust'ın karma bütçede son sırada olmasıyla uyumlu olabilir (doğrulanmadı — bizim deneyde ayrı test gerekir). |
| **Feng 2022 (ALBench)** | VOC'ta rastgele güçlü; tespitte protokol karmaşası. |
| **Kassem Sbeyti 2025** | Gerçek dünya tespit verisinde (YOLOv3 dahil) sıralamanın doğrulama kümesine duyarlılığı. |

**Pratik çıkarım (kaynaklara dayalı yorum, sayı değil):** Video karelerinde önce **yakın kopyaları ele** (sahne/zaman katmanlı seçim veya gömme uzayında çeşitlilik), sonra belirsizlik/tipiklik puanı uygula; ve kazancı ancak ≥5 tohumla, eşleştirilmiş güven aralığıyla ilan et.

---

## 8. Kaynaklar ve doğrulama durumu

| # | Kaynak | Bağlantı | Doğrulama |
|---|---|---|---|
| 1 | Munjal et al., CVPR 2022 | https://arxiv.org/abs/2002.09564 | Özet + PDF metni okundu |
| 2 | Lüth et al., NeurIPS 2023 | https://arxiv.org/abs/2301.10625 | Özet + HTML tam metin okundu |
| 3 | Ji et al., WACV 2023 | https://openaccess.thecvf.com/content/WACV2023/papers/Ji_Randomness_Is_the_Root_of_All_Evil_More_Reliable_Evaluation_WACV_2023_paper.pdf | PDF metni okundu |
| 4 | Lu et al., TMLR 2025 | https://arxiv.org/abs/2306.08954 | PDF ilk sayfa + arama özeti |
| 5 | Hacohen et al., ICML 2022 | https://arxiv.org/abs/2202.02794 | Özet + PDF metni |
| 6 | Mittal et al., arXiv 2019 | https://arxiv.org/abs/1912.05361 | Özet + PDF metni |
| 7 | Beck et al., arXiv 2021 | https://arxiv.org/abs/2106.15324 | Özet + PDF metni |
| 8 | Zhan et al., arXiv 2022 | https://arxiv.org/abs/2203.13450 | Özet + ar5iv HTML (PDF indirilemedi) |
| 9 | Werner et al., NeurIPS 2024 | https://arxiv.org/abs/2408.00426 | PDF metni |
| 10 | Gashi et al., arXiv 2024 | https://arxiv.org/abs/2403.14800 | PDF metni |
| 11 | Feng et al., arXiv 2022 (ALBench) | https://arxiv.org/abs/2207.13339 | Özet + PDF metni |
| 12 | Le et al., IJACSA 2026 | https://thesai.org/Downloads/Volume17No10/Paper_123-A_Controlled_Benchmark_of_Active_Learning_Strategies.pdf | PDF metni |
| 13 | Bahri et al., arXiv 2022 | https://arxiv.org/abs/2210.03822 | Özet |
| 14 | Yehuda et al. (ProbCover), NeurIPS 2022 | https://arxiv.org/abs/2205.11320 | Özet |
| 15 | Ash et al. (BADGE), ICLR 2020 | https://arxiv.org/abs/1906.03671 | Özet |
| 16 | Yang et al. (PPAL), CVPR 2024 | https://arxiv.org/abs/2211.11612 | Özet |
| 17 | Kassem Sbeyti et al., arXiv 2025 | https://arxiv.org/abs/2508.19906 | Özet |
| 18 | Garcia et al., Applied Sciences 2023 | https://www.mdpi.com/2076-3417/13/19/10667 | Sayfa 403; künye arama sonucundan |
| 19 | Yasin et al., IJIC 2024 | https://ijic.utm.my/index.php/ijic/article/view/448 | Özet sayfası |

Kod depoları (HTTP 200 ile açıldı): TorchAL, realistic-al, TypiClust, distil, deepALplus, ALBench, eval-al, active-learning-benchmark, CDALBench, badge. PPAL deposu açılmadı (bağlantı arXiv sayfasından).
