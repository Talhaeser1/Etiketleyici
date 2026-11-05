# 01 — Core-Set (Sener & Savarese, ICLR 2018)

> Kaynak okundu: arXiv 1708.00489v4 tam metni (PDF, 13 sayfa, ekler dahil).
> Karşılaştırma için Hacohen, Dekel, Weinshall (ICML 2022, arXiv 2202.02794v4) tam metninde ilgili bölümler okundu.
> Kod okuması: `backend/servisler/video/kare_secim.py`, `backend/isciler/kare_secim.py` (satır 150–265),
> `backend/servisler/video/kare_vektor.py` (başlıklar), `backend/servisler/aktif_ogrenme/oncelik.py` (bileşen listesi).

---

## 1) Künye

| Alan | Bilgi |
|---|---|
| Başlık | Active Learning for Convolutional Neural Networks: A Core-Set Approach |
| Yazarlar | Ozan Sener (çalışma Stanford'dayken; makalede Intel Labs), Silvio Savarese (Stanford) |
| Yayın | ICLR 2018 (konferans makalesi) |
| arXiv | 1708.00489 (v1: 1 Ağu 2017, v4: 1 Haz 2018) |
| Görev | Görüntü **sınıflandırma** (CIFAR-10, CIFAR-100, SVHN). Nesne tespiti denenmemiş. |
| Ağ | VGG-16, her turda sıfırdan eğitim; zayıf denetimli kısımda Ladder Networks |
| Ana iddia | Toplu (batch) seçimde belirsizlik tabanlı yöntemler CNN'lerde iyi çalışmıyor; çünkü aynı toplu seçimde birbirine benzeyen örnekler seçiliyor. Bunun yerine "veriyi en iyi örten küçük alt küme" seçilmeli. |

## 2) Yöntem adım adım

1. **Başlangıç:** Elimizde rastgele seçilmiş, etiketli küçük bir küme var (makalede `s0`). Geri kalan her şey etiketsiz havuz. Bütçe `b` kadar yeni örnek etiketletebiliriz.
2. **Fikir (teori):** Etiketli kümeyle eğitilen modelin tüm verideki hatası, "etiketli noktalar etrafına çizilen `δ` yarıçaplı topların bütün veriyi örtüp örtmediğine" bağlı. Teorem 1: hata farkı ≈ `δ`'ya orantılı + `n` büyüdükçe sıfıra giden bir terim. Yani **etiket sayısı değil, örtme yarıçapı `δ` önemli**: yeni etiket `δ`'yı küçültmüyorsa işe yaramaz.
   (Teori; L2 kaybı, sıfır eğitim hatası ve Lipschitz varsayımlarıyla kurulmuş; deneylerde cross-entropy kullanılmış, yazarlar bu boşluğu açıkça belirtiyor.)
3. **Problem:** `δ`'yı küçültmek = **k-Merkez problemi** (min-max tesis yerleşimi): "Her noktanın en yakın merkeze uzaklığının en büyüğü en küçük olsun." NP-zor.
4. **Açgözlü çözüm (Algoritma 1, k-Center-Greedy):**
   - `s = s0` (**etiketli kümeyle başla**)
   - Tekrarla: etiketsizler içinden, `s`'teki en yakın noktaya uzaklığı **en büyük** olanı seç, `s`'e ekle.
   - `b` tane eklenince dur, `s \ s0`'ı döndür.
   - Garanti: sonuç en iyinin en fazla 2 katı (2-OPT).
5. **Sağlam (robust) iyileştirme (Algoritma 2):** Açgözlü sonucu başlangıç alıp bir karışık tamsayı programıyla (MIP, Gurobi) `δ` üzerinde ikili arama yapılır. En fazla `Ξ` aykırı noktanın örtülmemesine izin verilir (makalede `Ξ = 1e-4 × n`). Amaç: k-merkezin aykırı noktaları seçme zaafını azaltmak.
6. **Uzaklık:** Son tam bağlantılı (FC) katman aktivasyonları arasında **L2 uzaklığı** — yani o turda eğitilen **görev modelinin** öz nitelikleri.
7. **Döngü:** Seç → etiketlet → modeli sıfırdan eğit → yeni öz niteliklerle tekrar seç.

Makaledeki bulgular (şekillerden):
- Tüm deneylerde rastgele seçimi ve belirsizlik yöntemlerini geçiyor; zayıf denetimli modelde fark büyük.
- CIFAR-100'de (100 sınıf) avantaj daha az; yazarlar bunu sınırın sınıf sayısıyla büyümesine bağlıyor.
- k-Median (küme merkezi seçmek) zayıf kalıyor: küme merkezleri zaten rastgele başlangıç kümesiyle örtülmüş bölgeler, kuyrukları (nadir durumları) kaçırıyor.
- Açgözlü 2-OPT, MIP'e göre "küçük ama önemli" bir doğruluk kaybı veriyor (CIFAR-100, Şekil 6: ör. 0,64'e karşı 0,63).
- Ölçek: deneyler veri setinin %10'undan %100'üne kadar oranlarda; Şekil 5'te 1000 başlangıç + 1000 seçim; Tablo 1'de `|s0| = 10k`, `b = 5k`. Yani makalenin "az etiket" dediği bile **binlerce** örnek.

