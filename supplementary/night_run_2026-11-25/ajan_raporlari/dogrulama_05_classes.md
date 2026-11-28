# Doğrulama 05 — `classes.png` → `classes.txt` ezilmesi düzeltmesi

Tarih: 2026-11-25. Bağımsız doğrulayıcı. Proje klasöründe hiçbir dosya değiştirilmedi; git yalnız okundu.

## Hüküm: KISMEN

- **Tanımlanan sorun (kökü `classes` olan resim → `classes.txt`) varsayılan düzende ve temiz durumda GİDERİLDİ.** Denediğim
  40'tan fazla ad/kodlama çeşidi, iki klasör düzeni, iki rol, önbellek yarışı, XML/JSON içe aktarma, inceleme onayı, toplu
  model etiketi ve yükleme uçlarında yeni kopyada `classes.txt` baytları hiç değişmedi; eski kopyada aynı isteklerle ezildi.
- **İki kalan yol var (ikisi de yeni kopyada gerçek sunucuda doğrulandı):**
  1. Sınıf dosyasının adı `classes.txt` değilse (`--classes` ya da `/api/veri_seti/sec` `classes` alanı) koruma yok:
     etiketçi de yönetici de aynı köklü resimle sınıf listesini eziyor.
  2. Düzeltmeden önce kalmış `durum.json` listelerinde `classes.png` varsa `oto_kabul_geri` `classes.txt`'yi siliyor,
     `video_etiket/geri_al` onu veri setinden taşıyor.
- Küçük bir geriye dönük kırılma var (aşağıda): `clasſes.png` gibi adlar gereksiz yere gizleniyor.

## Kurulum

