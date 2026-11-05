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

## v5.15 — Ayrıntılandırma (hepsi opsiyonel)

Kaynak: Akyon, Altinuc, Temizel, "Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection",
IEEE ICIP 2022 (arXiv:2202.06934).

| Seçenek | Makaledeki karşılığı | Ne değişir |
|---|---|---|
| Tam kare ekle | FI (full inference) | Büyük nesneler parçalara sığmasa da bulunur |
| NMM + IOS + sınıf bazlı | SAHI paketinin GREEDYNMM / IOS varsayılanı | Parça kenarında kesilen nesne çift sayılmaz |
| Etiketlerle karşılaştır | Tablo 1–2'deki AP50, AP50s/m/l yaklaşımı | Kutu sayısı yerine doğru/yanlış/kaçan |
| Görüntü bazlı önizleme | Şekil 1 | Hangi nesnenin nerede bulunup kaçırıldığı görülür |
| Detaylı rapor | — | Sınıf/boyut dağılımı, süre, CSV |

Değişen/eklenen dosyalar: `backend/servisler/model/sahi_engine.py`, `sahi_is.py`, yeni `sahi_degerlendirme.py`,
`backend/api/sahi.py`, `backend/cekirdek/durum.py`, `frontend/index.html`, `testler/test_v515_sahi_detay.py`.
Test: 223/223 geçti.
