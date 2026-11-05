# 14. PPAL: Plug and Play Active Learning for Object Detection

> Okuyucu notu: Bu dosyada makaleden alınan her bilgi, 2026-11-06'da arXiv'den indirilen tam metinden (v2, 14 Mart 2024) okundu.
> "Bizim tahminimiz" diye işaretlenen sayılar makalede yoktur; ölçülmemiştir.

## 1) Künye ve doğrulanmış bağlantı

| Alan | Değer |
|---|---|
| Başlık | Plug and Play Active Learning for Object Detection |
| Yazarlar | Chenhongyi Yang, Lichao Huang, Elliot J. Crowley (Edinburgh Üniversitesi; Horizon Robotics) |
| Yer / yıl | CVPR 2024 (arXiv ilk sürüm Kasım 2022, v2 Mart 2024) |
| Bağlantı | https://arxiv.org/abs/2211.11612 (açıldı, tam metin PDF okundu) |
| Kod | https://github.com/ChenhongyiYang/PPAL (makalede verilen adres; depo açılıp incelenmedi) |
| Deney ortamı | MMDetection, ResNet-50, 8 adet RTX 2080 Ti, her turda 26 epoch eğitim |

**Aktif öğrenme (active learning)**: Modelin, etiketlenmemiş görüntüler arasından "bunu etiketlersen en çok öğrenirim" dediklerini seçmesi.
**Plug and play** ("tak-çalıştır"): Yöntem algılayıcının mimarisine ya da eğitim koduna dokunmaz; yalnızca modelin çıktılarını kullanır. Bu yüzden YOLO'ya uyarlanabilir.

## 2) Yöntem adım adım

PPAL iki aşamalıdır: önce **belirsiz** kareleri toplayıp geniş bir aday havuzu kurar, sonra bu havuzdan **birbirine benzemeyen** kareleri seçer.

### Aşama 1: Difficulty Calibrated Uncertainty Sampling (DCUS, "zorluğa göre düzeltilmiş belirsizlik örneklemesi")

1. **Kutu zorluğu.** Eğitim sırasında her tahmin kutusu `b`, eşleştiği gerçek kutu `b̂` ile karşılaştırılır:
   `q = 1 − P^ξ · IoU^(1−ξ)`.
   `P` = modelin doğru sınıfa verdiği olasılık, `IoU` = iki kutunun örtüşme oranı (0 hiç örtüşmüyor, 1 tam üst üste). `ξ = 0,6`.
   Yani kutu hem sınıfta hem konumda iyiyse `q` küçük, kötüyse büyüktür. Böylece **sınıflandırma** ve **konumlama** zorluğu tek sayıda birleşir.
2. **Sınıf zorluğu.** Her sınıfın zorluğu `d_c` (başlangıçta 1) eğitim boyunca **üstel hareketli ortalama** (EMA: eski değeri yavaşça yeni ölçümlere doğru kaydıran ortalama) ile güncellenir; momentum `m0 = 0,99`. Bir batch'te o sınıftan kutu yoksa momentumu `m0` ile çarpılarak küçültülür, böylece seyrek sınıflar da benzer hızda güncellenir.
3. **Zorluk katsayısı.** Tur sonunda her sınıfa bir ağırlık verilir:
   `w_c = 1 + α·β·log(1 + γ·d_c)`, `γ = e^(1/α) − 1`, `α = 0,3`, `β = 0,2`.
   Not (bizim hesabımız): `d_c = 1` iken `w_c = 1 + β`. Yani ağırlık **1 ile 1,2 arasında** kalır; en zor sınıf en kolaydan en fazla %20 daha değerli sayılır.
4. **Kare belirsizliği.** Etiketsiz her kare için, tespit edilen her kutunun **entropisi** (olasılıklar ne kadar dağınıksa o kadar büyük olan belirsizlik ölçüsü) sınıf ağırlığıyla çarpılıp **toplanır**:
   `U(I) = Σ_kutular w_c · H(p)`. Tek aşamalı algılayıcılarda (YOLO gibi) `H` iki sınıflı (ikili) entropidir.
5. **Aday havuzu.** Kareler `U`'ya göre sıralanır, en belirsiz `δ · bütçe` kare alınır. `δ` = "bütçe genişletme oranı", varsayılan **4**.

