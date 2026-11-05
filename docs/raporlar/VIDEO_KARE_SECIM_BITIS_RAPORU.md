# Videodan kare çıkar — bitiş raporu

Tarih: 2026-11-05. Kullanıcının plan onayından sonra uygulandı.

## Keşif ve plan

Dosya:satır haritası, skill envanteri ve onaylanan plan [keşif raporunda](VIDEO_KARE_SECIM_KESIF_PLAN.md). Önceden çok sayıda kullanıcı değişikliği bulunduğundan inceleme HEAD yerine uygulama öncesi SHA256/ZIP kopyasıyla yapıldı. Eğitim, kalibrasyon, eski test dosyaları ve `veri_klasoru.json` başlangıç kopyasıyla aynı kaldı. Test seçimi, test kilidi ve tampon koduna müdahale edilmedi.

## Uygulama

Video sekmesine altı yöntem, ortak ve gelişmiş ayarlar, bağımlılık/model uyarıları, ilerleme/ETA ve iptal eklendi. Model varsa mevcut kaydetme ve içeri alma akışı ön etiketleri “model önerdi” olarak getirir; model yoksa kareler etiketsiz gelir. Test yakınlığı 60 kare olarak korunur ve içeri alma sırasında yeniden kontrol edilir. Varsayılan ön küçültme 1280 px, Windows worker ayarları değişmedi.

### Eklenen dosyalar

| Dosya | İşlev |
|---|---|
| `backend/servisler/video/kare_secim.py` | Numpy seçim algoritmaları, yakınlık filtresi ve SAHI ölçek kararı. |
| `backend/servisler/video/kare_secim_is.py` | Ayar doğrulaması, isteğe bağlı paket kontrolü ve eğitim metadata çözümleme. |
| `backend/servisler/video/kare_vektor.py` | DINOv2/CLIP, YOLO SPPF hook ve bellek hatasında batch küçültme. |
| `backend/depolama/kare_secim.py` | İçerik kimlikli vektör önbelleği ve JSONL günlüğü. |
| `backend/isciler/kare_secim.py` | İptal edilebilir tarama, seçim ve mevcut kaydediciye aktarım. |
| `backend/api/kare_secim.py` | Bilgi, başlatma, durum ve iptal uçları. |
| `frontend/kare-secim.js` | Panel durumu, API bağlantısı, ilerleme ve bağımlılık geri bildirimi. |
| `frontend/kare-secim.css` | Mevcut temalarla uyumlu ve dar ekrana uyarlanan panel. |
| `testler/test_kare_secim.py` | Sentetik algoritma ve SAHI karar testleri. |
| `testler/test_kare_secim_is.py` | Sahte model, gerçek CPU hook, önbellek, iptal ve tarama testleri. |
| `testler/test_kare_secim_api.py` | Kilitler, aktarım, API ve gerçek alt süreç testleri. |
| `docs/raporlar/VIDEO_KARE_SECIM_KESIF_PLAN.md` | Keşif, başlangıç testi ve onay planı. |
| `docs/raporlar/VIDEO_KARE_SECIM_BITIS_RAPORU.md` | Sonuç, doğrulama ve elle deneme kaydı. |

### Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `backend/__init__.py` | Yeni blueprint kaydı. |
| `backend/api/sahi.py` | Kare seçimiyle çakışan SAHI işini ortak kilitle engeller. |
| `backend/isciler/video_etiket.py` | Var olan kare kaydedici paylaşılan fonksiyona çıkarıldı; model olmadan kayıt desteklendi. |
| `backend/servisler/video/etiketle_is.py` | Aynı aktarım akışında proje, mevcut kare ve test yakınlığı kontrolü ile aktarım günlüğü eklendi. |
| `backend/servisler/video/kare_ayikla.py` | Mevcut ölçümün genişliği isteğe bağlı parametre oldu; eski varsayılan korundu. |
| `backend/servisler/model/sahi_engine.py` | INTER_AREA ön küçültme yardımcısı ve isteğe bağlı SAHI batch parametresi eklendi. |
| `backend/servisler/aktif_ogrenme/kuyruk.py` | Zorlanan sınıf sayımında değişmiş etiketlerin gerçekten yeniden okunması sağlandı. |
| `frontend/index.html` | Tek seçim paneli, Türkçe açıklamalar ve video seçimi olayı eklendi. |
| `frontend/kilavuz.html` | Yöntemler, kaynaklar, ayarlar ve sınırlar açıklandı. |
| `requirements.txt` | Yeni paketler yalnız yorum satırlarında isteğe bağlı kurulum olarak belgelendi. |
| `backend/README.md` | Yeni katmanlar tanıtıldı. |
| `backend/api/README.md` | Yeni uçlar belgelendi. |
| `backend/depolama/README.md` | Önbellek ve JSONL depolaması açıklandı. |
| `backend/isciler/README.md` | Yeni seçim işçisi açıklandı. |
| `backend/servisler/video/README.md` | Altı yöntem ve bilimsel kaynakları açıklandı. |
| `backend/servisler/model/README.md` | SAHI ölçek kuralı ve tahmin paylaşımı açıklandı. |
| `backend/servisler/aktif_ogrenme/README.md` | Öncelik ve güncel sınıf sayımının kullanımı açıklandı. |
| `frontend/README.md` | Panel dosyaları ve davranışı açıklandı. |
| `testler/README.md` | Yeni test kapsamı açıklandı. |
| `docs/ARCHITECTURE.md` | Seçim işinin katmanları eklendi. |
| `docs/FEATURES.md` | Kullanıcıya sunulan yöntemler eklendi. |
| `docs/CHANGELOG.md` | Özellik kaydı eklendi. |
| `docs/BUG_HISTORY.md` | Uygulama sırasında bulunan düzeltmeler kaydedildi. |
| `docs/TESTING.md` | Başlangıç ve son doğrulama sonuçları eklendi. |
| `docs/KNOWN_ISSUES.md` | Doğrulanmayan donanım yolları ve yöntem sınırları açıklandı. |

`.verification_video/` altında başlangıç ZIP/hash kaydı, izole test bağımlılıkları, tarayıcı test sunucusu ve betiği, üç ekran görüntüsü, tarayıcı sonuç JSON'u ve JUnit sonucu bulunur. Bunlar üretim bağımlılığı değildir.

## Skill ve roller

Codex için istenen sırayla keşif → plan → uygulama → test → gözden geçirme rollerini ana ajan üstlendi; alt ajan kullanılmadı. `etiket-video` mevcut video/kayıt sözleşmelerinde, `etiket-model` tahmin ve ölçek kararında, `etiket-test` sentetik/entegrasyon doğrulamasında, `etiket-frontend` ve `etiket-uiux` panelin mevcut temalara uyarlanmasında kullanıldı. `review-agent` talimatları değişiklik incelemesine uygulandı. Tam adı `frontend-design` olan skill, özel TDD veya Flask skill'i bulunmadı; proje eşdeğerleri kullanıldı. Konumlar keşif raporunda listelidir.

## Test

| Kontrol | Başlangıç | Son durum |
|---|---|---|
| Pytest | 265 geçti, 35,66 sn | **300 geçti, 42,07 sn** |
| Duman testi | 12 kontrol geçti | **12 kontrol geçti** |
| Tarayıcı | Bu özellik yoktu | Chrome: 1440/850/390 px, dört tema, model/paket uyarıları, gerçek üç kare aktarımı geçti; JS istisnası yok. |

Son tam koşu gerçek scikit-learn ile yapıldı; paket yalnız `.verification_video/kare_secim_test_deps` içine kuruldu. Varsayılan ortamda paket yokken ilgili kümeleme testi atlanır ve arayüz kurulum mesajı gösterir. İlk sandbox koşusundaki geçici klasör erişim hataları normal izinli koşuda giderildi. `test_pipeline.py` projenin mevcut conftest ayarıyla dışlanır; gerçek veri üzerinde eğitim başlatan bu betik çalıştırılmadı. Duman testi öncesinde proje ayarı yedeklendi ve sonunda bayt düzeyinde geri getirildi.

## Gözden geçirme

