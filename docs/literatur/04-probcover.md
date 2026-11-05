# 04 — ProbCover: "Active Learning Through a Covering Lens"

Okuma tarihi: 2026-11-06. Kaynak: arXiv özet sayfası ve arXiv HTML tam metni (aşağıda). PDF dosyası indirildi ama metin olarak çözülemedi; tüm ayrıntılar HTML sürümünden okundu.
Bu notta **"makale diyor"** ile **"bizim önerimiz"** ayrı yazılmıştır. Makalede bulunmayan bir sayı uydurulmamıştır.

## 1) Künye ve doğrulanmış bağlantı

- Başlık: Active Learning Through a Covering Lens
- Yazarlar: Ofer Yehuda, Avihu Dekel, Guy Hacohen, Daphna Weinshall
- Yer / yıl: NeurIPS 2022 (36. konferans, Aralık 2022)
- arXiv: https://arxiv.org/abs/2205.11320 (açıldı; v1 23 Mayıs 2022, son sürüm v3 29 Aralık 2022)
- Tam metin (okunan): https://arxiv.org/html/2205.11320
- Kod: özet sayfası kodun açık olduğunu söylüyor (bağlantı bu notta ayrıca doğrulanmadı).

## 2) Yöntem adım adım (sade dille)

**Ön terimler**
- **Görüntü vektörü (embedding):** Kareyi birkaç yüz sayılık bir listeye çeviren özet. Benzer kareler birbirine yakın vektör verir.
- **Top (ball):** Bir karenin vektörünü merkez alan, δ (delta) yarıçaplı bir küre. İçine düşen kareler "bu kare tarafından örtülmüş" sayılır.
- **Örtme / kapsama (coverage):** Havuzdaki karelerin ne kadarının, seçilen karelerden en az birinin topuna düştüğü.
- **Saflık (purity):** Bir topun içindeki bütün karelerin, merkezle aynı sınıftan olması.

**Fikir (makale diyor):** Etiketli kareler, çevrelerindeki δ yarıçaplı topları "öğretir". Model bir karede ancak o kare bir etiketli karenin topuna düşüyorsa ve top saf ise güvenilir tahmin yapar. Makale bunu bir hata üst sınırıyla yazar (Teorem 1): hata ≤ (örtülmeyen oran) + (saf olmayan topların oranı). Buradan hedef çıkar: **δ sabitken, b tane kare seçip örtülen olasılık kütlesini en büyük yap** ("Max Probability Cover"). Bu problem NP-zor (tam çözümü pratikte imkânsız), bu yüzden açgözlü (greedy) yaklaşık çözüm kullanılır; amaç fonksiyonu "azalan getirili" (submodüler) olduğu için açgözlü çözüm en iyinin en az (1 − 1/e) ≈ %63'ünü garanti eder.

**Algoritma (makale, Alg. 1):**
1. Tüm havuzun vektörlerini çıkar (makalede SimCLR veya DINO gibi kendi kendine öğrenmiş — etiketsiz eğitilmiş — modeller).
2. Bir yönlü çizge (graph) kur: her kare bir düğüm; iki karenin uzaklığı ≤ δ ise aralarında kenar var. Uzaklık Öklid (L2) uzaklığı; ImageNet'te vektörler L2 ile normlanmış.
3. Zaten etiketli kareler varsa (bizde 100 kare), onların örttüğü kareleri "örtülmüş" işaretle ve bu karelere gelen kenarları sil.
4. b kez tekrarla: **örtülmemiş komşusu en çok olan** (çıkış derecesi en yüksek) kareyi seç; onun örttüğü karelere gelen kenarları sil.
5. Seçilen b kareyi etiketlemeye gönder.

Sonuç: ProbCover yoğun bölgelerin ortasından seçer; Core-Set ise aykırı (uç) kareleri seçmeye eğilimlidir (makale, Şekil 1).

**δ yarıçapı nasıl seçilir (makale, Bölüm 3.2):**
- δ büyürse örtme artar ama saflık düşer; küçülürse tersi. İkisinin dengesi gerekir.
- Gerçek etiket olmadığı için saflık tahmin edilir: vektörler üzerinde **k-means (k = sınıf sayısı)** çalıştırılır, küme numarası "sözde etiket" sayılır.
- Seçilen δ: topların **en az α = 0,95'inin saf** kaldığı en büyük δ. α tüm veri setlerinde sabit tutulmuş.
- Ablasyon (Şekil 9, CIFAR-10): bütçe arttıkça daha küçük δ daha iyi. Somut δ sayıları metinde yalnız iki yerde var: ImageNet için δ = 0,55 (ortalama derece 24), CIFAR-10 SCAN vektörleriyle δ = 0,8. Diğer veri setlerinin δ değeri yalnız grafikte, metinde yok.

