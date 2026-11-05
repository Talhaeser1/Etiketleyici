# 18 — TracIn: Eğitim verisinin etkisini gradyan inişini izleyerek tahmin etmek

## 1) Künye ve doğrulanmış bağlantılar

| | |
|---|---|
| Makale | Garima Pruthi, Frederick Liu, Satyen Kale, Mukund Sundararajan — *Estimating Training Data Influence by Tracing Gradient Descent*, NeurIPS 2020 |
| Bağlantı | https://arxiv.org/abs/2002.08484 (açıldı, 2026-11-06; v3, 14 Kas 2020). Tam metin HTML: https://arxiv.org/html/2002.08484v3 (açıldı, yöntem ayrıntıları buradan okundu) |
| Kıyas | Pang Wei Koh, Percy Liang — *Understanding Black-box Predictions via Influence Functions*, ICML 2017 — https://arxiv.org/abs/1703.04730 (yalnız özet sayfası açıldı) |

Not: Influence Functions için yalnız özet okundu. LiSSA / eşlenik gradyan gibi ters-Hessian yaklaşımlarının adları özet sayfasında geçmiyor; bu belgede onlar hakkında ayrıntı iddia edilmiyor. Özet sayfası yalnız "gradyan ve Hessian-vektör çarpımı" erişimi gerektiğini ve teorinin dışbükey olmayan modellerde geçerliliğini yitirdiğini söylüyor.

## 2) Yöntem adım adım

1. **İdeal TracIn.** Eğitim örneği `z`'nin test noktası `z'` üzerindeki etkisi = eğitim boyunca `z`'nin kullanıldığı her adımda `z'`'nin kaybındaki toplam düşüş. Tüm eğitim örnekleri üzerinden toplanınca `z'`'nin toplam kayıp düşüşüne eşittir (makalede Lemma 3.1). Test noktasının eğitim sırasında bilinmesini gerektirdiği için pratik değildir.
2. **Birinci mertebe yaklaşım.** Her adımdaki kayıp değişimi `η · ∇ℓ(w, z) · ∇ℓ(w, z')` (gradyanların iç çarpımı × öğrenme oranı) ile yaklaştırılır; mini-batch'te batch boyutuna bölünür.
3. **TracInCP (checkpoint sezgiseli).** Her adım yerine kaydedilmiş `k` checkpoint kullanılır:
   `TracInCP(z, z') = Σ_i η_i · ∇ℓ(w_ti, z) · ∇ℓ(w_ti, z')`
   Makaledeki deneylerde 3 (ImageNet: 30., 60., 90. checkpoint) ile 6 (DBPedia) arası checkpoint kullanılmış.
4. **Katman kısıtlaması.** Gradyan yalnız son katman (CIFAR-10) ya da bir tam bağlı katman (ImageNet, DBPedia) üzerinden alınır. Tam bağlı katmanda tek örnek gradyanı rank-1 olduğundan iç çarpım iki küçük iç çarpıma ayrışır (Ek F): O(mn) → O(m+n).
5. **Rastgele izdüşüm (TracInRP, Ek E).** Gradyanlar Gauss matrisiyle küçük boyuta indirilir; iç çarpımın yansız tahmini elde edilir. Ek C, hızlı sorgu için önceden hesaplanmış gradyanlar üzerinde yaklaşık en yakın komşu araması önerir.
6. **Yorum.** Pozitif skor = **proponent** (test kaybını düşürür), negatif skor = **opponent** (artırır).
7. **Checkpoint seçimi (Ek D).** Kaybın çok oynadığı erken checkpoint'lerden kaçın; yakınsamadan sonraki checkpoint'ler az bilgi katar; yalnız son model gürültülü sonuç verir.
8. **Optimizer.** Türetme SGD içindir; Adam gibi optimizer'larda formül değişir, ama yazarlar pratik TracInCP biçiminin benzer kalmasını bekliyor (Remark 3.4). Bu bir beklentidir, kanıt değildir.

**Influence Functions ile fark (TracIn makalesinin anlatımıyla):** Influence Functions "bu örneği atıp yeniden eğitseydik" sorusunu en iyi nokta (optimum) koşulları ve ters Hessian ile yaklaştırır. Ters Hessian maliyetlidir ve teori dışbükey olmayan ağlarda bozulur. TracIn optimum varsaymaz, eğitim yolunu izler, yalnız gradyan + checkpoint + kayıp fonksiyonu ister.

