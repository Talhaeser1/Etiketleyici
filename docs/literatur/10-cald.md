# 10 — CALD: Tutarlılığa Dayalı Aktif Öğrenme (Nesne Tespiti)

## 1) Künye ve doğrulanmış bağlantı

- **Başlık:** Consistency-based Active Learning for Object Detection
- **Yazarlar:** Weiping Yu, Sijie Zhu, Taojiannan Yang, Chen Chen
- **Bağlantı:** https://arxiv.org/abs/2103.10374 (2026-11-06'da açıldı ve okundu; tam metin: https://arxiv.org/html/2103.10374v3)
- **Sürümler:** v1 18 Mart 2021, v2 23 Mart 2021, v3 11 Nisan 2022
- **Yayın yeri:** arXiv sayfasındaki "Comments" alanında **"CVPR 2022 Workshop"** yazıyor. "Journal-ref" alanı boş; hangi atölye olduğu sayfada belirtilmiyor. Kaynak gösterirken "CVPR 2022 Workshop (arXiv:2103.10374)" yazılmalı.
- **Kod:** Yazarlar kodun açık olduğunu söylüyor (bağlantı makalede).

## 2) Yöntem adım adım

CALD iki aşamalıdır. Model önce etiketsiz her resmi **iki kez** görür: resmin kendisi ve bozulmuş (artırılmış) hali.

1. **Tahmin, iki kez.** Her etiketsiz resim için dedektör hem orijinal resimde hem artırılmış resimde çalıştırılır. Makalede denenen artırmalar: yatay çevirme (F), cutout/kesip silme (C), küçültme (D), döndürme (R), Gauss gürültüsü (G), tuz-biber gürültüsü (S). Son yöntem **FCDR** birleşimini kullanır. Yazarlara göre yöntem belirli bir artırmaya bağlı değildir.
2. **Kutuları eşleştir.** Orijinal resimdeki her kutu (b_k), artırmanın geometrisiyle aynı yere taşınır (ör. çevirmede x koordinatı aynalanır). Artırılmış resimdeki kutulardan IoU'su en yüksek olan (b'_k) onun eşi sayılır.
3. **Kutu başına tutarlılık:** `m_k = C^b_k + C^s_k`
   - Konum terimi: `C^b_k = IoU(b_k, b'_k)`. Kutu yerinde mi kalmış?
   - Sınıf terimi: `C^s_k = w_k · (1 − JS(s_k ‖ s'_k))`. İki tahmindeki sınıf olasılık dağılımları benziyor mu? JS, Jensen-Shannon ıraksamasıdır. `w_k = ½·(max s_k + max s'_k)`, düşük güvenli kutuların etkisini azaltan güven ağırlığıdır.
   - İki terim de sınırlı olduğu için m_k 0 ile 2 arasındadır. Yazarlar JS'yi KL'ye bu sınırlılık yüzünden tercih etmiş.
4. **Resim puanı:** `M(x) = E_A[ min_k |m_k − β| ]`, β = 1,3.
   - Fikir şu: m_k çok yüksekse model zaten emindir. m_k çok düşükse eşleşme büyük ihtimalle anlamsızdır (ör. arka plandaki çöp kutu). En bilgilendirici kutular, m_k'nın β civarında olduğu "yarı tutarlı" kutulardır.
   - Ortalama değil **minimum** alınır: resmin en kararsız tek bölgesi belirleyicidir. Ablasyonda ortalamaya geçmek başarıyı belirgin biçimde düşürüyor.
   - β, ızgara aramasıyla bulunmuş ve bütün veri setlerinde 1,3 olarak kullanılmış. β üst sınıra (2) yaklaşınca CALD rastgele seçimden bile kötü.
