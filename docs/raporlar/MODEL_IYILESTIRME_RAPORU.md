# Model İyileştirme Raporu

## Değişen dosyalar
- `app.py`: `/api/model_analiz`, `/api/veri_kalite` endpoint'leri
- `static/index.html`: "Model İyileştirme Analizi" section + JS

## Eklenen modüller
- `model_analiz.py`: veri_kalite_analizi, performans_analizi, iyilestirme_onerileri, hata_analizi_ozet

## Eklenen analizler
- Veri kalitesi (etiketsiz, bozuk, geçersiz koordinat, çok küçük/büyük kutular, sınıf dengesi)
- Performans (P/R/F1/mAP50/mAP95, sınıf bazlı)
- Hata analizi (FP/FN oranı özeti)
- Otomatik iyileştirme önerileri

## Performans etkisi
- Kod yolu değişmedi; analiz on-demand çalışır.

## Test sonuçları
- pytest: 107/107 geçti
- py_compile: OK

## Kullanım
Model sekmesinde "Model İyileştirme Analizi" bölümünden veri kalitesi ve model performans analizi çalıştırılır; sonuçlar JSON olarak gösterilir.  
Created file successfully: MODEL_IYILESTIRME_RAPORU.md