# Özgün Yöntemler — Y (Yöntem Tasarımcısı)

Tarih: 2026-11-07. Bu belge, uygulamamıza (YOLO etiketleme aracı, video kare seçimi, 100 → 100 deneyi) özgü, makalelerde aynısı olmayan **3 özgün** aktif öğrenme / kare seçme yöntemi önerir. Her yöntem makalelerden esinlenir ama birebir kopyası değildir; bizde **zaten var olan** verileri (model tahminleri, ardışık kareler, etiket geçmişi, SPPF vektörü, etiketçi düzeltmeleri) kullanır.

Dürüst not: Bu üç yöntemin işe yarayacağı **kanıtlanmadı**. 100 → 100 deneyi (en az 3 tekrar, sabit test seti) ile ölçülmelidir. Hiçbir yöntem rastgeleyi geçmeyi garanti etmez; sonuç "ayırt edilemedi" de olabilir.

Özet tablo:

| # | Ad | Ana fikir | Temel veri | Maliyet (tahmin) |
|---|---|---|---|---|
| 1 | Düzeltme-Komşu Seçimi (DKS) | Etiketçinin düzelttiği karelere benzer etiketlenmemiş kareleri seç | Etiket geçmişi + SPPF vektörü | < 2 sn (CPU) |
| 2 | Ölçek Tutarlılığı Seçimi (ÖTS) | İki farklı girdi boyutunda tahminleri tutarsız olan kareleri seç | Model tahminleri (2 ölçek) | ~8–12 dk / 800 kare (tahmin) |
| 3 | Olay Sınırı Seçimi (OSS) | Ardışık kareler arasında aniden değişen (sahne geçişi) kareleri seç | Ardışık kareler + SPPF + tahminler | < 2 sn (CPU) |

---

## 1) Düzeltme-Komşu Seçimi (DKS)

- **Tek cümle fikir:** Etiketçi daha önce düzelttiği (eklediği, sildiği, değiştirdiği) karelere SPPF uzayında en yakın etiketlenmemiş kareleri seç; çünkü bu bölgeler modelin hata yaptığı yerlerdir.
- **Neden işe yarayabilir (esin):** Makale #4 (Box-Level / ComPAS — insan düzeltmeleri bilgi kaynağıdır) ve Makale #5 (Not All Labels Are Equal — belirsiz kare insana, kesin kare modele). Bizde düzeltme kayıtları (etiket geçmişi) ve SPPF vektörü zaten var.
- **Bizde hangi veri kullanılır:** Etiket geçmişi (`davranis` kayıtları: eklenen/silinen/değişen kutu sayıları), SPPF-GAP vektörleri (`vektorler.npz`), model tahminleri (aday filtresi için), zaman damgaları (yakınlık filtresi).
- **Adım adım algoritma (sözde kod):**
  1. Her etiketli kare için düzeltme puanı hesapla: `d = eklenen + silinen + degisen_kutu`.
  2. `d > 0` olan kareleri referans kümesi `R` yap; hiç düzeltme yoksa en yüksek belirsizlikli 100 kareyi `R` say (yedek).
  3. `μ = normalize(Σ d_i · v_i)` (referans karelerin ağırlıklı ortalama SPPF vektörü).
  4. Her etiketlenmemiş aday için `puan = cosine(v_aday, μ)`.
  5. Test ± tampon ve etiketli kareleri adaydan çıkar.
  6. `puan` azalan sırala; `yakinlik_uygula(..., pay=15)` ile zaman yakınlığını uygula.
  7. En üstteki `butce` (100) kareyi seç.
  8. Gerekçe: "Bu kare, daha önce en çok düzeltme yapılan karelerin SPPF uzayındaki komşusu (benzerlik = …)".
- **Maliyet (RTX 3050 6 GB):** Vektörler eğitimden sonra zaten hazır; CPU'da kosinüs; 5000 kare için < 2 sn. GPU kullanmaz.
- **Nasıl denenir (100 → 100):** Aynı 100 tohum karesi, aynı havuz, aynı sabit test seti, en az 3 tekrar. Birincil ölçüt mAP50-95; ayrıca mAP50 ve sınıf bazlı AP. Karşılaştırma: rastgele, aktif, tipik, kapsama, ppal. Not: deney kâhin (oracle) etiketi kullandığı için gerçek "etiketçi düzeltmesi" oluşmaz; deneyde düzeltme puanı, başlangıç modelinin kâhin etiketine göre hatalı bulduğu karelerden türetilir (proxy). Bu sınırlama sonuç yorumunda yazılır.
- **Risk / zayıf yan:** Düzeltme sayısı azsa referans kümesi güvensiz; etiketçi hataları da "düzeltme" sayılabilir; modelin hata yaptığı yerler her zaman en bilgilendirici yer olmayabilir; proxy düzeltme deneyi gerçek kullanımın tam kopyası değildir.

---

## 2) Ölçek Tutarlılığı Seçimi (ÖTS)