5. **Ön havuz:** Resimler M'ye göre sıralanır ve bütçeden **%20 fazla** aday tutulur. Makalede %20 en iyi oran; %30 ve %40 daha kötü.
6. **İkinci aşama, sınıf dengesi:** Etiketli havuzun sınıf dağılımı (Δ_L) ile her adayın tahmin edilen sınıf dağılımı (Δ_U) karşılaştırılır. Δ_U, orijinal ve artırılmış tahminlerdeki en yüksek sınıf skorlarından hesaplanır. Etiketli havuza en çok **benzemeyen** (JS'si en büyük) aday seçilir ve havuza eklenir. Bütçe dolana kadar bu tekrarlanır. Sonuçta baskın sınıf (ör. insan) azalır, az görülen sınıflar artar.

**Deney düzeni ve sonuçlar (makaleden):**
- Faster R-CNN ve RetinaNet (ResNet-50 + FPN). **YOLO denenmemiş.**
- VOC: 500 etiketle başlanıyor, her turda 500 ekleniyor. COCO: 5000 + tur başına 1000.
- Faster R-CNN'de rastgele seçime göre ortalama +2,9 (VOC07), +2,8 (VOC12), +0,8 (COCO) mAP.
- Kazanç ilk turlarda en büyük; sonraki turlarda azalıyor.
- Hesap süresi makalede **ölçülmemiş**.

## 3) Bizim koda nasıl girer

### Mevcut bileşenlere benzerlik ve fark

| Bizdeki bileşen (`backend/servisler/aktif_ogrenme/oncelik.py`) | Neyi karşılaştırır | CALD ile ilişkisi |
|---|---|---|
| `ogretmen_ogrenci` (`ts`) | **Aynı resim, iki farklı model** (bu tur ve önceki tur) | **Aynı aile, farklı eksen.** İkisi de "iki görüş anlaşıyor mu?" diye sorar ve eşleştirme/anlaşmazlık mantığı aynıdır. Ama CALD **tek model, iki farklı girdi** kullanır. Önceki tur modeli gerektirmez, bu yüzden **ilk turda da** çalışır. `ts` ise ilk turda `None` döner. |
| `kutu_kararliligi` (`kk = 1 − ortalama IoU`) | Önceki modelle eşleşen kutuların IoU'su | **En yakın benzer.** CALD'ın `C^b_k = IoU(b_k, b'_k)` terimi bunun artırma karşılığıdır. Farkları: (a) `kk` ortalama alır, CALD minimum alır; (b) `kk` modeller arasıdır, CALD artırmalar arasıdır. |
| `sinif_belirsizligi` (`sinif_bel`) | Aynı nesneye önceki model başka sınıf demiş mi | CALD'ın `C^s_k` terimine benzer, ama bizimki sınıf **etiketinin** değişip değişmediğine bakar (evet/hayır). CALD dağılım farkını (JS) ölçer. Not: YOLO kutu başına yalnız en iyi sınıfın güvenini verir, tam olasılık vektörü vermez. Bu yüzden JS yerine "sınıf aynı mı + güven farkı" kullanmak gerekir. |
| `titreme` (`t`) | Komşu video karelerinde var-yok-var | **Kavramca akraba:** komşu kare, "doğal artırma"dır (küçük kayma ve ışık değişimi). CALD yapay artırma kullanır. Titreme bedavadır, CALD ek çıkarım ister. |
| `belirsizlik` (`u`), `entropi` (`e`) | Tek geçişte güven değeri | **Benzemez.** CALD güvene değil, tahminin **bozulmaya karşı sağlamlığına** bakar. Yüksek güvenli ama çevirince kaybolan kutuyu `u` kaçırır, CALD yakalar. |
| `sinif_dengesi` | Ters frekans ağırlığı | CALD'ın 2. aşamasıyla **aynı amaç**, farklı yol: bizimki puana eklenen bir terimdir, CALD sıralamadan sonra açgözlü (greedy) bir yeniden seçim yapar. Bizde bu ihtiyaç zaten karşılanıyor; 2. aşamayı ayrıca kurmaya gerek yok. |

**Sonuç:** CALD'ın 1. aşaması bizde **yok**. Bizdeki bütün tutarlılık ölçüleri ya zamana (`titreme`) ya modeller arasına (`ts`, `kk`, `oynaklik`) dayanıyor. "Aynı model, aynı kare, bozulmuş girdi" ekseni boş.

### Önerilen tasarım (henüz kod değil)

**a) Tahmin işçisinde ikinci geçiş** (`backend/isciler/egitim.py`, `tahmin_et` döngüsü):
- `self.kare_tahmin(model, img, ...)` sonrasında, ayar açıksa `img[:, ::-1]` (yatay çevrilmiş kare) ile **aynı fonksiyon** ikinci kez çağrılır. Böylece tek çıkarım yolu `backend/utils/cikarim.py::tahmin_et` korunur ve yeni çıkarım kodu yazılmaz.
- Dönen kutuların x'leri geri aynalanır: `x1' = W − x2`, `x2' = W − x1`.
- Yeniden yazmaya gerek yok. Mevcut `P.eslestir(b, c, b2, c2)` eşleşme sayısını ve IoU'ları zaten veriyor (`ts` ve `kk` için kullanılıyor). Aynı çağrı, çevrilmiş tahminle yapılır.
- Ham ölçü olarak `ozet.json` kare kaydına tek alan yazılır, ör. `"art"`: kutu başına `m_k = IoU + w·[aynı sınıf]·(1 − |s − s'|)`, ardından `min_k |m_k − β|`. Bu değer 0..1'e çevrilip kaydedilir. Ayrıca eşleşmeyen kutu oranı gibi basit bir anlaşmazlık değeri de yazılabilir; `P.anlasmazlik` yeniden kullanılabilir.
- Mimari kural korunur: ham ölçü işçide bir kez hesaplanır, ağırlıkla birleştirme sunucuda yapılır.