### Aşama 2: Category Conditioned Matching Similarity (CCMS, "sınıfa bağlı eşleştirme benzerliği")

1. Her karedeki her nesne üç şeyle tanımlanır: **görsel vektör** `f` (öznitelik haritasından kutunun yerinden alınan sayı listesi), **tespit skoru** `t`, **sınıf** `c`.
2. A karesindeki her nesne, B karesinde **aynı sınıftan** en benzer nesneyi bulur: benzerlik = kosinüs benzerliği + 1 (0 ile 2 arası). B'de o sınıftan nesne yoksa benzerlik 0.
3. A'nın B'ye benzerliği = nesne benzerliklerinin **skor ağırlıklı ortalaması**. Simetri için A→B ve B→A ortalaması alınır.
4. **Seçim.** Havuzdan bütçe kadar kare seçmek için önce **k-Center-Greedy** (her adımda seçilenlere en uzak kareyi ekleyen açgözlü yöntem) çalışır. Bu tek başına uç (aykırı) kareleri sevdiği için sonuç, **k-means++** ile 100 tur iyileştirilir. Küme ortalaması hesaplanamadığından her kümenin yeni merkezi, kümedeki diğer karelere toplam benzerliği en yüksek **gerçek kare** olur (medoid).

### Makalenin önemli bulguları (Tablo 1, Pascal VOC, RetinaNet)

| Aşama 1 / Aşama 2 | %7,5 etiket | %20 etiket |
|---|---|---|
| Rastgele / yok | 51,5 | 66,6 |
| Entropi / yok | 58,5 | 70,9 |
| DCUS / yok | 60,5 | 71,6 |
| DCUS / rastgele | 60,3 | 72,0 |
| **DCUS / Global** (ortalama alınmış omurga haritası) | **58,8** | 71,8 |
| DCUS / CCMS | **60,8** | **72,6** |

- **Global benzerlik** (tüm öznitelik haritasının ortalaması), ikinci aşamada **rastgele seçimden bile kötü** çıktı. Nedeni: kalabalık karelerde ortalama, baskın nesneye kayar, küçük nesneleri görmez.
- Sınıf ağırlığını **sınıf frekansından** türetmek (DCUS-Freq) gerçek zorluktan türetmekten kötü çıktı: az görülen sınıf her zaman zor sınıf değildir.
- Yazarların ana çıkarımı: **ilk turlarda belirsizlik, sonraki turlarda çeşitlilik** daha önemli.
- Havuz oranı `δ` ≈ 4 en iyi; `δ = 6` erken turlarda zarar veriyor (havuza "emin" kareler giriyor), `δ < 3` geç turlarda zarar veriyor (çeşitlilik yetmiyor).
- Entropi yerine başka belirsizlik ölçüleri benzer sonuç verdi; olasılık farkı (margin) ilk turlarda zayıf kaldı.

## 3) Bizim koda nasıl girer

### Şu an kodda ne var?

`backend/isciler/kare_secim.py` içindeki **`akilli`** yöntemi zaten iki aşamalıdır:

1. Her kare `P.hesapla(...)["oncelik"]` ile puanlanır (`oncelik.py`, `@bilesen` bileşenleri; güvenler `kalibrasyon.py` ile kalibre edilmiş).
2. En yüksek puanlı `aday_carpani × bütçe` kare aday olur (`kare_secim_is.py` varsayılanı **2**).
3. Adaylar için `YoloVektorHook` (`kare_vektor.py`) **SPPF katmanının global ortalamasını** (GAP) alır.
4. `akilli_sec` (`video/kare_secim.py`) bu vektörlerde **puan × uzaklık²** ile olasılıklı seçim yapar (k-means++ tohumlamasına benzer, D² örnekleme).

