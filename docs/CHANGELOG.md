## 2026-11-25 — `classes` adlı resim artık kare sayılmıyor

- Kök adı `classes` olan resim (`classes.png`, `Classes.jpg` ...) kare listesine girmez ve adıyla açılamaz: etiket
  dosyası sınıf listesi `classes.txt` ile aynı dosya olduğundan kaydedilince sınıf listesi eziliyordu. Etiketlemek için
  resmin adını değiştir. Resim yükleme bu adlı dosyayı nedenini yazarak geri çevirir. Sınıf dosyası başka adla
  verilmiş ve etiket klasöründeyse aynı kural o ad için geçerlidir. Ayrıntı: `docs/BUG_HISTORY.md`.

## 2026-11-25 — Dört düzeltme (etiketçi modu, otomatik eğitim, kararsız test)

- Etiketi başka bir resimle ortak olan kare (aynı ad, farklı uzantı: `ortak.png` + `ortak.jpg`) etiketçiye açılmaz ve
  listesinde görünmez; yönetici için değişiklik yok.
- `/api/acikla`: etiketçi yalnız havuz karesi için sorabilir; yanıtı yalnız kendi görebildiği karelerden hesaplanır
  (test, tampon, ortak etiketli ve başkasının etiketlediği kareler girmez).
- Test setini onaylamak artık sorulmadan eğitim başlatmaz: etiketli kare sayısı eşiği onay anında zaten geçmişse otomatik
  eğitim, Eğitim sekmesindeki "Otomatik eğitimi sürdür" ya da "Yeni tur eğit" ile başlatılana kadar bekler. Eşik sonradan
  dolarsa otomatik eğitim eskisi gibi kendiliğinden başlar.
- Kararsız `test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi` testi kararlı hale getirildi (yalnız test).
- Ayrıntı: `docs/BUG_HISTORY.md`.

## 2026-11-25 — İki hata düzeltmesi (etiketçi modu güvenliği, test izolasyonu)

- Kare adı artık yalnız klasördeki adıyla harfi harfine aynı yazıldığında kabul edilir; başka yazım (farklı büyük/küçük
  harf, Windows kısa adı) görüntü ve etiket uçlarında 404 döner. Arayüz adları sunucunun listesinden aldığı için
  olağan kullanımda fark yoktur. Ayrıntı: `docs/BUG_HISTORY.md`.
- Testler projenin gerçek `calisma/` klasörüne yazamaz (`testler/conftest.py`). Uygulamanın davranışı değişmedi.

## 2026-11-10 — Atlas, AL Laboratuvarı'na aktarıldı

- `build.py` tek kaynaktan bağımsız siteyi, uygulama kopyasını ve `/al-lab` içindeki işaretli parçaları üretir; beş ders, 14 makale incelemesi, aranabilir tablo ve özgün yöntemler için yeni yönetici rotaları kullanılır.
- Koyu temada görseller `--img-filter` ile uyarlanır. Ders SVG yazıları 390 px ekranda en az 12 px olacak biçimde düzenlendi; `audit.py` bu sınırı denetler.
- Active Teacher kaynağı CVPR 2022 olarak düzeltildi. arXiv sayfasının yorum alanı `CVPR2022` der; Mart 2023 arXiv yükleme tarihidir.

## 2026-11-10 — Makale sitesi yeniden düzenlendi (docs/makale-sitesi)

- Ana sayfa artık bir özetle açılıyor: sorun, beş adımlık aktif öğrenme döngüsü, birer cümlelik benzetmeyle beş yöntem ve bizim proje için önerilen yol. Makale tablosu aşağıda kaldı; dar ekranda tablo yerine kartlar görünür.
- Beş dersin hepsi dolu: SHIFT, Active Teacher, CALD ve MaxHerding dersleri yazıldı; PPAL dersine özet, hikâye ve "bizim projede" bölümleri eklendi (12 adımlı etkileşimli gezgin değişmedi). "Yakında" kartları kaldırıldı.
- Tasarım dili yenilendi (`css/site.css`, `css/ders.css`): 3 yazı ağırlığı, 4/8 px boşluk ızgarası, tek vurgu rengi, 44 px dokunma hedefleri; açık/koyu tema aynı belirteçleri kullanır.
- Görseller Codex'in görsel üretme aracıyla üretildi (`img/*.webp`, 6 dosya, toplam yaklaşık 1,1 MB).
- `index.html`, `dersler.html`, `ozgun.html` ve `pages/` artık `build.py` tarafından üretilir. Arama boş sonuç verince "Aramayı temizle" düğmeli bir durum gösterilir. Dersi olan makale sayfalarında "Dersi aç" bağlantısı çıkar.

## 2026-11-06 — Gece çalışması özeti (dal gece-2026-11-06)

- Video yanlış (hazır COCO) modelle çalışıyordu: Pipeline modeli artık kütüphaneye girer, sınıf uyumsuzluğu açıkça uyarılır; tek çıkarım fonksiyonu.
- Seçili model her işte; Yenile ve diğer düğmeler görünür geri bildirim verir.
- Yeni sayfalar: Kare Çıkarma (demolar, kaynaklar), AL Laboratuvarı (/al-lab); etiketlemede "Bu kareyi neden önerdim?" ve ısı haritası.
- Yeni seçim yöntemleri (tipik, kapsama, ppal) ve 100 → 100 deneyi; kısa deneyde hiçbir yöntem rastgeleyi açıkça geçmedi.
- 31 Playwright testi (`python -m pytest testler/e2e -m e2e -q`). Ayrıntı: docs/gece-raporu/00-SABAH-OKU.md.

## 2026-11-06 — C: kısa 100 → 100 deney sonucu AL Laboratuvarı'nda
- Gerçek kısa deneyin sonucu `frontend/sayfalar/al-lab-sonuc.json` olarak eklendi. Sayfa sonucu sunucu oturumundan bağımsız açar.
- 3 tekrar × 5 kol, 15 epoch, toplam 12200,26 sn. Hiçbir kol rastgele seçimi açıkça geçmedi; sonuç ‘ayırt edilemedi’.
- Ekran kayıtları: `docs/gece-raporu/ekran/deney-kisa.png` ve `g5-deney-gercek.png`.

## 2026-11-06 — G2+G3: Bu kareyi neden önerdim? paneli ve D-RISE benzeri ısı haritası
- Yeni **"Bu kareyi neden önerdim?"** paneli: önerilen kare için öncelik bileşenlerinin katkı payları (toplam 1,
  büyükten küçüğe) ve modelin SPPF vektör uzayında en çok benzeyen 6 kullanıcı etiketli kare; benzerlik listesinin
  karar gerekçesi olmadığı panelde yazılır.
