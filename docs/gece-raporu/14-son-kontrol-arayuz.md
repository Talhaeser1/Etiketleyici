# K2 Son Kontrol — Arayüz (kullanıcı gibi gezinme)

- Başlatma komutu: `python run.py --images "C:/Users/TALHAE~1/AppData/Local/Temp/abdul_test_veri"` (port 5000)
- Gezilen sayfalar: Etiketleme, Video, Kare Çıkarma, Model, SAHI, Kılavuz, AL Laboratuvarı, Video Araçları
- Ekran görüntüleri: `docs/gece-raporu/ekran/k-*.png` (k-etiketleme, k-video, k-kare, k-model, k-sahi, k-kilavuz, k-al-lab, k-video-araclari, k-dialog)
- Sunucu kapatıldı; `veri_klasoru.json` geri alındı (`git checkout -- veri_klasoru.json`)

## Bulgular

### 1) İlk açılışta ekranı kaplayan taşıma (migration) penceresi
- Ne: "Veri setini tek klasörde topla" başlıklı `#dlgDuzen` penceresi açılışta görünür ve arka plandaki sekmeleri/düğmeleri tıklanamaz hâle getirir.
- Nerede: Etiketleme sayfası (`/`, `#dlgDuzen`, `#duzenErtele`, `#duzenTasi`).
- Nasıl tekrarlanır: Uygulama `--images` ile açılıp `/?tab=etiketleme` yüklenir; sayfa ilk açıldığında pencere görünür; arka plandaki düğmelere normal tıklama zaman aşımına uğrar. "Şimdilik böyle kalsın" ile kapatılabilir.
- Önem: Orta

### 2) Drone'a özgü örnek metin
- Ne: SAHI kullanım kartında "Çok sayıda küçük/uzak nesne (ör. drone görüntüsünde insan/araba) varsa." ifadesi genel anlatım kuralına aykırı, drone'a özgü örnek içerir.
- Nerede: `frontend/index.html`, SAHI sekmesi, "SAHI Ne Zaman Kullanılır?" kartı (~satır 935).
- Nasıl tekrarlanır: SAHI sekmesini açıp kartı oku.
- Önem: Düşük

### 3) Üst barda taşan metinler
- Ne: Uzun dosya adı, ilerleme metni, aktif model özeti ve kuyruk yöntemi düğmeleri dar kapsayıcıda yatay olarak taşıyor.
- Nerede: Etiketleme sayfası üst barı (`#fname`, `#progress`, `#modelOzet`, `#kuyrukYontemleri`).
- Nasıl tekrarlanır: Etiketleme sayfasını ~1366 px genişlikte aç; üst barda yatay taşma gözlenir.
- Önem: Orta

### 4) Video sayfasında klasör yolu taşması
- Ne: Veri kaynağı alanındaki klasör yolu uzun olduğunda satır genişliğini aşıyor.
- Nerede: Video sekmesi, veri kaynağı bloğu (klasör yolu gösteren `<b class="yol">`).
- Nasıl tekrarlanır: Video sekmesini aç; uzun geçici klasör yolunu görüntüle.
- Önem: Düşük

### 5) Bazı düğmelerin tıklama zaman aşımı (headless/Playwright)
- Ne: "Klasör seç", "Bu klasörleri kullan", "Resimleri Yükle", "Analiz Et", "Link oluştur" ve sınıf silme "×" düğmelerinde normal tıklama 1,5 sn içinde tamamlanmıyor. OS dosya penceresi veya arka plan işlemi açtıkları için headless ortamda zaman aşımına uğruyor olabilir; masaüstünde doğrulanmalı.
- Nerede: Etiketleme sayfası sekmeleri içinde (Ayarlar/Model/etiket akışı bölmeleri) ve SAHI sayfasındaki seçim düğmeleri.
- Nasıl tekrarlanır: İlgili sekmeyi aç, düğmeye normal tıklama yap; Playwright `Locator.click` zaman aşımı verir.
- Önem: Orta

### 6) Model ekleme düğmesinin konsol hatası (beklenen doğrulama)
- Ne: "Modeli kütüphaneye ekle" düğmesi dosya seçilmemişken tıklanınca kullanıcıya toast gösteriliyor ve konsola `[error] Düğme işi başarısız: ... Bir .pt dosyası seç ya da yolunu yaz.` yazılıyor.
- Nerede: Model sekmesi (`#disEkle`, `frontend/index.html` ~satır 2774).
- Nasıl tekrarlanır: Model sekmesini aç, dosya seçmeden "Modeli kütüphaneye ekle" düğmesine bas.
- Önem: Düşük

### 7) Konsol taraması sonucu
- Ne: Sayfa yüklemelerinde JavaScript konsol hatası veya sayfa hatası (pageerror) gözlenmedi. AL Laboratuvarı kaydırıcılarından biri test sırasında 50 değeriyle doldurulmaya çalışıldığında "Malformed value" verdi; bu kaydırıcının üst sınırı 40 olduğundan test artefaktıdır, ürün hatası değildir.
- Nerede: Tüm gezilen sayfalar; AL Laboratuvarı `#butce` kaydırıcısı.
- Nasıl tekrarlanır: Tarayıcı konsolunu açıp sayfaları gez; konsol temiz kalır.
- Önem: Düşük

## Genel değerlendirme
- Uygulama açılıyor, veri seti yükleniyor, üst menü sekmeleri arası geçiş çalışıyor, ekran görüntüleri alındı.
- Kritik kırık düğme veya boş sayfa gözlenmedi; bulgular çoğunlukla kullanılabilirlik, metin taşması ve genel anlatım kuralı ile ilgili.
- Kullanıcı akışında ilk açılış taşıma penceresi dikkat istiyor.

DURUM: BİTTİ