## G3 — GPU işlerinin eşzamanlılığı (2026-11-06)

Isı haritası isteği başlarken çalışan GPU işleri varsa 409 döner; aynı anda ikinci harita da kilitle reddedilir. Ancak harita başladıktan sonra başka bir eğitim/analiz işinin başlamasını engelleyen uygulama genelinde ortak GPU rezervasyonu yoktur. Ölçüm sırasında diğer işler başlatılmadı. Ortak kaynak rezervasyonu gelecekte ayrıca ele alınmalı.

## Kare Çıkarma demoları (B, 2026-11-06)
- Çeşitli seç demosu DINOv2/CLIP yerine aktif YOLO'nun SPPF vektörünü (model yoksa renk histogramını) kullanır;
  k-means ve akıllı seç uzaklıkları ekrandaki 2B PCA noktalarında hesaplanır. Uygulamanın gerçek seçimi tam
  vektörlerle çalışır; demo yalnız fikri gösterir (ekranda yazıyor).
- Çelişki şeridi tek bir gerçek karenin etiketlerinden kurulur (nesneler yerinde kabul edilir); veri setinde
  ardışık video kareleri bulunmayabilir.
- Demo ölçümleri sunucu belleğinde önbelleklenir; ilk açılışta 36 kare okunur, model varsa SPPF vektörleri
  (GPU'da ~15 sn) hesaplanır.

## Tek klasör düzeni (v5.15)

- Yalnızca düz klasörler taşınır (resimler + etiketler aynı klasörde). `images/` + `labels/` düzeni ve ayrı etiket
  klasörü (`veriseti_labels` gibi) taşınmaz; olduğu gibi çalışır.
- Eski Pipeline çıktıları (ör. `Surumler\testt3_yolo_train`, `testt1`) taşınmaz; "Geçmiş eğitimi bul" ile bağlanır.
- Taşıma geri alma yalnızca hata anında otomatiktir; başarılı taşımayı geri almak için ayrı bir düğme yok
  (`duzen_tasima_kaydi.json` neyin nereye gittiğini yazar).
- Kökte hem doğrudan resimler hem `<ad>_veri` klasörü varsa durum "karışık" sayılır: kullanılan veri `<ad>_veri`'dir,
  taşıma yapılmaz, Ayarlar'da uyarı görünür.

## Eğitim Pipeline çıktısı taşınınca

- Pipeline eğitiminin `best.pt`'si ve grafikleri, çalışma klasörünün dışındaki çıktı klasöründe durur (ör.
  `…\testt1\models\yolo11m_…`). O klasör taşınınca kayıt dosyasız görünür; tur ağırlıklarındaki gibi otomatik
  bulunamaz, çünkü uygulama yeni yeri bilemez. Çözüm: Eğitim › "Geçmiş eğitimi bul" alanına yeni çıktı kökünü
  (ör. `…\Projeler\YOLOVeri\Surumler\testt1`) bir kez yaz. Eski dosyasız kayıt listede gizli kalır.

## v5.15 SAHI

- Görüntü bazlı önizlemenin kutuları `<çalışma>/sahi_onizleme/*.jsonl`'e yazılır; bellekte yalnızca satır
  ofsetleri kalır. Ofsetler sunucu belleğinde olduğu için sunucu yeniden başlarsa ya da yeni analiz başlarsa
  önizleme kaybolur (dosya yeni analizde silinir). Görüntü ya da JSONL taşınır/silinirse önizleme 410 döner.
- Doğruluk ölçümü sınıf kimliklerini olduğu gibi karşılaştırır: modelin sınıf sırası etiketlerinkiyle aynı
  değilse (ör. COCO `yolo11n.pt` ile kendi etiketlerin) bütün tahminler yanlış alarm görünür.
- Boyut grupları COCO eşikleriyle (32², 96² px, orijinal görüntüde) hesaplanır; 4K görüntüde nesnelerin çoğu
  "küçük" grubuna düşer.
- Seçenekler kapalıyken (varsayılan) parça kenarında kesilen nesne hâlâ iki kutu sayılabilir; bu, sonuçlar
  değişmesin diye bilinçli korundu. "Önerilen birleştirme ayarları" bunu giderir.