**Bütçe (makale):** Ana deneylerde her turda b = sınıf sayısı (sınıf başına ~1 örnek). Yani makale **çok düşük bütçe** için yazılmıştır. Yüksek bütçede ProbCover en zayıf yöntem çıkmış; orada Core-Set daha iyi (Şekil 10). Makale iki yöntemi gevşek anlamda "ikiz" (dual) görür: ProbCover δ'yı sabitleyip örtmeyi büyütür, Core-Set örtmeyi %100'de sabitleyip δ'yı küçültür.

**Sonuçlar (makale):** Düşük bütçede rastgele seçim, TypiClust ve Core-Set'ten iyi; yarı denetimli öğrenmede (FlexMatch) fark büyük. Kesin doğruluk sayıları metinde değil yalnız grafiklerde; bu yüzden burada sayı verilmiyor.

**Makalenin kabul ettiği sınırlar:** Anlamlı bir vektör uzayı şart (ham piksel uzaklığıyla "ciddi düşüş"); δ tek ve sezgisel (heuristic) seçiliyor; yalnız sınıflandırma veri setlerinde denenmiş.

## 3) Bizim koda nasıl girer

**Mevcut durum (kod okundu):**
- `backend/servisler/video/kare_secim.py`: `kume_sec` (k-means, küme başına bir kare), `k_merkez_sec` (Core-Set açgözlü k-merkez), `akilli_sec` (uzaklık × öncelik puanı, k-means++ tarzı). Hepsi `(kareler, vektorler, ..., butce, seed)` imzalı, saf numpy, yan etkisiz. ProbCover tam bu ailenin üyesidir.
- `backend/servisler/video/kare_vektor.py`: `l2_normla` hazır (ProbCover L2 uzaklığı ile uyumlu). `GoruntuVektoru` DINOv2/CLIP için yazılmış ama bu makinede **kurulu değil**. `YoloVektorHook` aktif YOLO'nun son SPPF katmanını ortalayıp (GAP) L2 normlanmış vektör verir; ek model yüklemez.
- `backend/isciler/kare_secim.py` → `secim_isini_calistir`: `yontem == "cesitli"` dalı tüm kareler için vektör çıkarıp `kume_sec`/`k_merkez_sec` çağırır (`a["kumeleme"]` ile seçilir). `yontem == "akilli"` dalı YOLO vektörünü **yalnız aday kareler** için çıkarır. Etiketli kareler `job["mevcut"]` ile `yakinlik_uygula` içinde adaylardan çıkarılıyor.
- `backend/servisler/aktif_ogrenme/oncelik.py`: `@bilesen` fonksiyonları **tek bir karenin** ham ölçüsünü (ozet.json kaydı `k`) 0..1 değere çevirir ve ağırlıkla toplanır. Pasif `goruntu_cesitliligi` bileşeni (`k["cesit"]`) zaten "etiketlilere benzemezlik" yer tutucusudur.

**Öneri (bizim):** ProbCover **ayrı bir seçim yöntemi** olmalı, `oncelik.py`'ye `@bilesen` olarak girmemeli. Neden: ProbCover kare başına bağımsız bir puan üretmez; bir kare seçilince komşularının değeri düşer (puan seçime bağlı değişir). `@bilesen` imzası `f(k, b)` tek karelik sabit puan bekler; içine sıkıştırmak açgözlü güncellemeyi bozar.

Somut yerleşim:
1. `kare_secim.py`'ye `k_merkez_sec` yanına `kapsama_sec(kareler, vektorler, butce, *, delta, etiketli=())` (ad önerisi) eklenir: blok blok uzaklık → seyrek komşu listesi → açgözlü seçim. `etiketli`, 100 etiketli karenin vektör satırlarıdır (adım 3'ün ön-örtmesi için şart).
2. Yardımcı `delta_sec(vektorler, k, alfa=0.95)`: mevcut `kume_sec` içindeki k-means motoru (`kume_motoru`: faiss/sklearn) yeniden kullanılır, ayrı kümeleme yazılmaz.
3. İşçide `a["kumeleme"]` değerlerine `"kapsama"` eklenir (`cesitli` dalı), ya da `akilli` dalına alternatif olarak bağlanır. Arayüzde yeni bir "Kapsama" seçeneği; mevcut id'ler değişmez.
4. Yan ürün: açgözlü adım sonunda her aday karenin "örtülmemiş komşu sayısı" `oncelik.py`'deki pasif `goruntu_cesitliligi` bileşeninin (`cesit`) değeri olarak kullanılabilir — tek seferlik, sıralamadan bağımsız bir yaklaşık puan olarak. Bu ikincil bir kullanımdır.

