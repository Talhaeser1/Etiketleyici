# Literatür listesi: 100 etiketten sonraki 100 kare

Elimizde 100 etiketli drone karesi var. Soru şu: sıradaki 100 kareyi seçerken modeli en çok hangileri geliştirir?
Bu sorunun bilimdeki adı **aktif öğrenme**: model, etiketlenmemiş kareler arasından "bunu bana etiketlersen en çok öğrenirim" dediği kareleri seçer.
Bütçe çok küçükken (birkaç yüz kare) buna **soğuk başlangıç** denir: model henüz zayıf olduğu için kendi güvenine dayanmak risklidir, bu yüzden "çeşitli ve tipik kareler seç" yaklaşımı öne çıkar.
Aşağıdaki her makalenin bağlantısı 2026-11-06 tarihinde açıldı; başlık, yazar ve yıl kontrol edildi.

## Kısa terimler

- **Belirsizlik (uncertainty)**: Modelin bir tahminden ne kadar emin olmadığı. Güven %50 civarındaysa belirsizlik yüksektir.
- **Çeşitlilik / temsil (diversity / representativeness)**: Seçilen karelerin birbirine benzememesi ve videonun tamamını iyi temsil etmesi.
- **Görüntü vektörü (embedding)**: Bir kareyi sayılardan oluşan kısa bir listeye çeviren özet; benzer kareler benzer vektör verir (kodda DINOv2 / CLIP).
- **Açıklanabilirlik (XAI)**: Modelin kararını insana açıklamaya yarayan yöntemler. "Örnek temelli" XAI, kararı "şu eğitim karelerine benzediği için" diye açıklar.
- **Kalibrasyon**: Modelin "%90 eminim" dediği kutuların gerçekten yaklaşık %90'ının doğru çıkmasını sağlama.

## Kullanıcının önceki deneyi (yalnızca okundu)

- `C:/Users/Talha Eser/Downloads/testt3/deney_100_100_800/OKU_BENI.txt`: 100 başlangıç + 100 rastgele + 800 kalan aday (seed 42). Rastgele 100, aktif öğrenmenin karşılaştırma tabanıdır.
- `C:/Users/Talha Eser/Downloads/testt3/XAI_ARASTIRMA_CIKTI/metrikler/METRIK_OZET.csv` ve `02_secimler.json`: her yöntem 50 kare seçti.
  | Yöntem | Ne seçti | mAP50-95 |
  |---|---|---|
  | ilk_model | (seçim yok) | 0,555 |
  | A | rastgele | 0,542 |
  | B | belirsizlik | **0,592** |
  | C | belirsizlik + zamansal takip | 0,553 |
  | D | zamansal + örtme (occlusion) XAI | 0,564 |
- `EK_METRIKLER.json` kendisi uyarıyor: tek seed, pilot çalışma; D-C farkı nedensellik kanıtı değildir. Yani "belirsizlik en iyisi" sonucu henüz kesin değil, birden çok seed ile tekrarlanmalı.

## Liste

Sütunlar: **100?** = 100 etiketlik senaryoya uygun mu. **Kodda?** = projede karşılığı var mı.

### A. Az bütçe / soğuk başlangıç, çeşitlilik ve temsil

**1. Core-Set**
- Başlık: Active Learning for Convolutional Neural Networks: A Core-Set Approach
- Yazarlar: Ozan Sener, Silvio Savarese
- Yıl / yer: ICLR 2018 (arXiv 2017)
- Bağlantı: https://arxiv.org/abs/1708.00489
- Fikir: Seçilen kareler, kalan bütün karelere "en uzak mesafe en küçük olacak" biçimde yayılsın (k-merkez seçimi).
- 100?: Kısmen. Çeşitlilik sağlar ama aykırı/tuhaf kareleri de seçer; TypiClust makalesi bunun çok düşük bütçede zayıf kaldığını gösterir.
- Kodda?: **Var.** `backend/servisler/video/kare_secim.py` → `k_merkez_sec` (açgözlü k-merkez). `oncelik.py` → `sinif_cesitliligi` ve pasif `goruntu_cesitliligi` bileşenleri kaynak olarak bunu gösterir.