## Paket 3 (tek best.pt) sırasında kalanlar

- **Görsel kontrol yapılmadı:** Video Merkezi'ne taşınan "YOLO Dataset Oluştur" bölümünün ekrandaki görünümü
  tarayıcıda doğrulanmadı (Chrome eklentisi oturumda bağlı değildi). Etiket dengesi ve id'ler testle doğrulandı,
  yerleşim gözle kontrol edilmeli.
- **Sınıf uyuşmazlığı artık engel değil, uyarı:** kullanıcı sınıf listesi tutmayan bir modeli seçerse eğitim o
  modelden başlar ve yalnızca `sinif_uyari` yazılır. Bu bilinçli bir seçim (kullanıcının seçimi her yerde geçerli
  olsun istendi), ama yanlış sınıf sırasıyla eğitilen tur bozuk ölçüm üretebilir. Tur ağırlıklarının sınıf listesi
  kayıtlı olmadığı için onlarda uyarı hiç üretilemiyor; `st.DURUM["turlar"]` kayıtlarına `siniflar` eklenirse
  üretilebilir.
- **Ağırlık silme geri alınamaz** ve yedek almaz: dosya doğrudan `unlink` edilir (çöp kutusuna gitmez). Onay
  penceresi bunu yazıyor; isteniyorsa `<çalışma>/silinen_agirliklar/` altına taşıma biçimine çevrilebilir.

## Paket 1 sırasında fark edildi (önceden var, düzeltilmedi)

