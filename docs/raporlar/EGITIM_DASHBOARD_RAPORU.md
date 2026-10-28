# Eğitim Dashboard Raporu

## Değişen dosyalar
- `app.py`: 3 yeni endpoint (`/api/egitimler`, `/api/egitim/<id>`, `/api/egitim/karsilastir`)
- `static/index.html`: "Eğitim Sonuçları Dashboard" section + JS (kartlar, liste, karşılaştırma tablosu)

## Eklenen dosyalar
- `egitim_gecmisi.py`: eğitim listeleme/detay/karşılaştırma yardımcıları

## Eklenen API'ler
- GET /api/egitimler
- GET /api/egitim/<id>
- GET /api/egitim/karsilastir?tur1=&tur2=

## Frontend bölümleri
- Dashboard kartları (toplam eğitim, en yüksek mAP50, en iyi model, son eğitim)
- Eğitim listesi tablosu
- İki tur seçip karşılaştırma tablosu (Precision/Recall/mAP50/mAP50-95 + fark + kazanan)

## Test sonucu
- pytest: 107/107 geçti
- py_compile: OK

## Kullanım
Dashboard Model sekmesinde otomatik yüklenir. Eğitim turları `calisma/turlar/` altında saklanır; metrikler sonuc.json ve results.csv'den okunur.  
Created file successfully: EGITIM_DASHBOARD_RAPORU.md