- Yeni uç `GET /api/oneri_neden/<path:name>?k=6` (yalnız yönetici, `ETIKETCI_UCLARI`'nda yok); `<tahmin>/ozet.json` +
  `vektorler.npz` okunur, sunucuda model çalışmaz ve dosya yazılmaz.
- Yeni **D-RISE benzeri ısı haritası**: seçili kutu için 32×32 ızgara; yalnız kutu çevresi (3 kat, en az 64 model
  pikseli) maskelenir, ağırlık `IoU × hedef sınıf güveni` (YOLOv8/11'de ayrı nesnelik puanı yok).
- Yeni uç `GET /api/acikla_isi/<path:name>` (`kutu=<sıra>` ya da `x1..y2` + `cls`, `norm=1`, `n=10..2000` varsayılan 500,
  `seed`); GPU meşgulse ya da başka harita hesaplanıyorsa 409, taban benzerlik < 0,1 ise harita verilmez ve nedeni yazılır.
- Yeni dosyalar: `backend/utils/drise.py` (proje içi import yok), `backend/servisler/aktif_ogrenme/neden.py`,
  `frontend/sayfalar/{neden-panel,isi-haritasi}.js` ve `frontend/tasarim.css`; `backend/utils/cikarim.py` geriye uyumlu `toplu_tahmin` +
  `_modeli_hazirla` kazandı; 20 yeni test (`testler/test_g2_neden_panel.py`, `testler/test_g3_drise.py`). Tam takım:
  408 geçti, 2 atlandı.

## 2026-11-06 — B+A3: Kare Çıkarma düğmeleri ortak geri bildirimde
- Kare Çıkarma sayfasındaki dört `data-geri-bildirim` öğesi (demo düğmeleri, "Video sekmesinde yeni video aç",
  "Veri klasörünü seç", "Bütün kutuları geri getir") `dugmeIsle` ile bağlandı; basınca görünür geri bildirim var.
- Demo düğmeleri artık panel dinleyicisi yerine tek tek bağlanır; çift bağlanma `data-geri-bagli` ile engellenir.

## 2026-11-06 — G5: Aktif Öğrenme Laboratuvarı sayfası
- Yeni sayfa `/al-lab` (üst menüde "AL Laboratuvarı"): aktif öğrenmeyi 5 kısa paragraf + şema + sözlükle anlatır; altı seçim
  yöntemini (Rastgele, Belirsizlik, Core-Set, TypiClust, ProbCover, PPAL-DCUS) tohumlu örnek veride canlı gösterir; "100 → 100"
  deney sonucunu satır içi SVG ile çizer; Kaynaklar yalnız doğrulanmış listeden.
- Deney sonucu önce `frontend/sayfalar/al-lab-sonuc.json` dosyasından (varsa), yoksa `/api/deney/durum` + `/api/deney/<id>/sonuc`'tan
  okunur. Hiçbir yöntem rastgeleyi açıkça geçemediyse sayfa bunu açıkça yazar; `ozetle()`'nin yorumu ("ayırt edilemedi") aynen gösterilir.
- Ana sayfanın sekme çubuğuna (`index.html #anaSekmeler`) ve bağımsız sayfaların menüsüne (`ortak.js`) bağlantı eklendi.
  `tasarim.js`: sekme çubuğundaki gerçek bağlantılar (`a.sekme[href]`) artık index.html'in sekme işleyicisinden çıkarılır;
  yoksa tıklama önce Etiketleme'ye geçip adresi `?tab=etiketleme` yapıyor, geri tuşu yanlış sekmeye dönüyordu.
- Etiket, ayar, veri seti yazılmaz; URL'ler değişmedi; etiketçi bu sayfayı göremez (bağlantı `yalniz-yonetici`).

## 2026-11-06 — A3: Düğmeler basıldığını gösterir
- Yeni `frontend/ortak-dugme.js` (`dugmeIsle`): basınca renk + dönen simge + "Yenileniyor…", bitince "Güncellendi · 14:32",
  değişiklik yoksa "Zaten güncel", hata olursa kırmızı "Olmadı" + mesaj. İş sürerken ikinci basış yok sayılır.
- Model sekmesi "Yenile" / "Analizi yenile" artık model listesini de (seçiciler + Hazır YOLO modelleri) tazeler; .pt dosyası
  seçilip eklenmediyse "Modeli kütüphaneye ekle"ye basman söylenir.
- Eğitim geçmişi "Yenile" model listesini de tazeler; yoklama sürerken basılsa da çalışır.
- `AktifModel.yukle({ zorla: true })`: yolda kalmış eski okumayı beklemez, yeni istek açar.
- Aynı geri bildirim: Yeni modelle yenile, M etiketlerini yenile, Modeli kütüphaneye ekle, Eğitmeden etiket öner, Aktif modeli
  kullan (SAHI), Bu klasörleri kullan, Yolu aç (Enter dahil), YOLO Dataset Oluştur, Kayıtları bul, Karşılaştır, Test tahminlerini
  hazırla (kılavuz), Aç (video araçları). Element id'leri ve URL'ler aynı.

## 2026-11-06 — B: Kare Çıkarma sayfası
- Üst menüde yeni **Kare Çıkarma** sekmesi (`?tab=kare`, yalnız yönetici). Kare seçimi bölümü (`#kareSecimPanel`)
  id'leri ve davranışı aynı kalarak Video sekmesinden buraya taşındı; Video sekmesinde yalnız
  "Kare Çıkarma sayfasına git" bağlantısı kaldı. Video seçimi ortak (`VM.video`): iki sayfada aynı video seçili.
- Yeni seçim yöntemi **Eşit pencere** (`yontem: "esit"`): video bütçe kadar eşit pencereye bölünür, her pencereden
  yakınlık kurallarını geçen en keskin kare alınır.
- Yöntem kartlarında "Ne zaman seçmeliyim?", kaynak atıfları ve demo düğmesi; sayfa altında Kaynaklar.
- Demo tezgâhı: yedi canlı demo (keskinlik, dHash, eşit pencere, çeşitli seç, akıllı seç, çelişenler, SAHI);
  salt okunur `/api/kare_demo/...` uçları.
- Düzeltme: Ultralytics 8.4'te SPPF kancası çalışan ağa (`predictor.model.model`) bağlanır (BUG_HISTORY).
- Düzeltme: model rozetleri SAHI dışındaki panellerde boş kalıyordu (BUG_HISTORY).

## 2026-11-06 — A1
- Başarılı pipeline modeli kütüphaneye otomatik eklenir; meta: tam_kare, imgsz, genislik.
- Model satırları sinif_uyumu içerir; ad uyuşmazlığı sınıf numarasına düşmez.
- Etiket önerisi, video, kare seçimi ve SAHI normal kolu ortak çıkarımı kullanır. Varsayılan NMS IoU 0.70; açık kullanıcı ayarı korunur.
- Kare seçimi özgün görüntüde tahmin eder, çıktı küçültülürken kutular da ölçeklenir. URL değişmedi.

## Ölü kod temizliği (2026-11-06)

- `/api/surum` yeniden çalışıyor (bkz. BUG_HISTORY); menüde sürüm görünür.
- Hiçbir yerden import edilmeyen modüller silindi: `servisler/aktif_ogrenme/{aktif_ogrenme,hard_example}.py`,
  `servisler/egitim/egitim_iyilestirme.py`, `servisler/model/model_analiz.py`, `servisler/veri/dataset_islemleri.py`,
  `servisler/kalite/{etiket_kalite,istatistik}.py`, `utils/logger.py`, `core/`.
- Takip uçlarından kalanlar silindi: `takip_is.py`'de yalnız `takip_yol` kaldı; `durum.TAKIP`, `durum._KIYAS`,
  `calisma.takip_dizini`, `ayarlar.TAKIP_AYAR_SINIR` (sunucu artık `takip_onizleme` işçisini import etmiyor).
- Kullanılmayan tanımlar ve importlar: `kalibrasyon.ozet_metin`, `veri_seti.cfg_get`, `etiketci_kare_kontrol`'ün hiç
  okunmayan `kaydediyor` parametresi, `backend/__init__.py` 404 yanıtındaki `if False` dalı; `egitim_pipeline.py`,
  `veri_hazirla.py` (numpy dahil), `sahi_engine.py`, `web_egitim.py`, `isciler/video_etiket.py` importları.
  Davranış değişmedi; adresler aynı.

## v5.15 — Model listesinde aynı dosya bir kez

- "Eğitmeden etiket öner"in ölçüm için yaptığı kopya, kütüphanedeki aynı modelle (içerik + ayarlar aynıysa) tek
  satırda görünür; yanında uygulamanın test ölçümü yazar. Daha önce "Tur N" seçildiyse seçim bu satıra geçer.
- Model listesinde "(dışarıdan)" yerine "(kütüphane)"; grup adı "Model kütüphanesi".
- Eğitim geçmişinde eski "dış: …" adları "Eğitimsiz ölçüm: …" olarak görünür.

## v5.15 — Tek klasör düzeni, kalıcı eğitim kayıtları

- Yeni veri seti düzeni `<ad>/<ad>_veri`, `<ad>_calisma`, `<ad>_egitim`; eski düz klasörler onayla taşınır
  (bkz. FEATURES). Eski düzen değişmeden çalışır.
- Pipeline "Çıktı klasörü" yeni düzende boş bırakılabilir.
- Pipeline eğitim kayıtları çalışma klasörüne de kopyalanır; taşınan eğitim "Geçmiş eğitimi bul" ile var olan kayda
  bağlanır (ikinci kopya kayıt açılmaz).
- `GET /api/veri_seti/duzen`, `POST /api/veri_seti/duzen/tasi` (yönetici uçları).

## v5.15 — Eğitim geçmişinde yalnızca eğitimler

- Eğitim geçmişi paneli "Eğitmeden etiket öner" ölçümlerini artık listelemez (Aktif öğrenme turları tablosunda
  "(ölçüm)" olarak görünmeye devam ederler). Varsayılan olarak son gerçek eğitim açılır.
- Eğitim klasörü taşınmış bir pipeline eğitimi, modeli kütüphanede kayıtlıysa oradaki kopyasıyla görünür
  (test ölçümleri, süre, mAP eğrisi). Kayıp/öğrenme hızı grafikleri için taşınan klasör "Geçmiş eğitimi bul" ile
  bağlanabilir.

## v5.15 — Hata taraması, ikinci tur

- Eğitim geçmişinde "Yeniden adlandır" artık başlığı yerinde düzenler (tarayıcı penceresi açılmaz):
  Enter ya da başka yere tıklamak kaydeder, Esc vazgeçer.
- Veri klasörü değişince görüntü ve etiket listesi hemen yeni klasörden okunur (eskiden birkaç saniye eski
  klasörün listesi görünebiliyordu).
- SAHI görüntü bazlı önizleme kutuları sunucu belleği yerine çalışma klasöründeki bir dosyada tutulur.
- `scripts/aktif_model_sec.py` modelin girdi boyutunu artık sabit 640 yazmaz: `--imgsz` verilmezse eğitimin
  `args.yaml`'ındaki değer kullanılır. Kütüphaneye açıkça verilen imgsz yeniden önceliklidir.

## v5.15 — Hata taraması düzeltmeleri

- Açık bir model seçiliyken eğitim turu bitince aktif model o tura geçer (üst çubuk ve seçici kendiliğinden
  tazelenir). Ölçüm turları seçimi değiştirmez.
- SAHI'de NMM birleştirme kalabalıkta komşu nesneleri artık tek kutuya zincirlemez (önerilen ayar dahil).
- İptal edilen ya da hatalı tur "Sonraki eğitime N kare kaldı" sayacını tüketmez.
- Kütüphane modelinin mAP50'si her yerde "doğrulama mAP50" olarak yazılır (kendi eğitiminin ölçümü; tur
  değerleri sabit test seti).
- Silinmiş seçili model, yeni modeli "Dışarıdan model ekle" ile ölçmeyi engellemez.
- best.pt silinemediğinde (dosya açık) anlaşılır bir hata mesajı döner.

## v5.15 — Taşınan çalışma klasöründe eğitim kayıtları kaybolmuyor

- Veri/çalışma klasörü başka bir yere taşınınca tur ağırlıkları yeni yerde aranır; eğitim geçmişi onları
  artık "dosyasız" göstermez.
- Tur klasöründeki `is.json` ezilmiş olsa bile ölçüm turları `durum.json`'daki kayıttan tanınır; "Tamamlanan
  eğitim" ve "Son eğitim" kartları ölçüm turunu gerçek eğitim saymaz.

## v5.15 — Eğitim geçmişi özeti sayfanın geri kalanıyla aynı şeyi söylüyor

- Eğitim sayfasındaki özet kartları ("Tamamlanan eğitim / Toplam kayıt / Son eğitim / Son eğitim süresi")
  artık `/api/egitimler` yanıtındaki `ozet` alanından, yani bütün kayıtlardan geliyor. Eskiden yalnızca
  best.pt'si diskte duran kayıtlar sayıldığı için kartlar "0 kayıt · Son eğitim Henüz yok" diyebiliyor,
  aynı sayfadaki Eğitim Pipeline özeti ve tur tablosuyla çelişiyordu (bkz. docs/BUG_HISTORY.md).
- "Tamamlanan eğitim" eğitimsiz ölçüm turlarını saymaz (sunucudaki kuralın aynısı); ölçüm turu varsa kartın
  altında bunu söyleyen bir satır çıkar. Dosyası diskte olmayan kayıt sayısı "Toplam kayıt" kartının altında.
- Alttaki eğitim listesi, seçici ve detay paneli eskisi gibi yalnızca best.pt'si duran kayıtları gösterir;
  "Dosyasız kayıtları da göster" kutusu aynen çalışır.

## v5.15 — SAHI ayrıntılandı (hepsi isteğe bağlı)

- SAHI sekmesine **Gelişmiş seçenekler** bölümü eklendi. Hiçbiri açılmazsa istek, rapor ve sayılar v5.14 ile aynı
  (testle sabitlendi: `test_secenekler_kapaliyken_rapor_v514_ile_ayni`). Seçimler tarayıcıda hatırlanır.
- **Kutu birleştirme** (`secenek`): tam kare tahmini ekleme (FI), NMS/NMM, IoU/IOS, sınıf bazlı, eşik.
  "Önerilen birleştirme ayarları" düğmesi: FI + NMM + IOS + sınıf bazlı. NMM birleşik kutu büyüdükçe yeniden eşleştirir.
- **Doğruluk ölçümü** (`dogruluk`, `etiket_klasoru`, `iou_esik`): etiketi olan görüntülerde normal ve SAHI için
  TP/FP/FN, precision, recall, F1 ve boyuta göre recall; sade bir yorum satırı. Yeni modül `servisler/model/sahi_degerlendirme.py`.
- **Görüntü bazlı önizleme** (`onizleme`): tablodan satıra tıkla; normal (mavi), SAHI (yeşil), etiket (sarı),
  parça ızgarası katmanları; ekrana sığdır / 2560 px / orijinal boyut; önceki-sonraki. Yeni uç `GET /api/sahi/onizleme`.
- **Detaylı rapor** (`detayli`): sınıf ve kutu boyutu dağılımı, model adı, süre, görüntü başı süre;
  `sahi_rapor.csv` (`;` ayraçlı, UTF-8 BOM) ve `GET /api/sahi/csv` ile indirme.
- Her zaman geçerli değişiklikler (sonucu değiştirmez): parçalar artık görüntünün yanına geçici `.jpg` olarak
  yazılmıyor, bellekten 8'li gruplar hâlinde modele veriliyor; normal tahmin ile SAHI görüntüyü bir kez okuyor;
  görüntüler `np.fromfile + imdecode` ile okunuyor (Türkçe karakterli Windows yolları). Klasör taramasında gizli
  dosyalar (eski sürümden kalmış `._sahi_tile_` parçaları) atlanıyor.
- SAHI sekmesine **Aktif modeli kullan** düğmesi ve **Model girdi boyutu (imgsz)** alanı eklendi (API zaten destekliyordu).

## v5.14 — Video etiketleme tek yerde ve basit

- Kaldırıldı: Model sayfasındaki "Modelle video tarama" bölümü (`video_etiket-inline.js`), Video Merkezi'ndeki
  takip önizlemesi ("Videoda göster" / mevcut etiketlerle izle), `/api/takip/*` uçları ve bağımsız
  `video.html`, `video_etiket.html`, `takip_onizleme.html` sayfaları. Eski adresler `/?tab=video`'ya yönlenir.
- Tek akış: Video > İşlem > **Videoyu etiketle**. Aktif model her karede çalışır (takip, boşluk doldurma yok),
  kutular `etiketli_video.mp4`'e çizilir; veri setine ve etiketlere dokunulmaz. Güven eşiği ayarlanabilir, iptal var.
- `POST /api/video_etiket/baslat` takibi her zaman kapatır.
- SAHI, Kareleri çıkar, YOLO Dataset ve Video kesme araçları değişmedi.

## v5.13.1 — Eski yanlış ölçümler "geçersiz ölçüm" oldu

- Açılışta `gecersiz_olcumleri_isaretle()` (servisler/egitim/tur.py): kütüphanedeki tam kare modelin kopyasıyla
  parçalı ölçülmüş turlar (içerik özeti eşleşmesiyle, tahminsiz) `durum: gecersiz` olur. Dosya silinmez.
  Son model, öğrenme eğrisi, İyileştirme analizi ve eğitim sayısı bu turları kullanmaz; tabloda "geçersiz ölçüm".
- İyileştirme analizi kartı: "son tamamlanan eğitim" yerine "aktif öğrenmenin son geçerli turu · sabit test seti";
  ölçüm turlarında "(eğitimsiz ölçüm)".

## v5.13 — Tam kare model doğru ölçülüyor, ölçüm turları eğitim sayılmıyor

- `egitim_baslangici()`: seçili modelin tam kare/parçalı bilgisi modelin kaydından (`tam_kare`) okunuyor;
  ön küçültmesiz tam kare modeller artık parçalı ölçülmüyor.
- `aktif.secenekler()`: her seçeneğe `tam_kare` alanı eklendi.
- Eğitim geçmişi: `dis_model` turları `olcum: true`; `ozet()` bunları tamamlanan eğitim saymıyor.
- Tur adı "dış: …" yerine "Eğitimsiz ölçüm: …", tabloda "(dış)" yerine "(ölçüm)".
- `model_kutuphane.ekle()`: imgsz için eğitimin `args.yaml` değeri öncelikli.
- Model sayfası, hazır modeller: "Aktif / Kullanılıyor" rozeti `ayarlar.model` yerine tek aktif model kaydına bakıyor.

## Paket 3 — Tek best.pt (seçtiğin model her yerde geçerli)

- `egitim_baslangici()` artık kullanıcının seçtiği aktif modeli **koşulsuz** kullanıyor. Önceden yalnızca
  "dışarıdan eklenen" (kütüphane) modeller kabul ediliyordu; bir tur modeli seçilince uygulama kendi uyumluluk
  aramasını yapıp diskte bulduğu başka bir `best.pt`'ye geçebiliyordu. Tur ağırlıkları da artık doğrudan kabul
  ediliyor (`aktif.EGITILMIS_KAYNAKLAR`), uyumluluk araması **yalnızca hiç seçim yapılmamışken** çalışıyor.
- Sınıf listesi tutmayan seçim sessizce yok sayılmıyor: model yine kullanılıyor ve
  `egitim_baslangici().sinif_uyari` ile risk arayüzde yazılıyor.
- Yeni uç `POST /api/egitim/<id>/agirlik/sil`: "İncelenen eğitim" bölümündeki kaydın `best.pt` dosyasını siler.
  Eğitim kaydı, grafikler, `results.csv` ve rapor kalır. Açıkça seçilmiş aktif modelin ağırlığı silinmez (400),
  ekran kartını kullanan bir iş sürerken hiçbir ağırlık silinmez (409).
- Eğitim sonuçları listesi `model_mevcut` olan kayıtlarla sınırlandı (`egitim-sonuclari.js`, `yukle()`):
  seçici, tablo, karşılaştırma seçicileri ve özet kartları süzülmüş listeden üretiliyor; "Tamamlanan eğitim"
  ve "Son eğitim" artık sunucu özeti yerine görünen listeden hesaplanıyor. Gizlenenler `#runShowMissing`
  kutusuyla geri gelir (tercih `localStorage`). `/api/egitimler` değişmedi.
- Eğitim kayıtlarına ad verilebiliyor: yeni uç `POST /api/egitim/<id>/ad`, adlar `<çalışma>/egitim_adlari.json`
  haritasında. Liste, tablo, karşılaştırma seçicileri ve detay başlığı `e.ad` varsa onu gösteriyor
  (`title()` yardımcısı). Dosya adı `best.pt` kalıyor; eğitim çıktıları değişmiyor.
- "Yeniden adlandır" ve "best.pt sil" düğmeleri **"İncelenen eğitim" seçicisinin yanına** taşındı
  (`#runToolbarActions`). Detayın altındaki `.run-weight` kutusu kaldırıldı; açıklaması düğmenin ipucunda.
  Seçili kaydın ağırlığı diskte yoksa sil düğmesi pasif.
- `best.pt` silme düğmesi artık kapalı "Model dosyası ve eğitim ayarları" bölümünün içinde değil, onun
  hemen üstünde, açmaya gerek kalmadan görünüyor. Neden: kullanıcı düğmeyi bulamadı; `<details>` kapalıyken
  içeriği ne görünüyor ne de sayfa metnine kopyalanıyordu.
- **YOLO Dataset Oluştur** bölümü Eğitim sekmesinden **Video Merkezi**'ne taşındı (5. adım). Element id'leri
  (`ydOlustur`, `ydCikti`, …) ve uçlar değişmedi.
- Aktif öğrenme düğmeleri ne yaptıklarını yazıyor: "Şimdi eğit / Mevcut modelden eğitime devam et" → **Yeni tur
  eğit** (model yoksa "İlk eğitimi başlat"), "Mevcut modelle etiket öner" → **Eğitmeden etiket öner**,
  "İptal" → **Çalışan turu iptal et**, "Ayarlar" → **Eğitim ayarları**; altlarında `.dugme-notlari` açıklamaları.
- Aktif öğrenme bölümüne kendi model seçicisi eklendi (`#mdModel`, aynı `/api/model/aktif` kaydı) ve ekranı
  dolduran tam dosya yolu `#mdDugmeNot`'ta kısaltıldı (`…\tur_005\weights\best.pt`), tamamı ipucunda.

## Paket 1 — Tek aktif model

- Yeni kayıt `<çalışma>/aktif_model.json`: hangi modelin seçili olduğu tek yerde tutulur. Üç kaynak tek listede
  birleşti (hazır ağırlıklar, eğitim turları, model kütüphanesi) ve **yalnızca diskte var olan** modeller listelenir.
- Yeni uçlar: `GET /api/model/aktif` (aktif model + seçenekler + silinmişse uyarı), `POST /api/model/aktif`
  (`{"anahtar": "tur:7"}` ya da `{"kaynak", "kimlik"}`). `GET /api/modeller` aynı listeyi `modeller`/`aktif`
  alanlarıyla da döndürür; eski alanları (`kutuphane`, `turlar`) korudu.
- Arayüzde tek model seçici: `frontend/model-secici.js`. Videoyu etiketle (bağımsız sayfa + Model sekmesindeki gömülü
  kopya), Eğitim Pipeline "Model" listesi ve Model sayfasındaki "Kullan" düğmesi aynı kaydı okur/yazar. Seçim değişince
  açık bütün sayfalar (ve diğer sekmeler) `aktif-model-degisti` + BroadcastChannel ile güncellenir.
- Üst çubuk rozeti (`#modelOzet`) eğitim yokken "Aktif model: … · mAP50 %…" yazar; eğitim sürerken eskisi gibi tur
  ilerlemesini gösterir. Aktif modelin dosyası silinmişse "Aktif model yok" + uyarı.
- `POST /api/video_etiket/baslat` artık model almadan da çalışır: gövdede `tur`/`kutuphane` yoksa aktif model kullanılır
  (hazır ağırlıklar da seçilebilir; önceden yalnızca tur ya da kütüphane modeli mümkündü).
- Köprüler: hazır ağırlık seçilince `ayarlar.model` de yazılır (aktif öğrenme başlangıç ağırlığını oradan okuyor);
  Ayarlar penceresinden `model` değişince aktif model kaydı da o ağırlığa geçer. Kullanıcı *dışarıdan eklenmiş*
  (kütüphane) bir modeli açıkça seçtiyse `egitim_baslangici()` turu ondan başlatır — sınıf adları uyuşuyorsa.

## Refactor sonrası düzeltmeler

- Model > Modelle video tarama ve Video > Video kesme: başlık üstte, içerik altında normal akışta; form bölüm genişliğini
  kullanır (dar bölümde tek sütun, geniş bölümde form + durum iki sütun); zaman şeridi lejantı düzeldi.
- Etiketleme sol paneli: üst "ETİKETLEME ALANI / Görüntü koleksiyonu" bloğu kaldırıldı; kategoriler en üstte, liste kalan
  yüksekliği kullanır; rozet açıklamaları varsayılan kapalı "Kısayollar" bölümünde.
- Arayüz `api()` yardımcıları bağlantı / HTTP / JSON hatasını ayrı bildirir ("Failed to fetch" yerine "Sunucuya
  ulaşılamadı (URL) …").
- `video_etiket.isle()`: takip kapalıyken kullanıcı etiketlerini çizerken oluşan NameError düzeltildi.

## Refactor Adım 8 — Son kontrol

- OKUBENI.md: başa klasör ağacı, her klasörün tek satırlık açıklaması ve `python run.py`; eski yapıya göre yazılmış
  komutlar (`python takip_onizleme.py`, "cloudflared'ı app.py'nin yanına koy") ve Dosyalar listesi güncellendi.
- claude.md: tasarım sistemi yolu `frontend/`; katman kuralları, `st.` kuralı, url_prefix yasağı, ETIKETCI_UCLARI, işçiler.
- Kökteki CHANGELOG.md: refactor özeti. Kökte gereksiz dosya yok; boş `core/` (yalnızca `__init__.py`) silinmedi.

## Refactor Adım 6 — Route'lar blueprint'lere, main() run.py'ye

- 106 route `backend/api/` altında 14 blueprint'e, WebIsler'in 6 ucu `api/egitim_pipeline.py`'ye taşındı. url_prefix yok:
  112 kuralın adresi ve yöntemleri aynı; endpoint adları `<blueprint>.<eski ad>` oldu, `ETIKETCI_UCLARI` buna göre güncellendi.
- WebIsler artık `globals()` değil açık `WebIslerBaglami` alır (CFG, KILIT, read_classes, gpu_mesgul).
- Route içindeki uzun hesaplar servise: `servisler/kalite/saglik.py`, `aciklama.aciklama_hesapla` / `kirpinti_jpeg`,
  `depolama.etiketler.etiket_yaz`.
- `main()` → `run.py` (seçenekler ve davranış aynı). `app.py` kısa başlatıcı: `python app.py ...` eskisi gibi çalışır;
  `import app` sunucuyu başlatmaz, `app.app` dışa verilir.

## Refactor Adım 5 — Yetki ve create_app

- Yetki kodu `backend/cekirdek/yetki.py`'ye taşındı (`ETIKETCI_UCLARI`, `CEREZ`, `CEREZ_OMRU`, `ERISIM_YOK_SAYFASI`,
  `kimlik_coz`, `yetki_kapisi`, `etiketci_mi`). `yerel_mi` ve yönetici anahtarı parametreyle verilir.
- `backend/__init__.py`: `create_app()` Flask nesnesini (ad `app`, kök proje kökü, `/static` → `frontend/`), yetki kapısını
  ve 404/500 işleyicilerini kurar; `app.py` `app = create_app()` kullanır. Route'lar değişmedi.
- CSRF/Origin kontrolü, etiketçi kısıtı ve tünelden anahtarsız erişimin 403'ü Adım 3 koduyla aynı sonucu verir.

## Refactor Adım 4 — app.py yardımcıları katmanlara dağıtıldı

- `app.py`'deki route olmayan 114 ad (fonksiyon ve sabit) içerikleri değiştirilmeden 27 yeni dosyaya taşındı: `backend/depolama/` (5 dosya),
  `backend/utils/` (`bbox`, `gpu`, `pencere`), `backend/servisler/ayarlar.py`, `servisler/etiketleme.py` ve
  `servisler/{aktif_ogrenme,egitim,video,model,veri,kalite,ekip}/` altında 17 yeni dosya; `COKME_KODLARI` →
  `cekirdek/config.py`. `app.py` 4522 → 2605 satır.
- `app.py`'de kalanlar: route'lar, yetki kodu (Adım 5), `main()`, `WebIsler` bağlamı, `WEB_ISLER`'a bağlı
  `gpu_mesgul()`, `sinif_liste_yaniti`, `sinif_hazir_mi` ve dört route sabiti (Adım 6).
- İmza değişiklikleri (davranış aynı): `utils.gpu.gpu_mesgul(...)` durumu parametre alır; `izleyici(mesgul)`,
  `oto_tetik(mesgul)`, `veri_seti_yukle(..., *, mesgul)`; `_sahi_calistir(..., log)`, `_model_indir_calistir(id, log)`.
- URL'ler, endpoint adları ve 90 parametresiz GET yanıtının gövdesi değişmedi.

## Refactor Adım 3 — Mevcut dosyalar backend/ altına

- Kökteki 25 Python modülü ve `core/logger.py` katmanlarına taşındı; kökte yalnızca `app.py` kaldı.
- İşçiler artık `python -u -m backend.isciler.<ad>` ile başlatılır (`cwd` = proje kökü, önceden de öyleydi).
- Web eğitim işçisi `python -m backend.servisler.egitim.web_egitim` ile başlatılır; proje kökü `PYTHONPATH`'e eklenir, `cwd` eskisi gibi verilmez.
- `/api/surum` yeni işçi dosya yollarını gösterir.
- Kılavuz sayfasındaki "Videodan kare çıkar" komutu: `python -m backend.servisler.video.kare_ayikla ...` (eski `python kare_ayikla.py` artık çalışmazdı).
- Komut satırı araçları modül yoluyla: `python -m backend.servisler.veri.veri_hazirla`, `python -m backend.servisler.video.kare_ayikla`.
- URL haritası ve endpoint adları değişmedi (112 kural).

## Refactor Adım 1 — Risksiz taşımalar

- `static/` → `frontend/`. Flask `static_folder=frontend`, `static_url_path="/static"`: tarayıcı adresleri (`/static/...`) aynı.
- Model ağırlıkları `weights/` altında. Düz model adı (`yolo11n.pt`) önce `weights/` altında aranır (`ortak.yerel_model`); yoksa Ultralytics'in eski davranışı korunur (çalışma klasöründe arar ya da indirir). İndirme yeri değişmedi: dosya çalışan sürecin geçerli klasörüne iner.
- Web eğitim işçisi: açık yol verilmiş ama dosya yoksa torch/ultralytics yüklenmeden "Model dosyası bulunamadı" hatası yazılır (önceden aynı hata, yükleme sonrası geliyordu; Windows'ta 10 sn'yi aşıyordu).
- Raporlar `docs/raporlar/`, notlar `docs/notlar/` (bozuk adlar `sıra1.txt`, `sıra2.txt` olarak düzeltildi), `sinif_sirasi_duzelt.py` `scripts/`, `duman_testi.py` ve `test_pipeline.py` `testler/` altında.
- URL haritası değişmedi (112 kural).

## v5.12.1 — 28 Ekim 2026 — Tema görsel kalitesi

- **Tema ve menü ayrıldı.** Tema yalnızca renk, yüzey ve yazıyı değiştirir. Menü konumu Ayarlar → Tema altında ayrı bir seçim: **Üstte** (varsayılan, her temada) / **Solda**. AI Studio Pro artık kendiliğinden sol menüye geçmez; v5.12'de sol menüyle açılan AI Studio Pro kullanıcıları üst menüyle açılır, isterse "Solda"yı seçer. Tercih `localStorage['etiketleyici_menu']`.
- Solda: tam sayfalarda 208 px yazılı + simgeli menü; Etiketleme'de 64 px simge şeridi (sekme adı ipucunda). 1100–1499 px'te sayfa içi "Bu sayfada" listesi gizlenir.
- Ayarlar → Tema yeniden düzenlendi: başlık + kısa açıklama üstte, altında tam genişlikte kartlar (4 / 2 / 1 sütun, container query). Kart önizlemeleri gerçek ekran görüntüleri (`static/tema-onizleme/*.jpg`); fareyle kartın üstüne gelince büyük önizleme.
- Tam sayfa başlığı küçüldü (üst boşluk 88 → 56 px, en büyük yazı 84 → 72 px). Ayarlar'daki üst kartlar en uzun kardeşinin boyuna uzamıyor. "Bu sayfada" listesi yalnızca 3+ bölümlü sayfalarda.
- AI Studio Pro: bölümler kenarlıksız, derinlik yüzey tonuyla; etiketleme tuvali kenardan kenara, yan paneller kutusuz liste; seçili kare mor çizgi + koyu mor zemin.
- Classic Dark: bölümler kutu yerine ince çizgiyle ayrılır; tek yazı tipi (IBM Plex Sans), ince başlık ağırlıkları; vurgu yalnızca ana eylem ve odakta.
- Spatial: zeminde renkli yumuşak alanlar; üst düzey bölümler gerçek buzlu cam (blur 24 px), iç içe yüzeyler bulanıklaştırmaz.
- Mission Control: bölümlerde ve tuvalde dört köşe hedef işareti; kayıt durumu (`#saveState`, `.dirty`) ve model durumu (`#modelOzet`, `.calisiyor`) için durum lambaları.
- Dört ölçülük satırlar (`.olculer`) 3+1 kırılmıyor: 4 sütun ya da 2×2.
- Backend değişmedi: app.py aynı, url_map 112 → 112.

## v5.12 — 28 Ekim 2026 — Dört tema

- Ayarlar → "Renk modu" seçicisi (Sistem/Koyu/Açık) yerine **Ayarlar → Tema** bölümü: AI Studio Pro (varsayılan), Classic Dark, Spatial, Mission Control. Kart tıklanınca tema hemen uygulanır.
- Tercih `localStorage['etiketleyici_tema']`'da saklanır. Eski `etiketleyici_mod` tercihi korunur: daha önce **Açık** seçen kullanıcı Spatial ile, Koyu ya da hiç seçmeyen AI Studio Pro ile açılır. "Sistemle aynı" (otomatik) seçeneği kalktı; her temanın kendi açık/koyu karakteri var.
- Üst menüdeki ay/güneş düğmesi artık Spatial ↔ AI Studio Pro arasında geçer.
- AI Studio Pro'da geniş ekranda (≥1100 px) ana sekmeler sol menüye taşınır. **Etiketleme sekmesinde menü üstte kalır**: görüntü tuvali diğer temalarla aynı genişliktedir (1440 px'te 890 px).
- AI Studio Pro, 1100–1499 px: sol menü varken sayfa içi bölüm listesi ("Bu sayfada") gizlenir; içerik sütunu 1440 px'te 1125 px (diğer temalar 1047 px).
- Spatial dışındaki temalarda glass-v58 bulanıklığı kapatılır.
- Backend değişmedi: app.py aynı, url_map 112 → 112 rota.

