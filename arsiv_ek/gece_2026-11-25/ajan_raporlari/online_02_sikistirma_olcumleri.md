# Çevrim içi etiketleme için görüntü sıkıştırma ölçümleri

Tarih: 2026-11-25/26 gecesi. Hazırlayan: sıkıştırma-uzmanı alt ajanı.
Çalışma klasörü: `gece_2026-11-25\sikistirma_testi\` (betikler, örneklem, tüm üretilen dosyalar, csv). `D:\testt3` altına hiçbir şey yazılmadı (yalnızca okundu/kopyalandı; ölçüm sonrası 25.11 ve sonrasında değişmiş dosya olmadığı kontrol edildi).

## 0. Kısa sonuç

- Orijinal kareler 3840x2160 JPEG, ortalama **3,2 MB** (örneklemde 3.223 KB, tüm sette 3.137 KB).
- **Uzun kenar 1920, WebP q60: ortalama 313 KB (orijinalin %9,7'si).** Nesne kırpıntılarında SSIM 0,90; tespit vekilinde recall değişmedi (0,946 -> 0,946). Tek aşamalı gönderim için önerilen varsayılan.
- **Uzun kenar 1920, AVIF q45: 173 KB (%5,4)**, recall yine 0,946; nesne SSIM 0,86. Tarayıcı AVIF destekliyorsa en ucuz güvenli seçenek.
- **Uzun kenar 1280, WebP q60: 143 KB (%4,4)**: insan medyanı 31 px'e, en küçükler 10-13 px'e iner; recall 0,887'ye düşer (-6 puan), en küçük %25 insanlarda 0,89 -> 0,63. Yalnız önizleme olarak, yakınlaştırmada tam çözünürlüklü karo ile birlikte kullanılmalı (kare başına toplam ~200-300 KB).
- 960 ve 640 px yalnızca küçük resim/gezinme içindir; etiketleme için güvenli değildir.
- Bu veri setinde "çok küçük nesne" yok: orijinalde en küçük kutu 30 px, %10'luk 70 px, medyan 96 px (uzun kenar). Küçülme sorunu, kareyi küçülttüğümüzde başlar.

## 1. Yöntem

| Adım | Betik | Çıktı |
|---|---|---|
| Veri seti özeti + örneklem | `sikistirma_testi\01_veri_ozeti.py` | `csv\veri_ozeti.json`, `csv\tum_kutular.csv`, `ornek\` |
| Sıkıştırma ızgarası + PSNR/SSIM | `02_izgara.py` | `cikti\<varyant>\*`, `csv\parca\*.json` |
| Özet tablolar | `03_ozetle.py` | `csv\ozet_varyant.csv`, `csv\kare_duzeyi_ham.csv`, `csv\nesne_duzeyi_ham.csv`, `csv\nesne_dilim_ozet.csv`, `csv\tablolar.md` |
| Karolar (iki aşama) | `04_karolar.py` | `cikti\karo_512_webp80\`, `csv\karolar.csv`, `csv\karo_ozet.json` |
| Tespit vekili | `05_tespit.py` | `csv\tespit_ham.csv`, `csv\tespit_ozet.csv` |
| Kontak föyleri | `06_kontak_foyu.py` | `karsilastirma\*.png` |

- Örneklem: etiketi boş olmayan 968 kareden `random.seed(20261125)` ile 40 kare (186 kutu: 140 insan, 46 taşıt).
- Küçültme: Pillow LANCZOS. Kodlama: Pillow 13; JPEG (optimize + progressive, 4:2:0), WebP (method=4 varsayılan), AVIF (speed=6 varsayılan). Kodlama süresi yalnızca kodlayıcı çağrısıdır (bellek içi); küçültme süresi ayrı sütundadır.
- Kalite: sıkıştırılmış dosya çözülür, gerekirse bikübik ile 3840x2160'a geri büyütülür, orijinal JPEG ile parlaklık (Y) kanalında karşılaştırılır. SSIM: 11x11 Gauss pencere, sigma 1,5 (numpy/opencv ile elle hesaplandı; scikit-image kurulmadı). Referans, kayıpsız bir kaynak değil orijinal JPEG'in kendisidir.
- Nesne düzeyi: her etiket kutusu, her kenardan %25 (en az 6 px) payla kırpılır; o bölgede PSNR ve SSIM haritası ortalaması alınır. "Kalan piksel" = kutunun uzun kenarı x ölçek.
- Süreler tek ölçümdür; makinede (i5-12450HX, 7,7 GB RAM) aynı anda başka testler de çalışıyordu. Süreleri kabaca +-%20 belirsiz sayın.

## 2. Veri seti özeti (ölçüldü, 1.141 karenin tamamı)

| Özellik | Değer |
|---|---|
| Görüntü sayısı | 1.141 JPEG (968'i etiketli, 173'ünün etiket dosyası boş) |
| Çözünürlük | tamamı 3840x2160 |
| Dosya boyutu | ortalama 3.137 KB; medyan 3.188 KB; %10: 2.408 KB; %90: 3.675 KB; en küçük 1.593 KB; en büyük 4.006 KB; toplam 3,41 GB |
| Sınıflar | `insan` (3.589 kutu), `tasit` (820 kutu); toplam 4.409 kutu |
| Kare başına kutu | medyan 4, %90: 8, en çok 11 |

Kutu boyutları (orijinal 3840x2160 pikselinde):

| Grup | Genişlik medyan | Yükseklik medyan | Uzun kenar %10 | Uzun kenar medyan | Uzun kenar en küçük |
|---|---|---|---|---|---|
| insan | 84 px | 76 px | 67 px | 91 px | 30 px |
| taşıt | 210 px | 453 px | 316 px | 453 px | 95 px |
| tümü | 90 px (%10: 61) | 81 px (%10: 52) | 70 px | 96 px | 30 px |

Uzun kenara göre dilimler (tüm set): <16 px: 0; 16-32 px: 2; 32-64 px: 220 (%5); >=64 px: 4.187 (%95).
En küçük beş kutu: 30x30, 28x31, 39x21, 40x30, 40x31 px (hepsi insan). Liste: `csv\veri_ozeti.json` -> `en_kucuk_15`.

Küçültme sonrası insan kutusunun kaç piksel kaldığı (hesap: ölçek x ölçülen boyut):

| Uzun kenar | Ölçek | İnsan medyan | İnsan %10 | En küçük kutu |
|---|---|---|---|---|
| 3840 | 1,00 | 91 px | 67 px | 30 px |
| 2560 | 0,67 | 61 px | 45 px | 20 px |
| 1920 | 0,50 | 46 px | 34 px | 15 px |
| 1280 | 0,33 | 30 px | 22 px | 10 px |
| 960 | 0,25 | 23 px | 17 px | 8 px |
| 640 | 0,17 | 15 px | 11 px | 5 px |

## 3. ÖLÇÜLENLER

### 3.1 Tam ızgara (40 kare; kayıpsız satırlar 10 kare)

Ham veri: [ozet_varyant.csv](../sikistirma_testi/csv/ozet_varyant.csv), kare başına: [kare_duzeyi_ham.csv](../sikistirma_testi/csv/kare_duzeyi_ham.csv).
Varyant adı: `bicim_uzunkenar_qKalite`. "Orijinale oran" = aynı karelerin toplam baytı / orijinal toplam bayt. "Çözme ms" Pillow ile bu CPU'da ölçülmüştür, tarayıcı değildir.

| Varyant | n | Ort. KB | Medyan KB | Orijinale oran | Kodlama ms (ort/medyan) | Kucultme ms | Cozme ms (Pillow) | Kare PSNR dB | Kare SSIM | Nesne PSNR dB | Nesne SSIM (ort / %10) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orijinal | 40 | 3,223 | 3,244 | %100.0 | 0 / 0 | 0 | 0 | - | - | - | - |
| jpeg_orij_q85 | 40 | 1,740 | 1,755 | %54.0 | 150 / 139 | 0 | 116 | 39.56 | 0.980 | 40.97 | 0.983 / 0.978 |
| jpeg_orij_q70 | 40 | 1,239 | 1,246 | %38.5 | 132 / 124 | 0 | 101 | 36.23 | 0.960 | 37.49 | 0.967 / 0.957 |
| jpeg_orij_q50 | 40 | 923 | 926 | %28.7 | 113 / 103 | 0 | 91 | 34.29 | 0.940 | 35.38 | 0.952 / 0.936 |
| webp_orij_q80 | 40 | 1,263 | 1,287 | %39.2 | 1472 / 1379 | 0 | 217 | 38.33 | 0.971 | 40.20 | 0.977 / 0.968 |
| webp_orij_q60 | 40 | 871 | 873 | %27.0 | 1317 / 1228 | 0 | 200 | 35.28 | 0.947 | 37.55 | 0.964 / 0.948 |
| webp_orij_q40 | 40 | 672 | 670 | %20.9 | 1214 / 1156 | 0 | 180 | 33.47 | 0.923 | 35.82 | 0.951 / 0.926 |
| avif_orij_q60 | 40 | 947 | 978 | %29.4 | 877 / 781 | 0 | 129 | 37.04 | 0.966 | 38.83 | 0.973 / 0.965 |
| avif_orij_q45 | 40 | 536 | 539 | %16.6 | 689 / 657 | 0 | 116 | 33.32 | 0.927 | 35.31 | 0.950 / 0.927 |
| avif_orij_q30 | 40 | 277 | 276 | %8.6 | 582 / 555 | 0 | 114 | 30.06 | 0.855 | 31.93 | 0.910 / 0.861 |
| webp_orij_kayipsiz | 10 | 6,112 | 6,100 | %175.2 | 5732 / 5584 | 0 | 206 | 99.00 | 1.000 | 99.00 | 1.000 / 1.000 |
| jpeg_2560_q85 | 40 | 910 | 916 | %28.2 | 72 / 70 | 114 | 54 | 33.40 | 0.935 | 33.38 | 0.951 / 0.932 |
| jpeg_2560_q70 | 40 | 627 | 630 | %19.5 | 59 / 58 | 114 | 46 | 31.80 | 0.903 | 32.14 | 0.927 / 0.899 |
| jpeg_2560_q50 | 40 | 461 | 462 | %14.3 | 55 / 48 | 114 | 42 | 30.47 | 0.870 | 30.96 | 0.903 / 0.865 |
| webp_2560_q80 | 40 | 720 | 724 | %22.4 | 715 / 665 | 114 | 101 | 33.41 | 0.935 | 33.44 | 0.952 / 0.934 |
| webp_2560_q60 | 40 | 496 | 501 | %15.4 | 649 / 602 | 114 | 95 | 31.90 | 0.903 | 32.50 | 0.934 / 0.905 |
| webp_2560_q40 | 40 | 376 | 374 | %11.7 | 613 / 559 | 114 | 88 | 30.65 | 0.871 | 31.70 | 0.918 / 0.879 |
| avif_2560_q60 | 40 | 510 | 519 | %15.8 | 385 / 363 | 114 | 57 | 32.29 | 0.916 | 32.62 | 0.940 / 0.918 |
| avif_2560_q45 | 40 | 288 | 290 | %8.9 | 320 / 310 | 114 | 54 | 30.05 | 0.858 | 30.89 | 0.905 / 0.861 |
| avif_2560_q30 | 40 | 136 | 134 | %4.2 | 267 / 248 | 114 | 54 | 27.36 | 0.750 | 28.50 | 0.845 / 0.755 |
| jpeg_1920_q85 | 40 | 549 | 551 | %17.0 | 44 / 41 | 105 | 32 | 30.31 | 0.874 | 30.10 | 0.908 / 0.872 |
| jpeg_1920_q70 | 40 | 372 | 371 | %11.5 | 37 / 34 | 105 | 27 | 29.09 | 0.828 | 29.17 | 0.874 / 0.825 |
| jpeg_1920_q50 | 40 | 267 | 264 | %8.3 | 29 / 27 | 105 | 23 | 28.04 | 0.783 | 28.25 | 0.841 / 0.779 |
| webp_1920_q80 | 40 | 450 | 457 | %14.0 | 427 / 399 | 105 | 61 | 30.43 | 0.881 | 30.21 | 0.917 / 0.884 |
| webp_1920_q60 | 40 | 313 | 314 | %9.7 | 380 / 358 | 105 | 54 | 29.50 | 0.846 | 29.66 | 0.896 / 0.849 |
| webp_1920_q40 | 40 | 235 | 231 | %7.3 | 349 / 332 | 105 | 50 | 28.57 | 0.807 | 29.12 | 0.877 / 0.815 |
| avif_1920_q60 | 40 | 318 | 322 | %9.9 | 229 / 225 | 105 | 33 | 29.56 | 0.850 | 29.59 | 0.898 / 0.853 |
| avif_1920_q45 | 40 | 173 | 173 | %5.4 | 193 / 188 | 105 | 31 | 27.87 | 0.776 | 28.33 | 0.855 / 0.785 |
| avif_1920_q30 | 40 | 76 | 74 | %2.4 | 152 / 149 | 105 | 30 | 25.74 | 0.655 | 26.35 | 0.784 / 0.668 |
| webp_1920_q60_m6 | 40 | 293 | 293 | %9.1 | 616 / 594 | 105 | 54 | 29.29 | 0.836 | 29.54 | 0.892 / 0.842 |
| webp_1920_kayipsiz | 10 | 2,250 | 2,261 | %64.5 | 1285 / 1217 | 89 | 60 | 31.09 | 0.910 | 29.87 | 0.938 / 0.911 |
| jpeg_1280_q85 | 40 | 250 | 247 | %7.8 | 19 / 18 | 83 | 14 | 26.94 | 0.735 | 26.34 | 0.809 / 0.735 |
| jpeg_1280_q70 | 40 | 165 | 163 | %5.1 | 16 / 15 | 83 | 12 | 26.18 | 0.682 | 25.75 | 0.767 / 0.670 |
| jpeg_1280_q50 | 40 | 116 | 115 | %3.6 | 12 / 12 | 83 | 10 | 25.52 | 0.637 | 25.11 | 0.731 / 0.625 |
| webp_1280_q80 | 40 | 207 | 205 | %6.4 | 193 / 180 | 83 | 27 | 27.04 | 0.748 | 26.43 | 0.824 / 0.747 |
| webp_1280_q60 | 40 | 143 | 140 | %4.4 | 175 / 161 | 83 | 25 | 26.54 | 0.715 | 26.12 | 0.803 / 0.708 |
| webp_1280_q40 | 40 | 106 | 101 | %3.3 | 167 / 154 | 83 | 23 | 25.98 | 0.678 | 25.80 | 0.784 / 0.675 |
| avif_1280_q60 | 40 | 148 | 147 | %4.6 | 132 / 125 | 83 | 18 | 26.54 | 0.710 | 26.05 | 0.800 / 0.708 |
| avif_1280_q45 | 40 | 76 | 74 | %2.4 | 108 / 103 | 83 | 17 | 25.48 | 0.637 | 25.25 | 0.756 / 0.623 |
| avif_1280_q30 | 40 | 31 | 31 | %1.0 | 85 / 80 | 83 | 16 | 24.15 | 0.544 | 23.88 | 0.693 / 0.522 |
| webp_1280_q60_m6 | 40 | 134 | 129 | %4.1 | 289 / 276 | 83 | 24 | 26.40 | 0.702 | 26.05 | 0.797 / 0.694 |
| avif_1280_q45_s2 | 40 | 79 | 77 | %2.5 | 2025 / 1874 | 83 | 20 | 25.59 | 0.642 | 25.36 | 0.763 / 0.634 |
| jpeg_960_q85 | 40 | 140 | 138 | %4.3 | 17 / 11 | 77 | 8 | 25.34 | 0.628 | 24.37 | 0.725 / 0.617 |
| jpeg_960_q70 | 40 | 91 | 91 | %2.8 | 9 / 8 | 77 | 7 | 24.81 | 0.585 | 23.92 | 0.687 / 0.562 |
| jpeg_960_q50 | 40 | 63 | 64 | %2.0 | 7 / 7 | 77 | 6 | 24.37 | 0.553 | 23.41 | 0.656 / 0.523 |
| webp_960_q80 | 40 | 114 | 113 | %3.5 | 107 / 102 | 77 | 15 | 25.42 | 0.640 | 24.43 | 0.741 / 0.633 |
| webp_960_q60 | 40 | 78 | 75 | %2.4 | 98 / 92 | 77 | 14 | 25.06 | 0.614 | 24.20 | 0.723 / 0.603 |
| webp_960_q40 | 40 | 57 | 54 | %1.8 | 90 / 83 | 77 | 13 | 24.66 | 0.585 | 23.96 | 0.707 / 0.584 |
| avif_960_q60 | 40 | 82 | 81 | %2.6 | 118 / 106 | 77 | 13 | 25.09 | 0.608 | 24.17 | 0.721 / 0.595 |
| avif_960_q45 | 40 | 41 | 40 | %1.3 | 96 / 88 | 77 | 12 | 24.34 | 0.554 | 23.57 | 0.685 / 0.535 |
| avif_960_q30 | 40 | 17 | 17 | %0.5 | 75 / 68 | 77 | 10 | 23.42 | 0.497 | 22.48 | 0.635 / 0.453 |
| jpeg_640_q85 | 40 | 60 | 60 | %1.9 | 6 / 5 | 65 | 3 | 23.91 | 0.524 | 22.27 | 0.628 / 0.477 |
| jpeg_640_q70 | 40 | 39 | 39 | %1.2 | 4 / 4 | 65 | 3 | 23.59 | 0.502 | 21.94 | 0.601 / 0.441 |
| jpeg_640_q50 | 40 | 28 | 28 | %0.9 | 3 / 3 | 65 | 3 | 23.33 | 0.488 | 21.55 | 0.581 / 0.412 |
| webp_640_q80 | 40 | 48 | 47 | %1.5 | 49 / 46 | 65 | 7 | 23.96 | 0.532 | 22.30 | 0.639 / 0.483 |
| webp_640_q60 | 40 | 32 | 32 | %1.0 | 44 / 41 | 65 | 6 | 23.71 | 0.517 | 22.14 | 0.628 / 0.463 |
| webp_640_q40 | 40 | 23 | 22 | %0.7 | 39 / 36 | 65 | 5 | 23.44 | 0.502 | 21.96 | 0.618 / 0.434 |
| avif_640_q60 | 40 | 35 | 34 | %1.1 | 81 / 74 | 65 | 8 | 23.76 | 0.515 | 22.15 | 0.628 / 0.464 |
| avif_640_q45 | 40 | 18 | 17 | %0.5 | 66 / 60 | 65 | 7 | 23.31 | 0.490 | 21.73 | 0.607 / 0.420 |
| avif_640_q30 | 40 | 8 | 8 | %0.2 | 54 / 48 | 65 | 6 | 22.71 | 0.466 | 20.86 | 0.577 / 0.382 |

Bu tablodan çıkanlar:
- Aynı çözünürlükte AVIF q45, WebP q60'ın yaklaşık %55-60'ı kadar yer tutar; nesne SSIM'i 0,02-0,05 daha düşüktür. AVIF q60 ile WebP q60 hem boyutta hem kalitede hemen hemen aynıdır.
- AVIF (speed=6) bu makinede WebP'den hızlı kodlandı (1920'de 193-229 ms'ye karşı 349-427 ms). JPEG açık ara en hızlısı (1920'de 29-44 ms) ama aynı kalitede %15-20 daha büyük.
- `webp method=6`: dosya %6 küçülür, kodlama %60-65 uzar (1920: 380 -> 616 ms). Değmez.
- `avif speed=2`: kodlama 19 kat uzar (108 -> 2.025 ms), dosya küçülmez (76 -> 79 KB), kalite farkı ihmal edilebilir. Değmez.
- WebP kayıpsız, 4K'da orijinal JPEG'den büyük çıkar (6,1 MB, %175). Anlamsız.
- Orijinal çözünürlükte yeniden kodlama (WebP q80: 1.263 KB, %39; AVIF q45: 536 KB, %17) nesne SSIM'ini 0,95-0,98'de tutar.

### 3.2 Nesne düzeyi kalite, kalan piksel dilimine göre

Hücre biçimi: `SSIM / PSNR dB (n kutu)`. Dilim, nesnenin GÖNDERİLEN görüntüdeki uzun kenarıdır. Ham veri: [nesne_duzeyi_ham.csv](../sikistirma_testi/csv/nesne_duzeyi_ham.csv), özet: [nesne_dilim_ozet.csv](../sikistirma_testi/csv/nesne_dilim_ozet.csv).

| Varyant | insan medyan px | en kucuk px | <16 px | 16-32 px | 32-64 px | >=64 px |
|---|---|---|---|---|---|---|
| jpeg_orij_q85 | 92 | 39 | - | - | 0.985 / 40.5 (n=7) | 0.983 / 41.0 (n=179) |
| jpeg_orij_q70 | 92 | 39 | - | - | 0.970 / 37.0 (n=7) | 0.967 / 37.5 (n=179) |
| jpeg_orij_q50 | 92 | 39 | - | - | 0.956 / 35.0 (n=7) | 0.951 / 35.4 (n=179) |
| webp_orij_q80 | 92 | 39 | - | - | 0.979 / 39.4 (n=7) | 0.977 / 40.2 (n=179) |
| webp_orij_q60 | 92 | 39 | - | - | 0.965 / 36.7 (n=7) | 0.964 / 37.6 (n=179) |
| webp_orij_q40 | 92 | 39 | - | - | 0.953 / 34.9 (n=7) | 0.951 / 35.9 (n=179) |
| avif_orij_q60 | 92 | 39 | - | - | 0.975 / 38.1 (n=7) | 0.973 / 38.9 (n=179) |
| avif_orij_q45 | 92 | 39 | - | - | 0.950 / 34.4 (n=7) | 0.950 / 35.3 (n=179) |
| avif_orij_q30 | 92 | 39 | - | - | 0.905 / 30.9 (n=7) | 0.910 / 32.0 (n=179) |
| webp_orij_kayipsiz | 92 | 57 | - | - | 1.000 / 99.0 (n=2) | 1.000 / 99.0 (n=42) |
| jpeg_2560_q85 | 62 | 26 | - | 0.954 / 32.0 (n=2) | 0.946 / 32.4 (n=78) | 0.954 / 34.1 (n=106) |
| jpeg_2560_q70 | 62 | 26 | - | 0.927 / 30.4 (n=2) | 0.919 / 31.1 (n=78) | 0.933 / 32.9 (n=106) |
| jpeg_2560_q50 | 62 | 26 | - | 0.897 / 28.8 (n=2) | 0.891 / 29.9 (n=78) | 0.911 / 31.8 (n=106) |
| webp_2560_q80 | 62 | 26 | - | 0.959 / 32.2 (n=2) | 0.948 / 32.5 (n=78) | 0.955 / 34.1 (n=106) |
| webp_2560_q60 | 62 | 26 | - | 0.939 / 31.1 (n=2) | 0.928 / 31.6 (n=78) | 0.938 / 33.2 (n=106) |
| webp_2560_q40 | 62 | 26 | - | 0.916 / 29.9 (n=2) | 0.910 / 30.7 (n=78) | 0.925 / 32.5 (n=106) |
| avif_2560_q60 | 62 | 26 | - | 0.940 / 30.7 (n=2) | 0.933 / 31.6 (n=78) | 0.945 / 33.4 (n=106) |
| avif_2560_q45 | 62 | 26 | - | 0.890 / 28.5 (n=2) | 0.891 / 29.7 (n=78) | 0.916 / 31.8 (n=106) |
| avif_2560_q30 | 62 | 26 | - | 0.815 / 26.0 (n=2) | 0.817 / 27.2 (n=78) | 0.865 / 29.5 (n=106) |
| jpeg_1920_q85 | 46 | 19 | - | 0.911 / 30.3 (n=7) | 0.900 / 29.1 (n=129) | 0.929 / 32.5 (n=50) |
| jpeg_1920_q70 | 46 | 19 | - | 0.872 / 29.1 (n=7) | 0.861 / 28.1 (n=129) | 0.908 / 31.8 (n=50) |
| jpeg_1920_q50 | 46 | 19 | - | 0.839 / 28.1 (n=7) | 0.823 / 27.2 (n=129) | 0.888 / 31.1 (n=50) |
| webp_1920_q80 | 46 | 19 | - | 0.921 / 30.6 (n=7) | 0.911 / 29.3 (n=129) | 0.931 / 32.6 (n=50) |
| webp_1920_q60 | 46 | 19 | - | 0.902 / 29.8 (n=7) | 0.888 / 28.7 (n=129) | 0.917 / 32.1 (n=50) |
| webp_1920_q40 | 46 | 19 | - | 0.882 / 29.2 (n=7) | 0.866 / 28.1 (n=129) | 0.906 / 31.6 (n=50) |
| avif_1920_q60 | 46 | 19 | - | 0.896 / 29.6 (n=7) | 0.889 / 28.6 (n=129) | 0.921 / 32.2 (n=50) |
| avif_1920_q45 | 46 | 19 | - | 0.849 / 28.0 (n=7) | 0.839 / 27.2 (n=129) | 0.898 / 31.2 (n=50) |
| avif_1920_q30 | 46 | 19 | - | 0.757 / 25.3 (n=7) | 0.755 / 25.1 (n=129) | 0.864 / 29.6 (n=50) |
| webp_1920_q60_m6 | 46 | 19 | - | 0.898 / 29.7 (n=7) | 0.883 / 28.6 (n=129) | 0.914 / 32.0 (n=50) |
| webp_1920_kayipsiz | 46 | 29 | - | 0.942 / 30.4 (n=2) | 0.939 / 29.9 (n=40) | 0.926 / 29.6 (n=2) |
| jpeg_1280_q85 | 31 | 13 | 0.830 / 24.6 (n=2) | 0.781 / 25.4 (n=78) | 0.798 / 25.6 (n=61) | 0.871 / 29.2 (n=45) |
| jpeg_1280_q70 | 31 | 13 | 0.776 / 24.0 (n=2) | 0.730 / 24.7 (n=78) | 0.752 / 24.9 (n=61) | 0.853 / 28.8 (n=45) |
| jpeg_1280_q50 | 31 | 13 | 0.710 / 22.9 (n=2) | 0.686 / 24.0 (n=78) | 0.712 / 24.3 (n=61) | 0.835 / 28.3 (n=45) |
| webp_1280_q80 | 31 | 13 | 0.835 / 24.8 (n=2) | 0.799 / 25.5 (n=78) | 0.816 / 25.7 (n=61) | 0.877 / 29.2 (n=45) |
| webp_1280_q60 | 31 | 13 | 0.806 / 24.4 (n=2) | 0.774 / 25.1 (n=78) | 0.794 / 25.4 (n=61) | 0.866 / 29.0 (n=45) |
| webp_1280_q40 | 31 | 13 | 0.784 / 23.9 (n=2) | 0.750 / 24.8 (n=78) | 0.772 / 25.0 (n=61) | 0.858 / 28.7 (n=45) |
| avif_1280_q60 | 31 | 13 | 0.806 / 24.2 (n=2) | 0.769 / 25.0 (n=78) | 0.790 / 25.3 (n=61) | 0.867 / 28.9 (n=45) |
| avif_1280_q45 | 31 | 13 | 0.737 / 23.0 (n=2) | 0.715 / 24.1 (n=78) | 0.742 / 24.4 (n=61) | 0.849 / 28.4 (n=45) |
| avif_1280_q30 | 31 | 13 | 0.636 / 21.3 (n=2) | 0.637 / 22.7 (n=78) | 0.670 / 23.0 (n=61) | 0.822 / 27.3 (n=45) |
| webp_1280_q60_m6 | 31 | 13 | 0.811 / 24.3 (n=2) | 0.766 / 25.0 (n=78) | 0.788 / 25.3 (n=61) | 0.864 / 28.9 (n=45) |
| avif_1280_q45_s2 | 31 | 13 | 0.755 / 23.2 (n=2) | 0.722 / 24.2 (n=78) | 0.749 / 24.6 (n=61) | 0.854 / 28.5 (n=45) |
| jpeg_960_q85 | 23 | 10 | 0.702 / 24.1 (n=7) | 0.691 / 23.4 (n=129) | 0.744 / 24.4 (n=7) | 0.828 / 27.4 (n=43) |
| jpeg_960_q70 | 23 | 10 | 0.650 / 23.4 (n=7) | 0.646 / 22.9 (n=129) | 0.712 / 24.0 (n=7) | 0.813 / 27.1 (n=43) |
| jpeg_960_q50 | 23 | 10 | 0.612 / 22.8 (n=7) | 0.609 / 22.3 (n=129) | 0.686 / 23.5 (n=7) | 0.799 / 26.8 (n=43) |
| webp_960_q80 | 23 | 10 | 0.720 / 24.2 (n=7) | 0.709 / 23.4 (n=129) | 0.757 / 24.5 (n=7) | 0.834 / 27.5 (n=43) |
| webp_960_q60 | 23 | 10 | 0.697 / 23.9 (n=7) | 0.689 / 23.2 (n=129) | 0.743 / 24.3 (n=7) | 0.827 / 27.3 (n=43) |
| webp_960_q40 | 23 | 10 | 0.679 / 23.5 (n=7) | 0.670 / 22.9 (n=129) | 0.730 / 24.1 (n=7) | 0.821 / 27.1 (n=43) |
| avif_960_q60 | 23 | 10 | 0.686 / 23.7 (n=7) | 0.686 / 23.2 (n=129) | 0.741 / 24.3 (n=7) | 0.827 / 27.3 (n=43) |
| avif_960_q45 | 23 | 10 | 0.627 / 22.8 (n=7) | 0.644 / 22.5 (n=129) | 0.711 / 23.7 (n=7) | 0.813 / 26.8 (n=43) |
| avif_960_q30 | 23 | 10 | 0.565 / 21.6 (n=7) | 0.586 / 21.4 (n=129) | 0.667 / 22.6 (n=7) | 0.791 / 25.9 (n=43) |
| jpeg_640_q85 | 15 | 6 | 0.567 / 21.2 (n=80) | 0.598 / 21.5 (n=61) | 0.738 / 23.1 (n=7) | 0.782 / 25.7 (n=38) |
| jpeg_640_q70 | 15 | 6 | 0.534 / 20.8 (n=80) | 0.567 / 21.1 (n=61) | 0.725 / 22.9 (n=7) | 0.772 / 25.5 (n=38) |
| jpeg_640_q50 | 15 | 6 | 0.510 / 20.4 (n=80) | 0.545 / 20.7 (n=61) | 0.715 / 22.7 (n=7) | 0.763 / 25.2 (n=38) |
| webp_640_q80 | 15 | 6 | 0.579 / 21.2 (n=80) | 0.613 / 21.5 (n=61) | 0.744 / 23.2 (n=7) | 0.787 / 25.7 (n=38) |
| webp_640_q60 | 15 | 6 | 0.565 / 21.0 (n=80) | 0.599 / 21.3 (n=61) | 0.740 / 23.1 (n=7) | 0.783 / 25.6 (n=38) |
| webp_640_q40 | 15 | 6 | 0.552 / 20.8 (n=80) | 0.589 / 21.1 (n=61) | 0.737 / 23.0 (n=7) | 0.779 / 25.4 (n=38) |
| avif_640_q60 | 15 | 6 | 0.566 / 21.1 (n=80) | 0.601 / 21.3 (n=61) | 0.740 / 23.1 (n=7) | 0.783 / 25.6 (n=38) |
| avif_640_q45 | 15 | 6 | 0.540 / 20.6 (n=80) | 0.577 / 20.9 (n=61) | 0.732 / 22.8 (n=7) | 0.774 / 25.2 (n=38) |
| avif_640_q30 | 15 | 6 | 0.506 / 19.7 (n=80) | 0.541 / 20.0 (n=61) | 0.713 / 22.1 (n=7) | 0.760 / 24.5 (n=38) |

Okuma: kaliteyi asıl belirleyen çözünürlüktür, biçim/kalite kademesi ikinci sıradadır. Nesne SSIM'i (WebP q60) 3840: 0,96 -> 2560: 0,93 -> 1920: 0,90 -> 1280: 0,80 -> 960: 0,72 -> 640: 0,63. 16 px altına inen nesnelerde SSIM 0,51-0,58 (640 px).

### 3.3 Tespit vekili (YOLO)

- Model: `D:\testt3\testt3_egitim\20261105-231417\runs\train_1793909968\weights\best.pt` (YOLOv8n, bu veriyle imgsz=640'ta eğitilmiş; `sikistirma_testi\model\` altına kopyalanıp oradan yüklendi). CPU, conf=0,25, sınıf eşleşmeli IoU>=0,5.
- 40 kare, 186 kutu, 31 varyant, iki imgsz; toplam süre yaklaşık 7 dakika. Bir kutu = 0,54 puan; +-1-2 puanlık farklar gürültüdür.
- Örneklemin 33 karesi modelin eğitim bölümünden, 2'si val, 5'i test bölümündendir; mutlak recall iyimserdir. Val+test (42 kutu) ayrı sütunda verildi.
- `yolo11n.pt` (COCO) denenmedi; bu veriyle eğitilmiş model daha anlamlı vekil olduğu için.

Ham veri: [tespit_ham.csv](../sikistirma_testi/csv/tespit_ham.csv), özet: [tespit_ozet.csv](../sikistirma_testi/csv/tespit_ozet.csv).

| imgsz | Varyant | Recall@0.5 | Precision | Recall insan | Recall tasit | Recall (yalniz val+test) | orij <64 px | orij 64-96 | orij 96-128 | orij >=128 | en kucuk %25 insan |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1280 | orijinal | 0.543 | 0.205 | 0.4143 | 0.9348 | 0.5238 (n=42) | 0.4286 (n=7) | 0.5211 (n=71) | 0.3103 (n=58) | 0.86 (n=50) | 0.6 (n=35) |
| 1280 | jpeg_orij_q85 | 0.527 | 0.194 | 0.3929 | 0.9348 | 0.5 (n=42) | 0.4286 (n=7) | 0.507 (n=71) | 0.2759 (n=58) | 0.86 (n=50) | 0.5714 (n=35) |
| 1280 | jpeg_orij_q50 | 0.559 | 0.206 | 0.4357 | 0.9348 | 0.5476 (n=42) | 0.4286 (n=7) | 0.5634 (n=71) | 0.3103 (n=58) | 0.86 (n=50) | 0.6286 (n=35) |
| 1280 | webp_orij_q80 | 0.538 | 0.208 | 0.4071 | 0.9348 | 0.5714 (n=42) | 0.4286 (n=7) | 0.5634 (n=71) | 0.2414 (n=58) | 0.86 (n=50) | 0.6286 (n=35) |
| 1280 | webp_orij_q40 | 0.608 | 0.244 | 0.5 | 0.9348 | 0.5714 (n=42) | 0.4286 (n=7) | 0.6338 (n=71) | 0.3621 (n=58) | 0.88 (n=50) | 0.6571 (n=35) |
| 1280 | avif_orij_q45 | 0.548 | 0.221 | 0.4286 | 0.913 | 0.5714 (n=42) | 0.2857 (n=7) | 0.5775 (n=71) | 0.2931 (n=58) | 0.84 (n=50) | 0.5714 (n=35) |
| 1280 | avif_orij_q30 | 0.565 | 0.243 | 0.45 | 0.913 | 0.5476 (n=42) | 0.2857 (n=7) | 0.5634 (n=71) | 0.3448 (n=58) | 0.86 (n=50) | 0.5429 (n=35) |
| 1280 | webp_2560_q60 | 0.737 | 0.371 | 0.6714 | 0.9348 | 0.7143 (n=42) | 0.4286 (n=7) | 0.7606 (n=71) | 0.6034 (n=58) | 0.9 (n=50) | 0.7143 (n=35) |
| 1280 | jpeg_1920_q70 | 0.747 | 0.347 | 0.6857 | 0.9348 | 0.7619 (n=42) | 0.5714 (n=7) | 0.7746 (n=71) | 0.6034 (n=58) | 0.9 (n=50) | 0.7429 (n=35) |
| 1280 | webp_1920_q80 | 0.763 | 0.391 | 0.7071 | 0.9348 | 0.7619 (n=42) | 0.5714 (n=7) | 0.831 (n=71) | 0.5862 (n=58) | 0.9 (n=50) | 0.8286 (n=35) |
| 1280 | webp_1920_q60 | 0.763 | 0.406 | 0.7071 | 0.9348 | 0.7619 (n=42) | 0.4286 (n=7) | 0.8451 (n=71) | 0.569 (n=58) | 0.92 (n=50) | 0.7714 (n=35) |
| 1280 | webp_1920_q40 | 0.796 | 0.450 | 0.75 | 0.9348 | 0.7381 (n=42) | 0.4286 (n=7) | 0.8451 (n=71) | 0.6724 (n=58) | 0.92 (n=50) | 0.7429 (n=35) |
| 1280 | avif_1920_q45 | 0.737 | 0.428 | 0.6714 | 0.9348 | 0.6905 (n=42) | 0.4286 (n=7) | 0.7887 (n=71) | 0.5517 (n=58) | 0.92 (n=50) | 0.7143 (n=35) |
| 1280 | avif_1920_q30 | 0.839 | 0.589 | 0.8071 | 0.9348 | 0.8333 (n=42) | 0.4286 (n=7) | 0.8732 (n=71) | 0.7759 (n=58) | 0.92 (n=50) | 0.8 (n=35) |
| 1280 | jpeg_1280_q70 | 0.683 | 0.314 | 0.6 | 0.9348 | 0.6667 (n=42) | 0.4286 (n=7) | 0.7183 (n=71) | 0.4828 (n=58) | 0.9 (n=50) | 0.7429 (n=35) |
| 1280 | webp_1280_q80 | 0.683 | 0.322 | 0.6 | 0.9348 | 0.6905 (n=42) | 0.4286 (n=7) | 0.7042 (n=71) | 0.5 (n=58) | 0.9 (n=50) | 0.7143 (n=35) |
| 1280 | webp_1280_q60 | 0.667 | 0.323 | 0.5786 | 0.9348 | 0.619 (n=42) | 0.2857 (n=7) | 0.6901 (n=71) | 0.4828 (n=58) | 0.9 (n=50) | 0.6286 (n=35) |
| 1280 | webp_1280_q40 | 0.715 | 0.390 | 0.6429 | 0.9348 | 0.619 (n=42) | 0.2857 (n=7) | 0.8028 (n=71) | 0.5 (n=58) | 0.9 (n=50) | 0.6857 (n=35) |
| 1280 | avif_1280_q60 | 0.726 | 0.372 | 0.6643 | 0.913 | 0.7381 (n=42) | 0.4286 (n=7) | 0.8028 (n=71) | 0.5172 (n=58) | 0.9 (n=50) | 0.7429 (n=35) |
| 1280 | avif_1280_q45 | 0.801 | 0.495 | 0.75 | 0.9565 | 0.7619 (n=42) | 0.4286 (n=7) | 0.8592 (n=71) | 0.6724 (n=58) | 0.92 (n=50) | 0.8 (n=35) |
| 1280 | avif_1280_q30 | 0.796 | 0.688 | 0.7429 | 0.9565 | 0.6667 (n=42) | 0.4286 (n=7) | 0.7746 (n=71) | 0.7586 (n=58) | 0.92 (n=50) | 0.5714 (n=35) |
| 1280 | webp_960_q80 | 0.871 | 0.653 | 0.8429 | 0.9565 | 0.8095 (n=42) | 0.4286 (n=7) | 0.9155 (n=71) | 0.8276 (n=58) | 0.92 (n=50) | 0.7143 (n=35) |
| 1280 | webp_960_q60 | 0.823 | 0.718 | 0.7857 | 0.9348 | 0.8571 (n=42) | 0.2857 (n=7) | 0.8451 (n=71) | 0.7759 (n=58) | 0.92 (n=50) | 0.6571 (n=35) |
| 1280 | webp_960_q40 | 0.790 | 0.770 | 0.7357 | 0.9565 | 0.7857 (n=42) | 0.4286 (n=7) | 0.7746 (n=71) | 0.7414 (n=58) | 0.92 (n=50) | 0.6 (n=35) |
| 1280 | avif_960_q45 | 0.780 | 0.736 | 0.7357 | 0.913 | 0.7619 (n=42) | 0.2857 (n=7) | 0.7606 (n=71) | 0.7586 (n=58) | 0.9 (n=50) | 0.5143 (n=35) |
| 1280 | jpeg_640_q70 | 0.613 | 0.803 | 0.5929 | 0.6739 | 0.6429 (n=42) | 0.1429 (n=7) | 0.6056 (n=71) | 0.6379 (n=58) | 0.66 (n=50) | 0.4286 (n=35) |
| 1280 | webp_640_q80 | 0.731 | 0.782 | 0.6857 | 0.8696 | 0.7619 (n=42) | 0.2857 (n=7) | 0.6901 (n=71) | 0.7241 (n=58) | 0.86 (n=50) | 0.5714 (n=35) |
| 1280 | webp_640_q60 | 0.565 | 0.795 | 0.4786 | 0.8261 | 0.619 (n=42) | 0.1429 (n=7) | 0.4648 (n=71) | 0.5517 (n=58) | 0.78 (n=50) | 0.3429 (n=35) |
| 1280 | webp_640_q40 | 0.468 | 0.853 | 0.3571 | 0.8043 | 0.5476 (n=42) | 0.1429 (n=7) | 0.3803 (n=71) | 0.3621 (n=58) | 0.76 (n=50) | 0.3429 (n=35) |
| 1280 | avif_640_q45 | 0.575 | 0.863 | 0.4929 | 0.8261 | 0.5714 (n=42) | 0.1429 (n=7) | 0.493 (n=71) | 0.5517 (n=58) | 0.78 (n=50) | 0.3429 (n=35) |
| 1280 | avif_640_q30 | 0.344 | 0.889 | 0.2286 | 0.6957 | 0.3571 (n=42) | 0.1429 (n=7) | 0.1972 (n=71) | 0.2931 (n=58) | 0.64 (n=50) | 0.1714 (n=35) |
| 640 | orijinal | 0.946 | 0.743 | 0.9357 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9296 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8857 (n=35) |
| 640 | jpeg_orij_q85 | 0.946 | 0.746 | 0.9357 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9296 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8286 (n=35) |
| 640 | jpeg_orij_q50 | 0.957 | 0.727 | 0.95 | 0.9783 | 0.9762 (n=42) | 0.7143 (n=7) | 0.9577 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.9143 (n=35) |
| 640 | webp_orij_q80 | 0.952 | 0.756 | 0.9429 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9437 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8857 (n=35) |
| 640 | webp_orij_q40 | 0.946 | 0.752 | 0.9357 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9296 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8857 (n=35) |
| 640 | avif_orij_q45 | 0.946 | 0.730 | 0.9357 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9155 (n=71) | 0.9828 (n=58) | 0.98 (n=50) | 0.8571 (n=35) |
| 640 | avif_orij_q30 | 0.935 | 0.753 | 0.9214 | 0.9783 | 0.9286 (n=42) | 0.7143 (n=7) | 0.9014 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8 (n=35) |
| 640 | webp_2560_q60 | 0.941 | 0.795 | 0.9286 | 0.9783 | 0.9286 (n=42) | 0.7143 (n=7) | 0.9014 (n=71) | 0.9828 (n=58) | 0.98 (n=50) | 0.8286 (n=35) |
| 640 | jpeg_1920_q70 | 0.957 | 0.733 | 0.95 | 0.9783 | 0.9524 (n=42) | 0.8571 (n=7) | 0.9437 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.9143 (n=35) |
| 640 | webp_1920_q80 | 0.941 | 0.717 | 0.9286 | 0.9783 | 0.9286 (n=42) | 0.7143 (n=7) | 0.9155 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8286 (n=35) |
| 640 | webp_1920_q60 | 0.946 | 0.721 | 0.9357 | 0.9783 | 0.9286 (n=42) | 0.7143 (n=7) | 0.9437 (n=71) | 0.9655 (n=58) | 0.96 (n=50) | 0.8571 (n=35) |
| 640 | webp_1920_q40 | 0.952 | 0.750 | 0.9429 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9296 (n=71) | 0.9828 (n=58) | 0.98 (n=50) | 0.8571 (n=35) |
| 640 | avif_1920_q45 | 0.946 | 0.772 | 0.9357 | 0.9783 | 0.9524 (n=42) | 0.7143 (n=7) | 0.9296 (n=71) | 0.9828 (n=58) | 0.96 (n=50) | 0.8857 (n=35) |
| 640 | avif_1920_q30 | 0.919 | 0.822 | 0.9 | 0.9783 | 0.9048 (n=42) | 0.5714 (n=7) | 0.8732 (n=71) | 0.9655 (n=58) | 0.98 (n=50) | 0.7429 (n=35) |
| 640 | jpeg_1280_q70 | 0.903 | 0.844 | 0.8786 | 0.9783 | 0.9048 (n=42) | 0.5714 (n=7) | 0.8451 (n=71) | 0.9483 (n=58) | 0.98 (n=50) | 0.7143 (n=35) |
| 640 | webp_1280_q80 | 0.903 | 0.844 | 0.8786 | 0.9783 | 0.9048 (n=42) | 0.5714 (n=7) | 0.831 (n=71) | 0.9655 (n=58) | 0.98 (n=50) | 0.6571 (n=35) |
| 640 | webp_1280_q60 | 0.887 | 0.851 | 0.8571 | 0.9783 | 0.881 (n=42) | 0.5714 (n=7) | 0.8028 (n=71) | 0.9483 (n=58) | 0.98 (n=50) | 0.6286 (n=35) |
| 640 | webp_1280_q40 | 0.876 | 0.840 | 0.8429 | 0.9783 | 0.8333 (n=42) | 0.4286 (n=7) | 0.7746 (n=71) | 0.9655 (n=58) | 0.98 (n=50) | 0.6 (n=35) |
| 640 | avif_1280_q60 | 0.909 | 0.854 | 0.8857 | 0.9783 | 0.881 (n=42) | 0.5714 (n=7) | 0.8451 (n=71) | 0.9655 (n=58) | 0.98 (n=50) | 0.6571 (n=35) |
| 640 | avif_1280_q45 | 0.876 | 0.832 | 0.8429 | 0.9783 | 0.8571 (n=42) | 0.5714 (n=7) | 0.7746 (n=71) | 0.9483 (n=58) | 0.98 (n=50) | 0.6571 (n=35) |
| 640 | avif_1280_q30 | 0.737 | 0.835 | 0.6571 | 0.9783 | 0.7143 (n=42) | 0.5714 (n=7) | 0.5493 (n=71) | 0.7931 (n=58) | 0.96 (n=50) | 0.3429 (n=35) |
| 640 | webp_960_q80 | 0.855 | 0.859 | 0.8143 | 0.9783 | 0.7857 (n=42) | 0.5714 (n=7) | 0.7324 (n=71) | 0.931 (n=58) | 0.98 (n=50) | 0.5429 (n=35) |
| 640 | webp_960_q60 | 0.855 | 0.832 | 0.8143 | 0.9783 | 0.7857 (n=42) | 0.5714 (n=7) | 0.7324 (n=71) | 0.931 (n=58) | 0.98 (n=50) | 0.5714 (n=35) |
| 640 | webp_960_q40 | 0.769 | 0.827 | 0.7 | 0.9783 | 0.7381 (n=42) | 0.2857 (n=7) | 0.6056 (n=71) | 0.8448 (n=58) | 0.98 (n=50) | 0.3429 (n=35) |
| 640 | avif_960_q45 | 0.763 | 0.826 | 0.6929 | 0.9783 | 0.7381 (n=42) | 0.4286 (n=7) | 0.6197 (n=71) | 0.8103 (n=58) | 0.96 (n=50) | 0.4286 (n=35) |
| 640 | jpeg_640_q70 | 0.871 | 0.866 | 0.8357 | 0.9783 | 0.8333 (n=42) | 0.5714 (n=7) | 0.7606 (n=71) | 0.9483 (n=58) | 0.98 (n=50) | 0.6 (n=35) |
| 640 | webp_640_q80 | 0.892 | 0.851 | 0.8643 | 0.9783 | 0.9048 (n=42) | 0.5714 (n=7) | 0.8028 (n=71) | 0.9655 (n=58) | 0.98 (n=50) | 0.6286 (n=35) |
| 640 | webp_640_q60 | 0.839 | 0.862 | 0.7929 | 0.9783 | 0.8333 (n=42) | 0.5714 (n=7) | 0.7183 (n=71) | 0.9138 (n=58) | 0.96 (n=50) | 0.5714 (n=35) |
| 640 | webp_640_q40 | 0.715 | 0.836 | 0.6286 | 0.9783 | 0.7381 (n=42) | 0.2857 (n=7) | 0.5211 (n=71) | 0.7931 (n=58) | 0.96 (n=50) | 0.2571 (n=35) |
| 640 | avif_640_q45 | 0.699 | 0.867 | 0.6071 | 0.9783 | 0.7143 (n=42) | 0.1429 (n=7) | 0.5493 (n=71) | 0.7241 (n=58) | 0.96 (n=50) | 0.2571 (n=35) |
| 640 | avif_640_q30 | 0.446 | 0.741 | 0.3 | 0.8913 | 0.4762 (n=42) | 0.1429 (n=7) | 0.2113 (n=71) | 0.3966 (n=58) | 0.88 (n=50) | 0.0857 (n=35) |

Yorum:
- **imgsz=640 satırları geçerli vekildir** (model bu ölçekte eğitildi). Orijinal 0,946. Uzun kenarı 1920 ve üstü olan bütün varyantlar 0,94-0,96 aralığında, yani fark yok (tek istisna AVIF 1920 q30: 0,919). 1280'de 0,88-0,91; 960'ta 0,76-0,86; 640'ta 0,70-0,89. Düşüş neredeyse tamamen insan sınıfından ve küçük kutulardan gelir; taşıt 0,978'de sabit.
- En küçük %25 insan (35 kutu): orijinal 0,89; 1920 WebP q60 0,86; 1280 WebP q60 0,63; 960 WebP q60 0,57; 640 WebP q60 0,57; 640 WebP q40 0,26.
- **imgsz=1280 satırları güvenilir değildir**: model 640'ta eğitildiği için 1280'de orijinalde bile recall 0,54, precision 0,21 çıkıyor ve daha bulanık girdilerde sonuç iyileşiyor. Bu, sıkıştırmanın değil ölçek uyumsuzluğunun etkisidir. Tablo şeffaflık için bırakıldı; sonuç çıkarmayın.
- Bu bir model vekilidir, insan etiketleyicinin doğruluğu ölçülmedi.

### 3.4 İki aşamalı senaryo (önizleme + tam çözünürlüklü karo)

512x512 karo, tam çözünürlük, WebP q80; 40 karede 1.600 karo gerçekten üretildi ([karolar.csv](../sikistirma_testi/csv/karolar.csv), [karo_ozet.json](../sikistirma_testi/csv/karo_ozet.json)).

| Ölçüm | Değer |
|---|---|
| Kare başına karo | 40 (8x5; son satır/sütun kısmi) |
| Tam 512x512 karo | ortalama 40,7 KB; medyan 42,6 KB; %90: 58,7 KB |
| Etiket kutusuna değen karo | ortalama 25,8 KB (zemin düz olduğu için ortalamadan küçük) |
| Kare başına kutuya değen karo sayısı | ortalama 4,8; medyan 4; en çok 12 |
| 40 karonun tamamı | 1.275 KB/kare (tek parça WebP q80 4K: 1.263 KB; karolama ek yükü ~%1) |
| Karo kodlama süresi | 34 ms/karo |

Kare başına toplam (önizleme ölçülen ortalama + karo sayısı x 25,8 KB; karo sayıları VARSAYIMDIR, "kutuya değen tüm karolar" satırı ölçülen ortalama 4,8'dir):

| Onizleme | Kare basina karo | Onizleme KB | Toplam KB/kare | Orijinale oran |
|---|---|---|---|---|
| webp_1280_q60 | 0 | 143 | 143 | %4.4 |
| webp_1280_q60 | 2 | 143 | 195 | %6.0 |
| webp_1280_q60 | 6 | 143 | 298 | %9.2 |
| webp_1280_q60 | nesneye degen tum karolar (olculen ort. 4.8) | 143 | 268 | %8.3 |
| webp_1280_q60 | tum karolar (40) | 143 | 1,419 | %44.0 |
| webp_1280_q40 | 0 | 106 | 106 | %3.3 |
| webp_1280_q40 | 2 | 106 | 158 | %4.9 |
| webp_1280_q40 | 6 | 106 | 261 | %8.1 |
| webp_1280_q40 | nesneye degen tum karolar (olculen ort. 4.8) | 106 | 231 | %7.2 |
| webp_1280_q40 | tum karolar (40) | 106 | 1,381 | %42.9 |
| avif_1280_q45 | 0 | 76 | 76 | %2.4 |
| avif_1280_q45 | 2 | 76 | 128 | %4.0 |
| avif_1280_q45 | 6 | 76 | 231 | %7.2 |
| avif_1280_q45 | nesneye degen tum karolar (olculen ort. 4.8) | 76 | 201 | %6.2 |
| avif_1280_q45 | tum karolar (40) | 76 | 1,351 | %41.9 |
| webp_1920_q60 | 0 | 313 | 313 | %9.7 |
| webp_1920_q60 | 2 | 313 | 365 | %11.3 |
| webp_1920_q60 | 6 | 313 | 468 | %14.5 |
| webp_1920_q60 | nesneye degen tum karolar (olculen ort. 4.8) | 313 | 438 | %13.6 |
| webp_1920_q60 | tum karolar (40) | 313 | 1,589 | %49.3 |
| webp_960_q60 | 0 | 78 | 78 | %2.4 |
| webp_960_q60 | 2 | 78 | 130 | %4.0 |
| webp_960_q60 | 6 | 78 | 233 | %7.2 |
| webp_960_q60 | nesneye degen tum karolar (olculen ort. 4.8) | 78 | 202 | %6.3 |
| webp_960_q60 | tum karolar (40) | 78 | 1,353 | %42.0 |

Okuma: 1280 WebP q60 önizleme + 4,8 karo = 268 KB; bu, tek aşamalı 1920 WebP q60 (313 KB) ile aynı mertebededir. İki aşamanın kazancı bayttan çok, nesnelerin tam çözünürlükte görülmesidir. Bayt kazancı ancak karelerin çoğunda yakınlaştırma gerekmiyorsa (0-2 karo) belirginleşir.

### 3.5 Görsel karşılaştırma dosyaları

Klasör: `gece_2026-11-25\sikistirma_testi\karsilastirma\`. Örneklemdeki en küçük 8 nesne (her kareden en çok bir tane), 8 ayar yan yana: orijinal, webp_orij_q80, webp_1920_q60, jpeg_1920_q70, webp_1280_q60, avif_1280_q45, webp_960_q60, webp_640_q60. Her panelin altında ayar adı, o karenin dosya boyutu ve nesnenin o ayardaki piksel boyutu yazılıdır. Büyütme 6x.

- `*_nn.png`: varyantın kendi pikselleri nearest-neighbor ile büyütülür (gerçekte kaç piksel kaldığını gösterir).
- `*_bikubik.png`: varyant önce bikübik ile 4K'ya büyütülür, sonra 6x nearest (tarayıcının yumuşatarak yakınlaştırmasına yakın).

| Dosya öneki | Nesne (orijinalde) |
|---|---|
| `nesne01_test1_005040_k6` | insan, 39x21 px |
| `nesne02_test1_007380_k0` | insan, 42x38 px |
| `nesne03_Ornek-Veri-1-RGB_005207_k5` | insan, 49x57 px |
| `nesne04_Ornek-Veri-1-RGB_006908_k5` | insan, 58x57 px |
| `nesne05_Ornek-Veri-1-RGB_007102_k2` | insan, 62x58 px |
| `nesne06_test1_008340_k3` | insan, 66x54 px |
| `nesne07_test1_008460_k2` | insan, 60x66 px |
| `nesne08_Ornek-Veri-1-RGB_005992_k0` | insan, 66x51 px |

Ajan yalnızca `nesne01_..._nn.png` föyüne baktı: 39x21 px'lik nesne 1920'de (19x10 px) hâlâ şekil olarak seçiliyor, 1280'de (13x7 px) kenarları belirsiz, 960'ta (10x5 px) zor, 640'ta (6x3 px) tanınmaz bir leke. Diğer 15 föy incelenmedi; insan gözüyle değerlendirme kullanıcıya bırakıldı.

### 3.6 İnternet tasarrufu tablosu

Ölçülen 40 karelik ortalama dosya boyutunun görüntü sayısıyla çarpımıdır; yani **ekstrapolasyondur**. Örneklem ortalaması (3.223 KB) tüm set ortalamasından (3.137 KB) %2,7 büyüktür; sıkıştırılmış boyutlar da benzer oranda yukarı sapmış olabilir. HTTP başlıkları, etiket verisi ve yeniden indirmeler dahil değildir.

| Ayar | Ort. KB/goruntu | Oran | 100 | 1.000 | 10.000 |
|---|---|---|---|---|---|
| orijinal | 3,223 | %100.0 | 314.7 MB | 3.07 GB | 30.73 GB |
| jpeg_orij_q85 | 1,740 | %54.0 | 169.9 MB | 1.66 GB | 16.60 GB |
| webp_orij_q80 | 1,263 | %39.2 | 123.4 MB | 1.20 GB | 12.05 GB |
| avif_orij_q45 | 536 | %16.6 | 52.4 MB | 523.8 MB | 5.12 GB |
| webp_2560_q60 | 496 | %15.4 | 48.5 MB | 484.8 MB | 4.73 GB |
| webp_1920_q80 | 450 | %14.0 | 43.9 MB | 439.4 MB | 4.29 GB |
| webp_1920_q60 | 313 | %9.7 | 30.6 MB | 306.1 MB | 2.99 GB |
| avif_1920_q45 | 173 | %5.4 | 16.9 MB | 168.8 MB | 1.65 GB |
| webp_1280_q60 | 143 | %4.4 | 14.0 MB | 140.0 MB | 1.37 GB |
| avif_1280_q45 | 76 | %2.4 | 7.4 MB | 74.4 MB | 743.9 MB |
| webp_960_q60 | 78 | %2.4 | 7.6 MB | 76.2 MB | 761.6 MB |
| webp_640_q60 | 32 | %1.0 | 3.1 MB | 31.4 MB | 314.0 MB |

İki aşamalı (1280 WebP q60 + ortalama 4,8 karo = 268 KB/kare): 100 kare 26 MB, 1.000 kare 262 MB, 10.000 kare 2,56 GB.

## 4. TAHMİNLER VE ÖLÇÜLMEYENLER

Aşağıdakiler ölçülmedi; genel bilgiye ya da hesaba dayanır.

- **Tarayıcıda çözme maliyeti ölçülmedi.** Elde yalnızca Pillow çözme süreleri var: 4K'da JPEG ~90-115 ms, AVIF ~115-130 ms, WebP ~180-215 ms; 1920'de 23-61 ms; 1280'de 10-27 ms. Tarayıcılar farklı çözücüler ve çoğu zaman ayrı iş parçacığı kullanır; sıralamanın benzer olması beklenir ama sayılar aktarılamaz. Çözülmüş 4K kare bellekte yaklaşık 33 MB (RGBA), 1920 kare yaklaşık 8 MB tutar (hesap).
- **Tarayıcı desteği (genel bilgi, doğrulanmadı):** WebP güncel tüm tarayıcılarda var; AVIF Chrome/Edge/Firefox'un güncel sürümlerinde ve Safari 16+'da var. AVIF kullanılacaksa WebP yedeği sunulmalı.
- **İnsan etiketleyici doğruluğu ölçülmedi.** PSNR/SSIM ve YOLO recall vekildir. Kutu kenarı hassasiyeti: 1920'de bir piksel orijinalde 2 pikseldir; medyan 91 px'lik insan kutusunda bu, kenar başına ~%2 hatadır (hesap).
- **Karo sayısı varsayımları (0 / 2 / 6)** gerçek kullanıcı davranışından değil varsayımdan gelir. Ölçülen tek şey, kutulara değen karo sayısıdır (ortalama 4,8).
- **Sunucu yükü tahmini (hesap):** 1920 WebP q60 için küçültme 105 ms + kodlama 380 ms + kaynak JPEG çözme ~100 ms = kare başına ~0,6 sn tek çekirdek; 1.141 kare için ~11 dakika. Önceden üretip önbelleğe almak uygun.
- **Ağ süresi (hesap):** 10 Mbit/sn hatta 3,2 MB'lık orijinal ~2,6 sn, 313 KB ~0,25 sn, 143 KB ~0,11 sn.
- Tüm setin sıkıştırılmış toplamı ölçülmedi; yalnız 40 karelik örneklemden çarpıldı.

## 5. Öneri

| Amaç | Ayar | Ölçülen boyut | Gerekçe |
|---|---|---|---|
| Varsayılan etiketleme görüntüsü (tek aşama) | uzun kenar 1920, WebP q60 | 313 KB (%9,7) | nesne SSIM 0,90; recall değişmedi; insan medyanı 46 px, en küçük 15 px |
| Aynısı, AVIF destekli tarayıcıda | uzun kenar 1920, AVIF q45 | 173 KB (%5,4) | recall değişmedi; nesne SSIM 0,86; kodlama WebP'den hızlı |
| Dar bant / hızlı gezinme önizlemesi | uzun kenar 1280, WebP q60 (ya da AVIF q60, 148 KB) | 143 KB (%4,4) | yalnız önizleme; etiket çizerken karo ya da 1920 sürümü yüklenmeli |
| Yakınlaştırma / ince düzeltme | 512x512 tam çözünürlük karo, WebP q80 | ~26-41 KB/karo | nesne SSIM 0,98 düzeyi (webp_orij_q80 ile aynı kodlama) |
| "Orijinali göster" düğmesi | orijinal JPEG ya da 4K WebP q80 | 3.223 KB / 1.263 KB | yalnız istek üzerine |
| Küçük resim şeridi | uzun kenar 640, WebP q60 | 32 KB (%1,0) | etiketleme için kullanılmaz |

Küçük nesneler için güvenli alt sınır:
- **Tek aşamalı etiketlemede uzun kenarı 1920'nin altına indirmeyin.** 1920'de en küçük nesne ~15 px, insanların %90'ı 34 px üstünde kalır ve vekil recall düşmez.
- 1280'de insanların yarısı 30 px altına, en küçükler 10 px'e iner; vekil recall 6 puan, en küçük çeyrekte 26 puan düşer. Yalnız karo/yüksek çözünürlük yedeğiyle kullanılabilir.
- AVIF'te q45'in altına (q30) inmeyin: 1920'de bile recall 0,919'a, nesne SSIM 0,78'e düşer.
- Kural olarak: etiketlenecek nesnenin gönderilen görüntüde uzun kenarı 16 px'in altına düşmemeli; tercihen 32 px üstü. Daha küçük nesneli bir veri seti gelirse çözünürlük buna göre yükseltilmeli ya da karo yoluna gidilmeli.

Kullanılmaması önerilenler: WebP kayıpsız (orijinalden büyük), WebP method=6 ve AVIF speed=2 (süre artışı kazanca değmiyor).

## 6. Sınırlamalar

- Tek veri seti, tek kamera/çözünürlük (3840x2160), 40 karelik örneklem; iki sınıf. Başka sahnelerde oranlar değişir.
- Referans kayıplı bir JPEG'dir; PSNR/SSIM "orijinal JPEG'e benzerlik"tir, sahneye sadakat değil. Dokulu zemin (çim, asfalt) nedeniyle tam kare SSIM küçültmede hızla düşer; bu, etiketleme açısından nesne SSIM'i kadar önemli değildir.
- Örneklemde <32 px (orijinal) nesne yoktur (en küçük 39 px); tüm sette de yalnız 2 tane var. 16 px altı dilimler yalnızca küçültülmüş varyantlarda oluşur.
- Tespit vekili: model çoğu örneklem karesini eğitimde görmüştür; imgsz=1280 protokolü geçersiz çıkmıştır (bkz. 3.3). Küçük dilimlerde n çok düşüktür (ör. orijinal <64 px: 7 kutu).
- Süreler tek koşudur ve makine o sırada başka işler de çalıştırıyordu. Tarayıcı ölçümü yapılmadı.
- Kodlayıcı ayarları Pillow varsayılanlarıdır; cwebp/avifenc/sharp gibi araçlar ya da farklı chroma alt örnekleme biraz farklı sonuç verebilir.
- Toplam üretilen çıktı yaklaşık 1,0 GB (`sikistirma_testi\`); hiçbir ara dosya silinmedi. Ultralytics ayar dosyası `sikistirma_testi\ultralytics_ayar\` altına yazdırıldı; `runs` klasörü oluşmadı.
