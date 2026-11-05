# Videodan kare çıkar — keşif, başlangıç durumu ve onay planı

Tarih: 2026-11-05. Durum: **Kullanıcının “onaylıyorum” yanıtıyla plan onaylandı ve uygulandı.**
Aşağıdaki keşif ve başlangıç kayıtları onay öncesine aittir. Uygulama ve son doğrulama için [bitiş raporuna](VIDEO_KARE_SECIM_BITIS_RAPORU.md) bakın.
Çalışma ağacında önceden çok sayıda değişiklik ve izlenmeyen dosya var; bunlar kullanıcı çalışması olarak korunacak. Karşılaştırmalar yalnız HEAD'e değil uygulama öncesindeki dosya içeriklerine karşı yapılacak.

## 0. Skill envanteri ve roller

İstenen konumlar tarandı, bulunan SKILL.md dosyaları okundu:

| Konum | Bulunan skill'ler |
|---|---|
| `.claude/skills/` | Yok |
| `.codex/skills/` | Yok |
| `~/.claude/skills/` | graphviz; synced altında docs, docx, google-workspace, import-memory, morning, pdf, pptx, skill-creator, xlsx |
| `~/.codex/skills/.system/` | imagegen, openai-docs, review-agent, skill-creator, skill-installer |
| Projede ayrıca `.opencode/skills/` | etiket-egitim, etiket-frontend, etiket-gorsel-plan, etiket-model, etiket-prompt, etiket-test, etiket-uiux, etiket-video |

Oturum kataloğunda ayrıca cloud-environment, plugin-management, sites/sites-remix ve work-pets skill'leri var; mevcut Flask uygulamasındaki bu değişiklik için uygulanmıyorlar.

Tam adı `frontend-design` olan skill, özel TDD skill'i veya Python/Flask skill'i bulunmadı. Projenin ilgili eşdeğerleri kullanılacak:

| Aşama | Skill / kullanım |
|---|---|
| Keşif — uygulandı | `etiket-video`: kaynak, kare numarası, koordinatlar ve kayıt akışı; `etiket-model`: model çıktısı ve tahmin sözleşmeleri; `etiket-test`: gerçek komut/sonuç ve kapsam |
| Arayüz — onay sonrası | `etiket-frontend` + `etiket-uiux`: mevcut tasarım token'ları, dar diff, erişilebilirlik ve tarayıcı kontrolü |
| Test — başlangıçta uygulandı, sonraki adımlarda sürecek | `etiket-test`: sentetik veri, uç durumlar ve regresyon kanıtı |
| Gözden geçirme — onay sonrası | `review-agent`: salt okunur, somut regresyonlara odaklı diff incelemesi |

Codex çalışması: alt ajan oluşturulmadı. Keşif → plan → uygulama → test → gözden geçirme rolleri ana ajan tarafından sırayla yürütülecek. OpenCode orkestrasyon paketinin ayrı ajan/onay akışı devreye alınmadı; kullanıcının bu görevde verdiği aşamalar geçerli.

## 1. Keşif — gerçek kod haritası

Satırlar bu keşif anındaki dosyalara aittir; yollar proje köküne göredir.

