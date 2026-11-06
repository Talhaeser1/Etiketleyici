# 1. Ne yapıldı

Üst menüye **Kare Çıkarma** sekmesi eklendi (`?tab=kare`, yalnız yönetici). Videodan kare seçme bölümü
(`#kareSecimPanel`) id'leri ve `kare-secim.js` davranışı değişmeden Video sekmesinden bu sayfaya taşındı.
Video sekmesinde yalnız "Kare seçimi artık Kare Çıkarma sayfasında" notu ve "Kare Çıkarma sayfasına git"
bağlantısı kaldı. Video seçimi iki sayfada ortaktır: sayfanın başındaki listeden son açılan videolar seçilebilir
(`vmVideoGoster` çağrılır), Video sekmesinde seçilen video burada da seçili görünür.

Yedi yöntem kartı var (Çeşitli seç, Bulanık ele, Tekrar at, **Eşit pencere** (yeni), ★ Akıllı seç, Çelişenler,
Az sınıf). Her kartta: düğme adı, bir cümlelik "ne işe yarar", "Ne zaman seçmeliyim?", önerilen ayar, sayfa
altındaki Kaynaklar bölümüne çapalı atıf ve (Az sınıf dışında) demoyu açan eylem düğmesi
("Bulanıklığı artır", "İki kareyi karşılaştır", "Videoyu pencerelere böl", "Kareleri grupla",
"Ağırlıkları değiştir", "Bir kutuyu gizle").

**Eşit pencere** işçiye bağlandı: `kare_secim.esit_pencere_sirasi` kareleri bütçe kadar eşit zaman penceresine
böler (`kare_ayikla.pencerelere_bol` yeniden kullanılır) ve her pencereden yakınlık/test kurallarını geçen en
keskin kareyi alır. Bir pencerenin en keskini komşu pencereninkine çok yakınsa yerine aynı pencerenin sıradaki
karesi gelir (ilk denemede düz `sec()` çıktısı yakınlık payıyla bir pencereyi boş bırakıyordu; test bunu yakaladı).

**Demo tezgâhı** (sayfanın tek öne çıkan öğesi): kartların altında, solda demo listesi (klavyeyle oklar/Home/End),
sağda koyu "sahne" üzerinde gerçek kareler, kaydırıcılar ve büyük canlı sayılar.
- Keskinlik: net ve bulanık hâl yan yana; kaydırıcıyla Gauss σ artınca Laplace varyansı canlı düşer
  (değerler sunucuda aynı `keskinlik()` ile ölçülür).
- dHash: iki kare, 9×8 gri ızgara ve 64 bitlik parmak izleri; farklı bitler işaretli; eşik kaydırıcısıyla
  "Aynı / Farklı" kararı.
- Eşit pencere: zaman çizgisi (çubuk = keskinlik), pencereler ve her pencerenin seçilen karesi; bütçe kaydırıcısı.
- Çeşitli seç: aktif YOLO'nun SPPF vektörleri (256 sayı) → numpy PCA ile 2B nokta bulutu; k kaydırıcısıyla
  tarayıcıda k-means (sabit tohum) ve her grubun en keskin karesi. Model yoksa renk histogramı kullanılır ve
  ekranda yazılır; DINOv2/CLIP bu ortamda kurulu olmadığı için uygulamadaki düğmenin kapalı kaldığı da yazılır.
- Akıllı seç: "Kararsızlığın etkisi" ve "Çeşitliliğin etkisi" kaydırıcıları; sıra kararsızlık^a × uzaklık²^b ile
  canlı yeniden hesaplanır (a=b=1 uygulamanın formülü). Model yoksa dürüst boş durum.
- Çelişenler: tek gerçek karenin etiketlerinden 5 karelik şerit; kutuya tıklayınca/Enter'a basınca o karede
  gizlenir, puanlar sunucuda `celiski_puanlari` ile yeniden hesaplanır.
- SAHI: "Kare çıkarırken SAHI neden var?" sorusunun cevabı; aynı karede normal tahmin ve SAHI yan yana; parça
  boyutu kaydırıcısı ızgarayı çizer, kutu ve parça sayısını gösterir. Örnek veride (4K, yolov8n kullanıcı
  modeli) 640 px parçayla normal 8, SAHI 33 kutu, 32 parça.

Demolar salt okunurdur (yeni blueprint `backend/api/kare_demo.py`, mantık `backend/servisler/video/kare_demo.py`);
küçük resimler en fazla 320 px JPEG; sonuçlar bellekte önbelleklenir (SAHI parça boyutu başına). Veri seti yoksa
"Önce bir veri seti aç" boş durumu görünür.

**Kaynakça:** sayfanın altında 11 madde; yalnız görevde verilen doğrulanmış bağlantılar. Laplace varyansı için
Pech-Pacheco vd. ICPR 2000 (DOI yazılmadı), dHash için Krawetz'in blog yazısı ("blog yazısı" etiketiyle).

Yan düzeltmeler: `YoloVektorHook` Ultralytics 8.4'te çalışan ağa (`predictor.model.model`) bağlanır;
`model-secici.js` rozetleri SAHI dışındaki panellerde hata atıp boş kalıyordu (`false?.dataset`).

# 2. Hangi dosyalar değişti

