# utils

## Bu klasör ne için?
Katmanların en altı: proje modüllerinden bağımsız, saf yardımcı fonksiyonlar. Sunucu da ayrı süreçte çalışan
işçiler de kullanır. Refactor Adım 3'te kökteki `ortak.py` ve `core/logger.py` buraya taşındı.

## İçindeki dosyalar
- `ortak.py` — ortak yardımcılar (yalnızca numpy; torch/ultralytics yok). Bölümleri: genel (`dogal_sirala`,
  `json_oku`/`json_yaz`, `metin_yaz`, `yerel_model`), görüntü (`goruntu_oku`/`goruntu_yaz`), etiket (`etiket_oku`,
  `etiket_temizle`), sınıf yönetimi, Pascal VOC/LabelMe okuma (`voc_oku`, `labelme_oku`), parçalama (`parcalar`),
  kutu geometrisi (`iou_matrisi`), ölçümler (`degerlendir`, `karisiklik`) ve öneri temizleme (`nms`, `oneri_temizle`).
- `logger.py` — standart `logging` yardımcısı (`logger`, `log_event`). **Şu anda hiçbir yerden import edilmiyor.**
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: hiçbir proje modülüne ihtiyaç duymayan küçük, yan etkisiz yardımcılar. Plan Adım 4'te `bbox.py` (`_iou`),
`gpu.py` (`gpu_mesgul`, `_gpu_sayi`) ve `pencere.py` (dosya/klasör pencereleri) de buraya gelecek. Girmez: iş mantığı
(`servisler/`), disk yolu hesabı (`depolama/`), sabitler ve durum (`cekirdek/`).

## Bağımlılıklar
Hiçbir proje modülünü import etmez (ortak.py: json, math, os, re, time, zlib, pathlib, numpy; logger.py: logging).
`ortak.py`'yi kullananlar (`from backend.utils import ortak as O`): `app.py`, `davranis.py`, `kalibrasyon.py`,
`oncelik.py`, `veri_hazirla.py`, `egitim_pipeline.py`, işçiler `egitim.py` ve `video_etiket.py`, iki test.

## Dikkat
- `yerel_model(model, klasor)`: weights/ yolunu çağıran verir (`backend.cekirdek.config.AGIRLIK_KLASORU`); utils,
  `cekirdek`'i import etmemek için yolu kendisi bilmez.
- `ortak.py` işçilerde de çalışır: buraya torch/ultralytics importu ekleme (sunucu ve testler yavaşlar).
- `logger.py` import edildiği anda `LOG_DIR` ortam değişkeninin (yoksa geçerli klasörün) altında `logs/` klasörü
  açar. Kullanılmaya başlanırsa bu yan etki göz önünde tutulmalı.

## İleride yapılabilecekler
- `logger.py` kullanılmıyor; tutulup tutulmayacağına kullanıcı karar vermeli.
