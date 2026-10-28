# Etiketleyici v5.8 — proje incelemesi ve değişiklik raporu

## Projenin özeti

Bu yerel Flask uygulaması, YOLO nesne tespiti için görüntü ve `.txt` etiketlerini yönetir. Kullanıcı karelerde kutu çizer ve onaylar; aktif öğrenme döngüsü, etiketlenmiş verilerle modeli eğitir, etiketsiz karelere öneri yapar, kararsız kareleri öne getirir. Test setini ayırır, eğitim turlarını ve mAP/precision/recall değerlerini kaydeder. Video Merkezi mevcut etiketleri videoda gösterir veya kareleri çıkarır; modelle video tarama, yalnızca videoya çizim ve ayrıca isteğe bağlı veri setine ekleme modlarına sahiptir. SAHI küçük nesne analizi, kalibrasyon, rapor ve etiketçi rolleri ek özelliklerdir.

### Dosya incelemesi

Arşivde 294 kayıt var. `.git`, `__pycache__` ve klasör kayıtları dışındaki 104 özgün dosyanın envanteri çıkarıldı. Kökteki ve `docs/` altındaki Markdown raporları, `OKUBENI.md`, mimari diyagram kaynakları, tüm Python modüllerinin işlev/sınıf listesi, HTML/JS/CSS sayfaları, testler ve gereksinimler incelendi. İki `.pt` dosyası hazır ağırlıklardır; çalışma kodu gibi okunmaz veya eğitim başarımı kanıtı olarak kullanılamaz. Eski raporlardaki endpoint listeleri güncel kaynakla karşılaştırıldı: iki eğitim API'si raporda var görünmesine rağmen `app.py` içinde yoktu.

| Bölüm | Başlıca dosyalar | İşlev |
|---|---|---|
| Sunucu ve veri durumu | `app.py`, `ortak.py`, `etiketci.py` | API, görüntü/etiket erişimi, sınıflar, roller, test ve iş akışı |
| Etiket ve öğrenme | `egitim.py`, `oncelik.py`, `kalibrasyon.py`, `davranis.py` | Ayrı süreçte tur eğitimi, öneri sırası, güven ayarı, kayıt |
| Ayrı YOLO hazırlama/eğitim | `veri_hazirla.py`, `egitim_pipeline.py`, `dataset_islemleri.py` | Train/val/test dizinleri, YAML ve tam kare eğitim |
| Video ve küçük nesne | `video_etiket.py`, `video_araclari.py`, `takip_onizleme.py`, `sahi_engine.py` | Video tarama/kesme/önizleme, SAHI |
| Arayüz | `static/index.html`, `static/tasarim.css/js`, `static/ortak.css/js` | Sekmeler, model/dataset ayarları, etiketleme kanvası |
| Testler/dokümanlar | `testler/`, `docs/`, kök `*.md` | Koruma testleri ve sürüm geçmişi |

## Düzeltilen ve eklenenler

