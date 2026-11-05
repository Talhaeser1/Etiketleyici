# 99 — Karar: 100 etiketten sonraki 100 kare için hangi yöntemler?

Tarih: 2026-11-06. Kaynak: `00-liste.md` ve okuyucu raporları 01, 02, 03, 04, 10, 14, 15, 18, 19.
Kod yalnız okundu: `oncelik.py`, `kuyruk.py`, `video/kare_secim.py`, `kare_secim_is.py`, `kare_vektor.py`,
`isciler/kare_secim.py`, `isciler/egitim.py`, `kalite/aciklama.py`, `api/etiketleme.py`, `api/sayfalar.py`, `cekirdek/yetki.py`, `servisler/ayarlar.py`.
Bu belgedeki süreler **ölçülmedi, tahmindir**; ilk iş olarak ölçülüp düzeltilmelidir.

---

## 1) Özet (sade Türkçe)

Elimizde 100 etiketli drone karesi var. Sıradaki 100 kareyi seçmenin iki temel yolu var:
**"modelin kararsız kaldığı kareler"** (belirsizlik) ve **"videonun her köşesini temsil eden kareler"** (çeşitlilik / tipiklik).
Literatür şunu söylüyor: model çok zayıfken (az etiket) tipik ve çeşitli kareler daha güvenli, model güçlendikçe belirsiz kareler daha faydalı.
100 + 100 kare, iki sınıflı (insan, taşıt) tespit için bu iki bölgenin **sınırında** olabilir; hangisinde olduğumuzu kimse önceden bilemez.
Kullanıcının pilot deneyinde belirsizlik en iyi çıktı (mAP50-95 0,592, rastgele 0,542), ama tek tohumla (seed) yapıldığı için bu sonuç kesin değil.

Bu yüzden karar: **üç yeni seçim yöntemi** ekliyoruz ve hangisinin daha iyi olduğunu tahmin etmek yerine **ölçüyoruz**.

| Seçilen | Ne yapar | Neden |
|---|---|---|
| **TypiClust** (tipik kare) | Kareleri benzerliğe göre gruplar; etiketi olmayan her büyük grubun en "sıradan" karesini seçer | Az bütçe için yazılmış; GPU maliyeti yok denecek kadar az |
| **ProbCover** (kapsama) | Her kareye bir "şemsiye" açar; henüz örtülmemiş en kalabalık bölgeyi örten kareyi seçer | Az bütçede TypiClust'ın ekibinin daha iyi bulduğu yöntem; etiketli 100 kareyi "zaten örtülmüş" sayar |
| **PPAL-DCUS** (belirsizlik toplamı + havuz) | Önce kararsız kutuları çok olan 400 kareyi ayırır, sonra bu havuzdan çeşitli 100 kare alır | Pilotun kazananı (belirsizlik) ile aynı aile, ama tek sahneye yığılmayı önler |

Açıklama (XAI) tarafında: etiketleme ekranına **"Bu kareyi neden önerdim?"** paneli (öncelik bileşenleri + modelin gözünde en çok benzeyen etiketli kareler),
düğmeyle çalışan **D-RISE benzeri ısı haritası** ve 6 GB'a sığdığı için **ikinci aşamada** isteğe bağlı **TracIn etki tahmini** eklenir.
Sonunda **"100 → 100" deneyi** her yöntemi aynı 100 başlangıç karesinden, en az 3 tekrarla, sabit test setinde karşılaştırır.
Bir **"Aktif Öğrenme Laboratuvarı"** sayfası her yöntemi oyuncak verilerle canlı anlatır ve deney grafiğini gösterir.

Mevcut **"aktif"** ve **"rastgele"** seçimleri hiç değişmez; yeni yöntemler yalnız ek seçenek olarak gelir.

---

## 2) Karar tablosu

Puanlar 1–5 (5 = en iyi). "Donanım" sütununda 5 = en ucuz. Toplam en fazla 20.

| Yöntem (rapor) | (1) 100 etiket bütçesi | (2) Drone videosu | (3) Donanım (RTX 3050 6 GB) | (4) Kodla uyum | Toplam | Karar |
|---|---|---|---|---|---|---|
| TypiClust (03) | 4 — az bütçe için yazılmış; bizim bütçe "az"ın üst kenarında olabilir | 3 — SPPF-GAP vektörü sahneyi ölçer, küçük nesneyi değil; durağan çekimler sahte yoğunluk yaratır | 5 — tarama zaten yapılıyor; k-means + k-NN saniyeler | 4 — `kume_sec` genişletilir; sklearn yok, numpy k-means gerekir | **16** | **Seçildi** |
| ProbCover (04) | 4 — etiketlileri ön-örtme adımı tam bizim soru | 3 — vektör kalitesi ve kopya kareler aynı risk; δ uyarlaması gerekir | 5 — 5000 karede uzaklık matrisi ~100 MB, CPU | 4 — `k_merkez_sec` yanına saf numpy fonksiyon | **16** | **Seçildi** |
| PPAL, DCUS aşaması (14) | 4 — "ilk turda belirsizlik" bulgusu pilotla uyumlu | 4 — kutu entropisinin **toplamı** kalabalık kareyi doğru öne çıkarır; havuz çeşitliliği kopya kareyi azaltır | 4 — ek çıkarım yok; CCMS (2. aşama) eklenirse ~2× vektör geçişi | 4 — `aday_carpani` + `kalibre_et` eşleştirmesi hazır | **16** | **Seçildi** (2. aşama varsayılan: havuzda rastgele; CCMS ayrı, isteğe bağlı) |
| D-RISE (19) | 5 — bütçeden bağımsız | 3 — 4K'da kırpıntı uyarlaması şart; küçük nesnede lekeli harita | 3 — N=500 maske, kırpıntı + toplu işle birkaç saniye; yalnız düğmeyle | 4 — `aciklama.py` + yeni uç; mevcut açıklama paneli var | **15** | **Seçildi** (açıklama aracı, seçim aracı değil) |
| TracIn (18) | 4 — 100–200 eğitim karesiyle anlamlı | 3 — etiketsiz sorgu kareye sahte etiket gerekir | 4 — son katmanla <1 GB, hazırlık ~20–60 s | 2 — `save_period` yok, Ultralytics kayıp API'sine bağımlı | **13** | **Seçildi, 2. faz, isteğe bağlı** ("etki tahmini" sekmesi) |
| Core-Set (01) | 2 — düşük bütçede aykırı/bozuk kareye bütçe harcar | 3 | 5 | 5 — `k_merkez_sec` zaten var | 15 | Seçilmedi |
| Temporal Coherence (15) | 3 | 4 | 4 | 4 — `titreme` var | 15 | Seçilmedi |
| BADGE (02) | 3 | 3 | 5 | 5 — `akilli_sec` zaten benzeri | 16 | Seçilmedi |
| CALD (10) | 3 | 3 | 2 — tahmin süresi ~2×; 4K parçalıda +3–10 dk / 1000 kare | 4 | 12 | Seçilmedi |