**Gerekli girdi:**
- Havuzdaki **tüm** kareler + **100 etiketli kare** için aynı modelden vektör. Şu an `cesitli` dalı bunu yapıyor ama DINOv2/CLIP kurulu değil; `akilli` dalı YOLO vektörünü yalnız adaylara çıkarıyor. Yani ya YOLO hook'u tarama döngüsünde tüm karelere uygulanmalı (zaten her kare için `tahmin` çağrılıyor; ek çıkarım gerekmez), ya da DINOv2 kurulmalı.
- δ (veya α), bütçe (100), seed (yalnız k-means için; açgözlü adım deterministik, eşitlikte kare numarası ile kırılmalı — mevcut `np.lexsort((no, ...))` alışkanlığıyla aynı).

## 4) Hesap maliyeti (RTX 3050 6 GB dizüstü, 1000–5000 kare)

Makalenin kendi rakamları (App. E): ImageNet'te n = 1.281.167, d = 384 için çizge kurma O(n²d), tek A4000 GPU'da ~10 dk; seyrek COO saklama, δ = 0,55'te ortalama derece 24, toplam 12 GB; seçim CPU'da ~15 dk (1000 örnek). Bizim havuz bundan ~250–1300 kat küçük.

Bizim hesap (tahmin, ölçülmedi):
- **Vektör çıkarma** asıl maliyettir. YOLO hook kullanılırsa tarama sırasında zaten yapılan tahminden gelir → ek GPU maliyeti ~0. DINOv2-small kullanılırsa 224×224 girişle kare başına çok kısa; 6 GB'ye rahat sığar (`uyarlanan_batch` bellek hatasında batch'i yarıya indiriyor).
- **Tam uzaklık matrisi:** n = 5000 → 5000² × 4 bayt = **100 MB** (float32). n = 1000 → 4 MB. Dizüstü RAM'ine sığar; GPU gerekmez. Yine de bellek güvenliği için 512–1024 satırlık bloklarla hesaplayıp yalnız ≤ δ olanları tutmak tercih edilir.
- **Seyrek komşuluk çizgesi:** kenar sayısı = n × ortalama derece. Örnek: 5000 kare × 50 komşu = 250.000 kenar × (2 int32 indeks) ≈ 2 MB. **Video riski:** ardışık kareler neredeyse aynı olduğu için durağan sahnelerde derece yüzlere çıkabilir; en kötü durumda tam yoğun (25 M kenar ≈ 200 MB int32 çiftleri) — hâlâ sığar ama δ çok büyük demektir.
- **Açgözlü seçim:** 100 adım × O(kenar) → milisaniye–saniye düzeyi, saf numpy.
- **δ seçimi:** birkaç δ adayı için k-means + saflık sayımı; 5000 karede sklearn MiniBatchKMeans saniyeler.

Sonuç: 1000–5000 karede ProbCover'ın kendisi ihmal edilebilir; darboğaz 4K karelerin videodan okunması ve vektör çıkarmadır (mevcut işçide zaten var).

## 5) MYO öğrencisine bir paragraf

Elinde 5000 drone karesi var, ama yalnızca 100 tanesini daha etiketleyebiliyorsun. Her kareyi bir harita üzerinde nokta gibi düşün: birbirine benzeyen kareler yakın durur. Etiketlediğin her kare, çevresinde belli büyüklükte bir "şemsiye" açar; şemsiyenin altındaki benzer kareleri model artık tanır. ProbCover şunu sorar: "Şemsiyeyi nereye açarsam en çok, henüz şemsiye altında olmayan kareyi korurum?" En kalabalık, henüz korunmamış yeri bulur, oraya bir kare seçer, sonra o bölgeyi "korunmuş" sayıp bir sonraki kalabalık yere geçer. Şemsiyenin boyu (δ) önemlidir: çok büyükse altına hem insan hem taşıt dolu kareler karışır ve öğretim bulanıklaşır; çok küçükse 100 kare ancak küçük bir alanı korur. Bu yöntem modelin "eminim/emin değilim" demesine hiç bakmaz; bu yüzden model henüz zayıfken (az etiket varken) güvenlidir.

## 6) Etkileşimli demo fikri