| Konu | Dosya:satır ve bulgu |
|---|---|
| Uygulama yapısı | `backend/__init__.py:9` uygulama fabrikası; API → servis → depolama/utils katmanları. `run.py` başlatıcı, `app.py` uyumluluk girişi. İşçiler ayrı süreçte çalışır. |
| Video arayüzü | `frontend/index.html:457` Video sekmesi; `:485` mevcut işlem kartları; `:3816` VM durumu; `:3952` video etiketleme isteği; `:3974` civarı `vmEtiketCikar`, genel araç API'siyle dışa aktarma. |
| Video kaynağı | `backend/api/video.py:29` bilgi, `:55` yükleme, `:79` yol açma; `backend/servisler/video/video_is.py:23` metadata üretimi. |
| Video etiketleme | `backend/api/video_etiket.py:52` başlatma; `:142` iptal; `:210` durum ucu. Mevcut başlatma yalnız `mod=video` kabul eder; projeye ekleme yolu kullanıcı arayüzünden kapalıdır. |
| Keskinlik / dHash | `backend/servisler/video/kare_ayikla.py:45` Laplacian; `:50` dHash; `:56` Hamming; `:60` ölçüm. Mevcut ölçüm genişliği 960; yeni işte 640 parametresi verilmeli, CLI varsayılanı korunmalı. |
| Mevcut seçim | Aynı dosya `:159` zaman penceresi + keskinlik + benzerlik; `:196` adet kadar seçim. Bu, istenen vektör kümelemesi veya yüzdelik bulanıklık elemesi değildir. |
| SSIM / aralık | `backend/isciler/video_etiket.py:96` SSIM; `:157` kare benzerliği; `:258` kaydetme aralığı ve test payı. Yeni tekrar eleme dHash/Hamming'i kullanabilir; SSIM için yeni bağımlılık gerekmez. |
| Öncelik / belirsizlik | `backend/servisler/aktif_ogrenme/oncelik.py:62` belirsizlik; `:116` sınıf dengesi; `:158` PQ bileşeni; `:169` öğretmen-öğrenci; `:284` birleşik puan; `:424` tespitten ham ölçüler; `:483` kutu PQ; `:515` kare PQ. |
| IoU eşleştirme | `backend/servisler/aktif_ogrenme/oncelik.py:536` mevcut sınıf bazlı, açgözlü IoU eşleştirmesi. Çelişenler bunu kullanacak; yeni tracker yazılmayacak. |
| Güncel sınıf sayımı | `backend/servisler/aktif_ogrenme/kuyruk.py:18` onaylı etiket histogramı; `:43` öncelik ağırlıkları; `:48` bağlam. `zorla=True` şu an aynı dosyanın değişen içeriğini tam yeniden saymıyor; yeni işin güncel sayım şartı için küçük düzeltme gerekiyor. |
| Tam kare / SAHI | `backend/servisler/model/sahi_engine.py:165` `normal_tahmin`; `:171` `sahi_tahmin`, hazır model ve bellekten görüntü kabul eder. Harici sahi paketi gerektirmez. |
| Diğer tahmin yolları | `backend/isciler/video_etiket.py:491` YOLO adaptörü; `:506` takip kapalıyken ön küçültmeyi kapatıyor. `backend/isciler/egitim.py:333` parçalı tahmin, `:658` tam tahmin, `:671` INTER_AREA. Eğitim kodu okunacak ama değiştirilmeyecek. |
| Aktif model | `backend/servisler/model/aktif.py:54` seçenekler, `:131` okuma, `:169` ağırlık. Kalıcı seçim `<çalışma>/aktif_model.json`. Hazır modellerde `tam_kare=False` varsayılanı eğitim kanıtı değildir. |
| Eğitim bilgisi | `backend/servisler/egitim/tur.py:183` iş sözlüğü, `:197` `<çalışma>/turlar/tur_NNN/is.json`; `:225` durumdaki parça bilgisi. İşte `ayarlar.parca`, `tam_kare`, `tam_imgsz`, `tam_genislik`; durumdaki tur kaydında `parca` ve `dis` bulunur. |
| Kütüphane / geçmiş | `backend/servisler/model/model_kutuphane.py:104` ekleme; `:122` civarı `meta.json`: argumanlar, imgsz, genislik, kaynak/kosu. `backend/servisler/egitim/egitim_gecmisi.py:173` is.json, config.json/egitim_ayarlari.json ve sonuçları okur. Eğitim resim genişliği her kayıtta yoktur. |
| GPU meşguliyeti | `backend/utils/gpu.py:9` ortak kontrol; `backend/api/egitim_pipeline.py:18` sunucu bağlaması; `backend/cekirdek/durum.py:17` RLock, `:23` VE iş durumu. Yeni işi mevcut VE yuvasına kaydetmek eğitim/analiz/video engelini korur. |
| SAHI kilidi açığı | `backend/api/sahi.py:98` yalnız SAHI_IS/SAHI_KILIT kontrolü yapar. Seçim ile SAHI analizi arasında iki yönlü başlatma engeli ayrıca gerekir. |
| Test yakınlığı | `backend/servisler/video/etiketle_is.py:38` test kare numaraları; `backend/isciler/video_etiket.py:68` mevcut test_pay=60; `:258`, `:458` dahil sınırla yakınlık denetimi. Bu, yeni ±15 seçim yakınlığından ayrıdır. |
| Mevcut kare kaydı | `backend/isciler/video_etiket.py:613` civarı iç `kaydet` yordamı: `_f000000.jpg`, eski `_000000` adlarını da dışlama, sahne/ ve JSONL. `backend/servisler/video/etiketle_is.py:50` `video_etiket_kayit_al`: önce M durumu, sonra dosyalar; `:92` işçi kontrolü. |
| Testler | `testler/` altında pytest takımı; `testler/conftest.py:9` manuel `test_pipeline.py` hariç. Video, SAHI, model seçimi, eğitim, kalibrasyon, sınıflar, yollar ve arayüz regresyonları mevcut. |

