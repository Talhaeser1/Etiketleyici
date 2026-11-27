# 05 — Denenen yöntemler ve deneyler

Son güncelleme: 2026-11-25. **Yeni deney planlamadan önce bu dosyayı oku; aynı deneyi tekrarlama.**
Sayılar ilgili dosyada YAZAN değerlerdir (**BELGEDE**); "hesap" diye işaretlenenler bu dosyayı derleyenin çıkarımıdır
(**ÇIKARIM**). `D:\` altındaki klasörler salt okunurdur. Ondalık ayırıcı virgül.

## Tek cümlelik durum

**BELGEDE** — Şimdiye kadar yapılan çok tekrarlı ya da eşli hiçbir deneyde hiçbir seçim yöntemi rastgele seçimi mAP50-95'te
açıkça geçemedi ("ayırt edilemedi"). Tek istisna tek tohumlu 2026-11-04 pilotudur ve kendi notu onu kanıt saymaz.
Kaynak: `docs/gece-raporu/00-SABAH-OKU.md` §3; `D:\etiketleyici_deney_arsivi\*\sonuc.json` `ozet`; `AKTIF_SORUNLAR.txt` "TAMAMLANANLAR 1".

## 1. Deney tablosu (zaman sırasıyla)

| # | Deney | Tarih | Veri / ayar | Sonuç | Karar | Kaynak |
|---|---|---|---|---|---|---|
| D-01 | SAHI denemesi (hazır COCO `yolo11n.pt`) | 2026-11-03 | 1142 görüntü, karo 1024, örtüşme 0,2, conf 0,25 | normal 267 kutu, SAHI 4694 kutu (doğruluk ölçümü yok) | **belirsiz** (kutu sayısı başarı değil) | `D:\testt3\testt3_veri\sahi_rapor.json` |
| D-02 | XAI pilot A/B/C/D | 2026-11-04 | train 100 / val 50 / test 50 (test ayrı video `test1`); havuz 1042 kare; ilk model `yolo11n.pt` 50 epoch, sonra 35 epoch ince ayar; imgsz 640, batch 8, seed 42; her yöntem 50 kare | Tablo 2a | **belirsiz** (tek tohum; dosyadaki not: "pilot çalışmadır. Makaleye doğrudan konulmamalı") | `D:\testt3\XAI_ARASTIRMA_CIKTI\metrikler\METRIK_OZET.csv`, `EK_METRIKLER.json` |
| D-03 | `deney_100_100_800` ayrımı | 2026-11-05 | 100 başlangıç + 100 rastgele + 800 kalan, seed 42 | Yalnız veri ayrımı; eğitim/sonuç dosyası yok | **yarım** (not: XAI bu 900 havuzdan yeniden seçilmeli) | `D:\testt3\deney_100_100_800\OKU_BENI.txt` |
| D-04 | `deney_rastgele_yeni` | 2026-11-05 | eski XAI ilk 100 + rastgele 100 (seed 42) | Sonuç dosyası yok | **yarım** | `D:\testt3\deney_rastgele_yeni\NOTLAR.txt` |
| D-05 | `rastgele_200_yeni_egitim` (koşu adı `random_100`) | 2026-11-05 | 200 kare, `yolo11n.pt`, 50 epoch, **imgsz 1280**, batch 2, AdamW, seed 42 | Son epoch (val): P 0,843 · R 0,854 · mAP50 0,870 · mAP50-95 0,560 (en iyi 0,562, ep. 49). Test sayısı dosyada yok | **belirsiz** (karşılaştırma kolu yok) | `D:\testt3\rastgele_200_yeni_egitim\runs\random_100\results.csv`, `args.yaml` |
| D-06 | `testt3_egitim` tam veri (referans model) | 2026-11-05/06 | `yolov8n.pt`, hedef 100 epoch (39'da erken durdu), imgsz 640, seed 42; 914/114/114 | mAP50 0,957 · mAP50-95 0,653 · P 0,922 · R 0,920 (insan mAP50 0,924; tasit 0,989). Val mi test mi: doğrulanamadı | **başarılı** (kullanıcının çalışan modeli; S1'deki model) | `D:\testt3\testt3_egitim\20261105-231417\egitim_raporu.txt` |
| D-07 | 100→100 "duman" | 2026-11-06 | 1 tekrar, 3 epoch, 2 kol, sınav `test1` 152 kare, tam kare 640 | rastgele mAP50-95 0,502; aktif 0,472 | **geçersiz kanıt** (yalnız hat denemesi) | `docs/gece-raporu/07-secim-yontemleri-ve-deney.md` §3 |
| D-08 | 100→100 "kısa" | 2026-11-06 | 3 tekrar × 5 kol, 15 epoch, sınav `test1` 152 kare, 203 dk, RTX 3050 | Tablo 2b | **başarısız / ayırt edilemedi** | `docs/gece-raporu/00-SABAH-OKU.md` §3; `frontend/sayfalar/al-lab-sonuc.json` |
| D-09 | SAHI doğruluk ölçümü | 2026-11-06/07 | 20 kare, 92 etiket, kullanıcının `yolov8n` modeli, eşik 0,25 | normal 88 doğru / 21 yanlış / 4 kaçan; SAHI 480: 0/89/92; 640: 0/172/92; 960: 9/215/83 | **başarısız** (bu model için; neden: ölçek uyumsuzluğu) | `docs/gece-raporu/11-sahi-dogruluk.md` |
| D-10 | Girdi boyutu büyütme (SAHI nedenini ayırma) | 2026-11-07 | aynı model, 5 kare | 640: 31/11/4 · 1280: 17/83/18 · 1920: 8/92/27 · 3840: 0/50/35 (doğru/yanlış/kaçan) | **doğrulandı**: sorun koordinat değil ölçek | aynı rapor §5 |
| D-11 | "Gece" tam deneyi (9 yöntem × 3 tekrar, 25 epoch) | 2026-11-07 | rastgele, aktif, tipik, kapsama, ppal, dks, ots, oss, tipik_dino | 27 eğitimin 5'inde kullanıcı isteğiyle durduruldu; yeniden başlatıldığına dair kayıt ve rapor (`16-...md`) yok | **tamamlanmadı** | `mdler/GECE_PLANLANAN.md` |
| D-12 | `deney_makale_seed42` | 2026-11-17 | Başka makine (RTX 5070). Veri `teknofest_birlesik` 3716 görüntü (havuz 2654 / doğrulama 576 / test 486); 100 + 100; `yolo11n.pt`, 15 epoch, imgsz 1280, parçalı eğitim, 1 tekrar, seed 42; XAI maske 64 | Tablo 2c | **başarısız / ayırt edilemedi** (tek tekrar) | `D:\etiketleyici_deney_arsivi\deney_makale_seed42\sonuc.csv`, `sonuc.json` |
| D-13 | `deney_xai_v3_kisa_seed42` | 2026-11-17/18 | D-12 ile aynı veri ve ayar; XAI maske 128, puan türü "yogunluk" | Tablo 2c | **başarısız / ayırt edilemedi** (tek tekrar) | `D:\etiketleyici_deney_arsivi\deney_xai_v3_kisa_seed42\sonuc.csv`, `sonuc.json` |
| D-14 | NMS tekrar testi | 2026-11-05 (klasör tarihi) | `Rastgele_200`, `XAI_200` klasörleri | Klasörler boş; sonuç yok | **kaynak bulunamadı** | `D:\testt3\nms_tekrar_test_sonuclari\` |
| D-15 | AL turnuvası (VOC/COCO, 50 yöntem) | plan 2026-11-07/09 | Aşama 0–3 | Kod ve 103 test var; **hiçbir aşama koşturulmadı** (sonuç klasörü yok) | **başlamadı** | `al_turnuva/README.md`; `mdler/al_literatur/codex_kosucu.log` son rapor |

### 2a. D-02 pilot sonuçları (tek tohum)

| Yöntem | mAP50-95 | mAP50 | P | R | Seçilen kutu |
|---|---|---|---|---|---|
| ilk model (100 etiket) | 0,555 | 0,856 | 0,756 | 0,837 | — |
| A rastgele | 0,542 | 0,869 | 0,826 | 0,804 | 185 |
| B belirsizlik | **0,592** | **0,908** | 0,781 | 0,889 | 316 |
| C belirsizlik + zamansal izleme | 0,553 | 0,888 | 0,765 | 0,883 | 355 |
| D zamansal + örtme (occlusion) XAI | 0,564 | 0,880 | 0,821 | 0,859 | 335 |

Hesap (ÇIKARIM): rastgeleye fark B +0,049 · C +0,010 · D +0,021. Dosyada yazan: D−C +0,0107, D−B −0,0280.
Değerlendirme setinin hangisi olduğu (50 karelik test olduğu tahmin) doğrulanamadı.

### 2b. D-08 "kısa" 100→100 (3 tekrar, mAP50-95 ortalama ± sapma)

| Yöntem | mAP50-95 | Rastgeleye fark |
|---|---|---|
| aktif (uygulamanın öncelik puanı) | 0,577 ± 0,006 | +0,003 ± 0,019 |
| rastgele | 0,574 ± 0,013 | — |
| ppal (PPAL-DCUS) | 0,567 ± 0,012 | −0,007 ± 0,021 |
| tipik (TypiClust) | 0,559 ± 0,006 | −0,015 ± 0,008 |
| kapsama (ProbCover) | 0,552 ± 0,023 | −0,022 ± 0,029 |

### 2c. D-12 / D-13 (tek tekrar; test 486 kare)

| Kol | D-12 mAP50 | D-12 mAP50-95 | D-12 eşli fark | D-13 mAP50 | D-13 mAP50-95 | D-13 eşli fark |
|---|---|---|---|---|---|---|
| başlangıç (100 etiket; alt ajan okuması) | 0,751 | 0,464 | — | 0,751 | 0,464 | — |
| rastgele | 0,760 | **0,474** | 0 | 0,728 | **0,458** | 0 |
| aktif | 0,756 | 0,436 | −0,038 | 0,698 | 0,427 | −0,031 |
| xai_yetersiz | **0,769** | 0,471 | −0,003 | **0,756** | 0,453 | −0,005 |
| aktif_xai | 0,744 | 0,434 | −0,040 | 0,736 | 0,428 | −0,030 |

- Dosyada yazan yorum: her kol için "ayırt edilemedi"; `std` boş (tek tekrar).
- Hesap (ÇIKARIM): mAP50'de yalnız `xai_yetersiz` rastgelenin üstünde (+0,009 ve +0,028); mAP50-95'te hiçbiri değil.
  `aktif` ve `aktif_xai` D-13'te başlangıç modelinin de altında.
- Alt ajan gözlemi (doğrulanmadı): iki deneyin "rastgele" kolunda seçilen 100 karenin yalnız 5'i ortak; yani iki deney
  birbirinin tekrarı sayılamaz.
- **Bu deneylerin kodu (`xai_yetersiz`, `aktif_xai` kolları) bu depoda ve deney dalında YOK**; başka makinedeki
  `gece_calisma_20261117` klasöründen geliyor (`sonuc.json` içindeki yollar). Erişilemeyen kaynak.

## 2. Yöntem bazında durum

| Yöntem | Nerede | Denendi mi? | Sonuç | Kaynak |
|---|---|---|---|---|
| rastgele | uygulama + deney | evet (D-02, 07, 08, 12, 13) | Ölçüt; hiçbir yöntem açıkça geçemedi | yukarıdaki tablolar |
| aktif (çok bileşenli öncelik: kalibre kararsızlık, entropi, öğretmen-öğrenci, sınıf dengesi …) | uygulama (varsayılan) | evet | D-08: +0,003 (fark yok); D-12/13: −0,03…−0,04 | Tablo 2b, 2c |
| belirsizlik (tek başına) | pilot | evet (tek tohum) | +0,049; doğrulanmadı | Tablo 2a |
| tipik (TypiClust, SPPF vektörü) | master | evet | −0,015 ± 0,008 | Tablo 2b |
| kapsama (ProbCover) | master | evet | −0,022 ± 0,029 | Tablo 2b |
| ppal (PPAL-DCUS) | master | evet | −0,007 ± 0,021 | Tablo 2b |
| DKS / ÖTS / OSS (3 özgün yöntem) | yalnız deney dalı (`f47e18d`), arayüzde yok | **hayır** (D-11 tamamlanmadı) | sonuç yok | `docs/literatur/ozgun-yontemler.md`; `mdler/GECE_PLANLANAN.md` |
| tipik_dino (TypiClust + DINOv2-small) | yalnız deney dalı (`aa282cc`) | **hayır** | sonuç yok | aynı |
| DINOv2 ile "Çeşitli seç" (video kare seçimi) | deney dalında açık; master'da paket yok, kapalı | gerçek veride ölçüm yok | — | deney dalı `docs/KNOWN_ISSUES.md` (D2 notu) |
| TracIn etki tahmini (G6/D3) | yalnız deney dalı (`a09c42b`), varsayılan KAPALI | 9 test var; gerçek çok checkpoint'li turda ölçülmedi; denetçi raporu yazılamadı | **belirsiz** | deney dalı `docs/KNOWN_ISSUES.md` "D3"; `mdler/GECE_PLANLANAN.md` madde 4 |
| Tekil havuz (dHash < 6 bit), çok turlu seçim, eşli bootstrap GA (D6) | yalnız deney dalı (`942ebc9`) | araç hazır; gerçek koşu yok | — | deney dalı `docs/FEATURES.md` "D6" |
| "Bu kareyi neden önerdim?" paneli (örnek temelli) | master | çalışıyor (7 test) | benzerlik gösterir, "etki" değil | `docs/gece-raporu/08-...md` |
| D-RISE benzeri ısı haritası | master | çalışıyor (14 test); 500 maske 206 sn (yolo11m, CPU) → varsayılan 200 | yavaş; GPU'da ölçülmedi | `00-SABAH-OKU.md` §6 |
| XAI puanıyla seçim (`xai_yetersiz`: kutu dışı açıklama enerjisi yüksek) | başka makine | evet (D-12, D-13, tek tekrar) | mAP50-95'te rastgeleyle aynı düzey (−0,003 / −0,005) | Tablo 2c |
| SAHI | master | evet (D-09, D-10) | tam kare 640 modelde zararlı | `11-sahi-dogruluk.md` |
| Güven kalibrasyonu (sıcaklık / Platt) | master (v3.9) | evet | ham güven 0,80–0,87 olan kutuların yalnız %38'i doğruydu; D-12 başlangıç modelinde ECE 0,151 → 0,136 (alt ajan okuması) | `OKUBENI.md` "v3.9"; `...\tekrar_0\baslangic\kalibrasyon.json` |
| SHIFT, komşu bastırma, sahte etiket kolu, MaxHerding, EBAL, PAL, ComPAS + 23 temel yöntem | `al_turnuva/` | kod + davranış testleri var; **hiç koşturulmadı** | sonuç yok | `mdler/al_literatur/CODEX_GOREV_KOSUCU_2.md`; D-15 |
| MI-AOD, Learning Loss, ALMDN, HUALE, EDL | — | bilerek alınmadı (YOLO yapısını değiştirir) | — | `mdler/AL_TURNUVA_50_YONTEM.md` §6 |

## 3. Literatürden çıkarılan beklentiler (kendi ölçümümüz değil)

- **BELGEDE** — Tespitte doğrulanmış seçim kazancı tipik olarak rastgeleye göre +1…+3 mAP; tek turda "+100 kare" ile
  %70 → %80–90 sıçraması yapan yöntem yok. Kaynak: `mdler/AL_TURNUVA_50_YONTEM.md` §0.
- **BELGEDE** — Bize en yakın çalışma (Le ve ark. 2026; YOLOv8n + video kareleri): PPAL rastgeleyi +0,83 mAP50-95 geçti,
  güven aralığı sıfırı içeriyor. Kaynak: aynı belge §1.
- **BELGEDE** — En büyük ölçülmüş kaldıraç seçim değil, etiketsiz verinin sahte etiketle eğitime katılması; video için en
  umut verici seçim fikri SHIFT. Kaynak: aynı belge §0 madde 3–4. Makale sayıları 5 araştırma ajanının notlarından
  (`mdler/al_literatur/c1…c5_*.md`) gelir; bu derlemede bağımsız doğrulanmadı.
- **BELGEDE** — 3 tekrar yanıltıcı olabilir; 5 eşli tekrar önerilir. Kaynak: aynı belge §3.

## 4. Deney tasarlarken tekrar edilmeyecek hatalar

1. Tek tohumla sonuç ilan etme (D-02 → D-08 çelişkisi).
2. Farklı bölünme / imgsz / eğitim biçimindeki deneyleri aynı tabloda sıralama.
3. Sınavı aynı videodan seçme (komşu kare sızıntısı); sınav ayrı video/sahne olmalı.
4. Kaldığı yerden devam edemeyen uzun deney başlatma (D-11).
5. "Daha çok kutu = daha iyi" yorumu (D-01, D-09).
6. Kullanıcı kararı (2026-11-25): uzun/maliyetli eğitim başlatılmaz; geçmiş deney gereksiz tekrarlanmaz (**KESİN**).
