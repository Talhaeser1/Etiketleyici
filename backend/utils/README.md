# utils

## Bu klasör ne için?
Katmanların en altı: proje modüllerinden bağımsız, saf yardımcı fonksiyonlar. Sunucu da ayrı süreçte çalışan
işçiler de kullanır. Refactor Adım 3'te kökteki `ortak.py` ve `core/logger.py`, Adım 4'te `app.py`'deki saf
yardımcılar (`bbox.py`, `gpu.py`, `pencere.py`) buraya taşındı.

## İçindeki dosyalar
- `ortak.py` — ortak yardımcılar (yalnızca numpy; torch/ultralytics yok). Bölümleri: genel (`dogal_sirala`,
  `json_oku`/`json_yaz`, `metin_yaz`, `yerel_model`), görüntü (`goruntu_oku`/`goruntu_yaz`), etiket (`etiket_oku`,
  `etiket_temizle`), sınıf yönetimi, Pascal VOC/LabelMe okuma (`voc_oku`, `labelme_oku`), parçalama (`parcalar`),
  kutu geometrisi (`iou_matrisi`), ölçümler (`degerlendir`, `karisiklik`) ve öneri temizleme (`nms`, `oneri_temizle`).
- `bbox.py` — `_iou(a, b)`: iki kutunun (x1, y1, x2, y2) kesişim / birleşim oranı.
- `gpu.py` — `gpu_mesgul(pipeline_aktif, egitim, analiz, video, video_etiket)`: ekran kartını kullanan işin adı ya
  da None; `_gpu_sayi(parts, index)`: nvidia-smi çıktısından sayı.
- `pencere.py` — `_klasor_penceresi(baslik)`, `_dosya_penceresi(baslik, turler)`: tkinter seçicisini ayrı süreçte açar.
- `logger.py` — standart `logging` yardımcısı (`logger`, `log_event`). **Şu anda hiçbir yerden import edilmiyor.**
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: hiçbir proje modülüne ihtiyaç duymayan küçük, yan etkisiz yardımcılar. Durum gerekiyorsa parametre olarak
alınır (`gpu_mesgul` gibi). Girmez: iş mantığı
(`servisler/`), disk yolu hesabı (`depolama/`), sabitler ve durum (`cekirdek/`).

## Bağımlılıklar
Hiçbir proje modülünü import etmez (ortak.py: json, math, os, re, time, zlib, pathlib, numpy; pencere.py: os,
subprocess, sys; logger.py: logging). `bbox`, `gpu`, `pencere`'yi `api/` ve `servisler/kalite/aciklama.py` kullanır.
`ortak.py`'yi kullananlar (`from backend.utils import ortak as O`): `api/`, servisler, `davranis.py`, `kalibrasyon.py`,
`oncelik.py`, `veri_hazirla.py`, `egitim_pipeline.py`, işçiler `egitim.py` ve `video_etiket.py`, iki test.

## Dikkat
- `yerel_model(model, klasor)`: weights/ yolunu çağıran verir (`backend.cekirdek.config.AGIRLIK_KLASORU`); utils,
  `cekirdek`'i import etmemek için yolu kendisi bilmez.
- `gpu_mesgul` sunucunun iş sözlüklerini (`st.IS`, `st.ANALIZ`, `st.VIDEO`, `st.VE`) ve web pipeline'ının
  `WEB_ISLER.active` fonksiyonunu parametre olarak alır. Sıfır argümanlı bağlama `api/egitim_pipeline.py`'dedir
  (`gpu_mesgul()`; `WEB_ISLER` orada kurulur). Route'lar, `WebIsler` ve izleyici onu kullanır.
- `pencere.py`: tkinter Flask iş parçacığında açılmaz (Windows'ta donma). Testler `yama("_dosya_penceresi", ...)` ile
  değiştirir.
- `ortak.py` işçilerde de çalışır: buraya torch/ultralytics importu ekleme (sunucu ve testler yavaşlar).
- `logger.py` import edildiği anda `LOG_DIR` ortam değişkeninin (yoksa geçerli klasörün) altında `logs/` klasörü
  açar. Kullanılmaya başlanırsa bu yan etki göz önünde tutulmalı.

## İleride yapılabilecekler
- `logger.py` kullanılmıyor; tutulup tutulmayacağına kullanıcı karar vermeli.