**Makalenin kapsamadığı:** Nesne algılama (object detection) makalede yok. Aşağıdaki YOLO uyarlaması bizim çıkarımımızdır, makalenin sonucu değildir.

## 3) Bizim koda nasıl girer ("etki tahmini" seçeneği olarak)

### Mevcut durum (okunan kod)
- `backend/servisler/video/kare_vektor.py` → `YoloVektorHook`: son `SPPF` modülüne forward hook takar, çıktıyı GAP + L2 normlar. Bu **benzerlik** vektörüdür; panelde "Benzer kareler" adıyla kalmalıdır.
- `backend/isciler/egitim.py` → `egit()`: `model.train(...)` çağrısında `save_period` verilmiyor; sonuçta yalnız `weights/best.pt` ve `weights/last.pt` var. Yani **bugün TracInCP için ara checkpoint yok**.
- `backend/servisler/aktif_ogrenme/oncelik.py`: kare önceliği belirsizlik/entropi/titreme vb. bileşenlerle ve doğal dil `neden` metinleriyle hesaplanıyor; etki skoru yok.

### Hangi katmanın gradyanı
Ultralytics `Detect` başlığında her ölçek (P3/P4/P5) için iki dal var: `cv2[i]` (kutu, DFL; çıkış `4*reg_max = 64` kanal) ve `cv3[i]` (sınıf; çıkış `nc` kanal). Her dalın sonu bir `nn.Conv2d` 1×1 katmanıdır. Öneri: **yalnız bu 6 son 1×1 Conv'un ağırlık + bias gradyanı**.
- YOLOv8n için kaba boyut (nc=3 varsayımıyla): sınıf dalı 3 × (64·3+3) ≈ 0,6 k, kutu dalı 3 × (64·64+64) ≈ 12,5 k → **≈13 k parametre/örnek/checkpoint**. (Kanal sayıları kurulu Ultralytics sürümünde `named_modules()` ile doğrulanmalı; YOLO11'de sınıf dalı farklı — depthwise — yapıdadır, ama son katman yine 1×1 Conv'dur.)
- Sadece bu parametrelerde `requires_grad=True` olduğunda geri yayılım omurgaya inmez → backward ucuzdur.
- Uyarı: 1×1 Conv'un gradyanı tüm anchor konumları üzerinden toplandığı için **rank-1 değildir**; makaledeki Ek F ayrıştırma hilesi doğrudan uygulanmaz. Gerek de yok: 13 k boyutlu düz vektör zaten küçük.

### Kayıp fonksiyonu
- Eğitim karesi `z`: gerçek etiketlerle Ultralytics'in kendi tespit kaybı (`DetectionModel.loss(batch)` → `v8DetectionLoss`: BCE sınıf + CIoU + DFL). Batch sözlüğü `img, cls, bboxes, batch_idx` alanlarını ister (kurulu sürümde doğrulanmalı).
- Önerilen kare `z'`: **etiketi yok**. Bu, nesne algılamada TracIn'in en zayıf noktası. Seçenekler:
  a) Son modelin `conf ≥ eşik` tahminlerini sahte etiket (pseudo-label) yapıp kaybı onunla hesaplamak → skorun anlamı "modelin bu karedeki *kendi kararını* hangi eğitim kareleri destekliyor" olur.
  b) Kayıp yerine tahmin skorunun (ör. en güvenli kutuların sınıf logit toplamı) gradyanı → "güveni hangi kareler yükseltti" anlamı.
  UI'da hangisinin kullanıldığı açıkça yazılmalı. (a) önerilir; ama düşük güvenli (zaten önerilme sebebi olan) kutular sahte etikete girmezse, etki tam da ilgilenilen kutuları kaçırır — bu risk bölüm 7'de.

