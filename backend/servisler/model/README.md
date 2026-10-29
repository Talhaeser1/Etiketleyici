# model

## Bu klasör ne için?
Model dosyaları ve tahmin yöntemleriyle ilgili iş mantığı: kendi eğitilmiş modellerin kütüphanesi, SAHI (parçalı)
tahmin ve model/veri analizi. Servis katmanındadır. Refactor Adım 3'te kökteki dört dosya buraya taşındı; Adım
4'te `app.py`'den `indirme.py`, `sahi_is.py` ve `listeler.py` geldi.

## İçindeki dosyalar
- `model_kutuphane.py` — kendi `best.pt` modellerinin kütüphanesi (v4.7): `ekle` (kopyalar, meta.json yazar),
  `listele`, `sil`, `sonuclari_oku` (results.csv), `argumanlari_oku` (args.yaml), `sinif_adlari` (ayrı süreçte okur).
  Eklemek eğitim başlatmaz, etiketlere dokunmaz.
- `sahi_engine.py` — harici `sahi` paketi gerektirmeyen parçalı tahmin: `sahi_tahmin`, `sahi_vs_normal`, `_nms`.
  Ultralytics ve cv2'yi fonksiyon içinde yükler.
- `sahi_analiz.py` — `sahi_onerisi`: görüntü boyutuna göre SAHI kullanım önerisi.
- `model_analiz.py` — veri kalitesi ve performans analizleri (`veri_kalite_analizi`, `performans_analizi`,
  `iyilestirme_onerileri`, `hata_analizi_ozet`). Yalnızca `egitim_iyilestirme.py` kullanıyor; o da hiçbir yerden
  import edilmiyor.
- `indirme.py` — `DESTEKLENEN_MODELLER`, `_model_var_mi` (weights/, kök, cwd, ultralytics klasörü),
  `_model_indir_calistir(model_id, log)` (arka planda `YOLO(model_id)`; indirme yeri değişmedi).
- `sahi_is.py` — `_sahi_calistir(..., log)` (arka plan işi, `st.SAHI_IS`), `_sahi_onizleme` (ilk görsel, base64 JPEG).
- `listeler.py` — `model_listesi`: başarılı turların `best.pt` dosyaları (yeniden eskiye).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: model dosyasını okuyan, karşılaştıran, tahmin yöntemini uygulayan iş mantığı. Girmez: eğitim (`servisler/egitim/`),
ayrı süreçte çalışan tahmin işleri (`isciler/`), model ağırlıklarının kendisi (`weights/`).

## Bağımlılıklar
Eski dört dosya proje modülü import etmez (standart kütüphane, numpy; sahi_engine'de fonksiyon içi ultralytics/cv2).
Yeni üçü → `cekirdek`, `utils.ortak`, `depolama/calisma`, `aktif_ogrenme/test_seti`; onları `api/` (modeller, sahi, video, takip) kullanır.
Kullananlar:
`api/` (`model_kutuphane as MK`, fonksiyon içinde `sahi_engine.sahi_vs_normal` ve `sahi_analiz.sahi_onerisi`),
`servisler/egitim/egitim_iyilestirme.py` (`model_analiz`), `testler/test_v47.py`, `testler/test_v57_arka_plan.py`.

## Dikkat
- SAHI işi sunucuda arka plan iş parçacığında çalışır (`sahi_is._sahi_calistir`); `sahi_engine` sunucu belleğindeki
  durumu bilmez, yalnızca kendisine verilen yolları kullanır.
- `_sahi_calistir` ve `_model_indir_calistir` günlüğü `log` parametresiyle alır (route `app.logger` verir); servis
  `app` nesnesini import etmez.
- Testler `sahi_engine`'i `sys.modules["backend.servisler.model.sahi_engine"]` ile sahtesiyle değiştirir.

## İleride yapılabilecekler
- `model_kutuphane.py` kendi klasör okuma/yazmasını yapar; ileride `depolama/`'ya ayrılabilir.
- `model_analiz.py` dolaylı olarak kullanılmıyor; kullanıcı karar vermeli.