Bazı README'ler kaldırılmış video/takip sayfalarını hâlâ listeliyor. Gerçek dosyalar, route'lar ve testler esas alındı; ilgili belgeler özellik eklenirken düzeltilecek.

## 2. Test — başlangıç durumu

Python: 3.14.6, Windows. Mevcut kaynaklara karşı:

| Koşu | Komut / sonuç |
|---|---|
| Sandbox ilk koşu | `python -m pytest -q testler -p no:cacheprovider`: 152 passed, 113 errors; 75,59 sn. Temp/pytest-of-Talha Eser erişimi WinError 5 nedeniyle fixture kurulamadı. |
| Hata ayrıştırma | `test_aktif_model.py -x`: aynı geçici klasör PermissionError. |
| Esas başlangıç | Normal kullanıcı izinleriyle `python -m pytest -q testler -p no:cacheprovider --tb=short`: **265 passed, 35,66 sn**. |
| Duman testi | `python testler/duman_testi.py`: **12 kontrol geçti**. `veri_klasoru.json` baytları bellekte yedeklendi ve finally ile geri yazıldı. |

`testler/test_pipeline.py` pytest testi değildir; conftest tarafından dışlanır. Gerçek `Downloads/testt3` üzerinde iki epoch eğitim başlatır ve `testt3_yolo_train` yazar. Kullanıcı verisinde eğitim başlatmamak için çalıştırılmadı; dolayısıyla "manuel gerçek eğitim dahil her betik geçti" iddiası yoktur. Otomatik takımın tamamı ve duman testi çalıştırıldı.

Kurulu modüller: torch, ultralytics, numpy, cv2, pytest. Bulunmayanlar: transformers, open_clip, faiss, sklearn. Bu kontrol modül bulunabilirliğidir; CUDA çalışabilirliğini veya gerçek model çıkarımını doğrulamaz.

## 3. Plan — dosyalar ve sorumluluklar

### Eklenecek dosyalar

