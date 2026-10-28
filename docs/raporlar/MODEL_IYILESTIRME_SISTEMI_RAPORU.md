# Model İyileştirme Sistemi Raporu

## Değişen dosyalar
- `app.py`: `/api/iyilestirme_onerisi` endpoint'i
- `static/index.html`: "İyileştirme Önerisi" butonu + handler

## Eklenen dosyalar
- `hard_example.py`: hard example mining (düşük confidence, kaçırılan, yanlış tahmin)
- `egitim_iyilestirme.py`: iyileştirme raporu birleştirici

## Yeni özellikler
- Hard Example Mining (zor_ornekler listesi)
- Otomatik iyileştirme önerileri (metrik + veri kalitesi + hard example bazlı)
- Eğitim geçmişi karşılaştırması (mevcut egitim_gecmisi ile)

## Test sonucu
- pytest: 107/107 geçti
- py_compile: OK

## Kullanım
Model sekmesinde "Model İyileştirme Analizi" bölümünde "İyileştirme Önerisi" butonu çalıştırılır.  
Created file successfully: MODEL_IYILESTIRME_SISTEMI_RAPORU.md