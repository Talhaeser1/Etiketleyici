# 03 · TypiClust: az bütçede "tipik" kareleri seç

## 1) Künye ve doğrulanmış bağlantı

- **Başlık:** Active Learning on a Budget: Opposite Strategies Suit High and Low Budgets
- **Yazarlar:** Guy Hacohen, Avihu Dekel, Daphna Weinshall
- **Yer / yıl:** ICML 2022 (39. Uluslararası Makine Öğrenmesi Konferansı), PMLR cilt 162
- **arXiv:** 2202.02794, ilk sürüm 6 Şubat 2022, son sürüm (v4) 16 Haziran 2022
- **Bağlantılar (2026-11-06 tarihinde açıldı):**
  - Özet sayfası: https://arxiv.org/abs/2202.02794 (açıldı, künye buradan doğrulandı)
  - Tam metin (HTML, deneysel): https://arxiv.org/html/2202.02794v4 (açıldı, yöntem, ekler ve uygulama ayrıntıları buradan okundu)
  - PDF: https://arxiv.org/pdf/2202.02794 (indirildi ama metin aracı sıkıştırılmış PDF'i okuyamadı. Bu yüzden içerik HTML sürümünden alındı.)
  - Makalenin verdiği kod: https://github.com/avihu111/TypiClust (bağlantı makalede geçiyor, depo açılıp okunmadı)

**Okuma sınırı:** Makalenin grafiklerindeki sayılar metne dökülmediği için okunamadı. Aşağıda yalnızca metinde açıkça yazan sayılar kullanıldı. "Belirsizlik yöntemi hangi bütçede öne geçer?" sorusunun cevabı metinde sayıyla verilmiyor. Bu belgede de uydurulmadı.

## 2) Yöntem adım adım, sade dille

**Ana fikir (faz geçişi).** **Aktif öğrenme**, modelin etiketlenmemiş veriden "bunu etiketlersen en çok öğrenirim" dediği örnekleri seçmesidir. Makale bunu kuramsal olarak gösteriyor: bütçe azken en çok **tipik** örnekler işe yarar. Tipik örnek, benzerlerinin çok olduğu yoğun bölgede duran sıradan örnektir. Bütçe büyüdükçe tersine dönülür ve **atipik** ya da belirsiz örnekler daha faydalı olur. Yazarlar bu değişime **faz geçişi** diyor. Faz geçişi, bir eşikten sonra en iyi stratejinin tersine dönmesi demektir. Kuramsal modelde veri "kolay" ve "zor" iki bölgeye ayrılıyor. Az örnekte kolay bölgeyi çok örneklemek, çok örnekte ise zor bölgeyi örneklemek hatayı daha çok düşürüyor. Geçiş noktası gerçek veri için hesaplanmamış. Makale bunu gelecek çalışmaya bırakıyor.

**TypiClust algoritması:**

1. **Temsil öğren.** Her görüntü bir **görüntü vektörüne (embedding)** çevrilir. Görüntü vektörü, benzer görüntülerin birbirine yakın düştüğü sayı listesidir. Makale bunun için etiket istemeyen **öz-denetimli öğrenme** kullanıyor. Öz-denetimli öğrenme, modelin etiket olmadan, görüntünün kendi yapısından öğrenmesidir. CIFAR verilerinde SimCLR kullanılmış (ResNet18, 500 epoch, 512 boyutlu vektör). ImageNet alt kümelerinde hazır DINO ViT-S/16 ağırlıkları kullanılmış.
2. **Kümele.** Bütün havuz **K-means** ile kümelere ayrılır. K-means, birbirine yakın vektörleri aynı gruba toplayan basit bir algoritmadır. Etiketli havuz L, bütçe B olmak üzere küme sayısı `min(|L| + B, en_fazla_küme)` seçilir. Böylece içinde hiç etiketli örnek olmayan en az B tane "örtülmemiş" küme oluşur. Makalede `en_fazla_küme` CIFAR için 500, TinyImageNet ve ImageNet için 1000 olarak alınmış. Küme sayısı 50 veya daha azsa sklearn `KMeans`, fazlaysa `MiniBatchKMeans` kullanılmış. Diğer sürüm (TPC_DC) kümelemeyi SCAN adlı derin kümeleme yöntemiyle yapıyor.
3. **Tipikliği ölç.** Her örnek için en yakın K komşuya ortalama Öklid uzaklığı hesaplanır. Tipiklik bu ortalamanın tersidir:
   `Tipiklik(x) = 1 / ( (1/K) · Σ ||x − x_i|| )`. Makalede K = 20 alınmış ve başka değerlerin de benzer sonuç verdiği yazıyor. Komşular kümenin içinden seçilir, küme küçükse `min(20, küme boyu)` kadar komşu alınır.