| Dosya | Amaç |
|---|---|
| `backend/servisler/video/kare_secim.py` | Flask/torch bağımsız, numpy girdileriyle saf seçim ve SAHI karar fonksiyonları. |
| `backend/servisler/video/kare_vektor.py` | Gecikmeli DINOv2/CLIP yükleme, 224 px dönüşüm, L2 normalizasyonu, batch küçültme ve YOLO hook yaşam döngüsü. |
| `backend/servisler/video/kare_secim_is.py` | İş ayarı doğrulama, eğitim ölçeği metadata çözümleme ve iş hazırlama. |
| `backend/depolama/kare_secim.py` | Vektör önbelleği ve bilimsel JSONL kayıtlarının disk işlemleri. |
| `backend/isciler/kare_secim.py` | Ayrı süreçte tarama, puanlama, seçim ve mevcut kaydediciye çıktı verme. |
| `backend/api/kare_secim.py` | Yalnız seçim işine ait bilgi/başlatma/durum/iptal uçları. |
| `frontend/kare-secim.js`, `frontend/kare-secim.css` | Panel davranışı ve mevcut tema token'larıyla sınırlı stiller. |
| `testler/test_kare_secim.py` | Saf algoritmalar ve sınır durumları. |
| `testler/test_kare_secim_is.py` | Sahte modellerle tarama, hook, cache, kayıt ve iptal. |
| `testler/test_kare_secim_api.py` | API, izinler, kilitler, mevcut akış ve arayüz sözleşmesi. |

### Küçük değişiklik yapılacak mevcut dosyalar

| Dosya | Gerekçe ve sınır |
|---|---|
| `backend/servisler/video/kare_ayikla.py` | `olc` için isteğe bağlı genişlik; eski varsayılan 960, yeni iş 640. |
| `backend/isciler/video_etiket.py` | İçteki mevcut `kaydet` yordamını küçük bir ortak callable olarak erişilebilir yapmak; eski ve yeni iş aynı kodu çağıracak. Takip yolu eklenmeyecek/etkinleştirilmeyecek. |
| `backend/servisler/video/etiketle_is.py` | Mevcut projeye alma akışında model yokken etiketsiz kayıt ayrımı, etiket dosyası çakışma koruması; eski işlerin varsayılanı korunacak. |
| `backend/servisler/model/sahi_engine.py` | Mevcut tahmine isteğe bağlı ön küçültme ve kontrollü batch parametresi; varsayılan çağrıların sonucu korunacak. Yeni çıkarım fonksiyonu kopyalanmayacak. |
| `backend/servisler/aktif_ogrenme/kuyruk.py` | `sinif_sayim(zorla=True)` gerçekten dosya içeriklerini baştan saysın; yeni iş başlangıcında kullanılsın. |
| `backend/api/sahi.py` | Seçim işiyle eşzamanlı GPU kullanımını engelleyen küçük, atomik başlatma kontrolü. |
| `backend/__init__.py` | Yeni blueprint kaydı; eski URL'ler korunur. |
| `frontend/index.html` | Video sekmesine tek panel, CSS/JS yükleme ve seçili video bilgisini aktaran küçük bağlantı; mevcut ID'ler korunur. |
| `requirements.txt` | İsteğe bağlı kurulum komutları yorum olarak; standart kurulum yeni paketleri zorunlu yüklemez. |

Belge değişiklikleri: `frontend/kilavuz.html`; değişen klasörlerin README'leri (`backend/`, `backend/api/`, `backend/depolama/`, `backend/isciler/`, `backend/servisler/video/`, `backend/servisler/model/`, `backend/servisler/aktif_ogrenme/`, `frontend/`, `testler/`); `docs/FEATURES.md`, `docs/CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`. Doğrulanan mevcut sınıf sayımı sorunu için `docs/BUG_HISTORY.md`; gerçek kalan sınırlar varsa `docs/KNOWN_ISSUES.md`.

Eğitim servisleri/işçisi, test seçimi, test kilidi, tampon ve kalibrasyon kodu değişiklik listesinde değildir.

### Önerilen fonksiyon sözleşmeleri

Saf modüldeki ana seçim çıktıları kare numaralarıdır. Puan yardımcıları numpy dizisi verir; dosya/GPU yan etkisi yoktur.

