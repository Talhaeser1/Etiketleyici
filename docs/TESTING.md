> Güncel komut ve sayı (2026-11-25, bu makine): `..\.venv-test\Scripts\python.exe -m pytest testler -q` →
> 504 geçti, 2 atlandı, 32 e2e seçilmedi. Aşağıdaki kayıtlar tarih sırasıyla o günün sonuçlarıdır; içlerindeki
> `C:\Users\Talha Eser\...` ve `Downloads\testt3` yolları eski makineye aittir (gerçek veri artık `D:\testt3`, salt okunur).

## `classes` adlı resim testi (2026-11-25)

- `testler/test_sinif_dosyasi_cakismasi.py` (21 test): kökü `classes` olan resmin (üç harf biçimi) listede görünmediğini,
  yönetici ve etiketçi için etiket okuma, kayıt ve resim isteğinin 404 döndüğünü, `classes.txt` baytlarının değişmediğini,
  liste önbelleği tazeyken sonradan kopyalanan dosyanın da açılmadığını, `classes2.png` ve `my.classes.png` gibi olağan
  karelerin etkilenmediğini; özel adlı sınıf dosyasının da korunduğunu, eski kayıtta kalmış adla "otomatik kabulü geri
  al" ve video geri almanın sınıf listesine dokunmadığını, bu adlı resmin yüklenmediğini sınar.

## Dört düzeltmenin testleri (2026-11-25)

- `testler/test_ayni_koklu_resim_korumasi.py` (11 test): aynı köklü eşi olan karenin etiketçiye okuma ve kayıtta 403
  döndüğünü, listesinde görünmediğini, eş klasöre doğrudan kopyalanınca (liste önbelleği bayatken) da korunduğunu, eski
  sahiplik kaydıyla zip'in ve eski inceleme kaydının onayının ortak etikete ulaşmadığını, eşi olmayan karede ve
  yöneticide akışın değişmediğini sınar.
- `testler/test_acikla_etiketci_korumasi.py` (12 test): etiketçinin `/api/acikla` yanıtında test, tampon, ortak etiketli,
  başka etiketçiye ait ve sahipsiz etiketli karelerin adının geçmediğini, gizli karelerin etiketi değişince yanıtın
  hiç değişmediğini (boyut istatistiği dahil), bu kareler için 403, olmayan ad için 404 döndüğünü, yöneticinin yanıtının
  bütün kareleri kullanmaya devam ettiğini sınar.
- `testler/test_test_onayi_egitim_baslatmaz.py` (8 test): test seti onayında koşullar zaten sağlanıyorsa otomatik eğitimin
  beklediğini, "sürdür" ile başladığını, koşul sonradan sağlanınca kendiliğinden başladığını sınar. Bekletme olmadan 4'ü düşer.
- `testler/test_a2_aktif_model.py::test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi`: 40 koşunun 22'sinde düşüyordu;
  düzeltmeden sonra 60 koşuda 0.
- Tam takım: 483 geçti, 2 atlandı, 32 e2e seçilmedi. Yalnız commit edilmiş dosyalarla (temiz dışa aktarım):
  459 geçti, 8 atlandı. `al_turnuva`: 103 geçti.
- Bağımsız doğrulama ve Playwright (yüklü Edge, sahte eğitim işçisi): dört düzeltme için de "giderildi";
  `..\gece_2026-11-25\ajan_raporlari\dogrulama_03_guvenlik.md`, `dogrulama_04_egitim_ve_test.md`; ekran görüntüleri
  `..\gece_2026-11-25\ekran_goruntuleri\duzeltme_dogrulama\`.

## Kare adı koruması ve test izolasyonu (2026-11-25)

- `testler/test_kare_adi_harf_korumasi.py` (9 test): etiketçi ve yönetici için farklı harfle yazılmış kare adının
  (`TEST.PNG`, `Kare.png`) ve Windows kısa adının okuma, görüntü ve kayıt uçlarında 404 döndüğünü, etiket klasörünün
  içerik ve dosya adı olarak değişmediğini, gerçek adla akışın ve yeni eklenen karenin çalıştığını sınar. Düzeltmeden
  önceki `find_image` ile 8'i düşer.
- `testler/test_gercek_calisma_korumasi.py` (6 test): varsayılan çalışma klasörünün gerçek `<proje>/calisma` olmadığını,
  `durum_yaz()`'ın gerçek dosyaya dokunmadığını (`CFG`'de `calisma` yokken, `None` iken ve `CFG` boşken de) ve
  `veri_seti_yukle()` sonrası izleyicinin başlamadığını sınar.
- `testler/conftest.py`: `pytest_sessionstart` korumayı kurar; `gercek_calisma_her_testte` (her test, otomatik) gerçek
  `durum.json` / `ayarlar.json` değiştiyse o testi, `gercek_calisma_korumasi` (oturum, otomatik) gerçek `calisma/`
  klasörünün dosya izi (ad, boyut, değişme zamanı) değiştiyse takımı düşürür. Testler sürerken uygulama aynı klasörle
  açıksa bu denetimler yanlış alarm verir; testleri uygulama kapalıyken çalıştır.
- Tam takım: 452 geçti, 2 atlandı, 32 e2e seçilmedi (önceki 437 testin sonucu değişmedi; 15 yeni test);
  `al_turnuva`: 103 geçti. Bilinen kararsız test: `test_a2_aktif_model.py::test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi`
  (bu düzeltmelerden bağımsız; tek başına 6 koşuda 1 kez düştü).

## AL Laboratuvarı Atlas denetimi (2026-11-10)

`testler/test_al_lab_atlas.py` yönetici 200, etiketçi 403, bilinmeyen yol 404, yol aşımı, gerçek veri klasörü bağlantısı bulunmaması ve satır içi stil olmaması durumlarını denetler. `docs/makale-sitesi/audit.py`, 390 px genişlikte ders SVG yazılarının en az 12 px görünmesini de kontrol eder.

Komutlar: `python docs/makale-sitesi/build.py`; `python -m pytest testler/test_g5_al_lab.py testler/test_al_lab_atlas.py -q -p no:cacheprovider`; `node docs/makale-sitesi/test_ders.cjs`; görsel denetim için `python docs/makale-sitesi/audit.py`.

## C — Gerçek kısa deneyin gösterimi (2026-11-06)
- `frontend/sayfalar/al-lab-sonuc.json`, `abdul_deney_cikti/kisa/sonuc.json` ile byte düzeyinde aynı. SHA-256: `89c94aa7ff5ecb53bdb5b26c122ddd9dcdc623d65c8b94a0c184444523022742`.
- Kayıt `durum=tamam`, 3 tekrar × 5 kol, 15 epoch, `sure_sn=12200.26` taşır. Bütün kolların eşli fark yorumu ‘ayırt edilemedi’.
- Gerçek sonuç varken sonuç dosyasının yokluğunu sınayan test bilerek atlanır. Gerçek ekranlar: `docs/gece-raporu/ekran/deney-kisa.png` ve `g5-deney-gercek.png`.

## G2+G3 — Neden paneli ve ısı haritası (2026-11-06)
`python -m pytest testler -q` → **408 geçti, 2 atlandı** (bu görevden sonraki tam takım).
G2/G3 için 20 test: `testler/test_g2_neden_panel.py` (7) ve `testler/test_g3_drise.py` (13).

- G2 (`frontend/sayfalar/neden-panel.js`): `#nedenAc` → `GET /api/oneri_neden/<kare>`; bileşen katkıları `<progress>`
  çubuklarıyla, en çok benzeyen 6 etiketli kare küçük resim + iki ondalıklı kosinüs benzerliğiyle (yüzde değil); kare tıklanınca ana ekranın `load()`'u.
  Bileşen toplamı 1, komşular yalnız kullanıcı etiketli ve en fazla 6, vektör/kare yokken dürüst boş durum, başlık birebir
  "Modelin gözünde en çok benzeyen etiketli kareler", "bakarak karar" yasağı, etiketçi 403 ve `ETIKETCI_UCLARI`'nda olmama.
