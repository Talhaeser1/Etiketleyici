# TEKNİK RAPOR — Arayüz Yeniden Düzenleme (v5.2)

Bu çalışma **yalnızca frontend organizasyonu ve kullanıcı deneyimi** üzerine yapılmıştır. Backend
fonksiyonları, API endpoint isimleri ve veri formatları **değiştirilmemiştir**.

## 1. Değişen / eklenen dosyalar

| Dosya | Durum | Yapılan |
|-------|-------|---------|
| `static/ortak.js` | değişti | 9 ana sekmeli ortak navigasyon; sayfa→sekme eşlemesi |
| `static/ortak.css` | değişti | Ana sekme çubuğu, kart tasarımı, klavuz butonu, tooltip, kısayol (`kbd`) stilleri |
| `static/index.html` | değişti | 9 sekmeli tek-sayfa yapısı, panel bölmeleri, klavuz modali, sadeleştirme |
| `app.py` | değişti | `/model`, `/sahi` yönlendirmeleri `?tab=` biçimine güncellendi (yalnızca redirect) |
| `TEKNIK_RAPOR.md` | yeni | bu rapor |

Backend API'leri, `testler/` altındaki testler ve tüm işlem modülleri (`egitim.py`, `video_etiket.py`,
`takip_onizleme.py`, `video_araclari.py`, `sahi_engine.py`, vb.) **olduğu gibi korunmuştur**.

## 2. Sayfa / sekme yapısı

Ana gezinme artık tek bir sekme çubuğu (`#anaSekmeler`) ile yönetiliyor. Her sekme kendi içeriğini
gösterir; geçişlerde DOM elemanları korunur, `?tab=` adresi güncellenir (geri/ileri ve yenileme güvenli).

| Sekme | İçerik |
|-------|--------|
| **Etiketleme** | Görüntü listesi + tuval + sınıf/kutu paneli (sadece etiketleme) |
| **Video** | Etiketli Video Önizleme + Video Araçları kartları |
| **Model** | Model yönetimi, YOLO modelleri, model seçimi/bilgisi, metrikler, veri kalitesi, video taraması |
| **SAHI** | SAHI aktif/pasif, tile/overlap, küçük nesne analizi, SAHI raporu |
| **Video Araçları** | Video bölme, kare çıkarma, format işlemleri |
| **Eğitim** | Dataset oluşturma, eğitim pipeline, turlar, öğrenme eğrisi |
| **Raporlar** | Tur raporu, sonuç kılavuzu, CSV dışa aktarma |
| **Kılavuz** | Klavye kısayolları, model/eğitim kavramları, SAHI açıklaması |
| **Ayarlar** | Veri seti seçimi, gelişmiş ayarlar, etiketçi yönetimi |

## 3. Taşınan / birleştirilen özellikler

- **Video birleştirme:** "Etiketli göster" ve "Video da göster" tek bir **"Etiketli Video Önizleme"**
  kartında birleştirildi (`/takip-onizleme`). Bu bölüm mevcut etiketleri videoda gösterir; yeni etiket
  üretmez, `labels/` klasörüne yazmaz, YOLO inference çalıştırmaz.
- **Video Araçları** ayrı kart olarak korundu (`/video-araclari`).
- **Model ile Video Taraması** (`/video-etiketle`, YOLO inference) silinmedi; model tabanlı bir işlem
  olduğu için **Model** sekmesine taşındı.
- **Eğitim içeriği** eski "Model ve eğitim" karma panelinden ayrılıp **Eğitim** sekmesine alındı.
- **Etiketçiler (arkadaşların)** bölümü **Ayarlar** sekmesine taşındı.
- **Etiketleme kısayolları** etiketleme panelinden **Kılavuz** sekmesine taşındı.

## 4. Etiketleme sayfasında kaldırılanlar

- "Neden bu sınıf?" (sınıf açıklama / açıklanabilirlik) paneli kaldırıldı.
- "Bu kare neden gösteriliyor?" uzun bilgilendirme paneli kaldırıldı.
- Uzun kısayol ve kontrol açıklamaları sadeleştirildi.
- Yerine yalnızca **Senin çalışman**, **Sınıf** ve **Bu görüntüdeki kutular** bırakıldı.

> Not: İlgili JS fonksiyonları (`nedenGuncelle`, `aciklaIste`, `aciklaCiz`) eleman yoksa sessizce
> çıkacak şekilde koruma altına alındı. Backend `/api/acikla` uç noktası **silinmedi**.

## 5. Her sayfaya kendi kılavuzu

Her sekmede "Bu sayfa nasıl kullanılır?" butonu (`klavuz-btn`) var; tıklayınca o sayfaya özel kısa
adım listesi bir modalda açılır (`#klavuzModal`). İçerik `KLAVUZ_ICERIK` nesnesinde tanımlıdır.

## 6. Düzeltlen geçiş / JS hataları

- `/model`, `/sahi` yönlendirmeleri eski `?page=` yerine yeni `?tab=` biçimine getirildi (aksi halde
  sekme doğru açılmıyordu).
- `$('#epModeller').onfocus` → var olmayan `#epModeller` yerine doğru `#epModel` elemanına bağlandı
  (yüklemede fırlatma riskini kaldırır).
- `bolumCiz()` fonksiyonu hedef eleman yoksa çökmemesi için korumalı hale getirildi; `#mdBolum`
  kapsayıcısı Durum bölümüne eklendi (veri bölme tablosu artık çizilebilir).
- Kaldırılan açıklama elemanlarına (`#acikla*`, `#neden*`) giden JS çağrıları null-güvenli.

## 7. Tasarım

- Büyük kart yapısı (`kart`, `kart-satir`, `rehber-grid`), daha az metin.
- Tooltip bileşeni (`ipucu`) ve `kbd` tuş görselleri eklendi.
- Etiketleme dışındaki sekmeler tam genişlik, kart tabanlı ve kaydırılabilir panel düzeninde.
- Karanlık/açık tema değişkenleri korundu (`ortak.css` tasarım sistemi).

## 8. Korunan (dokunulmayan) özellikler

- Tüm etiketleme mantığı: kutu çizme, taşıma, boyutlandırma, undo/redo, kaydetme, YOLO txt formatı.
- Video işleme, takip sistemi (`/takip-onizleme`, `/video-etiketle`, `/video-araclari`) — sayfalar ve
  backend işleri birebir korundu.
- Eğitim sistemi: aktif öğrenme, test seti, turlar, pipeline, metrikler.
- SAHI analizi ve raporu.
- Etiketçi (arkadaş) işbirliği, davranış/emek kayıtları, tünel.
- **Hiçbir API endpoint adı değiştirilmedi, hiçbir backend fonksiyonu silinmedi. Sahte buton
  veya backend bağlantısız özellik eklenmedi.**

## 9. Doğrulama

- `python -m py_compile app.py` → başarılı
- `node --check` (index.html + ortak.js scriptleri) → başarılı
- HTML yapı kontrolü: tüm paneller mevcut, açık/kapanmış etiket dengeli, `id` çakışması yok
- JS→DOM eleman kontrolü: 162 referansın tamamı mevcut ya da korumalı
- `python -m pytest testler/ -q` → **107 passed**