**2. BADGE**
- Başlık: Deep Batch Active Learning by Diverse, Uncertain Gradient Lower Bounds
- Yazarlar: Jordan T. Ash, Chicheng Zhang, Akshay Krishnamurthy, John Langford, Alekh Agarwal
- Yıl / yer: ICLR 2020 (arXiv 2019)
- Bağlantı: https://arxiv.org/abs/1906.03671
- Fikir: Hem belirsiz hem birbirinden farklı kareleri, k-means++ başlangıç kuralıyla tek adımda seçer.
- 100?: Kısmen. Orta bütçede güçlü; model çok zayıfken belirsizlik kısmı yanıltabilir. Orijinali sınıflandırma için gradyan vektörü kullanır, YOLO'ya doğrudan uymaz.
- Kodda?: **Benzeri var.** `kare_secim.py` → `akilli_sec`: uzaklık × öncelik puanı ile k-means++ tarzı örnekleme. Fark: gradyan vektörü yerine DINOv2/CLIP vektörü (`kare_vektor.py`) ve `oncelik.py` puanı kullanılıyor.

**3. TypiClust**
- Başlık: Active Learning on a Budget: Opposite Strategies Suit High and Low Budgets
- Yazarlar: Guy Hacohen, Avihu Dekel, Daphna Weinshall
- Yıl / yer: ICML 2022 (PMLR 162)
- Bağlantı: https://arxiv.org/abs/2202.02794
- Fikir: Bütçe azken "en tipik" kareleri (yoğun bölgelerin ortasındakileri) seç; bütçe artınca belirsiz karelere geç.
- 100?: **Evet.** Tam bu senaryo için yazılmış; ucuz (kümeleme + yoğunluk), GPU yükü yalnızca vektör çıkarma.
- Kodda?: **Kısmen.** `kare_secim.py` → `kume_sec` k-means ile küme başına bir kare seçer; `temsilci="merkez"` seçeneği tipikliğe yakındır ama TypiClust'ın yoğunluk (k-en yakın komşu) ölçüsü yok.

**4. ProbCover**
- Başlık: Active Learning Through a Covering Lens
- Yazarlar: Ofer Yehuda, Avihu Dekel, Guy Hacohen, Daphna Weinshall
- Yıl / yer: NeurIPS 2022
- Bağlantı: https://arxiv.org/abs/2205.11320
- Fikir: Her kare çevresine sabit yarıçaplı bir top çizer; en çok "örtülmemiş" komşuyu kapsayan kareyi seçerek az bütçede kapsamayı en büyük yapar.
- 100?: **Evet.** Düşük bütçe için TypiClust'tan sonra gelen, ondan iyi raporlanan yöntem; yalnızca vektörler arası uzaklık ister, ucuz.
- Kodda?: **Yok.** Gerekli vektörler (`kare_vektor.py`) hazır.

**5. Basit düşük bütçe tabanı**
- Başlık: A Simple Baseline for Low-Budget Active Learning
- Yazarlar: Kossar Pourahmadi, Parsa Nooralinejad, Hamed Pirsiavash
- Yıl / yer: arXiv 2021 (hakemli yayın yeri sayfada yok)
- Bağlantı: https://arxiv.org/abs/2110.12033
- Fikir: Kendi kendine öğrenmiş (self-supervised) vektörler üzerinde k-means yapıp küme merkezine en yakın kareleri seçmek, düşük bütçede karmaşık yöntemleri yakalar.
- 100?: **Evet.** Neredeyse sıfır maliyet; karşılaştırma tabanı olarak çok uygun.
- Kodda?: **Var.** `kume_sec(..., temsilci="merkez")` + DINOv2 vektörü (`kare_vektor.py`) bu yöntemin aynısıdır.

