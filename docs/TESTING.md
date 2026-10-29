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

