# 11 — SAHI doğruluğu

## 1. Ne yapıldı

SAHI demosu normal ve parçalı tahminleri aynı karedeki YOLO etiketleriyle sınıf ve IoU ≥ 0,5 koşulunda karşılaştırıyor. Doğru, yanlış ve kaçırılan kutular ayrı çizgi biçimleriyle gösteriliyor. Demo modelin adını ve hazır model uyarısını gösteriyor.

Kutu kaymasını sentetik bir nesneyle sınadım: özgün 1280×720 karede (900, 450, 940, 490) kutusu, 480 piksellik parçalardan sonra aynı koordinatlara döndü; 320×180 küçük resimde başlangıç (225, 112,5) oldu. `sahi_engine._sonuctan_kutular` yerel `xyxy` koordinatına parça başlangıcını ekliyor; Ultralytics `xyxy` değeri letterbox sonrası değil, verilen parça boyutuna göre dönüyor. Bu yolda sistematik çizim veya birleştirme kayması saptanmadı. Gerçek karede yanlış kutuların nesne yanına düşmesi model tahmininden kaynaklanabilir; tek tek tahminlerin nedenini bu deney kanıtlamaz.

## 2. Hangi dosyalar değişti

`backend/api/kare_demo.py`, `backend/servisler/video/kare_demo.py`, `backend/servisler/model/sahi_degerlendirme.py`, `frontend/sayfalar/kare-cikarma.js`, `frontend/sayfalar/kare-cikarma.css`, `scripts/sahi_dogruluk_olc.py`, `testler/test_v515_sahi_detay.py` ve ilgili README ile değişiklik/test belgeleri.

## 3. Nasıl denendi ve sonuç

Salt okunur test kopyasındaki 150 JPEG'den ad sırasıyla eşit aralıklı 20 kare seçildi. Model: `yolov8n_kullanici_best.pt` (insan, tasit); eşik 0,25; SAHI örtüşme 0,2; model girdisi 640; sınıf bazlı birleştirme; IoU eşleşme eşiği 0,5. Bu 20 karede toplam 92 etiket vardı. Komut: `python -m scripts.sahi_dogruluk_olc <test-kopyasi> <model-kopyasi>`.

| Yöntem | Doğru | Yanlış | Kaçırılan |
| --- | ---: | ---: | ---: |
| Normal | 88 | 21 | 4 |
| SAHI 480 | 0 | 89 | 92 |
| SAHI 640 | 0 | 172 | 92 |
| SAHI 960 | 9 | 215 | 83 |

Ölçüm kodu görüntüleri ve etiketleri yalnız okur. Sentetik koordinat ve eşleştirme testleri de çalıştırıldı.

## 4. Kararlar ve emin olmadıklarım

Bu veri ve modelde SAHI belirgin biçimde kötüleşti; daha çok kutu başarı göstergesi değil. Küçük parçada sahne bağlamı kayboluyor, büyük nesneler bölünebiliyor. Sonuçlar bu 20 kare, tek model ve belirtilen eşiklerle sınırlı. Her yanlış kutunun görsel nedenini ayrı ayrı belirlemedim; koordinat testi yalnız sistematik yer değiştirmeyi dışlar.
