# 02 — BADGE: Çeşitli ve Belirsiz Gradyanlarla Toplu Aktif Öğrenme

> Kaynak: makalenin arXiv PDF'i (v2, 24 Şubat 2020) okundu. Bu notta "makale der ki" diye yazılanlar
> PDF'den alınmıştır. "Bizim yorumumuz" / "tahmin" diye işaretlenenler makalede YOKTUR.

## 1) Künye

- **Başlık:** Deep Batch Active Learning by Diverse, Uncertain Gradient Lower Bounds
- **Yazarlar:** Jordan T. Ash (Princeton), Chicheng Zhang (Arizona), Akshay Krishnamurthy, John Langford (Microsoft Research NYC), Alekh Agarwal (Microsoft Research Redmond)
- **Yayın:** ICLR 2020 (konferans bildirisi)
- **Bağlantı:** https://arxiv.org/abs/1906.03671 (arXiv:1906.03671, cs.LG)
- **Kısaltma:** BADGE = *Batch Active learning by Diverse Gradient Embeddings*
- **Problem türü:** Çok sınıflı **sınıflandırma** (softmax + çapraz entropi). Nesne tespiti (YOLO gibi) makalede **denenmemiştir**.

## 2) Yöntem adım adım

Makaledeki Algoritma 1'in sade hâli:

1. **Başlangıç:** Havuzdan (etiketsiz veri) **rastgele M örnek** seç, etiketlet. Makalede M = 100.
2. **İlk model:** Bu M örnekle modeli eğit.
3. Her turda, etiketsiz her örnek x için:
   1. **Hayali etiket:** Modelin en olası tahmini ŷ = argmax p.
   2. **Gradyan gömmesi (gradient embedding):** Kaybın yalnız **son (çıkış) katmanın ağırlıklarına** göre gradyanını, "doğru etiket ŷ'dir" varsayarak hesapla.
      Softmax ağında bu kapalı formüldür (makale, Denklem 1):
      `(g_x)_i = (p_i − 1[ŷ = i]) · z(x)`  —  burada z(x) sondan bir önceki katmanın çıktısı, i sınıf indisi.
      Yani gömme, K tane bloktan oluşur; her blok aynı z(x) vektörünün bir sayıyla ölçeklenmiş hâlidir. Boyut = K × d.
4. **Seçim:** Bu gömmeler üzerinde **k-means++ tohumlama (seeding)** çalıştır, B tane örnek seç (Ek A, Algoritma 2):
   - İlk merkez **düzgün rastgele** seçilir.
   - Sonraki her merkez, örneğin **en yakın seçili merkeze uzaklığının karesi (D²)** ile orantılı olasılıkla çekilir.
5. Seçilenleri etiketlet, etiketli kümeye ekle, modeli yeniden eğit (makalede her turda **sıfırdan** eğitim, ısıtmalı başlangıç yok). 3. adıma dön.

**Neden işe yarıyor (makalenin iddiası):**
- **Uzunluk = belirsizlik.** Önerme 1: `‖g_x^y‖² = (Σ p_i² + 1 − 2p_y)·‖z(x)‖²`. Hayali etiket ŷ en küçük gradyanı verir; yani ‖g_x‖, gerçek etiket ne olursa olsun gradyan büyüklüğünün **alt sınırıdır** (başlıktaki "lower bound"). Model eminse (p tek sınıfa yığılmışsa) vektör kısa olur.
- **Yön = çeşitlilik.** Bloklar z(x) ile ölçeklendiği için gömme, örneğin temsil bilgisini de taşır.
- **k-means++ ikisini birden yakalar.** Uzun (belirsiz) vektörler orijinden ve birbirlerinden uzak olduğu için D² büyük çıkar; benzer örnekler birbirine yakın olduğu için tekrar seçilmez. Ek bir **ağırlık hiperparametresi yoktur**.
- k-DPP ile neredeyse aynı öğrenme eğrisini verir ama çok daha hızlıdır (Şekil 1).