```python
bulanik_ele(kareler, keskinlikler, yuzde=10.0) -> list[int]
tekrar_at(kareler, hashler, min_aralik=15, hamming_esik=6) -> list[int]
kume_sec(kareler, vektorler, keskinlikler, butce, *,
         temsilci="keskin", seed=42, motor="otomatik") -> list[int]
k_merkez_sec(kareler, vektorler, butce, *, seed=42) -> list[int]
akilli_sec(kareler, vektorler, puanlar, butce, *, seed=42) -> list[int]
celiski_puanlari(kareler, tespitler, *, komsu=2, iou_esik=0.5,
                guven_esik=0.25) -> np.ndarray
az_sinif_puanlari(tespitler, sinif_sayilari, *, alfa=0.5) -> np.ndarray
yakinlik_uygula(sirali_kareler, butce, *, pay=15,
               test_kareleri=(), test_pay=60, mevcut_kareler=()) -> list[int]
sahi_karari(egitim_bilgisi, secim="otomatik") -> dict
```

Servis/işçi sınırları:

```python
secim_ayarlarini_dogrula(ham) -> dict
model_egitim_bilgisi(aktif_model, calisma_koku) -> dict
secim_isini_calistir(job, *, model_yukle=None,
                    vektor_yukle=None, ilerleme=None, iptal=None) -> dict
vektorleri_cikar(kare_kaynagi, model_adi, *, batch=16,
                onbellek=None, ilerleme=None, iptal=None) -> np.ndarray
# YOLO hook'u context manager ile kurulur; başarı/hata/iptalde kaldırılır.
# Mevcut iç kaydet yordamını paylaşmak için:
kare_kaydedici(sahne, hedef_img, onek, siniflar, *, model_var=True) -> callable
```

Tespit sözleşmesi: sınıf ID, piksel kutusu ve gerçek güven; belirsizlik için mevcut kalibratör kaydı varsa salt okunur kullanılır. Eksik öğretmen/önceki tahmin bileşenleri uydurulmaz; mevcut `oncelik.hesapla` bunları dışlayıp kalan ağırlıkları normalize eder. Kalibrasyon yoksa ham güven kullanıldığı kayda açıkça yazılır.

### API uçları

| Uç | Davranış |
|---|---|
| `GET /api/video/kare_secim/bilgi` | Aktif model, eğitim ölçeği/SAHI kararı, bağımlılıklar, varsayılanlar ve çalışan seçim işi. |
| `POST /api/video/<vid>/kare_secim/baslat` | `{yontem, ayar}`; doğrulama sonrası 202 ve iş ID'si; meşgulse 409, geçersiz ayarda 400. |
| `GET /api/video/kare_secim/<jid>/durum` | Aşama, yüzde, geçen/tahmini kalan süre, seçilen/eklenen adet ve sonuç. |
| `POST /api/video/kare_secim/<jid>/iptal` | Yalnız eşleşen seçim işine iptal bayrağı; başka video işini iptal etmez. |

Yeni uçlar yönetici erişiminde kalır. İş `st.KILIT` altında mevcut `st.VE` yuvasına, `mod=veri_seti` ve ayrı `is_turu=kare_secim` ile kaydedilir. Böylece mevcut `gpu_mesgul`, izleyici ve `video_etiket_kayit_al` kullanılır; eğitim koduna yeni durum eklenmez. ID çakışması denetlenir. İş başlangıcında proje, video, model ve ayarlar sabitlenir.

### Arayüz

Video sekmesindeki seçili videoyu kullanan tek “Videodan kare çıkar” paneli:

```text
Videodan kare çıkar
  İlk kareler       [Çeşitli seç] [Bulanık ele] [Tekrar at]
  Sonraki kareler   [★ Akıllı seç] [Çelişenler] [Az sınıf]
  Her yöntemde: istenen italik açıklama + Önerilen satırı
  Ortak: Kaç kare | Yakınlık payı | SAHI | Tarama | Ön küçültme
  Gelişmiş: vektör modeli, kümeleme, temsilci, seed ve yöntem eşikleri
  İlerleme: aşama + yüzde + tahmini süre                    [İptal]
```

