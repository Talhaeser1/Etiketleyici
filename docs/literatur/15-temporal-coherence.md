# 15 — Temporal Coherence for Active Learning in Videos (Zolfaghari Bengar vd., 2019)

> Durum: Makale arXiv'den (özet sayfası + HTML tam metin) **açılıp okundu**. Aşağıdaki sayılar makaleden alındı;
> "bizim kod" kısımları depodaki dosyalardan okundu. Tahmin olan yerler "tahmin" diye işaretlendi.

## 1) Künye ve doğrulanmış bağlantı

- **Başlık:** Temporal Coherence for Active Learning in Videos
- **Yazarlar:** Javad Zolfaghari Bengar, Abel Gonzalez-Garcia, Gabriel Villalonga, Bogdan Raducanu,
  Hamed H. Aghdam, Mikhail Mozerov, Antonio M. Lopez, Joost van de Weijer
- **Yayın:** ICCV 2019 Workshops — CVRSUAD (Road Scene Understanding and Autonomous Driving)
- **arXiv:** 1908.11757 (30 Ağustos 2019), DOI 10.48550/arXiv.1908.11757
- **Bağlantılar (açıldı):** https://arxiv.org/abs/1908.11757 · PDF: https://arxiv.org/pdf/1908.11757 ·
  HTML: https://arxiv.org/html/1908.11757v1
- **Veri seti katkısı:** SYNTHIA-AL (sentetik yol sahnesi videoları, 25 fps, 10–30 sn).

## 2) Yöntem adım adım

1. **Dedektör her kareyi ayrı ayrı tarar** (makalede Faster R-CNN, COCO ön-eğitimli). Başlangıç: verinin %2'si
   rastgele etiketli; her turda yine %2 seçilir, model bir önceki turdan ince ayarlanır.
2. **Her tespit bir düğümdür** (graf düğümü). Skor eşiği 0,5.
3. **İleri ve geri izleme:** Her kutu komşu karelere taşınır. İki yol denenmiş:
   - **Optik akış (PWC-Net):** Ardışık kare çiftleri için yoğun akış **bir kez** hesaplanır; kutu, merkezindeki
     akış vektörü kadar kaydırılır. Her turda yeniden hesaplanmaz → ucuz.
   - **SiamFC izleyici:** Daha pahalı, her turda yeniden çalışmalı. Sonuç olarak optik akıştan iyi değil.
   - Pratikte **±3 kare** kullanılmış.
4. **Bağlantı (kenar):** i ve j karelerindeki aynı sınıftan iki tespit, birinin taşınmış kutusu ile diğeri
   arasındaki IoU eşiği (θ) geçerse — iki yönden herhangi birinde — bağlanır.
5. **Adaylar (kaçırılmış nesne şüphesi):** Komşudan taşınan ama bu karede hiçbir tespitle eşleşmeyen kutular
   kümelenir ve "aday" düğüm olur. Yani "burada bir şey olmalıydı ama model görmedi" yeri.
6. **Enerji fonksiyonu**, dört etiketle: TP, FP, TN, FN.
   - Tespit düğümü: TP=0, FP=1, TN/FN=∞ (tespit varsayılan olarak doğru sayılır).
   - Aday düğümü: TN=0, FN=1, TP/FP=∞ (aday asla pozitif olamaz).
   - İkili (pairwise) terim: Bağlı iki düğüm "aynı nesne gerçekten var mı?" sorusunda anlaşıyorsa maliyet 0
     (TP–TP, FP–FP, TN–TN, FN–FN, TP–FN, FP–TN), anlaşmıyorsa 1.
7. **Çözüm:** Graph-cut (max-flow), ikili etiketlemeye indirgenip **PyMaxflow** ile çözülür → global optimum.
   Böylece "komşuların çoğu nesneyi görüyorsa tek kaçırılan kare FN'dir", "tek karede beliren ve hiçbir
   komşuyla bağlanmayan kutu FP'dir" kararı **tüm zincir üzerinde birlikte** verilir.
