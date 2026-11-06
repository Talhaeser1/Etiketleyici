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
- `drise.py` — D-RISE benzeri ısı haritası için saf numpy parçaları: `maske_uret`, `maske_partileri`, `maskeler`,
  `ortule`, `iou`, `benzerlik`, `topla`, `izgaraya_indir`, `hesapla`. `ORTME_DEGERI=114`,
  `YONTEM="D-RISE benzeri, kara kutu örtme"`.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: hiçbir proje modülüne ihtiyaç duymayan küçük, yan etkisiz yardımcılar. Durum gerekiyorsa parametre olarak
alınır (`gpu_mesgul` gibi). Girmez: iş mantığı
(`servisler/`), disk yolu hesabı (`depolama/`), sabitler ve durum (`cekirdek/`).

## Bağımlılıklar
Hiçbir proje modülünü import etmez (ortak.py: json, math, os, re, time, zlib, pathlib, numpy; pencere.py: os,
subprocess, sys; drise.py: yalnız numpy). Bu kural `drise.py` için de geçerlidir: modeli kendisi kurmaz, dışarıdan
`tahminci` fonksiyonu alır (servis katmanı `servisler/kalite/aciklama.py` bunu `cikarim.py` ile kurar).
`bbox`, `gpu`, `pencere`'yi `api/` ve `servisler/kalite/aciklama.py` kullanır.
`ortak.py`'yi kullananlar (`from backend.utils import ortak as O`): `api/`, servisler, `davranis.py`, `kalibrasyon.py`,
`oncelik.py`, `veri_hazirla.py`, `egitim_pipeline.py`, işçiler `egitim.py` ve `video_etiket.py`, iki test.
`cikarim.py` ortak çıkarımı verir: `toplu_tahmin(model, resimler, karar, batch=16, ...)` ve `_modeli_hazirla`
(`tahmin_et` ile aynı hazırlık; varsayılan davranış değişmedi).

## Dikkat
- `yerel_model(model, klasor)`: weights/ yolunu çağıran verir (`backend.cekirdek.config.AGIRLIK_KLASORU`); utils,
  `cekirdek`'i import etmemek için yolu kendisi bilmez.
- `gpu_mesgul` sunucunun iş sözlüklerini (`st.IS`, `st.ANALIZ`, `st.VIDEO`, `st.VE`) ve web pipeline'ının
  `WEB_ISLER.active` fonksiyonunu parametre olarak alır. Sıfır argümanlı bağlama `api/egitim_pipeline.py`'dedir
  (`gpu_mesgul()`; `WEB_ISLER` orada kurulur). Route'lar, `WebIsler` ve izleyici onu kullanır.
- `pencere.py`: tkinter Flask iş parçacığında açılmaz (Windows'ta donma). Testler `yama("_dosya_penceresi", ...)` ile
  değiştirir.
- `ortak.py` işçilerde de çalışır: buraya torch/ultralytics importu ekleme (sunucu ve testler yavaşlar).

## İleride yapılabilecekler
- Kullanılmayan `logger.py` 2026-11-06 ölü kod temizliğinde silindi.

## A1 — 2026-11-06

cikarim.py: saf model kararı, ad tabanlı sınıf eşleme, ön küçültme, tam/parçalı tahmin ve özgün piksel koordinatları. Mevcut parcalar/parca_birlestir uygulaması buraya taşındı; ortak.py geriye uyumlu adları dışa aktarır. Yeni modül proje importu yapmaz; Ultralytics fonksiyon içinde yüklenir.

## G3 — D-RISE benzeri ısı haritası

`drise.py`: saf numpy; proje içi import yok. Maskeler `maske_partileri` ile parti parti üretilir; `hesapla` varsayılan 200 maskeyle hedef
kutunun benzerliğini (`iou × hedef sınıftaki kutunun güveni`) ağırlık olarak kullanır ve `Σ ağırlık·maske`
haritasını biriktirir (`ORTME_DEGERI=114`, gri örtme). Model çağrısı dışarıdan `tahminci` fonksiyonuyla verilir.
Ortak çıkarım `cikarim.toplu_tahmin`/`_modeli_hazirla` ile yapılır; `tahmin_et` varsayılan davranışı değişmedi.
Servis: `servisler/kalite/aciklama.py` → `isi_haritasi_hesapla`, `IsiMesgul`, `_isi_modeli` (lru_cache, mtime),
`_ISI_KILIT` (aynı anda tek hesap). Uç: `GET /api/acikla_isi/<path:name>` (yalnız yönetici, `ETIKETCI_UCLARI`'nda
yok; dosya yazmaz). Test: `testler/test_g3_drise.py`.
