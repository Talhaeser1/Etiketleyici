# SAHI Raporu

## Değişen dosyalar
- `app.py`: `/api/sahi_tahmin`, `/api/sahi_oneri`
- `static/index.html`: SAHI section (model, görüntü, tile, overlap, conf)

## Eklenen dosyalar
- `sahi_engine.py`: slicing inference + NMS + normal vs SAHI karşılaştırma + sahi_rapor.json
- `sahi_analiz.py`: SAHI kullanım önerisi (çözünürlük/küçük nesne oranı)

## Yeni özellikler
- Büyük görüntü (1080p/4K/8K) tile'lara bölünür, her tile'da YOLO çalışır, koordinatlar birleştirilir, NMS ile çakışan kutular temizlenir.
- Normal YOLO vs SAHI kutu sayısı karşılaştırması ve rapor.

## Korunan
- Eğitim pipeline, mevcut YOLO eğitimi değişmedi; SAHI opsiyonel inference.

## Test sonucu
- pytest: 107/107 geçti
- py_compile: OK