- Varsayılan/hazır model ayarları eğitim kanıtı sayılmamalıydı: yalnız gerçek eğitim kaydı kabul edildi; bilinmeyende SAHI kapalı ve uyarılı.
- YOLO ilk tahminde katman birleştirebilir: hook ilk taramadan sonra bağlandı ve context manager ile kaldırıldı.
- Güncel etiket dosyası aynı adda değişince sınıf sayımı eski kalabiliyordu: zorlanan sayım gerçek yeniden okumaya çevrildi ve test edildi.
- GPU kilidi tek yönde yeterli değildi: seçim ve SAHI başlatma yönleri birlikte test edildi.
- İş sırasında mevcut kare/test listesi değişebilir: içeri alırken yeniden denetlendi; sonuç yanlış projeye aktarılmaz.
- Panel görünürlük sınıfı mevcut arayüzle eşleştirildi; model/paket durumu görünür sekmede yenilenir.
- Model yükleme ilerlemeyi geriye götürebiliyordu: yüzde monoton yapıldı.
- SAHI parçasının giriş boyutu eğitim metadata'sına bağlı büyüyebilirdi: 640 parça/640 giriş sabitlendi ve günlükte açıkça kaydedildi.
- Yeni seçim yolunda tracker kullanılmadığı ve eski test/eğitim/kalibrasyon dosyalarının değişmediği başlangıç kopyasıyla kontrol edildi.

## Elle kontrol — beş adım

1. Proje kökünde mevcut ortamı açıp uygulamayı başlatın:
   ```powershell
   python app.py
   ```
   Deneme projesi ve Video sekmesinden bir video seçin; aktif model yokken üç model düğmesinin soluk ve açıklamalı olduğunu kontrol edin.
2. “Bulanık ele”yi 3 kare ve yakınlık 0 ile çalıştırın. 1280 px kayıt, ilerleme ve etiketsiz üç yeni kareyi kontrol edin; aynı kareler tekrar eklenmemeli.
3. Çeşitli seçim için isteğe bağlı paketleri kullandığınız Python ortamına kurun ve uygulamayı yeniden başlatın:
   ```powershell
   python -m pip install transformers scikit-learn
   ```
   DINOv2 ile küçük bütçeli seçim yapın; tekrar çalıştırmada önbelleği ve JSONL kayıtlarını kontrol edin. İlk çalıştırma ağırlık indirir. CLIP alternatifi için `python -m pip install open_clip_torch` kullanılır.
4. Projeye uygun aktif model seçin; “Akıllı seç”, “Çelişenler” ve “Az sınıf”ı küçük bütçeyle deneyin. Parçalı/tam kare/bilinmeyen modelde otomatik SAHI kararını, Hızlı/Tam seçimini ve “Model önerdi” durumunu doğrulayın. Uzun bir işi iptal edin; eğitim sürerken yeni seçim isteğinin engellendiğini kontrol edin.
5. Regresyon testlerini çalıştırın ve çalışma klasöründeki günlükleri gözden geçirin:
   ```powershell
   python -m pytest testler -q
   ```
   `<çalışma>/kare_secim/secimler.jsonl` seçim/ayar/puan kaydını, iş klasöründeki `aktarim.jsonl` gerçekten projeye alınan kareleri içerir.

## Bilinen sınırlar

- DINOv2/CLIP 224 px vektörleri sahne çeşitliliğini temsil eder; küçük insanları ayırt etme garantisi yoktur.
- Gerçek DINOv2/CLIP ağırlıkları, FAISS ve RTX 3050/5070 üzerinde GPU çalışması bu oturumda denenmedi; GPU yolları sahte model ve CPU hook ile doğrulandı. İlk ağırlık indirme ağ erişimi ister; indirme/kümeleme sırasında iptal hemen işlenmeyebilir.
- Yakınlık, test koruması, aynı vektörler ve boş kümeler nedeniyle bütçeden az kare gelebilir; korumalar bütçeye üstün gelir.
- Seed, içerik hash'leri, sürümler, ayarlar, puanlar ve aday vektörleri kaydedilir; farklı GPU/paket/kümeleme motorları arasında bit düzeyinde aynı sonuç vaat edilmez.
- Zaman tutarlılığı yalnız sınıf bazlı IoU'dur; hızlı kamera hareketi yanlış çelişki üretebilir. Makalelerin birebir uygulaması veya bilimsel performans doğrulaması iddiası yoktur.
- İptal, o ana kadar tamamlanıp projeye alınmış kareleri geri silmez. ETA yaklaşık değerdir.
- Bilinmeyen eğitim metadata'sı geçmiş eğitim koduna müdahale edilerek doldurulmaz; kullanıcı SAHI'yi elle seçebilir.