### Kaç checkpoint
- 3–5 checkpoint (makaledeki 3–6 aralığıyla uyumlu), ilk ~%20 epoch hariç, eşit aralıklı. Örn. 50 epoch → 15, 25, 35, 45.
- Gerekli değişiklik (ileride, bu belge kapsamında yapılmadı): `egit()` içindeki `model.train(...)` çağrısına `save_period=max(1, E // 5)` eklemek; ve her checkpoint'in o anki öğrenme oranını (`lr0`, `lrf`, warmup, `cos_lr` takvimi) kaydetmek.
- Dikkat (kurulu sürümde doğrulanmalı): Ultralytics checkpoint'lerde genellikle **EMA ağırlıkları yarı hassasiyette** saklanır; ham eğitim ağırlığı değildir. Ayrıca `optimizer="auto"` küçük veri setinde AdamW seçebilir. İkisi de TracIn varsayımından sapma; skor "yaklaşık sıralama" olarak sunulmalı.

### Önerilen dosya / fonksiyon yerleşimi
- Yeni servis: `backend/servisler/aktif_ogrenme/etki.py`
  - `son_katman_parametreleri(model)` → `Detect` başlığındaki son 1×1 Conv'lar.
  - `ornek_gradyani(model, img, hedefler)` → 13 k boyutlu `float32` vektör.
  - `egitim_gradyanlari_hazirla(checkpointler, etiketli_kareler)` → `(k, N, D)` dizi, diske `.npy` önbellek (checkpoint hash + etiket dosyası mtime ile geçersiz kılınır).
  - `tracin_skor(sorgu_gradyanlari, egitim_gradyanlari, lr)` → `Σ_i η_i · G_train[i] @ g_query[i]`, proponent/opponent ilk-k.
- Ağır iş (`egitim_gradyanlari_hazirla`) bir işçi süreci olmalı: `backend/isciler/` altında (CLAUDE.md kuralı: işçi `backend.cekirdek.durum`, `backend.api`, Flask içe aktarmaz).
- Sunum: `oncelik.py` içindeki `nedenler()`/`gosterim()` yapısına yeni bir `kaynak="etki"` nedeni olarak değil, **ayrı bir panel sekmesi** olarak eklenmeli; benzerlik ile karıştırılmamalı.
- Yeni API ucu etiketçiye açılacaksa `ETIKETCI_UCLARI`'na eklenmeli (aksi halde 403).

## 4) Hesap maliyeti (100–200 etiketli kare × 1 önerilen kare)

Aşağıdakiler **tahmindir, ölçülmedi** (RTX 3050 6 GB, YOLOv8n, imgsz 640, batch 1).

| Kalem | Tahmin |
|---|---|
| Gradyan boyutu D | ≈13 k float32 ≈ 52 KB |
| Eğitim gradyan önbelleği: 200 kare × 4 checkpoint | 800 × 52 KB ≈ **42 MB** (RAM veya disk) |
| GPU belleği | Model (~3 M param) + tek görüntü aktivasyonları + başlık gradyanı: **< 1 GB** |
| Tek forward + son katman backward | ~15–40 ms |
| Ön hazırlık (200 × 4 = 800 geçiş + checkpoint yükleme) | **~20–60 s**, eğitimden sonra bir kez |
| Bir önerilen kare sorgusu (4 geçiş + 4 adet 200×13k matris-vektör çarpımı) | **< 1 s** |
| Checkpoint diski (4 × ~6–20 MB) | < 100 MB |

**Sonuç: sığar.** Son katmanla sınırlı TracInCP bu donanımda rahat çalışır. Sığmayacak olan: tüm parametreler (~3 M) üzerinden gradyan × 200 × 4 → ~10 GB float32; bu durumda TracInRP (rastgele izdüşüm, ör. 3 M → 1024) gerekir. Tam ağ için önerilmez.

**Daha ucuz alternatif (checkpoint yoksa):** Yalnız `best.pt` ile tek checkpoint'lik son katman gradyan iç çarpımı (veya kosinüsü). Makale tek checkpoint'in gürültülü olduğunu söylüyor; bu yüzden "kaba etki" diye etiketlenmeli. En ucuzu mevcut SPPF-GAP kosinüs benzerliği — ama bu **etki değildir**.

## 5) MYO öğrencisine bir paragraf