**6. Soğuk başlangıç seçimi**
- Başlık: Making Your First Choice: To Address Cold Start Problem in Vision Active Learning
- Yazarlar: Liangyu Chen, Yutong Bai, Siyu Huang, Yongyi Lu, Bihan Wen, Alan L. Yuille, Zongwei Zhou
- Yıl / yer: arXiv 2022 (yayın yeri sayfada yok)
- Bağlantı: https://arxiv.org/abs/2210.02442
- Fikir: İlk kareleri seçerken hem sınıf dengesini koru hem de "zıtlıkla öğrenmede zor" (hard-to-contrast) kareleri seç.
- 100?: Evet, ama asıl katkısı ilk 100'ün seçimi; bizde ilk 100 zaten etiketli.
- Kodda?: **Kısmen.** Sınıf dengesi → `oncelik.py` `sinif_dengesi`; self-supervised vektör → `kare_vektor.py`. "Zor-zıtlık" ölçüsü yok.

### B. Nesne algılamada aktif öğrenme

**7. Learning Loss**
- Başlık: Learning Loss for Active Learning
- Yazarlar: Donggeun Yoo, In So Kweon
- Yıl / yer: CVPR 2019 (oral)
- Bağlantı: https://arxiv.org/abs/1905.03677
- Fikir: Modele küçük bir ek kafa takılır; bu kafa "bu karede kaybım ne kadar büyük olur" diye tahmin eder, büyük olanlar seçilir.
- 100?: Hayır. Ek kafa da 100 kareyle eğitilmek zorunda; YOLO eğitimine müdahale ister.
- Kodda?: **Yok.**

**8. MI-AOD**
- Başlık: Multiple Instance Active Learning for Object Detection
- Yazarlar: Tianning Yuan, Fang Wan, Mengying Fu, Jianzhuang Liu, Songcen Xu, Xiangyang Ji, Qixiang Ye
- Yıl / yer: CVPR 2021
- Bağlantı: https://arxiv.org/abs/2104.02324 (CVPR 2021 bilgisi yazarların kod sayfasından doğrulandı: https://github.com/yuantn/MI-AOD)
- Fikir: Kutu düzeyindeki belirsizliği "çoklu örnek öğrenme" ile kare düzeyine taşır; gürültülü tek kutular kareyi yanlışlıkla öne çıkarmaz.
- 100?: Kısmen. Fikir yararlı ama özel iki-sınıflandırıcılı mimari ister; YOLO'ya taşımak zor.
- Kodda?: **Yok** (kutu belirsizliğinin kareye toplanması `oncelik.py` `belirsizlik`/`entropi` içinde basit biçimde var).

**9. Olasılıksal modelleme ile algılama**
- Başlık: Active Learning for Deep Object Detection via Probabilistic Modeling
- Yazarlar: Jiwoong Choi, Ismail Elezi, Hyuk-Jae Lee, Clement Farabet, Jose M. Alvarez
- Yıl / yer: ICCV 2021
- Bağlantı: https://arxiv.org/abs/2103.16130
- Fikir: Tek modelle, tek geçişte hem sınıf hem kutu konumu için iki tür belirsizlik (veri kaynaklı ve model kaynaklı) tahmin eder.
- 100?: Kısmen. Tek geçiş olması 6 GB GPU için iyi; ama özel çıkış katmanı ister.
- Kodda?: **Atıf var.** `oncelik.py` → `kutu_kararliligi` bu makaleyi kaynak gösteriyor. Not: makale konum belirsizliğini karışım dağılımıyla ölçer; koddaki "önceki modele göre kutu kayması" ölçüsü bundan farklıdır, atıf okuyucu ajan tarafından gözden geçirilmeli.

**10. CALD**
- Başlık: Consistency-based Active Learning for Object Detection
- Yazarlar: Weiping Yu, Sijie Zhu, Taojiannan Yang, Chen Chen
- Yıl / yer: CVPR 2022 Workshop (arXiv 2021)
- Bağlantı: https://arxiv.org/abs/2103.10374
- Fikir: Kareyi çevirip (ör. yatay ayna) yeniden tahmin eder; orijinal ve çevrilmiş tahminler tutarsızsa kare bilgilidir.
- 100?: **Evet.** Ek eğitim yok, yalnızca ikinci bir çıkarım; YOLO ile kolay.
- Kodda?: **Kısmen.** Tutarlılık fikri iki model arasında var (`ogretmen_ogrenci`, `oynaklik`); artırılmış görüntüyle tutarlılık yok.

