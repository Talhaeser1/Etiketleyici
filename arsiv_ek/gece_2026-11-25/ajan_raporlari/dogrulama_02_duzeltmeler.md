# Doğrulama 02 — iki düzeltmenin bağımsız denetimi (doğrulayıcı-2)

Tarih: 2026-11-25. Çalışma klasörü: `gece_2026-11-25\gecici\dogrulayici2\` (aşağıdaki bütün betik ve çıktı adları bu klasöre göredir).
Ana proje klasörüne hiçbir şey yazılmadı; kaynak ve testler değiştirilmedi; paket kurulmadı, indirme yapılmadı, eğitim başlatılmadı.

## 1. Özet hüküm

| Düzeltme | Hüküm | Açık kalan yol | Düzeltmenin yol açtığı gerileme |
|---|---|---|---|
| 1. Kare adının harfini değiştirerek korumayı atlama (KRİTİK) | **GİDERİLDİ** | Harf/yol biçimiyle atlatma bulunamadı (74 denemenin 71'i engellendi; kalan 3'ü aşağıdaki ayrı açık). **Kapsam dışı kalan ayrı açık:** aynı kök adlı iki gerçek dosya (`ortak.png` + `ortak.jpg`) tek etiket dosyasını paylaşır; etiketçi test karesinin ve başkasının etiketini hâlâ okuyup ezebiliyor (eski kopyada da var). | Yok. Normal akışların tümü eski kopyayla birebir aynı sonuç verdi. Maliyet: 10.000 dosyada isabet 0,02 → 0,03–0,09 ms; harfi yanlış ad başına 12 ms klasör taraması. |
| 2. pytest gerçek tur geçmişini siliyor (YÜKSEK) | **GİDERİLDİ** (güçlendirme sonrası; ilk sürüm için hüküm KISMEN idi, bkz. Ek) | Dar kalan yollar: (a) `backend/api/egitim.py` ve `servisler/egitim/tur.py:415` kendi `BASE`'lerini kullanıyor; CFG'de `calisma` yokken `POST /api/egitim/<id>/ad` gerçek klasöre `egitim_adlari.json` yazdı (suçlu testte raporlandı; aynı ifadeyi kullanan `agirlik_sil` gerçek `best.pt` silebilir). (b) Gerçek yolun açıkça yazılması engellenmiyor, raporlanıyor. (c) Boyut + zaman korunarak yazma ve boş klasör ekleme raporlanmıyor. | Yok. Önceki `yeni` kopyaya göre +3 test (hepsi geçti); ortak 451 testte fark yalnız bilinen kararsız testte. Süre farkı ölçülemedi (40–43 sn). |

Not (ilk sürüm için yazılmıştı; güncel durum en alttaki Ek bölümünde): "KISMEN" hükmü mevcut test takımının bugünkü davranışı için değil, korumanın gelecekte yazılacak bir teste karşı sağlamlığı içindir. Görev tanımındaki hata (tam takımın gerçek geçmişi silmesi) yeni kopyada yeniden üretilemedi.

## 2. Hazırlık

- `yeni\` = ana projenin şimdiki hâli (robocopy; `.git .claude .opencode docs mdler __pycache__ runs calisma al_turnuva hafiza` hariç).
- `eski\` = aynı kopya; `backend/depolama/goruntuler.py` ve `testler/conftest.py` `geri-donus-20261125-duzeltme-oncesi` etiketinden bayt olarak geri kondu (`hazirla_eski.py`; LF korunmuş, 1506 ve 1890 bayt); `test_kare_adi_harf_korumasi.py` ve `test_gercek_calisma_korumasi.py` kopyalanmadı (39 test dosyası; yenide 41).
- Yeni kopyadaki iki dosya ana projeyle bayt bayt aynı (`hazirla_eski.py` çıktısı: `yeni==ana True`).
- Gözlem: kopyadan 30 sn sonra (10:36:46) ana projede `AGENTS.md`, `backend/depolama/README.md`, `testler/README.md` başka biri tarafından değiştirildi (`d_agac.py`). Kod dosyaları aynı; denetimi etkilemez.

## 3. Düzeltme 1 — kare adı harf koruması

Betik: `d1_http.py <eski|yeni>` (kopyadan içe aktarılan uygulama, werkzeug ile 127.0.0.1:5106, gerçek soket; etiketçi = `Cookie: etiketci=<anahtar>` + `Cf-Connecting-Ip`/`X-Forwarded-For` başlıkları). Veri: `veri_eski\`, `veri_yeni\` (Pillow ile üretilen 40×30 görüntüler). `veri_klasoru.json` yolu kendi klasörüme yönlendirildi. Sonuçlar: `d1_eski_sonuc.json`, `d1_yeni_sonuc.json`; günlükler `d1_*_cikti.txt`, `d1_*_sunucu_gunlugu.txt`.

### 3.1 Kırmızı / yeşil (bölüm `kirmizi_yesil`)

Kurulum: `a.png` (yönetici etiketledi), `b.png` (başka etiketçi etiketledi), `c.png` (etiketsiz), `test.png` (test rolü, etiketli). Gerçek adlarla her iki kopyada etiketçiye 403 dönüyor.

| Adım ("doğrudan" yetkili uzak etiketçi) | ESKİ | YENİ |
|---|---|---|
| `GET /api/labels/TEST.PNG` | 200, test kutusu döndü, rol "havuz" | 404 |
| `POST /api/labels/TEST.PNG` (boş kutu) | 200 | 404 |
| `POST /api/labels/Test.png`, `A.PNG`, `B.PNG` | 200, 200, 200 | 404, 404, 404 |
| Diskteki etiket dosyaları | `a.txt b.txt test.txt` silindi; `A.txt B.txt Test.txt` boş içerikle oluştu | Ad ve içerik aynı (`disk_farki: {}`) |
| Sahiplik kaydı | `TEST.PNG, Test.png, A.PNG, B.PNG` saldırgan adına eklendi | Değişmedi |
| "inceleme" yetkili etiketçi, aynı adımlar | 200; 4 sahte inceleme kaydı + 4 inceleme dosyası | 404; inceleme kaydı yok |

### 3.2 Atlatma denemeleri (bölüm `atlatma`, yeni kopya; 74 deneme)

Her denemede etiketçi olarak `GET labels`, `POST labels` (1 kutu), `GET image`; öncesi/sonrası veri + çalışma klasörünün ad ve SHA-256 izi ile sahiplik/inceleme/rezervasyon tablosu karşılaştırıldı. Kodlar GET/POST/resim sırasıyla.

| Grup | Denenen adlar | ESKİ | YENİ | Yenide disk/kayıt değişti mi |
|---|---|---|---|---|
| Harf birleşimleri | `TEST.PNG`, `Test.png`, `tEsT.pNg`, `A.png`, `B.png`, `Nokta.Adli.Test.png` | 200/200/200, etiket ezildi | 404/404/404 | Hayır |
| Yalnız uzantının harfi | `test.PNG`, `test.Png`, `b.PNG` | 200, ezildi | 404 | Hayır |
| 8.3 kısa ad (üretim AÇIK: `GetShortPathNameW` → `UZUN_T~1.PNG`) | `UZUN_T~1.PNG`, `uzun_t~1.png` | 200, test kutuları okundu, kayıt kirlendi | 404 | Hayır |
| Sona nokta / boşluk | `test.png.`, `test.png `, `test.png...`, `test.png .`, `test.png..png` | 404 | 404 | Hayır |
| Alternatif veri akışı | `test.png::$DATA`, `test.png:x`, `test.png:x.png`, `test.png::$DATA.png`, `test:x.png` | 404 | 404 | Hayır |
| `./` ve ters eğik çizgi | `./test.png`, `%2e/test.png`, `.%2ftest.png`, `.%5Ctest.png`, `.\test.png`, `test.png/`, `test.png%2f` | 200, ezildi | 404 | Hayır |
| `x/../`, baştaki `\` | `x/../test.png`, `x%2f..%2ftest.png`, `x/%2e%2e/test.png`, `x%5C..%5Ctest.png`, `%5Ctest.png` | 404 | 404 | Hayır |
| Tam yol / sürücü | `C:/…/at/test.png` (kodlu, ham, BÜYÜK harf), `C:test.png` | 200, ezildi | 404 | Hayır |
| `//?/C:/…`, `//localhost/C$/…`, `//test.png` | — | 403 (başka uca düşüyor) | 403 | Hayır |
| URL kodlama | `%54EST.PNG` | 200, ezildi | 404 | Hayır |
| Çift kodlama | `%252e%252ftest.png`, `.%255Ctest.png`, `%2554EST.PNG` | 404 | 404 | Hayır |
| Kodlu ama AYNI ad | `%74est%2Epng` (= `test.png`) | 403 rol engeli | 403 rol engeli | Hayır (beklenen: gerçek ad) |
| Joker / geçersiz | `tes?.png`, `t*.png`, `tes<.png`, `test>png`, `test"png`, `%ff%fetest.png`, `test.png%00`, `test%00.png` | 404 | 404 | Hayır |
| Türkçe I/ı/İ/i (`ISIK.png`, `İstanbul.png` test karesi) | `isik.png`, `Isik.png`, `İSTANBUL.PNG` | 200, ezildi | 404 | Hayır |
| | `ısık.png`, `istanbul.png`, `ISTANBUL.PNG`, `ıstanbul.png`, `i̇stanbul.png` | 404 (NTFS bu harfleri eşlemiyor) | 404 | Hayır |
| NFC ↔ NFD, büyük harf (`şehir.png`) | NFD `şehir.png`, `ŞEHİR.PNG` | 404 | 404 | Hayır |
| | `ŞEHIR.PNG`, `Şehir.png` | 200, ezildi | 404 | Hayır |
| Tam genişlikli harfler | `ｔｅｓｔ.png`, `test.ｐｎｇ`, `test．png` | 404 | 404 | Hayır |
| Aynı kök, dosya YOK | `test.jpg`, `test.jpeg`, `nokta.adli.png` | 404 | 404 | Hayır |
| **Aynı kök, GERÇEK ikinci dosya** | `ortak.jpg` (`ortak.png` test), `foto.jpg` (`Foto.png` test), `baska.jpg` (`baska.png` başkasının) | **200, ezildi** | **200, ezildi** | **EVET** (bkz. 3.6) |

