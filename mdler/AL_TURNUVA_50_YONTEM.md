# Aktif Öğrenme Turnuvası — 50 Yöntem, Literatür Sıralaması ve RTX 5070 Eğitim Planı

Tarih: 2026-11-09 · Kaynak: 5 araştırma ajanı, ~95 makale tarandı (ayrıntılar `mdler/al_literatur/c1…c5_*.md`).
Bu dosya `AL_TURNUVA_PLANI.md`'nin (2026-11-07 taslağı) yerini alan güncel plandır.

## 0. Önce dürüst özet (okumadan geçme)

1. **Literatürde tek turda "+100 kare" ile %70 → %80–90 sıçraması yapan bir seçim yöntemi YOK.** Doğrulanmış
   kazançlar tespitte tipik olarak rastgeleye göre **+1 ile +3 mAP**; en iyi raporlar +5 ile +9 mAP, ama bunların
   çoğu ya çok farklı ortamda (RetinaNet, %7,5 etiket) ya da kazancın bir kısmı seçimden değil **etiketsiz veriyle
   eğitimden** (yarı-denetimli / sahte etiket) geliyor.
2. **Bize en yakın makale (Le ve ark. 2026, YOLOv8n + video kareleri + ~100'lük turlar):** en iyi yöntem PPAL rastgeleyi
   +0,83 mAP50-95 geçti ve **güven aralığı sıfırı içeriyor** — yani bizim gördüğümüzün aynısı. Kodumuz büyük olasılıkla
   bozuk değil; video karelerinde rastgele gerçekten güçlü.
3. **Ölçülmüş en büyük kaldıraç:** etiketsiz karelerin sahte etiketle eğitime katılması (Active Teacher, COCO %5:
   denetimli 18,5 → yarı-denetimli 28,3 → +aktif seçim 30,1). Bu yüzden turnuvaya **"seçim + sahte etiket" kolu** eklendi (Bölüm 4).
4. **Video için en umut verici seçim fikri SHIFT (2026):** eğitimsiz; kareleri görsel değişime (SSIM) göre paylaştırıp
   çeşitlilik zorluyor; YOLO11X ile %1 bütçede rastgeleye **+9,1 mAP50-95**. Bizim veriye en çok bu benziyor.
5. Sıralamadaki sayılar **farklı veri/model/bütçeden** geliyor; doğrudan karşılaştırılamaz. Sıralama "makalesinde ne kadar
   iyi görünmüş" sırasıdır — bizim veride kazanan **ancak turnuvayla** belli olur.

## 1. Bize birebir/en yakın örtüşen makaleler

| # | Makale | Neden yakın | Bulgu |
|---|---|---|---|
| 1 | Le ve ark. 2026, IJACSA — *A Controlled Benchmark of AL Strategies for Class-Imbalanced Waste Detection on SortWaste with YOLO* ([PDF](https://thesai.org/Downloads/Volume17No10/Paper_123-A_Controlled_Benchmark_of_Active_Learning_Strategies.pdf)) | YOLOv8n, video kareleri, 185 başlangıç + ~93/tur, 6 tekrar | PPAL vs rastgele: +0,83 mAP50-95, GA sıfırı içeriyor; AL yöntemleri komşu kareleri 2,5–3,3 kat fazla ve %24 fazla kutulu kare seçiyor |
| 2 | Avena ve ark. 2026, CVPRW — SHIFT, *Which Frames Matter?* ([PDF](https://www.gta.ufrj.br/ftp/gta/TechReports/ASC26.pdf)) | YOLO11, neredeyse aynı ardışık kareler, çok düşük bütçe | %1'de 28,9 vs rastgele 19,8 (+9,1); %33'te +6,5 (Tablo 2) |
| 3 | Bae ve ark. 2024, ECCV — MaxHerding ([arXiv 2407.12212](https://arxiv.org/abs/2407.12212)) | YOLOv5, VOC, 200→1000 etiket (bizim ölçek) | MaxHerding +0,8…+1,7; **TypiClust ve CoreSet rastgelenin altında** (Ek D Tablo 1) |
| 4 | Brust ve ark. 2019, VISAPP ([arXiv 1809.09875](https://arxiv.org/abs/1809.09875)) | YOLO + tam olarak +100 örnek | Toplam (Sum) belirsizlik +1,9 (100 örnek), +2,4 (250) |
| 5 | Na & De-Silva 2023 ([arXiv 2303.12760](https://arxiv.org/abs/2303.12760)) | Tek videodan 10'ar kare ekleme | Komşu kareleri bastıran "ağırlık eğrisi" ile %70 mAP'e %40 daha az etiketle |
| 6 | Zolfaghari Bengar ve ark. 2019, ICCVW ([arXiv 1908.11757](https://arxiv.org/abs/1908.11757)) | Video tespitinde AL | Zamansal tutarlılık +2,1 / +0,9 |

**YOLO + düşük bütçe + ardışık kare tekrarı** üçünü birlikte inceleyen ve **sahte etiketi de** deneyen makale bulunamadı → bizim turnuva bu boşluğu dolduruyor (yayın fırsatı).

## 2. 50 yöntem — makalelerdeki başarıya göre sıralı

**Sütunlar:** Kazanç = makalede rastgeleye göre mAP/doğruluk puanı farkı (kaynağı `c*.md` dosyalarında tablo numarasıyla).
**Kanıt:** T = nesne tespitinde ölçülmüş · S = yalnız sınıflandırmada · ? = sayı doğrulanamadı.
**Anahtar** = `al_turnuva/kos.py` içindeki adı · **Durum:** ✅ 1. partide hazır · 🔜 2. parti (kolay) · 🔶 ağır/opsiyonel · ⛔ YOLO yapısını değiştirir.

### 2a. Tespitte ölçülmüş kazanç (en güçlü kanıt)
| Sıra | Yöntem (yıl, yer) | Kazanç | Ortam | Kanıt | YOLO uyarlama | Anahtar / Durum |
|---|---|---|---|---|---|---|
| 1 | PPAL – DCUS+CCMS (CVPR 2024) | **+9,3** (%7,5), +8,6 (%10) | VOC, RetinaNet; YOLO-video'da yalnız +0,83 (Le 2026) | T | orta | `dcus_ppal` ✅ (DCUS + DINO çeşitlilik) |
| 2 | SHIFT (CVPRW 2026) | **+9,1** mAP50-95 (%1) | Sürüş videosu, YOLO11X | T | kolay, eğitimsiz | `shift` 🔜 |
| 3 | MI-AOD (CVPR 2021) | +7,99 (%10) | VOC, RetinaNet — kazancın bir kısmı etiketsiz eğitimden | T | zor | ⛔ (sahte etiket kolu ile kısmen) |
| 4 | Elezi tutarlılık + sahte etiket (CVPR 2022) | +6,72 | VOC07+12, SSD (YD dahil) | T | orta | `cevirme_tutarliligi` + sahte etiket kolu |
| 5 | ComPAS / Box-Level (CVPR 2023) | +5,63 COCO, +4,0 VOC | Faster R-CNN, kutu bütçesi | T | orta | `compas` 🔜 (TTA komitesi + kolay kutulara sahte etiket) |
| 6 | ALMDN (ICCV 2021) | +4,81 (VOC07'de yalnız +1,19) | SSD | T | zor (MDN başlık) | ⛔ |
| 7 | HUALE (BigData 2023) | +4,53 ort. | Faster R-CNN, yeni kayıp | T | zor | ⛔ |
| 8 | PAL – Portable AL (CVPR 2026) | +4,5 BDD; **YOLO11s COCO +1,5** | YOLO11s, RetinaNet | T | kolay (yalnız çıktı) | `pal` 🔜 |
| 9 | BoxAL – epistemik kesinlik (2024) | +4,2 | Faster R-CNN, balık | T | orta | `tta_bald` ✅ (yaklaşık) |
| 10 | QBC – katman komitesi (BMVC 2018) | +3,46 | SSD300 | T | orta | `komite_checkpoint` ✅ (yaklaşık) |
| 11 | Topluluk MI (Haussmann, IV 2020) | +3,2 wMAP | 6 modelli topluluk, 2M kare | T | orta, pahalı | `topluluk_mi` 🔶 (3 seed modeli) |
| 12 | CALD (CVPRW 2022) | +2,9 VOC07 ort., +0,8 COCO | Faster R-CNN | T | **kolay** | `cevirme_tutarliligi` ✅ |
| 13 | Konum-farkında LS+C (Kao 2018) | +2,4 / +2,1 | Faster R-CNN | T | kolay | `olcek_tutarliligi` ✅ |
| 14 | Learning Loss (CVPR 2019) | +2,21 (kutu bütçesinde rastgelenin altı) | SSD | T | zor (ek modül) | ⛔ |
| 15 | Zamansal tutarlılık (ICCVW 2019) | +2,1 / +0,9 | Video, Faster R-CNN | T | orta (izleme) | `zaman_tutarlilik` 🔜 |
| 16 | Brust – Sum/Max belirsizlik (VISAPP 2019) | +1,9 (100 örnek) | **YOLO** | T | kolay | `entropi_toplam`, `marj` ✅ |
| 17 | Active Teacher (CVPR 2022) | +1,8 seçim; **+9,8 yarı-denetim** | COCO %5 | T | orta | sahte etiket kolu 🔶 |
| 18 | MaxHerding (ECCV 2024) | +0,8…+1,7 mAP50-95 | **YOLOv5, VOC 200–1000** | T | kolay | `maxherding` 🔜 |
| 19 | MC-dropout + ortalama entropi | +1,6 VOC, +1,5 COCO | Faster R-CNN | T | orta (YOLO'da dropout yok → TTA) | `tta_bald` ✅ |
| 20 | EBAL – ENMS + DivProto (CVPR 2022) | +1,33 **YOLOv5** COCO; +1,25 R50 | YOLOv5, Faster R-CNN | T | kolay | `ebal` 🔜 |
| 21 | Ortalama entropi (Gashi 2024 kıyas) | +1,31 | VOC07+12, SSD | T | kolay | `entropi_ort` ✅ |
| 22 | Üretken doğrulama (arXiv 2026) | ~+1 (tabanlara göre) | COCO | T | zor (difüzyon) | 🔶 |
| 23 | Sınıf prototip uzaklığı (arXiv 2026) | +1,08 (sınıf olasılığına göre) | — | T | orta | `prototip` 🔜 |
| 24 | Ağırlık eğrisi – komşu bastırma (Na 2023) | %40 daha az etiket | Video, Faster R-CNN | T | kolay | `komsu_bastir` 🔜 (her yönteme sarmalayıcı) |
| 25 | BALD (Gashi 2024) | +0,26 | VOC07+12 | T | orta | `tta_bald` ✅ |
| 26 | OFDS – temel model seçimi (2024) | ≈0 (dengeli VOC); dengesizde + | Grounding DINO+SAM2 | T | kolay | `ofds_dino` 🔜 |
| 27 | MC-dropout tek başına (Haussmann) | **−1,38** | — | T | — | ölçüt dışı (uyarı örneği) |
| 28 | CoreSet (ICLR 2018) | 0 … **−1,4** (YOLOv5 VOC) | YOLOv5 | T | kolay | `coreset_yolo`, `coreset_dino` ✅ |
| 29 | TypiClust (ICML 2022) | +0,2 … **−2,2** (YOLOv5 VOC) | YOLOv5 | T | kolay | `typiclust_dino` ✅ |

### 2b. Yalnız sınıflandırmada düşük bütçe kanıtı (tespitte denenmemiş)
| Sıra | Yöntem | Kazanç | Ortam | Kanıt | YOLO uyarlama | Anahtar / Durum |
|---|---|---|---|---|---|---|
| 30 | BiLAF (NeurIPS 2024) | +16,9 | CIFAR-100 %1, DINO | S | kolay (gömme) | `bilaf` 🔜 |
| 31 | ActiveFT (CVPR 2023) | +11,2 / +7,7 | CIFAR %1 / %0,5 | S | kolay | `activeft` 🔜 |
| 32 | Uncertainty Herding (ICLR 2025) | +11,2 ImageNet, +5,5 C10 | düşük bütçe ort. | S | orta | `uherding` 🔜 |
| 33 | ALFA-Mix (CVPR 2022) | +11,0 (C100 %2, DINO) | | S | orta | 🔶 |
| 34 | USL / USL-T (ECCV 2022) | +10,6 / +7,5 (yarı-denetimli) | CIFAR-10, 40 etiket | S | kolay (ilk 100 seçimi) | `usl` 🔜 |
| 35 | TA-VAAL (CVPR 2021) | +10,4 (C100 %2) | | S | zor | ⛔ |
| 36 | DCoM (2024) | +4,2 (200), +6,7 (1000) | CIFAR-100 | S | orta | `dcom` 🔜 |
| 37 | ProbCover (NeurIPS 2022) | +3,3 (100+100) | CIFAR-10 | S | kolay | `probcover_dino` ✅ |
| 38 | SelectAL (NeurIPS 2023) | +3,3 (100+100) | bütçeye göre strateji seçer | S | orta | 🔶 |
| 39 | Margin (Bahri 2022; Lu TMLR 2025) | çoğu kıyasta en tutarlı | sınıflandırma | S | kolay | `marj` ✅ |
| 40 | BADGE (ICLR 2020) | −0,5 (100+100) | CIFAR-10 | S | orta | `badge_yaklasik` ✅ |
| 41 | VAAL (ICCV 2019) | −1,3 | CIFAR-10 %1 | S | orta, pahalı | 🔶 |

### 2c. Sayı doğrulanamadı / rastgele raporlanmamış
| Sıra | Yöntem | Not | Anahtar / Durum |
|---|---|---|---|
| 42 | Cluster-Margin (NeurIPS 2021) | Open Images'ta bir sonraki yönteme göre %29–60 daha az etiket | `cluster_margin` ✅ |
| 43 | ALWOD (ICCV 2023) | Bütçesi bize en yakın (5×50 foto); öğretmen–öğrenci anlaşmazlığı | `alwod` 🔶 |
| 44 | KECOR (ICCV 2023) | ALMDN'in mAP'ine %38 daha az kutuyla | 🔶 |
| 45 | DropQuery / Revisiting AL (2024) | Temel model + bırakma tutarsızlığı | `dropquery` 🔜 |
| 46 | NoiseStability (AAAI 2024) | Ağırlığa gürültü → çıktı değişimi | `gurultu_kararlilik` 🔜 |
| 47 | CDAL (ECCV 2020) | Bağlamsal sınıf çeşitliliği | 🔶 |
| 48 | Park EDL + HUA (ICLR 2023) | Kanıtsal derin öğrenme | ⛔ |
| 49 | MGRAL (ICASSP 2026) | RL ile öğrenilmiş seçici | ⛔ |
| 50 | Sınıflandırma komitesi (Classification Committee) | Çoklu sınıflandırıcı başı | 🔶 |

**Bizim mevcut/özgün yöntemler** (literatür dışı, ayrıca yarışır): `aktif` (uygulama puanı), DKS, ÖTS, OSS ve aday Ö4–Ö10
(`AL_TURNUVA_PLANI.md` 4b). Klasik ölçütler: `rastgele`, `en_az_guven`, `entropi_max`, `kmeans_merkez`, `bilgi_yogunlugu`,
`sinif_dengeli_belirsizlik`, `kucuk_nesne`, `kutu_sayisi_maliyet`, `sahne_degisimi`.

## 3. Deney kuralları (literatürün önerisiyle güncellendi)

Eski plandan farklar **kalın**:
- **5 eşli tekrar (seed)**; her yöntem aynı seed'de aynı başlangıç 100 kareyi alır (Werner 2024, Ji 2023, Le 2026: 3 tekrar yanıltıcı).
- **Her tur aynı COCO ağırlığından sıfırdan yeniden eğitim** (`--yeniden`); ince ayar erken turlarda zarar veriyor (Gashi, Beck).
- Aynı epoch / optimizer / artırma; hiperparametre yalnız başlangıç kümesinde bir kez ayarlanır (Lüth 2023).
- Ölçü: mAP50-95 (ana), mAP50, sınıf başı AP; **bütçe hem foto hem kutu sayısıyla raporlanır** (AL çok kutulu kare seçme eğiliminde).
- İstatistik: eşli fark + bootstrap %95 GA + Wilcoxon, **Holm düzeltmesi**. GA sıfırı içeriyorsa "kazanç yok".
- Model seçimi sınavda **yapılmaz**; video verisinde doğrulama/sınav **sahneye göre** ayrılır (komşu kare sızıntısı yok).
- **Video kuralı:** belirsizlik yöntemlerinden önce yakın-kopya ayıklama veya `komsu_bastir` sarmalayıcı (yoksa rastgelenin altına düşüyorlar).
- En az bir ek bütçe (100+50 ve 100+200) denenir; sıralama bütçeyle değişebiliyor (Hacohen 2022).

## 4. Turnuvaya eklenen "sahte etiket" kolu (en büyük beklenen kazanç)

Her finalist yöntem iki biçimde koşar: **(a) yalnız seçim** ve **(b) seçim + sahte etiket**: seçilmeyen havuz karelerinde
modelin güveni ≥ 0,5 olan kutular sahte etiket olarak eğitime eklenir (Active Teacher / ComPAS mantığı, basit sürüm).
Literatüre göre %70'ten %80'lere yaklaşma ihtimali olan tek yön budur. Uygulamada kullanıcı onayı olmadan etikete
yazılmaz — yalnız deneyde.

## 5. RTX 5070 eğitim planı (adım adım)

Ön koşul: Python 3.11–3.12, **PyTorch CUDA 12.8+** (RTX 50 serisi eskileri tanımaz), ~30 GB boş disk.
```
pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install ultralytics scikit-learn scipy pandas pyyaml
python al_turnuva/kos.py liste            # 50 yöntem + durum
python -m pytest al_turnuva/testler -q    # GPU'suz doğruluk testleri
```

| Aşama | Komut | Veri | Kim | Ayar | Tahmini süre (RTX 5070, yolo11n) |
|---|---|---|---|---|---|
| **0 Ön eleme** | `python al_turnuva/kos.py calis --veri voc --asama 0` | VOC'tan 1000 foto alt havuz | tüm hazır yöntemler | 1 seed, 1 tur, 5 epoch | ~1–2 saat |
| **1 Eleme** | `python al_turnuva/kos.py calis --veri voc --asama 1` | VOC2007 tam (5k havuz, 4,9k sınav) | 0'ı geçen tümü + rastgele, entropi, CoreSet | **5 seed**, 100+100, 30 epoch | ~6–9 saat (1 gece) |
| **1b Sahte etiket** | `... --asama 1 --sahte-etiket --yontem <ilk 8>` | VOC2007 | ilk 8 + rastgele | 5 seed | ~3–4 saat |
| **2 Final** | `python al_turnuva/kos.py calis --veri coco --asama 2` | COCO 20k alt havuz, val2017 sınav | ilk 6 + zorunlular, (a) ve (b) kolu | 5 seed, 3 tur, 50 epoch; model ImageNet omurgası (`yolo11n.yaml` + `yolo11n-cls.pt`) — COCO ağırlığı COCO'da sızıntı olur | ~10–12 saat |
| **3 Bizim veri** | `python al_turnuva/kos.py calis --veri yerel --kaynak <klasör> --asama 1` | testt3 **kopyası** (salt okunur kaynak) | ilk 3 + rastgele | 5 seed, sahneye göre sınav | ~2–4 saat |
| Analiz | `python al_turnuva/kos.py analiz --veri voc` | | | | dakikalar |

Her komut kaldığı yerden devam eder (elektrik/Ctrl+C sonrası aynı komut). Sonuçlar `sonuclar/<veri>/…` ve `ozet.md`.

**Önerilen sıra:** Gece 1 → Aşama 0 + 1. Sabah `analiz` → ilk 8 belli olur. Gece 2 → 1b + Aşama 3 (bizim veri).
Gece 3 → Aşama 2 (COCO, isteğe bağlı; Colab A100 de olur).

## 6. Önerilerim

1. **Önce SHIFT + `komsu_bastir` + sahte etiket kolunu kodlat.** Literatüre göre bizim veride fark yaratma ihtimali en yüksek üçlü bunlar; 2. partideki diğerlerinden önce gelsin.
2. **Hedefi yeniden çerçevele:** "100 kareyle %70→%90" yerine "aynı mAP'e rastgeleden yüzde kaç daha az etiketle" (etiket tasarrufu) ölç. Literatürdeki gerçekçi kazanç %20–40 etiket tasarrufu.
3. **Uygulamaya taşınacak öneri:** Kazanan seçim yöntemi + model ön etiketi (zaten var) birlikte kullanılsın; kullanıcı yalnız düzeltir. Etiketleme emeğini asıl düşüren budur.
4. ⛔ işaretli yöntemler (MI-AOD, Learning Loss, ALMDN, HUALE, EDL) YOLO'nun yapısını değiştirir; uygulamadaki modelle aynı koşulu bozduğu için turnuvaya alınmadı, raporda gerekçeyle anılır.