**11. Ölçeklenebilir algılama AL**
- Başlık: Scalable Active Learning for Object Detection
- Yazarlar: Elmar Haussmann, Michele Fenzi, Kashyap Chitta, Jan Ivanecky, Hanson Xu, Donna Roy, Akshita Mittel, Nicolas Koumchatzky, Clement Farabet, Jose M. Alvarez
- Yıl / yer: IEEE IV 2020
- Bağlantı: https://arxiv.org/abs/2004.04699
- Fikir: Endüstride (araç videosu) hangi belirsizlik toplama yolunun gerçekten işe yaradığını büyük ölçekte karşılaştırır.
- 100?: Kısmen. Büyük bütçe için; ama video karelerinde "kare puanını nasıl toplamalı" sorusuna pratik yanıt verir.
- Kodda?: **Kısmen.** İki modelli anlaşmazlık `ogretmen_ogrenci` (ucuz topluluk/ensemble).

**12. Box-Level Active Detection**
- Başlık: Box-Level Active Detection
- Yazarlar: Mengyao Lyu, Jundong Zhou, Hui Chen, Yijie Huang, Dongdong Yu, Yaqian Li, Yandong Guo, Yuchen Guo, Liuyu Xiang, Guiguang Ding
- Yıl / yer: CVPR 2023 (highlight)
- Bağlantı: https://arxiv.org/abs/2303.13089
- Fikir: Bütçeyi kare yerine kutu sayısıyla ölçer; kullanıcı yalnızca şüpheli kutuları düzeltir, gerisi model önerisinden gelir.
- 100?: Kısmen. Hedefimiz "100 kare", ama etiketleme süresini düşürmek için çok ilgili (kalabalık drone karelerinde onlarca kutu var).
- Kodda?: **Yok.**

**13. Etiket maliyetini akılcılaştırma**
- Başlık: Not All Labels Are Equal: Rationalizing The Labeling Costs for Training Object Detection
- Yazarlar: Ismail Elezi, Zhiding Yu, Anima Anandkumar, Laura Leal-Taixe, Jose M. Alvarez
- Yıl / yer: arXiv 2021 (arXiv sayfasında yayın yeri yazmıyor; CVPR 2022 bilgisi bu çalışmada doğrulanmadı)
- Bağlantı: https://arxiv.org/abs/2106.11921
- Fikir: Belirsiz kareleri insana, kesin kareleri sözde etiketle (pseudo label) modele bırakarak etiket maliyetini düşürür.
- 100?: Kısmen. Fikir uygun; sözde etiket kalitesi 100 karelik modelde düşük olabilir.
- Kodda?: **Kısmen.** `pseudo_kalite` bileşeni ve `kalibrasyon.py` (güven düzeltme) bu yöne yakın.

**14. PPAL**
- Başlık: Plug and Play Active Learning for Object Detection
- Yazarlar: Chenhongyi Yang, Lichao Huang, Elliot J. Crowley
- Yıl / yer: CVPR 2024 (arXiv 2022)
- Bağlantı: https://arxiv.org/abs/2211.11612
- Fikir: İki aşama: önce zorluğa göre düzeltilmiş belirsizlikle bir aday havuzu seç, sonra sınıfa göre kutu benzerliğiyle bu havuzdan çeşitli kareleri al. Algılayıcıya dokunmaz.
- 100?: **Evet.** Mimariye dokunmadığı için YOLO'ya uyar; kullanıcının deneyinde belirsizlik (B) en iyi çıktı, PPAL buna çeşitlilik ekler.
- Kodda?: **Kısmen.** Birinci aşamaya `oncelik.py` (`belirsizlik`, `sinif_dengesi`) + `kalibrasyon.py`, ikinci aşamaya `akilli_sec` yakın; kutu düzeyi sınıf koşullu benzerlik yok.

### C. Video ve drone için aktif öğrenme