## 3) Bizim koda nasıl girer / mevcut kodla fark

### Mevcut durum

- `k_merkez_sec` (`backend/servisler/video/kare_secim.py:86`) yalnız **"çeşitli" yöntemi + kümeleme = "kmerkez"** seçilince çağrılıyor (`backend/isciler/kare_secim.py:224`).
- Vektörler: `kare_vektor.py` → DINOv2-small (CLS) veya CLIP ViT-B/32, **224×224'e küçültülmüş tam kare**.
- Aday havuzu (`uygun`): **o videonun okunan kareleri**, test karelerinin ±`test_pay` çevresi ve **zaten etiketli kareler (`mevcut`) çıkarılmış** hâli (`yakinlik_uygula(..., pay=0, ...)`, satır 213).
- `oncelik.py`'de `goruntu_cesitliligi` bileşeni Core-Set'e atıf veriyor ama **pasif** (`aktif=False`, ağırlık 0, faz 5); veri seti kuyruğu bugün Core-Set kullanmıyor.

### Makaleye sadakat tablosu

| Konu | Makale | Bizim kod | Sonuç |
|---|---|---|---|
| Başlangıç merkezleri | Etiketli küme `s0` | **Rastgele tek kare** (`rng.integers`) | **Sadık değil.** Etiketli kareler sadece adaylıktan çıkarılıyor, merkez olarak kullanılmıyor. Zaten etiketli bölgelerin yanından tekrar kare seçilebilir; ilk seçim de rastgele bir kare. |
| Havuz | Tüm etiketsiz veri | Tek videonun kareleri | Veri setindeki (başka videolardan gelen) 100 etiketli kare hiç hesaba girmiyor. |
| Seçim kuralı | Max-min uzaklık, açgözlü | Max-min (kare uzaklık), açgözlü | **Sadık.** Kare uzaklık sıralamayı değiştirmez. Eşitlikte kare numarası ile kararlı. |
| Uzaklık uzayı | Görev modelinin son FC katmanı, her tur yeniden | Genel amaçlı DINOv2/CLIP, 224 px | Fark. Artısı: hiç etiket/model olmadan çalışır. Eksisi: 4K drone karesinde küçük insan/taşıt 224 px'te kaybolur; vektör daha çok "sahne"yi (yol, tarla, ışık) ölçer, nesneyi değil. |
| Aykırı nokta koruması | MIP + `Ξ` aykırı izni | Yok | Siyah/geçiş/aşırı bulanık kareler "en uzak" olduğu için **öncelikle seçilebilir**. "Çeşitli" yolunda bulanık eleme de uygulanmıyor. |
| Bütçe doldurma | Tam `b` | `k_merkez_sec` tam `butce` döndürür; sonra `yakinlik_uygula(pay=...)` ±`pay` içindekileri atar, **yerine yenisi gelmez** | Sonuç bütçeden kısa kalabilir (dokümanda yazılı ama k-merkezde gereksiz kayıp). |
| Bellek | n×n uzaklık matrisi (Tablo 1: 104 s) | Matris yok, her adımda tek satır güncelleme | Bizim kod daha hafif — iyi. |

### Önerilen küçük değişiklikler (kod yazılmadı, yalnız tarif)