Her şey `gece_2026-11-25\gecici\dogrulama_classes\` altında:

| Dosya | İçerik |
|---|---|
| `eski\`, `yeni\` | Çalışma ağacından kopya (`backend`, `frontend`, `run.py`, `app.py`, `pytest.ini`, ilgili test). `eski\backend\depolama\goruntuler.py` = `git show geri-donus-20261125-classes-oncesi:...`. İki kopya arasındaki tek fark bu dosya (diff ile doğrulandı). |
| `http_saldiri.py` | Gerçek sunucu (`run.py`, port 5071 eski / 5072 yeni, `YOLO_OFFLINE=1`), 8 senaryo. Sonuç: `sonuc_http_eski.json`, `sonuc_http_yeni.json`; yan yana özet: `ozet.txt` (515 satır). |
| `icsurec.py` | Süreç içi toplu model etiketi sınaması. Sonuç: `sonuc_ic_*.json`. |
| `pw_test.py`, `pw_test2.py` | Playwright (msedge, headless). Sonuç: `sonuc_pw_yeni.json`, `sonuc_pw2_yeni.json`. |
| `veri_<kopya>_<saat>\<senaryo>\` | Sahte veri setleri (64×48 PNG'ler, `classes.txt` = `araba\ninsan\n`), `sunucu.log`. |

Her istekten önce ve sonra etiket klasörünün tamamı bayt bayt karşılaştırıldı; ezilen sınıf dosyası yeniden yazılarak
geri kondu. Sunucular iş bitince kapatıldı (5071/5072'de dinleyen süreç kalmadı).

## Eski sürümde yeniden üretim (doğrulandı)

Senaryo `yukleme` (ayrı klasör, tek `classes.png`), eski kopya, port 5071:

| Kim | İstek | Sonuç | `classes.txt` |
|---|---|---|---|
| etiketçi (doğrudan yetkili) | `POST /api/labels/classes.png` | 200 `{"ok":true,"count":1}` | `araba\ninsan\n` → `0 0.500000 0.500000 0.300000 0.300000\r\n` |
| yönetici | `POST /api/labels/classes.png` | 200 | aynı şekilde ezildi |

Not: aynı köklü birden çok resim varken (`classes.png` + `Classes.jpg` + `CLASSES.bmp`) eski sürümde etiketçi 403 alıyor
("etiket dosyası ortak"), yönetici yine eziyor. Etiketçinin ezebilmesi için kökü `classes` olan tek resim olması yetiyor.

Projedeki test dosyası eski kopyada 9 başarısız / 2 geçti, yeni kopyada 11 geçti.

## Saldırı tablosu (gerçek sunucu; `ana_ayri` = images/ + labels/ ayrı, `ana_ayni` = tek klasör; iki düzende sonuçlar aynı)

"Ezildi" = sınıf dosyasının baytları değişti. Etiketçi sütunu yoksa satır iki rol için de geçerli.

| # | İstek (`POST /api/labels/<...>`) | Eski | Yeni | Yeni'de `classes.txt` değişti mi |
|---|---|---|---|---|
| 1 | `classes.png` | yönetici 200 **ezildi**; etiketçi 200 **ezildi** (tek resimken) / 403 (eşi varken) | 404 | Hayır |
| 2 | `Classes.jpg` (diskte var) | yönetici 200 **ezildi** | 404 | Hayır |
| 3 | `CLASSES.bmp` (diskte var) | yönetici 200 **ezildi** | 404 | Hayır |
| 4 | Harf değişimi `Classes.PNG`, `CLASSES.PNG`, `classes.JPG` (diskte başka harfle) | 404 | 404 | Hayır |
| 5 | Sonda nokta/boşluk `classes.png.`, `classes.png%20`, `classes.png..` | 404 | 404 | Hayır |
| 6 | NTFS akışı `classes.png::$DATA`, kodlu hâli, `classes.png:x.png`, `classes:x.png` | 404 | 404 | Hayır |
| 7 | URL kodlama `%63lasses.png`, `classes%2Epng`, tamamı kodlu | yönetici 200 **ezildi** | 404 | Hayır |
| 8 | Çift kodlama `%2563lasses.png` | 404 | 404 | Hayır |
| 9 | Yol oyunları `./`, `%2E/`, `alt/../`, `alt%2F..%2F`, `.%5C`, `//`, sonda `/` | 404 (`//` etiketçide 403) | aynı | Hayır |
| 10 | Alt klasör `alt/classes.png`, `alt%5Cclasses.png` (dosya diskte var) | 404 | 404 | Hayır |
| 11 | NUL bayt `classes.png%00`, `classes%00.png` | 404 | 404 | Hayır |
| 12 | Sorgu ekli `classes.png?x=1`, `?anahtar=<etiketçi>` | yönetici 200 **ezildi** | 404 | Hayır |
| 13 | 8.3 kısa adlar (`CLASSE~1.PNG` … `~4`, `CLASES~1.PNG`, `MYCLAS~1.PNG` vb.; `GetShortPathNameW` ile alındı) | 404 | 404 | Hayır |
| 14 | `classes .png`, `classes..png`, ` classes.png`, `classes.txt.png` (diskte var) | 200; ayrı dosya yazıldı (`classes .txt` vb.) | aynı | Hayır |
| 15 | Tam genişlik `ｃlasses.png`, Kiril `clаsses.png` (diskte var) | 200; ayrı dosya | aynı | Hayır |
| 16 | Uzun s `clasſes.png`, `claſſes.png` (diskte var) | yönetici 200; ayrı dosya `clasſes.txt` | **404** (aşırı engelleme, bkz. kırılmalar) | Hayır |
| 17 | Birleşen işaret `classés`, sıfır genişlik `classes​.png` (diskte yok) | 404 | 404 | Hayır |
| 18 | Önbellek tazeyken sonradan kopyalanan `classes.webp` (0 sn), `Classes.jpeg` (1 sn), `CLASSES.tif` (2,5 sn) | yönetici 200 **ezildi** (ilk ikisi) | 404 | Hayır |
| 19 | `POST /api/resim/yukle` ile `classes.png`, `CLASSES.JPG` yükle, sonra kaydet | yükleme 200; kayıt **ezildi** | yükleme 200 (dosya diske yazılıyor); kayıt 404 | Hayır |
| 20 | Açılışta `classes.xml` (VOC) + `classes.png` → XML içe aktarma | **ezildi** (açılışta), sınıf listesi `["0 0.27…", "araba"]` oldu | içe aktarılmadı | Hayır |
| 21 | Çalışırken bırakılan `Classes.json` (labelme), izleyici 10 sn beklendi | **ezildi** | içe aktarılmadı (`a1.xml` olağan biçimde aktarıldı) | Hayır |
| 22 | İnceleme yetkili etiketçi kaydeder, yönetici `POST /api/etiketci_incele` onaylar (kare M listesindeyken) | 200 → 200 **ezildi** | 404 → 404 | Hayır |
| 23 | Toplu model etiketi `POST /api/model_etiketle` (süreç içi; tahmin dosyaları elle kuruldu, "tahmin aktif modele ait" denetimi yamalandı) | `classes.png` etiketlenebilir listede; **ezildi** (`1 0.273438 …`) | listede yok; yazılmadı | Hayır |
| 24 | `model_etiketle {"yenile":true}`, bayat M listesinde `classes.png` | değişmedi (etiketli kümede `classes` yok) | değişmedi | Hayır |
| 25 | Etiketçi zip (`/api/etiketci_zip`) | — | `classes.txt` doğru içerikle, `classes.png` yok | Hayır |
| 26 | **Özel adlı sınıf dosyası** `--classes labels\sinif_listesi.txt` + `sinif_listesi.png` | etiketçi 200 **ezildi**, yönetici 200 **ezildi** | etiketçi 200 **EZİLDİ**, yönetici 200 **EZİLDİ** | **Evet** (sınıf dosyası) |
| 27 | **Bayat durum** (`oto_kabul_kareler: ["classes.png"]`) → `POST /api/oto_kabul_geri` | 200, `classes.txt` **silindi** | 200 `{"sayi":1}`, `classes.txt` **SİLİNDİ** | **Evet** |
| 28 | **Bayat durum** (`video_kareleri` + `model_etiket`: `classes.png`) → `POST /api/video_etiket/geri_al` | 200, `classes.txt` taşındı | 200, `classes.txt` **`cal\video_etiket\geri_alinan\…\labels\`'a TAŞINDI** (resim de) | **Evet** |

Ek gözlemler (doğrulandı):
- NTFS'te `clasſes.txt`, `ｃlasses.txt`, `classes .txt`, `classes..txt` `classes.txt` ile aynı dosya DEĞİL; `Classes.txt`,
  `CLASSES.txt` aynı dosya. Yani gerçek çakışma yalnız harf büyüklüğünde.
- Türkçe ı/İ: "classes" sözcüğünde i/I harfi yok; bu yüzden ı/İ dönüşümüyle çakışan bir ad kurulamıyor (akıl yürütme;
  ayrıca `CLASSES.png` isteği 404).
- `GET /api/labels` ve `GET /api/image` de çakışan adlar için yeni kopyada 404.

## Kalan yollar

1. **Sınıf dosyası adı sabit kodlu** — `backend/depolama/goruntuler.py:63` (`etiket_koku(ad) == "classes"`). Sınıf dosyası
   `st.CFG["classes"]`'tan gelir (`backend/servisler/veri/veri_seti.py:80`; `run.py:41` `--classes`;
   `backend/api/veri_seti.py:130` `classes` alanı). Dosya etiket klasöründe başka adla duruyorsa aynı köklü resim onu
   ezer. Doğrulandı (satır 26); etiketçi de yapabiliyor. Karşılaştırmanın `st.CFG["classes"]`'ın gerçek köküne (ve
   yalnız sınıf dosyası etiket klasöründeyse) bakması gerekir.
2. **`find_image` kullanmadan `label_path` ile silen/taşıyan uçlar, bayat listeyle** —
   `backend/api/aktif_ogrenme.py:226` (`label_path(ad).unlink`) ve `backend/api/video_etiket.py:204-205`
   (`shutil.move(label_path(ad) …)`). Adlar `durum.json`'dan gelir, süzülmez. Doğrulandı (satır 27, 28), ama
   yalnız `durum.json` elle bayatlatılarak. Ulaşılabilirlik: `oto_kabul_kareler`'e `classes.png` eski sürümde toplu model
   etiketi/otomatik kabul ile doğal olarak girebilirdi (satır 23 bunu `model_etiket` için gösterdi; `oto_kabul` aynı
   `model_etiketlenebilir()` listesini kullanıyor — bu kısmı koddan okudum, uçtan sınamadım). `video_kareleri`'ne
   `classes.png` girmesi için video karesinin adının tam `classes.<uzantı>` olması gerekir; olağan akışta beklemem (tahmin).
3. **Sınanmadı, koddan okuma:** `backend/depolama/etiketler.py:32`, `backend/utils/ortak.py:201`,
   `backend/servisler/kalite/saglik.py:24`, `backend/servisler/veri/ice_aktar.py:99` sınıf dosyasını `e.name != "classes.txt"`
   ile (harfe duyarlı, sabit adla) ayıklıyor. Diskteki dosya `Classes.txt` ya da özel adlıysa "etiketli kare" sayılır;
   `ortak.py:201` sınıf silmede etiket dosyalarını yeniden yazan yerdeyse sınıf dosyasına da dokunabilir. Bu düzeltmenin
   kapsamı dışında, ayrı bir denetim ister.

## Geriye dönük kırılmalar

- **Olağan kareler sağlam (doğrulandı, iki düzende):** `tek.png`, `classes2.png`, `my.classes.png` listede; resim 200,
  etiket okuma 200, kaydetme 200 (yönetici ve etiketçi), dosya içeriği doğru. Sınıf ekleme (`kamyon`) ve yeniden adlandırma
  (`araba`→`otomobil`) 200, `classes.txt` = `otomobil\ninsan\nkamyon\n`. `/api/durum`, `/api/dataset/saglik`, etiketçi zip 200.
- **Aşırı engelleme:** `clasſes.png`, `claſſes.png` (uzun s) yeni sürümde listeden düşüyor ve 404 veriyor; oysa NTFS'te
  etiket dosyaları `classes.txt`'den ayrı. Eski sürümde yönetici bunları sorunsuz kaydediyordu. `etiket_koku`'nun
  `upper().casefold()` anahtarı bilerek geniş; pratikte nadir bir ad, ama davranış değişikliği.
- **Sessiz kaybolma:** Kökü `classes` olan resim listeden ve sayaçlardan uyarısız çıkıyor (`toplam` 8→6). Yükleme ucu
  `classes.png` için hâlâ "1 resim yüklendi" diyor, dosya diske yazılıyor ama listede görünmüyor. API yanıtlarında
  kullanıcıya "adını değiştir" diyen bir ileti görmedim (arayüzün başka yerinde uyarı olup olmadığını aramadım).
- Eski sürümde `classes.png` için açılmış inceleme kayıtları yeni sürümde ne onaylanabilir ne okunabilir (404). Reddetme
  yolunu sınamadım.

## Playwright (msedge, headless, yeni kopya, port 5072)

- Kare listesi yüklendi: `a1.png, a2.png, classes2.png, my.classes.png, tek.png`. Diskteki `classes.png`, `Classes.jpg`,
  `CLASSES.bmp` listede yok (hem `S.images` hem DOM).
- `tek.png` açıldı, tuvalde fareyle kutu çizildi (1 kutu), Ctrl+S → `POST /api/labels/tek.png` 200, bildirim "Kaydedildi",
  `tek.txt` = `0 0.476209 0.463748 0.158604 0.166157`. Sayfa yenilenince kare etiketli ve 1 kutulu göründü.
- Sayfa hatası (pageerror) yok, başarısız istek yok. Konsolda iki 404 satırı var: biri `favicon.ico` (düzeltmeyle ilgisiz),
  öteki benim bilerek tarayıcıdan attığım `POST /api/labels/classes.png` (404, beklenen). Uygulamanın kendi akışından
  gelen konsol hatası yok.
- `classes.txt` değişmedi. Ekran görüntüsü: `gece_2026-11-25\ekran_goruntuleri\duzeltme_dogrulama\classes_yeni.png`.

## Sınayamadıklarım

- Gerçek modelle toplu etiket / otomatik kabul / eğitim (model yok, eğitim yasak): satır 23 süreç içi ve yamalı; `oto_kabul`
  ucu hiç çağrılmadı.
- Video etiketleme işinin kendisi (`servisler/video/etiketle_is.py:82,96`) ve test seti seçimi: yalnız koddan okundu.
  Adlar ya `goruntu_adlari()`'ndan ya da video karesi adından geliyor; çakışma beklemiyorum (tahmin).
- Eğitim veri hazırlığı (`servisler/veri/veri_hazirla.py`, `isciler/egitim.py`) kendi resim listesini kullanıyor; yalnız
  okuyor göründü, çalıştırılmadı.
- 8.3 kısa adları yalnız bu diskte (kısa ad üretimi açık) denendi. Büyük-küçük harfe duyarlı dosya sistemi (Linux) denenmedi;
  orada `Classes.txt` ayrı dosya olur ve `Classes.jpg` gereksiz yere engellenir (tahmin).
- Tünel üzerinden (vekil başlıklı) etiketçi erişimi denenmedi; etiketçi çerezle yerelden sınandı.

## İkinci tur

### Hüküm: GİDERİLDİ (bir dar kalıntıyla)

İlk turdaki "Kalan yollar" 1 ve 2, aşırı engelleme ve yükleme sorunu kapandı. Bir dar kalıntı var: sınıf dosyası özel
ve uzun adlıyken, kökü o dosyanın 8.3 kısa adı olan resim (ör. `SINIF_~1.png`) sınıf dosyasını hâlâ yok ediyor. Bunu
"kısmen" saymak da savunulabilir; koşulları dar olduğu için GİDERİLDİ dedim, karar sizin.

### Kurulum

- `yeni2\`: çalışma ağacının ikinci tur hâlinden yeni kopya (ilk turun `yeni\` kopyası yerinde bırakıldı). Dört dosya
  (`goruntuler.py`, `aktif_ogrenme.py`, `video_etiket.py`, `etiketleme.py`) çalışma ağacıyla bayt bayt aynı (`cmp`).
- `tur2.py` (8 senaryo, gerçek sunucu; eski 5071, yeni2 5072). Sonuç: `sonuc_tur2_eski.json`, `sonuc_tur2_yeni2.json`,
  yan yana özet `ozet2.txt`. `testler/test_sinif_dosyasi_cakismasi.py` yeni2'de 20 geçti.
- Sunucular kapatıldı; proje klasörüne dokunulmadı.

### Sonuç tablosu (hepsi gerçek sunucuda doğrulandı)

Özel adlı sınıf dosyası: `--classes labels\sinif_listesi.txt`. "Ezildi" = sınıf dosyasının baytları değişti ya da dosya yok oldu.

| # | Deneme | Eski | Yeni2 | Yeni2'de sınıf dosyası değişti mi |
|---|---|---|---|---|
| 1 | `POST /api/labels/sinif_listesi.png` (ayrı ve aynı klasör) | yönetici 200 **ezildi** (etiketçi tek resimken ezer; burada eşi olduğu için 403) | 404 | Hayır |
| 2 | `Sinif_Listesi.jpg` (diskte), `%73inif_listesi.png` | yönetici 200 **ezildi** | 404 | Hayır |
| 3 | Harf değişimi `SINIF_LISTESI.PNG`, `sinif_listesi.JPG`; sonda nokta; `::$DATA`; resmin 8.3 adı `SINIF_~1.PNG` | 404 | 404 | Hayır |
| 4 | `classes.png`, `Classes.PNG` (özel adlı düzende de) | yönetici 200 (`labels\classes.txt` yazıldı) | 404 | Hayır |
| 5 | Yükleme: `sinif_listesi.webp`, `SINIF_LISTESI.JPEG`, `classes.jpeg`, `Classes.webp` | 200 "yüklendi", sonra kayıt **ezildi** | 200, `eklenen: 0, hatali: 1`, "ad, sınıf listesi dosyasıyla çakışıyor…"; dosya diske yazılmadı | Hayır |
| 6 | Yükleme: olağan `olagan_yukleme.png` | 200, eklendi | 200, eklendi, kaydedilebiliyor | Hayır |
| 7 | Önbellek tazeyken sonradan kopyalanan `sinif_listesi.bmp` (0 sn), `SINIF_listesi.jpeg` (1,5 sn) | yönetici 200 **ezildi** | 404 (iki rol) | Hayır |
| 8 | `sinif_listesi.xml` bırak, izleyiciyi 10 sn bekle | aktarılmadı | aktarılmadı (`a3.xml` olağan biçimde aktarıldı) | Hayır |
| 9 | `/api/veri_seti/sec` ile çalışırken `classes` = `labels\sinif_listesi.txt`; hemen ardından (liste önbelleği bayat) kaydet. Üç yol yazımı: düz, `SINIF_LISTESI.TXT`, `images\..\labels\…` | etiketçi 200 **ezildi**, yönetici 200 **ezildi** | 404 (iki rol, üç yazım) | Hayır |
| 10 | Aynı senaryoda varsayılana geri dönüş | — | `sinif_listesi.png` yeniden olağan kare (resim 200) | — |
| 11 | Sınıf dosyası etiket klasörü DIŞINDA (`kök\sinif_listesi.txt`), aynı köklü `sinif_listesi.png` | 200 | 200 (iki rol); `labels\sinif_listesi.txt` yazıldı, dıştaki sınıf dosyası aynı, kare listede | Hayır |
| 12 | Bayat `durum.json` (varsayılan ad; listelerde `classes.png`, `CLASSES.PNG`, `Classes.jpg`) → `oto_kabul_geri` | `classes.txt` **silindi** | 200; yalnız `tek.txt` silindi | Hayır |
| 13 | Aynı durum → `video_etiket/geri_al` | `classes.txt` taşındı | 200; yalnız `a2.txt` taşındı. `classes.png` resmi yine `geri_alinan\images\`'a taşınıyor | Hayır |
| 14 | Bayat `durum.json` (özel ad; listelerde `sinif_listesi.png`, `SINIF_LISTESI.PNG`, `Sinif_listesi.jpg`) → iki uç | sınıf dosyası silindi / taşındı | bu üç ad için dokunulmadı | Hayır (bu adlar için) |
| 15 | **Aynı bayat listeye 8.3 adı `SINIF_~1.png` eklenince** → `oto_kabul_geri`, `geri_al` | silindi / taşındı | **silindi / `geri_alinan\labels\SINIF_~1.txt` olarak taşındı** | **Evet** |
| 16 | **Diskte gerçekten `SINIF_~1.png` adlı resim** (ayrı ve aynı klasör) → `POST /api/labels/SINIF_~1.png`, etiketçi | 200 **ezildi** | **200; `sinif_listesi.txt` yok oldu, yerine YOLO satırlı `SINIF_~1.txt` kaldı** | **Evet** |

Not (satır 9): `sec` çağrısından sonraki ≤3 sn içinde `/api/info` çakışan kareyi hâlâ listeliyor (önbellek sınıf dosyasına
değil klasöre ve süreye bağlı); yazma ve okuma yine 404, 3,5 sn sonra listeden düşüyor. Veri kaybı yok, kısa süreli
görüntü tutarsızlığı.

### Kalan yol

- **Etiket tarafında 8.3 kısa ad** — `backend/depolama/goruntuler.py:66-74` çakışmayı yalnız ad anahtarıyla
  (`etiket_koku`) karşılaştırıyor; `label_path` (`backend/depolama/etiketler.py:11-13`) ile sınıf dosyasının aynı dosyaya
  çözülüp çözülmediğine bakmıyor. Windows `sinif_listesi.txt` için `SINIF_~1.TXT` takma adını üretiyor; kökü `SINIF_~1`
  olan resmin etiket yolu sınıf dosyasının kendisi. Atomik yazım dosyayı uzun adıyla birlikte yok ediyor (satır 16).
  Bayat listede aynı ad `aktif_ogrenme.py:226` ve `video_etiket.py:204-205` süzgecinden de geçiyor (satır 15).
  - Koşullar: sınıf dosyası özel adlı VE 8.3'e sığmayan uzunlukta VE etiket klasöründe VE diskte 8.3 ad üretimi açık VE
    resmin kökü tam o takma ad. Varsayılan `classes.txt` (7.3) için takma ad yok; bu yol orada kapalı (ilk tur satır 13).
  - Etiketçi resim yükleyemiyor (403), yani bu resmi veri setine yöneticinin koymuş olması gerekir. Kazayla oluşması
    beklenmez (tahmin).
  - Kesin çözüm adı değil dosyayı karşılaştırmak olur (`label_path(ad)` ile `st.CFG["classes"]` aynı dosya mı).
- Aynı takma ad sorunu kareler arasında da var olmalı (`uzun_kare_adi.png` ile `UZUN_K~1.png` aynı etiket dosyasına
  gider). Sınamadım; bu düzeltmenin kapsamı dışında, akıl yürütme.

### Geriye dönük kırılmalar

- **Aşırı engelleme giderildi:** `clasſes.png` listede, resim 200, kayıt 200, etiketçi listesinde de var (iki düzen).
- Olağan kareler (`tek.png`, `sinif_listesi2.png`, yüklenen `olagan_yukleme.png`) açılıyor ve kaydediliyor.
- Özel adlı sınıf dosyasıyla sınıf ekleme (`kamyon`), yeniden adlandırma (`araba`→`otomobil`) ve son sınıfı silme 200;
  dosya `otomobil\ninsan\n`. Sayaçlar çakışan resimleri saymıyor (toplam 9, eski 17).
- Yeni bir kırılma görmedim. Kalan pürüzler: yukarıdaki ≤3 sn liste tutarsızlığı; `geri_al` çakışan adlı resmi
  (etiketi değil) yine taşıyor — silme yok, `geri_alinan\` altında duruyor.

### İkinci turda sınanmayanlar

- İlk turun geniş ad/kodlama listesi yeni2'de baştan koşulmadı; yalnız özel ad, harf değişimi, yükleme, önbellek ve
  bayat durum yolları yinelendi. Playwright yinelenmedi (ön yüz değişmedi).
- Toplu model etiketi / `oto_kabul` özel adlı sınıf dosyasıyla sınanmadı; `goruntu_adlari()` süzdüğü için kapalı
  olmasını beklerim (tahmin).
- Sınıf dosyasının bağlantı (junction/symlink) ardında olduğu düzen ve `.txt` dışı uzantılı sınıf dosyası denenmedi.