**15. Videoda zamansal tutarlılık**
- Başlık: Temporal Coherence for Active Learning in Videos
- Yazarlar: Javad Zolfaghari Bengar, Abel Gonzalez-Garcia, Gabriel Villalonga, Bogdan Raducanu, Hamed H. Aghdam, Mikhail Mozerov, Antonio M. Lopez, Joost van de Weijer
- Yıl / yer: ICCV Workshops 2019 (CVRSUAD)
- Bağlantı: https://arxiv.org/abs/1908.11757 ve https://openaccess.thecvf.com/content_ICCVW_2019/html/CVRSUAD/Bengar_Temporal_Coherence_for_Active_Learning_in_Videos_ICCVW_2019_paper.html
- Fikir: Tespitleri ileri-geri takip ederek bir çizge kurar; komşu karelerle çelişen tespitlerden yanlış pozitif ve kaçırılan nesneleri tahmin eder.
- 100?: **Evet.** Ek eğitim gerektirmez, video kaynaklı tek bilgiyi kullanır.
- Kodda?: **Var.** `oncelik.py` → `titreme` bileşeni (kaynak olarak bu makale) ve `kare_secim.py` → `celiski_puanlari`. Deneyde C (belirsizlik + zamansal) B'den düşük çıktı; nedeni (ağırlık, eşik, tek seed) okuyucu ajanın incelemesi gereken konu.

**16. HiCAL**
- Başlık: HiCAL: Hierarchical Consistency-Based Active Learning for Drone-View Object Detection
- Yazarlar: Xingyu Zhang, Yongxu Liu, Aobo Li, Kun Han, Qinghang Zhao, Jinjian Wu
- Yıl / yer: IEEE Transactions on Geoscience and Remote Sensing, cilt 63, 2025
- Bağlantı: https://doi.org/10.1109/TGRS.2025.3576980 (künye OpenAlex kaydından doğrulandı: https://api.openalex.org/works/doi:10.1109/TGRS.2025.3576980)
- Fikir: Drone görüntüsünde algılama için katmanlı (hiyerarşik) tutarlılığa dayanan seçim. **Dikkat:** makale açık erişimli değil; özet ve yöntem ayrıntısı okunamadı, bu cümle yalnızca başlığa dayanıyor.
- 100?: Muhtemelen evet (konu tam drone); yöntem okunmadan kesin söylenemez, belirsiz.
- Kodda?: **Yok** (tutarlılık fikri `ogretmen_ogrenci` ile kısmen örtüşebilir).

### D. Örnek temelli açıklanabilirlik (XAI)

**17. Influence Functions**
- Başlık: Understanding Black-box Predictions via Influence Functions
- Yazarlar: Pang Wei Koh, Percy Liang
- Yıl / yer: ICML 2017
- Bağlantı: https://arxiv.org/abs/1703.04730
- Fikir: "Şu eğitim karesi olmasaydı bu tahmin nasıl değişirdi?" sorusunu, modeli yeniden eğitmeden yaklaşık hesaplar.
- 100?: Kısmen. 100 eğitim karesiyle açıklama anlamlı; ama ikinci türev (Hessian) hesabı YOLO gibi büyük ağda 6 GB GPU'da pahalı ve kararsız.
- Kodda?: **Yok.**

**18. TracIn**
- Başlık: Estimating Training Data Influence by Tracing Gradient Descent
- Yazarlar: Garima Pruthi, Frederick Liu, Mukund Sundararajan, Satyen Kale
- Yıl / yer: NeurIPS 2020
- Bağlantı: https://arxiv.org/abs/2002.08484
- Fikir: Eğitim sırasında kaydedilmiş birkaç ara modelde gradyanların çarpımını toplayarak hangi eğitim karesinin tahmine yardım/zarar ettiğini bulur.
- 100?: **Evet.** Yalnızca birinci türev; kayıtlı ağırlık dosyaları (checkpoint) zaten eğitimde oluşuyor. Son katmanla sınırlanırsa 6 GB'ye sığar.
- Kodda?: **Yok.** "Bu kareyi neden önerdim? Çünkü şu etiketli karelere benziyor/onlarla çelişiyor" paneli için en uygun aday.

