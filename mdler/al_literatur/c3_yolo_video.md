# C3 — YOLO ile AL, video karelerinden AL / kare seçimi, düşük bütçeli tespit AL'i

Hazırlanma tarihi: 2026-11-09. Kurallar `GOREV_ORTAK.md` dosyasından alındı.

**Doğrulama notu**
- Her makalenin arXiv/CVF/NeurIPS/dergi bağlantısı açılıp başlığı kontrol edildi. İstisnalar satırında belirtildi.
- Sayılar yalnız açılan özetten, tablodan veya makale metninden alındı ve kaynağı yanlarına yazıldı.
- "hesap" etiketli farklar, makaledeki iki sayının farkıdır. Makalenin kendi verdiği bir sayı değildir.
- Kod bağlantıları makale metninde veya arXiv sayfasında görüldü. GitHub sayfaları ayrıca açılmadı.

Kısaltmalar: **RS** = rastgele seçim. **mAP50-95** = mAP@0.5:0.95. **nAUBC** = bütçe eğrisi altındaki normalize alan (mAP ölçeğinde).

---

## (a) YOLO dedektörleriyle aktif öğrenme

| # | Yöntem | Makale | Bağlantı / Kod | Aile | Görev ve veri | Model | Rapor edilen sonuç | RS'ye kazanç | Düşük bütçe | YOLO'ya uyarlama | Hesap maliyeti |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | PPAL / Entropy / Rarity-Aware karşılaştırması | *A Controlled Benchmark of Active Learning Strategies for Class-Imbalanced Waste Detection on SortWaste with YOLO*. Le et al., 2026, IJACSA 17(10) | [PDF](https://thesai.org/Downloads/Volume17No10/Paper_123-A_Controlled_Benchmark_of_Active_Learning_Strategies.pdf) / kod: github.com/chunhi-Mou/controlled-evaluation-of-active-learning-strategies (makalede geçiyor) | kıyas (belirsizlik + çeşitlilik) | Tespit; SortWaste (konveyör **video kareleri**), 6 tohum | YOLOv8n (COCO ön-eğitimli) | nAUBC: PPAL 0.2831, Entropy 0.2780, **RS 0.2705**, Rarity 0.2661. %20'de mAP50-95: 0.3000 / 0.2967 / 0.2917 / 0.2817 (özet) | nAUBC +0.0126 (PPAL, %95 GA [0.0032, 0.0220]); %10'da +0.0210; %20'de +0.0083 **(GA sıfırı içeriyor, anlamlı değil)** (özet + metin) | **Evet, birebir.** Başlangıç %5 = 185 görüntü; %20 = 741 görüntü; 7 bütçe noktası. Tur başına ≈93 görüntü (hesap) | Kolay; makale zaten YOLOv8 adaptörü yazmış | PPAL ve Entropy için havuzda ek çıkarım gerekir |
| A2 | MaxHerding (genelleştirilmiş kapsama) | *Generalized Coverage for More Robust Low-Budget Active Learning*. Bae et al., 2024, arXiv (ECCV 2024 olarak biliniyor; arXiv sayfasında yer bilgisi doğrulanamadı) | [arXiv 2407.12212](https://arxiv.org/abs/2407.12212) / kod: TypiClust deposu tabanlı (makalede), ayrı depo görülmedi | çeşitlilik / kapsama | Tespit (ek deney); PASCAL VOC | **YOLOv5** | mAP50-95, 200/400/600/800/1000 etiket. RS: 4.4 / 11.9 / 20.7 / 27.2 / 33.4. MaxHerding: 5.6 / 13.4 / 21.5 / 28.9 / 34.9. **TypiClust ve Coreset RS'nin altında** (Tablo 1) | +1.2 / +1.5 / +0.8 / +1.7 / +1.5 (hesap, Tablo 1) | **Evet.** 200'er görüntülük adımlar | Kolay; yalnız öznitelik uzayında seçim yapar, model değişmez | Öznitelik çıkarımı ve çekirdek matrisi; eğitim gerekmez |
| A3 | Belirsizlik toplama (Sum / Max / Avg + sınıf ağırlığı) | *Active Learning for Deep Object Detection*. Brust et al., 2018, arXiv (sayfada yayın yeri yok) | [arXiv 1809.09875](https://arxiv.org/abs/1809.09875) / kod: yok ("yayından sonra" deniyor) | belirsizlik | Tespit; VOC 2012 (yeni sınıflar senaryosu) | **YOLO (Small, v1)** | B bölümündeki yeni sınıflarda mAP. 100 örnek: RS 12.4 / Sum 14.3. 250 örnek: RS 21.9 / Sum+w 24.3 (Tablo 1) | +1.9 (100), +2.4 (250) (hesap, Tablo 1) | Evet. 10'luk partiler, 50 örnekte bir rapor | Kolay; marj/olasılık puanı her YOLO çıktısından alınır | Havuzda tek ileri geçiş |
| A4 | Uzamsal tutarsızlık (embodied AL) | *Embodied Active Learning under Limited Annotation and Navigation Budget for Object Detection*. Crassous et al., 2026, IROS 2026 | [arXiv 2607.15974](https://arxiv.org/abs/2607.15974) / proje: mkabouri.github.io/embodied-active-learning-od | tutarlılık | Tespit; AI2-THOR + Spot robotu (sıralı görüntüler) | **YOLOv5** | Özette sayı yok; "aynı bütçede en yüksek doğruluk" | Sayı doğrulanamadı; RS'nin baselinelerde olup olmadığı özette yok | Kısıtlı bütçe hedefleniyor | Kolay (YOLOv5 kullanılmış) | 3B harita / çoklu görüş tutarlılığı gerekir |
| A5 | Güven tabanlı AL + hafif YOLOv9 | *Active Learning-Driven Lightweight YOLOv9: Enhancing Efficiency in Smart Agriculture*. Tu et al., 2026, arXiv | [arXiv 2601.22732](https://arxiv.org/abs/2601.22732) / kod: yok | belirsizlik | Tespit; sera domates ve çiçek görüntüleri | YOLOv9 (değiştirilmiş) | Kısıtlı etiketle mAP %67.8 (özet) | **Yok.** Özette RS karşılaştırması yok | Kısıtlı bütçe deniyor; sayılar verilmemiş | Kolay | Havuzda tek ileri geçiş |

**Notlar**
- **A1** senaryomuza en yakın çalışma.
  - Aktif yöntemler aynı video içinde birbirine yakın kareleri seçmiş. Bir kareyle aynı partide, aynı videodan ve ±5 kare içinde bir komşusu bulunan karelerin oranı: RS %21.0, PPAL %53.5, Entropy %63.5, Rarity %69.1 (Bölüm IV-D).
  - Aktif yöntemler görüntü başına 20.56–20.88 kutu seçmiş; RS 16.62 kutu seçmiş.
  - Bütçe kutu sayısıyla ölçülünce PPAL'in farkı +0.0075'e düşüyor ve güven aralığı sıfırı içeriyor (Sonuç bölümü).
  - Kısacası "aktif yöntem kazandı" görüntüsünün bir kısmı, daha fazla kutu etiketletmesinden geliyor.
- **A2** bizim gözlemimizi doğrudan destekliyor: YOLOv5 + VOC'de düşük bütçede **TypiClust rastgelenin altında kaldı**. Kazanan, kapsamayı yumuşak çekirdekle ölçen MaxHerding oldu. Kazancı +1–1.7 mAP50-95 puanı.
- **A3**, YOLO + AL'nin en eski doğrudan örneği. Kazancı 100–250 örnek aralığında 2 puan civarında.

---

## (b) Videodan AL / kare seçimi (ardışık kare tekrarı)

| # | Yöntem | Makale | Bağlantı / Kod | Aile | Görev ve veri | Model | Rapor edilen sonuç | RS'ye kazanç | Düşük bütçe | YOLO'ya uyarlama | Hesap maliyeti |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | SHIFT (kümülatif SSIM + gömme entropisi) | *Which Frames Matter? Frame Selection for Training Object Detectors on Driving Videos*. Avena et al., CVPR Workshops 2026 (PDF üst verisi ve depo adı "datacv2026") | [PDF](https://www.gta.ufrj.br/ftp/gta/TechReports/ASC26.pdf) / kod: github.com/viniavena/shift-datacv2026 (makalede) | video / çeşitlilik (eğitimsiz) | Tespit; AVADiP-DFS (160 sürüş videosu, 48.000 kare, 30 fps) | **YOLO11X** | Tablo 2, mAP50-95. %1: RS 19.8, UFS 20.8, SHIFT 28.9. %33.3: RS 25.4, SHIFT 31.9. Tüm veri: 25.3 | +9.1 (%1), +6.5 (%33.3) (hesap, Tablo 2). Özette "baselinelara göre +5.6'ya kadar" | **Evet.** %1 bütçede bile çalışıyor; eğitim gerektirmiyor (soğuk başlangıç sorunu yok) | Kolay; modelden bağımsız | SSIM + ResNet-50 gömmesi; ucuz |
| B2 | Temporal Coherence (izleme grafı ile FP/FN tahmini) | *Temporal Coherence for Active Learning in Videos*. Zolfaghari Bengar et al., 2019, ICCVW (CVRSUAD) | [arXiv 1908.11757](https://arxiv.org/abs/1908.11757) / kod: görülmedi | video / tutarlılık | Tespit; SYNTHIA-AL (sentetik video), ImageNet-VID (araba/bisiklet/motor) | Faster R-CNN | Tablo 2. SYNTHIA-AL %12: Random+R 0.578, yöntem 0.599. ImageNet-VID %10: 0.821 → 0.830 | +2.1 / +0.9 puan, **düz RS'ye değil**, zamansal temsil eklenmiş "Random+R"ye göre (hesap, Tablo 2) | Orta. Başlangıç %2 + tur başına %2 | Orta; izleme ve optik akış eklenmeli, dedektör değişmez | Optik akış + graf enerjisi optimizasyonu |
| B3 | Belirsizlik + zamansal lokalizasyon + ağırlık eğrisi | *Uncertainty Aware Active Learning for Reconfiguration of Pre-trained Deep Object-Detection Networks for New Target Domains*. Na & De-Silva, 2023, arXiv | [arXiv 2303.12760](https://arxiv.org/abs/2303.12760) / kod: görülmedi | video / hibrit | Tespit; MuPoTS, FootballPD (371 karelik maç videosu) | Faster R-CNN | FootballPD'de %70 mAP'e ulaşmak için S1 stratejisi etiket maliyetini **%40 azalttı** (Bölüm 4.2). Ağırlık eğrisi olmadan bazı durumlarda pasif (rastgele) seçim daha iyiydi (metin) | mAP farkı sayısı doğrulanamadı (yalnız grafik) | **Evet.** Eşit aralıklı 10 kareyle başlıyor, her adımda 10 kare ekleniyor | Kolay–orta; skorlar çıktı kutularından hesaplanıyor | Havuzda ileri geçiş + komşu kare kutu eğrisi |
| B4 | Topluluk MI + çeşitlilik (core-set) | *Scalable Active Learning for Object Detection*. Haussmann et al., 2020, IEEE IV 2020 | [arXiv 2004.04699](https://arxiv.org/abs/2004.04699) / kod: yok | hibrit / komite | Tespit; NVIDIA iç verisi (sürüş videosundan ~2M kare havuz) | Tek aşamalı, UNet omurga, 6 modelli topluluk | Tablo IV, wMAP. 300k: 70.8 / RS 67.7. 700k: 73.2 / RS 69.2. Tablo I: **MC-Dropout 71.98 < RS 73.36** | +3.1 / +3.4 / +4.0 (hesap, Tablo IV); core-set +1.63 (Tablo III) | **Hayır.** 100k başlangıç, tur başına 200k | Orta; 6 modelli topluluk eğitmek gerekir | Çok yüksek (6× eğitim ve çıkarım) |
| B5 | TPL (Temporal Predicted Loss, akış tabanlı) | *Stream-based Active Learning by Exploiting Temporal Properties in Perception with Temporal Predicted Loss*. Schmidt & Günnemann, 2023, BMVC 2023 | [arXiv 2309.05517](https://arxiv.org/abs/2309.05517) / proje: cs.cit.tum.de/daml/tpl | video / belirsizlik | **Sınıflandırma** (yol türü); A2D2s, GTAVs (10 Hz akış) | ResNet18, VGG11 | Özet: "2.5 yüzde puan daha az veri". A2D2s'de **RS ikinci en iyi yöntem**; yazarlar bunu veri tekrarına bağlıyor (metin) | Kesin mAP yok (görev sınıflandırma) | Orta | Zor; kayıp tahmin modülü gerekir | Ek loss-prediction başlığı |
| B6 | Uniform / adaptif kare örnekleme | *Exploring Video Frame Redundancies for Efficient Data Sampling and Annotation in Instance Segmentation*. Yoon & Choi, 2023, CVPRW (VDU) | [CVF](https://openaccess.thecvf.com/content/CVPR2023W/VDU/html/Yoon_Exploring_Video_Frame_Redundancies_for_Efficient_Data_Sampling_and_Annotation_CVPRW_2023_paper.html) (**403 verdi, açılamadı**; başlık arama sonucundan ve B1'deki atıftan) | video / çeşitlilik | Örnek bölütleme; BDD100K MOTS | Mask R-CNN | Arama özetine göre verinin ~%20'si tam veriye yakın, ~%33'ü tam verinin üstünde. **Sayı makalede doğrulanamadı** | Doğrulanamadı | Evet (tek seferlik seçim) | Kolay | Ucuz (optik akış / SSIM) |
| B7 | ASL (APU kare puanı + MGW kaybı) | *Are all Frames Equal? Active Sparse Labeling for Video Action Detection*. Rana & Rawat, 2022, NeurIPS 2022 | [NeurIPS](https://neurips.cc/virtual/2022/poster/53620) / kod: github.com/aayushjr/ASL-video (proje sayfasında) | video / belirsizlik | Video eylem tespiti; UCF-101-24, J-HMDB-21 | Eylem dedektörü | Özet: "%10 etiketle tam denetimliye yakın", RS'den iyi | Sayı doğrulanamadı (özette fark yok) | Orta. %1 başlangıç, tur başına %5 (arama özeti) | Zor; eylem tespitine özel | Orta |
| B8 | FOCAL (maliyet etiketli video AL + konformal AL) | *FOCAL: A Cost-Aware Video Dataset for Active Learning*. Kokilepersaud et al., 2023, IEEE BigData | [arXiv 2311.10591](https://arxiv.org/abs/2311.10591) / kod: görülmedi | video / maliyet | Video dizisi seçimi; 126 dizi, 69 şehir sahnesi | — | Konformal yöntemler en iyi klasik AL'den 113 saat daha ucuz; FLOPs ≥%77.67 azalma (özet) | Özette RS'ye fark yok | — | Orta | Düşük (konformal) |
| B9 | CUTAL (klip düzeyi belirsizlik + zamansal çeşitlilik) | *Clip-level Uncertainty and Temporal-aware Active Learning for End-to-End Multi-Object Tracking*. Inoue et al., 2026, ICIP 2026 | [arXiv 2605.09858](https://arxiv.org/abs/2605.09858) / kod: görülmedi | video / hibrit | Çoklu nesne izleme | MeMOTR, SambaMOTR | MeMOTR'de etiketlerin %50'siyle tam denetime yakın (özet) | Sayı doğrulanamadı | — | Zor (MOT modeline bağlı) | Çok kareli tahmin |
| B10 | QPID (iz durumu bozma + kapsama) | *Probing Association Instability with Track-State Perturbations for Clip-Level Active Learning in Query-Propagation Multi-Object Tracking*. Inoue et al., 2026, BMVC 2026 | [arXiv 2608.17224](https://arxiv.org/abs/2608.17224) / kod: görülmedi | video / hibrit | MOT; DanceTrack, SportsMOT | MeMOTR, SambaMOTR | Özette sayı yok | Sayı doğrulanamadı | — | Zor | Ek bozma geçişleri |

**Notlar**
- **B1** bizim video senaryomuza en uygun ve en ucuz fikir.
  - Kareler, görsel değişim (kümülatif SSIM) oranında paylaştırılıyor. Ardından önceden eğitilmiş gömmeler üzerinde açgözlü entropi ile çeşitlilik zorlanıyor.
  - Aynı tabloda optik akış / SSIM tabanlı **AFS yöntemleri düşük bütçede RS'nin altında** kaldı. Coreset tabanlı CSOD da RS'yi geçemedi.
  - Yazarlara göre "basit seçim stratejilerini ilkeli bir çeşitlilik ölçütü olmadan yenmek zor" (Bölüm 5.2).
- **B2 ve B4**'ün ortak dersi: ardışık kareler gereksiz tekrar yaratır. B4'te salt belirsizlikle top-N seçim aynı diziden benzer kareler topladı; çeşitlilik eklemek düzeltti. B2'de ise RS'ye zamansal temsil eklemek bile güçlü bir baseline oldu.
- **B3**'teki ağırlık eğrisi, seçilen karelerin komşularının seçilme olasılığını sıfıra çeker. Bu, bizim kodumuza kolay eklenebilecek bir "zamansal NMS" fikri.

---

## (c) Küçük / düşük bütçeli tespit AL'i

| # | Yöntem | Makale | Bağlantı / Kod | Aile | Görev ve veri | Model | Rapor edilen sonuç | RS'ye kazanç | Düşük bütçe | YOLO'ya uyarlama | Hesap maliyeti |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | PPAL (DCUS + CCMS) | *Plug and Play Active Learning for Object Detection*. Yang et al., CVPR 2024 | [arXiv 2211.11612](https://arxiv.org/abs/2211.11612) / [kod](https://github.com/ChenhongyiYang/PPAL) (arXiv sayfasında) | hibrit | Tespit; VOC, COCO | RetinaNet (Tablo 1); Faster R-CNN, FCOS, ATSS, SSD | VOC RetinaNet. %10: RS 57.6 / PPAL 66.2. %20: RS 66.6 / PPAL 72.6 (Tablo 1) | +8.6 (%10), +6.0 (%20) (hesap, Tablo 1) | **Kısmen.** Başlangıç %5, tur başına %2.5; bu VOC'de yüzlerce görüntü demek. A1'de YOLOv8n ile aynı yöntemin kazancı +0.8–2.1'e iniyor | Orta (A1'de yapılmış) | Havuz çıkarımı + sınıf bazlı benzerlik |
| C2 | BoxAL (epistemik kesinlik) | *Improved detection of discarded fish species through BoxAL active learning*. Sokolova et al., 2024, arXiv | [arXiv 2410.04880](https://arxiv.org/abs/2410.04880) / [kod](https://github.com/pieterblok/boxal) (arXiv sayfasında) | belirsizlik | Tespit; balıkçı teknesi görüntüleri | Faster R-CNN | 1100 görüntüde mAP: kesinlik 39.0±1.6, RS 34.8±1.8. RS ile aynı başarıya 400 daha az görüntüyle ulaşıyor (özet) | +4.2 (hesap, özet) | Evet (yüzlerce görüntü ölçeği) | Orta; MC dropout veya topluluk gerekir | MC dropout geçişleri |
| C3 | Sandbox (hızlı AL kıyas ortamı) | *Towards Rapid Prototyping and Comparability in Active Learning for Deep Object Detection*. Riedlinger et al., 2022, arXiv | [arXiv 2212.10836](https://arxiv.org/abs/2212.10836) / kod: görülmedi | kıyas | Tespit; VOC, BDD100k | Sayfada belirtilmemiş | Hesap süresi VOC'ye göre 14×, BDD100k'ya göre 32× daha kısa (özet) | Özette yok | Düşük bütçeli hızlı deney için yararlı | — | — |
| C4 | PAL (taşınabilir AL, TP/FP sınıflandırıcı entropisi + çeşitlilik) | *Portable Active Learning for Object Detection*. Sharma et al., CVPR 2026 | [arXiv 2605.10349](https://arxiv.org/abs/2605.10349) / kod: görülmedi | hibrit | Tespit; COCO, VOC, BDD100K | Dedektörden bağımsız (yalnız çıkarım çıktısı) | Özette sayı yok | Sayı doğrulanamadı | Belirsiz | **Kolay**; yalnız çıkarım çıktısı kullanıyor, mimari değişmiyor | Hafif lojistik sınıflandırıcılar |

---

## "Rastgele neden güçlü?" — kaynaklardaki kanıtlar

1. **Ardışık kare tekrarı.**
   - Belirsizlik tabanlı yöntemler aynı sahneden komşu kareleri birlikte seçer. A1'de bu oran RS'nin 2.5–3.3 katı.
   - B4 aynı diziden benzer kareler toplandığını yazıyor. B3'te ağırlık eğrisi olmadan bazı durumlarda pasif seçim kazandı.
   - Rastgele seçim videoya kendiliğinden yayılır.
2. **Düşük bütçede tipiklik ve coreset başarısız.**
   - A2'de (YOLOv5, 200–1000 görüntü) TypiClust ve Coreset RS'nin altında kaldı.
   - B1'de AFS ve CSOD düşük bütçede RS/UFS'nin altında kaldı.
3. **Kutu sayısı yanlılığı.** A1'de aktif yöntemler görüntü başına ~%24 fazla kutu seçti (20.6–20.9'a karşı 16.6). Bütçe kutu sayısıyla ölçülünce avantaj istatistiksel olarak kayboldu.
4. **Kazanç büyük bütçede kapanıyor.** A1'de PPAL'in farkı %10'da +2.1, %20'de +0.8. B1'de RS ve UFS %16.7'den sonra tüm veriye ulaşıyor.
5. **MC Dropout RS'nin altında kalabilir.** B4, Tablo I: 71.98'e karşı 73.36.

---

## Birebir örtüşenler (senaryomuza yakınlık sırası)

| Sıra | Makale | Neden yakın | Kazanan / RS'ye fark |
|---|---|---|---|
| 1 | **A1** — Le et al. 2026, SortWaste + YOLOv8n | YOLOv8n, video kareleri, 185 başlangıç + tur başına ≈93 görüntü: bizim 100+100 rejimimizin neredeyse aynısı. PPAL'i (kodumuzda var) RS'ye karşı 6 tohumla, güven aralığıyla test ediyor ve zamansal yoğunlaşmayı ölçüyor | PPAL. nAUBC +0.0126 (anlamlı). %20'de +0.83 mAP50-95 (anlamlı değil). Kutu bütçesinde fark anlamlı değil |
| 2 | **B1** — Avena et al. 2026, SHIFT | YOLO11, gereksiz tekrarı yüksek sürüş videoları, %1 gibi çok düşük bütçe, eğitimsiz seçim (soğuk başlangıç yok). Tek atışlık seçim; tur tabanlı AL değil, ama ilk 100 kareyi seçmek için doğrudan uygulanabilir | SHIFT. %1'de +9.1, %33'te +6.5 mAP50-95 (Tablo 2) |
| 3 | **A2** — Bae et al. 2024, MaxHerding | YOLOv5, 200'lük adımlar, düşük bütçe. TypiClust'ın RS'yi geçemediğini gösteriyor; bizim gözlemimizle aynı | MaxHerding, +0.8–1.7 mAP50-95 (Tablo 1) |
| 4 | **B3** — Na & De-Silva 2023 | Tek video, eşit aralıklı 10 kareyle başlıyor, her turda 10 kare ekliyor. Komşu kareleri bastıran ağırlık eğrisi var | S1. %70 mAP için %40 daha az etiket (mAP farkı sayısı yok) |
| 5 | **B2** — Zolfaghari Bengar et al. 2019 | Videoda tespit için AL; ardışık kare tekrarını açıkça ele alıyor. Zamansal temsilli RS (Random+R) güçlü bir baseline | Temporal Coherence; Random+R'ye göre +2.1 / +0.9 puan |
| 6 | **B4** — Haussmann et al. 2020 | Sürüş videosu kareleri; top-N belirsizliğin aynı diziden kareler topladığını gösteriyor; çeşitlilik eklenince kazanç geliyor. Bütçe bizimkinden çok büyük | MI + çeşitlilik; +3.1–4.0 wMAP (Tablo IV) |
| 7 | **A3** — Brust et al. 2018 | YOLO ile ilk AL çalışması, 50–250 örneklik küçük adımlar | Sum(+w); +1.9 (100), +2.4 (250) |
| 8 | **B5** — Schmidt & Günnemann 2023 | Ardışık kare akışında RS'nin ikinci en iyi olduğunu ve bunun tekrara bağlandığını gösteriyor (sınıflandırma görevi) | TPL; mAP yok |
| 9 | **C1** — PPAL (CVPR 2024) | Kodumuzdaki yöntemin kaynağı. RetinaNet + VOC'deki büyük kazanç (+6–8.6), A1'de YOLOv8n + video verisinde +0.8–2.1'e iniyor | PPAL |

**Kaynaklardan çıkan uygulanabilir fikirler (yalnız makalelerin gösterdikleri)**
- **Zamansal bastırma.** Seçilen karelerin komşularının seçilmesini engellemek (B3 ağırlık eğrisi). A1'de aktif yöntemlerin başlıca sorununun komşu kareleri birlikte seçmek olduğu görüldü.
- **Görsel değişime göre paylaştırma + gömme çeşitliliği.** SHIFT bunu eğitimsiz yapıyor ve RS/UFS'yi açık farkla geçiyor (B1).
- **Değerlendirme.** Sonuçları kutu sayısıyla da raporlamak ve en az birkaç tohumla güven aralığı vermek (A1). Aksi halde "rastgeleyi geçti" sonucu kutu yanlılığından gelebilir.
- **Soğuk başlangıç.** TypiClust yerine MaxHerding tipi yumuşak kapsama denenebilir (A2).

## Bulunamayan / doğrulanamayanlar
- **"ALFREDO"** ve **"TCAL"** adlı, video veya tespit AL'ine ait bir yöntem aramalarda bulunamadı. Bu adlarla makale girilmedi.
- **Lightly'nin YOLOv8 Lincolnbeet blog yazısı** açıldığında farklı içerik döndü (somon kusuru vaka çalışması). Sayılar doğrulanamadığı için listeye alınmadı.
- **Yoon & Choi 2023 (B6):** CVF sayfası 403 verdi, mlanthology zaman aşımına uğradı. Bilgiler arama özetinden ve B1'deki atıftan.
- **Bae et al. 2024:** ECCV yayın yeri arXiv sayfasında görülmedi.
- **Brust et al. 2018:** arXiv sayfasında yayın yeri yok.