1. `web_egitim.py` ile eksik `POST /api/yolo_dataset_olustur`, `POST /api/egitim_pipeline` ve bunların durum/iptal adresleri eklendi. Arayüz geçerli klasörde artık 404 vermez. İşler ayrı süreçte çalışır, durum dosyasından takip edilir. Yanlış yol ve boş/dolu çıktı klasörü anlaşılır bir hata döndürür. Aynı kaynak/output içine yazmak engellenir.
2. Dataset hazırlama özgün görüntüleri ve mevcut etiketleri kopyalar; resize veya taşıma seçeneği bu akışta kaldırıldı. Var olan dosyalar üzerine yazılmaz. Bölme (seed dahil) ve `data.yaml` çıktısı gösterilir. Kopyalama başarısızlığı artık sessizce başarılı sayılmaz.
3. Tam kare eğitim pipeline'ı eğitim, test, metrik ve rapor adımlarını sürdürür. Seçilen `imgsz`, test ölçümünde de kullanılır. Harici `.pt` adındaki `/` karakteri klasör adına sızmaz. Sınıf bazında AP/P/R, gerçekten ölçülen sınıf indeksinden eşlenir. Test ölçümü başarısız olursa sahte başarı gösterilmez. Pipeline sonuçları geçmiş listesinde görünür.
4. Etiketleme sol paneline koleksiyon/aktif model bilgisi, sağ paneline modelin son test ölçümleri eklendi. Tek bir “accuracy” sayısı uydurulmaz; mAP50, mAP50–95, precision, recall ve ölçülmüş sınıf AP50 gösterilir. Ölçüm yoksa açıkça “Ölçülmedi” yazar.
5. Eğitim sayfasında GPU adı, VRAM, yük, sıcaklık, güç ve aktif işin epoch/model/imgsz/batch/cihaz bilgisi görünür. Donanım aracı desteklemezse bunu belirtir. 4K/1080p ve hız/ayrıntı seçimi, önerilen girdi boyutunu açık işlemle uygular; tam kare ve parça farkı kılavuzda anlatılır.
6. Video Merkezi'nde “Aynı klasör” düğmesi seçimi işaretler, ayrı olarak “Bu klasörleri kullan” düğmesi seçimi etkinleştirir. Ayarlar formu mevcut klasörleri yeniden açınca doldurur. Video kesme/kare çıkarma ile modelle video tarama araçları eski sayfaya götüren iframe yerine ilgili sekmenin içinde çalışır. Kullanıcının video önizleme ve etiket klasörüne yazmama kuralları korunur.
7. Açık/koyu temada yarı saydam paneller, odak görünürlüğü, yumuşak renk geçişleri ve kartlar için `glass-v58.css` eklendi. Geniş ve dar ekran yerleşimi korundu.

## Kullanım

`pip install -r requirements.txt` ardından `python app.py` çalıştır. Kullanıcının Windows kurulumunda PyTorch/CUDA ve video işleme bağımlılıklarını mevcut `OKUBENI.md` yönergesine göre tut. Mevcut veri klasörünü etiketleme ekranında veya Ayarlar'da seç. Eğitim sayfasında **YOLO Dataset Oluştur** için kaynak görüntü klasöründen ayrı, yeni/boş bir çıktı klasörü belirt. **Eğitim Pipeline** tam kare eğitim ve yeni bir train/val/test bölünmesi yapar. Aktif öğrenmenin dondurulmuş test setini kullanmaz; iki akışın mAP rakamlarını aynı test setiymiş gibi karşılaştırma.

## Doğrulama ve sınırlar

138 test geçti (`python -m pytest -q`); buna 10 yeni regresyon testi dahil. `duman_testi.py` görüntü, etiket ve 4K orijinal görüntü denetimlerini geçti. Headless Chromium'da tüm sekmeler açıldı, eski sayfa olmadan iki video aracı yüklendi; aynı klasör durumu, ayarlar seçimi, 4K önerisi ve gerçek YOLO dataset oluşturma butonu test edildi; konsolda JS hatası yoktu. GPU ve gerçek 4K eğitim/model performansı bu ortamda ölçülmedi. Hazır `.pt` ağırlıklarının doğruluğu, test veri seti olmadan söylenemez.

Kaynak çözünürlük ayrı, `imgsz` ayrı parametredir. 3840×2160 görüntüyü `imgsz=640` tam kare işlediğinde küçük nesnelerin ayrıntısı azalabilir; çıktı kutuları kaynak koordinatlarına döner. 4K eğitim zorunlu değildir. 960/1280 ve 1024 px parçalı SAHI başlangıç önerileridir; 12 GB VRAM'de batch/model boyutuna göre ölçmek gerekir. [Ultralytics train](https://docs.ultralytics.com/modes/train) ve [predict](https://docs.ultralytics.com/modes/predict) davranışlarıyla uyumludur.