- G3 (`frontend/sayfalar/isi-haritasi.js`): `#isiHesapla` → `GET /api/acikla_isi/<kare>?kutu=..&x1..y2&cls&norm=1&n=500`;
  32×32 ızgara `#cvUst` üzerine yarı saydam bindirilir; "Hesap süresi: X sn · N maske" ve nedensellik uyarısı yazılır.
  Maske/seed, IoU×güven, düşük taban, 400/409/403, etiket değişmezliği ve yolov8n.pt ile `n=50` CPU dumanı sınanır.
- Playwright ekran görüntüleri: `docs/gece-raporu/ekran/g2-*.png` ve `docs/gece-raporu/ekran/g3-*.png`.


Güncel doğrulama: tam takım **408 geçti, 2 atlandı, 214,42 sn**; hedefli G2/G3 testleri **20 geçti, 43,55 sn**. `python -m pytest testler -q`, dış süreç sınırı 600 sn; geçici dizin erişimi için `--basetemp` ve `cache_dir` izinli `abdul_deney_cikti` altında kullanıldı. Gerçek sonuç JSON'u bulunduğundan AL Laboratuvarı'nın sonuç dosyası yokluğu testi bilerek atlanır. Playwright gerçek CPU ölçümü: 500 maske **206,297 sn** (istek 207,417 sn), HTTP 200, 32×32 harita; N=200 gerekmedi. G2 ekranı vektör kaydı olmayan gerçek boş durumdur; dolu panel testi değildir.