**19. D-RISE**
- Başlık: Black-box Explanation of Object Detectors via Saliency Maps
- Yazarlar: Vitali Petsiuk, Rajiv Jain, Varun Manjunatha, Vlad I. Morariu, Ashutosh Mehra, Vicente Ordonez, Kate Saenko
- Yıl / yer: CVPR 2021 (oral)
- Bağlantı: https://arxiv.org/abs/2006.03204
- Fikir: Görüntünün rastgele bölgelerini maskeleyip algılayıcının kutusunun nasıl değiştiğine bakarak, her kutu için "model nereye baktı" haritası çıkarır.
- 100?: Evet (bütçeden bağımsız). Maliyet: kutu başına yüzlerce-binlerce çıkarım; 4K karede yalnızca seçilen birkaç kare için çalıştırılmalı.
- Kodda?: **Uygulamada yok;** ama kullanıcının deneyindeki D yöntemi "örtme (occlusion) XAI" kullandı ve `XAI_GORSELLER/xai_gorsel_ozeti.csv` ardışık kareler arası XAI farkını kaydediyor. Bu, D-RISE'ın basit bir akrabasıdır.

## Önem sırası (okuyucu ajanlar için, en fazla 10)

1. **TypiClust (3)**: 100 etiketlik bütçe tam olarak "düşük bütçe" bölgesi; makale bu bölgede belirsizliğin neden kötü olabildiğini gösteriyor ve `kume_sec` ile kolayca birleşir.
2. **ProbCover (4)**: Aynı ekibin düşük bütçe için daha iyi raporladığı yöntem; yalnızca hazır vektörlerle çalışır, GPU maliyeti yok denecek kadar az.
3. **PPAL (14)**: Algılama için, YOLO'ya dokunmadan belirsizlik + çeşitliliği iki aşamada birleştirir; deneyde kazanan B (belirsizlik) ile `kalibrasyon.py`'ye doğrudan bağlanır.
4. **HiCAL (16)**: Konusu tam drone-görüş algılama; yöntem paywall arkasında, okuyucu ajan önce erişim sağlamalı.
5. **Temporal Coherence (15)**: Video için ek eğitimsiz sinyal; kodda `titreme` olarak var, deneyde C'nin neden geride kaldığını anlamak için gerekli.
6. **TracIn (18)**: "Bu kareyi neden önerdim?" paneli için örnek temelli açıklama; birinci türevle 6 GB GPU'ya en uygun XAI.
7. **CALD (10)**: Tek ek çıkarımla (ayna görüntü) tutarlılık; RTX 3050'de ucuz, YOLO'ya kolay eklenir.
8. **Core-Set (1)**: Kodda `k_merkez_sec` olarak var; düşük bütçedeki zayıflığını bilmek seçim ayarı için gerekli.
9. **BADGE (2)**: `akilli_sec` bunun bir çeşidi; gradyan yerine DINOv2 vektörü kullanmanın etkisini değerlendirmek için.
10. **D-RISE (19)**: Kutu düzeyi "model nereye baktı" haritası; deneydeki örtme-XAI'nin olgun sürümü, yalnızca önerilen birkaç kare için çalıştırılmalı.

## Doğrulanamayanlar / sınırlı doğrulananlar

- **HiCAL**: Künye (başlık, 6 yazar, TGRS cilt 63, 2025, DOI) OpenAlex üzerinden doğrulandı, ama makale açık erişimli değil; özet ve yöntem okunamadı. İçerik hakkında yazılanlar yalnızca başlığa dayanır.
- **MI-AOD**: arXiv sayfası açıldı; CVF sayfası (openaccess.thecvf.com) 403 hatası verdi. CVPR 2021 bilgisi yazarların GitHub sayfasındaki atıftan alındı.
- **Elezi vd. (13)**: arXiv sayfasında yayın yeri yok; sıkça anılan "CVPR 2022" bilgisi bu çalışmada doğrulanmadı, bu yüzden arXiv 2021 olarak yazıldı.
- **Chen vd. (6) ve Pourahmadi vd. (5)**: arXiv sayfasında hakemli yayın yeri yok; arXiv ön baskısı olarak listelendi.
- Listeden çıkarılan kaynak yok; başlangıç listesindeki 12 makalenin hepsi bulundu.