| PPAL parçası | Kodda karşılığı | Durum |
|---|---|---|
| Aşama 1: kutu entropisi | `@bilesen("entropi")`: ikili entropi, ama kutuların **ortalaması**; PPAL **toplam** kullanır | Kısmen |
| Aşama 1: sınıfa göre ağırlık | `@bilesen("sinif_dengesi")`: **frekansa** göre (ters frekans). Makalede bunun benzeri (DCUS-Freq) daha kötü çıktı | Benzer fikir, farklı ölçü |
| Aşama 1: sınıf zorluğu `d_c` (P ve IoU birleşimi) | Yok. Ama `kalibre_et` (`backend/isciler/egitim.py`) doğrulama karelerinde zaten tahmin–gerçek eşleştirmesi yapıyor (`K.ornekler` → `O.sinif_eslesmeleri`) | Altyapı var, hesap yok |
| Aşama 1: aday havuzu | `aday_carpani` (2); PPAL 4 öneriyor | Var |
| Aşama 2: benzerlik | SPPF GAP vektörü = makaledeki **"Global"** benzerlik | Var ama makaleye göre zayıf tür |
| Aşama 2: kutu düzeyi, sınıfa bağlı benzerlik (CCMS) | Yok | Yok |
| Aşama 2: k-Center-Greedy + k-means++ medoid | `k_merkez_sec` (k-merkez var), `akilli_sec` (D², puan ağırlıklı); medoid iyileştirmesi yok | Kısmen |

`kalibrasyon.py` PPAL'ın parçası değildir. PPAL ham olasılık kullanır. Ancak kalibre güvenle entropi hesaplamak daha doğru bir belirsizlik verir, çelişmez.

**Kısa cevap:** Aşama 1 (DCUS) **kısmen** var (entropi, aday havuzu, eşleştirme altyapısı). Aşama 2 (CCMS) **yok**; yerine makalenin kötü bulduğu global benzerlik kullanılıyor.

### Önerilen yerleşim (kod yazılmadı, yalnızca plan)

**Ayrı seçim mi, `@bilesen` mi?** DCUS'un `U(I)`'sı bir **toplamdır** (sınırsız). `hesapla` ise bileşenleri 0–1'e kırpıp ağırlıklı ortalar; bu, U'yu diğer 15 bileşen arasında sulandırır. Bu yüzden:
- **Seçim için ayrı yol:** `kare_secim.py` işçisinde yeni bir yöntem (ör. `yontem == "ppal"`): aday havuzu **yalnızca** `U(I)` ile sıralanır, `aday_carpani = 4`.
- **Öncelik listesi için isteğe bağlı `@bilesen`:** `@bilesen("zorluk_entropi", ..., guven=True, faz=4)`; değer `1 − exp(−U/k)` gibi doygunlaşan bir dönüşümle 0–1'e çekilir. Bu yalnızca "neden önerildi" gösterimi içindir; PPAL'ın kendisi değildir.

**Aşama 1 dosyaları:**
- `backend/isciler/egitim.py` → `kalibre_et`: aynı eşleştirmeden her eşleşen kutu için `q = 1 − p^0,6 · IoU^0,4`, sınıf başına ortalama `d_c`. `sinif_eslesmeleri` IoU'yu yalnızca 10 eşik (0,50–0,95) olarak tutuyor; gerçek IoU için `O.iou_matrisi` doğrudan kullanılmalı. Sonuç `kalibrasyon.json` yanında saklanır.
  Uyarlama notu: Makale `d_c`'yi **eğitim sırasında** EMA ile hesaplar. Ultralytics'in kayıp fonksiyonuna girmek "tak-çalıştır" ruhuna aykırı ve zor olduğundan, eğitim **sonrası** doğrulama/etiketli karelerde hesaplamak bizim uyarlamamızdır (makalenin yarı denetimli deneyi de zorluğu "etiketli görüntülerden" hesapladığını söylüyor).
- `backend/servisler/aktif_ogrenme/oncelik.py`: `w_c` formülü ve `U(I)` için küçük bir saf fonksiyon (ör. `zorluk_katsayisi(d, alfa, beta)`, `dcus_puani(skorlar, siniflar, w)`). İkili entropi zaten `_entropi`'nin arkasındaki ölçüde var; tekrar yazılmamalı, ortak yardımcıya taşınmalı.