**b) Yeni bileşen** (`oncelik.py`):
```python
@bilesen("artirma_tutarliligi", "Çevirince değişiyor", 0.0, guven=True, faz=4,
         neden=lambda v, k, b: "Kare aynalanınca model farklı kutular buluyor; tahmini kırılgan." if v >= 0.4 else None,
         kaynak="Yu vd., CALD, CVPR 2022 Workshop (arXiv:2103.10374)")
def _artirma_tutarliligi(k, b):
    """Aynı model, aynı kare, yatay çevrilmiş girdi: tahminlerin tutarsızlığı (CALD 1. aşama, sade sürüm)."""
    return _d(k, "art")
```
Başlangıç ağırlığı 0 olmalı. Eski turlarda `art` alanı yok; `_d` bu durumda `None` döner ve ağırlık diğer bileşenlere dağıtılır (geriye uyumluluk). Ağırlık ancak kendi verimizde test edildikten sonra açılmalı (bkz. 7).

**Hangi artırma?** Drone görüntüsünde yatay çevirme en ucuz ve en güvenli seçimdir: koordinat dönüşümü kesindir ve sınıf anlamı değişmez. Ancak Ultralytics eğitimde varsayılan olarak `fliplr=0.5` uygular. Model çevirmeyi zaten eğitimde görmüştür, bu yüzden çevirme tutarlılığı çoğu karede yüksek çıkar ve az bilgi taşır. 90° döndürme (yukarıdan çekimde anlamı korur) ya da hafif gürültü daha ayırt edici olabilir. Küçültme (D) ise 4K'daki küçük insanları yok eder; bizim için önerilmez. Bunu makale değil, bizim değerlendirmemiz olarak not ediyoruz.

## 4) Hesap maliyeti (RTX 3050 6 GB, her kare 2 kat tahmin)

- 4K kare (3840×2160), 640 px parçalar ve %20 örtüşmeyle yaklaşık **8 × 5 ≈ 40 parça** eder. CALD ile kare başına yaklaşık **80 parça** çıkarımı gerekir.
- **Tahmini süre, ölçülmedi:** FP16 küçük YOLO modelinde 640 px parça başına birkaç ile ~15 ms arası (model boyuna göre). Bu da kare başına ek ~0,2–0,6 s demek. 1000 aday karede ek **~3–10 dakika**. Aday havuzu 5000 kareyse ek süre yarım saate çıkabilir.
- **Bellek:** İkinci geçiş sıralı çalışır ve aynı modeli kullanır, VRAM ihtiyacı artmaz. Çevrilmiş kare CPU'da `img[:, ::-1]` görünümüdür; bitişik kopyası ~25 MB'tır.
- **Ucuzlatma yolları:**
  1. İkinci geçişi yalnız ilk geçişte en yüksek puanı alan ilk ~%20–30 karede çalıştırmak. CALD'ın da "bütçe + %20 ön havuz" fikri var.
  2. Yalnız tahmin kutusu içeren parçaları ikinci kez işlemek. Ancak kaçan nesneyi bulma şansı azalır.
  3. Ultralytics'in hazır `augment=True` TTA'sı: tek çağrıda çevirme ve ölçek uygular, ama sonuçları **birleştirip** döndürür. Tutarsızlık ölçmek için iki ayrı listeye ihtiyacımız olduğundan uygun değildir.
- Gerçek süre ölçülmeden ağırlık açılmamalı. Eğitim sonrası tahmin aşamasının süresi raporda iki katına yaklaşacak.

## 5) MYO öğrencisine bir paragraf

Bir arkadaşına fotoğraf gösterip "kaç kişi var?" diye soruyorsun. Sonra aynı fotoğrafın aynadaki halini gösterip yine soruyorsun. İki cevap aynıysa arkadaşın o fotoğrafı gerçekten anlamıştır. Biri "3 kişi", diğeri "5 kişi" diyorsa kafası karışıktır ve o fotoğrafı ona açıklamak en çok işe yarar. CALD da bunu yapar: model her kareye bir normal, bir de aynalanmış ya da döndürülmüş haliyle bakar. Kutular yer değiştiriyorsa ya da sınıf değişiyorsa (insan mı taşıt mı?), o kareyi etiketlemesi için insana önerir. Bedeli şu: model her kareye iki kez baktığı için tahmin süresi yaklaşık iki katına çıkar.