- Yeni: `backend/api/kare_demo.py`, `backend/servisler/video/kare_demo.py`, `frontend/sayfalar/kare-cikarma.js`,
  `frontend/sayfalar/kare-cikarma.css`, `frontend/sayfalar/README.md`, `testler/test_kare_cikarma_sayfasi.py`,
  bu rapor, `docs/gece-raporu/ekran/*.png`.
- Değişen: `backend/__init__.py` (blueprint kaydı), `backend/isciler/kare_secim.py` (esit dalı),
  `backend/servisler/video/kare_secim.py` (`esit_pencere_sirasi`), `kare_secim_is.py` (YONTEMLER),
  `kare_vektor.py` (`_calisan_ag`), `frontend/index.html` (sekme, `SEKME_ADLARI`, taşınan bölüm + Eşit pencere
  kartı + `#kcTezgah` kabı, Video sekmesindeki bağlantı, yükleme satırları, `sayfaSec` kare için
  `videoMerkezYukle`), `frontend/ortak.js` (menü), `frontend/kare-secim.js` (sekme adı), `frontend/kare-secim.css`
  (kart ızgarası), `frontend/model-secici.js` (rozet hatası), testler `test_kare_secim_api.py`,
  `test_kare_secim_is.py`.
- Belgeler: `docs/CHANGELOG.md`, `FEATURES.md`, `ARCHITECTURE.md`, `TESTING.md`, `BUG_HISTORY.md`,
  `KNOWN_ISSUES.md`, `TODO.md`, `docs/gece-raporu/README.md`, `frontend/README.md`, `backend/api/README.md`,
  `backend/servisler/video/README.md`, `testler/README.md`.

# 3. Nasıl denendi ve sonuç

- `python -m pytest testler -q`: **338 geçti, 1 atlandı** (sklearn yoksa atlanan mevcut test).
- Yeni testler: demo uçlarının veri klasörünü değiştirmediği (önce/sonra ad-boyut-mtime aynı), keskinliğin
  bulanıklıkla azaldığı, dHash 64 bit, pencere sayısı, modelsiz renk gömmesi, çelişki şeridi, SAHI'nin model
  istemesi, 320 px sınırı, yabancı ad reddi, veri seti yokken boş durum, eşit pencere işçisi ve yedek kare
  kuralı, kancanın çalışan ağa bağlanması, sekme/panel/id'lerin statik denetimi, kaynak bağlantılarının
  yalnız izinli listeden gelmesi.
- Elle: sunucu `python run.py --images <TEMP>/abdul_test_veri --port 5077` ile açıldı; Playwright ile yedi demo
  1440 px ve 390 px'te gezildi, ekran görüntüleri alındı ve tasarım bunlara bakılarak düzeltildi (çelişki
  şeridinde kutular 4K karede okunmuyordu → görünüm kutuya yakınlaştırıldı; kaydırıcı değeri taşıyordu;
  atıf sırası). İki genişlikte de yatay kaydırma yok (scrollWidth = clientWidth), konsol hatası yok.
  Ekran görüntüleri: `ekran/kare-cikarma-masaustu.png`, `kare-cikarma-mobil-390.png`,
  `kare-cikarma-masaustu-sahi.png`, `kare-cikarma-masaustu-cesitli.png`, `kare-cikarma-masaustu-celiski.png`,
  `kare-cikarma-mobil-390-sahi.png`.
- Gerçek SPPF vektörü: düzeltilmiş kanca ile `yolov8n.pt` ve kullanıcı modeliyle 36 karede vektör alındı.

# 4. Verdiğim kararlar ve emin olmadığım yerler

- Demo için aktif model gerekiyordu; test klasörünün geçici çalışma klasöründe (`abdul_test_veri_calisma`)
  `TEMP/abdul_test_model/yolov8n_kullanici_best.pt` kopyası hazır model olarak seçildi (aktif_model.json orada
  değişti; gerçek veri klasörüne dokunulmadı). Kopya iş sonunda silindi; `veri_klasoru.json` geri alındı.
- k-means ve akıllı seç uzaklıkları ekrandaki 2B noktalarda hesaplanır: öğrenci gördüğü kümeyle hesaplanan
  kümeyi eşleştirebilsin diye. Uygulama tam vektör kullanır; ekranda yazıyor.
- Akıllı seç demosu rastgele örnekleme yerine her adımda en yüksek değeri alır (fark ekranda yazıyor).
- Çelişki şeridi tek karenin kopyalarıdır; veri setinde ardışık kareler yok (örnekler 60–70 kare aralıklı).
- Eşit pencere kartına kaynak olarak yalnız Laplace varyansı (keskinlik ölçüsü) bağlandı; pencereleme için
  doğrulanmış ayrı bir kaynak yok, uydurulmadı.
- Kaynak başlıklarından PPAL, Temporal Coherence, AL for Deep Detection ve Box-Level Class-Balanced için yazar
  adı yazılmadı (verilen listede yoktu); arXiv numarasıyla gösterildi.
- A3'teki `ortak-dugme.js` bu dalda yok: düğmeler `data-geri-bildirim` özniteliği taşır, birleştirmede
  `dugmeIsle` ile bağlanmalı. Kendi yardımcısı yazılmadı.
- `YoloVektorHook` düzeltmesi başka dalda da yapıldı; birleştirmede aynı fonksiyon iki kez kalmamalı.
- `model-secici.js` rozet düzeltmesi A2 dosyasında tek satırdır; A3 birleştirmesinde çakışabilir.
