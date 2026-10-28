# Etiketleme Platform Raporu

## Değişen dosyalar
- `app.py`: `/api/etiket_istatistik`
- `static/index.html`: "Etiket İstatistikleri" section + yenile butonu

## Eklenen dosyalar
- `etiket_kalite.py`
- `aktif_ogrenme.py`
- `istatistik.py`

## Yeni özellikler
- Etiket kalite kontrol (kutu dışı, sıfır boyut, duplicate, sınıf hatası)
- Aktif öğrenme öncelik puanlama
- Etiket istatistikleri (toplam/etiketli/etiketsiz, sınıf dağılımı, ortalama kutu alanı)

## Korunan fonksiyonlar
- Canvas, kaydetme, labels yapısı, video/takip değişmedi.

## Test sonucu
- pytest: 107/107 geçti
- py_compile: OK