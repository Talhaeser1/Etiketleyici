## v5.12.1 — Tema görsel kalitesi ve menü konumu

- **Menü konumu** (`#menuSecici`): Üstte / Solda, her temada aynı. `<html data-menu>`, `window.TEMA.menuUygula()`, olay `menu-degisti`. Solda iken Etiketleme'de simge şeridi (CSS mask simgeleri, `title` ipucu).
- **Tema kartları**: gerçek ekran görüntüsü önizleme (720×450 JPG), "Önerilen" ve "Etkin" rozetleri görüntü üstünde, başlık/açıklama/palet tüm kartlarda aynı hizada, 4/2/1 sütun. Fareli geniş ekranda karta gelince 720 px önizleme (`#temaBuyuk`).
- Önizlemeleri yeniden üretmek: TESTING.md → v5.12.1.

## v5.12 — Tema sistemi (4 tema)

- **Ayarlar → Tema** (`#ayarlar-tema`, `#temaSecici`): dört kart; her kartta küçük önizleme, ad, açıklama, 4 renklik palet ve "Etkin" işareti. AI Studio Pro kartında "Önerilen" rozeti var. Native radio düğmeleri kullanıldığı için klavyeyle (Tab + ok tuşları) seçilebilir.
- **AI Studio Pro** (`studio`): antrasit, mor eylem + turkuaz işaret rengi, kenarlıksız tonal yüzeyler, bento ölçü kartları, tablo satır vurgusu. (v5.12.1: sol menü artık temaya bağlı değil, bkz. "Menü konumu".)
- **Classic Dark** (`klasik`): siyaha yakın, gölge/bulanıklık/giriş hareketi yok, küçük köşe yarıçapı, daha küçük başlıklar.
- **Spatial** (`uzay`): açık degrade zemin, buzlu cam üst bar/menü/diyalog, yarı saydam kartlar, büyük yarıçap. `prefers-reduced-transparency` açıkken düz paneller.
- **Mission Control** (`kontrol`): lacivert, turkuaz + kehribar, ızgara zemin, bölüm köşe işaretleri, başlıkta radar halkaları (süs), ölçüm sayıları eş aralıklı yazı tipinde. Canlı okumalar yalnızca mevcut `#gpuCanli` / `#egitimCanli` alanlarıdır; yeni veri üretilmez.
- Görsel karşılaştırma: `docs/theme-comparison.html` (4 tema yan yana, sayfa/ekran seçimi, tuval ve içerik genişliği tabloları, taşma/çakışma denetimi). Görüntüler `docs/theme-previews/`.
- Tema bütün sayfalarda geçerli: index.html'deki tüm sekmeler, rapor, kılavuz, video, video araçları, video etiket, takip önizleme ve bunların gömülü (iframe) hâlleri. Başka sekmede seçim değişince açık sayfalar `storage` olayıyla güncellenir.

## v5.11

Aktif öğrenmede eğitilmiş modelden devam etme; yeniden eğitmeden etiket önerme; başlangıç model yolunu görme. Tampon etiketlerin korunmasına dair doğru açıklama. Eğitim hazırlama ve tahmin süreçleri ayrı anlatılır.

## v5.10 — Eğitim sonuç merkezi

Tam kare ve aktif öğrenme geçmişi; seçilebilir eğitim, son test metrikleri, gerçek epoch eğrileri (mAP, P/R, box/cls/DFL loss, learning rate), sınıf kartları, süre, tamamlanan ve hedef epoch, ayarlar, YOLO görselleri ve CSV indirme. Geçmiş eğitimi bul alanı mevcut çıktı klasörünü bağlar; yeniden eğitim başlatmaz. Kullanım ve davranış CSV'leri etiketleme emeği kayıtları olarak ayrı kalır.


## Class Management (Sınıf yönetimi)
- Sınıf bölümündeki **Yönet** düğmesi (yalnızca yönetici) paneli açar: sınıf no, renk, ad, kısayol (1-9), kullanım (etiket/kutu sayısı).
- **Ekle:** yeni id = mevcut sınıf sayısı (hiçbir id kaymaz). **Yeniden adlandır:** yalnızca classes.txt'deki ad değişir, etiket dosyalarına dokunulmaz. **Renk:** `calisma/sinif_renkleri.json`'da saklanır (classes.txt biçimi değişmez).
- **Sil:** kullanılan sınıf (herhangi bir etiket dosyasında geçiyorsa) engellenir ve etkilenen etiket/kutu sayısı gösterilir. Kullanılmayan ama son olmayan sınıf da silinmez, çünkü sonraki sınıfların numarasını kaydırırdı; yalnızca kullanılmayan SON sınıf silinebilir.
- Her değişiklikten önce classes.txt, `calisma/yedek/classes_<zaman>.txt` olarak yedeklenir.
- API: `GET /api/siniflar`, `POST /api/siniflar/{ekle,yeniden_adlandir,sil,renk}`. Kod: `ortak.sinif_*`, `app.py` "sınıf yönetimi" bölümü.

## Design system (v5.7)
- `static/tasarim.css`: tokens (colors for light/dark, Space Grotesk + IBM Plex Sans), full-page layout, `.blok` two-column sections, `.olcu` big numbers, `.dagilim` bars, `.birak` drop zone, `.bos-durum` empty states.
- `static/tasarim.js`: builds the section rail for every full-page tab with 2+ sections (label from `data-ray` or the `h2`), scroll progress, one-time reveal, count-up for `[data-sayi]`, light/dark toggle (`window.MOD_UYGULA`), lazy `<details class="gomulu" data-src>` iframes. Respects `prefers-reduced-motion`.
- Events: `sekme-degisti` (fired by `sayfaSec`), `icerik-guncellendi` (fire after rendering dynamic content so counters/bars animate).


## v5.8
- Canlı GPU/epoch ve gerçek model metrikleri etiketleme/eğitim ekranında.
- Çözünürlük ve hedefe göre eğitim girdisi önerisi, 1080p/4K kılavuzu.
- Video araçları ve video tarama aynı sayfa içinde, klasör seçim/uygulama durumu görünür.
- Korunan özgün çözünürlükle YOLO export ve tam kare eğitim pipeline API'si.
# Arkadaş davetinde kayıt yetkisi

- Kişi başına inceleme veya doğrudan kayıt yetkisi davet oluştururken seçilir.
- İnceleme kayıtları çalışma klasörünün `inceleme/` bölümünde bekler; yönetici kutuları görür, onaylar veya reddeder.
- Eski davetlerin doğrudan kayıt hakkı sürer. Etiketsiz kareler, model eğitilmemiş olsa da arkadaş listesinde görünür.
- `--public-url` kalıcı Cloudflare tünelinin HTTPS adresini davet bağlantısına ekler.