**Deney özeti (makaleden):** SVHN, CIFAR10, MNIST + 4 OpenML veri seti; MLP, ResNet-18, VGG-11; parti büyüklüğü B ∈ {100, 1000, 10000}; 7 yöntem, toplam 231 deney, her biri 5 tekrar. Rakipler: Coreset, Conf, Marg, Entropy, ALBL, Rand.
İkili karşılaştırma matrisinde (Şekil 4, sütun ortalaması, düşük = iyi) PDF'den okunan değerler: BADGE 0.66, Marg 1.56, ALBL 4.08, Conf 5.93, Rand 6.01, Coreset 6.9, Entropy 8.01. Küçük partide (100–1000) BADGE ve Marg en iyidir; büyük partide (10000) Marg düşer, BADGE iyi kalır. Makale ayrıca uyarır: sondan bir önceki katman temsili anlamlı değilse (zayıf mimari / zor veri) **saf çeşitlilik rastgeleden kötü** olabilir.

## 3) Bizim koda nasıl girer / mevcut kodla fark

**Mevcut durum** (`backend/servisler/video/kare_secim.py → akilli_sec`):
- Vektör: `kare_vektor.py → YoloVektorHook`, YOLO'nun **SPPF katmanı** çıktısını uzamsal ortalayıp (mean over H,W) **L2-normlar**. Yani her kare için birim uzunlukta bir **görüntü özelliği** (makaledeki z(x)'e benzer), gradyan değil.
- Puan: `aktif_ogrenme/oncelik.py` bileşenlerinden gelen öncelik puanı (belirsizlik, entropi, titreme, sınıf dengesi vb. ağırlıklı toplam).
- Seçim: ilk kare = **en yüksek puanlı** (deterministik); sonra olasılık ∝ `uzak (D²) × puan`.

**Somut farklar:**

| Konu | BADGE (makale) | Bizim `akilli_sec` |
|---|---|---|
| Uzay | Son katman **gradyan** gömmesi `(p − onehot(ŷ)) ⊗ z` | SPPF özelliği, L2-normlu (her vektör boyu 1) |
| Belirsizlik nereye girer | Vektörün **içine** (boyu); uzaklıkları da değiştirir | Vektörün **dışında**, çarpan olarak: `D² × puan` |
| Belirsizlik ölçüsü | Tek tanım: softmax olasılıklarından | El ile ağırlıklı çok bileşenli puan (hiperparametreli) |
| İlk seçim | Düzgün rastgele | En yüksek puanlı kare |
| Hiperparametre | Yok | Öncelik ağırlıkları var |
| Görev | Sınıflandırma | Nesne tespiti (2 sınıf: insan, taşıt) |

Önemli ayrım (bizim yorumumuz): BADGE'de iki **emin** ama farklı görünümlü kare, gradyan uzayında ikisi de orijine yakın olduğu için **birbirine de yakındır**; bu yüzden ikisi de az seçilir. Bizde vektörler normlu olduğu için bu iki kare arasındaki D² büyük kalır; yalnızca puan çarpanı onları bastırır. Yani bizim yöntem "BADGE benzeri" ama matematiksel olarak **aynı değil**; daha çok "puan ağırlıklı k-means++ (çeşitlilik + harici belirsizlik)" diye adlandırılmalı.

**YOLO için gradyan gömmesine en ucuz yakın yaklaşım (bizim önerimiz, makalede yok):**

YOLOv8-tipi başlıkta sınıf skoru softmax değil, **sınıf başına sigmoid + BCE**'dir. BCE'nin son 1×1 konvolüsyon ağırlıklarına gradyanı yine kapalı formüldür: `(σ(s_c) − ŷ_c) · z_a` (a = çapa/ızgara hücresi, ŷ_c = σ > eşik ise 1, değilse 0). Buradan üç ucuzluk kademesi:

1. **En ucuz (ek ileri geçiş yok):** Mevcut SPPF vektörü z ile kare düzeyi sınıf belirsizliğini blok blok birleştir:
   `g = [ (p̄_insan − ŷ_insan)·z , (p̄_tasit − ŷ_tasit)·z ]` — p̄_c, o karedeki en güvenli c tespitinin skoru (tespit yoksa 0). Boyut 2 × d (yolov8n'de SPPF 256 kanal → 512). Sonra **ağırlıksız** k-means++ (`agirlik = uzak`, puan çarpanı yok, ilk kare rastgele). Bu, `akilli_sec` içinde vektörü önceden ölçeklemekten ibarettir; yeni fonksiyon gerekmez.
2. **Orta:** Hook'u sınıf dalının son konvolüsyonunun **girdisine** tak; en yüksek skorlu N çapa için `(σ − ŷ)·z_a` hesapla, kare başına topla/ortala. Daha sadık ama hook ve çapa seçimi gerekir.
3. **Tam:** Gerçek `loss.backward()` ile son katman gradyanı. Kare başına geri yayılım = pahalı, 6 GB'ta gereksiz.

Kodda dokunulacak yer (öneri, uygulanmadı): `akilli_sec`'e bir mod (ör. `badge=True`) eklenir; bu modda `agirlik = uzak` olur ve vektör dışarıda 1. kademedeki gibi ölçeklenerek verilir. `tekrar_at` ve `yakinlik_uygula` önce/sonra aynen kullanılabilir.

## 4) Maliyet (RTX 3050, 6 GB)

Kesin süre ölçülmedi; aşağıdakiler **tahmindir**.
- **İleri geçiş:** 1. kademe için zaten yapılan YOLO çıkarımı yeterli (SPPF hook + tespit skorları aynı geçişte). Ek GPU maliyeti ≈ 0. 4K kare, model girişine (ör. 640) küçültüldüğü için bellek sorunu kare boyutundan değil parti büyüklüğünden gelir; mevcut `uyarlanan_batch` bunu zaten yönetiyor.
- **k-means++:** Her adımda tüm adaylara uzaklık: O(N · B · D). N = 10 000 kare, B = 100, D = 512 → ~5×10⁸ çarpma-toplama; NumPy ile CPU'da saniyeler mertebesi. Bellek: 10 000 × 512 × 8 bayt ≈ 41 MB.
- **2. kademe:** Çapa başına vektör tutmak bellek ister; yalnız en iyi N çapayı saklamak gerekir.
- **3. kademe (gerçek backward):** Her kare için geri yayılım, çıkarımın kabaca birkaç katı süre ve ek VRAM; bu kart için önerilmez.
- **Yeniden eğitim:** Makale her turda sıfırdan eğitir; bizde 100+100 kare için ince ayar (fine-tune) daha gerçekçidir. Bu, makaleden **sapmadır**.

## 5) MYO paragrafı (sade anlatım)

Elimizde binlerce video karesi var ama hepsini etiketleyecek zamanımız yok. Hangi 100 kareyi etiketlersek model en çok öğrenir? BADGE iki şeye birlikte bakar. Birincisi: **model bu karede ne kadar kararsız?** Model "bu kesin insan" diyorsa o kareden pek bir şey öğrenmez; "yarı yarıya" diyorsa öğrenecek çok şey vardır. İkincisi: **seçtiğim kareler birbirine benziyor mu?** Aynı sahneden 100 kare seçmek, 1 kare seçmekten pek farklı değildir. BADGE her kareyi bir ok (vektör) gibi düşünür: okun boyu kararsızlığı, yönü karenin neye benzediğini gösterir. Sonra uzun ve birbirinden farklı yönlere bakan okları, biraz da şans katarak seçer. Bizim programdaki "Akıllı seç" buna benzer çalışır ama kararsızlığı okun boyuna değil, ayrı bir puana yazar ve seçimde çarpan olarak kullanır.

## 6) Etkileşimli demo fikri

Tek sayfalık, 2 boyutlu bir oyun alanı:
- Ekranda ~300 nokta (kare). Her noktanın rengi sınıf, **saydamlığı belirsizlik** (p kaydırıcıyla değiştirilebilir).
- Üç düğme: **"En belirsiz 10"**, **"k-merkez (yalnız çeşitlilik)"**, **"BADGE (k-means++ gradyan uzayında)"**, dördüncü olarak **"Bizim akilli_sec (D² × puan)"**.
- Seçim adım adım canlandırılır: her adımda D² olasılıkları noktaların boyutuyla gösterilir, seçilen nokta halkayla işaretlenir.
- Yan panelde aynı noktalar **gradyan uzayında** çizilir: emin noktalar orijine toplanır, belirsizler dışa açılır. Öğrenci, BADGE'in neden emin noktaları atladığını gözüyle görür.
- Alt şeritte "seçilen 10 noktanın ortalama belirsizliği" ve "seçilenlerin birbirine ortalama uzaklığı" iki çubukla karşılaştırılır.

## 7) 100 etiket uygunluğu ve riskler

**Uygunluk:** Ölçek makaleyle birebir örtüşüyor: makale de **M = 100 rastgele** başlangıç ve **B = 100** parti ile deneme yapmıştır; bu küçük parti rejiminde BADGE en iyi yöntemler arasındadır. Yani "100 etiketten sonra 100 seç" senaryosu BADGE'in test edildiği aralıktadır — **ancak sınıflandırma için.**

**Riskler:**
1. **Görev farkı:** Makale tespit (kutu + sınıf) denememiştir. Bir karede çok nesne var; kare düzeyine indirgeme (ortalama/toplam) bizim tasarım kararımızdır, doğrulanmamıştır. Emin değiliz.
2. **Kaçırılan nesneler (FN):** Model hiçbir şey görmediği karede skorlar düşüktür → hayali etiket "nesne yok" → gradyan **kısa** çıkar. Yani BADGE, modelin hiç göremediği küçük drone hedeflerini **düşük önceliklendirebilir**. Mevcut `oncelik.py` bileşenleri (küçük nesne, titreme, çelişki) bunu kısmen telafi eder; saf BADGE'e geçmek bunları kaybettirir.
3. **Kalibrasyon:** 100 kareyle eğitilmiş modelin skorları güvenilir olmayabilir; belirsizlik ölçüsü gürültülü olur. Makale bu durumda çeşitliliğin de yanıltıcı olabileceğini söyler (temsil zayıfsa).
4. **Video ardışıklığı:** Komşu kareler neredeyse aynıdır. k-means++ D² bunu azaltır ama tam engellemez; `tekrar_at` ve `yakinlik_uygula` korunmalı.
5. **Sınıf dengesizliği:** BADGE'de sınıf dengesi için ayrı terim yok; az görülen sınıf (ör. taşıt) geride kalabilir.
6. **Rastgelelik:** k-means++ rastgeledir; aynı seed ile tekrar edilebilir ama farklı seed farklı küme verir. Kullanıcıya "kesin en iyi 100" diye sunulmamalı.
7. **Sıfırdan eğitim farkı:** Makale her turda sıfırdan eğitir; ince ayar yaparsak sonuçların aynen aktarılacağı garanti değildir.

**Sonuç:** BADGE fikri bize uygun; en ucuz uyarlama, mevcut SPPF vektörünü sınıf belirsizliğiyle blok blok ölçekleyip ağırlıksız k-means++ yapmaktır. Ama tespit görevindeki etkisi ölçülmeden mevcut puan ağırlıklı `akilli_sec`'in yerine konmamalı; önce aynı videoda A/B karşılaştırması (mAP, 100+100 kare) önerilir.