4. **Seç.** Etiketli örneği en az olan kümeler arasından en büyüğü bulunur. 5'ten az örneği olan kümeler atlanır. Bu kümenin **en tipik** örneği seçilir. Bu adım B kez tekrarlanır.

**Ne gösterilmiş:**
- CIFAR-10/100, TinyImageNet ve ImageNet-50/100/200 üzerinde, **sınıflandırma** görevinde, sınıf başına 1 ile 5 etiket arası bütçelerde TypiClust diğer aktif öğrenme yöntemlerini geride bırakmış. Diğer yöntemlerin çoğu rastgele seçimle aynı ya da daha kötü kalmış.
- Yarı-denetimli öğrenmeyle (FlexMatch) birlikte CIFAR-10'da yalnızca 10 etiketle %93,2 doğruluk raporlanmış. Bu sonuç rastgele seçime göre 39,4 puan daha iyi.
- **Ablasyonlar (parça parça çıkarma deneyleri):** Kümeden rastgele örnek seçmek, kümenin en atipik örneğini seçmek ve kümeleme yapmadan yalnız tipikliğe bakmak, üçü de zayıf kalmış. Demek ki **hem çeşitlilik (küme) hem tipiklik birlikte** gerekli.
- **Sınırlar:** Yöntem vektör kalitesine bağlı. Dengesiz veride büyük bütçede geride kalmış. Makalede **nesne tespiti (detection)** deneyi yok.

## 3) Bizim koda nasıl girer

**Mevcut durum (okunan dosyalar):**