8. **Kare puanı:** Karedeki tahmini hata sayısı. FP-sayısı, FN-sayısı ve toplam benzer çıkmış; son puan
   olarak **tahmini FP sayısı** kullanılmış. En yüksek puanlı kareler etiketlenir (video başına örnekleme).
9. **Sonuç (makaleden):**

| Yöntem | SYNTHIA-AL (verinin %12'si) | ImageNet-VID (%10) |
|---|---|---|
| Random+R (komşu atlamalı rastgele) | 0,578 | 0,821 |
| Entropy | 0,597 | 0,821 |
| Least Confidence | 0,595 | 0,818 |
| **TC (optik akış)** | **0,599** | **0,830** |
| Tam veri | 0,628 | 0,839 |

Dürüst okuma: SYNTHIA-AL'de entropiye fark çok küçük (0,599 / 0,597) ve standart sapma verilmemiş;
ImageNet-VID'de fark daha belirgin. Makalenin kendisi yöntemin baz yöntemlerden "hesapça daha ağır" olduğunu söyler.

## 3) Bizim koda nasıl girer

### Mevcut durum (okundu)

- `backend/servisler/aktif_ogrenme/oncelik.py` → `@bilesen("titreme", ..., 0.09)` ve `_titreme(k, b)`:
  sadece ozet.json'daki hazır `"t"` değerini okur. `kaynak=` alanı **zaten bu makaleyi gösteriyor**, fakat
  hesap makaledeki yöntem değil.
- `"t"` hesabı: `backend/utils/ortak.py::titreme_skorlari(sira, varlik, hedefler)` (çağıran:
  `backend/isciler/egitim.py` ~538–551). Yalnız **±1 komşu**, ve komşu yalnız **insan etiketli** karelerden
  geliyorsa (`etiketli_havuz`). Kural: var-yok-var (kaçırma) + yok-var-yok (yanlış alarm), düz IoU.
- `backend/servisler/video/kare_secim.py::celiski_puanlari(kareler, tespitler, komsu=2, iou_esik=0.5, guven_esik=0.25)`:
  ±komsu (varsayılan 2) karedeki tespitlerle düz IoU eşleşmesi, puan = eşleşmeyen / toplam. Docstring açıkça
  "tracker veya iz kimliği oluşturmaz" diyor. Çağıran: `backend/isciler/kare_secim.py` (`yontem == "celisen"`, ~260).

### Makaleyle somut farklar

| Konu | Bizde | Makalede |
|---|---|---|
| Hareket telafisi | **Yok**: kutular yerinde karşılaştırılıyor | Optik akışla kutu komşu kareye taşınıyor |
| Komşu sayısı | titreme ±1, çelişki ±2 (yalnız uç kareler, aradakiler yok) | ±3, her kare |
| Karar türü | Yerel sayım (her kare tek başına) | Grafta **ortak** karar (graph-cut, global optimum) |
| FP / FN ayrımı | titreme ayırıyor ama tek sayıya topluyor; çelişki ayırmıyor | Ayrı tahmin; sonunda FP sayısı |
| Kaçırılan nesne | Komşuda var-burada yok sayılır | "Aday" düğüm olarak kümelenir, zincirde oylanır |
| Puan ölçeği | Oran (0–1) | Mutlak hata sayısı |

**Drone için en kritik fark hareket telafisidir.** Drone kamerası sürekli kayar; 4K'da küçük bir insan kutusu
(ör. 30×30 px) iki kare arasında 15–20 px kayınca IoU 0,5'in altına düşer. Bizim düz IoU bunu "nesne kayboldu"
sayar → titreme/çelişki puanı kamera hızlandıkça yapay olarak şişer (tahmin, ölçülmedi). Makalenin taşıma
adımı tam bunu düzeltir.

### Önerilen giriş yolu (kod değiştirilmedi, yalnız öneri)

1. **Ayrı bileşen değil, mevcut ölçünün yerine geçen sürüm.** Yeni `@bilesen` eklemek, aynı sinyali iki kez
   saydırır (titreme + tc). Doğrusu: `ortak.py::titreme_skorlari` ve `kare_secim.py::celiski_puanlari`
   içinde ortak bir "zamansal tutarlılık" çekirdeği; isteğe bağlı bayrakla (`yontem="tc"`), eski hesap
   varsayılan kalır (geriye uyum). `@bilesen("titreme")` aynı adla kalır, yalnız `"t"`nin içeriği iyileşir.
   CLAUDE.md "duplicate yok" kuralına da uyar.
2. **Hareket telafisi (ucuz yol):** Drone sahnesinde kayma çoğunlukla kameradan gelir → kare çifti başına
   **global homografi** (OpenCV ORB + RANSAC, ~960 px'e küçültülmüş karede) ya da OpenCV **DIS optik akış**.
   PWC-Net gibi ek derin ağ gerekmez. Sonuç kare çifti başına küçük bir matris; video başına bir kez
   hesaplanıp önbelleğe yazılabilir (makaledeki "bir kez hesapla" fikri). Saf yardımcı olduğu için
   `backend/utils/` katmanına uygun (proje içi import yok).
3. **Graf + çözüm:** Düğüm = tespit (+ aday), kenar = taşınmış IoU ≥ θ, aynı sınıf. Çözüm için iki seçenek:
   - PyMaxflow ile makaledeki graph-cut (yeni bağımlılık).
   - Bağımlılıksız yaklaşık: bağlı bileşen (connected components) + çoğunluk oyu. Kenar maliyetleri 0/1
     olduğundan çoğu zincirde aynı kararı verir (tahmin; doğrulanmalı).
4. **Kare seçimi (`isciler/kare_secim.py`):** `celisen` yöntemi bu puanı kullanır; mevcut
   `yakinlik_uygula` (komşu kare atlama, makaledeki Random+R fikrinin benzeri) aynen kalır.
5. **İnsan etiketi kısıtı:** Bugün titreme yalnız insan etiketli komşu varsa çalışıyor; 100 etiketli
   karede çoğu aday karenin komşusu etiketsiz → `t = 0` (bileşen sessizce susar). Makale komşularda
   **model tahminini** kullanır. Komşuya YOLO tahmini koymak, titremeyi neredeyse tüm karelerde açar.
   (Bu davranış değişikliği; önce ölçülmeli.)

## 4) Hesap maliyeti (RTX 3050 6 GB)

- **YOLO tahmini:** Zaten yapılıyor (kare seçim işçisi her adaya tahmin çalıştırıyor). ±3 komşu için ek kare
  gerekir; eğer komşular zaten taranıyorsa ek GPU maliyeti **sıfır**, taranmıyorsa aday başına ~6 ek tahmin.
- **Hareket telafisi:** CPU'da 960×540'a küçültülmüş karede ORB+homografi ya da DIS akış, çift başına
  kabaca 5–20 ms (tahmin, ölçülmedi). 10 dk 30 fps video ≈ 18 000 çift → birkaç dakika; bir kez yapılıp
  önbelleğe alınırsa sonraki turlarda bedava. 4K tam çözünürlükte akış **yapılmamalı** (bellek/zaman).
- **GPU belleği:** Ek yük yok (homografi/DIS CPU'da). PWC-Net seçilirse ~1–2 GB ek VRAM ve ayrı model gerekir
  — 6 GB'ta YOLO eğitimiyle aynı anda çalıştırmak riskli; önerilmez.
- **Graf çözümü:** Düğüm sayısı ≈ kare × kutu (binlerce–on binlerce); max-flow bu boyutta saniyenin altında.

## 5) MYO öğrencisine bir paragraf

Videoda bir araba 1., 2., 4. ve 5. karelerde görünüyor ama 3. karede görünmüyorsa, büyük ihtimalle araba
orada duruyordur ve model onu **kaçırmıştır**. Tersine, bir kutu yalnız tek bir karede çıkıp hemen
kayboluyorsa, büyük ihtimalle **yanlış alarmdır**. Bu makale, bu sağduyuyu düzenli bir hesaba çevirir:
her kutuyu, kamera hareketini hesaba katarak komşu karelere "taşır", birbirine uyan kutuları iplikle bağlar
ve tüm ipliğe bakarak hangi kutunun hatalı olduğuna karar verir. En çok hata tahmin edilen kareleri insana
etiketletir; çünkü modeli en çok yanılan yerlerden öğretmek en hızlı ilerlemeyi sağlar. Güzel yanı, bunun
için ek etiket ya da ikinci model gerekmez: videonun kendisi "ikinci görüş" olur.

## 6) Etkileşimli demo fikri

"İp ve boncuk" görünümü: Yatay eksen kare numarası, her satır bir izlenen nesne. Her karede kutu varsa dolu
boncuk, yoksa boş halka. Kullanıcı bir **kamera hızı** kaydırıcısını oynatır:
- "Düz IoU" modunda kamera hızlandıkça iplik kopar, sahte boşluklar (kırmızı) çoğalır, çelişki puanı yükselir.
- "Hareket telafili" modda iplik bütün kalır; yalnız gerçek boşluklar (FN, turuncu) ve tek başına boncuklar
  (FP, mor) işaretlenir.
Altta iki çubuk: her modun seçeceği ilk 10 kare. Öğrenci, hareket telafisi olmadan seçimin "hızlı kamera
anlarına" kaydığını gözüyle görür. Tasarım sistemiyle (`.blok`, `.olcu`, `.ray`) Aktif Öğrenme ekranına küçük
bir açıklama kartı olarak eklenebilir; veri olarak mevcut `ozet.json` / kare seçim çıktısı yeterli.

## 7) 100 etiket senaryosuna uygunluk ve riskler

**Uygun yanları**
- Ek etiket ve ek model gerektirmez; drone videosunda komşu kareler bol → sinyal bol.
- Kaçırılan küçük insanları (FN) yakalamaya uygun; drone verisinin asıl zorluğu da bu.
- Bizde zaten iskelet var (titreme, çelişki, `yakinlik_uygula`); eksik olan hareket telafisi ve ortak karar.

**Riskler**
- **Zayıf model tuzağı:** 100 etiketle model çok şey kaçırır; tüm komşularda aynı nesneyi tutarlı biçimde
  kaçırırsa zincir "orada nesne yok" der → hata **görünmez**. Zamansal tutarlılık, tutarlı hatayı yakalayamaz.
  Bu yüzden tek başına değil, belirsizlik (`belirsizlik`) ve çeşitlilikle (`akilli_sec`) birlikte kullanılmalı.
- **Kanıt gücü sınırlı:** Makalede entropiye fark SYNTHIA-AL'de 0,002 mAP; ölçekleri (verinin %10–12'si,
  binlerce kare) bizim 100+100 senaryomuzdan çok büyük. 100 karede kazancın görünür olacağı **belirsiz**.
- **Alan farkı:** Makale yol sahnesi, araç önden kamera; drone'da tepeden bakış, güçlü kamera kayması ve
  4K küçük nesne var. θ eşiği ve ±3 komşu bizim veride yeniden ayarlanmalı.
- **Örtme/çıkış:** Nesne kareden çıkınca ya da ağaç altına girince gerçek "yok" olur; yöntem bunu FN
  sanabilir. Kenar kareleri için kırpma payı gerekir.
- **Yakın kare tekrarı:** En hatalı kareler genelde ardışık gelir; `yakinlik_uygula` açık kalmalı,
  yoksa 100 kare aynı 3 saniyeye yığılır.
- **Önerilen doğrulama:** Aynı başlangıç 100 kare ve aynı seed ile dört kol (rastgele+R, belirsizlik,
  mevcut çelişki, hareket telafili TC) → 100 kare seç, eğit, sabit test setinde mAP50 ve insan sınıfı
  recall'u karşılaştır; en az 3 tekrar ve sapma raporla.