1. `k_merkez_sec`'e geriye uyumlu bir parametre: `merkezler=None` (etiketli karelerin vektörleri). Verilirse `uzak` başlangıçta "her adayın en yakın etiketli kareye uzaklığı" olur ve rastgele ilk kare **atlanır**. Verilmezse bugünkü davranış aynen kalır.
2. İşçide (`isciler/kare_secim.py`) `mevcut` karelerin vektörleri zaten aynı videodan çıkarılıyor (`vektorler` listesi tüm kareleri içeriyor); bunları `merkezler` olarak geçmek ek maliyet getirmez. Başka videolardan gelen etiketli kareler için aynı vektör modeliyle vektör çıkarmak gerekir.
3. `sira` için `butce` yerine daha uzun bir açgözlü sıra (ör. 2–3× bütçe) üretmek; böylece yakınlık elemesinden sonra bütçe dolar (diğer yöntemler zaten "sıra + kalanlar" ile dolduruyor).
4. Aykırılara karşı basit koruma: k-merkezden önce `bulanik_ele` uygulamak veya en uzak `Ξ` kadar noktayı aday dışı bırakmak (MIP gerekmez).

### Veri seti etiketleme kuyruğunda kullanılabilir mi?

**Evet, ama iki şartla.**
- Havuz = veri setindeki etiketsiz görüntüler, `merkezler` = etiketli görüntüler (yukarıdaki 1. madde şart). Aksi hâlde rastgele başlangıç anlamsız olur.
- Kuyruk tek tek puan sıralıyor; Core-Set ise **toplu** seçimdir. `goruntu_cesitliligi` puanını "etiketliye en yakın uzaklık" olarak koyup sadece sıralamak, yan yana benzer kareleri yine üst üste dizer (makalenin eleştirdiği sorun). Doğru kullanım: kuyruğun ilk `b` elemanını açgözlü k-merkez ile seçmek, puanı ise yalnız "neden önerildi" açıklaması olarak göstermek ("Etiketli karelerin hiçbirine benzemiyor").
- Vektörler veri seti görüntüleri için önbelleğe alınmalı (`VektorOnbellek` video için var; veri seti için yok).

## 4) Maliyet