**Seçilmeyenler (tek satır neden):**
- **Core-Set:** Kodda zaten var (`k_merkez_sec`); düşük bütçede uç kareleri seçtiği raporlandı. Yalnız `merkezler` (etiketlileri başlangıç say) düzeltmesi TODO'ya yazılır.
- **BADGE:** `akilli_sec` zaten "puan ağırlıklı k-means++" biçiminde bunun akrabası; ayrı kol deneye her tekrarda +1 eğitim (~30 dk) ekler ve modelin hiç görmediği küçük nesneleri geri plana itme riski var. Deney sonrası değerlendirilir.
- **Temporal Coherence:** `titreme` zaten bu makaleye dayanıyor; pilotta belirsizlik+zamansal (0,553) belirsizlikten (0,592) kötü çıktı ve hareket telafisi eklemek ayrı bir iş. Bilinen sorun olarak yazılır (aşağıda).
- **CALD:** Tahmin süresini ikiye katlar; model eğitimde zaten yatay çevirme (`fliplr`) gördüğü için çevirme tutarlılığı zayıf sinyal verebilir; β bizim ölçü için ayarsız.
- **Learning Loss, MI-AOD, Choi vd., Box-Level:** YOLO mimarisine/eğitimine müdahale ister.
- **Haussmann vd., Elezi vd.:** Büyük bütçe / sözde etiket odaklı; 100 karede kazanç beklenmiyor.
- **HiCAL:** Makale açık erişimli değil, yöntemi okunamadı.
- **Chen vd. (soğuk başlangıç):** Katkısı ilk 100 karenin seçimi; bizde ilk 100 zaten etiketli.
- **Pourahmadi vd. (basit taban):** Ayrı yöntem değil; `kume_sec(temsilci="merkez")` zaten aynısı.
- **Influence Functions:** Ters Hessian 6 GB'ta pahalı ve kararsız; TracIn aynı soruyu daha ucuza yanıtlar.

---

## 3) Seçilen yöntemler

### 3.1 TypiClust — "tipik" seçim

- **Tanım:** Havuz + etiketli kareler k-means ile `k = min(|etiketli| + bütçe, 500)` kümeye ayrılır. Her karenin tipikliği = `1 / (küme içindeki en yakın K komşuya ortalama uzaklık)`, K = min(20, küme boyu). Etiketli karesi en az olan, ≥ 5 kareli kümeler büyükten küçüğe dolaşılır; her birinden **en tipik** kare alınır.
- **Yer:** `backend/servisler/video/kare_secim.py` → `kume_sec(..., temsilci="tipik", etiketli_vektorler=None)`. Yeni fonksiyon değil, mevcut fonksiyonun yeni seçeneği. Varsayılanlar aynı kaldığı için eski çağrılar etkilenmez.
- **@bilesen mi?** Hayır, **ayrı yöntem**. Kural küme düzeyindedir; tek karelik `f(k, b)` puanına sığmaz (makalenin ablasyonu: kümelemesiz tipiklik zayıf).
- **Vektör:** Aktif YOLO'nun SPPF-GAP vektörü (`YoloVektorHook`), L2 normlu. DINOv2/CLIP kurulu değil.
- **Kümeleme motoru:** faiss ve sklearn kurulu değil. `kume_motoru()`'na saf numpy Lloyd k-means (k-means++ başlangıç, 30 yineleme, `seed` ile tekrarlanabilir) eklenir. Bu, mevcut "kmeans" seçeneğinin de paketsiz çalışmasını sağlar.
- **Varsayılanlar:** K = 20, en küçük küme = 5, en fazla küme = 500, `seed` = 42. Seçimden önce `tekrar_at` (pHash), sonra `yakinlik_uygula` (zaman payı) aynen uygulanır.
- **Dürüstlük:** Gerekçe "Henüz etiketi olmayan N karelik bir sahne grubunun en tipik karesi" diye yazılır. Model güveni gerekçe olarak **gösterilmez** (yöntem güvene bakmaz). Vektör tüm karenin ortalaması olduğu için "tipik sahne" seçer, "tipik nesne" değil; bu not panelde ve Laboratuvar sayfasında yazılır.

### 3.2 ProbCover — "kapsama" seçimi

- **Tanım:** Uzaklığı ≤ δ olan kareler arasında kenar kurulur. 100 etiketli karenin örttüğü kareler baştan "örtülmüş" sayılır. Her adımda **örtülmemiş komşusu en çok olan** kare seçilir, onun örttükleri işaretlenir.
- **Yer:** `backend/servisler/video/kare_secim.py` → yeni `kapsama_sec(kareler, vektorler, butce, *, delta=None, hedef_derece=20, etiketli=())` ve yardımcı `delta_sec(...)`. Uzaklık bloklarla (512 satır) hesaplanır, yalnız ≤ δ kenarlar tutulur.
- **@bilesen mi?** Hayır, **ayrı yöntem** (bir kare seçilince komşularının değeri düşer; sabit kare puanı değil).
- **δ seçimi (bizim uyarlamamız, makalede yok):** Makale δ'yı `k = sınıf sayısı` kümeyle "saflık ≥ 0,95" kuralıyla seçer; bizde k = 2 anlamsız (bir karede iki sınıf bir arada). Varsayılan: ortalama çıkış derecesi ≈ **20** olacak δ (ikili arama). Ayar olarak `hedef_derece` açılır; seçilen δ ve örtme oranı kayda yazılır.
- **Doldurma:** Her şey örtüldükten sonra bütçe dolmadıysa kalan kareler örtülmemiş en yakın-komşu sayısına göre sıralanır; `yakinlik_uygula` düşürdüklerinin yerini "sıra + kalanlar" ile doldurur (işçinin mevcut alışkanlığı).
- **Varsayılanlar:** `hedef_derece` = 20, eşitlikte kare numarası (`np.lexsort`), deterministik.
- **Dürüstlük:** Gerekçe "Bu kare, etiketli karelerin örtmediği M benzer kareyi örtüyor (δ = …)" biçiminde. "Daha iyi" iddiası deneyden önce yapılmaz.

### 3.3 PPAL-DCUS — "belirsizlik toplamı + havuz"