- `python testler/duman_testi.py` proje kökündeki `veri_klasoru.json`'u geçici klasörüyle **üzerine yazıyor**:
  duman testi gerçek sunucuyu `--images <geçici>` ile başlatıyor, `run.py` de seçimi kalıcı kaydediyor. Testten sonra
  uygulama boş bir klasörle açılıyor; kullanıcının veri klasörü elle (ya da `git checkout -- veri_klasoru.json` ile)
  geri alınmalı. Çözüm: duman testine `VERI_KLASORU_DOSYASI`'nı geçici dosyaya yönlendiren bir ortam değişkeni
  (test_yol_istekleri.py'deki gibi) eklenmeli.
- Eğitim Pipeline'daki model listesi artık yalnızca **indirilmiş** hazır ağırlıkları gösteriyor (Paket 1: "sadece
  diskte var olan modeller"). Önce indirilmemiş bir YOLO modeli de seçilebiliyor ve Ultralytics onu eğitim sırasında
  indiriyordu. İndirme Model sekmesindeki "Hazır YOLO modelleri" listesinden yapılıyor; Paket 6'da bu akış birleşecek.

## Refactor sonrası fark edildi (önceden var, düzeltilmedi)

- Veri kaynağı değiştirildikten hemen sonra konsolda `TypeError: Cannot read properties of undefined (reading 'labeled')`
  (`kategori()` ← `gorunumBilgi()`): `S.images` yeni veri setine geçtiği anda `S.order` bir an eski setin sıralarını
  tutuyor. İşlem başarıyla tamamlanır; refactor öncesi kodda da aynı (taban kodla tarayıcıda denendi).

## Ölü kod taraması (2026-11-06)

Temizlenenler CHANGELOG'da ("Ölü kod temizliği"); `/api/surum` 404'ü düzeltildi (BUG_HISTORY). Kalanlar:

- **Şüpheli hata:** `frontend/ortak.js:33` `data-aktif="/kilavuz"` ile `'kilavuz'` karşılaştırılıyor; `aria-current` hiç işaretlenmiyor.
- `isciler/takip_onizleme.py` artık yalnız testten başlatılıyor (uygulama sadece `VideoYazici`'yı kullanıyor); testleri olduğu için silinmedi.
- Çağıranı olmayan uçlar: `/api/modeller/ekle`, `/api/modeller/sil`, `/api/sahi_oneri`, `/api/video/bilgi`, `/api/video/iptal`, `/api/video_etiket/bilgi`, `/api/video_etiket/geri_al` (şüpheli: `/api/davranis_ozet`, `/api/etiketci_ben`).
- `EgitimPipeline.iptal_et` hiç çağrılmıyor; `_iptal_kontrol` bu yüzden hiç tetiklenmez (iptal tasarımı kararı bekliyor).
- Frontend: `islem.js` hiçbir sayfada yüklenmiyor (ve git'te değil); `tasarim.js` `MOD_UYGULA`, `gomuluKur`; `ortak.js` `GOMULU`/`anaSayfa`/`YOL_SEKME` dalları; kullanılmayan CSS (`ortak.css` `.gitler`, `.git-ust`, `.sayfa-govde`; `index.html` `#hint`, `.tabs`; `glass-v58.css` `#videoTaramaIcerik`; `arac-gomulu.css` `.lejant`, `#serit` — testle korunuyor).
- Tekrarlanan yardımcı: IoU 4 kopya (`utils/bbox._iou`, `ekip/etiketci._iou`, `isciler/video_etiket.iou`, `isciler/takip_onizleme.iou`); `egitim_gecmisi._json_yaz` `ortak.json_yaz` ile aynı işi yapıyor (Windows yeniden denemesi yok).

## Refactor Adım 4'te fark edildi (önceden var, düzeltilmedi)

- ~~`isciler/video_etiket.py` `isle()` içinde tanımsız `job`~~ — düzeltildi (BUG_HISTORY).
- `backend/utils/logger.py` import edildiği anda geçerli klasörde `logs/etiketleyici.log` oluşturur. Modül hiçbir yerden
  import edilmediği için uygulamayı etkilemez; Adım 4 import taramasında bu yüzden kökte boş bir `logs/` oluştu ve silindi
  (tarama artık geçici klasörde çalışır).
- Servis katmanında Flask'a dokunan yardımcılar (eski davranış): `depolama.goruntuler.find_image` ve
  `video_is._video_id` `abort(404)`, `etiketleme.etiketci_kare_kontrol` `jsonify` yanıtı, `emek.davranis_kaydet`
  `flask.g` kullanır; yalnızca istek içinde çağrılmalı.

## Refactor Adım 3'te fark edildi (önceden var, düzeltilmedi)

- ~~**Hiçbir yerden import edilmeyen modüller**~~ — 2026-11-06'da silindi (CHANGELOG): `servisler/kalite/etiket_kalite.py`, `servisler/kalite/istatistik.py`, `servisler/aktif_ogrenme/aktif_ogrenme.py`, `servisler/aktif_ogrenme/hard_example.py`, `servisler/veri/dataset_islemleri.py`, `servisler/egitim/egitim_iyilestirme.py` (ve yalnızca onun kullandığı `servisler/model/model_analiz.py`), `utils/logger.py`. Eski raporlarda adı geçen bazı uçlar (ör. `/api/etiket_istatistik`) bugünkü URL haritasında yok.
- **pytest sırasında arada bir arka plan iş parçacığı uyarısı**: bir test `veri_seti_yukle()` ile izleyici iş parçacığını başlatıyor; sonraki testler `CFG`'yi varsayılana döndürünce iş parçacığı `<proje>/calisma/durum.json` yazmaya çalışıp `FileNotFoundError` basıyor (klasör yok). Zamanlamaya bağlı; test sonuçlarını etkilemiyor (165 passed).
- `egitim_pipeline` ↔ `web_egitim` karşılıklı import ediyor (ikisi de fonksiyon içinde, refactor öncesinden).

## Refactor Adım 2'de fark edildi (önceden var, düzeltilmedi)

- Veri seti seçilmeden `GET /api/davranis.csv` ve `GET /api/davranis_ozet` 500 döner: `CFG["davranis"]` yalnızca `veri_seti_yukle()` içinde kurulur, öncesinde `KeyError: 'davranis'`. Adım 1 kodunda da aynı (bütün parametresiz GET uçları iki adımda karşılaştırıldı). Refactor davranış değiştirmediği için dokunulmadı.

## v5.12 — Tema

- Tema tercihi tarayıcıya özeldir (localStorage); başka bilgisayarda ya da tarayıcıda varsayılan temayla açılır. Gizli pencerede yalnızca o oturum boyunca hatırlanır.
- ~~**`duman_testi.py` proje kökünden çalışmıyor**~~ — refactor Adım 1'de giderildi: dosya `testler/duman_testi.py`'ye taşındı; `KOK = Path(__file__).resolve().parent.parent` artık doğru klasörü (proje kökü) gösteriyor. Çalıştırma: `python testler\duman_testi.py`.
- **`duman_testi.py`, `veri_klasoru.json`'un üzerine yazar** (açık): sunucuyu `app.py --images <geçici klasör>` ile başlattığı için `main()` kayıtlı veri klasörünü geçici klasörle değiştirir. Test sonrası dosya elle geri konmalı; testin davranışı refactor'da bilerek değiştirilmedi.
- **Tema öncesinden kalan, temayla ilgisiz (tema katmanı kapatılınca da aynı ölçüldü):**
  - Mobilde (390 px) Etiketleme tuvali 0–2 px genişlikte: ızgara sabit `230px 1fr 300px`, telefona sığmıyor. Etiketleme düzenini değiştirmek ayrı bir istek gerektirir (CLAUDE.md); çözüm önerisi TODO.md'de.
  - ~~Bağımsız Kılavuz sayfası (`/kilavuz`) yatay taşıyordu~~ — v5.12.1'de düzeltildi (BUG_HISTORY).
  - Devre dışı düğmeler (ör. Model kütüphanesinde "Kullanılıyor") `opacity: .4` ile soluk; WCAG devre dışı kontrolleri kontrast şartından muaf tutar ama okunması zor.
- Menü "Solda" seçiliyken (v5.12.1, her temada): 1100 px'te içerik sütunu 208 px daralır; Etiketleme tuvali 64 px daralır (1440 px'te 910 → 846 px). Varsayılan "Üstte" bu bedeli ödemez.
- Sol menü yalnızca ana uygulamada (index.html) var; bağımsız sayfalar (`.ust-menu`) üst menüyü korur, renkleri temadan alır.
- Tema seçili kart vurgusu CSS `:has()` kullanır (Chrome/Edge 105+, Firefox 121+, Safari 15.4+). Eski tarayıcıda seçim çalışır, yalnızca kart kenar vurgusu görünmez.
- `testler/test_v58_web_egitim.py::test_pipeline_failure_is_reported_not_404` arka plan iş parçacığını 10 sn bekler; makine yüklüyken (ör. aynı anda geliştirme sunucusu + tarayıcı) bir kez zaman aşımına düştü, tekrar çalıştırmalarda geçti. Tema değişikliğiyle ilgisi yok (app.py aynı).

## v5.10 — Eski kayıt sınırları

Eski eğitimde results.csv/grafik_verisi.json saklanmadıysa epoch eğrisi üretilemez; son test metrikleri mevcutsa yine gösterilir. Geçmiş GPU telemetrisi kaydedilmemişse geri üretilemez. Dosya tarihi kullanılan kayıtlarda tarih tahmini olarak işaretlenir. Bir çıktı kökünde birden fazla model varsa ortak egitim_raporu.txt rastgele bir modele atanmaz. Kullanıcının Windows/GPU ortamında gerçek eğitim ayrıca denenmelidir.



- Browsers cannot play `mp4v` (MPEG-4 Part 2) videos produced by OpenCV; the preview player stays black for such files although the file is correct. Downloading the video works. Fix needs an H.264 writer (ffmpeg) — not done.
- SAHI and model-download job state lives in memory: restarting the server forgets a running job.
- Pages outside index.html (rapor, kılavuz, video tools) use the new colors and fonts but not the new layout yet.


- Web pipeline iş durumu sunucu belleğinde tutulur; sunucu yeniden başlarsa eski işin tarayıcıda canlı durumu geri yüklenmez. Çıktı/iş günlüğü çalışma klasöründe kalır.
- Gerçek GPU eğitimi ve 4K VRAM sınırları, kullanıcının kendi CUDA ortamında doğrulanmalıdır.
## Videodan kare çıkar — doğrulama sınırları

- CLIP ağırlıkları ve FAISS bu oturumda denenmedi. DINOv2 için `transformers` kurulu olmalı;ilk kullanımda ~90 MB `facebook/dinov2-small` indirilir. GPU belleği < 1.5 GB, vektör boyutu 384 (CLS token).
  Kurulum: `python -m pip install transformers` (torch sürümü değişmez).
  Paket eksikse `tipik_dino` kolu `@pytest.mark.skipif` ile atlanır; deney hata ile çökmez, anlaşılır uyarı verir.
- 224 px sahne vektörleri küçük nesne çeşitliliğini garanti etmez. IoU tutarlılığı hızlı kamera hareketinde yanlış çelişki verebilir.
- Yakınlık/test koruması veya aynı vektörler nedeniyle istenenden az kare seçilebilir. İptal tamamlanmış kayıtları geri silmez; model indirme/kümeleme sırasında gecikebilir.
- Eğitim bilgisi bilinmeyen modelde otomatik SAHI kapalı kalır ve uyarı gösterilir. Farklı donanım/paket sürümleri arasında bit düzeyinde tekrar üretim garanti edilmez.



## C4 — Literatür kararının sınırları (2026-11-06)

- Titreme seyrek insan etiketlerinde çoğu adayda 0 kalabilir; kamera hareketi telafisi yoktur.
- Mevcut Core-Set etiketlileri başlangıç merkezi saymaz; yakınlık filtresi bütçeyi azaltabilir. Yeni ProbCover ön-örtme yapar.
- Kutu kararlılığı Choi vd. yönteminin aynısı değildir; kaynak metni esinlenme olarak düzeltildi.
- SPPF-GAP sahnenin ortalamasıdır; küçük nesneler kaybolabilir. Eğitim değişince vektör uzayı değişir.
- Üç tekrar azdır; tek tekrarlı duman deneyi yöntem üstünlüğü kanıtlamaz. deterministic=False nedeniyle aynı seed tam bit eşitliği sağlamaz.
- PPAL kalabalık kareleri kayırabilir: conf_aday=.05, en fazla 100 kutu. Zorluk, makaledeki eğitim EMA'sı yerine doğrulama eşleşmesinden hesaplanır; 30 kutudan azsa w=1.2.
- ProbCover δ ayarı ortalama 20 komşu hedefleyen uyarlamadır; makaledeki saflık ayarı değildir. Aynı vektörlerde hedef derece tam tutmayabilir.
- Video pHash/zaman payı güvenlik filtreleri nedeniyle bütçe dolmayabilir. Veri seti kuyruğunda pHash bulunmaz.
- Sunucusuz CLI, başka sunucu süreçlerinin GPU kilidini göremez; aynı GPU'da eşzamanlı deney başlatılmamalıdır.

## G5 — AL Laboratuvarı deney sonucu (2026-11-06)
- `/api/deney/durum` yalnız bu sunucu oturumunda başlatılan son deneyi bilir (`DeneyIsleri.jid` bellekte). Sunucu yeniden
  başlarsa ya da deney `scripts/al_deney_calistir.py` ile sunucusuz çalıştırıldıysa sayfa onu bulamaz ve boş durum gösterir.
  Geçici yol: `sonuc.json`'ı `frontend/sayfalar/al-lab-sonuc.json` olarak kopyala. Kalıcı çözüm için TODO'ya bakın.
- `al-lab-sonuc.json` yokken tarayıcı konsolunda bir 404 satırı görünür (fetch'in doğal kaydı); sayfa bunu hata saymaz.

## D3 — Etki tahmini sınırları (2026-11-07)

Etiketsiz sorgu son modelin 0,25 eşik üstü tahminlerini sahte etiket olarak kullanır; düşük güvenli kutular dışarıda kalabilir. EMA/FP16 checkpoint ve olası AdamW eğitimi nedeniyle TracInCP sonucu yaklaşık sıralamadır. Gerçek, çok checkpoint'li bir turda tam işçi GPU tepe belleği henüz ölçülmedi.