İki kare "benzer" ise, model onları içeride benzer sayılarla temsil ediyor demektir: ikisi de akşam çekilmiş, ikisinde de çatı var, ikisi de bulanık olabilir. Ama bu, birinin ötekini *öğrettiği* anlamına gelmez. "Etki" şu soruyu sorar: eğitim sırasında A karesini gösterdiğimizde, model B karesinde daha mı iyi oldu, daha mı kötü? TracIn bunu, eğitimin birkaç anında A'nın modeli ittiği yön ile B'nin modeli itmek istediği yönü karşılaştırarak tahmin eder; yönler aynıysa A, B'ye yardım etmiştir (proponent), zıtsa zarar vermiştir (opponent). Yani benzer görünen bir kare hiç etkili olmayabilir, hiç benzemeyen bir kare ise (ör. yanlış etiketlenmiş bir kare) çok etkili olabilir. Bu yüzden ekranda "benzer kareler" ile "etkili kareler" ayrı başlıklarda gösterilir.

## 6) Etkileşimli demo fikri

- **Panel iki sekmeli:** "Benzer kareler (SPPF)" | "Etkili kareler (TracIn, yaklaşık)". Etki sekmesinde yeşil = proponent, kırmızı = opponent; her küçük resmin yanında checkpoint başına katkı çubuğu (hangi epoch'ta etki ettiği görülür).
- **Checkpoint kaydırıcısı:** 1 → k checkpoint; sıralamanın ne kadar değiştiği gösterilir (kararlılık göstergesi; çok değişiyorsa "emin değiliz" yazar).
- **"Sına" düğmesi (doğrulama deneyi):** En güçlü opponent kareyi geçici olarak çıkar, kısa ince ayar yap (YOLOv8n, 200 kare, 1–2 epoch ≈ 1 dakika tahmini), önerilen karenin kaybı gerçekten düştü mü göster. Veri setine yazmaz, etiket değiştirmez; geçici kopya üzerinde çalışır.
- **Ders modu (tarayıcıda):** 2B noktalar + lojistik regresyon; öğrenci bir noktayı sürükler, her adımda gradyan iç çarpımları canlı toplanır, TracIn ile "çıkarıp yeniden eğit" sonucu yan yana çizilir. Benzerlik (öklid uzaklığı) ile etkinin farklı noktaları seçtiği örnek hazır gelir.

## 7) Riskler

1. **Etiketsiz sorgu:** Önerilen karenin gerçek etiketi yok; sahte etiketle hesaplanan etki "modelin kendi kararını destekleyen kareler" demektir, "doğruyu öğreten kareler" değil. UI bunu açıkça yazmalı.
2. **Asıl ilgilenilen kutular eksik kalabilir:** Kare düşük güven yüzünden önerildiyse, eşik altındaki kutular sahte etikete girmez → etki tam o kutuları ıskalar.
3. **Varsayım sapmaları:** AdamW (Remark 3.4 yalnız beklenti), EMA + FP16 checkpoint, mosaic/augmentasyon (eğitimde kare tek başına görülmedi; biz temiz kare gradyanı alıyoruz), warmup/kosinüs öğrenme oranı. Skor mutlak değil, **sıralama** olarak sunulmalı.
4. **Son katman körlüğü:** Etki yalnız başlık parametreleri üzerinden ölçülür; omurgada öğrenilen ortak özellikler görünmez.
5. **Kayıp ağırlıkları:** Kutu (CIoU+DFL) dalı ~12,5 k, sınıf dalı ~0,6 k parametre; iç çarpım kutu dalı tarafından domine edilebilir. Dallar ayrı normalize edilmeli ya da ayrı gösterilmeli.
6. **Bayat önbellek:** Etiket düzeltilince eğitim gradyanları eskir; önbellek etiket mtime ve checkpoint hash ile geçersiz kılınmalı.
7. **Yanlış güven:** CLAUDE.md "sahte güven üretme" kuralı: skorlar yüzde/olasılık gibi gösterilmemeli; checkpoint'ler arası sıralama tutarsızsa "belirsiz" denmeli.
8. **Bugünkü kod hazır değil:** `save_period` yok → ara checkpoint yok. Bu eklenmeden yalnız tek checkpoint'lik kaba sürüm mümkün.
9. **Ultralytics sürüm bağımlılığı:** `Detect` başlık yapısı, `loss()` imzası ve checkpoint içeriği sürümler arasında değişebilir; uygulama öncesi kurulu sürümde doğrulanmalı.