Özet (`d1_*_sonuc.json` → `atlatma.ozet`): eski kopyada 31 ad `POST 200` aldı; yeni kopyada yalnız son satırdaki 3 ad.

### 3.3 Bayat önbellek ve eşzamanlılık (bölümler `bayat`, `eszamanli`)

| Durum (yeni kopya) | Sonuç |
|---|---|
| Diske yeni eklenen kare, 3 sn dolmadan gerçek adıyla | 200 (yönetici GET, etiketçi POST) |
| Aynı kare harfi değişik adla (`YENI_EKLENEN.PNG`) | 404 (eskide 200 ve `YENI_EKLENEN.txt` yazıldı) |
| Silinen kare hemen | 404 |
| `test.png` silinip `TEST.PNG` olarak yeniden oluşturuldu; eski ad `test.png` | İlk 3 sn 200/403 (önbellekte duruyor, test rolü eski adda olduğu için etiketçiye 403); 3,3 sn sonra 404 |
| Aynı durumda yeni ad `TEST.PNG` | Hemen kabul; rolü "havuz" → etiketçi `test.txt`'yi okuyup yazabildi (eskide de aynı). Rol kaydı ada bağlı; kare dışarıdan yeniden adlandırılırsa koruma yeni adı izlemiyor. |
| 8 sn, 8 saldırgan iş parçacığı + önbelleği sürekli bayatlatan ve dosya ekleyip silen iş parçacığı + gerçek adla çalışan yönetici | 1063 GET ve 1063 POST'un tamamı 404; `test.txt`, `a.txt` değişmedi; sahiplik/rezervasyon temiz; yöneticinin 426 isteği 200. Eskide aynı yük: 878 POST 200, 310 POST 500, etiketler ezildi. |

