## 2026-11-25 — `classes.png` adlı kare sınıf listesini (`classes.txt`) eziyordu
- **Belirti:** Görüntü klasöründe kök adı `classes` olan bir resim (`classes.png`, `Classes.jpg` ...) varken bu kare
  kaydedilince `classes.txt` içeriği YOLO satırlarıyla değişiyor, sınıf listesi "0 0.5 0.5 0.3 0.3" gibi bir satır
  oluyordu. Etiketçi de `POST /api/labels/classes.png` ile yapabiliyordu (bağımsız doğrulamada bulundu).
- **Neden:** Etiket dosyası resmin kök adından türetilir (`label_path`: `<kök>.txt`); kökü `classes` olan resmin etiket
  dosyası sınıf listesiyle aynı dosyadır. Okuyan taraflar `classes.txt`'yi adıyla atlıyordu, yazan taraf atlamıyordu.
- **Düzeltme:** `backend/depolama/goruntuler.py` — `sinif_dosyasiyla_cakisir(ad)`: böyle bir resim veri setinin karesi
  sayılmaz. `goruntu_adlari()` listeye almaz, `find_image()` 404 verir; böylece etiketi hiçbir uçtan okunup yazılamaz.
  Karşılaştırma harf büyüklüğünden bağımsızdır (Windows'ta `Classes.txt` = `classes.txt`).
- **Bağımsız doğrulamanın ilk turda bulduğu kalan yollar da kapatıldı:** (1) sınıf dosyası başka adla verilmiş ve etiket
  klasöründeyse (`--classes labels\sinif_listesi.txt`) aynı köklü resim de kare sayılmaz; (2) eski `durum.json`'da
  kalmış `classes.png` adı için "otomatik kabulü geri al" sınıf listesini silmez, videodan gelen kareleri geri alma
  onu taşımaz (`backend/api/aktif_ogrenme.py`, `backend/api/video_etiket.py`); (3) resim yükleme bu adlı dosyayı
  "hatalı" olarak geri çevirir ve nedenini yazar (`backend/api/etiketleme.py`), eskiden yükleyip listede göstermiyordu.
  İkinci turda bulunan son yol: özel ve uzun adlı sınıf dosyasına Windows kısa adıyla (`SINIF_~1.png`) ulaşılıyordu;
  dosyaya dokunan denetimler artık ada ek olarak etiket yolunun sınıf dosyasıyla aynı dosya olup olmadığına bakar.
- **Davranış değişikliği:** kökü `classes` olan resim artık kare listesinde görünmez. Etiketlemek için dosyanın adı
  değiştirilmelidir. Resim dosyasına dokunulmaz.
- **Test:** `testler/test_sinif_dosyasi_cakismasi.py` (21 test).

## 2026-11-25 — Kararsız test: `test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi`
- **Belirti:** Test, kod değişmeden kimi koşuda geçiyor kimi koşuda düşüyordu (tek başına 40 koşunun 22'sinde düştü).
- **Neden:** Test aynı dosyaya art arda aynı boyutta farklı içerik yazıyor (`b'b'` → `b'a'`). `O.dosya_ozeti` önbelleği
  yol + boyut + değişme zamanına bakar; Windows'ta art arda iki yazma çoğu kez aynı değişme zamanını alır (2000
  denemede 1913) ve eski özet döner. Ürün hatası değil: gerçek bir model dosyası aynı boyutta ve aynı zaman
  damgasıyla değiştirilmez.
- **Düzeltme (yalnız test):** ikinci yazmadan sonra dosyanın değişme zamanı açıkça 1 sn ileri alınır
  (`testler/test_a2_aktif_model.py`). Uygulama kodu değişmedi. Sonuç: 60 koşuda 0 düşme; tam takım 3 koşuda 478 geçti.
- **Bilinen sınır:** `dosya_ozeti` aynı boyutta ve aynı değişme zamanıyla değiştirilen dosyayı fark etmez (bilerek
  bırakıldı; özet her çağrıda yeniden hesaplanırsa büyük model dosyalarında yavaşlar).

## 2026-11-25 — Test seti onaylanınca sorulmadan otomatik eğitim başlıyordu
- **Belirti:** Hazır etiketli bir veri setinde (120 karenin hepsi etiketli) test seti penceresi onaylanınca — 0 kare
  seçilse bile — saniyeler içinde "tur 1, otomatik, 100 epoch" eğitimi başladı. Pencere eğitimden söz etmiyordu,
  kullanıcıya sorulmadı (Playwright ile 2/2).
- **Neden:** İzleyici 2 sn'de bir `oto_tetik` çalıştırır; tek engel test setinin onaylanmamış olmasıydı. Etiketli kare
  sayısı eşiği zaten geçmişse onay, eğitimi dolaylı olarak başlatıyordu. Aynı yan etki "veri bölümü" kaydında da vardı
  (o da `test_seti_uygula` çağırır).
- **Düzeltme:** `test_seti_uygula`: otomatik eğitim koşulları onay anında zaten sağlanıyorsa `oto_beklet = "test_onay"`
  yazılır (`.xml` içe aktarmadaki `ice_aktarma` beklemesiyle aynı düzenek). Eğitim sekmesi "Test seti onaylandı; otomatik
  eğitim onayını bekliyor" uyarısını ve var olan "Otomatik eğitimi sürdür" düğmesini gösterir. "Yeni tur eğit" ile elle
  başlatmak beklemeyi kaldırır. Onaysız durumdaki uyarı metni de "Eğitim, test seti onaylanmadan başlamaz" oldu. Koşullar sonradan (etiketledikçe) sağlanırsa otomatik eğitim eskisi gibi kendiliğinden
  başlar. Koşul tek yerde: `test_seti.oto_egitim_kosulu` (`tur.oto_tetik` de onu kullanır).
- **Değişmeyen:** pencere 0 kareyi kabul etmeye devam eder; bu belgelenmiş bir seçenektir ("0 = test seti yok, başarı
  ölçülmez").
- **Bilinen sınırlar (bağımsız doğrulama):** bekleme konduktan sonra koşul bozulup yeniden sağlanırsa eğitim
  kendiliğinden başlamaz, "sürdür" gerekir (zararsız yön). Otomatik eğitimi ayarlardan açmak ya da eşiği düşürmek, koşul
  hazırsa eskisi gibi sormadan başlatır. Bekleme sürerken bir ölçüm turu çökme koduyla biterse `is_kontrol` eğitim
  başlatabiliyor (bu düzeltmeden önce de vardı; yalnız sahte dönüş koduyla gözlendi).
- **Test:** `testler/test_test_onayi_egitim_baslatmaz.py` (8 test; bekletme olmadan 4'ü düşer). Playwright (Edge, 6 koşu):
  eski sürümde onaydan ~1 sn sonra eğitim başlıyor; yeni sürümde 20 sn başlamıyor, düğmeyle başlıyor.

## 2026-11-25 — `/api/acikla` etiketçiye test ve tampon karelerinin etiketini sızdırıyordu
- **Belirti:** Etiketçi bir havuz karesi için "neden bu sınıf?" açıklaması istediğinde yanıtta "Sonraki karede
  (k2.png) aynı yerde senin etiketinde nesne var" satırı dönüyordu; `k2.png` test karesiydi. Test karesinin kendisi
  için de sorulabiliyor, benzer örnekler arasında tampon karelerinin kutuları da geliyordu.
- **Neden:** Uç etiketçiye açık (`ETIKETCI_UCLARI`) ama rol denetimi yoktu; kare adını `find_image`'dan da geçirmiyordu.
  `aciklama_hesapla` komşu karelerin ve örnek karelerin rolüne bakmıyordu.
- **Düzeltme:** `backend/api/etiketleme.py` `acikla`: ad gerçek bir kare olmalı (404); etiketçi yalnız havuz karesi
  için sorabilir (403). `aciklama_hesapla(..., yalniz_havuz=True)`: etiketçi isteğinde komşu kare kanıtı ve benzer
  örnekler yalnız havuz karelerinden alınır (test, tampon ve etiketi başka resimle ortak kareler atlanır).
  Yöneticinin yanıtı değişmedi.
- **Güçlendirme (bağımsız doğrulamanın bulguları üzerine):** ilk sürümde boyut istatistiği (`ayrinti.boyut`: n, p10,
  p90, sıra) gizli karelerin kutularını da içeriyordu; ~115 istekle tek tek kutu boyutu geri çıkarılabiliyordu. Ayrıca
  başka etiketçinin etiketleri (kör ikinci etiketin birincisi dahil) komşu kanıtı ve örneklerle okunabiliyordu.
  Artık etiketçinin yanıtının tamamı yalnız kendi görebildiği karelerden hesaplanır (`_etiketci_gorur`: havuz, etiketi
  ortak değil ve etiketsiz / model önerili / kendi etiketlediği).
- **Test:** `testler/test_acikla_etiketci_korumasi.py` (12 test).

## 2026-11-25 — Etiketçi, aynı köklü ikinci resimle test karesinin etiketini okuyup ezebiliyordu
- **Belirti:** Klasörde aynı adlı, uzantısı farklı iki resim varsa (`ortak.png` test karesi + `ortak.jpg`; `Foto.png` +
  `foto.jpg` de), "doğrudan" yetkili etiketçi ikinci adla ortak etiket dosyasını (`ortak.txt`) okuyabiliyor ve
  ezebiliyordu. Başka etiketçinin karesi için de aynısı geçerliydi.
- **Neden:** Etiket dosyası kök addan türetilir (`label_path` → `<kök>.txt`); rol ve sahiplik kayıtları tam ada
  bakar. İkinci resim "sahipsiz havuz karesi" göründüğü için bütün denetimlerden geçiyordu.
- **Düzeltme:** `backend/depolama/goruntuler.py` `etiketi_ortak_mi(ad)` (kök, harf büyüklüğüne bakılmadan; görüntü
  listesiyle birlikte önbellekte). Etiketi başka resimle ortak olan kare etiketçiye açılmaz
  (`etiketci_kare_kontrol` → 403) ve etiketçinin listesinde görünmez (`/api/info`). Yönetici için değişiklik yok.
- **Güçlendirme (bağımsız doğrulamanın bulguları üzerine):** eş dosya klasöre doğrudan kopyalanınca 3 sn'lik liste
  önbelleği bayatken koruma devreye girmiyordu → erişim denetimi `etiketi_ortak_mi(ad, kesin=True)` ile klasöre
  doğrudan bakar. Eskiden kalmış sahiplik kaydı varsa `/api/etiketci_zip` ortak etiketi veriyordu → zip, havuz dışı ve
  etiketi ortak kareleri atlar. Eskiden kalmış inceleme kaydı ortak etikete onaylanamaz (409). Kök anahtarı
  (`etiket_koku`) bilerek geniştir (ı/I/i, ß/ss eşleşir): yanlış eşleşme yalnız o kareyi etiketçiye kapatır.
- **Maliyet:** 10.000 dosyalı klasörde etiketçinin etiket okuma/kaydetme isteği ~36-38 ms (klasör taraması);
  `/api/info` ~83 ms.
- **Test:** `testler/test_ayni_koklu_resim_korumasi.py` (11 test).

## 2026-11-25 — Etiketçi, kare adının harfini değiştirerek sahiplik ve test seti korumasını atlıyordu
- **Belirti:** "Doğrudan" yetkili uzak etiketçi `POST /api/labels/TEST.PNG` ile test karesinin (`test.png`) ve başka
  etiketçinin etiketini ezebiliyor, `GET` ile test kutularını okuyabiliyordu. Gerçek adla aynı istek 403 dönüyordu.
  Diskteki etiket dosyasının adı da değişiyordu (`Test.txt`), sahiplik tablosuna ikinci bir kayıt ekleniyordu.
- **Neden:** Windows dosya sistemi harfe duyarsızdır: `find_image` yalnız `p.exists()` baktığı için `TEST.PNG` aynı
  dosyayı buluyordu. Rol (`rol`), sahiplik (`depo.sahip`) ve inceleme kayıtları ise adı düz metin karşılaştırır;
  `TEST.PNG` listede olmadığı için "havuz, sahipsiz" sayılıyordu. Windows kısa (8.3) adı da aynı yolu açıyordu.
- **Düzeltme:** `backend/depolama/goruntuler.py` `find_image`: ad, klasör listesindeki adla harfi harfine aynı
  değilse 404. Önce 3 sn'lik liste önbelleğine, orada yoksa (yeni yüklenen kare) klasöre doğrudan bakılır. Kare adı
  alan bütün etiket/görüntü uçları `find_image`'dan geçtiği için tek yerde kapandı.
- **Test:** `testler/test_kare_adi_harf_korumasi.py` (9 test; eski kodla 8'i düşüyor). Bağımsız doğrulama:
  `..\gece_2026-11-25\ajan_raporlari\dogrulama_02_duzeltmeler.md`.

## 2026-11-25 — `pytest` gerçek tur geçmişini (`calisma/durum.json`) siliyordu
- **Belirti:** `python -m pytest testler` koşusundan sonra projenin gerçek `<proje>/calisma/durum.json` dosyası boş
  tur listesiyle yeniden yazılıyordu. `calisma/` gitignore'da olduğu için `git status` göstermiyordu.
- **Neden:** `test_sinif_yonetimi.py` fixture'ı gerçek `veri_seti_yukle()` çağırıyor; bu, izleyici iş parçacığını
  başlatıyor ve iş parçacığı süreç bitene kadar 2 sn'de bir çalışıyor. Fixture `CFG`'yi eski hâline (varsayılan:
  `calisma = <proje>/calisma`) döndürüyor ama `DURUM`'u ve izleyiciyi geri almıyor; izleyici testin boş `DURUM`'unu
  gerçek klasöre yazıyordu. (`docs/KNOWN_ISSUES.md`'de yalnız "FileNotFoundError uyarısı" olarak biliniyordu.)
- **Düzeltme (yalnız test tarafı, uygulama kodu değişmedi):** `testler/conftest.py`: (1) varsayılan çalışma klasörü,
  test modülleri toplanmadan önce (`pytest_sessionstart`) geçici klasöre çevrilir; (2) `CFG`'de `calisma` yoksa ya da
  `None` ise `calisma()` yedeği de geçici klasöre gider; (3) izleyici birim testlerinde başlatılmaz; (4) gerçek
  `durum.json` / `ayarlar.json` bir test sırasında değişirse o test, gerçek klasörün dosya izi oturum sonunda
  değişmişse takım hata verir. Kapsamadığı durum: testin gerçek yolu açıkça yazması; o da (4)'te yakalanır.
- **Test:** `testler/test_gercek_calisma_korumasi.py` (6 test).

## 2026-11-06 — A3: Model sekmesinde "Yenile" çalışmıyor görünüyordu
- **Belirti:** Kendi .pt dosyasını seçip "Yenile"ye basan kullanıcı hiçbir değişiklik görmedi; model listede çıkmadı.
- **Neden:** (1) `#istYenile` ve `#miaVeri` yalnızca `modelPanelYukle`'ye bağlıydı: etiket sayılarını ve analizi aynı veriyle
  yeniden çiziyor, model listesine (`AktifModel`, seçiciler, Hazır YOLO modelleri) hiç dokunmuyordu. (2) Dosya seçmek modeli
  eklemez; ekleme "Modeli kütüphaneye ekle" ile olur, Yenile seçilen dosyayı sessizce yok sayıyordu. (3) Düğme basıldığını
  hiç göstermiyordu; yanıt aynı sayılarla gelince ekran değişmiyordu. (4) `AktifModel.yukle()` yolda bir okuma varsa onun
  sözünü döndürüyordu; model eklendikten hemen sonra çağrılınca eklemeden önce başlamış okumanın eski listesi gelebiliyordu.
  (5) Eğitim geçmişi "Yenile" 6 sn'lik yoklama sürerken basılınca `store.busy` yüzünden sessizce hiçbir şey yapmıyordu.
- **Düzeltme:** Yenile üçünü birlikte tazeler (`modelSayfasiYenile`), seçili ama eklenmemiş .pt için uyarı verir;
  `AktifModel.yukle({ zorla: true })`; eğitim geçmişi zorla yüklemesi süren yüklemeyi bekleyip yeniden yükler; bütün bu
  düğmeler `dugmeIsle` ile geri bildirim verir.
- **Ek bulgu:** `model-secici.js` `rozetleriYaz`: `sahi` SAHI dışındaki rozetlerde `false` oluyordu ve `false?.dataset.aktif`
  TypeError atıyordu; ilk rozette döngü durduğu için `.model-rozet`ler boş kalıyordu (tarayıcı konsolunda her model
  okumasında hata). `sahi` artık `null`. Playwright ile sayfa hatası kalmadığı doğrulandı.
- **Test:** `testler/test_a3_dugme_geri_bildirim.py`.

## 2026-11-06 — B: Akıllı seçte SPPF vektörü alınamıyordu (Ultralytics 8.4)
- **Belirti:** Gerçek modelle `YoloVektorHook.al()` "Bu kare için YOLO omurga vektörü alınamadı" hatası.
- **Neden:** İlk `predict()` ağı kaynaştırıp `model.predictor.model` (AutoBackend) içine alır; çıkarım
  `predictor.model.model` üzerinden yapılır. Kanca `model.model`'deki SPPF'e takıldığı için hiç tetiklenmiyordu.
- **Düzeltme:** `kare_vektor._calisan_ag`: varsa `predictor.model.model`, yoksa `model.model`. Başka dalda yapılan
  düzeltmenin aynısı (birleştirmede çakışırsa tek sürüm kalmalı).
- **Test:** `test_kare_secim_is.py::test_yolo_hook_calisan_aga_baglanir`.

## 2026-11-06 — B: Model rozetleri SAHI dışındaki panellerde boş kalıyordu
- **Belirti:** Sayfa açılışında konsolda iki kez "Cannot read properties of undefined (reading 'aktif')"; Video,
  Kare Çıkarma vb. bölümlerin başındaki `.model-rozet` boş.
- **Neden:** `model-secici.js` `rozetleriYaz`: `sahi = id === 'panel-sahi' && …` SAHI dışında `false` verir;
  `false?.dataset` opsiyonel zincirde durmaz (yalnız null/undefined durur) ve `.aktif` okunurken hata atılır.
- **Düzeltme:** SAHI dışında `sahi = null`. Doğrulama: Playwright ile sayfa açılışında konsol hatası kalmadı.

## 2026-11-06 — A1: Videoda yanlış model ve sınıf eşlemesi
Pipeline eğitiminin best.pt çıktısı model kütüphanesine eklenmediği için kullanıcı hazır COCO yolov8n.pt dosyasını kendi modeli sanabiliyordu. Başarılı pipeline artık anlaşılır adla otomatik kaydedilir. Sınıflar yalnız adla eşlenir; hiç eşleşme yoksa video başlatma 400 döner. İndeksle yanlış sınıf atama kaldırıldı. Ortak çıkarım ve beş gerçek kare karşılaştırması: `gece-raporu/02-model-tahmin-hatasi.md`.

## Menüde sürüm hiç görünmüyordu: `/api/surum` her sayfa açılışında 404 (2026-11-06)

- **Belirti:** Bağımsız sayfaların üst menüsündeki sürüm alanı (`#menuSurum`) hep boştu.
- **Neden:** `/api/surum` ucu `api/takip.py` içindeydi; takip önizlemesi kaldırılırken dosya bütünüyle silindi ve uç
  da gitti. `frontend/ortak.js` her açılışta bu ucu çağırmaya devam etti; 404 `.catch(() => {})` ile yutulduğu için
  hata görünmedi.
- **Düzeltme:** Uç `api/sayfalar.py`'ye geri kondu (aynı adres, aynı `surum`/`kod_klasoru` alanları; takip işçisinin
  yolu artık yok).
- **Test:** `test_v514_tek_video_etiketleme.py::test_surum_ucu_takip_ile_birlikte_kaybolmadi`.

## Kendi best.pt'm "kayboldu", listede "Tur 6", "dış", "Eğitimsiz ölçüm" çıkıyor (v5.15)

- **Belirti:** Aktif model "yolo11m_1793171688/best.pt (dışarıdan)" iken bir gün "Tur 6 · yolo11m_1793171688/best.pt"
  oldu; kullanıcı kendi eğittiği modeli bulamadı. Listelerde "dış: …", "Eğitimsiz ölçüm: …", "(dışarıdan)" görünüyordu.
- **Neden:** Model kaybolmadı. "Eğitmeden etiket öner" modeli eğitmeden ölçer ve bunun için best.pt'nin birebir
  kopyasını `turlar/tur_N/egitim_dis/weights/` altına koyar. Bu kopya model listesine ikinci bir satır ("Tur 6 · …")
  olarak giriyordu; aynı dosya (sha256 özeti 10c40f1840519c06: Pipeline çıktısı, kütüphane kopyası ve tur 6 kopyası)
  iki satırda göründü, seçim 01:25'te listeden "Tur 6" satırına geçince ad değişti. "dış: X" eski sürümün ölçüm
  turu adıydı (durum.json'da kaldı); "(dışarıdan)" kütüphane modellerinin etiketiydi, oysa bu model uygulamanın
  kendi Pipeline'ında eğitilmişti.
- **Düzeltme:** `aktif._olcum_kopyalarini_birlestir`: ölçüm turunun kopyası bir kütüphane modeliyle içerik ve tahmin
  ayarları (tam kare, imgsz, ön küçültme) bakımından aynıysa tek satırda gösterilir; mAP uygulamanın sabit test
  setindeki ölçümüdür (`olcum: "test"`). Eski "Tur N" seçimi o satıra çözülür (`_bul`, `birlesen_turlar`); ayarlar
  farklıysa iki satır ayrı kalır. Kütüphane etiketi "kütüphane", grubu "Model kütüphanesi". Eğitim geçmişinde eski
  "dış: X" adı "Eğitimsiz ölçüm: X" gösterilir (durum.json'a dokunulmaz). Dosya özeti tek önbellekli yardımcıda:
  `utils/ortak.dosya_ozeti` (model_etiket'teki kopya kaldırıldı). Hiçbir dosya silinmedi ya da taşınmadı.
- **Test:** `test_v515_hata_taramasi.py` (+4).

## Eğitim geçmişi kendi eğitimini ("kendiPT") göstermiyor, yerine 25 sn'lik bir ölçümü açıyordu (v5.15)

- **Belirti:** "Son eğitim: kendiPT" kartta yazıyor ama listede yok; "İncelenen eğitim" olarak "Eğitimsiz ölçüm:
  yolo11m_1793171688/best.pt · Tamamlandı · Toplam işlem süresi 0 dk 25 sn" açılıyordu.
- **Neden 1:** Liste yalnızca best.pt'si diskte duran kayıtları gösteriyor. kendiPT (pipeline_1793167058888988600)
  modeli `Downloads\testt1\models\...\best.pt` olarak tutuyor; `testt1` taşınmış. Aynı dosyanın birebir kopyası
  model kütüphanesinde duruyordu (meta.json `kaynak` = tam o eski yol) ama geçmiş ona bakmıyordu.
- **Neden 2:** Dosyası duran tek kayıt, "Eğitmeden etiket öner" ölçümü (tur 6) idi. Ölçümler eğitim değildir ama
  panel onları listeliyor ve varsayılan olarak açıyordu; 25 sn o ölçümün süresiydi.
- **Düzeltme:** `egitim_gecmisi._kutuphane_kopyalari`: kayıttaki model yolu yoksa, kaynağı TAM o yol olan
  kütüphane kopyası kullanılır (tahminle eşleştirme yok); epoch grafiği results.csv yoksa kütüphanenin sakladığı
  mAP eğrisinden gelir. Bu kopya eğitim geçmişinden silinemez (`agirlik_sil` reddeder, düğme kapalı).
  Eğitim geçmişi paneli ölçüm kayıtlarını (`olcum`) hiç listelemez; "Toplam kayıt" da onları saymaz.
- **Test:** `test_v515_hata_taramasi.py` (+4).

## v5.15 hata taraması — ikinci tur

- **Kararsız test / veri klasörü değişince eski görüntü listesi.** `goruntu_adlari()` (3 sn) ve `etiketli_kume()`
  (2 sn) önbellekleri yalnızca zamana bakıyordu. Arka plan izleyicisi (2 sn'de bir, `st.KILIT` altında) listeyi
  eski klasörle tazeledikten hemen sonra klasör değişirse, yeni klasör için birkaç saniye eski klasörün listesi
  dönüyordu. Testlerde bu `test_yol_istekleri.py::test_veri_klasoru_bosluk_ve_turkce_karakterle_secilir`'i arada
  bir düşürüyordu (`9a32127` önbelleği test başında sıfırlamıştı ama izleyici yarışı açık kalmıştı); üretimde
  veri klasörü değiştirilince arayüz kısa süre eski görüntüleri gösterebiliyordu. **Düzeltme:** iki önbellek de
  klasörü (`yol`) saklar; klasör değişince süre dolmamış olsa da yeniden taranır (`_EGITIM_ONB` ile aynı desen).
- **Kütüphaneye eklerken açıkça verilen imgsz yok sayılıyordu.** Öncelik `args.yaml > verilen` yapılmıştı, çünkü
  `scripts/aktif_model_sec.py` her zaman `imgsz=640` gönderip gerçek 1280'i eziyordu. Kök sebep betikti: artık
  değer göndermiyor (`--imgsz` isteğe bağlı). `MK.ekle` yeniden `verilen > args.yaml > 640` sırasını kullanır;
  ikisi çelişirse `meta.imgsz_uyari` yazılır.
- **SAHI önizleme kutuları bellekte birikiyordu.** Bütün görüntülerin normal + SAHI + etiket kutuları analiz
  boyunca ve sonrasında `st.SAHI_IS["kutular"]`'da kalıyordu. **Düzeltme:** her görüntü yazılır yazılmaz
  `<çalışma>/sahi_onizleme/<zaman>.jsonl`'e gider; bellekte yalnızca satır ofsetleri kalır, önizleme ucu satırı
  diskten okur. Yeni analiz eski dosyayı siler. SAHI testi artık projenin `calisma/` klasörüne yazmıyor.
- **Yeniden adlandırma tarayıcının `prompt()` penceresiyle yapılıyordu.** Başlık artık yerinde düzenlenir
  (Enter/odaktan çıkma kaydeder, Esc vazgeçer); giriş kutusu başlıkla aynı boyutta, satırlar kaymaz. Düzenleme
  sürerken 6 sn'lik yoklama detayı yeniden çizmez.
- **Değişmeyen:** "sınıf uyarısı arayüze gitmiyor" bulgusu yanlıştı (`index.html` "Kullanılacak model" notunda
  gösteriliyor); düzeltilecek bir şey yok.
- **Test:** `testler/test_v515_hata_taramasi.py` (+3), `test_v515_sahi_detay.py` (önizleme diskte, dosya yoksa 410).

## v5.15 hata taraması: kod incelemesinde doğrulanan 7 hata

- **Eğitim turundan sonra model ön-etiketlemesi duruyordu.** `tahmin_aktif_modele_ait()` aktif modeli
  `son_basarili` ile içerik özetinden karşılaştırır. Tur bitince `son_basarili` yeni turun `best.pt`'sine
  geçiyor, açık seçim (`aktif_model.json`, ör. kütüphane modeli) ise eskide kalıyordu: etiketlenebilir kare 0,
  `/api/model_etiket` ve `/api/oto_kabul` hiçbir şey yazmadan `ok` dönüyor, M etiketleri yenilenmiyor, sonraki tur
  da yeni modelden değil eskisinden başlıyordu. **Düzeltme:** `tur._aktif_modeli_ilerlet` — açık seçim varken
  EĞİTİM turu bitince seçim o tura geçer (`m_etiketlerini_yenile()`'den önce). Ölçüm turu seçimi değiştirmez.
- **SAHI "önerilen birleştirme" kalabalığı tek kutu yapıyordu.** NMM büyüyen kutuyu kullanıcı eşiğiyle yeniden
  eşleştiriyordu; IOS'ta komşu kutular zincirleme yutuldu (8 kişi → 1 kutu). **Düzeltme:** ilk eşleşme standart
  eşikle, büyüme turları `NMM_BUYUME_ESIGI = 0,8` örtme ile (kenarda kesilen parçanın dikey dilimi ≈1, komşu ≈0,5).
- **best.pt silmede dosya kilidi 500 veriyordu.** Windows'ta açık dosyada `unlink` PermissionError atar; API onu
  "aktif model" dalında yakalayıp `aktif['ad']` okuyordu (aktif yoksa `None` → TypeError). **Düzeltme:**
  `agirlik_sil` kilidi açıklayıcı bir `OSError`'a çevirir; PermissionError yalnızca aktif model korumasıdır.
- **Bilerek parçalı ölçülen modelin turu her açılışta "geçersiz" işaretleniyordu.** v5.13 göçü bütün parçalı
  ölçüm turlarına bakıyordu. **Düzeltme:** yeni ölçüm turları `dis.olcum_surumu` damgası taşır; göç yalnızca
  damgasız (v5.12 dönemi) turlara uygulanır.
- **Bayat seçim kaydı yeni modeli ölçmeyi engelliyordu.** `tur_baslat`, başlangıç ağırlığı yoksa ölçüm (`dis`)
  turunu da reddediyordu; oysa ölçümde başlangıç ağırlığı kullanılmaz. **Düzeltme:** kontrol yalnızca eğitimde.
- **"Sonraki eğitime N kare kaldı" iptal edilen turdan sayıyordu.** Sayaç tur başlarken sıfırlanıyor, iptal/hata
  olunca geri alınmıyordu (tur 6: 841, iptal tur 7: 898 → "53 kaldı", eşik çoktan dolmuşken). **Düzeltme:**
  iptal/hata turunda sayaç son başarılı turun başlangıcına döner; otomatik eğitim `oto_beklet` ile beklemeye devam eder.
- **Hazır ağırlık seçimi `ayarlar.json`'a gereksiz kayıt yazıyordu.** Ayarlar kaydedildikten sonra `AKTIF.sec`
  aynı modeli yeniden yazıyordu; varsayılana eşit model kalıcı "elle değiştirildi" oluyordu. **Düzeltme:** yalnızca
  değer farklıysa yazılır.
- **Yan düzeltmeler:** `/api/durum` başına aktif model listesi bir kez eksik çıkarılır (`egitim_agirligi(okunan=)`);
  toplu ön-etiketlemede aktif model kontrolü kare başına değil bir kez yapılır; model seçicide eski yanıt yenisini
  ezmez (sıra numarası); aynı best.pt'nin üç farklı mAP50'si: kütüphane değeri "doğrulama mAP50" diye yazılır.
- **Arayüz:** `#bEgit`/`#bIptal` için ikinci (ölü) handler kaldırıldı; turlar tablosu `.tablo-kap` ile kendi içinde
  kayar; bölüm yüzdesi/tampon girdileri `<label>` içinde; hazır bölüm düğmelerinde `aria-pressed`.
- **Yanlış alarm:** "sinif_uyari arayüze hiç gitmiyor" bulgusu doğru değil (`index.html` "Kullanılacak model" notu).
  `model_kutuphane` imgsz önceliği ve SAHI önizleme belleği ilk anda bilinçli tasarım sanıldı; ikisi de
  "Hata taraması — ikinci tur" girdisinde düzeltildi.
- **Test:** `testler/test_v515_hata_taramasi.py` (12 test).

## Çalışma klasörü taşınınca eğitim kayıtları "dosyasız", ölçüm turu "son eğitim" görünüyordu (v5.15)

- **Belirti:** Eğitim geçmişinde "İncelenen eğitim: Eğitim kaydı bulunamadı" ve "9 kaydın best.pt dosyası diskte
  yok" yazıyordu, oysa tur 6'nın ağırlığı diskteydi. Özet kartı da "Son eğitim: Eğitimsiz ölçüm: … · 0 dk 25 sn"
  gösteriyordu; altında "Eğitimsiz ölçüm turları sayılmaz" yazarken.
- **Neden 1:** `durum.json` tur ağırlığını mutlak yol olarak saklar (`…\Downloads\testt3_calisma\turlar\…`).
  Kullanıcı veri ve çalışma klasörünü `…\Projeler\YOLOVeri\Surumler\` altına taşıyınca yollar eski yeri gösterdi;
  `_kayit()` yalnızca yol boşken tur klasöründe arıyordu, bu yüzden var olan dosya "yok" sayıldı.
- **Neden 2:** Ölçüm turu yalnızca tur klasöründeki `is.json`'daki `dis_model` ile tanınıyordu. Tur 6'nın
  `is.json`'u sonradan başka bir işle ezilmişti (klasörde `egitim0/` ve `veri.yaml` de var); `durum.json`'daki
  tur kaydı ise `dis` taşıyordu. `ozet()` onu gerçek eğitim saydı ve "son eğitim" yaptı.
- **Düzeltme:** `egitim_gecmisi._tasinmis_yol()`: kayıttaki yol yoksa, yolun tur klasör adından sonraki kuyruğu
  bugünkü tur klasöründe aranır; bulunamazsa kayıt aynen kalır (uydurma eşleşme yok). `olcum` artık
  `is.json`'daki `dis_model` **ya da** tur kaydındaki `dis` ile belirlenir.
- **Kapsam dışı:** Eğitim Pipeline çıktısı çalışma klasörünün dışında olduğu için (`…\Downloads\testt1\models\…`)
  taşınınca otomatik bulunamaz; "Geçmiş eğitimi bul" ile yeni yer bir kez bağlanır (bkz. KNOWN_ISSUES).
- **Test:** `test_tasinan_calisma_klasorunde_tur_agirligi_bulunur`, `test_tasinmis_yol_bulunamazsa_kayit_aynen_kalir`,
  `test_olcum_turu_is_json_ezilse_de_ozetten_dusar`.

## Eğitim geçmişi kartları "0 kayıt / Son eğitim Henüz yok" diyordu (v5.15)

- **Belirti:** Eğitim sayfasında üstteki özet kartları "Tamamlanan eğitim 0 · Toplam kayıt 0 · Son eğitim
  Henüz yok · Son eğitim süresi Kayıt yok" gösteriyor, ama aynı sayfadaki "Eğitim Pipeline" satırı
  "Tamamlandı · 1 sa 17 dk 35 sn · mAP50 %95,1", tur tablosu da 7 tur listeliyordu. Kartların hemen altında
  "Dosyasız kayıtları da göster (9)" yazması, "Toplam kayıt 0" ile açıkça çelişiyordu.
- **Neden:** Kartlar `egitim-sonuclari.js` içinde **filtreli** listeden (`list` = yalnızca `model_mevcut`,
  yani best.pt'si diskte duran kayıtlar) sayılıyordu. Sayfanın geri kalanı (Pipeline özeti, "Son model")
  sunucunun `egitim_gecmisi.ozet()` çıktısını kullanır; o bütün kayıtları sayar. Kullanıcının durumunda
  turların hepsi ölçüm/hata/iptal olduğu için hiçbir turda best.pt üretilmemiş, pipeline modelinin yolu da
  eski veri klasörünü (`…\testt1\models\…`) gösteriyordu: 9 kayıt da filtreden düşüp kartlar sıfırlandı.
  Aynı sayfada iki ayrı "geçmiş özeti" hesabı vardı; biri dosya varlığına, diğeri kayıtlara bakıyordu.
- **Düzeltme:** Kartlar artık `/api/egitimler` yanıtındaki `ozet` alanını kullanıyor (sunucuyla aynı hesap):
  "Tamamlanan eğitim" eğitimsiz ölçüm turlarını saymaz, "Son eğitim" son gerçek eğitimdir. Dosyası diskte
  olmayan kayıt sayısı "Toplam kayıt" kartının altında yazıyor. Aşağıdaki liste/detay eskisi gibi filtreli
  kalır (kullanıcı orada elindeki modelleri görmek istiyor); yenileme damgası tam listeden üretildiği için
  gizlenen bir kayıt değişince kartlar da tazelenir.
- **Test:** `testler/test_v510_egitim_gecmisi.py`, `testler/test_v58_web_egitim.py` (22 test) ve tam takım
  (223 test) geçiyor; `ozet()` davranışı değişmedi, yalnızca arayüz onu kullanıyor.

## SAHI: Türkçe karakterli yollar ve görüntünün yanına yazılan geçici parçalar (v5.15)

- **Belirti:** `cv2.imread` Windows'ta ASCII olmayan yollarda `None` döner; SAHI motoru böyle bir görüntüyü
  "okunamadı" sayıyordu. Ayrıca her parça görüntünün yanına `.<ad>_sahi_tile_x_y.jpg` olarak yazılıp siliniyordu:
  yavaştı, salt okunur klasörde parçalar atlanıyordu, analiz yarıda kesilirse gizli dosyalar kalıyor ve sonraki
  klasör taramasına giriyordu.
- **Düzeltme:** `sahi_engine.goruntu_oku` (`np.fromfile + imdecode`); parçalar bellekten, 8'li gruplar hâlinde
  `model.predict`'e veriliyor; klasör taraması `.` ile başlayan dosyaları atlıyor.
- **Test:** `test_turkce_karakterli_yol_okunur`, `test_parca_kenarindaki_nesne_...` (diske dosya yazılmadığını da sınar).

## Seçili tam kare model "Eğitmeden etiket öner"de parçalı çalışıyordu (çim = %92 insan, mAP50 0,95 → 0,51)

- **Belirti:** Eğitim Pipeline'da %95 mAP50 alan `best.pt` aktif model seçilip "Eğitmeden etiket öner" denince
  aynı model aktif öğrenme test setinde 0,51 ölçülüyordu (insan 0,18). Öneriler boş çime yüksek güvenle "insan"
  diyor, gerçek insanları kaçırıyordu. Bu turlar "(dış)" / "dış: …" adıyla listelere ve "4 eğitim" sayısına
  giriyor, Model sayfasındaki "Son eğitilen model" gerçek eğitimin yerine bu bozuk ölçümü gösteriyordu.
- **Neden:** v5.12'de `egitim_baslangici()` seçili modelin tahmin biçimini ön küçültme genişliğinden çıkarıyordu:
  `tam_kare = bool(genislik)`. Pipeline modeli ön küçültmesiz (genislik 0) ama **tam kareyle** eğitilir; bu
  yüzden `tam_kare=False` oldu ve işçi `parcali_tahmin()` ile 4K kareyi 640 px parçalara bölerek tahmin etti.
  Model nesneleri eğitimde gördüğünden ~6 kat büyük gördü: doku ve gölgeler insan sanıldı, gerçek insanlar
  kaçtı. Kalibrasyon da bu bozuk çıktıya göre yapıldı.
- **Düzeltme:** `aktif.secenekler()` her modele açık `tam_kare` alanı veriyor (kütüphane: varsayılan evet;
  tur: `dis.tam_kare`; hazır: hayır). `egitim_baslangici()` bu alanı kullanıyor, tam karede imgsz varsayılanı
  640. Ölçüm turları (`dis_model`) eğitim geçmişinde `olcum: true` ile işaretleniyor ve `ozet()` onları
  "tamamlanan eğitim" / "son eğitilen model" saymıyor; adları "Eğitimsiz ölçüm: …", tabloda "(ölçüm)".
  Model kütüphanesine eklerken eğitimin `args.yaml` imgsz'si elle yazılan değerden önce geliyor.
  Hazır modeller listesindeki "Aktif" rozeti artık gerçekten seçili modele bakıyor.
- **Not:** Videoda tarama (`isciler/video_etiket.py`) zaten tam kare çalışıyordu; aynı modelle doğrulama işinde
  30 karede 218 doğru insan kutusu bulundu. Eski bozuk ölçüm turları geçmişte kalır; "Eğitmeden etiket öner"
  yeniden çalıştırılınca öneriler ve kalibrasyon doğru modla yenilenir.
- **Testler:** `testler/test_v513_tam_kare_olcum.py`.

## Seçilen model her yerde geçerli değildi ("ben bir model seçiyorum, uygulama başka pt'ler buluyor")

- **Belirti:** Kullanıcı aktif model olarak bir tur modeli seçiyor, ama eğitim/etiket önerisi başka bir
  `best.pt` ile başlıyordu. Ekranlardaki ölçümler de çelişiyordu: Eğitim Pipeline kartı %95 mAP50 gösterirken
  aktif öğrenme durumu 0,51 yazıyordu — ikisi farklı modele ait olduğu hiçbir yerde yazmıyordu.
- **Neden:** `aktif.egitim_agirligi()` yalnızca `kaynak == "kutuphane"` seçimlerini kabul ediyordu. Tur ya da
  hazır ağırlık seçildiğinde `None` dönüyor, `egitim_baslangici()` de kendi uyumluluk aramasına geçip
  `egitim_kayitlari()` içinde bulduğu **son uyumlu** ağırlığı kullanıyordu. Kısıt bilinçliydi (sınıf listesi
  değişmişken yanlış ağırlıkla eğitim başlamasın diye), ama kullanıcının açık seçimini sessizce eziyordu.
- **Düzeltme:** `EGITILMIS_KAYNAKLAR = ("tur", "kutuphane")`; seçim varsa arama hiç çalışmıyor. Sınıf listesi
  tutmuyorsa model gene kullanılıyor, ama `sinif_uyari` ile arayüzde yazılıyor — sessiz değişim yerine görünür
  uyarı. Hiç seçim yapılmamışken (`varsayilan: True`) eski otomatik davranış korundu.
- **İkinci neden (karıştıran ağırlıklar):** eski eğitimlerin `best.pt` dosyaları diskte durdukça aramaya
  takılmaya devam ediyordu. `POST /api/egitim/<id>/agirlik/sil` ile o dosya tek tek silinebiliyor; eğitim kaydı,
  grafikleri ve raporu kalıyor.
- **Testler:** `testler/test_v512_tek_model.py`.

## Model > "Modelle video tarama" (ve Video > "Video kesme") yerleşimi bozuktu

- **Belirti:** Bölüme kaydırınca başlık ve açıklama formun üstüne biniyordu; form ~410 px dar bir sütuna sıkışıyordu;
  zaman şeridi lejantı "model buldudoldurulduyok" diye birleşik görünüyordu.
- **Neden 1 (üst üste binme):** `tasarim.css` geniş ekranda (>1280 px) `.blok-bas`'ı `position: sticky` yapar; normalde
  başlık kendi sol sütunundadır. Bu iki bölüm `glass-v58.css`'te `:has()` ile tek sütuna zorlanmıştı ama başlık yapışkan
  kaldı: aynı sütunda, ~1600 px'lik form kaydırılırken üstünde sabit duruyordu.
- **Neden 2 (dar sütun):** Gömülü sayfa Shadow DOM'a `ortak.css`'i de yükler. Oradaki bağımsız sayfa düzeni
  `main.duzen { grid-template-columns: minmax(330px, 410px) 1fr; max-width: 1260px; padding: … }`, gömülü betiğin kendi
  `.duzen` kuralından daha özgül olduğu için kazanıyordu; ayrıca sütun geçişi pencere genişliğine bağlıydı.
- **Neden 3 (lejant):** lejant stili yalnızca `body.arac .lejant` altındaydı; gölgede `body.arac` yok.
- **Düzeltme:** iki bölüm `class="blok tek-sutun"`: tek sütun, başlık normal akışta (`tasarim.css`); `:has()` kuralı
  kaldırıldı. `arac-gomulu.css`: `:host` kapsayıcı sorgusu (`container-type: inline-size`), `:host main.duzen` ile
  ortak.css'ten özgül düzen: dar bölümde tek sütun, ≥1100 px bölümde form + durum iki sütun; lejant kuralları.
  Bağımsız sayfalar (`/video-etiketle`, `/video-araclari`) `arac-gomulu.css` yüklemediği için değişmedi.

## Refactor sonrası — "Failed to fetch" (Video → Yolu aç, Veri kaynağı → Bu klasörleri kullan)

- **Belirti:** İki düğme "Failed to fetch" gösterdi.
- **İnceleme:** Bu proje klasöründen başlatılan gerçek sunucuda (`run.py`) iki istek HTTP düzeyinde ve headless Chrome'da
  (CDP ile Network/Console kaydı) yeniden üretildi: `POST /api/video/yol` (boşluklu ve Türkçe karakterli yolda kısa
  video) ve `POST /api/veri_seti/sec` (`{"mod": "ayni", "yol": ...}`; geçici klasör ve testt3) — ikisi de 200, JSON
  geçerli, sunucu ayakta. Olay günlüğünde python çökmesi yok; kodda sunucuyu kapatan yol yok. "Failed to fetch"
  yalnızca sunucu çalışmıyorken yeniden üretilebildi (`net::ERR_CONNECTION_REFUSED`): istek anında sayfanın bağlı
  olduğu sunucu yoktu (kapanmış / yeniden başlatılmış / başka port). Kodda bu belirtiyi üreten bir hata bulunamadı.
- **Düzeltme (teşhis edilebilirlik):** `api()` yardımcıları (index.html ve 5 bağımsız sayfa/inline betik) bağlantı
  hatasını ("Sunucuya ulaşılamadı (URL) …"), HTTP hatasını (sunucunun mesajı / "Sunucu hatası (kod)") ve JSON olmayan
  yanıtı ayrı bildirir. Önceden bağlantı hatası çıplak "Failed to fetch" idi; JSON olmayan başarılı yanıt sessizce `{}`
  oluyordu.

## Refactor sonrası — video_etiket.isle(): tanımsız `job` (NameError)

- **Belirti:** Takip kapalı "videoda göster" işinde, etiket dosyası (`<önek>_fNNNNNN.txt`) olan ilk karede iş
  `NameError: name 'job' is not defined` ile düşüyordu (refactor öncesinden; "Failed to fetch" ile ilgisi yok: işçi ayrı
  süreçtir, sunucuyu etkilemez).
- **Neden:** `isle()` sınıf listesini çağıranın değişkeni `job`'dan okuyordu; `isle()` içinde böyle bir ad yok.
- **Düzeltme:** liste ayar sözlüğünden (`a["siniflar"]`; `videoda_goster()` oraya koyuyor). Test:
  `test_takip_kapali_kullanici_etiketlerini_cizer`.

## v5.12.1 — Ayarlar'da sayfanın kendisi kayıyordu (üst bar ekrandan çıkıyordu)

- **Belirti:** AI Studio Pro ve Classic Dark'ta Ayarlar → Tema'ya kaydırınca `<html>` 110 px kayıyor, üst bar görünmez oluyordu (`documentElement.scrollHeight` pencereden 40–973 px uzun).
- **Neden:** Tema seçicideki görünmez `<legend class="gorunmez">` `position: absolute` idi ve kaydırılan `<aside>` içinde konumlu atası yoktu. Kapsayıcı blok belgenin kendisi olunca öğe `<aside>`'ın kırpmasından kaçıp belgeyi uzattı; `scrollIntoView` ("Bu sayfada" bağlantıları da kullanır) bu yüzden `<html>`'i kaydırdı. Spatial'da `backdrop-filter`, Mission Control'de `position: relative` tesadüfen kapsayıcı blok oluşturduğu için orada görünmedi.
- **Düzeltme:** `.tema-bolumu`, `.tema-secici`, `.menu-secici` `position: relative`. Ölçüm: 208 ölçümün hiçbirinde `<html>` kaymıyor.

## v5.12.1 — Önceden var olan taşmalar (tema öncesinden)

- **Kılavuz sayfası 214–476 px yatay taşıyordu:** `.komut` grid öğesi varsayılan `min-width: auto` yüzünden en uzun `<pre>` satırına göre genişliyor, `<pre>`'nin `overflow-x: auto`'su hiç devreye girmiyordu. `min-width: 0` eklendi.
- **Etiketleme yan panelinde uzun klasör yolu ekran dışına çıkıyordu:** `#panel-etiketleme { overflow-wrap: anywhere }`.
- **Eğitim → veri bölünmesi tablosu mobilde kutusundan 47 px genişti** (Mission Control'ün eş aralıklı rakamlarıyla ekranı 2 px taşırıyordu): `#mdBolum { overflow-x: auto }`.
- **"Link oluştur" düğmesi iki satıra bölünüyordu:** `#ekipEkle { flex: none; white-space: nowrap }`.
- **Dört ölçülük satırda sonuncusu tek başına alt satıra düşüyordu** (auto-fit 3+1): `.olculer` dört öğede 4 sütun / 2×2.
- **AI Studio Pro'da seçili kare listede okunmuyordu** (v5.12.1 geliştirmesi sırasında): ortak `:is()` listesindeki `.item.cur .yildiz b` seçicisi özgüllüğü yükseltip tema kuralını eziyordu; tema kuralı `#list` ile kapsandı.

## v5.12 — AI Studio Pro sol menüsü çalışma alanını daraltıyordu

- **Belirti:** AI Studio Pro'da Etiketleme tuvali 1440 px ekranda ~690 px, diğer temalarda 890–910 px. Model ve Eğitim sayfalarında model satırları kırılıyordu ("YOLO11n (nano)", "~2 GB VRAM" iki satıra bölünüyordu).
- **Neden:** Sol menü kuralı (`temalar.css`, `min-width: 1100px`) bütün sekmelerde açıktı ve 200 px sütun alıyordu. Etiketleme ızgarasında sol liste (230 px) ve sağ panel (300 px) sabit olduğundan kaybın hepsi tuvalden çıkıyordu. Tam sayfa sekmelerde ise sayfanın kendi bölüm listesi (220 px) de durduğu için iki sol menü üst üste geliyordu.
- **Düzeltme:** Sol menü artık yalnızca `body[data-sekme]:not([data-sekme="etiketleme"])` için geçerli. 1100–1499 px arasında AI Studio Pro bölüm listesini gizliyor. Ölçülen: tuval 1440 px'te 890 px (temasız taban değerle aynı), içerik sütunu 1125 px.
- **Ayrıca:** Spatial'da seçili tema kartının vurgu kenarı kayboluyordu. Kimlik seçici içeren bir `:is()` listesi özgüllüğü yükseltip `.tema-kart:has(input:checked)` kuralını eziyordu; `.tema-kart` ayrı bir kurala alındı.

## v5.11 — Aktif öğrenme başlangıç ağırlığı

Önceki seçim yalnız DURUM.son_basarili kaydına bakıyor, parça boyutu değişince veya tam kare pipeline modeli kullanıldığında başlangıç modeline dönüyordu. Ortak eğitim geçmişindeki uyumlu mevcut ağırlıklar artık seçilir. Seçili model, sınıflar ve sınıf sırası korunur; eğitim işçisi gerçek model sınıflarını da doğrular. Yeni tur epoch sayacı yeniden başlar; bu checkpoint ağırlıklarıyla yeni optimizasyon turudur, optimizer/yarım epoch resume değildir.

## v5.10 — Tamamlanmış eğitim görünmüyordu

Kök neden: özet ve CSV yalnız aktif öğrenmenin durum.json/turlar kayıtlarını okuyordu; pipeline web_isler ve çıktı/models altında ayrı kayıt tutuyordu. Bellekteki iş kaydı uygulama kapanınca kayboluyordu. Ortak egitim_gecmisi okuyucusu ve diskten durum kurtarma eklendi. Sıfır metrikler korunur; BOM okunur; örnek sonuc.json gerçek eğitim sayılmaz; aynı model yolu iki kez sayılmaz. CSV varsa tamamlanan epoch kaynağı CSV'dir. /rapor artık yeni eğitim ekranına yönlenir.


## Images and YOLO labels not visible (static/index.html)
- Symptom: empty image list, no image on canvas, no boxes; dataset, `/api/info`, `/api/image/*` and `/api/labels/*` were all fine (HTTP 200, correct data).
- Root cause: the "Veri Seti Seç" dialog markup (`#kurulum`) was placed after the main `</script>`. The inline script runs while the page is parsed, so `$('#kurulumSec').onclick = ...` hit `null` and threw `TypeError: Cannot set properties of null`. The script aborted before `resize(); init()`, so `bilgiYukle()` never ran and `S.images` stayed empty. Earlier cache/list-refresh fixes could not help because the data-loading code never executed.
- Fix: moved the `#kurulum` dialog markup above the main `<script>`. No logic changed.
- Verified: headless Chrome (CDP) shows 968 images loaded, selected labeled image renders (640x360 preview) with 7 boxes, no JS exceptions.

## Test-set dialog auto-opened and blocked shortcuts (static/index.html)
- Symptom: on a dataset without a confirmed test set, "Test seti kaç kare olsun?" opened by itself; while any `<dialog>` is open the global keydown handler returns early, so Delete / Ctrl+Z / Ctrl+S did nothing and the app looked broken.
- Root cause: `mdGuncelle()` auto-called `testSor(false)` once per page load when `!test_onay`.
- Fix: removed the auto-open. The existing yellow notice ("Test seti henüz onaylanmadı" + "Test setini seç" button) and the "Şimdi eğit" button still open the same dialog on demand.
- Verified (headless Chrome, scratch copy of dataset): no dialog on fresh dataset; Delete, Ctrl+Z, Ctrl+Y, Ctrl+S work; notice button opens the dialog.

## Etiketleme view not restored after visiting another tab (static/index.html)
- Symptom: after Etiketleme → Eğitim/Rapor/Kılavuz/Ayarlar → Etiketleme, the image list looked empty and the canvas/boxes were blank.
- Root cause: tabs are panels in one SPA; leaving Etiketleme sets `#sol` and `#stage` to `display:none`. While hidden, canvas size/`fit()` are computed from a 0x0 rect (and the list scroll offset is lost), and `sayfaSec('etiketleme')` only toggled classes, so nothing re-measured or re-rendered on return. `S.images`/`S.idx`/labels were never lost (verified: `/api/info` 968 images, 967 labeled).
- Fix: `sayfaSec()` now, on entering Etiketleme with loaded images, runs `renderList(true); resize(); fit(); renderBoxes();` in `requestAnimationFrame` (after layout). No data reload, no `location.reload()`.
- Follow-up (headless Chrome/CDP trace, 2nd report): in-page tab switches (Eğitim/Rapor/Kılavuz/Ayarlar and back, real menu clicks) never call `bilgiYukle`/`listeKur`/`klasorDegistiMi`; `S.images`=968, `S.order`, `S.idx`, `S.liste`, `#list .item` count and boxes were identical before/after. Only reproducible defect: opening with `?tab=egitim` leaves canvas 0x0 until `resize()` (the fix above repairs that). A full reload (`/rapor` -> `/`) restores the saved list. Fresh profile with no saved `etiketleyici_liste` opens ETİKETSİZ = 1 item (967 of 968 are labeled), which looks like a "vanished" list. The user-reported empty list is NOT reproduced; cause unconfirmed.

## Hiding the side panels did not enlarge the canvas (static/index.html)
- Symptom: after hiding the left/right panel, the canvas stayed the same size and an empty column remained.
- Root cause: the collapse rules set `grid-template-columns` on `body`, but the 3-column grid is `#sayfaGovde` (body is a flex column), so the 230/300 px tracks never changed. The canvas was also re-measured once after 100 ms while the transition lasts 250 ms.
- Fix: rules target `#sayfaGovde:not(.tam)`; a ResizeObserver on `#stage` re-measures every frame and fits once on `transitionend`.
- Side effect fixed: `body.sag-kapali aside { width: 0 }` also applied on full-page tabs, so with the right panel hidden the Video/Model pages were blank.
- Verified (headless Chromium): canvas 1390 → 1620 (left hidden) → 1920 px (both hidden); Q / Shift+Q restore it.

## SAHI analysis and model download froze the page (app.py)
- Root cause: `/api/sahi_tahmin` processed a whole folder inside one request; `/api/model_indir` blocked until the download finished; `/api/sahi/girdi_sec` opened tkinter in a Flask worker thread (Tk is not thread-safe; on Windows this can hang or crash). The folder picker already used a subprocess, SAHI did not.
- Fix: background threads with progress/cancel endpoints; SAHI pickers use the subprocess helpers (`_klasor_penceresi`, new `_dosya_penceresi`).
- Measured: `/api/durum` takes ~17 ms with 1200 images on Linux, so the 2 s polling alone is not the freeze cause; it now pauses when the browser tab is hidden.

## Labeling shortcuts fired on other tabs (static/index.html)
- Symptom: pressing D/A on the Video or Model page changed the hidden frame; Delete removed a box that was not visible.
- Root cause: the window keydown handler had no tab check.
- Fix: it returns early unless the active tab is Etiketleme.

## Eğitim tab layout (static/index.html)
- The page header `div.sayfa-bas` was never closed, so all sections were inside the header. Closed it; removed the stray `</div>`.


## v5.8 — eğitim/dataset düğmeleri 404
- Kök neden: `static/index.html` iki API yoluna istek yapıyor, `app.py` bunları tanımlamıyordu. Klasör içeriği bu hatayı oluşturamazdı.
- Çözüm: `web_egitim.py` ile uç noktalar, iş durumu ve iptal eklendi; geçersiz yol 400 ile açıklanıyor.
- Dataset kopyalamadaki hata artık sessizce başarı raporu üretmiyor. Eğitim pipeline'ında test ölçümü başarısızlığı başarı olarak sunulmuyor.
# Arkadaş ekranında boş model kuyruğu

Etiketçi arayüzü kategori düğmelerini gizliyor ve listeyi yalnızca `oneri` olarak sabitliyordu.
Model henüz yoksa sunucu uygun etiketsiz kareler gönderse bile arkadaş onları açamıyordu.
Kategori seçimi açıldı ve başlangıç listesi eldeki karelere göre seçiliyor; test onayı ve
kare ayırma kuralları korunuyor.

# Kare seçiminde güncel sınıf sayımı — 2026-11-05

`sinif_sayim(zorla=True)` önbellek dönüşünü atlasa da aynı dosya kümesindeki değişen içerikleri saymıyordu.
Zorlanmış çağrıda etiket listesi yenilenip histogram baştan hesaplanır. Az sınıf yeni iş başlangıcında bu
yolu kullanır. Regresyon: aynı dosyadaki insan kutusu taşıta çevrildiğinde sayımların yenilenmesi.



## A2 — Seçim ile çalışan ağırlığın ayrılması (2026-11-06)
Belirti: hazır model seçilmesine rağmen yeni tur eski bir eğitim çıktısından başlayabiliyordu. Neden: hazır ağırlık köprüsü ayarları güncelliyor, fakat başlangıç çözümü önce eğitim geçmişini arıyordu. Düzeltme: açık hazır seçim önce döndürülür.
Belirti: etiket ekranında yeni model seçilmişken önceki modelin kutuları sessizce görünüyordu. Düzeltme: tahmin modelinin SHA-256 kaydı, durum alanı ve mevcut işe bağlı yenileme uyarısı.
Belirti: kendi modelini ekleme metni kütüphane diyordu fakat düğme `/api/dis_model` ölçüm turunu açıyordu. Düzeltme: `/api/modeller/ekle`, multipart desteği, tam_kare metası ve liste yenileme.
Ek düzeltmeler: SAHI aktif model yolunun bayat kalması ve sürmekte olan turun daha yeni kullanıcı seçimini ezmesi engellendi.

## G2/G3 inceleme düzeltmeleri (2026-11-06)
Benzerlik yüzdesi olasılık gibi okunabiliyordu; kosinüs benzerliği artık iki ondalık sayı olarak gösterilir.
Öncelik katkılarının yanında eksik ham değer ve kaynak görünür hale getirildi. API komşu sayısı altıyla sınırlıdır.
Tahmin turu yokken de vektörün bir sonraki tahmin turunda oluşacağını söyleyen ortak boş durum kullanılır.
Stiller `tasarim.css` içine taşındı. G2/G3 testleri yönetici yetkisini, 409 yanıtlarını ve etiketlerin değişmediğini doğrular.
## 2026-11-06 — D1: Ayarlar sekmesinde uyarılar görünmüyordu
- **Belirti:** Boş adla "Link oluştur" tıklaması sessiz kalıyordu; başka sekmelerdeki toast mesajları da görünmüyordu.
- **Neden:** Ortak `#toast`, yalnız Etiketleme sekmesinde görünen `#stage` içindeydi. Boş ad denetimi de yalnız girişe odaklanıyordu.
- **Düzeltme:** Toast sayfa düzeyine taşındı; boş ad için görünür uyarı eklendi.
- **Test:** D1 tarayıcı testi, Ayarlar sekmesinde boş ad tıklamasından sonra görünür geri bildirim arar.

## 2026-11-06 — D1: Kılavuzdaki ham çıktı düğmesi sessiz kalıyordu
- **Belirti:** Ham analiz hazır değilken "Ham çıktı" tıklaması hiçbir tepki vermiyordu.
- **Neden:** Tıklama işleyicisi `V.ham?.hazir` yanlışsa sessizce dönüyordu; düğme etkin görünüyordu.
- **Düzeltme:** Ham çıktı hazır olana kadar düğme devre dışı ve açıklayıcı başlıkta; hazırsa etkinleşir.
- **Test:** D1 tarayıcı testi, boş analizde düğmenin devre dışı olduğunu doğrular.

## 2026-11-07 — Kare Çıkarma: parmak izi eşiği karar değiştirmiyordu
- Varsayılan iki kare arasındaki fark 20 bitten büyük olabiliyordu; kaydırıcı en fazla 20'ye çıktığı için karar hep “Farklı” kalıyordu.
- Eşik 0–64 bit aralığına açıldı. İki 8×8 parmak izi, farklı bitler ve büyük karar metni gösteriliyor.

# 2026-11-07 — Akıllı seç demosunda atlanan kare yeniden seçilebiliyordu

Demo benzer kareyi görsel olarak soluklaştırırken seçim sırası bu yakınlık kuralını uygulamıyordu. Sıra artık önceki seçimlere çok benzeyen kareleri dışlar; soluklaştırma da bütün seçilenleri dikkate alır.

## 2026-11-07 — L1: SAHI kartında veri kaynağına özel örnek

- **Neden:** Kart metni drone görüntüsünü örnek veriyor, genel anlatım kuralını bozuyordu.
- **Düzeltme:** Örnek genelleştirildi; frontend metinlerinde `drone` bulunmaması testle korunuyor.

## 2026-11-07 — L2: Etiketleme üst çubuğunda yatay taşma

- **Neden:** Üst çubukta sabit genişlikli kontroller ve kuyruk yöntemlerinin içeriği dar kapsayıcıyı aşıyordu.
- **Düzeltme:** Metin alanlarının daralması ve kuyruk grubunun kendi içinde kayması sağlandı; 1280 ve 900 px Playwright ekranlarında sayfa taşması yok.

## 2026-11-07 — L3: Video klasör yolunda taşma

- **Neden:** Tek satırlık yol gösterimi uzun klasör adında okunabilirliği azaltıyordu.
- **Düzeltme:** Yol kart genişliğinde kırılır; tam değer `title` özniteliğinde korunur. 1280 ve 900 px Playwright denemesinde yatay taşma yok.