## v5.11 — 28 Ekim 2026

- Tampon açıklaması düzeltildi: etiketler korunur, ölçüm güvenilirliği için kareler eğitim dışında tutulur.
- Aktif öğrenme, seçili model ve sınıf sırasıyla uyumlu son tamamlanmış tam kare/aktif öğrenme modelinin best.pt ağırlıklarını kullanır. Parça boyutu değişimi ağırlıkları sıfırlamaz.
- Mevcut modelle etiket öner düğmesi: yeniden eğitim olmadan mevcut test/kalibrasyon/tahmin akışı. İşin başlangıç ağırlığı ve yeni tur davranışı ekranda görünür.

## v5.10 — 28 Ekim 2026

- Tam kare eğitim ve aktif öğrenme kayıtları ortak eğitim geçmişinde gösterilir. Yeniden açılışta pipeline sonucu diskten yüklenir.
- Son test metrikleri ile epoch doğrulama eğrileri ayrı etiketlenir; farklı test setleri arasında başarı sıralaması yapılmaz.
- Eğitim sonuçları: tamamlanan/hedef epoch, süre, veri bölünmesi, sınıf sonuçları ve altı gerçek CSV grafiği. Eski /rapor bağlantısı aynı uygulamaya döner.
- Geçmiş eğitim klasörü yeniden bağlanabilir. Yeni eğitimler model yanında egitim_sonucu.json saklar.
- Büyük yazılar, uyumlu metrik kartları ve gömülü video araçlarında okunabilir kontroller.