- **Tanım (aşama 1):** Her kare için `U = Σ_kutular w_c · H(p)`; H ikili entropi, p kalibre güven (`kalibrasyon.py`). `w_c = 1 + α·β·log(1 + γ·d_c)`, α = 0,3, β = 0,2, γ = e^(1/α) − 1. `d_c` = sınıf zorluğu, `kalibre_et`'in doğrulama eşleştirmesinden `q = 1 − p^0,6 · IoU^0,4` ortalaması. En belirsiz `4 × bütçe` kare havuza alınır.
- **Aşama 2 (varsayılan):** Havuz içinde **tohumlu rastgele** seçim + `yakinlik_uygula`. Gerekçe: makalenin Tablo 1'inde global (ortalama) özellik benzerliği rastgeleden **kötü** çıktı (58,8 / 60,3); bizim SPPF-GAP tam olarak o "global" türdür. Kutu düzeyi CCMS (sınıfa bağlı nesne benzerliği) ayrı, isteğe bağlı alt görevdir (G1-ek).
- **Yer:** Saf hesap `backend/servisler/aktif_ogrenme/oncelik.py` içinde iki küçük fonksiyon: `zorluk_katsayisi(d, alfa=.3, beta=.2)` ve `dcus_puani(skorlar, siniflar, w, en_fazla_kutu=100)`; ikili entropi mevcut `_entropi` ölçüsünün arkasındaki yardımcıdan alınır (kopya yazılmaz). Ham `U` değeri eğitim işçisinin `tahmin_et` adımında ozet.json kare kaydına `"U"` alanı olarak yazılır.
- **@bilesen mi?** **Seçim için ayrı yöntem** (`ppal`). Ek olarak `@bilesen("zorluk_entropi", "Kararsız kutuların toplamı yüksek", 0.0, guven=True, faz=4, kaynak="Yang vd., PPAL, CVPR 2024")`, değer `1 − exp(−U/κ)`, κ = 2. **Varsayılan ağırlık 0**: mevcut "aktif" sıralama değişmez; yalnız panelde ham değer görünür.
- **Varsayılanlar:** havuz oranı 4, `en_fazla_kutu` 100, kutu eşiği `conf_aday` (0,05). Etiketli doğrulama kutusu sınıf başına 30'dan azsa `d_c` = 1 (yani `w_c` = 1,2 sabit, düz entropi toplamı).
- **Dürüstlük:** Gerekçe ölçülen değerle yazılır: "Kararsız kutu toplamı U = 7,4 (havuz sırası 12/400)". `d_c` az veriden hesaplandıysa "zorluk tahmini belirsiz (n kutu)" denir. `w_c` en fazla 1,2 olduğundan sınıf etkisinin küçük olduğu yazılır.

### 3.4 "Bu kareyi neden önerdim?" paneli (örnek temelli açıklama)