| Dosya / fonksiyon | Ne yapıyor | TypiClust'a uzaklığı |
|---|---|---|
| `backend/servisler/video/kare_secim.py` → `kume_sec` | Bütçe kadar küme açıyor (faiss ya da sklearn `MiniBatchKMeans`). Her kümeden bir kare seçiyor: `temsilci="keskin"` en keskin kareyi, `temsilci="merkez"` merkeze en yakın kareyi alıyor. | **En yakın aday.** Kümeleme adımı aynı. Eksik iki şey var: (a) tipiklik, yani k-NN yoğunluğu yok. "Merkez" seçimi buna benziyor ama aynı şey değil. (b) Küme sayısı `butce` alınıyor, `|L|+B` alınmıyor, ve etiketli kareler kümelemeye katılmıyor. Bu yüzden "örtülmemiş küme" fikri yok. |
| `kare_secim.py` → `k_merkez_sec` | Core-Set (açgözlü k-merkez) | TypiClust'ın tersi: uzaktaki, atipik kareleri seçer. Makaleye göre az bütçede zayıf. |
| `kare_secim.py` → `akilli_sec` | Uzaklık × öncelik puanı ile k-means++ tarzı örnekleme | Belirsizlik ve çeşitlilik birlikte (BADGE'e benzer). Tipiklik yok. |
| `kare_vektor.py` → `YoloVektorHook` | Aktif YOLO'nun SPPF çıktısını GAP ile tek bir vektöre indiriyor (L2 normlu). GAP, her kanalın ortalamasını alma işlemidir. | **Kullanılabilen tek vektör kaynağı.** `GoruntuVektoru` (DINOv2/CLIP) kodda var ama paketler kurulu değil. |
| `backend/isciler/kare_secim.py` → `secim_isini_calistir` | `cesitli` yöntemi DINOv2/CLIP vektörü istiyor. `akilli` yöntemi bütün videoyu YOLO ile tarıyor ama YOLO vektörünü **yalnız ilk adaylar** için çıkarıyor (`aday_carpani × butce`). Etiketli kareler `yakinlik_uygula(mevcut_kareler=...)` ile adaylardan çıkarılıyor. | TypiClust **bütün havuzun** vektörünü ister. Etiketli karelerin vektörü de gerekir. |
| `backend/servisler/aktif_ogrenme/oncelik.py` → `@bilesen` | Her kare için **tek başına** hesaplanan 0–1 arası puanlar. Pasif `goruntu_cesitliligi` bileşeni (faz 5, `cesit` alanı) yer tutucu olarak duruyor. | TypiClust kare başına bir puan değil, **küme düzeyinde bir seçim kuralı**. |

**Öneri: ayrı bir seçim yöntemi olsun, yeni bir `@bilesen` olmasın.**
- Gerekçe: `@bilesen` imzası `f(k, b) -> 0..1`. Her kare yalnız kendi ölçülerine bakar. TypiClust'ın işe yarayan kısmı ise "her örtülmemiş kümeden bir tane al" kuralı ve bu kural tek kareye bakılarak yazılamaz. Ablasyonlara göre kümelemesiz tipiklik zayıf. Bu yüzden yalnız tipiklik puanını bileşen yapmak, makalenin gösterdiği faydayı getirmez.
- **Somut yer:** `kume_sec` genişletilmeli, yeni bir fonksiyon yazılmamalı:
  - `temsilci` seçeneğine `"tipik"` eklenir. Bu seçenekte küme içinde `min(20, küme boyu)` komşuya ortalama uzaklığın tersi hesaplanır ve en yüksek olan seçilir.
  - İsteğe bağlı yeni bir parametre eklenir: `etiketli_vektorler=None`. Verilirse kümeleme `aday ∪ etiketli` üzerinde, `k = min(len(etiketli) + butce, en_fazla)` ile yapılır. Seçim sırası şöyle olur: etiketli kare sayısı en az olan, 5'ten büyük kümeler büyükten küçüğe sıralanır. Etiketli kareler hiçbir zaman seçilmez.
  - Varsayılanlar değişmediği için mevcut çağrılar ve testler etkilenmez (geriye dönük uyum korunur).
- **İşçi tarafı (`backend/isciler/kare_secim.py`):** Vektör kaynağı olarak YOLO kancası gerekir, çünkü DINOv2/CLIP kurulu değil. İki yol var:
  1. `cesitli` yöntemine `vektor_model="yolo"` seçeneği eklenir (`kare_secim_is.py` → `SECENEKLER["vektor_model"]` ve `yontem_kontrol`). Bu seçenek aktif modeli gerektirir. Tarama sırasında `YoloVektorHook` **bütün kareler** için açık tutulur.
  2. `kumeleme` seçeneğine `"tipik"` eklenir ve `kume_sec(..., temsilci="tipik", etiketli_vektorler=...)` çağrılır.
  - **Etiketli karelerin vektörü:** Etiketli 100 kare diskte görüntü olarak duruyor. Aynı kanca ile bu kareler de bir kez taranır. Vektörler `VektorOnbellek` ile önbelleğe alınabilir. Önbellek anahtarına YOLO model özeti (`model_sha256`) girmeli, çünkü model değişince vektör de değişir.
- **Gerekli girdiler:** Her aday kare ve her etiketli kare için bir vektör. Kodda SPPF-GAP, L2 normlu vektör kullanılıyor. YOLO-v8 türevlerinde boyut model ölçeğine göre yaklaşık 256–1024 arası, kesin değer modele göre değişir. **Tahmin, güven skoru ya da etiket gerekmez.** TypiClust modelin güvenine hiç bakmaz. Etiket yalnız "bu kare etiketli mi" bilgisi olarak kullanılır.
- **Mevcut kurallar korunur:** Seçimden sonra `yakinlik_uygula` (komşu kare payı, test karesi payı) aynen uygulanır. Video karelerinde art arda gelen neredeyse aynı kareler bu adımla elenmeye devam eder.

## 4) Hesap maliyeti (RTX 3050 6 GB dizüstü, 1000–5000 kare)

Aşağıdakiler **ölçülmemiş tahminlerdir**, deneyle doğrulanmalıdır.

| Adım | Nerede çalışır | Bellek | Yaklaşık süre |
|---|---|---|---|
| 4K video çözme | CPU | düşük (kare kare okunur) | Baskın adımlardan biri. 5000 kare için birkaç dakika sürebilir (kod/CPU'ya bağlı). |
| YOLO ileri geçişi + SPPF kancası (imgsz 640, SAHI **kapalı**) | GPU | Model ölçeğine göre ~0,5–2 GB VRAM | Kare başına onlarca ms seviyesi. 5000 karede birkaç dakika. |
| Aynı adım SAHI **açık** | GPU | Benzer | 4K kare 640'lık onlarca parçaya bölündüğü için **kat kat daha yavaş**. Vektör için SAHI gerekmez, kapalı tutulmalı. |
| K-means, k ≈ 200, 5000 × ~512 float32 (~10 MB) | CPU (sklearn/faiss) | < 100 MB | Saniyeler |
| Küme içi k-NN tipiklik (K = 20) | CPU (numpy) | Küme içi uzaklık matrisi küçük. Kümeleme olmadan tüm havuzda 5000² ≈ 100 MB olurdu, parçalı hesap yeterli. | Saniyeden az ile birkaç saniye arası |

**Sonuç:** Çalışır. Asıl maliyet seçim algoritması değil, bütün havuzu bir kez YOLO'dan geçirmek. `akilli` yöntemi bu taramayı zaten yapıyor, yalnızca kanca şu an tüm kareler için açık değil. Seçim matematiği CPU'da saniyeler sürer ve 6 GB VRAM sınırını zorlamaz.

## 5) MYO öğrencisine bir paragraf

Elinde 100 etiketli drone karesi ve etiketleyebileceğin 100 kare daha olduğunu düşün. İlk akla gelen fikir "modelin en çok zorlandığı kareleri seç" olur. Ama model henüz zayıfken zorlandığı karelerin çoğu bulanık, garip ya da tek seferlik görüntülerdir ve onlardan pek bir şey öğrenmez. TypiClust tersini önerir. Önce kareleri benzerliklerine göre gruplara ayır: otoyol, köy yolu, otopark, kalabalık meydan gibi. Sonra henüz hiç etiketin olmayan gruplardan, o grubu en iyi anlatan "sıradan" kareyi seç. Böylece model önce her ortamın normal halini öğrenir. Bütçe büyüdükçe, örneğin binlerce etiket olunca, zor ve garip kareleri seçmek daha faydalı hale gelir. Makalenin başlığındaki "zıt stratejiler" bu demektir.

## 6) Etkileşimli demo fikri (tarayıcıda canvas)

**"Tipik mi, garip mi?" oyun alanı.** Tek bir HTML sayfası olur, kütüphane gerekmez.

- **Ekran:** 600×400 canvas üzerinde 2 boyutlu noktalar. 4–6 yoğun bulut "sahne türleri"ni, birkaç dağınık nokta da aykırı kareleri temsil eder. Her noktanın gizli bir sınıfı vardır (insan/taşıt rengi).
- **Kontroller:** Bütçe kaydırıcısı (1–50), "zaten etiketli" nokta sayısı ve bir yöntem seçici: Rastgele, k-merkez (Core-Set), TypiClust, Belirsizlik.
- **Gösterim:**
  - TypiClust seçildiğinde K-means kümeleri yarı saydam renkle boyanır. Her noktanın yarıçapı tipikliğiyle büyür (K = 20 komşu). Seçilen noktalar halkayla işaretlenir. Örtülmemiş kümeler kesik çizgiyle çizilir.
  - Seçilen ve etiketli noktalarla canvas üzerinde basit bir **1-en yakın komşu sınıflandırıcı** eğitilir. Arka plan karar bölgesine göre boyanır. Köşede "doğruluk %" yazar.
- **Öğretici an:** Bütçe 5–10 iken TypiClust'ın, bütçe 40–50 iken k-merkez ya da belirsizliğin öne geçtiği görülür. Bu, faz geçişinin görsel karşılığıdır. "Tohumu değiştir" düğmesi aynı deneyi farklı rastgele verilerle tekrarlar. Böylece tek denemeye güvenmemek gerektiği de gösterilir.
- **Proje kuralları:** Demo uygulamaya eklenecekse `frontend/tasarim.css` belirteçleri (`.blok`, `.olcu`) kullanılmalı, satır içi stil eklenmemeli. Etiketleme ekranına dokunulmamalı.

## 7) 100 etiket senaryosuna uygunluk ve riskler

**Uygunluk: büyük ölçüde uygun, ama kanıtlanmış değil.** Bizim senaryoda 2 sınıf ve 100 etiket var, yani sınıf başına yaklaşık 50 kare. Makalenin denediği bütçe sınıf başına 1–5 etiketti. Bizim bütçemiz bunun epey üstünde. Öte yandan bizim görev nesne tespiti ve sahne çeşitliliği yüksek. "Az bütçe" sınırının nerede olduğunu makale de sayıyla vermiyor. Bu yüzden 100 → 200 adımının hâlâ "az bütçe" bölgesinde olup olmadığı **belirsiz**. Bunu deneyle ölçmek gerekir.

**Riskler:**
1. **Görev farkı:** Makalede yalnız sınıflandırma deneyi var. Tespit görevinde, özellikle küçük nesnelerde (drone'dan insan) aynı kazanç doğrulanmamış.
2. **Vektör kalitesi:** Makale vektör kalitesinin kritik olduğunu söylüyor. Bizim kullanabildiğimiz vektör, 4K karenin 640'a küçültülüp SPPF-GAP ile özetlenmiş hali. Bu vektör büyük olasılıkla **arka planı** (yol, tarla, gökyüzü) temsil ediyor, birkaç pikselllik insanları değil. TypiClust bu durumda "tipik sahneleri" seçer, "tipik nesneleri" değil. Ayrıca vektör 100 kareyle eğitilmiş zayıf modelden geliyor ve model her eğitimde değiştiği için kümeler de değişir. DINOv2/CLIP kurulursa karşılaştırma yapılmalı.
3. **Video yoğunluğu yanıltabilir:** Drone havada asılı kaldığında yüzlerce neredeyse aynı kare oluşur. Bu bölge "çok yoğun", yani "çok tipik" görünür. Küme başına tek kare kuralı ve `yakinlik_uygula` payı bunu sınırlar ama tamamen engellemez. Kümelemeden önce `tekrar_at` (pHash) ile tekrarları elemek düşünülmeli.
4. **Az görülen sınıf:** Tipiklik nadir sahneleri (örneğin taşıtın az olduğu bölümleri) seçmez. Makalede dengesiz veride büyük bütçede geride kalındığı yazıyor. Bizdeki `sinif_dengesi` bileşeni bu açığı kapatmak için ayrıca gerekebilir.
5. **Önceki pilot deneyle çelişki olasılığı:** `00-liste.md`'deki tek tohumlu (seed) pilot deneyde belirsizlik seçimi en iyi sonucu verdi (mAP50-95 0,592). Bu tek deney TypiClust'ın burada kaybedeceğini kanıtlamaz, kazanacağını da. Adil bir karşılaştırma için önerilen deney: aynı 100 başlangıç karesi, en az 3 tohum, dört kol (Rastgele / `kume_sec` keskin / TypiClust / `akilli`), her kolda 100 kare, aynı eğitim ayarı, sonuçta mAP50-95 ile sınıf bazlı AP.
6. **Sahte güven üretmeme:** TypiClust güven skoru kullanmaz. Kullanıcıya gösterilecek gerekçe "bu kare, henüz etiketin olmayan X karelik bir sahne grubunun en tipik örneği" olmalı. Model güveni gerekçe olarak sunulmamalı.