Örnek: 10 dakikalık 30 fps video ≈ 18.000 kare (varsayım), DINOv2-small vektörü 384 boyut.
- Vektör belleği: 18.000 × 384 × 4 bayt ≈ **28 MB** (float64'e çevrilince ≈ 55 MB). 6 GB GPU için sorun değil; işlem CPU'da.
- Açgözlü seçim: her adımda tüm adaylara bir uzaklık → 100 seçim × 18.000 × 384 ≈ 0,7 milyar çarpma-toplama; numpy ile **saniyeler mertebesi** (ölçülmedi, tahmin).
- Asıl maliyet: her kare için 4K okuma + 224'e küçültme + vektör çıkarma. Bu kısım GPU'da yapılır ve süresi ölçülmeli; vektör önbelleği sayesinde ikinci çalıştırmada tekrar edilmez.
- Makaledeki MIP (Gurobi, ticari) bizim için gereksiz: 2-OPT'ye göre kazanç küçük (Şekil 6), bağımlılık maliyeti büyük.
- `merkezler` eklemek: 100 etiketli kare × 18.000 aday uzaklığı — ihmal edilebilir.

## 5) MYO paragrafı (sade anlatım)

Bir haritaya çadır kurduğunu düşün: her çadırın çevresi bir daire, amaç bütün araziyi bu dairelerle örtmek. Elinde zaten 100 çadır (etiketli kare) var. Yeni 100 çadırı nereye kurarsın? En mantıklısı, mevcut çadırlardan **en uzakta kalan** yere kurmak; sonra yine en uzakta kalan yere… Core-Set tam olarak budur: model, daha önce benzerini hiç görmediği kareleri öğrenmeye ihtiyaç duyar. Bizim programda "uzaklık", iki karenin bir görüntü modeline (DINOv2) ne kadar farklı göründüğüdür. Dikkat: en uzak nokta bazen gerçekten yeni bir sahne değil, sadece bozuk/siyah bir karedir. Bu yüzden önce bozuk kareleri ayıklamak gerekir.

## 6) Etkileşimli demo fikri (nokta bulutunda en uzak noktayı seçmek)

Tek sayfalık, `tasarim.css` bileşenleriyle (`.blok`, `.olcu`) yapılabilecek bir eğitim demosu:

- 2 boyutlu tuval: 300–500 gri nokta (etiketsiz), birkaç **mavi** nokta (etiketli, `s0`). Noktalar 3–4 "küme" hâlinde (ör. yol, tarla, otopark sahneleri) + birkaç uzak tekil nokta (bozuk kareler).
- **"Sonraki"** düğmesi: en yakın maviye uzaklığı en büyük gri noktayı yeşile boyar, ona bir çizgi çeker, yanında uzaklığı yazar.
- Her noktanın etrafında yarıçap = güncel örtme yarıçapı `δ` olan soluk daireler; `.olcu` kutusunda `δ`'nın her adımda nasıl düştüğü (küçük çizgi grafik).
- Anahtarlar:
  - "Etiketlileri başlangıç say" açık/kapalı → kapalıyken bugünkü kodun davranışı (rastgele ilk nokta), açıkken makaledeki davranış. İkisinin seçtiği noktalar yan yana.
  - "Aykırı noktalar" açık/kapalı → açıkken ilk seçimlerin hep bozuk karelere gittiğini gösterir.
  - Yöntem: **Core-Set / Rastgele / Tipik (TypiClust benzeri)** — tipik modda her kümenin en yoğun yerindeki nokta seçilir; düşük bütçede farkı gözle göstermek için.
- Hiçbir etiket/görüntü dosyasına dokunmaz; tamamen yapay veri.

## 7) 100 etiket uygunluğu ve riskler

**Bizim senaryo:** 100 etiketli kare + 100 yeni kare, 2 sınıf (insan/taşıt), nesne tespiti, tek tek videolar.

Uygun olan yönler:
- Video kareleri birbirine çok benzer (ardışık kareler neredeyse aynı). Core-Set'in en güçlü olduğu yer burası: aynı sahneden 10 kare yerine farklı sahnelerden kare seçer. Belirsizlik tabanlı seçim ise aynı "zor" sahneden üst üste kare seçerdi (makalenin ana eleştirisi).
- Genel amaçlı vektör (DINOv2) kullanmak, 100 etiketle eğitilmiş zayıf bir YOLO'nun öz niteliklerinden muhtemelen daha güvenilir. Makale de "öz nitelik uzayı iyiyse yöntem daha iyi çalışır" diyor.

Riskler:
- **Düşük bütçe zaafı (TypiClust bulgusu):** Hacohen vd. (ICML 2022), etiketli küme küçükken (sınıf başına ortalama 1–10 örnek, sınıflandırma) **Core-Set dahil diğer aktif öğrenme yöntemlerinin rastgele seçimle aynı ya da daha kötü** olduğunu raporluyor; düşük bütçede **tipik** (yoğun bölgedeki, temsil edici) örnekler, yüksek bütçede ise **tipik olmayan** (Core-Set'in sevdiği uzak) örnekler daha faydalı — iki rejim için zıt stratejiler. Core-Set "en uzak"ı aradığı için düşük bütçede nadir/aykırı örneklere bütçe harcar.
- **Biz hangi rejimdeyiz? Belirsiz.** 2 sınıfta 100 etiketli kare, "sınıf başına 1–10" sınırının üstünde görünüyor; ama tespitte bir karede çok nesne var ve sahne çeşitliliği (gece/gündüz, irtifa, arazi) sınıftan daha belirleyici. Kesin cevap için kendi verimizde ölçmek gerekir: aynı 100 başlangıç karesiyle "rastgele / k-merkez / küme merkezi" seçimlerini eğitip mAP karşılaştırmak.
- **Aykırılar:** Robust MIP yok → bozuk/geçiş kareleri seçilebilir. 100'lük bütçede birkaç boşa giden kare bile oransal olarak pahalı.
- **Küçük nesne:** 224 px vektör, 4K karedeki küçük insanı "görmez"; iki kare sahne olarak aynı ama biri kalabalık olabilir. Core-Set bu farkı yakalayamaz.
- **Teori-pratik boşluğu:** Teorem sınıflandırma + L2 kaybı + sıfır eğitim hatası varsayımına dayanıyor; tespit için kanıt yok. Makalede tespit deneyi de yok.
- **Etiketlileri yok sayma:** Mevcut kod `s0`'ı merkez almadığı için, makalenin ana fikri (yalnız örtülmemiş bölgeyi doldur) şu an tam uygulanmıyor.

Pratik öneri (sıra önemli): (1) `merkezler` desteği ile makaleye sadık hâle getir; (2) önce bulanık/tekrar ayıklaması, sonra k-merkez; (3) düşük bütçe için mevcut `kume_sec(temsilci="merkez")` bir TypiClust yaklaşığı olarak alternatif kalsın (fark: TypiClust yoğunluğu k-en-yakın-komşu ortalamasıyla ölçer ve etiketlilerin olduğu kümeleri atlar; bizim kod merkeze uzaklık kullanıyor ve etiketlileri bilmiyor); (4) hangisinin daha iyi olduğunu kendi videolarımızda küçük bir deneyle karara bağla — "Core-Set kesin daha iyidir" denemez.