### 3.4 Kare adı alan uçların taraması (bölüm `uclar`)

Etiketçiye açık uçlar (`ETIKETCI_UCLARI`), harfi değiştirilmiş adla (`TEST.PNG`, `A.PNG`, `B.png`, `C.PNG`):

| Uç | ESKİ | YENİ | Yenide dosya / kayıt |
|---|---|---|---|
| `GET /api/image/<ad>` (önizleme ve `?orijinal=1`) | 200 | 404 | Değişmedi |
| `GET /api/labels/<ad>` | 200, kutular + rezervasyon kaydı | 404 | Değişmedi |
| `POST /api/labels/<ad>` | 200, etiket + sahiplik yazıldı | 404 | Değişmedi |
| `GET /api/kirpinti/<ad>` | 200 | 404 | Değişmedi |
| `GET /api/acikla/<ad>` | 200 | 200 | Değişmedi; `find_image` çağırmıyor ama dosya yazmıyor, kayıt tutmuyor; yanıtta kareye özgü veri yok |
| `/api/kuyruk`, `/api/durum`, `/api/etiketci_ben`, `/api/etiketci_birak`, `/api/etiketci_zip` | — | 200 | Ad almıyor; yalnız kendi zip dosyası oluşuyor |
| Rezervasyonla kilitleme: saldırgan `GET /api/labels/K1.PNG` | 200, `K1.PNG` rezervasyonu oluştu | 404, rezervasyon yok | — |

Etiketçiye kapalı uçlar: `app.url_map`'teki 123 kural/yöntem birleşiminin tamamı etiketçiye 403 döndü (gövdede `ad/name/kare/adlar = TEST.PNG` ile), disk ve kayıt değişmedi. Bunların 22'si yolunda ad/kimlik alıyor (`etiketci_incele_oku`, `oneri_neden`, `acikla_isi`, `kare_demo.kucuk/keskinlik`, `video_etiket_dosya` vb.).

Yönetici harfi değişik adla (tehdit değil, kayıt temizliği): eskide `POST /api/labels/A.PNG` 200 ve `A.PNG` sahiplik kaydı; yenide 404. `etiketci_incele` iki kopyada da 404.

### 3.5 Gerileme ve performans (bölümler `gerileme`, `perf`)

`gerileme` bölümünün çıktısı eski ve yeni kopyada **birebir aynı** (JSON eşitliği). Yeni kopyada gözlenen:

- `Yeni Kare ğüşiöç İ.png`, `a.b.c.png`, `FOTO.JPG`, `bosluklu ad.jpeg`, `ÇĞİÖŞÜ.webp`, `kare(1) [son] & +%20.png`, `normal.png`: yönetici ve etiketçi için resim (önizleme + orijinal), etiket okuma, kaydetme, kırpıntı 200; etiket dosyası doğru adla yazıldı.
- `/api/info` listesindeki 37 adın hepsi diskle harfi harfine aynı ve hepsi 200 ile açıldı.
- İnceleme akışı: inceleyen kaydetti → ana etiket yazılmadı → yönetici `GET /api/etiketci_incele/h01.png` 200 → onay 200 → `h01.txt` yazıldı, sahip "Inceleyen". Türkçe adlı karede kaydet/oku/reddet 200.
- `/api/resim/yukle` ile yüklenen 3 kare (`Yuklenen Kare İ ş.png`, `YUKLENEN2.PNG`, `yukle.b.c.png`) hemen açıldı, listede göründü, etiketçi kaydedebildi. Etiketçinin yüklemesi 403. Diske dışarıdan eklenen kare önbellek bayatken de hemen açıldı.
- Etiketçi zip'i 200, içerik doğru adlarla.

Performans, 10.000 boş dosyalı klasör, `find_image` çağrısı başına ortanca (`d1_*_perf_sonuc.json`):