## G5 — Aktif Öğrenme Laboratuvarı (2026-11-06)
`testler/test_g5_al_lab.py` (11 test): `/al-lab` 200 ve JS/CSS servis ediliyor; etiketçi ucu listesinde değil; HTML'de `style=`
ve `<style>` yok, JS `element.style.x =` yazmıyor; `ortak.js` ve `index.html #anaSekmeler` bağlantısı, `tasarim.js` a[href] kuralı;
sayfadaki her dış bağlantı `docs/literatur/00-liste.md`'de var ve her `#k-…` çapasının hedefi var; kartlardaki
`data-dosya`/`data-fonk` çiftleri gerçek dosyada `def` olarak var, `secim:` değerleri ve `kapsama_derece`/`ppal_havuz` ayarlar.py'de;
`al-lab-sonuc.json` yokken 404. Node ile (`al-lab.js` `require`): boş/bozuk JSON → null; gerçek `deney.ozetle()` çıktısıyla dolu
JSON → kol sırası, tekrar sayısı, yorumların tabloda aynen, SVG'de 9 nokta; hiçbir yöntem geçemediyse "hiçbir yöntem rastgele
seçimi açıkça geçemedi", bitmemiş/az tekrarlı deney uyarısı; demo yöntemleri aynı tohumla aynı, bütçe kadar, etiketli içermiyor.
Playwright (abdul_test_veri, port 5175): masaüstü 1440 ve 390 px'de `scrollWidth` = pencere genişliği, sayfa hatası yok
(yalnız beklenen `al-lab-sonuc.json` 404'ü konsolda); ana sayfa Eğitim sekmesinden "AL Laboratuvarı"na gidip geri dönünce
adres `?tab=egitim`. Ekran görüntüleri `docs/gece-raporu/ekran/g5-*.png`. Tam takım (kökte yolov8n.pt ile): **377 geçti, 1 atlandı**.

## A3 — Düğme geri bildirimi (2026-11-06)
`testler/test_a3_dugme_geri_bildirim.py` (19 test): ortak-dugme.js dört sayfada defer'siz ve satır içi betikten önce yüklü;
yazısında "yenile" geçen her `<button>` (ve `data-m-yenile`) `dugmeIsle` ile bağlı; Model/Eğitim/Video/SAHI/aktif öğrenme/
veri seti düğmeleri sarılı ve eski düz `.onclick =` bağlaması kalmadı; tasarim.css sınıfları, reduced-motion kuralı ve yeni
hex renk olmaması; Model Yenile'nin `AktifModel.yukle({ zorla: true })` + `ydModellerYukle(true)` çağırması. Son test
ortak-dugme.js'i Node ile sahte düğmede çalıştırır (Node yoksa atlanır): işliyor/başarı/"Zaten güncel"/hata durumları,
ikinci tıklamanın yok sayılması, `dugmeIsle.durum`. `test_a2_aktif_model.py` sözleşmesi `yukle({ zorla: true })` olarak
güncellendi. Tam takım: **346 geçti, 1 atlandı**. Playwright (abdul_test_veri, port 5077): Model "Yenile" → işliyor →
"Güncellendi · saat" → eski yazı; ikinci basış yeni istek açmadı; ekran görüntüleri `docs/gece-raporu/ekran/a3-*.png`.

## B — Kare Çıkarma sayfası (2026-11-06)
`testler/test_kare_cikarma_sayfasi.py`: sentetik 6 karelik veri setiyle demo uçları (veri klasörü önce/sonra
aynı = salt okunur; keskinlik bulanıklıkla azalır; dHash 64 bit; pencere sayısı; model yokken renk gömmesi;
çelişki şeridi; SAHI modelsiz 400), 320 px küçük resim ve yabancı ad reddi, veri seti yokken boş durum,
`esit_pencere_sirasi` yedek kare kuralı, sekme/panel/taşınan id'lerin statik denetimi, kaynak bağlantılarının
yalnız doğrulanmış listeden gelmesi. `test_kare_secim_is.py` +2 (eşit pencere işçisi; kancanın çalışan ağa
bağlanması), `test_kare_secim_api.py` panel testi `panel-kare`'ye taşındı + `esit` başlatma testi.
Tam takım: **338 geçti, 1 atlandı**.

## A1 — Tek çıkarım regresyonları (2026-11-06)
`python -m pytest testler/test_tek_cikarim.py -q`: yerel yolov8n.pt/yolo11n.pt ve Ultralytics bus.jpg ile dört adaptörün kutuları karşılaştırılır (tam, küçültmeli, parçalı); model/örnek yoksa atlanır, indirme yapılmaz. Ad eşlemesi, varsayılan karar, video 400 yanıtı ve taklit eğitimden gerçek kütüphane kaydı da sınanır. Taşınan yardımcılar yama fixture'ıyla değiştirilir.
`python scripts/cikarim_karsilastir.py`: yalnız TEMP/abdul_test_veri içindeki ilk beş kareyi ve TEMP/abdul_test_model/yolov8n_kullanici_best.pt dosyasını okur; etiket yazmaz. Sayıların yanında kutu/sınıf/güven eşitliği de doğrulanır. Sonuç: `gece-raporu/02-model-tahmin-hatasi.md`.
Windows geçici dizin erişimi kısıtlıysa PYTEST_ADDOPTS ile çalışma alanında yeni, boş bir --basetemp ve cache_dir belirtilebilir.

## Ölü kod temizliği (2026-11-06)

- `testler/test_v514_tek_video_etiketleme.py` +1: `/api/surum` 200 döner, `kod_klasoru` proje kökü.
  İlgili testler (v514, etiketçi yetkisi, pipeline, video_etiket, takip_onizleme) 44 geçti; tam takım:
  **300 geçti, 1 atlandı**.

## v5.15 — Model listesinde aynı dosya bir kez

- `testler/test_v515_hata_taramasi.py` +4: ölçüm kopyasının kütüphane satırına katılması ve eski "Tur 6" seçiminin
  ona çözülmesi, ayarı ya da içeriği farklı kopyaların ayrı kalması, "dış:" adının yalnızca görüntüde değişmesi,
  `dosya_ozeti`'nin kütüphane kimliğiyle aynı olması ve dosya değişince yenilenmesi. Tam takım: **265 test geçti**
  (3 koşuda 3/3). Gerçek veride (dokunmadan) liste tek satır, aktif seçim uyarısız o satıra çözülüyor.

## v5.15 — Tek klasör düzeni

- `testler/test_v515_tek_klasor_duzeni.py` (16 test): kök/veri/alt klasörden tanıma, eski düzenin bozulmaması,
  plan sayıları ve engelleri (hedef dolu, ayrı etiket klasörü, karışık kök), taşıma + yol düzeltme (JSON kaçışlı,
  eğik çizgili ve çakışan önek `…/testt3` ⊂ `…/testt3/testt3_calisma`), yarıda kalınca tam geri alma, API uçtan uca
  (plan → taşı → yeni yollarla yeniden yükleme, veri_klasoru.json, kök seçimi), iş sürerken/başka klasörde 409/400,
  Pipeline boş çıktı varsayılanı, kayıtların çalışma klasörüne kopyalanıp kullanılması, taşınan eğitimin var olan
  kayda bağlanması ve içeriği farklı aynı adlı klasörün bağlanmaması.
- Tam takım: **261 test geçti** (3 koşuda 3/3).
- Gerçek veride yalnızca plan denendi (dokunmadan): `Downloads\testt3` → 2248 dosya, `testt3_calisma` içeri, engel yok.
  Taşımayı kullanıcı arayüzden yapacak. Pencerenin görsel kontrolü tarayıcıda yapılmadı.

## v5.15 — Eğitim geçmişi: kütüphane kopyası ve ölçümler

- `testler/test_v515_hata_taramasi.py` +4: taşınan pipeline eğitiminin kütüphane kopyasıyla görünmesi (süre, test
  mAP, mAP eğrisi), kopyanın geçmişten silinememesi, kaynağı eşleşmeyen kütüphane modelinin bağlanmaması, panelin
  ölçümleri listelememesi. Tam takım: **245 test geçti**.

## v5.15 — Hata taraması, ikinci tur

- `testler/test_v515_hata_taramasi.py` +3 test: klasör değişince görüntü/etiket önbelleğinin eski listeyi
  dönmemesi, kütüphanede açık imgsz önceliği ve çelişki notu, satır içi yeniden adlandırma.
- `testler/test_v515_sahi_detay.py`: önizleme kutularının bellekte değil çalışma klasöründeki JSONL'de durması,
  dosya silinince 410; test çalışma klasörünü geçici klasöre yönlendirir.
- Tam takım: `python -m pytest testler` → **241 test geçti**, art arda 6 koşuda 6/6 (önceden arada bir düşen
  `test_veri_klasoru_bosluk_ve_turkce_karakterle_secilir` dahil).
- Elle doğrulanmadı: satır içi yeniden adlandırmanın görsel kayma kontrolü (tarayıcı otomasyonu kurulu değil).

## v5.15 — Hata taraması

- `testler/test_v515_hata_taramasi.py` (12 test): eğitim turunda aktif modelin ilerlemesi ve ön-etiketlemenin
  açılması, ölçüm turunda ve seçimsiz durumda dokunulmaması; NMM/IOS kalabalığın tek kutuya çökmemesi; dosya
  kilidinin "aktif model" sanılmaması, aktif model korumasının sürmesi; damgalı parçalı ölçümün geçersiz
  sayılmaması; bayat seçimde eğitimin durup ölçümün başlaması; iptal/hata turunda sayaç; hazır seçimde gereksiz
  ayar yazılmaması; arayüzde tek handler, kayan turlar tablosu, etiketli bölüm girdileri.
- Tam takım: `python -m pytest testler` → **238 test geçti** (6 koşunun 5'inde; 1 koşuda bilinen kararsız test
  düştü, bkz. KNOWN_ISSUES).

## v5.15 — Taşınan çalışma klasörü

- `testler/test_v510_egitim_gecmisi.py` (+3 test): durum.json eski mutlak yolu gösterirken tur ağırlığının yeni
  kökte bulunması, bulunamayan yolun aynen kalması, `is.json` ezilmiş ölçüm turunun özetten düşmesi.
- Tam takım: `python -m pytest testler` → **226 test geçti**.

## v5.15 — SAHI gelişmiş seçenekleri

- `testler/test_v515_sahi_detay.py` (12 test). Gerçek `sahi_engine` çalışır; ultralytics yerine görüntüdeki beyaz
  bölgeleri "tespit eden" sahte model konur, böylece parça kenarında kesilen nesne gerçek modeldeki gibi yarım
  kutu döner. Kapsam: kesik kutunun NMS/IoU'da kalıp IOS/NMM ile temizlenmesi, büyüyen kutuyla yeniden eşleştirme
  (yatay + dikey kesik büyük nesne), sınıf bazlı birleştirme, geçersiz seçenek, parçaların diske yazılmaması ve
  toplu verilmesi, tam kare ekleme, Türkçe karakterli yol, TP/FP/FN ve boyut grupları, kutu + poligon etiket
  okuma ve `images → labels` araması; API uçtan uca: seçenekler kapalıyken rapor anahtarlarının v5.14 ile aynı
  kalması, hepsi açıkken doğruluk/detay/CSV/önizleme/CSV indirme, geçersiz gelişmiş seçenekte 400.
- Tam takım: `python -m pytest testler` → **223 test geçti**.
- Tarayıcı (Playwright, sunucunun ayrı bir kopyası + sahte model + 6 adet 3840×2160 deneme karesi, 5'i etiketli):
  gelişmiş seçenekler, doğruluk tablosu, detaylı rapor, sıralama, satıra tıklayıp önizleme, katmanlar, orijinal
  boyut. Konsol hatası yok. Bu kontrolde NMM'nin iki kenarda kesilen büyük nesnede bir yarım kutu bıraktığı
  görüldü ve düzeltildi (regresyon testi eklendi). Gerçek YOLO modeli ve GPU ile çalıştırılmadı.

## v5.13 — Tam kare ölçüm

- `testler/test_v513_tam_kare_olcum.py` (3 test): ön küçültmesiz kütüphane modeli tam kare/imgsz 640 ölçülür
  (eski kodda başarısız oluyordu), `tam_kare: false` işaretli model parçalı kalır, ölçüm turu "tamamlanan
  eğitim" sayılmaz.
- Tam takım: `python -m pytest testler` → **210 test geçti**.

## Paket 3 — Tek best.pt

- `testler/test_v512_tek_model.py` (12 test): ağırlık silme ucu (siler ve kaydı/`results.csv`'yi bırakır;
  silinen ağırlık `egitim_baslangici()` aramasına artık takılmaz; açıkça seçilmiş aktif model → 400; eğitim
  sürerken → 409; olmayan kayıt ve dosyası zaten yok olan ağırlık → 404), seçili tur modelinin başlangıç
  ağırlığı olması, seçimin otomatik bulunan ağırlığı ezmesi, sınıf sırası tutmayan seçimin uyarıyla
  kullanılması; arayüzde YOLO Dataset bölümünün `panel-video`'da (ve `panel-egitim`'de olmaması), düğme
  adları/`#mdDugmeNot` ve `egitim-sonuclari.js`'teki silme düğmesi.
- `test_aktif_model.py::test_sinif_sirasi_tutmayan_dis_model_egitim_baslangici_olmaz` kasıtlı olarak
  `…_uyariyla_kullanilir` olarak değiştirildi: davranış değişti, test de onu sabitliyor.
- Tam takım: `python -m pytest testler` → **199 test geçti**.
- `node --check`: `egitim-sonuclari.js` ve `index.html` içindeki betik. HTML etiket dengesi `html.parser` ile
  doğrulandı (taşınan bölüm sonrası açık/kapanmayan etiket yok).
- Elle (gerçek sunucu, geçici veri klasörüyle `--port 5099`): `/`, `/api/durum`, `/api/model/aktif`,
  `/api/egitimler` → 200; `POST /api/egitim/yok/agirlik/sil` → 404; sayfada yeni düğme adları ve `#mdModel`
  göründü. Kullanıcının gerçek veri klasörüne dokunulmadı; deneme klasörü sonra silindi.
- **Yapılmadı:** tarayıcıda görsel kontrol (Chrome eklentisi bu oturumda bağlı değildi). Taşınan YOLO Dataset
  bölümünün Video Merkezi'ndeki görünümü ekranda doğrulanmalı.

## Paket 1 — Tek aktif model

- `testler/test_aktif_model.py` (10 test): seçim yokken varsayılan (ayarlar.model → hazır ağırlık), hazır model
  seçimi + `ayarlar.model` köprüsü, kütüphane modeli seçimi (ayarlara dokunmaz), olmayan model/kaynak → 400,
  dosyası silinen aktif model → `aktif: null` + uyarı ve listeden düşme, `/api/modeller`'in birleşik listesi,
  dış modelin `egitim_baslangici()`'nde başlangıç ağırlığı olması ve sınıf sırası tutmayınca olmaması,
  `/api/video_etiket/baslat`'ın gövdede model olmadan aktif modeli `is.json`'a yazması (süreç başlatılmaz:
  `subprocess.Popen` sahteyle değiştirilir), model hiç yokken anlaşılır 400.
- Geçici çalışma klasörü + geçici `weights/` kullanılır (`aktif.AGIRLIK_KLASORU`/`BASE` yamanır); görüntü ve etiket
  önbellekleri sıfırlanır, böylece boş klasör sonraki testlere sızmaz.
- Tam takım: `python -m pytest testler` → 187 test geçti. `python testler/duman_testi.py` → tüm kontroller geçti.
- Elle: sunucu açıldı, `GET /api/model/aktif` ve `POST /api/model/aktif` (yolo11m) doğrulandı, `/api/durum`'da
  `ayarlar.model` köprüsünün çalıştığı görüldü; deneme sonrası çalışma klasöründeki değişiklikler geri alındı.
  `node --check` ile `model-secici.js`, `video_etiket-inline.js` ve index.html/video_etiket.html içindeki betikler.

## Refactor sonrası düzeltmeler

- `testler/test_gomulu_yerlesim.py`: gömülü video bölümlerinin üç yerleşim nedeni (tek-sutun + yapışkan olmayan başlık,
  ortak.css'ten özgül kapsayıcıya bağlı düzen, lejant). Elle: headless Chrome ile 4 tema × 2 menü × 1366×768 / 1920×1080,
  bölümün başında ve içine kaydırılmış hâlde ölçüm + ekran görüntüsü (üst üste binme 0, taşma 0, gizli düğme 0);
  Model ↔ Video sekme geçişinde diğer gömülü bölüm görünmez; gerçek tıklamayla dört istek (video tarama Aç, Yolu aç,
  video araçları Aç, Bu klasörleri kullan) 200.
- `testler/test_yol_istekleri.py`: `/api/video/yol` ve `/api/veri_seti/sec` boşluklu + Türkçe karakterli yollarla
  (geçici veri; `veri_klasoru.json` geçici dosyaya yönlendirilir, gerçeği değişmez) ve 6 `api()` yardımcısının hata
  türlerini ayırdığı. `test_video_etiket.py::test_takip_kapali_kullanici_etiketlerini_cizer` (NameError regresyonu).
- Elle: gerçek sunucu + headless Chrome (CDP) ile iki düğme başarı; 404 JSON, JSON olmayan yanıt ve sunucu kapalıyken
  bağlantı hatası mesajları ayrı. Toplam pytest: 174.

## Refactor Adım 7 — README denetimi

- Plan listesindeki 20 klasörün hepsinde README.md var; hepsinde zorunlu başlıklar var.
- Her README'nin dosya listesi klasörün gerçek içeriğiyle karşılaştırıldı: belgelenmemiş dosya yok.
- "Bağımlılıklar" bölümleri gerçek `backend.*` importlarıyla karşılaştırıldı; eksik katman kalmadı (veri, kalite, egitim
  düzeltildi). 5 README 46–52 satır (api'deki URL tablosu dahil); yaklaşık 40 satır hedefinin biraz üstünde.

## Refactor Adım 6

- Her blueprint sonrası: pytest 165, url_map (eksik/eklenen 0; 111 endpoint `<bp>.<eski ad>`), 94 GET durum kodu ve
  237 yanıt gövdesi (yönetici, veri yok/var, etiketçi çerezli GET'ler + parametresiz bütün POST'lar, parametreli uçlar)
  Adım 3 koduyla aynı. Ek senaryolar: karışık veri setinde `/api/dataset/saglik`, tahminli/komşu kareli `/api/acikla`,
  `/api/kirpinti` kırpıntısı — taban kodla aynı.
- `--help` ve `--public-url` hata çıktısı eski `app.py` ile aynı; `run.py` ve `app.py` ile gerçek sunucu açıldı.
- Testler: `import app as A` yalnızca `A.app` için; adlar gerçek modüllerden. `yama(ad, yeni, kaynak=None)`.
  `test_v57`: tkinter denetimi `backend/api/sahi.py` kaynağına bakar.

## Refactor Adım 5

- pytest 165, url_map (112 kural, aynı), 94 GET durum kodu ve 90 yanıt gövdesi Adım 3 koduyla aynı.
- Ek: yabancı Origin'li POST 403, tünel başlıklı anahtarsız `/api/info` 403 ve `/` 403 (HTML) — Adım 3 koduyla aynı;
  `before_request` = `yetki_kapisi`, hata işleyicileri 404/500. Yasak/döngüsel import yok; işçiler durum/Flask yüklemez.

## Refactor Adım 4

- Her grup sonrası (8 grup + import temizliği): pytest (165), adım doğrulaması, `app.url_map` (Adım 3 ile aynı, 112 kural),
  94 GET isteğinin durum kodu ve **yanıt gövdesi** (Adım 3 sonu koduyla, geçici yollar normalize edilerek; değişken olan
  `/api/sistem` ve `/api/etiketci_zip` hariç 90 yanıt aynı), tanımsız ad denetimi.
- `testler/conftest.py`: `yama` fixture'ı. `monkeypatch.setattr(A, ad, ...)` yamaları `yama(ad, ...)`'ya çevrildi
  (`test_etiketci_yetki`, `test_v511_model_devam`, `test_v57_arka_plan`, `test_v58_web_egitim`); assert'ler değişmedi.
  `test_sinif_yonetimi`: `veri_seti_yukle(..., mesgul=A.gpu_mesgul)`.
- Ek elle denetimler: `gpu_mesgul()` beş durumda aynı sonucu verir; `oto_tetik` meşgulken ayarları okumadan döner;
  indirme/SAHI hataları `app.logger`'a düşer. Yasak / döngüsel import taraması ve her modülün tek başına importu.
- Adım sonu: duman testi, pipeline hedef testi, `--images`'sız gerçek sunucu (10 sayfa 200, traceback yok), testt3 hash.

## Refactor Adım 3

- Her grup sonrası: pytest (165), adım doğrulaması (4 sayfa, etiket kaydet/oku, etiketçi 403), `app.url_map` ve 47 parametresiz GET ucunun iki durumda (veri yok / geçici veri seti) durum kodu taraması Adım 2 ile karşılaştırıldı: fark yok.
- Test başvuruları yeni yollara: importlar (kısaltmalar aynı), `sys.modules["backend.servisler.model.sahi_engine"]`, yasak modül listeleri tam adla (`test_takip_onizleme`, `test_v47`), takip işçisi testte `-m backend.isciler.takip_onizleme` + `cwd` proje kökü.
- İşçi başlatma: 6 işçi komutu app.py'nin kullandığı biçimde başlatıldı; hepsi importlarını yükleyip kendi "iş dosyası okunamadı" hatasına ulaştı. Web işçisi başka bir `cwd`'den `PYTHONPATH` ile çalıştı. Gerçek YOLO eğitimi / video işi çalıştırılmadı.

## Refactor Adım 2

- Ortak durum `app` modülünden `backend.cekirdek.durum`'a taşındığı için 6 test dosyası (`test_etiketci_yetki`, `test_sinif_yonetimi`, `test_v510_egitim_gecmisi`, `test_v511_model_devam`, `test_v57_arka_plan`, `test_v58_web_egitim`) durumu `st` üzerinden okur/yamalar: `A.CFG` → `st.CFG`, `monkeypatch.setattr(A, "CFG", ...)` → `setattr(st, "CFG", ...)`. Doğrulamalar (assert'ler) değişmedi. Sabitler (`MIN_ETIKETLI` vb.) ve fonksiyonlar `A` üzerinden yamalanmaya devam eder.
- `testler/test_pipeline.py` manuel entegrasyon testidir; refactor adımlarında çalıştırılmaz (gerçek `testt3` verisi ve `testt3_yolo_train` çıktısı).

## Refactor Adım 1

- `duman_testi.py` → `testler/duman_testi.py` (kök klasörü `parent.parent` ile bulduğu için orada doğru çalışır), `test_pipeline.py` → `testler/test_pipeline.py` (eski sabit `proje\etiketleyici_v5_1` yolu yerine proje kökünü `sys.path`'e ekler).
- `testler/conftest.py`: `test_pipeline.py` pytest tarafından toplanmaz (test fonksiyonu yok; import edilince gerçek veri setinde eğitim başlatır).
- Adım doğrulaması: GET `/`, `/static/index.html`, `/api/info`, `/health` 200; geçici veri setinde etiket kaydet/geri oku; etiketçi `/api/egit` ve `/api/egitim_pipeline` için 403; `app.url_map` önceki adımla karşılaştırılır.

## v5.12.1 görsel kalite kontrolü

**Kurulum (kullanıcı verisine dokunmadan):** sentetik drone veri seti (12 kare, 8'i YOLO etiketli) scratchpad'de üretildi; uygulama `app.veri_seti_yukle(images, labels, classes, calisma)` ile açık yollarla yüklenip çalıştırıldı (`main()` yok, `veri_klasoru.json` yazılmaz; dosyanın özeti başta ve sonda aynı). CDP ile headless Chrome.

- **Ekran görüntüleri: 136 JPG** (`docs/theme-previews/`), 4 tema × 34:
  - Menü üstte: 8 sekme × {1920×1080, 1440×900, 390×844} = 24, Model/Eğitim ikinci ekran (1440) = 2, Ayarlar'da büyük önizleme (gerçek fare hareketiyle, 1440) = 1, bağımsız sayfalar (/kilavuz, /video-araclari, /video-etiketle, /takip-onizleme; 1440) = 4.
  - Menü solda: Etiketleme, Eğitim, Ayarlar (1440) = 3.
  - Önceki setler: `onceki-v5.12/` (104 PNG), `ilk-tur/` (64 PNG).
- **Düzen ölçümleri: 208** (4 tema × 2 menü × 8 sekme × 3 ekran + 16 bağımsız sayfa). Sonuç: yatay taşma 0, içerik taşması 0, ekran dışı öğe 0, çakışan kontrol 0, kesik metin 0 (yalnızca bilinçli `…`), `<html>` kayması 0.
  - Tema kartları: 1920 ve 1440'ta 4×1, 390'da 1×4; aynı satırda yükseklik/başlık/palet farkı 0 px (dört temada).
  - Etiketleme tuvali, menü üstte: 1920 → 1370–1390, 1440 → 890–910 px (temalar arası fark yalnızca tuval kenar boşluğu). Menü solda: 64 px daha dar.
  - Mobil tuval 0–2 px: önceden var olan sorun (KNOWN_ISSUES).
- **Ağ:** favicon 404; iki kez Windows soket tamponu dolu (`ERR_NO_BUFFER_SPACE`, hızlı ardışık gezinme). Etkilenen iki görüntü ayrıca yeniden alındı ve doğrulandı (4/4 önizleme yüklü, taşma 0).
- **pytest:** 165 passed (iki ardışık çalıştırma). **url_map:** 112 → 112, fark 0. **app.py** özeti değişmedi.
- **duman_testi.py:** kökten FAIL (yol hatası, KNOWN_ISSUES); kod kopyasında alt klasörden PASS (12/12 kontrol).

## v5.12 görsel kalite kontrolü (ikinci tur)

Yeniden üretme: uygulamayı veri seti yüklemeden çalıştır (`import app; app.app.run(port=5077)`; `--images` kullanma, kayıtlı klasör ayarının üzerine yazar). Ardından CDP betiği headless Chrome'u sürer ve `docs/theme-previews/*.png` ile `docs/theme-previews/olcumler.js`'i yazar. Sonuçlar `docs/theme-comparison.html`'de.

- **Ekran görüntüleri: 104** (4 tema × 26).
  - Masaüstü 1440×900: 8 sekme (Etiketleme, Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar), Model ve Eğitim'in ikinci ekranı, 4 bağımsız sayfa (/kilavuz, /video-araclari, /video-etiketle, /takip-onizleme).
  - Mobil 390×844: 8 sekme.
  - Dar 1100×800: Etiketleme, Model, Eğitim.
  - Geniş 1920×1080: Etiketleme.
  - İlk turun 64 görüntüsü `theme-previews/ilk-tur/` altında (sol menü düzeltmesinden önce).
- **Düzen ölçümleri: 144** (4 tema × 8 sekme × 4 ekran + 16 bağımsız sayfa).
  - Tuval genişliği: 1920 px'te 1370–1390, 1440 px'te 890–910, 1100 px'te 550–570 px; AI Studio Pro diğerleriyle aynı aralıkta.
  - Sayfa taşması: yalnızca /kilavuz (tema öncesinden).
  - Ekran dışı öğe: 0. Çakışan kontrol: 0. Kesik metin: yalnızca bilinçli `…` (#modelOzet, mobil).
  - Mobil tuval 0–2 px (tema öncesinden).
  - JS istisnası / console.error: 0.
- **Tema katmanı kapalı karşılaştırma:** /kilavuz taşması 214 px ve mobil ızgara `230px 0px 300px`, tema katmanı açıkken de kapalıyken de aynı.

## v5.12 — Tema doğrulaması

- `python -m pytest -q testler`: 165 passed (değişiklik öncesi ve sonrası; son iki ardışık çalıştırma 165/165). Tema için yeni pytest eklenmedi; tema yalnızca statik dosyalarda.
- `app.url_map`: önce 112, sonra 112 rota, fark 0. app.py SHA-256 değişmedi.
- Headless Chrome (CDP, ayrı profil, veri seti yüklenmeden çalışan sunucu): 4 tema × 6 sekme (ayarlar, etiketleme, eğitim, model, video, rapor) × masaüstü 1440×900 ve mobil 390×844 + 4 bağımsız sayfa = 64 ekran görüntüsü. Kart tıklama → tema uygulandı ve kaydedildi; yenileme sonrası 4/4 korundu; bağımsız sayfalar 16/16 doğru tema; ay/güneş düğmesi → Spatial; eski `etiketleyici_mod=acik` → Spatial; boş profil → AI Studio Pro. JavaScript istisnası / console.error: 0 (yalnızca favicon 404 ve veri seti yokken `/api/takip/etiket_tara` 400).
- WCAG kontrastı (token çiftleri): metin/zemin 14.9–17.4, ikincil metin/panel 6.7–7.4, eylem yazısı/eylem rengi 6.1–11.9, işaret rengi/panel 5.3–9.8; hepsi AA (≥4.5).
- Doğrulanmayanlar: gerçek veri setiyle dolu ekranlar, Safari/Firefox, ekran okuyucu.

## v5.11

Doğrulama: 22 hedefli test, ardından toplam 165 test geçti. Ana sayfanın iki inline JavaScript bloğu sözdizimi kontrolünden geçti; yeni düğme ve tampon metni kontrol edildi. Gerçek Windows/GPU çalıştırması ve tarayıcı görsel doğrulaması bu ortamda yapılmadı.

Yeni testler: pipeline checkpoint seçimi; parça boyutu değişiminde ağırlık koruma; sınıf sırası/model/dosya/durum uyumsuzluğu; GPU meşguliyeti; yönetici yetkisi; tahmin-only isteği; gerçek is.json içinde eğitim için tur_epoch, tahmin için epochs=0 ve seçilen ağırlık yolunun doğrulanması. GPU eğitimi çalıştırılmadan geçici dosyalarla test edilir.

## v5.10 regresyon kapsamı

Son doğrulama: 22 hedefli test ve `python -m pytest -q testler` ile 155 test geçti. DOM testi Flask test istemcisinin sentetik eğitim dosyalarından ürettiği yanıtlarla altı SVG grafiği, test metriklerini, süreyi, hedef/tamamlanan epoch'u, sınıf kartlarını, yan özeti, klasör bağlamayı ve rapor gezinmesini doğruladı. JavaScript sözdizimi kontrolleri geçti. Bu oturumda tarayıcı işlem/soket kısıtı nedeniyle görsel ekran doğrulaması yapılamadı; Windows/GPU eğitimi çalıştırılmadı.

`python -m pytest -q testler/test_v510_egitim_gecmisi.py testler/test_v58_web_egitim.py`

Yeni testler: test/doğrulama ayrımı; gerçek epoch; yeniden açılış; eski çıktı bağlantısı; metin raporundan sınıf ve bölünme kurtarma; eksik CSV; örnek kayıt dışlama; sıfır değer; mükerrer model; yetkisiz erişim; izinli görsel yolları; BOM. Test verileri geçici dizinlerde sentetiktir; gerçek GPU eğitimi çalıştırılmaz.


## testler/test_sinif_yonetimi.py (9 tests)
Class list/usage counts, add (auto id + backup), duplicate/empty name rejected, rename (ids and label files unchanged), delete unused last class, block used class (shows file/box counts, no backup made), block middle unused class (id shift), color save, usage scan counts malformed lines. Run: `python -m pytest testler/test_sinif_yonetimi.py`.

## testler/test_v57_arka_plan.py (5 tests)
SAHI request returns 202 at once and the result is read from `/api/sahi/durum`; a second concurrent run gets 409; cancel reports the images processed so far; invalid input returns 400 without starting a job; model download runs in the background and is not started twice; the SAHI picker no longer imports tkinter in the request thread. Ultralytics and sahi_engine are replaced with fakes (no GPU/model needed).
Full suite: 128 passed. `duman_testi.py`: all checks passed. UI checked in headless Chromium (Video upload → Videoda göster → Kareleri çıkar flow, panel collapse sizes, all tabs without JS errors or overflowing elements).


## v5.8
`python -m pytest -q`: 138 passed (10 yeni regresyon testi); `python duman_testi.py`: tüm kontroller geçti. Tarayıcı testi: tüm sekmeler, Shadow DOM araçları, klasör seçim durumu, önerilen imgsz, dataset butonu ve JS konsolu. `test_v58_web_egitim.py` gerçek kopyalama/ayrım/yaml, kaynak bütünlüğü, doğrulama ve sahte GPU'lu pipeline'ı kapsar.
# Davet yetkisi testleri

`python -m pytest -q testler/test_etiketci.py testler/test_etiketci_yetki.py`:
iki yetki, bekleyen etiketin ana klasörden ayrılması, onay, ret, çakışma, yönetici görünümü,
arkadaş erişimi ve model olmadan etiketsiz kareler.

## Videodan kare çıkar — 2026-11-05

Başlangıç: 265 pytest + 12 duman kontrolü geçti. Son: **300 pytest (42,07 sn) + 12 duman kontrolü geçti**. Son koşuda scikit-learn yalnız `.verification_video/kare_secim_test_deps` üzerinden kullanıldı; üretim ortamına zorunlu bağımlılık eklenmedi. JUnit: `.verification_video/kare_secim_son_test.xml`.

Chrome doğrulaması: 1440/850/390 px, dört tema, model/bağımlılık uyarıları ve gerçek sentetik projeye üç kare aktarımı başarılı; JavaScript istisnası yok. GPU modeli yerine sahte model ve gerçek CPU SPPF hook testi kullanıldı. Mevcut `test_pipeline.py` dışlaması korunur. Ayrıntılar: [bitiş raporu](raporlar/VIDEO_KARE_SECIM_BITIS_RAPORU.md).



## A2 — Aktif model her yerde (2026-11-06)
`python -m pytest testler/test_a2_aktif_model.py -q`: **19 geçti**. Geçici sahte ağırlıklarla işlere geçen model yolları ve kayıt/uyarı sözleşmeleri doğrulandı; gerçek eğitim açılmadı.
`node --check frontend/model-secici.js` ve index.html içindeki bir inline script için Node sözdizimi kontrolü geçti.
Tam takım sonucu görev raporunda yer alır. Windows erişim hatası nedeniyle `PYTEST_DEBUG_TEMPROOT=C:\Users\Talha Eser\AppData\Local\Temp\abdul_test_model` kullanıldı. İlk genel geçici klasör denemesi erişim hatası verdi; ayrı tanı koşusunda dataset işinin 10 saniyelik beklemesi doldu. Son koşu sonucu bunlardan ayrı raporlanır.
Gerçek `testt3` klasörüne yazılmadı; pytest dışında tutulan `test_pipeline.py` çalıştırılmadı.

Son tam koşu: `python -m pytest testler -q` → **327 geçti, 1 atlandı**, 176,42 saniye. Bir mevcut pytest önbellek erişim uyarısı; test hatası yok.

## B+A3 — Kare Çıkarma düğmeleri (2026-11-06)
`testler/test_kare_cikarma_sayfasi.py::test_geri_bildirimli_ogeler_dugmeIsle_ile_bagli`: dört `data-geri-bildirim`
öğesinin de `dugmeIsle` sarmalayıcısına (`bagla` / `gecBagla`) verildiğini, eski panel dinleyicisinin kalmadığını ve
çift bağlanmanın `data-geri-bagli` ile engellendiğini statik denetler. Sayfa davranışı gerçek tarayıcıda da denendi.
## D1 — Düğme tarayıcı testleri (2026-11-06)

`python -m pytest testler/e2e -m e2e -q` komutu Chromium ile 5101 portunda, `abdul_test_veri` kopyası olan `abdul_e2e/d1` üzerinde çalışır. `--e2e-port` ve `--e2e-data` seçenekleri vardır. Fixture sunucuyu alt süreçte başlatır ve kapatır; mutasyon istekleri tarayıcıda engellenir. Görünür ve etkin düğmeler tıklanır; geri bildirim, konsol, ağ ve HTTP hataları kaydedilir. Sayfa listesi ve ekranlar `docs/gece-raporu/10-kapsamli-test.md` altındadır. Varsayılan `python -m pytest testler -q` koşusunda `e2e` işaretli testler çalışmaz.
Üç ardışık D1 koşusu: **13/13, 13/13, 13/13 geçti**. Tam takım: **408 geçti, 2 atlandı, 13 e2e seçilmedi**.

## D2 — Veri ve akış E2E testleri (2026-11-06)

`python -m pytest testler/e2e/test_e2e_akislar.py -m e2e -q` komutu 5102 portunda, yalnız `abdul_e2e/d2` geçici veri kopyasıyla çalışır. `python -m pytest testler/e2e -m e2e -q` D1 ve D2 testlerini birlikte çalıştırır. Fixture sunucuyu CPU modunda açar ve test sonunda kapatır. Kısa video okunur kaynak videonun ilk yaklaşık 10 saniyesinden üretilir. Testler etiket kaydı ve yeniden açma, etkin model rozetleri ve istek gövdeleri, on kare seçimi yöntemi, deney başlatma/durum/iptal akışını kapsar. Üç ardışık D2 koşusu: **13/13, 13/13, 13/13 geçti**. Birleşik E2E: **26 geçti**. Varsayılan tam takım: **408 geçti, 2 atlandı, 26 E2E seçilmedi**. Ekran görüntüleri `docs/gece-raporu/ekran/e2e-d2-*.png` altındadır.

### D3: SAHI ve dayanıklılık

`python -m pytest testler/e2e/test_e2e_sahi_dayaniklilik.py -m e2e -q` komutu 5103 portunda izole `abdul_e2e/d3` verisi ve CPU ile çalışır. `python -m pytest testler/e2e -m e2e -q` tüm D1, D2 ve D3 tarayıcı testlerini çalıştırır. SAHI gerçek modelle iki parça ve birleştirme ayarında, eşzamanlı başlatma 409 yanıtıyla, sayfa yenileme sonrası takip ve 390 px görünümle sınanır. Video işi kısa geçici videodan başlatılıp iptal edilir. Ekranlar `docs/gece-raporu/ekran/e2e-d3-*.png` altındadır.
Üç ardışık D3 koşusu: **5/5, 5/5, 5/5 geçti**. Birleşik E2E: **31/31 geçti**. Varsayılan tam takım: **408 geçti, 2 atlandı, 31 E2E seçilmedi**.
## Kuyruk yöntemi

`test_al_secim_yontemleri.py`, Çelişenler ve Az sınıf kısa yöntemlerinin ilgili puanla sıraladığını doğrular.
## SAHI koordinat ve demo karşılaştırması (2026-11-06)

`test_v515_sahi_detay.py` parça→kare→küçük resim koordinatını ve tek etiketin iki kez doğru sayılmamasını sınar. `test_kare_cikarma_sayfasi.py` demo JSON'undaki model, doğru/yanlış/kaçırılan ve kaçırılan kutuları sınar. Gerçek 20 kare sonucu `docs/gece-raporu/11-sahi-dogruluk.md` içindedir.

`test_a2_aktif_model.py` model seçicinin iki grubunu, uyarı metnini ve kısmi uyumdaki eksik proje sınıfını denetler.
## 2026-11-07 — Kare Çıkarma demo düzeltmeleri
- Parmak izi eşiğinin kararı değiştirmesi tarayıcıda Playwright ile doğrulanır; ilgili Python demo testleri ve tam takım çalıştırılır.
- Çelişki API'sinin örnek canlandırma işareti ve ortadaki eksik kutunun puanı ilgili testte kontrol edilir.
- `testler/e2e/test_e2e_akislar.py::test_parmak_izi_esigi_karari_degistirir`, 0 ve 64 bit eşiklerinde kararın değiştiğini gerçek tarayıcıda sınar.

## 2026-11-07 — Isı haritası varsayılanı

- `testler/test_g3_drise.py`, hesaplayıcı ve servis varsayılanlarının 200 olduğunu, API'nin parametresiz istekte 200 ve açık `n=500` isteğinde 500 maske kullandığını, arayüz seçicisinin 200 ile başlayıp daha yüksek seçenekleri isteğe aktardığını sınar.
- Hedefli koşu: 14 geçti. Tam takım: `python -m pytest testler -q` → 416 geçti, 2 atlandı, 32 kapsam dışı. Windows geçici dizin izni ve yol uzunluğu nedeniyle `PYTEST_ADDOPTS` ile kısa, izinli `abdul_test_veri` geçici dizini ve önbelleği kullanıldı.

# 2026-11-07 — SAHI metin denetimi

`test_kare_cikarma_sayfasi.py`, SAHI açıklamasının eğitim koşulunu ve demo ölçülerini belirtmesini, ölçülmemiş piksel iddiasını içermemesini doğrular.

# 2026-11-07 — H/I denetimi

Akıllı seç sırası Node ile benzer karenin yeniden seçilmediği örnekte sınanır. dHash kaydırıcısı ve Çelişenler başlangıcı canlı Playwright tarayıcısında ayrıca kontrol edildi; ayrıntı `docs/gece-raporu/15-h-i-denetim.md`.

## 2026-11-07 — Genel arayüz metni

- `testler/test_arayuz_genel_metin.py`: frontend HTML, JS ve CSS içinde drone örneği bulunmamasını denetler.

## 2026-11-07 — L2/L3 arayüz doğrulaması

- Playwright Chromium, 1280 ve 900 px: Etiketleme üst çubuğunda `scrollWidth = viewport`; kuyruk grubu kendi içinde kayıyor. Ekranlar: `docs/gece-raporu/ekran/l-etiketleme-{1280,900}.png`.
- Aynı genişliklerde uzun, boşluksuz video klasör yolu kart içinde kırılıyor (`scrollWidth = clientWidth`), tam yol `title` içinde. Ekranlar: `docs/gece-raporu/ekran/l-video-{1280,900}.png`.
- Tam takım: `python -m pytest testler -q --basetemp "C:/Users/TALHAE~1/AppData/Local/Temp/pt_L"` → **419 geçti, 2 atlandı, 32 e2e seçilmedi**.

## Bağımsız aktif öğrenme turnuvası (2026-11-09)

`python -m pytest al_turnuva/testler -q` yöntemlerin GPU'suz sahte tahminlerle seçimini, havuz/sınav ayrımını, aşama ön ayarını ve boş analiz raporunu sınar. `python al_turnuva/kos.py liste` komut satırı kabul kontrolüdür. İndirme ve gerçek GPU eğitimi otomatik testlerde çalıştırılmaz.

Protokol testleri çoklu bütçe eşlemesini, sahne sızıntısını, geçici sahte etiketlerin sınavdan dışlanmasını, SHIFT ve komşu bastırma seçimlerini, ComPAS anlaşmazlığını, Wilcoxon ve kutu ekseni raporunu denetler. 50 satırlı tablo için `python al_turnuva/kos.py liste --tablo` kullanılır.

## Makale sitesi denetimi (2026-11-10)

`python docs/makale-sitesi/build.py` ardından `python docs/makale-sitesi/audit.py`: Chromium ile 22 sayfayı (özet, özgün, dersler, 5 ders, 14 makale) 1280 ve 390 pikselde `file://` üzerinden açar. Konsol hatası, kırık yerel bağlantı, sayfa taşması, kaynak dışı sayı, yüklenmeyen ya da alt metinsiz görsel, derslerde yasak sözcük ve eksik içerik, bağlantısız ders kartı, arama boş durumu ve "Aramayı temizle" denetlenir. `node docs/makale-sitesi/test_ders.cjs` beş dersin saf hesaplarını sınar (PPAL kendi içinde, diğerleri `test_ders_<ders>.cjs` dosyalarında).