**Aşama 2 dosyaları:**
- `backend/servisler/video/kare_vektor.py` → `YoloVektorHook`'un yanına `YoloKutuVektorHook`.
- `backend/servisler/video/kare_secim.py` → `ccms_matrisi(kutu_listesi)` (saf numpy) ve seçim döngüsü. `akilli_sec` ile döngü tekrarını önlemek için uzaklığı "vektörden" ya da "hazır matristen" alabilen tek bir iç fonksiyon önerilir (CCMS'de uzaklık = 2 − S).

### Kutu düzeyi vektörler YOLO'dan nasıl alınır?

Ultralytics YOLO'nun `Detect` başlığı üç öznitelik haritası alır: P3 (adım 8), P4 (adım 16), P5 (adım 32).
1. `model.model.model[-1]` (Detect) modülüne **forward_pre_hook** takılır; girdi listesi `[P3, P4, P5]` saklanır. Mevcut `YoloVektorHook` deseni aynen izlenir: ilk predict'ten (fuse/warmup) sonra bağla, her karede sıfırla, `__exit__`'te sil.
2. Son kutular orijinal 4K koordinatındadır; ağın girdisi ise **letterbox** (oran korunarak küçültülmüş, kenarları dolgulu) görüntüdür. Girdi boyutu `H_in = P3.h × 8`, `W_in = P3.w × 8`; ölçek `r = min(H_in/H, W_in/W)`, dolgu `((W_in − W·r)/2, (H_in − H·r)/2)`. Kutu bu dönüşümle girdi koordinatına çevrilir.
3. Kutu boyuna göre bir seviye seçilir (küçük kutu → P3) ve `torchvision.ops.roi_align(..., spatial_scale=1/adım, output_size=1)` ile kutu vektörü alınır; L2 normlanır.
4. Kare başına en yüksek skorlu en fazla ~30 kutu tutulur (bizim önerimiz; hesap süresini sınırlar).

Dikkat: `akilli` yönteminde tarama SAHI ile (parçalı) yapılabiliyor, ama vektör geçişi `tahmin(img, False)` ile tam karede. Kutu vektörleri ile kutular **aynı geçişten** gelmelidir; aksi halde SAHI'nin bulduğu küçük kutunun tam karede karşılığı olmayabilir.

## 4) Hesap maliyeti (RTX 3050, 6 GB)

Makale süre ölçümü vermiyor; aşağıdakiler **bizim tahminimizdir, ölçülmedi**.

| İş | Maliyet | Not |
|---|---|---|
| Sınıf zorluğu `d_c` | Ek çıkarım yok | `kalibre_et` zaten doğrulama karelerini tahmin ediyor; yalnızca formül eklenir |
| Aşama 1 puanı `U(I)` | Ek çıkarım yok | Tarama zaten her kareyi tahmin ediyor |
| Kutu vektörleri | Havuzdaki kareler için bir geçiş (δ=4, bütçe 100 → 400 kare) | Bugün de 200 kare için bu geçiş yapılıyor; 2 katına çıkar. `roi_align` ihmal edilebilir; VRAM'e P3–P5 haritaları (640 girdide birkaç MB) eklenir |
| CCMS matrisi | 400×400 kare çifti; kare başına ≤30 kutu, 2 sınıf | Sınıf başına ≤12 000 kutu; parça parça (chunk) kosinüs çarpımıyla CPU'da saniyeler, GPU'da daha hızlı. Tam 12k×12k float32 matris ~0,6 GB olur; bu yüzden parçalı hesap şart |
| k-Center-Greedy + 100 tur k-means++ | 400×400 matris üzerinde | Önemsiz |

Sonuç: Eğitim gerektirmez, yeni model yüklemez; 6 GB'a sığar. En pahalı kısım 4K karelerin ikinci kez okunup tahmin edilmesidir.

## 5) MYO öğrencisine bir paragraf

Bir öğretmen düşün: sınıfta 1000 soru var ama yalnızca 100'ünün cevabını öğrenciye gösterebilir. PPAL önce öğrencinin "en çok tereddüt ettiği" 400 soruyu ayırır; özellikle öğrencinin zayıf olduğu konudaki (örneğin taşıtlar insanlardan zor çıkıyorsa taşıt) tereddütleri biraz daha önemli sayar. Sonra bu 400 soru içinden birbirinin kopyası olmayan 100'ünü seçer. Benzerliği ölçerken soruların "genel görünüşüne" değil, içindeki **nesnelere tek tek** bakar: bir karedeki insan, diğer karedeki en benzer **insanla**, taşıt en benzer **taşıtla** karşılaştırılır. Böylece "ikisi de gri yol fotoğrafı" diye farklı sahneler aynı sayılmaz, küçük nesneler gözden kaçmaz.

## 6) Etkileşimli demo fikri

**"İki aşamalı seçici" sayfası** (tek HTML, `frontend/tasarim.css` bileşenleriyle):
- **Sol panel, Aşama 1:** `d_insan`, `d_tasit`, `α`, `β` kaydırıcıları. Anında `w_c` eğrisi ve "en zor sınıf en fazla %X daha değerli" yazısı. Örnek 20 kare, `U(I)` çubuk grafiğiyle sıralanır; `δ` kaydırıcısı havuz sınırını çizgiyle gösterir.
- **Sağ panel, Aşama 2:** Her kare, içindeki kutular renkli noktalar (insan mavi, taşıt turuncu) olarak çizilir. İki kare tıklanınca hem **Global** hem **CCMS** benzerliği yan yana gösterilir; CCMS'de eşleşen nesneler arasında çizgi çekilir.
- **Alt şerit:** "Rastgele / yalnız belirsizlik / Global / CCMS" seçimleri aynı oyuncak veride yan yana; seçilen karelerin video zaman çizgisindeki yerleri işaretlenir (komşu karelerin kümelenip kümelenmediği görülür).
- Gerçek veriyle bağlanırsa: `aday_vektorleri.npz` ve seçim kaydı (`kare_secim.py` işçisinin yazdığı JSON) okunup gösterilebilir; yalnızca **okur**, etiket yazmaz.

## 7) 100 etiket senaryosuna uygunluk ve riskler

**Uygun yanlar**
- Mimariye dokunmuyor; YOLO + Ultralytics ile uyumlu. Altyapının çoğu (aday havuzu, eşleştirme, hook deseni) zaten var.
- Kullanıcının pilot deneyinde belirsizlik (B) en iyi çıktı; makale de "ilk turlarda belirsizlik daha önemli" diyor. Aşama 1 bunu destekler.
- Drone kareleri çok nesneli; makalenin global benzerlik eleştirisi doğrudan bize uyuyor. Bugünkü SPPF-GAP, küçük insanları ortalamada yok edebilir.

**Riskler ve belirsizlikler**
- **Ölçek farkı:** Makalenin en küçük senaryosu Pascal VOC'ta %5 başlangıç (~800 görüntü) + tur başına %2,5 (~400). Bizim 100+100 bundan çok küçük; sonuçların bize taşınacağı **kanıtlanmış değil**.
- **Az sınıf:** Yalnızca 2 sınıf (insan/taşıt) var ve `w_c` en fazla 1,2. DCUS'un sınıf ağırlığı etkisi küçük kalabilir; asıl kazanç entropi toplamından gelir.
- **Zorluk tahmini gürültülü:** 100 karenin doğrulama payı küçük; `d_c` birkaç düzine kutudan hesaplanır. Bu yüzden ilk turda `w_c = 1` (yani düz entropi toplamı) güvenli bir başlangıçtır.
- **Toplam entropi kalabalık kareyi kayırır:** `conf = 0,05` ile çok sayıda zayıf kutu `U`'yu şişirir. Makale tespit eşiğini metinde belirtmiyor; eşik ve kutu sınırı (ör. en fazla 100) belirlenmeli.
- **4K'da küçük nesne:** 640 girdide 4K kare ~6 kat küçülür; 20 piksellik insan ~3 piksele iner, P3'te bir hücrenin altında kalır. Kutu vektörü anlamsızlaşabilir. Çözüm seçenekleri: SAHI parçalarının kendi P3 haritasından vektör almak ya da yalnızca küçük kutular için kesit (crop) vektörü. İkisi de maliyeti artırır.
- **Video komşuluğu:** En belirsiz kareler genelde ardışık karelerdir; havuz aynı sahnenin kopyalarıyla dolabilir. CCMS bunu azaltır ama `yakinlik_uygula` (zamansal pay) yine de açık kalmalı.
- **Fark küçük olabilir:** Tablo 1'de DCUS/CCMS ile DCUS/rastgele arasındaki fark %7,5'te 0,5 mAP, standart sapma ~0,5–0,7. Tek seed'li bir deneyle bizim verimizde fark **ayırt edilemeyebilir**; en az 3 seed ve rastgele 100 taban çizgisiyle karşılaştırılmalı.
- **Güven uydurmama:** Seçim gerekçesi kullanıcıya "entropi toplamı yüksek, şu sınıfta zorluk katsayısı 1,15" gibi ölçülen değerlerle gösterilmeli; veri azsa "zorluk tahmini belirsiz" denmeli.