- Added Graphviz architecture diagram (docs/architecture.*). Docs only, no code changes.

- Fixed startup crash in static/index.html: setup dialog (#kurulum) moved before the main script so init() runs and images/labels load again.

- Behavior change: the test-set dialog no longer opens automatically on load. Use the "Test setini seç" notice button or "Şimdi eğit".

- Added Class Management panel (add / rename / color / delete-unused-last-class) with backups and used-class protection. YOLO txt format, labels and training pipeline unchanged. `/api/info` now also returns `renkler`.

- Fixed: returning to the Etiketleme tab now re-renders the image list, canvas and boxes (static/index.html `sayfaSec`). No backend/data change.

## v5.7 (2026-10-27)
- New design system for full-page tabs (Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar): large type, section rail that fills while scrolling, one-time section reveal, count-up numbers. Fonts are bundled locally (static/fonts, SIL OFL), so the app no longer loads Google Fonts.
- The 5 themes (default/glass/neo/cyber/material) are replaced by one design with light/dark/system mode (`data-mod`, localStorage `etiketleyici_mod`). Theme CSS files are kept but no longer loaded. The server `--theme` flag no longer overrides the user's choice.
- Video page rebuilt as 4 steps. Upload starts automatically on drop/select and shows progress. "Video Oluştur" removed (it did exactly what "Videoda göster" does). "Etiket Çıkar" renamed "Kareleri çıkar" (it extracts frames, not labels). Action buttons stay disabled until a video is loaded. "Video Araçları" tab merged into the Video page (old `?tab=videoarac` links redirect).
- Model page rebuilt: class distribution bars, one analysis view (coverage ring, metrics, next steps) instead of three buttons writing into one box, model list shows size/speed/VRAM and the active model.
- Embedded pages (video scan, video tools) load only when opened.
- `POST /api/sahi_tahmin` now starts a background job and returns 202; progress via `GET /api/sahi/durum`, cancel via `POST /api/sahi/iptal`.
- `POST /api/model_indir` now downloads in the background (202); status via `GET /api/model_indir/durum?id=`.
- Status polling (`/api/durum`) pauses while the browser tab is hidden.
- Labeling shortcuts only act on the Etiketleme tab. Q / Shift+Q toggle the left/right panel (the tooltip promised this, but the shortcut did not exist).


## v5.8
- Dataset oluşturma ve eğitim pipeline düğmeleri artık bağlı API'lere gider, durum/iptal çalışır.
- Dataset yalnızca kopyalanır; dolu/çakışan çıktı reddedilir ve kopyalama hatası açıkça bildirilir.
- Video/model aracı içeriği sekme içinde açılır; veri kaynağı seçimi ayrıca uygulanır.
- Eğitim metrikleri ve GPU telemetrisi canlı gösterilir; pipeline sonucu eğitim geçmişine eklenir.
# Arkadaşlar ve kalıcı tünel

İki davet yetkisi eklendi: inceleme bekleyen dosyalar onaylanmadan eğitim etiketlerine yazılmaz;
doğrudan yetki mevcut kayıt yolunu kullanır. Arkadaşlar model önerisi olmadan etiketsiz kareleri
görebilir. Kalıcı Cloudflare alan adı için `--public-url` eklendi.

# Videodan kare çıkar — 2026-11-05

- Video sekmesine Çeşitli seç, Bulanık ele, Tekrar at, Akıllı seç, Çelişenler ve Az sınıf eklendi.
- 1280 px ön küçültme, eğitim ölçeğine göre SAHI, Hızlı/Tam tarama, JSONL ve cache eklendi.
- Mevcut kare kayıt yordamı paylaşıldı; modelsiz kayıt onaylı boş etiket üretmez.
- Yeni seçim işi SAHI ile karşılıklı dışlanır; mevcut GPU kontrolü eğitim/video çakışmasını engeller.
- Sınıf sayımının zorla yenilemesi aynı dosyada değişen kutuları yeniden okur.
- Yeni bağımlılıklar isteğe bağlı; eski video etiketleme/dışa aktarma ve eğitim korunur.



## A2 — Aktif model her yerde (2026-11-06)
- Açık hazır model seçimi yeni turun ve eğitimsiz önerinin başlangıcıdır; başka eğitim ağırlığı aranmaz.
- Öneri modelinin kimlik/ad/SHA-256 kaydı ve eski öneri uyarısı eklendi; yenile mevcut ölçüm işini kullanır.
- Kendi modelini ekleme artık kütüphane API'sine gider; dosya yükleme ve çıkarım metası desteklenir, liste tazelenir.
- Altı bölümde ortak model rozeti; seçicide sınıf uyumsuzluğu; SAHI aktif seçimini iş başında çözer.
- İş sürerken seçilen yeni model, tamamlanan eğitim tarafından ezilmez.

## C4 — Seçim yöntemleri ve 100 → 100 deneyi (2026-11-06)

- TypiClust, ProbCover ve PPAL-DCUS veri seti kuyruğuna ve video kare seçimine eklendi. Eski aktif/rastgele dalları korunur.
- Eğitim işçisi job seed, isteğe bağlı save_period/lr kaydı, SPPF-GAP vektörleri ve U toplamı üretir.
- Kopya üzerinde, ortak başlangıç ve sabit test setiyle deney; yönetici uçları, CLI, iptal ve sonuç kayıtları eklendi.
- Ayrıntı ve gerçek ölçümler: [gece raporu](gece-raporu/07-secim-yontemleri-ve-deney.md).
## 2026-11-06 — D1: Sekmelerde ortak uyarı görünürlüğü
- Toast bildirimleri bütün sekmelerde görünür; boş etiketçi adı için açık uyarı gösterilir.

## 2026-11-06 — D1: Ham çıktı düğmesinin hazır olma durumu
- Kılavuzda ham analiz hazır değilse "Ham çıktı" düğmesi devre dışı görünür.

# Kare çıkarma metinleri

Yöntem kartlarındaki özel video örnekleri ve tekrarlanan notlar sadeleştirildi.
## 2026-11-06 — SAHI demo doğruluğu

Kare Çıkarma demosunda kutu sayısı yerine etiket eşleşmesi gösterilir. Normal ve SAHI sonuçları ayrı ölçülür; sınıf uyumsuzluğu belirtilir. SAHI açıklaması yanlış alarm ve parçalanma riskini anlatır.

## 2026-11-06 — Model kaynakları

Model seçicide eğitilmiş ve hazır modeller ayrıldı. Hazır veya sınıf uyumu eksik modeller için sade uyarı ve Model sekmesine geçiş eklendi.
## 2026-11-07 — Kare Çıkarma demoları
- Akıllı seç demosu nokta grafiği yerine adım adım küçük resimlerle anlatılır; hareket azaltma tercihi olanlarda adım düğmesi kullanılır.
- Çelişenler demosu büyük nesneye yakınlaşır ve ortadaki eksik kutuyu açıkça işaretler.

## 2026-11-07 — Isı haritasında varsayılan maske sayısı

- D-RISE benzeri ısı haritasının varsayılan maske sayısı 500'den 200'e indirildi. Etiketleme ekranından 500, 1000 veya 2000 maske seçilebilir; API'nin 10–2000 sınırı korunur.

# 2026-11-07 — SAHI açıklaması

Kare Çıkarma ve SAHI metinleri, parçalı tahminin ancak uygun eğitim ölçeğinde yardımcı olabileceğini açıklar. Ölçülmemiş kesin piksel örneği kaldırıldı; demo karşılaştırmasındaki doğru / yanlış / kaçırılan sayıları öne çıkarıldı.

# 2026-11-07 — Kök geçici dosya temizliği

Üç SAHI/tarayıcı ölçüm artığı kaldırıldı. Kilitli pytest geçici dizinleri ve bozuk Windows yol adları `.gitignore` kalıplarıyla dışlandı. Test geçici dizinleri sistemin `%TEMP%` yolunda tutuluyor.

## 2026-11-07 — L1: SAHI örneği genelleştirildi

- SAHI kullanım kartındaki drone örneği, her görüntü veri setine uygun uzak insan veya araç örneğiyle değiştirildi.

## 2026-11-07 — L2: Etiketleme üst çubuğu dar ekran düzeltmesi

- Dosya adı, ilerleme ve model özeti dar alanda üç noktayla kısalır; tam metin başlık ipucunda görünür. Kuyruk yöntemleri panel içinde yatay kaydırılır.

## 2026-11-07 — L3: Video veri yolu görünümü

- Video telemetrisindeki uzun klasör yolları kart içinde satıra kırılır; tam yol başlık ipucunda bulunur.