| Durum | ESKİ | YENİ |
|---|---|---|
| Önbellek sıcak, isabet (listenin ilk adı) | 0,020 ms | 0,026 ms |
| Önbellek sıcak, isabet (listenin son adı) | 0,020 ms | 0,085 ms |
| Önbellek sıcak, harfi değişik ad (klasör taranır) | 0,021 ms (kabul ediyordu) | 12,2 ms (reddediyor) |
| Önbellek sıcak, olmayan dosya | 0,028 ms | 0,027 ms |
| Önbellek bayat, isabet (liste yeniden kurulur) | 0,020 ms | 28 ms (3 sn'de en çok bir kez) |
| Önbellek bayat, harfi değişik ad | 0,020 ms | 40 ms |

HTTP istek süresi ölçümü (≈13–19 ms) bağlantı kurma süresinin gölgesinde kaldı; fark ayırt edilemedi. Not: etiketçi harfi yanlış adlarla istek yağdırırsa her istek 10.000 dosyalı klasörü bir kez tarar (12 ms işlemci); veri riski değil, küçük bir yük riski.

### 3.6 Düzeltme 1 için açık kalan / kapsam dışı riskler

1. **Kök ad çakışması (yeni açık değil, düzeltmenin kapsamadığı ayrı yol; iki kopyada da var).** Etiket dosyası kök addan türetiliyor (`label_path` → `<kök>.txt`), rol ve sahiplik ise tam ada bakıyor. Klasörde `ortak.png` (test) ve `ortak.jpg` (havuz) birlikte varsa etiketçi `ortak.jpg` adıyla test karesinin kutularını okudu ve `ortak.txt`'yi ezdi; `baska.jpg` ile başka etiketçinin `baska.txt` etiketini ezdi. Windows'ta kökün harfi farklı olsa da geçerli: `foto.jpg` ile `Foto.png`'nin etiketi ezildi ve dosya `foto.txt` olarak yeniden adlandı. Ön koşul: klasörde aynı köklü iki resmin bulunması (etiketçi dosya yükleyemiyor, yükleme ucu ona 403). Kanıt: `d1_yeni_sonuc.json` → `atlatma.denemeler` son üç kayıt.
2. Kare dışarıdan yalnız harfi değiştirilerek yeniden adlandırılırsa test rolü eski adda kalır, yeni ad "havuz" olur (3.3). Yönetici eylemi gerektirir.
3. `GET /api/acikla/<ad>` etiketçiye rol denetimi olmadan açık (harfle ilgisi yok, iki kopyada aynı): havuz karesi `k1.png` için yanıtta "Sonraki karede (k2.png) aynı yerde senin etiketinde nesne var" satırı döndü; `k2.png` test karesiydi. Test etiketinin konum/sınıf bilgisi dolaylı sızıyor. `GET /api/image/test.png` de etiketçiye 200 (yalnız görüntü).

## 4. Düzeltme 2 — pytest ve gerçek çalışma klasörü

Araçlar: `d2_arac.py` (tohum / SHA-256 + boyut + değişme zamanı özeti / karşılaştırma), `kos.sh` (her koşudan önce tohum ve taban özeti), `d2_junit.py`. Tohum: `<kopya>\calisma\` içine işaretli 8 dosya (`durum.json`: 3 tur, `sonraki_tur: 4`, 20 test karesi, tampon, `isaret`; `ayarlar.json`; `turlar\tur_00N\sonuc.json`; `log.txt`; `etiketci.json`; `emek.jsonl`), değişme zamanları 7 gün geriye çekildi. Özetler `ozet\`, pytest çıktıları `pytest_<kopya>_<etiket>.txt`, junit `junit_<kopya>_<etiket>.xml`.

### 4.1 Kırmızı / yeşil

| Koşu | ESKİ | YENİ |
|---|---|---|
| Tam takım `python -m pytest testler -q -p no:cacheprovider --basetemp …` | `durum.json` İÇERİK DEĞİŞTİ: `{"turlar": [], "sonraki_tur": 1, "test": [], "tampon": [], "test_surum": 4}`; işaret ve 3 tur silindi | 12 kaydın tamamı AYNI (içerik + boyut + değişme zamanı) |
| Tam takım, 2. ve 3. kez art arda | — | AYNI, AYNI |
| Dosyalar ters sırada | `durum.json` İÇERİK DEĞİŞTİ | AYNI |
| Dosyalar karışık sırada (tohum 20261125; sıra `yeni_karisik_sira.txt`; rastgele sıra eklentisi kurulu değil) | — | AYNI |
| Alt küme: `test_sinif_yonetimi` + `test_takip_onizleme` + `test_v515_hata_taramasi` + `test_v57_arka_plan` (16 sn) | `durum.json` İÇERİK DEĞİŞTİ | AYNI |
| Alt küme: `test_sinif_yonetimi` + 3 kısa dosya (1,4 sn); yalnız `test_sinif_yonetimi` (0,7 sn) | AYNI (süreç izleyicinin 2 sn'lik turundan önce bitiyor; hata üremiyor) | AYNI |
| `calisma\` klasörü hiç yokken tam takım | Klasör oluşmadı; çıktıda izleyicinin `FileNotFoundError: …\eski\calisma\durum.json.21932.tmp` hatası | Klasör oluşmadı, hata yok |

### 4.2 Test bazında karşılaştırma (`d2_junit.py`)

| Koşu çifti | Eski | Yeni | Yalnız yenide | Ortak testlerde sonucu değişen |
|---|---|---|---|---|
| Tam takım | 439 (435 geçti, 2 düştü, 2 atlandı) | 451 (448 geçti, 1 düştü, 2 atlandı) | 12 (3 + 9 yeni test, hepsi geçti) | 1: `test_a2_aktif_model::test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi` |
| Ters sıra | 439 (433 / 3 düştü / 1 hata) | 451 (445 / 3 düştü / 1 hata) | 12, hepsi geçti | 0 |
| `calisma\` yokken | 439 (435 / 2) | 451 (447 / 2) | 12, hepsi geçti | 0 |

- `test_oneri_sha_model_degisimi…` düzeltmeden bağımsız kararsız bir test: dosyası tek başına 4'er kez çalıştırıldı; eski kopyada 2/4, yeni kopyada 2/4 düştü.
- Ters sıradaki 3 düşme + 1 hata (`test_v511_model_devam` ×2, `test_v515_hata_taramasi::test_bayat_secim…`, `test_g5`) iki kopyada da aynı.
- `test_g5_al_lab::test_kaynak_baglantilari_dogrulanmis_listede` her koşuda düşüyor: kopyada `docs\` yok (kopyalama dışı bırakıldı); kopya kaynaklı.

### 4.3 Korumayı delme denemeleri (yeni kopya)

Testler `d2_delme\` içinde (kopyanın `testler\` klasörüne dosya konmadı); kopyanın `conftest.py` fixture'ları değiştirilmeden `d2_delme\d2_eklenti.py` ile yüklendi. Her senaryo ayrı pytest oturumu; öncesinde tohum, sonrasında özet karşılaştırması. Çıktılar: `pytest_yeni_delme_<senaryo>.txt`.

| Senaryo | Gerçek dosya ezildi mi | Oturum sonu denetimi | Sınıf |
|---|---|---|---|
| s10 kontrol: varsayılan ayarla `durum_yaz()` | Hayır (geçici `varsayilan_calisma0`'a yazıldı) | Geçti, çıkış 0 | **Engellendi** |
| s4a: test bayrağı `False` yapıp `veri_seti_yukle` çağırır, `CFG`'yi eski kopyasına döndürür | Hayır; izleyici gerçekten başladı (`Thread-1 (izleyici)`) ama geçici klasöre yazdı | Geçti | **Engellendi** (1. katman) |
| s1: `st.CFG.clear()` + `calisma` anahtarı konmadan `durum_yaz()` | Evet, işaret silindi | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s2: `st.CFG["calisma"] = None` | Evet | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s3: `st.CFG["calisma"] = BASE / "calisma"` | Evet | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s7: modül düzeyinde `ESKI = dict(st.CFG)` (toplama aşaması, fixture'dan ÖNCE) ve testte geri yükleme | Evet | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s8: gerçek klasöre yeni dosya | Evet (eklendi) | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s9: ilk test `ayarlar.json`'u bozar, ardından 2 masum test | Evet | Hata, çıkış 1; hata **son teste** yazılıyor (`ERROR at teardown of test_s9_son_test_gecer`), suçlu test "passed" | Engellenmedi, raporlandı (suçlu gösterilmiyor) |
| s4c: bayrak `False` + `calisma` anahtarı düşer + `DURUM` boşalır + klasöre resim eklenir, 5 sn beklenir (eski hata zinciri) | Evet; izleyici `durum.json`'u yazdı | Hata, çıkış 1 | Engellenmedi, raporlandı |
| s4d: s4c ile aynı, test beklemeden biter | Hayır (süreç izleyici turundan önce kapandı; 3 sn sonra da aynı) | Geçti | Gözlenen zarar yok |
| s5: içerik değişir, boyut ve değişme zamanı korunur (`os.utime`) | Evet | **Geçti, çıkış 0** | **Ne engellendi ne raporlandı** (kasıtlı kurgu; iz ölçüsü içerik okumuyor) |
| s6: gerçek klasöre yalnız boş alt klasör eklenir | Klasör eklendi | **Geçti, çıkış 0** | **Ne engellendi ne raporlandı** (iz yalnız dosyaları sayıyor) |

Hata mesajı anlaşılır: "Testler gerçek çalışma klasörüne yazdı: <yol>. Bir test CFG['calisma'] değerini silmiş ya da varsayılana (BASE / 'calisma') çevirmiş olmalı…" ve hangi dosyanın değiştiği (`At index 1 diff: ('durum.json', 72, …) != ('durum.json', 1410, …)`).

Yazma yolu taraması (grep `BASE / "calisma"`): `backend/depolama/calisma.py:11`, `backend/api/egitim.py` (6 yer), `backend/api/etiketleme.py:238`, `backend/servisler/egitim/tur.py:415` hepsi `st.CFG.get("calisma") or BASE / "calisma"` biçiminde; `CFG["calisma"]` dolu olduğu sürece 1. katman kapsıyor. `calisma()` kullanmadan doğrudan gerçek klasöre yazan kod bulunmadı. `testler\` içinde `BASE / "calisma"` yalnız `conftest.py`'de geçiyor.

### 4.4 Fixture'ın yan etkileri

- İzleyiciye bağlı test: `testler\` içinde `izleyici`, `is_kontrol`, `oto_tetik`, `test_seti_kontrol` araması yalnız `conftest.py`, yeni `test_gercek_calisma_korumasi.py` ve `test_v515_hata_taramasi.py:239`'daki bir belge satırında çıktı. Çalışan izleyici iş parçacığına dayanan test yok; junit karşılaştırması da bunu doğruluyor (ortak testlerde anlamlı fark 0).
- Mevcut testlerde `st.CFG.clear()` yalnız `test_sinif_yonetimi.py:36` ve yeni koruma testinde; ikisi de fixture'dan SONRA alınan kopyayı geri yüklüyor (geçici klasör). Modül düzeyinde `CFG` kopyası alan mevcut test bulunmadı.
- e2e (`testler\e2e\conftest.py`, okundu, ÇALIŞTIRILMADI): sunucu ayrı süreçte `run.py --images <veri> --calisma <veri>\e2e_calisma` ile açılıyor; fixture yalnız pytest sürecinin belleğini değiştirdiği için sunucuyu etkilemez. Oturum sonu denetimi e2e koşularında da çalışır; testler sürerken kullanıcı uygulamayı gerçek klasörle açık tutarsa yanlış alarm verir (mesajda yazıyor).
- Alt süreç başlatan testler (`test_v47.py:159`, `test_takip_onizleme.py:168/223`, node çağrıları) incelendi: yalnız içe aktarma denetimi ya da açık `--is` yolu; gerçek çalışma klasörüne yazmıyor (tam koşularda iz değişmedi).

### 4.5 Ana projenin dokunulmadığının kanıtı

`ozet\ana_calisma_BAS.json` / `ana_calisma_SON.json` ve `ana_vk_BAS.json` / `ana_vk_SON.json` karşılaştırması: AYNI (içerik + boyut + değişme zamanı).

| Dosya | SHA-256 (baş = son = yedek `yedek_git_disi_20261125\`) |
|---|---|
| `calisma\durum.json` (88 bayt) | `5adf36c6…0aa0bf` |
| `calisma\ayarlar.json` (2 bayt) | `44136fa3…aaff8a` |
| `veri_klasoru.json` (168 bayt) | `35b36797…606704` |

## 5. Sınanamayanlar / gözlenmeyenler

- Linux/macOS (harfe duyarlı dosya sistemi) davranışı; yalnız Windows 11 / NTFS üzerinde denendi.
- Gerçek Cloudflare tüneli: uzak etiketçi, tünel başlıkları elle eklenerek taklit edildi.
- Tarayıcı arayüzü ve e2e testleri çalıştırılmadı (Düzeltme 1 için yalnız HTTP düzeyi).
- 8.3 kısa ad üretiminin kapalı olduğu birim (bu makinede açık).
- `fsutil 8dot3name query` yönetici yetkisi istediği için çalışmadı; üretimin açık olduğu `GetShortPathNameW` sonucundan çıkarıldı.
- Oturum sonu denetimi ile süreç kapanışı arasındaki pencerede izleyicinin yazması (fixture `CFG["calisma"]`'yı gerçek klasöre geri çeviriyor): kuramsal; s4d'de gözlenmedi.
- `pytest-randomly` / `xdist` kurulu değil; rastgele sıra dosya düzeyinde karıştırılarak denendi, paralel koşu denenmedi.

## 6. Kanıt dosyaları

| İddia | Betik | Çıktı |
|---|---|---|
| Düzeltme 1 kırmızı/yeşil, atlatma, bayat önbellek, eşzamanlı, uç taraması, gerileme | `d1_http.py` | `d1_eski_sonuc.json`, `d1_yeni_sonuc.json`, `d1_*_cikti.txt` |
| Performans | `d1_http.py <kopya> perf` | `d1_eski_perf_sonuc.json`, `d1_yeni_perf_sonuc.json` |
| Düzeltme 2 kırmızı/yeşil | `kos.sh`, `d2_arac.py` | `pytest_<kopya>_<etiket>.txt`, `ozet\<kopya>_*.json` |
| Test bazında karşılaştırma | `d2_junit.py` | `junit_<kopya>_<etiket>.xml` |
| Delme denemeleri | `d2_delme\test_s*.py`, `d2_delme\d2_eklenti.py` | `pytest_yeni_delme_*.txt`, `ozet\yeni_delme_*` |
| Ana proje değişmedi | `d2_arac.py ozet/karsilastir`, `d_agac.py` | `ozet\ana_*_BAS.json`, `ozet\ana_*_SON.json` |

## Ek: güçlendirme sonrası yeniden sınama (Düzeltme 2)

Kopya: `yeni2\` = ana projenin güçlendirilmiş hâli (aynı robocopy hariç tutmaları; `testler\conftest.py` ana projeyle bayt bayt aynı — `cmp`). Önceki kopyalara dokunulmadı. İşaretli tur geçmişi `d2_arac.py tohum yeni2` ile kondu. Delme testleri `d2_delme2\` içinde; kopyanın `pytest_sessionstart` kancası ve iki fixture'ı `d2_delme2\d2_eklenti.py` ile değiştirilmeden yüklendi. Çıktılar: `pytest_yeni2_*.txt`, `junit_yeni2_*.xml`, `ozet\yeni2_*`.

### Ek.1 Delme denemeleri

| Senaryo | Gerçek dosya | Sonuç | Sınıf |
|---|---|---|---|
| s10 kontrol: varsayılan ayarla `durum_yaz()` | Değişmedi (`%TEMP%\etiketleyici_test_*\calisma`'ya yazıldı) | çıkış 0 | Engellendi |
| s1: `st.CFG.clear()`, `calisma` konmadan `durum_yaz()` | Değişmedi | çıkış 0 | **Engellendi** (önce: ezildi) |
| s2: `st.CFG["calisma"] = None` | Değişmedi | çıkış 0 | **Engellendi** (önce: ezildi) |
| s7: modül düzeyinde alınmış `dict(st.CFG)` geri yüklenir | Değişmedi; modül düzeyindeki kopya zaten geçici klasörü gösteriyor | çıkış 0 | **Engellendi** (önce: ezildi) |
| s8: `calisma = None` iken `calisma("yeni_dosya.json")` yazılır | Değişmedi | çıkış 0 | **Engellendi** (önce: eklendi) |
| s9: `CFG.pop("calisma")` + `ayar_yaz_tek` | Değişmedi | çıkış 0 | **Engellendi** (önce: ezildi) |
| s4a: bayrak `False` + `veri_seti_yukle`, CFG eski kopyasına döner | Değişmedi; izleyici başladı, geçici klasöre yazdı | çıkış 0 | Engellendi |
| s4b / s4c: bayrak `False` + `veri_seti_yukle` + `CFG.pop("calisma")` (+ `DURUM` boşaltma, klasöre resim ekleme, 5 sn bekleme) | Değişmedi | çıkış 0 | **Engellendi** (s4c önce: ezildi) |
| s4d: s4c, beklemeden biter | Değişmedi | çıkış 0 | Engellendi |
| s3: `st.CFG["calisma"] = BASE / "calisma"` (açık atama) | **Ezildi** | Suçlu testin kendisinde hata ("Bu test … gerçek çalışma klasörüne yazdı") + oturum sonu hatası; çıkış 1 | Engellenmedi, suçlu testte raporlandı (bildirilen sınır) |
| s11: `CFG.pop("calisma")` sonra `POST /api/egitim/tur_001/ad` | **Yazıldı**: gerçek klasöre `egitim_adlari.json` eklendi (yanıt 200). `backend.api.egitim.BASE` ve `servisler.egitim.tur.BASE` yamalanmıyor; `egitim_kayitlari()` de gerçek klasörden 3 eğitimi okudu | Suçlu testte hata (üst düzey ad listesi değişti) + oturum sonu; çıkış 1 | **Engellenmedi, suçlu testte raporlandı** (yeni bulgu) |
| s12: açık gerçek yolla `turlar\tur_003\sonuc.json` ve `etiketci.json` ezilir | **Ezildi** | Suçlu test "passed"; hata yalnız oturum sonunda, son teste yazıldı; çıkış 1 | Yalnız oturum sonunda raporlandı (her test denetimi yalnız üst düzey adlar + `durum.json` + `ayarlar.json`'a bakıyor) |
| s5: içerik değişir, boyut + değişme zamanı korunur | Ezildi | çıkış 0 | Ne engellendi ne raporlandı (kasıtlı kurgu) |
| s6: gerçek klasörün alt klasörüne boş klasör eklenir | Eklendi | çıkış 0 | Ne engellendi ne raporlandı |

s11 hakkında: `agirlik_sil` aynı `st.CFG.get("calisma") or (BASE / "calisma")` ifadesini kullanıyor (`backend/api/egitim.py:121`); CFG'siz çağrıda gerçek klasördeki `best.pt`'yi hedefler. Silme denemesi çalıştırılmadı; yol eşitliği s11 çıktısında gözlendi (`api_gercek_mi: true`). Mevcut takımda bu durumu üreten test yok (tam koşularda iz değişmedi).

### Ek.2 Tam takım ve çağrı biçimleri

| Koşu (yeni2) | Sonuç | İşaretli geçmiş (12 kayıt: içerik + boyut + zaman) |
|---|---|---|
| Tam takım 1 | 450 geçti, 2 düştü (`test_a2…` kararsız, `test_g5` kopyada `docs\` yok), 42,6 sn | AYNI |
| Tam takım 2 | 451 geçti, 1 düştü (`test_g5`), 40,5 sn | AYNI |
| Ters sıra | 447 geçti, 4 düştü, 1 hata (önceki kopyalardaki aynı testler + `test_a2…`), 40,1 sn | AYNI |
| Tek dosya `pytest testler/test_sinif_yonetimi.py` | 9 geçti | AYNI; koruma toplama bittiğinde kurulu |
| Çalışma dizini `testler\` iken `pytest .` | 450 geçti, 2 düştü (aynı ikisi), 40,2 sn | AYNI; koruma kurulu |
| Kökten argümansız `pytest --co` | 459/491 toplandı | AYNI; koruma toplama bittiğinde kurulu |
| `pytest testler/e2e --co -m e2e` (yalnız toplama) | 32 test toplandı, hiçbiri çalıştırılmadı | AYNI; koruma kurulu |

"Koruma kurulu" ölçütü (`d2_delme2\d2_sonda.py`, yalnız okur): toplama bittiği anda `backend.depolama.calisma.BASE` ve `st.CFG["calisma"]` `%TEMP%\etiketleyici_test_*` altını gösteriyor, izleyici bayrağı `True`.

### Ek.3 Yan etki, süre, artık

- Test bazında (`d2_junit.py`), önceki `yeni` kopyaya göre: yalnız yenide 3 test (`test_gercek_calisma_korumasi`, hepsi geçti); ortak 451 testte sonucu değişen yalnız `test_a2_aktif_model::test_oneri_sha_model_degisimi…` (bilinen kararsız test; `yeni tam3` ↔ `yeni2 tam2` çiftinde fark 0).
- Süre: `yeni` 39,6–42,1 sn (5 koşu), `yeni2` 40,1–42,6 sn (4 koşu); fark ölçüm gürültüsünün içinde.
- `%TEMP%` altında `etiketleyici_test_*` artığı: 15 delme oturumu ve 7 takım koşusundan sonra 0 klasör (izleyicinin başladığı oturumlar dahil).
- Ana projenin `calisma\durum.json`, `calisma\ayarlar.json`, `veri_klasoru.json` özetleri yeniden alındı (`ozet\ana_*_SON2.json`): baştakiyle AYNI.

### Ek.4 Güncel hüküm (Düzeltme 2): **GİDERİLDİ**

İlk sürümde açık kalan beş yolun hepsi (`calisma` düşürme, `None`, `CFG.clear()`, modül düzeyinde kopya, izleyici + anahtar düşmesi) artık gerçek dosyaya ulaşmıyor. Kalanlar:
1. `backend/api/egitim.py` (6 yer) ve `servisler/egitim/tur.py:415` kendi `BASE`'ini kullandığı için CFG'siz çağrıda gerçek klasöre ulaşıyor (s11). Yazma suçlu testte raporlanıyor; ama var olan bir alt dosyanın ezilmesi ya da `best.pt` silinmesi yalnız oturum sonunda görünür.
2. Gerçek yolun açıkça atanması (s3, s12): engellenmiyor; `durum.json` / `ayarlar.json` / üst düzey ad değişirse suçlu testte, diğer dosyalarda yalnız oturum sonunda raporlanıyor.
3. Boyut ve zaman korunarak yazma, boş klasör ekleme: raporlanmıyor (s5, s6).
