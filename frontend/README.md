# frontend

## Bu klasör ne için?
Tarayıcıda çalışan arayüzün tamamı: HTML sayfaları, CSS ve JavaScript. Eskiden `static/` adını taşıyordu.
Flask bu klasörü `static_folder` olarak sunar, ama adres yolu `static_url_path="/static"` ile aynı kaldı:
tarayıcı dosyaları hâlâ `/static/...` adresinden ister. Arka uçtan (Python) ayrı bir klasör olması, arayüz
dosyalarının sunucu koduyla karışmamasını sağlar.

## İçindeki dosyalar
- `index.html` — ana uygulama: Etiketleme, Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar sekmeleri. `/` adresi bunu döndürür (sunucu `</head>` öncesine tema betiği ekler).
- `kilavuz.html` — `/kilavuz`: kısayollar, kalibrasyon ve eşik grafikleri.
- `video.html` — `/video`: Videoda göster ve Video araçları sekmeleri; ikisi iframe ile `/takip-onizleme?embed=1` ve `/video-araclari?embed=1` açar.
- `takip_onizleme.html`, `video_araclari.html`, `video_etiket.html` — `/takip-onizleme`, `/video-araclari`, `/video-etiketle` sayfaları.
- `rapor.html` — tur raporu sayfası. `/rapor` adresi ana sayfaya yönlendirdiği için bu dosyaya yalnızca `/static/rapor.html` ile ulaşılıyor; kullanımı belirsiz.
- `video_araclari-inline.js`, `video_etiket-inline.js` — video araçlarını ana sayfada iframe yerine Shadow DOM içinde açar; stili `arac-gomulu.css`
  (gölgeye `ortak.css` de yüklenir: oradaki `main.duzen` bağımsız sayfa düzenini ezmek için kurallar `:host main.duzen`
  ile yazılır; sütunlar pencereye değil bölüm genişliğine göre). Bu bölümler `index.html`'de `blok tek-sutun`.
- `ortak.css`, `ortak.js` — v4.7 temel stil ve bağımsız sayfaların ortak üst menüsü (`?embed=1` ile menü gizlenir).
- `tasarim.css`, `tasarim.js` — v5.7 tasarım sistemi: renk token'ları, bölüm rayı, giriş hareketi, sayma.
- `tema.js`, `temalar.css` — dört tema (`data-gorunum`) ve menü konumu (`data-menu`); tercih tarayıcının localStorage'ında.
- `glass-v58.css`, `experience-v58.js` — v5.8 cam yüzeyler; canlı GPU/eğitim okumaları ve çözünürlük rehberi.
- `egitim-sonuclari.css`, `egitim-sonuclari.js` — Eğitim sonuçları paneli (gerçek epoch kayıtlarından grafik).
- `fonts/` — yerel yazı tipleri (IBM Plex Sans, Space Grotesk; SIL OFL lisansları yanında).
- `tema-onizleme/` — Ayarlar → Tema kartlarındaki dört önizleme görseli.
- `themes/` — v5.6 öncesi beş eski tema CSS'i. Hiçbir sayfa yüklemiyor (kod içinde `themes/` geçmiyor).

## Buraya ne girer, ne girmez?
Girer: tarayıcının indirdiği her şey (HTML, CSS, JS, yazı tipi, görsel). Girmez: Python kodu (`backend/` ya da
kökteki modüller), kullanıcı verisi ve model ağırlıkları (`weights/`), belgeler (`docs/`).

## Bağımlılıklar
Hiçbir Python modülünü import etmez. Sayfalar sunucunun `/api/...` uçlarını çağırır; `backend.create_app()` bu klasörü
`app.static_folder` üzerinden okur (`index()` ve `send_from_directory` çağrıları).

## Dikkat
- Klasör adı `frontend`, URL yolu `/static`. HTML içindeki `/static/...` adreslerini değiştirme.
- Sayfaların çağırdığı `/api/...` adresleri değişmemeli; sunucu tarafında taşınan route'lar aynı URL'yi korumalı.
- Element id'leri JavaScript ve testler tarafından kullanılıyor; değiştirme.
- `tasarim.css` ve `temalar.css` içindeki yorumlarda eski `static/` adı geçiyor; yalnızca yorum.

## İleride yapılabilecekler
- `themes/` klasörü ve `rapor.html` kullanılmıyor gibi görünüyor; silinip silinmeyeceğine kullanıcı karar vermeli.