Metinler görevdeki Türkçe ifadelerle kullanılacak. Varsayılanlar: 100 kare, ±15, SAHI Otomatik, Hızlı, 1280 px; DINOv2, k-means, en keskin, seed=42. Model gerektirenler model yokken disabled; tooltip odaklanabilir kapsayıcıda “Önce bir model eğit ya da ekle”. Bağımlılık yoksa ilgili yöntem/seçenek kapanır, altında kurulum komutu görünür. Mevcut dışa aktarma ve video etiketleme korunur; Model sekmesine video işi eklenmez.

### Algoritma ve kayıt kararları

- Bulanıklık gri 640 px görüntüde mevcut Laplacian ile ölçülür. Eşit değerler kare no ile kararlı sıralanır; en düşük `floor(N*p/100)` aday elenir. Sonuçların bütçeye indirilmesi zaman dağılımını korur.
- Tekrar at mevcut dHash/Hamming'i kullanır; en az aralık ile ortak yakınlık kuralı birlikte uygulanır.
- K-means: FAISS varsa CPU/sabit seed, aksi halde MiniBatchKMeans; motor ve sürüm günlüğe yazılır. Her dolu kümeden bir temsilci. Yetersiz benzersiz vektör veya ortak yakınlık nedeniyle daha az kare çıkarsa sayı dürüstçe bildirilir.
- K-merkez: seçilenlere en uzak adayın eklenmesi; bütün NxN uzaklık matrisi kurulmaz.
- Akıllı seç: mevcut öncelik puanından ilk `aday_carpani*butce`; yalnız adaylarda aktif YOLO SPPF/uygun omurga çıktısı GAP+L2. İlk aday en yüksek puanlı; sonra D²×puan. Aynı vektör yeniden seçilmez; kalan olasılık sıfırsa kopyalarla bütçe doldurulmaz. Desteklenen hook bulunamazsa açık hata verilir.
- Çelişenler: komşularla iki yönlü eşleşmeyen kutu sayısı / toplam karşılaştırılan kutu sayısı. Böylece t boş, t−2 ve t+2 doluysa t pozitif puan alır. Var olmayan video sınırı komşusu yok sayılır. Mevcut sınıf bazlı IoU eşleştirmesi kullanılır; iz kimliği/tracker yoktur.
- Az sınıf: kutu belirsizliği `1-|2p-1|`; görevdeki sınıf ağırlığıyla toplanır. Sıfır etiketli sınıfta payda `max(1,n_c)` ile tanımlanır; alfa=0 tüm ağırlıkları 1 yapar. Sayımlar her işte güncellenip günlüğe yazılır.
- Önce mevcut/etiketli/teste yakın adaylar dışlanır; sıralama sonrası ortak yakınlık açgözlü uygulanır. Kayıt anında çakışma tekrar denetlenir. Test payı mevcut 60 varsayılanıyla ayrı korunur; ±15 bunun yerine geçmez.
- Eğitim metadata'sı kaynak kayıtlarından okunur; UI varsayılanları kanıt sayılmaz. Bilinen parça eğitimi ölçek 1; 1280/640 tam kare ölçek 0,5; eksik bilgi SAHI kapalı + belirtilen uyarı. Yaklaşık 1 için açık tolerans (ör. %5) test ve günlükte sabitlenir. Elle Açık/Kapalı önceliklidir.
- Hızlı taramada puanlama tam kare; Tam taramada çözümlenen SAHI kararı uygulanır. Seçilmiş karelerin ön etiketi her iki modda da aynı çözümlenen SAHI kararını kullanır. 640 px SAHI parçaları 1280'e küçültülmüş kare üzerinde alınır.
- Model yoksa görüntü projeye etiketsiz girer; boş .txt üreterek insanın onayladığı negatif kareye dönüşmez. Model varsa mevcut M/“model önerdi” düzeni kullanılır.
- Önbellek video içerik özeti + kare no + model/revizyon + ön işleme sürümüyle anahtarlanır. Bellekte tüm 4K kareler tutulmaz. OOM'da yalnız ilgili batch küçültülür; 1'de de başarısızsa anlaşılır hata verilir.
- JSONL: zaman, iş ID, video/model özeti, tüm istenen ve çözümlenen ayarlar, seed, paket/kod sürümleri, kümeleme motoru, sınıf sayımları, aday puanları/özellik cache referansı, seçilen kareler ve puanları, gerçekten eklenenler, atlanan nedenler, iptal/hata durumu. Tekrar üretilebilirlik aynı ortam sınırında değerlendirilir; farklı CUDA/paket sürümlerinde bit düzeyinde eşitlik vaat edilmez.
- İptal tarama/vektör/batch/kayıt sınırlarında denetlenir; GPU çağrısı güvenli noktada durur. Tamamlanmış eklemeler açıkça raporlanır; yarım kayıt içeri alınmaz.