## 6) Etkileşimli demo fikri

**"Ayna testi" paneli** (Aktif Öğrenme ekranında, mevcut `.blok` ve `.olcu` bileşenleriyle):
- Seçilen karenin solda orijinal tahmini, sağda çevrilmiş tahmini (geri aynalanmış haliyle) aynı resmin üstüne çizilir. Eşleşen kutular yeşil olur. Eşleşmeyen ya da IoU < 0,5 kutular turuncu olur ve kutunun yanına `m_k` değeri yazılır.
- Bir kaydırıcıyla β (1,0–2,0) değiştirilir ve listedeki kare sırasının nasıl değiştiği canlı görülür. Puan birleştirme sunucuda olduğu için yeniden çıkarım gerekmez.
- "Ortalama mı, en kötü kutu mu?" anahtarı: makaledeki min/ortalama ablasyonunu öğrencinin kendi verisinde görmesini sağlar.
- Bu panel yalnızca okur: etiket yazmaz, model çalıştırmaz. İki geçişin sonuçları zaten işçinin `tahmin/kareler/*.json` çıktısından gelir. Çevrilmiş kutuların da orada saklanması gerekir.

## 7) 100 etiket senaryosuna uygunluk ve riskler

**Uygun yanları**
- **İlk turda çalışır.** 100 etiketle eğitilen ilk modelde önceki tur modeli yoktur. Bu yüzden `ogretmen_ogrenci`, `kutu_kararliligi` ve `oynaklik` boş kalır; elde yalnız güven tabanlı `belirsizlik`/`entropi` ve `titreme` vardır. CALD, eksik kalan "ikinci görüş"ü tek modelle verir. Tam bu boşluğu doldurur.
- Makalede kazanç en çok **ilk turlarda** görülüyor. Bizim senaryomuz da ilk tur.
- Konum tutarlılığını (IoU) içerdiği için, küçük nesnelerde kutu kenarını tutturamayan kareleri öne çıkarabilir. Bu da mAP50-95'e iyi gelir.

**Riskler ve belirsizlikler**
- **YOLO'da doğrulanmadı.** Sonuçlar Faster R-CNN ve RetinaNet'e ait, YOLO'da aynı kazancın çıkacağına dair kanıt yok. Bizim veride ölçmeden "en iyisi" denemez.
- **Ölçek farkı.** Makale 500 etiketle başlıyor ve tur başına 500 ekliyor, biz 100 + 100 kullanıyoruz. 100 etiketli model çok zayıf olabilir. O durumda neredeyse her kare tutarsız çıkar ve puan ayırt edici olmaz (soğuk başlangıç sorunu).
- **β = 1,3 bizim için ayarlanmadı.** Makale bunu kendi m_k tanımı (JS'li sınıf terimi) için buldu. Bizim sadeleştirilmiş m_k'mız (YOLO'da tam sınıf vektörü yok) farklı dağılır, β yeniden ayarlanmalıdır. Yanlış β ile CALD rastgeleden kötü olabilir (makalenin kendi ablasyonu).
- **Eğitimde çevirme.** Model `fliplr` ile eğitildiği için yatay çevirme tutarsızlığı zayıf sinyal verebilir. Bu ancak deneyle anlaşılır.
- **Parçalı tahmin.** Bütün kare çevrilince parça sınırları nesnelere göre farklı yere düşebilir. Bu durumda tutarsızlığın bir kısmı modelden değil, parça birleştirmeden (`parca_birlestir`) gelir. Ölçü yanlışlıkla "birleştirme kararsız" anlamına kayabilir. Parça ızgarası simetrik değilse bu etki daha belirgin olur.
- **Süre.** Tahmin aşaması yaklaşık iki katına çıkar. 6 GB kartta bellek sorun değil, süre sorun.
- **Mevcut sinyallerle örtüşme.** Videoda `titreme` zaten benzer bir "doğal artırma" sinyali veriyor. CALD'ın üstüne ne kattığı belirsiz; ancak A/B deneyiyle anlaşılır.

**Öneri:** Önce ağırlığı 0 olan, yalnız ölçülen bir alan olarak ekle (`art`). İlk turda, öbür bileşenler boşken mevcut sıralamaya karşı küçük bir A/B yap: 100 kare seç, etiketle, mAP farkına bak. Kazanç görülürse ağırlığı aç. Görülmezse alanı kapat. Makale kazancı garanti etmiyor; bizim için kesin değil, **belirsiz**.