"Şemsiye oyunu" (tek HTML sayfası, tasarım sistemi `frontend/tasarim.css` bileşenleriyle):
- Ekranda 2B'ye indirilmiş (ör. PCA ile) ~600 nokta: gerçek bir videonun kare vektörleri ya da yapay kümeler. Etiketli 100 kare dolu daire.
- Kaydırıcı: δ. Değişince her noktanın topu çizilir; üstte iki ölçü (`.olcu`): **Örtme %** ve **Tahmini saflık %** (k-means sözde etiketiyle). Öğrenci ikisinin ters yönde hareket ettiğini görür.
- "Bir adım seç" düğmesi: açgözlü adımı tek tek oynatır; seçilen kare parlar, yeni örtülen noktalar renk değiştirir, yanında "bu kare 37 yeni kareyi örttü" yazar (sebep gösterimi — CLAUDE.md'deki "neden önerildiğini açıkla" kuralına uygun).
- Karşılaştırma sekmesi: aynı noktalarda `k_merkez_sec` (Core-Set) ve rastgele seçimin örtme eğrisi; Core-Set'in uç noktalara gittiği gözle görülür.
- Fare noktanın üstüne gelince küçük kare önizlemesi.

## 7) 100 etiket senaryosuna uygunluk ve riskler

**Uygunluk: büyük ölçüde evet, ama doğrudan değil.**
- Bütçe tarafı uyuyor: makale çok düşük bütçede (sınıf başına ~1) güçlü; bizde 100 + 100 kare, 2 sınıf → sınıf başına onlarca örnek. Bu, makalenin "düşük bütçe" bölgesinin üst kenarı ya da dışı olabilir. Makalenin kendi ablasyonu bütçe büyüdükçe daha küçük δ istediğini söylüyor; bizde δ'nın makaledeki kuraldan küçük çıkması beklenebilir. Hangi bölgede olduğumuz **belirsiz**; rastgele 100 tabanına karşı denenmeden söylenemez.
- Ön-örtme adımı (etiketli kareleri önceden örtülmüş sayma) bizim "100 etiketliden sonra" sorumuza birebir karşılık gelir.

**Riskler:**
1. **Makale sınıflandırma için.** Bir kare = bir etiket varsayımı var. Drone karesinde onlarca insan ve taşıt bir arada; "saf top" kavramı ve **k = sınıf sayısı = 2** ile δ seçimi anlamsızlaşır (2 kümeli k-means sahneyi değil, belki gece/gündüz ayrımını yakalar). Bizim önerimiz (makalede yok): δ'yı saflıkla değil, örn. "hedef ortalama derece" ya da "100 kareyle %X örtme" ile seçmek, veya k'yi sahne sayısı gibi daha büyük tutmak. Bu uyarlama denenmemiştir.
2. **Vektör kalitesi kritik** (makale: ham uzaklıkla ciddi düşüş). Bizde DINOv2/CLIP kurulu değil. YOLO SPPF+GAP vektörü 100 karede eğitilmiş bir algılayıcıdan gelir: tüm kareyi ortaladığı için 4K karede küçük insan/taşıtı neredeyse hiç taşımayabilir; daha çok arka planı (yol, tarla, gökyüzü) kodlar. Bu durumda ProbCover "arka plan çeşitliliği" seçer, nesne çeşitliliği değil.
3. **Video kopyaları:** ardışık kareler aynı noktaya yığılır; en kalabalık bölge genellikle drone'un uzun süre havada asılı kaldığı sahnedir. ProbCover oradan bir kare alır ve bölgeyi örter (bu iyi), ama δ küçükse aynı sahneden birkaç kare alabilir. Mevcut `yakinlik_uygula` (zaman payı) sonradan bazı seçimleri düşürür ve 100'den az kare kalabilir — açgözlü sıra uzun tutulup yedeklerden doldurulmalı (işçi bunu `sira` listesiyle zaten yapıyor).
4. **Belirsizliği yok sayar.** Kullanıcının pilot deneyinde belirsizlik (B) en iyi çıktı (tek seed, kesin değil, bkz. 00-liste.md). ProbCover tek başına bunu kaybeder; makalenin "dual" önerisi ve TypiClust ekibinin yaklaşımı bütçe büyüdükçe belirsizlik/Core-Set tarafına geçmektir. Pratik kombinasyon (bizim önerimiz): önce `oncelik.py` puanıyla aday havuzunu daralt (`akilli` dalındaki `aday_carpani` mantığı), sonra havuz içinde ProbCover ile ört.
5. **Ölçüm gerekiyor:** ProbCover'ın bu veri setinde rastgele ve `kume_sec(temsilci="merkez")`'den iyi olduğu iddia edilemez; birden çok seed ile mAP50-95 karşılaştırması yapılmadan "daha iyi" denmemeli.