- **Tek cümle fikir:** Her kareyi iki farklı girdi boyutunda modele ver; kutu eşleşmesi düşük olan (ölçek duyarlı) kareleri seç.
- **Neden işe yarayabilir (esin):** Makale #3 (CALD — artırılmış görüntü tutarlılığı) ve Makale #8 (Lokalizasyon istikrarı — gürültüde kutu konumunun değişimi). Ek esin: SAHI deneyinde tam kareyle eğitilmiş modelin farklı ölçeklerde kötüleştiği bulgusu (11-sahi-dogruluk).
- **Bizde hangi veri kullanılır:** Model tahminleri (iki farklı `imgsz`), kutu koordinatları ve güven skorları, sınıf kimlikleri, ardışık kareler (zaman yakınlığı filtresi), SPPF vektörü (yedek sıralama için).
- **Adım adım algoritma (sözde kod):**
  1. Eğitim boyutu `S1` (ör. 640) ve ikinci boyut `S2` (ör. 320 ya da 1280) seç.
  2. Her aday kare için `A = model.predict(kare, imgsz=S1)`, `B = model.predict(kare, imgsz=S2)`.
  3. `A` ve `B` kutularını IoU ≥ 0,5 ile eşleştir.
  4. `puan = (1 - ortalama_IoU(eslesen)) + |len(A)-len(B)| / (len(A)+len(B)+1)`.
  5. Hiç kutu yoksa `puan = 0` (boş kare seçme).
  6. Test ± tampon ve etiketli kareleri çıkar.
  7. `puan` azalan sırala; zaman yakınlığı filtresi uygula.
  8. En üstteki `butce` kareyi seç.
  9. Gerekçe: "Bu karede iki girdi boyutu arasında kutu eşleşmesi düşük (IoU = …); model ölçeğe duyarlı".
- **Maliyet (RTX 3050 6 GB):** İki kez çıkarım; 800 kare için tahmin ~8–12 dk (ölçülmedi). Eğitim işçisi çalışırken başlatılmamalı (GPU paylaşımı, 409).
- **Nasıl denenir (100 → 100):** Aynı deney ayarı. Başlangıç modeli ile puan hesaplanır ve tüm kollar aynı vektörleri kullanır (eşli karşılaştırma). Birincil ölçüt mAP50-95. Kısa sürümde (3 tekrar, 4 kol) ilk çalıştırma önerilir.
- **Risk / zayıf yan:** Puan, nesne sayısına ve küçük nesnelere duyarlı olabilir; seçilen kareler "modelin zaten kaçırdığı" yerler olmayabilir; iki kat maliyet; eşik ve boyut seçimi keyfi; CALD'a benzediği için gerçekten yeni bilgi ekleyip eklemediği belirsiz.

---

## 3) Olay Sınırı Seçimi (OSS)

- **Tek cümle fikir:** Videoda ardışık kareler arasında SPPF vektörü ve tespit kümesi aniden değişen yerleri (sahne geçişi / yeni nesne girişi) seç; durağan uzun kesitlerden tek temsilci al.
- **Neden işe yarayabilir (esin):** Makale #9 (COWAL — ardışık kare kümelerinden temsilci seçimi) ve Makale #11 (video takip / çizge bağlantısı — ardışık kare ilişkisi). Ek olarak #6 (FOCAL — sekans yapısı).
- **Bizde hangi veri kullanılır:** Ardışık kareler (zaman sırası), SPPF-GAP vektörleri, model tahminleri (kutu sayısı ve sınıf kümesi), zaman damgaları. Tahmin yoksa yalnız vektörle çalışır (yedek).
- **Adım adım algoritma (sözde kod):**
  1. Kareleri zaman sırasına diz: `v[0..N-1]`, `sinif[0..N-1]`.
  2. Her `i` için geçiş puanı: `g = 1 - cosine(v[i], v[i-1])`.
  3. Nesne değişimi: `o = jaccard_degisimi(sinif[i], sinif[i-1])` (0..1).
  4. Birleşik puan: `puan[i] = 0.6·g + 0.4·o` (tahmin yoksa `puan[i] = g`).
  5. Yerel maksimumları bul: `puan[i] > puan[i-1]` ve `puan[i] > puan[i+1]` ve `puan[i] > esik`.
  6. Aday sayısı bütçeden azsa kalanları `puan` azalan sırayla (zaman yakınlığı filtresiyle) doldur.
  7. Test ± tampon ve etiketli kareleri çıkar.
  8. En üstteki `butce` kareyi seç.
  9. Gerekçe: "Bu kare, bir önceki kareden SPPF uzayında (… ) ve tespit kümesinde (…) aniden ayrılan bir geçiş noktasıdır".
- **Maliyet (RTX 3050 6 GB):** Vektörler hazır; CPU'da O(N); 5000 kare için < 2 sn. GPU kullanmaz. Tahmin verisi varsa önceden üretilmiş olmalı.
- **Nasıl denenir (100 → 100):** Aynı deney ayarı. Birincil ölçüt mAP50-95. Eşik ve ağırlık (0,6/0,4) deneyden önce sabitlenir; deney sırasında değiştirilmez. Sonuç "ayırt edilemedi" olabilir.
- **Risk / zayıf yan:** Geçiş kareleri bulanık / hareketli olabilir; drone havada asılı kalınca sahte geçişler (titreme) seçilebilir; durağan ama nadir sahneler atlanabilir; eşik ayarı veri setine bağlı.

---

## Ortak deney notu

- 100 → 100 deneyi: aynı 100 tohum karesi, havuz = kalan etiketli kareler − test ± tampon, kâhin (oracle) etiketleri, en az 3 tekrar, sabit test seti.
- Başarı ölçütü: mAP50-95 (birincil), mAP50, sınıf bazlı AP. Eşli farkın mutlak değeri 2 × std'den küçükse "ayırt edilemedi" yazılır; "kazandı" denmez.
- Bu üç yöntem **denenmemiş** önerilerdir. Gerçek veride kazanıp kazanmadıkları ancak deney ile belli olur. Dürüst sonuç: hiçbirinin rastgeleyi geçmesi garanti değildir.

DURUM: BİTTİ