### Bağımlılıklar

Zorunlu yeni paket yok. DINOv2 için `transformers`, CLIP için `open_clip_torch`, k-means için `faiss-cpu` veya `scikit-learn` isteğe bağlı. K-merkez/k-means++ seçimi numpy ile çalışır. Ağır importlar yalnız ilgili yöntemde yapılır; uygulama açılışını bozmaz. Paket bulunması ile ağırlıkların hazır olması ayrı gösterilir; ilk model indirmesinin süre/hata durumu görünür olur. Windows worker sayısı 0 kalır.

## 4. Riskler ve önlemler

| Risk | Önlem / doğrulama |
|---|---|
| Mevcut kullanıcı değişikliklerinin ezilmesi | Uygulama öncesi içerik özeti; dar patch; toplu biçimlendirme/yeniden adlandırma yok. |
| Eğitim/test/tampon davranışının değişmesi | Yasak dosyalarda diff olmaması; başlangıçtaki 265 test aynı sonucu vermeli. |
| Kopya kayıt ya da mevcut etiketin ezilmesi | Her iki ad biçimi ve etiket dosyaları dışlanır; aktarımda yeniden kontrol; mevcut kaydedici paylaşılır. |
| Modelsiz karenin boş negatif örnek sayılması | Etiketsiz kayıt modu ve projeye alma regresyon testi. |
| GPU işlerinin çakışması | VE yuvası, KILIT altında başlatma, SAHI ile iki yönlü kontrol; karşılıklı başlatma ve hata sonrası kilit bırakma testleri. |
| Yanlış eğitim ölçeği | Kaynak metadata ayrıştırması; eksikte kapalı + uyarı; parçalı/tam/bilinmeyen üç temel test. |
| 4K koordinat hatası | Kaydedilen 1280 kare ve kutular aynı koordinat uzayında; sentetik kutulu test. |
| Güncel olmayan sınıf sayıları | Zorla yeniden sayım; aynı etiket dosyası içerik değişikliği testi. |
| VRAM ve hook sızıntısı | Küçük batch, OOM küçültme, inference mode; finally ile hook temizliği; stub testleri. |
| Yakınlık nedeniyle bütçe dolmaması | Yasakları gevşetmeden gerçek sayı/neden; sınır ve yetersiz aday testleri. |
| Eksik opsiyonel paketlerin açılışı bozması | Gecikmeli import, kullanılabilirlik API'si ve eksik paket testleri. |
| Arayüz regresyonu | Mevcut ID/handler'ları koruma, JS sözdizimi, tema/klavye/dar ekran ve eski video akışı kontrolü. |

## 5. Uygulama, test ve gözden geçirme sırası — onay sonrası

