# Denetim 04 — Test ve Performans

Tarih: 2026-11-25 (gece) · Ajan: denetçi-test-performans · Kapsam: `etiketleyicianasürüm` (salt okuma), ölçümler `gecici\uygulama_P` + `gecici\veri_P` kopyasında.
Kaynak kod, test ve proje dosyası **değiştirilmedi**; hata düzeltilmedi. Ham çıktılar: `C:\Users\talha\Desktop\etiketleyiciProje\gece_2026-11-25\gecici\denetci_test\`.

Etiketler: **DOĞRULANDI/ÖLÇÜLDÜ** (çalıştırıp gördüm) · **KOD OKUMA** (kaynaktan çıkarım) · **ŞÜPHE** (kanıt eksik). **BİLİNEN** = proje belgelerinde zaten yazılı.

---

## 1. Özet tablo

| # | Önem | Etiket | Bulgu | Yer |
|---|------|--------|-------|-----|
| F1 | YÜKSEK | ÖLÇÜLDÜ | Aynı kareye eşzamanlı kayıtta isteklerin **%32,5'i HTTP 500** (240 istekten 78). Geçici dosya adı yalnız süreç kimliğine bağlı, iş parçacıkları çakışıyor. Dosya içeriği bozulmadı, artık `.tmp` kalmadı. | `backend/utils/ortak.py:73-81`, `backend/depolama/etiketler.py:49`, `backend/api/etiketleme.py:196` |
| F2 | YÜKSEK | DOĞRULANDI · kısmen BİLİNEN | Varsayılan test takımı **projenin gerçek `calisma/durum.json` dosyasını yeniden yazıyor** (her koşuda 2 kez; `test_surum` 2↔4 değişiyor). `calisma/` gitignore'da olduğu için `git status` bunu göstermiyor. | `testler/test_sinif_yonetimi.py:21-37`, `backend/servisler/veri/veri_seti.py:115-117`, `backend/servisler/egitim/tur.py:395-410` |
| F3 | YÜKSEK | DOĞRULANDI | Takım **sıraya bağımlı**: dosyalar ters sırada verilince 2 test düşüyor + 1 test hata veriyor (3 ters koşunun 3'ünde). | `testler/test_v511_model_devam.py`, `testler/test_v515_hata_taramasi.py`, `testler/conftest.py:32` |
| F4 | YÜKSEK | KOD OKUMA (statik eşleme) | 129 HTTP ucunun **56'sının** birim testlerinde adresi hiç geçmiyor (54'ü e2e'de de yok). Aralarında `/api/image`, `/api/kuyruk`, `/api/durum`, `/api/resim/yukle`, `/api/model_etiketle`, `/api/oto_kabul`, `/api/test_seti`, `/api/egit`, `/api/ayarlar`, `/api/etiketci_ekle`, `/api/etiketci_zip` var. | Bölüm 2.2 |
| F5 | ORTA | DOĞRULANDI | Kararsız test: `test_a2_aktif_model.py::test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi` 7 koşunun 2'sinde düştü. | `testler/test_a2_aktif_model.py:80`, `backend/utils/ortak.py:46-59` |
| F6 | ORTA | KOD OKUMA | Test fonksiyonlarının yaklaşık **%13'ü (374'te 50)** yalnız kaynak dosyasında dize arıyor; davranışı çalıştırmıyor. | Bölüm 3.2 |
| F7 | ORTA | KOD OKUMA + DOĞRULANDI | Testler global durumu (`st.DURUM`, `st.IS`, `st.SAHI_IS`) doğrudan değiştiriyor; izleyici iş parçacığı oturum sonuna kadar yaşıyor. | Bölüm 3.4 |
| F8 | ORTA | KOD OKUMA | Kritik senaryolar varsayılan takımda testsiz: yönetici etiket kaydı (API), eşzamanlı kayıt, `/api/image` ve `/api/labels` yol geçişi, CSRF/Origin kapısı, veri taşıma geri alma. | Bölüm 4 |
| F9 | ORTA | KOD OKUMA + ÖLÇÜLDÜ | `/api/info` her istekte **bütün etiket dosyalarını tek tek okuyor** (kutu sayısı için) ve bunu sunucu kilidi altında yapıyor. 120 karede medyan 24 ms. | `backend/api/etiketleme.py:46-79` |
| F10 | ORTA | KOD OKUMA | Her kayıtta `etiketci.json` baştan yazılıyor; `emek.jsonl` her değişimde iki ayrı yerde baştan okunuyor. | `backend/servisler/ekip/etiketci.py:72-75,189-192`, `backend/servisler/aktif_ogrenme/emek.py:24-42`, `backend/servisler/ekip/panel.py:14-40` |
| F11 | ORTA | KOD OKUMA | `/api/sistem` her çağrıda `nvidia-smi` süreci başlatıyor ve 0,1 sn bloklayan CPU ölçümü yapıyor; arayüz 4 sn'de bir çağırıyor. Ölçülmedi. | `backend/api/egitim.py:147-177`, `frontend/experience-v58.js:40,50` |
| F12 | ORTA | ÖLÇÜLDÜ · kısmen BİLİNEN | Isı haritası istek iş parçacığında senkron: CPU'da ilk çağrı **25,9 sn**, sonraki 200 maske **9,0 sn**, 50 maske 2,0 sn. Sunucu belleği 59 → 225 MB. | `backend/api/etiketleme.py:300-326`, `backend/servisler/kalite/aciklama.py:244-300` |
| F13 | ORTA | KOD OKUMA | İzleyici 2 sn'de bir sunucu kilidini tutarken etiket klasörünü tarıyor; `/api/durum` da aynı kilit altında çok sayıda hesap yapıyor. Büyük klasörde kayıt ve kare geçişi bekler. | `backend/servisler/egitim/tur.py:398-410`, `backend/servisler/veri/ice_aktar.py:20-27`, `backend/api/etiketleme.py:247-278` |
| F14 | ORTA | KOD OKUMA · BİLİNEN | Zaman sınırına dayanan testler (10 sn / 30 sn bekleme, "2 sn'den kısa" doğrulaması) yüklü makinede düşebilir. | `testler/test_v58_web_egitim.py:27`, `testler/test_v57_arka_plan.py:71,122`, `testler/test_kare_secim_api.py:173` |
| F15 | DÜŞÜK | KOD OKUMA + ÖLÇÜLDÜ | `/api/dataset/saglik` her istekte bütün resimleri PIL ile doğruluyor, önbellek yok. 120 karede medyan 36 ms, ilk istek 1,39 sn. | `backend/servisler/kalite/saglik.py:13-75` |
| F16 | DÜŞÜK | KOD OKUMA + ÖLÇÜLDÜ | `GET /api/labels` her istekte resmi PIL ile açıp boyut okuyor, `ayarlar.json` ve `classes.txt` dosyalarını yeniden okuyor. Medyan 6,4 ms. | `backend/api/etiketleme.py:125-150`, `backend/servisler/ayarlar.py:97-102`, `backend/depolama/siniflar.py:9-17` |
| F17 | DÜŞÜK | ÖLÇÜLDÜ | `/api/kirpinti` her kırpıntı için 4K resmi baştan çözüyor: medyan 58 ms. Sunucu önbelleği yok (yalnız tarayıcı). | `backend/servisler/kalite/aciklama.py:169-187` |
| F18 | DÜŞÜK | KOD OKUMA | `/api/etiketci_zip` her istekte bütün zip'i istek içinde baştan kuruyor; dosya adı kişiye sabit, aynı kişinin iki isteği çakışır. | `backend/api/ekip.py:116-148` |
| F19 | DÜŞÜK | ÖLÇÜLDÜ | Önizleme disk önbelleği çalışıyor: ilk istek medyan 86 ms, ikinci 7 ms. Ön üretim yok; ilk gezinme 120 karede 13,0 sn. | `backend/servisler/etiketleme.py:19-46` |
| F20 | DÜŞÜK | DOĞRULANDI | Atlanan 2 test: biri `sklearn` kurulu olmadığı için, biri gerçek sonuç dosyası bulunduğu için. Gerçek k-means yolu bu ortamda hiç sınanmıyor. | `testler/test_kare_secim.py:29`, `testler/test_g5_al_lab.py:93-94` |
| F21 | DÜŞÜK | DOĞRULANDI | `docs/TESTING.md` içindeki tam takım sayıları ve süreleri bayat (408/416/419 geçti, 214 sn); bu gece 437 geçti, 55–64 sn. | `docs/TESTING.md:13,26,364,382` |
| F22 | DÜŞÜK | KOD OKUMA + ÖLÇÜLDÜ | Sunucu Flask geliştirme sunucusu (`threaded=True`); tünelle dışa da açılıyor. 8 eşzamanlı istemcide 241 istek/sn ölçüldü, az kullanıcı için yeterli. | `run.py:92` |
| F23 | DÜŞÜK | KOD OKUMA + ÖLÇÜLDÜ | Ana sayfa her istekte 309 KB'lık `index.html` dosyasını okuyup dize değiştiriyor, `no-store` ile. Medyan 7,4 ms. | `backend/api/sayfalar.py:26-41` |

**Önem sayıları:** KRİTİK 0 · YÜKSEK 4 · ORTA 10 · DÜŞÜK 9.

### Test koşularının özeti (DOĞRULANDI)

| Koşu | Sıra | Sonuç | Süre |
|------|------|-------|------|
| 1 | normal | 437 geçti, 2 atlandı, 32 seçilmedi | 57,4 sn |
| 2 | normal | 437 geçti, 2 atlandı, 32 seçilmedi | 54,5 sn |
| 3 | dosyalar ters | **3 düştü, 1 hata**, 433 geçti, 2 atlandı | 67,2 sn |
| 4 | dosyalar ters | **2 düştü, 1 hata**, 434 geçti, 2 atlandı | 84,0 sn |
| 5 | normal (izleme eklentili) | 437 geçti, 2 atlandı | 64,3 sn |
| 6 | dosyalar ters (izleme eklentili) | **2 düştü, 1 hata**, 434 geçti, 2 atlandı | 77,0 sn |
| `al_turnuva/testler` | normal ve ters | 103 geçti / 103 geçti | 6,8 sn / 8,7 sn |

`testler/duman_testi.py`, `testler/test_pipeline.py` ve e2e testleri çalıştırılmadı. `pytest-randomly` kurulu değil; sıra denemesi dosya adları tersine verilerek yapıldı (dosya içi sıra değişmedi).

### Testlerin proje dosyalarına etkisi (DOĞRULANDI)

- `git status --short` çıktısı koşulardan önce ve sonra aynı (118 satır), tek fark `?? hafiza/`. Bu klasör 02:04–02:05'te oluşmuş üç `.md` dosyası; hiçbir test ya da backend dosyası `hafiza` adını içermiyor, **testlerden gelmiyor** (başka bir ajan/süreç).
- `veri_klasoru.json` **değişmedi** (SHA-256 her kontrolde yedekle aynı: `35B36797…`). Geri kopyalama gerekmedi.
- `calisma/durum.json` **değişti** (F2). Gece sonunda içeriği yedekle aynı (SHA-256 `5ADF36C6…`), yalnız değişme zamanı 02:06:02. Talimat gereği dokunmadım.
- Proje klasöründe `.pytest_cache` ya da artık `.tmp` oluşmadı.

---

## 2. Test kapsam haritası

Yöntem: `backend/api/*.py` içindeki route dekoratörleri AST ile çıkarıldı (129 uç), test dosyalarında adres dizesi arandı; modüller için `backend.x.y` adı ya da `from backend.x import y` arandı. `coverage` kurulu değil, kurulmadı: bu **satır kapsamı değil, statik eşlemedir**. Bir uç adresi geçmeden fonksiyon çağrısıyla sınanıyorsa "testsiz" görünür. Ham veri: `gecici\denetci_test\kapsam.json`.
Not: `testler/test_a2_aktif_model.py` benim AST aracımda ayrıştırılamadı (sayımlara girmedi); pytest dosyayı sorunsuz çalıştırıyor.

### 2.1 API dosyası başına uç kapsamı

| API dosyası | Uç | Birim testinde adresi geçmeyen |
|-------------|----|-------------------------------|
| `aktif_ogrenme.py` | 11 | **9** |
| `arac.py` | 4 | **4** |
| `davranis.py` | 3 | **3** |
| `deney.py` | 4 | 0 |
| `egitim.py` | 15 | 7 |
| `ekip.py` | 7 | **5** |
| `etiketleme.py` | 10 | 6 |
| `kare_demo.py` | 8 | 0 |
| `kare_secim.py` | 4 | 1 |
| `modeller.py` | 9 | 3 |
| `sahi.py` | 7 | 1 |
| `sayfalar.py` | 19 | 5 |
| `siniflar.py` | 5 | 0 |
| `veri_seti.py` | 8 | 5 |
| `video.py` | 9 | 3 |
| `video_etiket.py` | 6 | 4 |
| **Toplam** | **129** | **56** (54'ü e2e'de de yok) |

### 2.2 Adresi hiçbir birim testinde geçmeyen uçlar

- **Etiketleme:** `GET /api/image/<ad>`, `GET /api/kuyruk`, `GET /api/durum`, `GET /api/acikla/<ad>`, `GET /api/kirpinti/<ad>`, `POST /api/resim/yukle`
- **Aktif öğrenme:** `POST /api/analiz_hazirla`, `GET /api/analiz`, `GET|POST /api/oncelik`, `POST /api/model_etiketle`, `POST /api/oto_kabul`, `POST /api/oto_kabul_geri`, `POST /api/test_seti`, `POST /api/oto_devam`
- **Eğitim:** `GET /api/egitim/karsilastir`, `GET /api/sistem`, `POST /api/bolum`, `POST /api/ayarlar`, `POST /api/egit`, `POST /api/iptal`, `GET /api/gpu_oneri`
- **Ekip:** `POST /api/etiketci_ekle`, `POST /api/etiketci_erisim`, `GET /api/etiketci_ben`, `POST /api/etiketci_birak`, `GET /api/etiketci_zip`
- **Veri seti:** `GET /api/yollar`, `GET /api/rapor`, `GET /api/veri_seti/durum`, `POST /api/klasor_sec`, `GET /api/dataset/saglik`
- **Model:** `POST /api/dis_model`, `POST /api/modeller/sil`, `GET /api/desteklenen_modeller`, `GET /api/sahi_oneri`
- **Video / araç:** `GET /api/video/bilgi`, `POST /api/video/yukle`, `POST /api/video/iptal`, `GET /api/video/kare_secim/bilgi`, `GET /api/video_etiket/bilgi`, `POST /api/video_etiket/iptal`, `POST /api/video_etiket/geri_al`, `GET /api/video_etiket/durum`, `/api/arac/*` (4 uç)
- **Davranış:** `GET /api/davranis.csv`, `GET /api/davranis_ozet`, `GET /api/emek.csv`
- **Sayfalar:** `/video-araclari` ve `/kilavuz` (yalnız e2e), `/rehber`, `/modela`, `/health`

`docs/TESTING.md:201,217` geçmişte refactor sırasında `/api/dataset/saglik`, `/api/acikla` gibi uçların elle karşılaştırıldığını yazıyor; bu karşılaştırma kalıcı bir pytest testi değil.

### 2.3 Backend modülü → test dosyaları

Hiçbir testte adı geçmeyen modüller (85 modülün 32'si; 16 351 satırın 3 675'i):

| Katman | Modül (satır) |
|--------|---------------|
| api | `aktif_ogrenme` (284), `arac` (117), `davranis` (43), `ekip` (148), `etiketleme` (389), `modeller` (185), `sayfalar` (142), `siniflar` (115), `veri_seti` (194), `video` (205) |
| servisler | `aktif_ogrenme/analiz` (86), `aktif_ogrenme/emek` (59), `aktif_ogrenme/test_seti` (168), `ekip/panel` (87), `etiketleme` (94), `kalite/saglik` (121), `model/listeler` (16), `model/sahi_analiz` (21), `model/sahi_is` (280), `tunel` (61), `veri/ice_aktar` (117), `veri/veri_hazirla` (460), `video/arac_is` (30), `video/takip_is` (7), `video/video_is` (65) |
| depolama / utils / çekirdek | `depolama/deney` (46), `utils/bbox` (9), `utils/gpu` (24), `utils/pencere` (34), `cekirdek/config` (22) |

Bu listedeki api modüllerinin bir kısmı Flask test istemcisiyle dolaylı çalışıyor (ör. `siniflar` 5/5 uç, `etiketleme` `info` ve `labels`). Gerçekten dolaylı kapsamı da zayıf olanlar: `veri/veri_hazirla` (460 satır), `model/sahi_is` (280), `kalite/saglik`, `veri/ice_aktar`, `aktif_ogrenme/test_seti`, `api/arac`, `api/davranis`.

En çok test dosyasının değdiği modüller: `cekirdek/durum` (22 dosya), `api/egitim` ve `api/egitim_pipeline` (9), `utils/ortak` (8), `model/aktif` (7), `egitim/tur` (6), `model/model_kutuphane` (6). Tek test dosyasına bağlı büyük modüller: `isciler/takip_onizleme` (1 180 satır → `test_takip_onizleme.py`), `aktif_ogrenme/davranis`, `kalite/aciklama`, `veri/duzen`, `utils/drise`.

`al_turnuva/` (5 modül) → 4 test dosyası, 103 test; tamamı saf fonksiyon ve protokol testi, sıra bağımlılığı görülmedi.

---

## 3. Test kalitesi bulguları

### 3.1 Sıra bağımlılığı — F3 (YÜKSEK, DOĞRULANDI)

Dosyalar ters sırada verildiğinde her koşuda aynı üç test bozuluyor:

- `test_v511_model_devam.py::test_job_uses_checkpoint_and_correct_epoch_count[False]` ve `[True]` — düşüyor
- `test_v515_hata_taramasi.py::test_bayat_secim_egitimi_durdurur_ama_yeni_modeli_olcmeyi_engellemez` — hata

Üçünde de ileti aynı: `LookupError: yama('goruntu_adlari'): 2 farklı nesne var; kaynak=<modül adı> ver` (`testler/conftest.py:32`). Yani `yama` fixture'ı çağrıldığında `backend.*` modüllerinde `goruntu_adlari` adıyla iki farklı nesne duruyor; normal sırada tek nesne var.
Kök neden **ŞÜPHE**: daha önce çalışan bir test bir modüldeki `goruntu_adlari` adını geri alınmayan biçimde değiştiriyor ya da bir modül yeniden yükleniyor. Hangi test olduğunu ikiye bölerek aramadım.

### 3.2 Davranışı sınamayan "statik" testler — F6 (ORTA, KOD OKUMA)

Sezgisel ölçüt: test `read_text`/`getsource` çağırıyor ve hiç HTTP isteği yapmıyor. 374 test fonksiyonunun 50'si bu ölçüte uyuyor. Ölçüt kaba; bir kısmı Node ile JS çalıştıran karma testler olabilir.

| Dosya | Test | Statik aday |
|-------|------|-------------|
| `test_gomulu_yerlesim.py` | 3 | **3** — CSS dosyasında birebir dize/regex arıyor; boşluk değişse düşer, görsel bozulsa geçer |
| `test_arayuz_genel_metin.py` | 1 | **1** — frontend dosyalarında "drone" sözcüğü yok mu |
| `test_v515_hata_taramasi.py` | 22 | 7 |
| `test_kare_cikarma_sayfasi.py` | 12 | 5 |
| `test_takip_onizleme.py` | 23 | 5 |
| `test_v512_tek_model.py` | 20 | 5 |
| `test_g5_al_lab.py` | 11 | 4 |
| `test_a3_dugme_geri_bildirim.py` | 7 | 3 |
| `test_kare_secim_api.py` | 12 | 3 |
| `test_v515_tek_klasor_duzeni.py` | 16 | 3 |
| diğer 8 dosya | — | 1–2'şer |

Bu testler "bu dize kaynakta duruyor" sözleşmesini sabitliyor. Düğmenin gerçekten çalıştığını yalnız e2e takımı gösteriyor, o da varsayılan koşuda seçilmiyor.

### 3.3 Hiçbir şey doğrulamayan testler (DOĞRULANDI: yok)

AST taramasında `assert`/`pytest.raises` içermeyen 3 aday çıktı; üçü de geçerli:
`test_kalibrasyon.py:106,112` `np.testing.assert_allclose` kullanıyor; `test_v515_sahi_detay.py:107` `try/except ValueError` + `raise AssertionError` kalıbıyla doğruluyor. **Assert'siz test bulunmadı.**
Aşırı mock: `test_v515_hata_taramasi.py` (43 yama/monkeypatch çağrısı, 22 test) ve `test_v511_model_devam.py` (26 çağrı, 6 test) en yoğun olanlar; `test_v511` sahte ağırlık dosyası (`b'metadata test only'`) ile yalnız iş dosyası içeriğini sınıyor, eğitim yolunu çalıştırmıyor.

### 3.4 Global duruma sızan testler — F2, F7

**F2 (YÜKSEK, DOĞRULANDI):** `test_sinif_yonetimi.py` fixture'ı (`:21-37`) gerçek `veri_seti_yukle()` çağırıyor. Bu çağrı izleyici iş parçacığını başlatıyor (`veri_seti.py:115-117`) ve iş parçacığı pytest süreci bitene kadar 2 sn'de bir çalışıyor. Fixture `st.CFG`'yi eski hâline (varsayılan: `calisma = <proje>/calisma`) döndürüyor ama `st.DURUM`, `st.ROL` ve izleyiciyi geri almıyor. Sonraki testler `CFG`'yi varsayılana bıraktığı anlarda izleyici gerçek proje klasörüne yazıyor.

Kanıt (proje dışı bir pytest eklentisiyle her testten sonra dosya zamanına baktım, `iz_normal.txt`, `iz_ters.txt`):

- Normal sıra: `calisma/durum.json` 2 kez değişti (`test_takip_onizleme.py::test_etiketli_kareden_ileri_devam_eder_optik_akis` ve `test_video_etiket.py::test_ileri_bakis_kadrajdan_ciktigi_karede_durur` sırasında — ikisi de sunucu durumuna dokunmayan testler, yazan arka plan iş parçacığı).
- Ters sıra: 3 kez değişti; ayrıca `calisma/` klasör listesi bir an değişti (geçici dosya).
- Oturum sonunda canlı iş parçacıkları: `MainThread, Thread-N (izleyici)(daemon)`.
- İçerik koşudan koşuya `"test_surum": 2` ↔ `4` arasında gidip geldi.
- Koşu 3'ün çıktısında izleyiciden gelen bir traceback da var (`tur.py:406 → etiketle_is.py:112`).

`docs/KNOWN_ISSUES.md:101` bunu "klasör yok, `FileNotFoundError` basıyor, sonuçları etkilemiyor" diye yazıyor. Bugün klasör var; yazma **başarılı oluyor**. Bilinen sorunun etkisi belgedekinden büyük.
Şu anki dosyada kayıp yok (`turlar: []`), ama `calisma/` altında gerçek tur/durum verisi olan bir kurulumda testler o dosyayı ezebilir. `test_sinif_yonetimi.py` tek başına 1,1 sn sürdüğü için yazma olmadı; sorun yalnız uzun koşuda ortaya çıkıyor.

**F7 (ORTA):** Monkeypatch kullanmadan global değiştiren satırlar: `test_a2_aktif_model.py:74,87,99`, `test_etiketci_yetki.py:76`, `test_g2_neden_panel.py:97`, `test_kare_secim_api.py:86-89,125`, `test_v511_model_devam.py:68`, `test_v512_tek_model.py:99-103`, `test_v515_hata_taramasi.py:69,83,91,252,356,371`, `test_v515_sahi_detay.py:217`, `test_v57_arka_plan.py:58`. Çoğu, fixture'ın `monkeypatch.setattr(st, "DURUM", {})` ile koyduğu geçici sözlüğe yazıyor (güvenli); `st.IS["proc"] = object()` ve `st.SAHI_IS.update(...)` ise gerçek modül sözlüğünü değiştiriyor ve test ortasında düşerse geri alınmıyor. 25 test dosyası `sys.path.insert(0, ...)` yapıyor.

### 3.5 Kararsız test — F5 (ORTA, DOĞRULANDI)

`test_a2_aktif_model.py::test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi` koşu 3'te ve iki dosyalık ayrı bir koşuda düştü, diğer 5 koşuda geçti. Test aynı dosyaya art arda aynı boyutta farklı içerik yazıyor (`b'b'` → `b'a'`); `dosya_ozeti()` önbellek anahtarı yol + boyut + değişme zamanı (`ortak.py:46-59`). Neden **KOD OKUMA**: iki yazma aynı zaman damgasına düşerse eski özet dönüyor. Üründe aynı durum, bir `.pt` dosyası aynı boyutta ve aynı zaman damgasıyla değiştirilirse oluşur; pratikte çok düşük olasılık.

### 3.6 Atlanan 2 test — F20 (DOĞRULANDI)

- `test_kare_secim.py:29` `test_kmeans_her_kumeden_keskin_ve_sabit_seed`: `sklearn` kurulu değil. Gerçek k-means motoru bu ortamda hiç çalışmıyor (`testler/README.md:9` bunu belirtiyor — BİLİNEN).
- `test_g5_al_lab.py:94` `test_statik_sonuc_dosyasi_yoksa_404`: `frontend/sayfalar/al-lab-sonuc.json` gerçek dosyası durduğu için bilerek atlanıyor (`docs/TESTING.md:10` — BİLİNEN). Testin sonucu depodaki bir veri dosyasının varlığına bağlı.

### 3.7 Seçilmeyen 32 e2e testi (KOD OKUMA; çalıştırmadım)

| Dosya | Test | Kapsam |
|-------|------|--------|
| `e2e/test_e2e_dugmeler.py` | `test_dugmeler` (alan parametreli) + `test_veri_duzeni_onay_iptal` | Her sayfa/sekmedeki düğmelerin tıklanınca tepki vermesi; veri düzeni taşıma penceresi onay/iptal |
| `e2e/test_e2e_akislar.py` | 5 fonksiyon (biri yöntem parametreli) | Veri aç → etiket kaydet → yeniden aç; aktif model rozetleri ve istek gövdeleri; parmak izi eşiği; kare çıkarma yöntemleri; 100→100 deneyi başlat/durum/iptal |
| `e2e/test_e2e_sahi_dayaniklilik.py` | 4 fonksiyon | SAHI parça/birleştirme (2 parametre), çift başlatma ve sayfa yenileme, video işi iptali, mobil görünüm düğmeleri |

Önemli sonuç: **yöneticinin etiket kaydedip geri okuduğu tek test e2e'de** (`test_veri_etiket_kaydet_yeniden_ac`). Varsayılan takımda `POST /api/labels` yalnız `test_etiketci_yetki.py` içinde, etiketçi rolüyle 4 kez çağrılıyor.

### 3.8 En yavaş testler (ÖLÇÜLDÜ, koşu 1, `--durations=25`)

| Süre | Test |
|------|------|
| 5,34 sn | `test_g3_drise.py::test_gercek_yolov8n_ile_n50_duman` |
| 4,32 sn | `test_egitim_kancalari.py::test_egitim_seed_save_period[ek0-beklenen0]` |
| 2,31 sn | `test_takip_onizleme.py::test_uctan_uca_mp4_etiket_klasorune_dokunmaz_ve_model_etiketi_referans_olmaz` |
| 2,14 sn | `test_tek_cikarim.py::test_gercek_model_dort_yol_ayni[meta2]` |
| 2,05 sn | `test_al_deney.py::test_ortak_tohum_kopya_sonuc` |
| 2,03 sn | `test_takip_onizleme.py::test_etiketli_kareden_ileri_devam_eder_optik_akis` |
| 1,49 / 1,46 / 1,40 / 1,35 / 1,34 / 1,31 / 1,26 / 1,16 sn | `test_takip_onizleme.py` içinden 8 test |
| 1,31 sn | `test_v58_web_egitim.py::test_dataset_route_exports_without_changing_sources` |
| 1,03 sn | `test_kare_secim_api.py::test_api_gercek_ayri_isciyle_projeye_ekler` |
| 0,55–0,93 sn | kalan 9 satır (`test_takip_onizleme`, `test_tek_cikarim`, `test_v58_web_egitim`, `test_v47`, `test_video_etiket`) |

İlk 25 testin toplamı yaklaşık 38 sn; `test_takip_onizleme.py` tek başına yaklaşık 17 sn (listede 14 testi var). Takım toplamı 55–64 sn; hız sorunu yok. `al_turnuva` en yavaş test 0,14 sn. Tam liste: `kosu1.txt`.

---

## 4. Kritik ama testsiz davranışlar — öneriler

Aşağıdakiler **öneridir**; test yazılıp projeye eklenmedi.

**Etiket kaydı bütünlüğü**
1. Yönetici olarak `POST /api/labels/<ad>` → dosya içeriği birebir beklenen satırlar → `GET` aynı kutuları döndürür (varsayılan takımda yok, yalnız e2e'de).
2. Boş kutu listesi boş `.txt` yazar ve kare "etiketli" sayılır.
3. `boxes` liste değilse 400; gövde JSON değilse ne döndüğü.
4. Kayıt sırasında yazma hatası olursa (disk dolu, dosya kilitli) eski etiket dosyası aynen kalır ve yanıt 5xx olur.
5. Model etiketli (M) kare kaydedilince `model_etiket` listesinden çıkar ve `durum.json` yazılır.

**Eşzamanlı kayıt** (F1'i yakalayacak olan)
6. Aynı kareye 8 iş parçacığından eşzamanlı `POST`: hepsi 200 dönmeli, dosya geçerli kalmalı, `.tmp` artığı olmamalı.
7. Farklı karelere eşzamanlı kayıtta `etiketci.json` geçerli JSON kalır ve bütün sahiplik kayıtları durur.
8. `emek.jsonl` eşzamanlı eklemede satırlar iç içe geçmez (kilitsiz `open(..., "a")`, `etiketleme.py:205`).
9. Kayıt sürerken izleyicinin `durum_yaz()` çağrısıyla çakışma.

**Yetki kapısı**
10. Tünel başlıklı (`Cf-Connecting-Ip`) ve anahtarsız istek her uç için 403: route tablosundan üretilen parametreli test. `ETIKETCI_UCLARI` dışındaki **her** uç etiketçi çereziyle 403 dönmeli (bugün tek tek 5 dosyada sınanıyor).
11. Yerel istekte yabancı `Origin` ile `POST` 403 (CSRF dalı, `yetki.py:48-51`) — hiç testi yok. `Origin` içinde `127.0.0.1` geçen yabancı alan adı (ör. `http://127.0.0.1.ornek.com`) alt dize denetimini geçiyor mu, ayrıca sınanmalı.
12. Kapatılmış (pasif) etiketçi anahtarıyla istek.
13. Etiketçi test/tampon karesine `GET` ve `POST` → 403; başkasının ayırdığı kareye → 409.

**Yol geçişi**
14. `/api/image/..%2f..%2frun.py`, `/api/labels/../x.jpg`, alt klasörlü ad, mutlak Windows yolu, resim olmayan uzantı → 404 (`find_image`, `goruntuler.py:32-40`). Bugün yalnız `kare_demo/kucuk` ve atlas sayfaları için yol geçişi testi var.
15. `/api/resim/yukle`: `..\\x.jpg` ve alt klasörlü dosya adı yalnız taban adla kaydedilir; var olan dosyanın üzerine yazılmaz; izin verilmeyen uzantı reddedilir.
16. `/api/sahi_tahmin` ve `/api/modeller/ekle` gövdesindeki serbest dosya yolu yalnız yöneticiye açık mı (tünelden 403).

**Veri taşıma**
17. `POST /api/veri_seti/duzen/tasi` ortasında hata verdirilince (ör. hedefte dosya var) her dosya eski yerinde kalır, `duzen_tasima_kaydi.json` tutarlıdır.
18. Taşıma sürerken ikinci taşıma isteği ve eğitim sürerken taşıma → 409.
19. Taşıma sonrası etiket sayısı ve içerik özetleri taşıma öncesiyle aynı.
20. `xml_iceri_aktar`: var olan `.txt` üzerine yazmaz; bozuk XML sunucuyu düşürmez (`veri/ice_aktar.py` hiçbir testte geçmiyor).

**Test altyapısı**
21. İzleyiciyi testlerde başlatmayan ya da oturum sonunda `calisma/durum.json` özetinin değişmediğini doğrulayan bir oturum fixture'ı (F2).
22. Takımı CI'da bir kez ters sırada da çalıştırmak (F3).

---

## 5. Performans — ÖLÇÜLEN

Ortam: i5-12450HX, 7,7 GB RAM, Windows 11, torch **CPU sürümü** (`cuda_var: false`, 8 iş parçacığı). Sunucu `uygulama_P` kopyasından `python run.py --images veri_P --calisma calisma_P --port 5103 --device cpu` ile başlatıldı; iş bitince yalnız bu süreç durduruldu (port 5103 boş, doğrulandı). Veri: 120 kare, kare başına yaklaşık 3,3–3,9 MB, hepsi etiketli (ilk 40 karede ortalama 3,7 kutu). İstemci aynı makinede `requests` ile; her satır ardışık isteklerdir. Ham veri: `olcum_tablo.csv`, `olcum_sonuc.json` (her isteğin süresi), `sunucu_log.txt`.

### 5.1 Açılış ve bellek

| Ölçüm | Değer |
|-------|-------|
| Açılış (süreç başlatma → `/health` 200) | **1,10 sn** |
| RSS boşta (açılıştan 5 sn sonra) | **58,7 MB** |
| RSS temel uçlar sonrası | 62,6 MB |
| RSS yük altında tepe (8 eşzamanlı istemci) | **68,8 MB** |
| RSS ısı haritası sonrası (torch + model yüklü) | 224,7 MB |
| RSS SAHI analizi sırasında tepe | 391,5 MB |
| RSS en sonda | 83,9 MB (Windows çalışma kümesini kırpmış; bellek geri verildi anlamına gelmeyebilir) |

Açılışın hızlı olmasının nedeni torch/ultralytics'in ilk model isteğine kadar yüklenmemesi.

### 5.2 Temel uçların gecikmesi (ardışık istekler)

| Uç | n | Medyan ms | p95 ms | En çok ms |
|----|---|-----------|--------|-----------|
| `GET /health` | 50 | 12,0 | 25,2 | 28,2 |
| `GET /` (index.html) | 30 | 7,4 | 29,3 | 92,9 |
| `GET /api/info` (120 kare, 11 KB yanıt) | 50 | 24,4 | 40,0 | 46,6 |
| `GET /api/durum` | 50 | 12,9 | 33,0 | 196,7 |
| `GET /api/durum` (kütüphane modeli seçili) | 30 | 14,3 | 29,8 | 32,8 |
| `GET /api/kuyruk` | 50 | 13,6 | 27,9 | 28,8 |
| `GET /api/veri_seti/durum` | 50 | 7,0 | 24,2 | 26,9 |
| `GET /api/dataset/saglik` | 20 | 36,1 | 49,8 | 1388,4 |
| `GET /api/model/aktif` | 30 | 11,1 | 28,5 | 28,9 |
| `GET /api/modeller` | 30 | 11,8 | 28,0 | 28,9 |
| `GET /api/egitimler` | 30 | 14,5 | 22,7 | 24,2 |
| `GET /api/rapor` | 30 | 15,4 | 24,5 | 29,4 |
| `GET /api/labels/<ad>` (ilk geçiş) | 120 | 6,4 | 28,0 | 209,6 |
| `GET /api/labels/<ad>` (ikinci geçiş) | 120 | 6,5 | 27,7 | 67,1 |
| `POST /api/labels/<ad>` | 40 | 7,5 | 22,5 | 30,5 |
| `POST /api/labels/<ad>` (emek kaydıyla) | 40 | 9,8 | 18,3 | 24,0 |
| `GET /api/acikla/<ad>` | 20 | 10,3 | 15,5 | 18,7 |
| `GET /api/kirpinti/<ad>` | 20 | 58,0 | 69,3 | 69,4 |

`/health` gibi boş bir ucun medyanı 12 ms; bu tabandaki payın çoğu istek başına yeni bağlantı ve geliştirme sunucusu yükü. Uçlar arası farkları buna göre okumak gerekir.

### 5.3 Resim / önizleme — önbellek etkisi

| Ölçüm | n | Medyan ms | p95 ms | En çok ms |
|-------|---|-----------|--------|-----------|
| `GET /api/image` **ilk** istek (önizleme üretilir) | 120 | **86,3** | 125,6 | 546,5 |
| `GET /api/image` **ikinci** istek (diskten) | 120 | **7,1** | 22,6 | 57,0 |
| `GET /api/image` `If-None-Match` ile (304) | 50 | 10,3 | 25,0 | 83,8 |
| `GET /api/image?orijinal=1` (ham dosya) | 20 | 26,5 | 103,4 | 115,7 |

Önizleme ortalama 51 KB (ham dosyanın yaklaşık 1/70'i); 120 önizleme diskte toplam 6,2 MB. Önbellek yaklaşık 12 kat hızlandırıyor.

### 5.4 120 karede ardışık gezinme (kare başına resim + etiket isteği)

| Geçiş | Toplam | Kare başına |
|-------|--------|-------------|
| Soğuk (önizlemeler yok) | **12,97 sn** | 108 ms |
| Sıcak (önizlemeler diskte) | **2,69 sn** | 22 ms |

### 5.5 Yük altında (8 eşzamanlı istemci)

| Ölçüm | n | Medyan ms | p95 ms | Sonuç |
|-------|---|-----------|--------|-------|
| Resim + etiket çifti | 360 | 64,3 | 85,9 | 360/360 başarılı; 3,0 sn, **241 istek/sn** |
| `/api/durum` | 160 | 75,7 | 94,7 | 160/160 başarılı |
| `image?orijinal=1` | 80 | 149,8 | 195,2 | 80/80 başarılı |
| Kayıt, **farklı** kareler | 200 | 43,7 | 83,5 | 200/200 başarılı |
| Kayıt, **aynı** kare | 240 | 34,4 | 254,0 | **162 başarılı, 78 HTTP 500**; en uzun 1 122 ms |

**F1 ayrıntısı:** 78 hatanın 41'i `PermissionError` (geçici dosyayı açarken, `ortak.py:74`), 37'si `FileNotFoundError` (`os.replace` sırasında, `ortak.py:77`). `metin_yaz()` geçici dosya adını `<ad>.<pid>.tmp` olarak kuruyor; aynı süreçteki iki iş parçacığı aynı geçici dosyayı paylaşıyor. Önizleme üretimi (`servisler/etiketleme.py:43`) iş parçacığı kimliğini de ada ekliyor, orada sorun yok. Test sonunda etiket dosyası beklenen içerikle aynıydı, `.tmp` artığı kalmadı.
Etki: tek yöneticili kullanımda aynı kareye iki kayıt ancak çift tıklama ya da otomatik kayıt + elle kayıt çakışmasında olur; etiketçiler arasında kare ayırma bunu engelliyor. `metin_yaz` aynı zamanda `durum.json`, `ayarlar.json`, `classes.txt` için kullanılıyor; onlarda yazmaların çoğu sunucu kilidi altında.

### 5.6 Model gerektiren işler (CPU'da)

Model: `D:\testt3\…\yolov8n_1793913681\best.pt` dosyasının `gecici\denetci_test\model\best.pt` kopyası (sınıflar `insan`, `tasit`); `/api/modeller/ekle` ile kütüphaneye eklendi (0,11 sn) ve aktif seçildi. `D:\` altına yazılmadı.

| Ölçüm | Süre | Not |
|-------|------|-----|
| Isı haritası, ilk çağrı, 200 maske | **25,9 sn** | torch/ultralytics yüklemesi + model yüklemesi dahil |
| Isı haritası, ikinci çağrı, 200 maske | **9,0 sn** | model önbellekte |
| Isı haritası, 50 maske | 2,0 sn | |
| SAHI analizi, 6 kare (parça 1024, örtüşme 0,2) | 9,5 sn | model yüklemesi dahil; yaklaşık 1,6 sn/kare |

Isı haritası yanıtındaki mod: "model tam kare 640×360 piksel gördü; yalnız kutu çevresindeki 64×64 bölge maskelendi". Hiçbiri 5 dakika sınırına yaklaşmadı.

Sunucu dışı, Ultralytics doğrudan, tek kare çıkarım (12 kare, 4K kaynak; `cikarim_olcum.json`):

| Model | imgsz | İlk kare | Sonraki medyan | Süreç RSS |
|-------|-------|----------|----------------|-----------|
| Eğitilmiş yolov8n (kopya) | 640 | 4,55 sn | **205 ms** | 384 MB |
| Eğitilmiş yolov8n (kopya) | 1280 | 0,41 sn | 219 ms | 433 MB |
| yolo11n.pt (COCO, bu veriyle eğitilmemiş) | 640 | 0,25 sn | 97 ms | 431 MB |
| yolo11n.pt (COCO) | 1280 | 0,26 sn | 246 ms | 384 MB |

torch + ultralytics içe aktarımından sonra süreç RSS'i 214 MB. Eğitilmiş modelin 640'ta COCO modelinden yavaş görünmesi ısınma etkisi olabilir (ilk ölçülen o); kesin karşılaştırma için tekrar gerekir.
Uygulamanın kendi toplu ön etiketleme ucu (`/api/model_etiketle`) bir eğitim turunun tahmin çıktısına ihtiyaç duyuyor; eğitim başlatılmadığı için **bu uç ölçülmedi**.

### 5.7 GPU

`nvidia-smi` (boşta, `nvidia_smi_bosta.csv`): RTX 3050 6 GB Laptop, 194–259 MiB / 6 144 MiB kullanımda, kullanım %0, 61 °C.
Bu değerler yalnız masaüstünün boştaki durumudur. Test ortamındaki torch CPU sürümü olduğu için **uygulama GPU'yu kullanamadı**; GPU üzerinde süre ve VRAM **ölçülemedi**.

---

## 6. Performans — KOD OKUMA ve TAHMİN (ölçülmedi)

Bu bölümdeki büyüklükler ölçüm değildir; 120 karelik ölçümden doğrusal uzatma ya da koddan çıkarımdır.

| # | Konu | Yer | Gözlem | Tahmin |
|---|------|-----|--------|--------|
| F9 | Her istekte bütün etiket dosyalarını okuma | `backend/api/etiketleme.py:72-76` | `/api/info` etiketli her kare için `.txt` dosyasını açıp satır sayıyor; `st.KILIT` içinde. Klasör listesi 3 sn, etiket kümesi 2 sn önbellekli; sayım önbelleksiz. | 120 karede 24 ms → 10 000 etiketli karede saniyeler düzeyi; bu sürede kayıt ve durum istekleri kilitte bekler. Yanıt 11 KB → yaklaşık 0,9 MB. |
| F10 | Büyük JSON'un her seferinde baştan yazılması | `backend/servisler/ekip/etiketci.py:72-75,189-192` | Her kayıtta `sahip_yaz` → bütün `etiketci.json` yeniden yazılıyor. 40 kare kaydı sonrası dosya 3,6 KB (kare başına yaklaşık 90 bayt). | 10 000 karede kayıt başına yaklaşık 0,9 MB yazım. |
| F10 | Tam dosya yeniden okuma | `emek.py:24-42`, `panel.py:14-40` | `emek.jsonl` her kayıtta büyüyor; değişince bir sonraki `/api/durum` dosyanın tamamını **iki kez** (emek özeti + etiketçi istatistiği) ayrıştırıyor. 80 kayıt = 8 KB. | 50 000 kayıtta yaklaşık 5 MB'lık dosya her kayıttan sonra iki kez okunur. |
| F13 | Kilit altında klasör taraması | `tur.py:398-410`, `ice_aktar.py:20-27` | İzleyici 2 sn'de bir `st.KILIT` içinde etiket klasörünü `scandir` ile baştan tarıyor (XML/JSON arıyor), ardından test seti ve iş kontrolleri. | Çok dosyalı ya da ağ sürücüsündeki klasörde 2 sn'de bir takılma. |
| F13 | `/api/durum` içinde çok iş | `etiketleme.py:247-278`, `ayarlar.py:83-102`, `test_seti.py:87-118`, `tur.py:423-444` | Tek istekte: `ayarlar.json` okuma, iki `glob("*.pt")`, kare listesi üzerinde 3–4 tam döngü, eğitim kayıtları (3 sn önbellek), etiket taraması (10 sn önbellek), ekip paneli. Hepsi kilit içinde. | 120 karede 13 ms; kare sayısıyla doğrusal büyür. |
| F11 | İstek içinde alt süreç | `egitim.py:157,163` | `/api/sistem`: `psutil.cpu_percent(interval=0.1)` isteği 100 ms bloklar; ardından `nvidia-smi` süreci başlatılır (5 sn zaman aşımı). `experience-v58.js:50` 4 sn'de bir çağırıyor. | İstek başına en az 100 ms + süreç başlatma; sürücü yanıt vermezse 5 sn. |
| F12 | Senkron uzun iş | `etiketleme.py:300-326` | Isı haritası istek iş parçacığında; ilerleme ve iptal yok. `_isi_modeli` `lru_cache(1)` ile model yeniden yüklenmiyor (iyi). SAHI ve model indirme arka planda (iyi). | GPU'da süre ölçülemedi. |
| F15 | İstek içinde tüm resimleri doğrulama | `saglik.py:66-73` | `Image.verify()` her resim için, her istekte, önbelleksiz. | 120 karede 36 ms → 10 000 karede saniyeler. |
| F16 | Kare başına tekrar okuma | `etiketleme.py:129,134,150` | `GET /api/labels`: `ayarlar_oku()` (JSON), `read_classes()` (dosya), `goruntu_boyutu()` (PIL + EXIF) her istekte. `read_classes()` dosya yoksa GET isteğinde bile dosya **oluşturuyor** (`siniflar.py:15-16`). | Kare başına birkaç ms; etki küçük. |
| F17 | Önbelleksiz yeniden kodlama | `aciklama.py:169-187` | Her kırpıntı için 4K JPEG yarı çözünürlükte baştan çözülüyor. Açıklama paneli birden çok benzer örnek gösterirse çarpılır. | 8 örnek ≈ 0,5 sn CPU. |
| F18 | İstek içinde büyük zip | `ekip.py:130-148` | Zip her istekte baştan kuruluyor (`ZIP_STORED`, ham resimlerle), sabit dosya adına yazılıyor. | 1 000 kare × 3,7 MB ≈ 3,7 GB disk yazımı, istek süresince. |
| — | Model listesi | `model/aktif.py:56-96,186-189` | `aktif.agirlik()` her çağrıda `secenekler()` kuruyor: iki `glob`, kütüphane `meta.json` okumaları. Sınıf adları `lru_cache` ile önbellekli. Ölçüm: `/api/model/aktif` 11–12 ms. | 6–7 modelde sorun değil. |
| — | Önizleme anahtarı | `servisler/etiketleme.py:24-27` | Kaynak değişirse `mtime` karşılaştırmasıyla yeniden üretiliyor; eski önizlemeler hiç silinmiyor. | Kare başına yaklaşık 51 KB; 10 000 karede yaklaşık 0,5 GB. |

Olumlu bulunanlar (KOD OKUMA + ÖLÇÜLDÜ): önizleme disk önbelleği ve ETag (304) çalışıyor; kare ve etiket listeleri kısa süreli önbellekli; sınıf histogramı artımlı (`kuyruk.py:18-42`); torch tembel yükleniyor (açılış 1,1 sn, boşta 59 MB); `.pt` sınıf adları torch açmadan okunuyor (`cikarim.py:32-54`).

---

## 7. Ölçülemeyenler

| Konu | Neden |
|------|-------|
| GPU üzerinde çıkarım/ısı haritası/SAHI süresi, VRAM kullanımı | Test ortamındaki torch CPU sürümü; GPU kullanılamıyor. Tahmin yürütülmedi. |
| Eğitim süresi ve eğitim sırasında bellek | Talimat gereği eğitim başlatılmadı. |
| `/api/model_etiketle`, `/api/oto_kabul`, model önerili `/api/kuyruk` ve `/api/labels` (öneri kutulu) | Bir eğitim turunun tahmin çıktısı gerekiyor. Kuyruk yalnız "tohum listesi" dalında ölçüldü. |
| `/api/sistem`, `/api/gpu_oneri`, `/api/etiketci_zip`, video uçları | Ölçüm betiğine alınmadı; Bölüm 6'da kod okumasıyla değerlendirildi. |
| Büyük veri setinde (binlerce kare) davranış | Yalnız 120 karelik kopya vardı; Bölüm 6'daki büyüklükler tahmindir. |
| Tarayıcı tarafı (çizim, DOM, bellek) | e2e ve tarayıcı ölçümü başka ajanın işi; ölçülmedi. |
| Tünel üzerinden (ağ gecikmeli) erişim | Yalnız yerel döngü adresinde ölçüldü. |
| Satır kapsamı yüzdesi | `coverage` kurulu değil, kurulmadı. |
| F3'ün kök nedeni (hangi test `goruntu_adlari` adını ikiliyor) | İkiye bölerek aranmadı. |
| e2e testlerinin geçip geçmediği | Çalıştırılmadı. |

---

## 8. Ham çıktı dosyaları

Hepsi `C:\Users\talha\Desktop\etiketleyiciProje\gece_2026-11-25\gecici\denetci_test\` altında:

| Dosya | İçerik |
|-------|--------|
| `kosu1.txt`, `kosu1.xml` | Normal sıra, `--durations=25`, junit |
| `kosu2.txt` | Normal sıra, ikinci koşu |
| `kosu3_ters.txt`, `kosu4_ters.txt`, `kosu4_ters_stderr.txt` | Ters sıra koşuları, hata dökümleri |
| `alt1.txt`, `alt_ters.txt` | `al_turnuva/testler` normal ve ters |
| `iz_normal.txt`, `iz_ters.txt`, `eklenti\iz_eklenti.py` | Hangi test sırasında `calisma/durum.json` değişti |
| `git_once.txt`, `git_kosu*_sonra.txt`, `git_iz_sonra.txt`, `git_son.txt` | `git status --short` anlık görüntüleri |
| `kapsam.py`, `kapsam.json`, `kapsam_ozet.py` | Statik kapsam eşlemesi ve verisi |
| `olcum.py`, `olcum_tablo.csv`, `olcum_sonuc.json`, `olcum_cikti.txt`, `sunucu_log.txt` | Sunucu ölçümü: betik, özet tablo, istek başına süreler, sunucu günlüğü (500 dökümleri dahil) |
| `cikarim_olcum.py`, `cikarim_olcum.json` | Sunucu dışı CPU çıkarım ölçümü |
| `nvidia_smi_bosta.csv` | GPU boşta durumu |

Ölçüm kopyasında bıraktıklarım: `gecici\calisma_P\` (önizlemeler, kütüphaneye eklenen model kopyası, emek/davranış kayıtları), `gecici\veri_P\` etiket dosyaları aynı içerikle yeniden yazıldı, `gecici\denetci_test\sahi_alt\` (6 kare kopyası + SAHI raporu), `gecici\denetci_test\model\best.pt`.