- **Bölüm A — Ağır basan bileşenler:** `oncelik.hesapla()` çıktısındaki `katki` (normalize, toplam 1) yatay çubuk grafik; her çubukta bileşen başlığı, ham değer ve `kaynak` (makale). Veri olmayan bileşenler ayrı satırda "bu turda ölçülmedi" diye listelenir. Kare yeni yöntemlerden biriyle seçildiyse üstte yöntemin kendi gerekçesi (3.1–3.3'teki cümleler) yazılır.
- **Bölüm B — "Modelin gözünde en çok benzeyen etiketli kareler":** Aktif modelin SPPF-GAP vektörleri arasında kosinüs benzerliği en yüksek **6 etiketli kare**, küçük resim + benzerlik sayısı (iki ondalık, yüzde değil).
- **Zorunlu metin:** Başlık tam olarak "Modelin gözünde en çok benzeyen etiketli kareler". Alt not: "Benzerlik, modelin son özellik katmanının (SPPF) kare ortalamasıyla ölçülür. Küçük nesneler bu ortalamada kaybolabilir. Bu liste modelin karar gerekçesi değildir." **"Model bu karelere bakarak karar verdi" ya da benzeri bir ifade hiçbir yerde kullanılmaz** (test edilir).
- **Bölüm C (2. faz, isteğe bağlı) — "Etki tahmini (TracIn, yaklaşık)":** Ayrı sekme; yeşil = destekleyen (proponent), kırmızı = karşı (opponent). Not: "Önerilen karenin etiketi yok; modelin kendi tahmini sahte etiket olarak kullanıldı. Değerler sıralamadır, olasılık değildir." Checkpoint'ler arası sıralama tutarsızsa "belirsiz" yazılır.
- **Ayar:** k = 6 benzer kare; vektörler eğitim işçisinin ürettiği `tahmin/vektorler.npz` dosyasından okunur (sunucuda GPU çalışmaz).

### 3.5 D-RISE benzeri ısı haritası

- **Tanım:** N rastgele, yumuşak kenarlı ikili maske (ızgara h×w, p = 0,5, rastgele kayma). Her maskeli görüntüde model çalışır; ağırlık `w_i = max_j IoU(hedef, kutu_j) · güven_j(hedef sınıf)` (YOLOv8/11'de nesnelik yok). Harita = Σ w_i · M_i.
- **Yer:** Saf numpy parçalar `backend/utils/drise.py` (maske üretimi, benzerlik, toplama); servis `backend/servisler/kalite/aciklama.py` → yeni `isi_haritasi_hesapla(name, kutu, cls, norm, n_maske, seed)` (`aciklama_hesapla` dokunulmadan kalır); uç `GET /api/acikla_isi/<name>` (`etiketleme` blueprint'i, url_prefix yok).
- **Varsayılanlar:** N = 500 (hızlı), "ayrıntılı" N = 2000; ızgara 8×8; p = 0,5; seed = 0 (yanıtta yazılır); kırpıntı = kutu kenarının 3 katı, en az 320 px; mod = "kutuyu içeren parça yeniden çalıştırılır" (tam kare kararına en sadık makul yol); örtme değeri = gri 114 (Ultralytics dolgusu, yanıtta yazılır); toplu çağrı (batch 16–32).
- **Yanıt:** 32×32 ısı ızgarası (JSON), `sure_ms`, `n_maske`, `izgara`, `p`, `seed`, `mod`, `taban_benzerlik`, `yontem: "D-RISE benzeri, kara kutu örtme"`. Taban benzerlik < 0,1 ise harita üretilmez: "Model bu kutuyu maskesiz kırpıntıda da bulamıyor; harita anlamlı değil."
- **Dürüstlük:** Ekranda "D-RISE" değil **"D-RISE benzeri"**; "Harita örtünce kararın bozulduğu yerleri gösterir; nedensel kanıt değildir; tekrar çalıştırınca küçük farklar normaldir." Süre düğmenin yanında (son ölçüm) ve sonuçta yazılır. Yalnız düğmeyle çalışır. Etiket yazmaz. Video önizlemede kullanılmaz.
- **Tahmini süre (ölçülmedi):** N = 500, toplu: ~1,5–5 s; N = 2000: ~6–20 s.

### 3.6 TracIn etki tahmini (2. faz, isteğe bağlı)

- **Sığıyor mu?** Evet: yalnız `Detect` başlığının 6 son 1×1 Conv'u (≈13 k parametre), 4 checkpoint, 200 eğitim karesi → önbellek ~42 MB, GPU < 1 GB, hazırlık ~20–60 s, sorgu < 1 s (tahmin).
- **Ön koşul:** Eğitimde `save_period = max(1, E // 5)` ve checkpoint başına öğrenme oranı kaydı. Bu yalnız `etki_tahmini` ayarı açıkken yapılır (disk: 4 × 6–20 MB).
- **Yer:** `backend/servisler/aktif_ogrenme/etki.py` (gradyan ve skor), işçi `backend/isciler/etki.py` (hazırlık), uç `GET /api/oneri_etki/<name>`.
- **Dürüstlük:** "Etki" ve "benzerlik" ayrı başlıklarda. EMA/FP16 checkpoint ve AdamW nedeniyle sonuç "yaklaşık sıralama"dır. Kutu dalı ile sınıf dalı ayrı normalize edilir.

---

## 4) KODLAMA GÖREV LİSTESİ (kodlama liderine)

Genel kurallar (CLAUDE.md): katman sırası api → servisler → depolama → utils; `from backend.cekirdek import durum as st`; Blueprint'e url_prefix verilmez; etiketçiye açılacak uç `ETIKETCI_UCLARI`'na yazılır; işçiler `backend.cekirdek.durum`, `backend.api`, Flask içe aktarmaz; testlerde `yama` fikstürü; yeni UI `tasarim.css` belirteçleri ve `.blok`, `.olcu`, `.ray`, `.bos-durum` ile, satır içi stil yok; element id'leri sabit; her değişen klasörün README.md'si ve `docs/` (FEATURES, CHANGELOG, TESTING, ARCHITECTURE, KNOWN_ISSUES, TODO) güncellenir. Mevcut "aktif" ve "rastgele" davranışı **bayt bayt aynı** kalmalıdır.

**Arayüz sözleşmesi (G1 ↔ G2 paralel çalışabilsin diye):**
- Eğitim işçisi (G0) `turlar/tur_NNN/tahmin/vektorler.npz` yazar: `adlar` (str dizisi; etiketli + havuz + test), `vektorler` (float32, L2 normlu), `katman` (str), `model_sha256` (str). ozet.json kare kaydına `"U"` (float) ekler.
- Kuyruk (G1) `st.DURUM["kuyruk_secim"] = {"yontem": "tipik|kapsama|ppal|aktif|rastgele", "ayar": {...}, "neden": {ad: {"tur": "tipik|kapsama|ppal", "metin": str, "deger": {...}}}}` yazar. Panel (G2) yalnız okur; alan yoksa yöntem gerekçesi bölümünü gizler.

### G0 — Eğitim işçisi kancaları (önce bu)
- **Amaç:** Diğer görevlerin ihtiyaç duyduğu dört küçük ek: (a) eğitim tohumu job'dan (`job.get("seed", 42)`; bugün 42 sabit), (b) `etki_tahmini` açıkken `save_period` + checkpoint lr kaydı, (c) `tahmin_et` sonunda tüm etiketli/havuz/test kareleri için SPPF-GAP vektörü → `tahmin/vektorler.npz` (tam kare, letterbox 640, tek ek ileri geçiş; `YoloVektorHook` yeniden kullanılır), (d) ozet.json kare kaydına `"U"` (G1'in `dcus_puani` saf fonksiyonunu çağırır; G1 bitene kadar fonksiyon G0'da `oncelik.py`'ye eklenir, G1 yalnız kullanır).
- **Dosyalar:** `backend/isciler/egitim.py`, `backend/servisler/aktif_ogrenme/oncelik.py` (yalnız `zorluk_katsayisi`, `dcus_puani`), `backend/servisler/egitim/tur.py` (job'a `seed`, `etki_tahmini` geçişi), `backend/servisler/ayarlar.py` (`etki_tahmini` bool, varsayılan False), `backend/isciler/README.md`.
- **Kabul:** Varsayılan ayarla eğitim çağrısı bugünkü argümanlarla aynı (seed 42, `save_period` yok). `vektorler.npz` her eğitimde yazılır, satır sayısı = kare sayısı, normlar 1 ± 1e-5. Ek süre 800 kare için < 30 s (ölçülüp TESTING.md'ye yazılır). `"U"` eski turlarda yoksa her şey eskisi gibi çalışır.
- **Testler:** `testler/test_egitim_kancalari.py`: sahte YOLO ile `model.train` argümanları (seed, save_period yok/var); sahte hook ile npz şeması; `dcus_puani` el hesabıyla (w_c = 1, iki kutu) eşit; `zorluk_katsayisi(1) == 1.2`; eski ozet.json ile `oncelik.hesapla` sonucu değişmez.

### G1 — Yeni seçim yöntemleri
- **Amaç:** TypiClust, ProbCover, PPAL-DCUS'u (a) veri seti kuyruğunda `secim` ayarının yeni değerleri, (b) video kare seçiminde yeni seçenekler olarak eklemek. `aktif` / `rastgele` korunur.
- **Dosyalar:**
  - `backend/servisler/video/kare_secim.py`: `kume_motoru()` → numpy yedeği; `kume_sec(temsilci="tipik", etiketli_vektorler=None)`; yeni `kapsama_sec`, `delta_sec`; `k_merkez_sec(merkezler=None)` (Core-Set düzeltmesi, geriye uyumlu, küçük).
  - Yeni `backend/servisler/aktif_ogrenme/toplu_secim.py`: tek giriş `sec(yontem, adlar, vektorler, etiketli_vektorler, U, butce, seed, ayar)` → `(sira, neden)`. Kuyruk ve deney (G4) aynı fonksiyonu kullanır (kopya yok).
  - `backend/servisler/aktif_ogrenme/kuyruk.py` → `kuyruk_kur`: `secim` yeni değerse ilk `tur_buyuklugu` kare `toplu_secim.sec` sırası, kalanlar mevcut öncelik sırası; denetim kareleri serpiştirmesi aynen. `vektorler.npz` yoksa "aktif"e geri düşer ve nedenini `kuyruk_secim.neden_yok` alanına yazar (sessiz geçiş yok).
  - `backend/servisler/ayarlar.py`: `secim` listesi `["aktif", "rastgele", "tipik", "kapsama", "ppal"]`; yeni sayılar `kapsama_derece` (20), `ppal_havuz` (4).
  - `backend/servisler/aktif_ogrenme/oncelik.py`: `@bilesen("zorluk_entropi", …, 0.0, …)` (ağırlık 0).
  - Video: `backend/servisler/video/kare_secim_is.py` (`SECENEKLER["vektor_model"]` + "yolo", `kumeleme` + "tipik", "kapsama"; `YONTEMLER` + "ppal", `MODELLI` + "ppal"; `yontem_kontrol`: vektör "yolo" ise model şart, kmeans paket şartı numpy yedeğiyle kalkar), `backend/isciler/kare_secim.py` (vektör "yolo" iken `YoloVektorHook` tarama boyunca tüm karelerde açık; `mevcut` karelerin vektörleri `etiketli` olarak geçer; "ppal" dalı), `frontend/kare-secim.js` (seçenek metinleri; id'ler değişmez).
  - G1-ek (isteğe bağlı, sonra): `YoloKutuVektorHook` + `ccms_matrisi` (PPAL 2. aşama); aynı dosyalar.
- **Kabul:** `secim="aktif"` ve `"rastgele"` için `kuyruk_kur` çıktısı değişiklik öncesiyle aynı (anlık görüntü testi). sklearn/faiss yokken "kmeans" ve "tipik" çalışır. Aynı seed → aynı seçim. Bütçe her zaman dolar (aday yetiyorsa). Seçilen kare test ± tampon ve etiketli kare içermez. Her seçilen kare için Türkçe gerekçe üretilir. 5000 kare × 256 boyutta seçim < 10 s (CPU).
- **Testler:** `testler/test_secim_yontemleri.py`: sentetik 2B kümelerde tipik = yoğun merkeze en yakın nokta; etiketli küme atlanır; numpy k-means tohumla tekrarlanır (`find_spec` yamalanarak paketsiz); `kapsama_sec` ön-örtme, en yüksek derece, eşitlikte küçük kare no; `delta_sec` hedef dereceyi ±%20 tutturur; `k_merkez_sec(merkezler=...)` rastgele ilk kareyi atlar; `dcus` havuzu 4×bütçe. `test_kare_secim_is.py` ve `test_kare_secim.py` genişletilir (yeni seçenek doğrulama, sahte model + sahte vektörle "tipik"/"ppal" işçi akışı). `test_oncelik.py`: yeni bileşen ağırlık 0 → puanlar aynı.

### G2 — "Bu kareyi neden önerdim?" paneli
- **Amaç:** 3.4'teki panel (Bölüm A + B; C, G6'da).
- **Dosyalar:** Yeni `backend/servisler/aktif_ogrenme/neden.py` (`neden_paneli(ad, k=6)`: `oncelik.hesapla` + `BILESENLER` meta + `kuyruk_secim.neden` + `vektorler.npz` kosinüs; dosya okuması bir kez önbelleğe alınır, tur değişince geçersiz); `backend/api/aktif_ogrenme.py` → `GET /api/oneri_neden/<path:name>`; `backend/cekirdek/yetki.py` → `ETIKETCI_UCLARI` + `"aktif_ogrenme.oneri_neden"`; küçük resimler için mevcut `etiketleme.kirpinti` ucu tüm kare kutusuyla kullanılır (gerekirse `en_fazla` genişlik parametresi, geriye uyumlu); yeni `frontend/sayfalar/neden-panel.js`, `frontend/sayfalar/neden-panel.css`, `frontend/sayfalar/README.md`; `frontend/index.html`'e yalnız `<link>`/`<script>` ve açıklama alanının içine tek kapsayıcı (`id="neden-panel"`). Etiketleme ekranı yerleşimi değişmez; panel mevcut açıklama alanında açılır-kapanır `.blok`.
- **Kabul:** Yanıt `{bilesenler:[{ad, baslik, katki, deger, kaynak}], olculmeyen:[...], secim:{yontem, metin}|null, benzerler:[{ad, benzerlik}], vektor:{katman, model_sha256, not}}`. `katki` toplamı 1 ± 1e-6, büyükten küçüğe. Benzerler yalnız etiketli (model etiketi değil, test değil) karelerden, en fazla 6, benzerliğe göre azalan. Vektör dosyası yoksa 200 + `benzerler: []` + `.bos-durum` metni "Benzer kareler, model bir kez eğitildikten sonra görünür." Hiçbir etiket dosyası yazılmaz. Arayüz metninde "bakarak karar verdi" geçmez; başlık birebir "Modelin gözünde en çok benzeyen etiketli kareler". Satır içi stil yok.
- **Testler:** `testler/test_neden_paneli.py`: sahte ozet.json + sahte npz ile şema, sıralama, test/model-etiketi karelerinin dışlanması; npz yok durumu; etiketçi çerezle 200 (yetki); etiket klasörü özeti önce/sonra aynı; `frontend/sayfalar/neden-panel.js` ve yanıt metninde yasak ifade taraması (`bakarak karar`), zorunlu başlık varlığı.

### G3 — D-RISE benzeri ısı haritası
- **Amaç:** 3.5'teki kutu düzeyi ısı haritası, düğmeyle.
- **Dosyalar:** Yeni `backend/utils/drise.py` (saf numpy: `maskeler(n, izgara, p, boyut, seed)`, `benzerlik(hedef, sinif, kutular, skorlar, siniflar)`, `topla(agirliklar, maskeler)`); `backend/servisler/kalite/aciklama.py` → `isi_haritasi_hesapla` (model `backend/servisler/model/aktif.py` üzerinden; toplu çağrı `backend/utils/cikarim.py`'ye geriye uyumlu `toplu` parametresi olarak, ayrı çıkarım yolu yazılmaz); `backend/api/etiketleme.py` → `GET /api/acikla_isi/<path:name>`; `backend/cekirdek/yetki.py` → `"etiketleme.acikla_isi"`; yeni `frontend/sayfalar/isi-haritasi.js`, `frontend/sayfalar/isi-haritasi.css`; `frontend/index.html` yalnız `<link>`/`<script>`; düğme mevcut açıklama panelinin içinde ("Isı haritası (yaklaşık X s)").
- **Kabul:** Eğitim / video etiketleme / kare seçim işçisi GPU'yu kullanırken 409 + "İş bitince deneyin." (gizlenmez). Yanıtta 3.5'teki tüm alanlar. Aynı seed → aynı harita. Taban benzerlik düşükse harita yok + açıklama. Kaplama saydamlık kaydırıcılı, kapatılabilir; etiket/kutu verisi değişmez. N = 500 süresi ölçülüp TESTING.md'ye yazılır.
- **Testler:** `testler/test_drise.py`: maske şekli, [0,1] aralığı, ortalama ≈ p (±0,05), seed tekrarı; sahte dedektör (yalnız kutunun ortası açıkken bulan) ile ısı tepe noktası kutu içinde; uç şeması, 409 durumu, düşük taban benzerlik; etiket dosyaları değişmez; `drise.py` proje içi import yapmaz (utils kuralı).

### G4 — "100 → 100" deney işçisi + uçlar + grafik
- **Amaç:** Kullanıcı etiketlerini kâhin (oracle) sayan, test kopyasında çalışan karşılaştırma deneyi.
- **Tasarım:**
  - **Veri:** Kullanıcının etiketli kareleri **kopyalanır**: `<calisma>/deneyler/al_100_100/<zaman>/`. Kullanıcı veri setine yazılmaz.
  - **Bölümler:** Test seti sabit ve zaman tamponlu (sunucu tarafında `test_seti.test_seti_hesapla` mantığıyla bir kez hesaplanır, job'a liste olarak yazılır; işçi `durum` içe aktarmaz). Tohum = kullanıcının 100 başlangıç karesi (verilmezse `tohum_listesi` ile eşit aralıklı 100). Havuz = kalan **etiketli** kareler − test ± tampon. Kâhin: seçilen karenin etiketi kopyadan "açılır".
  - **Kollar (tam sürüm):** `rastgele`, `aktif` (mevcut öncelik sırası, ağırlıklar kayda anlık yazılır), `tipik`, `kapsama`, `ppal`. Hepsi aynı 100 tohumdan başlar, 100 kare seçer (`toplu_secim.sec`, G1).
  - **Tekrar:** En az 3. Tekrar r: başlangıç modeli eğitim tohumu r ile eğitilir; rastgele kol tohumu r; k-means tohumu r. Tüm kollar o tekrarın aynı başlangıç modelini ve aynı vektörlerini kullanır (eşli karşılaştırma).
  - **Eğitim:** Yeni eğitim kodu yazılmaz; `python -m backend.isciler.egitim` kopya üzerinde job dosyasıyla çağrılır (G0'daki `seed`). 200 karelik kol eğitimlerinde `tahmin` listesi boş verilir (havuz tahmini yalnız başlangıç modelinde gerekir).
  - **Ölçü:** `Isci.test_degerlendir` → `map5095` (birincil), `map50`, sınıf bazlı AP. Hepsi aynı test seti, aynı fonksiyon.
  - **Çıktı:** `sonuc.json` (kol × tekrar, ortalama, standart sapma, rastgeleye göre eşli fark, süreler, ayar ve kod/model özetleri), `sonuc.csv`, `grafik.png` (matplotlib Ultralytics ile zaten kurulu; nokta = tekrar, çubuk = ortalama ± std). Eşli farkın mutlak değeri 2 × std'den küçükse metin "ayırt edilemedi" yazar; "kazandı" denmez.
- **Dosyalar:** Yeni `backend/isciler/al_deney.py`; yeni `backend/servisler/aktif_ogrenme/deney.py` (job kurma, kopyalama, bölümler); yeni Blueprint `backend/api/deney.py` (`POST /api/deney/al/baslat`, `GET /api/deney/al/<id>/durum`, `GET /api/deney/al/<id>/sonuc`, `POST /api/deney/al/<id>/iptal`; yalnız yönetici) ve `backend/__init__.py`'de kayıt; `backend/isciler/README.md`, `backend/api/README.md`.
- **Süre tahmini (RTX 3050 6 GB, YOLOv8n/YOLO11n, ölçülmedi):**
  - Varsayımlar: 4K kare, uygulamanın varsayılanı **parçalı 640, örtüşme 0,2** → kare başına 8 × 4 = 32 parça; nesneli parçalar + %15 boş → kare başına ~13–19 parça. Windows'ta `workers = 0` (veri yükleme ana süreçte) → eğitim hızı ~50–80 parça/s (varsayım).
  - 200 karelik bir eğitim: ~2600–3800 parça/epoch → ~45–75 s/epoch + doğrulama → **25 epoch ≈ 20–35 dk**, test ölçümü dahil.
  - 100 karelik başlangıç eğitimi ≈ 10–18 dk; havuz tahmini + vektör (~800 kare × 32 parça) ≈ 4–6 dk.
  - **Tam sürüm** (5 kol × 3 tekrar, 25 epoch, başlangıç modeli tekrar başına): 3 × (15 + 5) + 15 × 28 ≈ **8 saat** (gece işi).
  - **Kısa sürüm** (önerilen ilk çalıştırma): kollar `rastgele`, `aktif`, `tipik`, `ppal`; 3 tekrar; `epochs = 15`, `patience = 5`, `bos_parca_orani = 0.05`; tek ortak başlangıç modeli (tekrarlar seçim ve eğitim tohumuyla ayrışır) → 12 × ~14 dk + ~15 dk ≈ **3–3,5 saat**.
  - **Duman sürümü** (yalnız hattı sınamak için, karar için DEĞİL): 1 tekrar, 2 kol, 3 epoch ≈ 15 dk.
  - **Tam kare imgsz 640** (görev metnindeki ayar) epoch başına ~5–10 s, eğitim başına ~4–6 dk, tam sürüm ≈ 1,5 saat; ama 4K'da 20 px'lik insan ~3 px'e iner, mAP çok düşük ve yöntem farkları görünmeyebilir. Bu ayar seçilirse sonuç sayfasında uyarı yazılır.
  - İşçi ilk epoch'u ölçüp kalan süreyi (ETA) yazar; tahmin 12 saati aşarsa başlamadan uyarır.
- **Kabul:** Kullanıcının images/labels klasörlerinin içerik özeti deneyden önce ve sonra aynı. Tüm kollarda tohum ve test listesi aynı (sonuc.json'da özetle kanıtlanır). Hiçbir kol test ± tampon karesi seçmez. Eğitim sürerken deney başlatılamaz (409). İptal tamamlanmış ölçümleri korur. İşçi Flask / `durum` / `backend.api` içe aktarmaz.
- **Testler:** `testler/test_al_deney.py`: sahte eğitim (sabit mAP döndüren) ve sahte seçicilerle uçtan uca; sonuc.json şeması, ortalama/std/eşli fark; "ayırt edilemedi" kuralı; kopya klasör dışına yazmama; kâhin yalnız seçilen karelerin etiketini açar; test-tampon dışlaması; iptal; işçi içe aktarma denetimi (mevcut işçi testleri deseniyle).

### G5 — "Aktif Öğrenme Laboratuvarı" sayfası
- **Amaç:** Her yöntemi oyuncak 2B verilerle etkileşimli anlatan, deney grafiğini gösteren eğitim sayfası (MYO düzeyi).
- **İçerik:**
  - **"5 dakikada aktif öğrenme"** girişi: 5 kısa paragraf (belirsizlik, çeşitlilik, tipiklik, soğuk başlangıç, neden ölçüyoruz) + sözlük.
  - Kartlar (her biri canvas + düğmeler + "uygulamadaki dosya" satırı + kaynak):
    - Rastgele (taban).
    - **Core-Set — en uzak nokta:** "Sonraki" düğmesi, en uzak noktaya çizgi, δ daireleri, "etiketlileri başlangıç say" anahtarı, aykırı nokta anahtarı. Dosya: `kare_secim.py → k_merkez_sec`.
    - **TypiClust — en tipik nokta:** kümeler, nokta yarıçapı = tipiklik, bütçe kaydırıcısı (faz geçişini göster). Dosya: `kume_sec(temsilci="tipik")`.
    - **ProbCover — şemsiye:** δ kaydırıcısı, örtme % ve saflık % ölçüleri (`.olcu`). Dosya: `kapsama_sec`.
    - **Belirsizlik — güven çubuğu:** bir kutunun güven çubuğu 0–1; entropi eğrisi; "%50 civarı en kararsız". Dosya: `oncelik.py → belirsizlik, entropi`.
    - **PPAL — iki aşama:** U çubukları, havuz sınırı. Dosya: `oncelik.py → dcus_puani`, `toplu_secim.py`.
    - **Açıklama araçları:** benzerlik ≠ etki (kısa metin), D-RISE maske animasyonu.
  - **Deney grafiği:** `GET /api/deney/al/<id>/sonuc` (G4) okunur, satır içi SVG ile çizilir (dış kütüphane yok); deney yoksa `.bos-durum` + "Deneyi başlat" (yönetici).
  - **Kaynakça:** yalnız `00-liste.md`'deki doğrulanmış bağlantılar (bu belgenin 6. bölümü).
- **Dosyalar:** Yeni `frontend/sayfalar/al-lab.html`, `al-lab.js`, `al-lab.css`; `backend/api/sayfalar.py` → `GET /al-lab` (`send_from_directory`); `frontend/sayfalar/README.md`; kılavuz/menüden tek bağlantı (`frontend/index.html` ya da `kilavuz.html`, id'ler değişmez).
- **Kabul:** Sayfa ağsız (offline) çalışır; satır içi `style=` yok; `tasarim.css` belirteçleri; 375 px'de yatay kaydırma yok; demolar sabit tohumla tekrarlanır ve "Tohumu değiştir" düğmesi var; her kartta doğru dosya adı; deney yokken sayfa hata vermez.
- **Testler:** `testler/test_al_lab.py`: `/al-lab` 200; JS/CSS dosyaları servis ediliyor; HTML'de `style=` yok; "5 dakikada aktif öğrenme" metni var; kaynakça bağlantıları `00-liste.md` bağlantılarının alt kümesi; anılan dosya/fonksiyon adları kodda gerçekten var (grep).

### G6 — TracIn etki tahmini (2. faz, isteğe bağlı)
- **Amaç:** Panelde ayrı "Etki tahmini (yaklaşık)" sekmesi.
- **Dosyalar:** Yeni `backend/servisler/aktif_ogrenme/etki.py`, yeni `backend/isciler/etki.py`, `backend/api/aktif_ogrenme.py` → `GET /api/oneri_etki/<path:name>` (hazırlık yoksa 202 + iş durumu), `backend/cekirdek/yetki.py`, `frontend/sayfalar/neden-panel.js` (sekme).
- **Kabul:** `etki_tahmini` kapalıyken hiçbir şey değişmez ve sekme "Bu tur için checkpoint kaydı yok" der. Gradyan yalnız son 1×1 Conv'larda; GPU < 1 GB (ölçülür). Önbellek etiket mtime + checkpoint özeti ile geçersizleşir. Sonuç yüzde/olasılık gibi gösterilmez. Checkpoint'ler arası Spearman sıra uyumu < 0,5 ise "belirsiz".
- **Testler:** `testler/test_etki.py`: küçük sahte ağ ile TracInCP = elle hesaplanan iç çarpım toplamı; proponent/opponent işaretleri; önbellek geçersizleşmesi; kapalı ayar davranışı.

### Dosya çakışmaları ve sıralama

| Dosya | Dokunan görevler | Öneri |
|---|---|---|
| `backend/isciler/egitim.py` | G0 (G4, G6 yalnız kullanır) | Yalnız G0 düzenler; **ilk** biter |
| `backend/servisler/aktif_ogrenme/oncelik.py` | G0 (`dcus_puani`, `zorluk_katsayisi`), G1 (`@bilesen`) | G0 → G1 |
| `backend/servisler/ayarlar.py` | G0 (`etki_tahmini`), G1 (`secim` değerleri) | G0 → G1 |
| `backend/servisler/video/kare_secim.py`, `kare_secim_is.py`, `isciler/kare_secim.py`, `frontend/kare-secim.js`, `kuyruk.py` | G1 | Tek sahip |
| `backend/api/aktif_ogrenme.py` | G2, G6 | G2 → G6 |
| `backend/cekirdek/yetki.py` (`ETIKETCI_UCLARI`) | G2, G3, G6 | Tek satırlık eklemeler; birleştirmede sırayla |
| `frontend/index.html` | G2, G3, G5 (bağlantı) | Yalnız `<link>`/`<script>`/tek kapsayıcı; G2 → G3 → G5 |
| `frontend/sayfalar/neden-panel.js` | G2, G6 | G2 → G6 |
| `backend/servisler/kalite/aciklama.py`, `backend/api/etiketleme.py`, `backend/utils/drise.py` | G3 | Tek sahip |
| `backend/utils/cikarim.py` | G3 (geriye uyumlu `toplu`) | Gece çalışmasında **izlenmeyen yeni dosya** (A1); G3 başlamadan önce A1 işiyle uzlaşılmalı |
| `backend/api/sayfalar.py` | G5 | Tek sahip |
| `backend/__init__.py` | G4 (Blueprint kaydı) | Tek satır |
| `frontend/sayfalar/README.md`, `docs/*.md` | Hepsi | Her görev kendi bölümünü ekler; lider en sonda birleştirir |

**Önerilen sıra:** G0 → (G1 ∥ G2 ∥ G3 paralel) → G4 (G0 + G1 gerekli) → G5 (G4'ün `sonuc.json` şeması sabitlenince; sahte veriyle önden başlayabilir) → G6 (isteğe bağlı). Önce G4'ün **kısa sürümü** çalıştırılır; sonuca göre tam sürüm gece çalıştırılır.

**Belgelere yazılacaklar (lider):** FEATURES (yeni seçimler, panel, ısı haritası, deney, laboratuvar), CHANGELOG, TESTING (yeni testler + ölçülen süreler), ARCHITECTURE (`toplu_secim.py`, `neden.py`, `deney.py`, `al_deney.py`, `drise.py`, `api/deney.py`), KNOWN_ISSUES (aşağıdaki 1–3), TODO (BADGE kolu, CALD ölçüm alanı, hareket telafili titreme, CCMS, DINOv2 karşılaştırması).

---

## 5) Riskler ve açık sorular

**Bilinen sorunlar (KNOWN_ISSUES'a):**
1. `titreme` yalnız insan etiketli komşu varsa hesaplanır; 100 etiketli karede çoğu aday için 0 kalır ve sessizce susar (rapor 15). Ayrıca hareket telafisi yok: drone kayınca düz IoU sahte "kayboldu" sayar.
2. `k_merkez_sec` etiketli kareleri başlangıç merkezi saymaz, rastgele bir kareden başlar (rapor 01); `yakinlik_uygula` sonrası bütçe dolmayabilir.
3. `oncelik.py` → `kutu_kararliligi` Choi vd. (ICCV 2021) makalesine atıf veriyor ama hesap farklı (önceki modele göre kutu kayması); atıf "esinlenme" olarak düzeltilmeli (00-liste notu).

**Riskler:**
- **Vektör kalitesi:** TypiClust ve ProbCover'ın başarısı vektöre bağlı. SPPF-GAP tüm karenin ortalaması; 4K'da küçük insanları taşımayabilir, 100 kareyle eğitilmiş zayıf modelden gelir ve her eğitimde değişir. DINOv2 kurulursa (`pip install transformers`, kullanıcı kararı) karşılaştırılmalı.
- **Rejim belirsizliği:** Makalelerin "az bütçe"si sınıf başına 1–5 etiket; bizde sınıf başına ~50 kare ama tespit görevi. Hangi yöntemin kazanacağı önceden bilinemez; deney bunun için var.
- **İstatistik gücü:** 3 tekrar az. PPAL makalesinde bile yöntem farkları ~0,5 mAP, std ~0,5–0,7. Fark küçükse sonuç "ayırt edilemedi" olacaktır; bu da geçerli bir sonuçtur.
- **Eğitim belirleniminsizliği:** Eğitim `deterministic=False`; aynı tohum bile küçük farklar verir. Eşli tasarım bunu azaltır, yok etmez.
- **Süre:** Tüm süreler tahmin. Parçalı eğitim süresi nesne yoğunluğuna bağlı; ilk epoch ölçülmeden tam sürüm başlatılmamalı.
- **GPU paylaşımı:** Deney, D-RISE, TracIn ve uygulamanın eğitimi aynı 6 GB'ı kullanır; kilit ve 409 şart.
- **Kalabalık kare şişmesi (PPAL):** `conf_aday = 0,05` ile çok zayıf kutu U'yu şişirir; `en_fazla_kutu = 100` sınırı ve eşik deneyde kayda yazılmalı.
- **Kopya kareler:** Drone havada asılı kalınca yüzlerce benzer kare "yoğun" görünür; `tekrar_at` + `yakinlik_uygula` açık kalmalı.
- **Açıklama yanlış okunması:** Benzerlik, etki ve ısı haritası "modelin gerekçesi" diye okunabilir; metinler testle kilitlenir.
- **Çalışma ağacı:** Dalda kaydedilmemiş gece değişiklikleri var (`cikarim.py`, `egitim.py`, `kare_secim.py`…). Kodlama başlamadan bu değişiklikler kaydedilmeli ya da sahibiyle uzlaşılmalı.

**Açık sorular (kullanıcıya):**
1. Kâhin havuzu: `testt3/deney_100_100_800` içindeki 800 aday kare **etiketli mi**? Değilse havuz yalnız etiketli karelerle sınırlı kalır ve deney küçülür.
2. Pilot mAP'leri (0,555 / 0,592 …) parçalı mı, tam kare mi ölçüldü? Deney aynı ayarla karşılaştırılabilir olmalı.
3. Test seti: tek videodan mı? Birden çok video varsa test için ayrı bir video ayırmak zaman tamponundan daha güvenli.
4. Tam sürüm (~8 saat) gece çalıştırılabilir mi, yoksa yalnız kısa sürüm mü?
5. Panel etiketçilere de görünsün mü (o zaman `ETIKETCI_UCLARI` eklemeleri gerekir), yoksa yalnız yöneticiye mi?
6. DINOv2 kurulmasına izin var mı (indirme ~90 MB)? Vektör karşılaştırması için faydalı olur.

---

## 6) Kaynakça (yalnız `00-liste.md`'de doğrulanmış bağlantılar)

1. Sener, O., Savarese, S. Active Learning for Convolutional Neural Networks: A Core-Set Approach. ICLR 2018. https://arxiv.org/abs/1708.00489
2. Ash, J. T., Zhang, C., Krishnamurthy, A., Langford, J., Agarwal, A. Deep Batch Active Learning by Diverse, Uncertain Gradient Lower Bounds. ICLR 2020. https://arxiv.org/abs/1906.03671
3. Hacohen, G., Dekel, A., Weinshall, D. Active Learning on a Budget: Opposite Strategies Suit High and Low Budgets. ICML 2022. https://arxiv.org/abs/2202.02794
4. Yehuda, O., Dekel, A., Hacohen, G., Weinshall, D. Active Learning Through a Covering Lens. NeurIPS 2022. https://arxiv.org/abs/2205.11320
5. Pourahmadi, K., Nooralinejad, P., Pirsiavash, H. A Simple Baseline for Low-Budget Active Learning. arXiv 2021. https://arxiv.org/abs/2110.12033
6. Choi, J., Elezi, I., Lee, H.-J., Farabet, C., Alvarez, J. M. Active Learning for Deep Object Detection via Probabilistic Modeling. ICCV 2021. https://arxiv.org/abs/2103.16130
7. Yu, W., Zhu, S., Yang, T., Chen, C. Consistency-based Active Learning for Object Detection. CVPR 2022 Workshop. https://arxiv.org/abs/2103.10374
8. Yang, C., Huang, L., Crowley, E. J. Plug and Play Active Learning for Object Detection. CVPR 2024. https://arxiv.org/abs/2211.11612
9. Zolfaghari Bengar, J., Gonzalez-Garcia, A., Villalonga, G., Raducanu, B., Aghdam, H. H., Mozerov, M., Lopez, A. M., van de Weijer, J. Temporal Coherence for Active Learning in Videos. ICCV Workshops 2019. https://arxiv.org/abs/1908.11757
10. Koh, P. W., Liang, P. Understanding Black-box Predictions via Influence Functions. ICML 2017. https://arxiv.org/abs/1703.04730
11. Pruthi, G., Liu, F., Kale, S., Sundararajan, M. Estimating Training Data Influence by Tracing Gradient Descent. NeurIPS 2020. https://arxiv.org/abs/2002.08484
12. Petsiuk, V., Jain, R., Manjunatha, V., Morariu, V. I., Mehra, A., Ordonez, V., Saenko, K. Black-box Explanation of Object Detectors via Saliency Maps. CVPR 2021. https://arxiv.org/abs/2006.03204