1. Saf seçim fonksiyonları ve mevcut ölçüm yardımcısına dar genişlik parametresi. İlgili eski testler + diff incelemesi.
2. Sentetik birim testleri: istenen dokuz kabul maddesinin tamamı; ayrıca boş girdi, bağlar, yetersiz benzersiz vektör, sıfır sınıf sayısı ve dahil yakınlık sınırları. Üretim kodu yazımı ile test yazımı ayrı roller halinde yürütülür.
3. Vektör/önbellek/tarama ve mevcut kayıt/tahmin yordamlarıyla bağlantı. Stub YOLO/embedding, OOM, hook kaldırma, cache hit/miss, iptal, 4K→1280 ve ön etiket testleri.
4. API ve iş yaşam döngüsü. Flask test client ile yetki, eksik model/paket, geçersiz ayar, GPU/SAHI çakışması, mevcut test payı, iki kez eklememe ve modelsiz kayıt.
5. Video paneli. JS sözdizimi, mevcut arayüz testleri, mümkünse gerçek tarayıcıda tema/odak/tooltip/ilerleme/iptal ve eski akış kontrolü. Tarayıcı doğrulanamazsa açıkça belirtilir.
6. Kılavuz ve ilgili README/kaynak açıklamaları.
7. Tam eski+yeni pytest takımı ve ayar yedeklemeli duman testi; başlangıçla karşılaştırma. Her adımın ardından ayrı test ve salt okunur gözden geçirme çıktısı.

Son rapor: dosya başına değişiklik, skill/rol kullanımı, başlangıç/son test sonucu, inceleme bulguları ve çözümleri, PowerShell ile beş adımlık elle kontrol ve gerçek model/GPU sınırları.

## 6. Kaynaklandırma ve bilinen sınırlar

Kılavuzda CLIP (Radford vd. 2021), DINOv2 (Oquab vd. 2023), core-set (Sener & Savarese, ICLR 2018), BADGE (Ash vd., ICLR 2020) ve SAHI (Akyon vd., ICIP 2022) kaynakları yer alacak; uygulama aşamasında resmi makale bağlantıları doğrulanacak.

Verilen arXiv bağlantıları keşifte doğrulandı:

- [PPAL — Plug and Play Active Learning for Object Detection](https://arxiv.org/abs/2211.11612): belirsizlik ardından çeşitlilik fikri. Buradaki YOLO GAP + puan ağırlıklı D² seçimi makalenin birebir yeniden uygulaması olarak sunulmayacak.
- [Temporal Coherence for Active Learning in Videos](https://arxiv.org/abs/1908.11757): özgün yöntem takip/graf bağlantıları kullanıyor. Bu görevdeki trackersız komşu IoU yöntemi yalnız zamansal tutarlılık fikrinden esinlenen sadeleştirme olarak açıklanacak.
- [Box-Level Class-Balanced Sampling for Active Object Detection](https://arxiv.org/abs/2508.17849): sınıf dengeleme kaynağı; görevde belirtilen kare puanı özgün yöntemin birebir kopyası diye adlandırılmayacak.
- [Active Learning for Deep Detection Neural Networks](https://arxiv.org/abs/1911.09168): videoda zamansal seçim kuralları bağlamı; ±15 proje varsayılanıdır.

DINOv2/CLIP 224 px sahne temsili küçük insanları ayırmayı garanti etmez. Akıllı seç yalnız ilk aday havuzunda çeşitlilik sağlar. IoU çelişkisi gerçek model hatası dışında kamera hareketi/giriş-çıkıştan da kaynaklanabilir. 100 bütçesi yakınlık, tekrar ve test dışlamaları nedeniyle doldurulamayabilir. Gerçek GPU performansı ve 6 GB bellek davranışı sentetik test başarısından çıkarılamaz.

## 7. Onay noktası

Kullanıcının Aşama 2 talebi gereğince burada duruldu. Bu dosya listesi, ortak kayıt yordamının küçük paylaşımı, güncel sınıf sayımı düzeltmesi ve SAHI ile seçim işinin karşılıklı GPU kontrolü dahil plan onaylanmadan kod yazılmayacak.
