# 1. Ne yapıldı

Videoda kullanılan dosya kullanıcının eğittiği model değildi. Listede görünen `yolov8n.pt`, hazır COCO modeliydi. Pipeline kendi `best.pt` dosyasını listeye eklemediği için iki modelin karıştırılması kolaydı. Yönetici ölçümünde hazır model 1114 karelik iki işte 0 ve 8 kutu verirken kullanıcının modeli başka bir 10 karelik ölçümde 1786 kutu buldu.

Artık başarılı pipeline modeli tarih ve “Pipeline” yazısıyla kütüphaneye ekleniyor. Modelin tanımadığı sınıf, numarasına bakılarak insan veya taşıt sayılmıyor. Hiç sınıf eşleşmiyorsa video işi başlamadan kendi modelini seçmesini söyleyen hata dönüyor. Etiket önerisi, video, kare seçimi ve normal SAHI tahmini aynı çıkarım kodunu kullanıyor.

# 2. Hangi dosyalar değişti

- `backend/utils/cikarim.py`, `ortak.py`: ortak karar, sınıf eşleme ve taşınan parça tahmini.
- `backend/isciler/egitim.py`, `video_etiket.py`, `kare_secim.py`: ortak çıkarım adaptörleri.
- `backend/api/video_etiket.py`: iş başlamadan sınıf denetimi ve model metası.
- `backend/servisler/egitim/egitim_pipeline.py`, `web_egitim.py`, `tur.py`: otomatik kütüphane kaydı ve eğitim türü bilgisi.
- `backend/servisler/model/model_kutuphane.py`, `aktif.py`, `listeler.py`, `sahi_engine.py`, `sahi_is.py`: meta, önbellek, sınıf uyumu ve SAHI normal kolu.
- `testler/test_tek_cikarim.py`, `test_kare_secim_is.py`, `test_v515_sahi_detay.py`; `scripts/cikarim_karsilastir.py`.
- BUG_HISTORY, CHANGELOG, FEATURES, ARCHITECTURE, TESTING ve değişen klasörlerin README belgeleri.

# 3. Nasıl denendi ve sonuç

`python scripts/cikarim_karsilastir.py` çalıştırıldı. Yalnız `%TEMP%/abdul_test_veri` ve `%TEMP%/abdul_test_model/yolov8n_kullanici_best.pt` okundu. Gerçek veri klasörüne yazılmadı. Ayarlar: tam kare, imgsz 640, ön küçültme yok, güven 0.25, NMS IoU 0.70. Üç yol aynı cihazı kullanır (CUDA varsa cuda:0, yoksa CPU). Aşağıda yalnız sayılar değil, sınıf/güven/piksel koordinatları da 1e-5 toleransla eşleşti.

| Kare | Etiket önerisi | Video | SAHI normal | Kutular aynı |
|---|---:|---:|---:|---|
| Ornek-Veri-1-RGB_000000.jpg | 11 | 11 | 11 | Evet |
| Ornek-Veri-1-RGB_000807.jpg | 9 | 9 | 9 | Evet |
| Ornek-Veri-1-RGB_000868.jpg | 4 | 4 | 4 | Evet |
| Ornek-Veri-1-RGB_000940.jpg | 2 | 2 | 2 | Evet |
| Ornek-Veri-1-RGB_000989.jpg | 9 | 9 | 9 | Evet |

Gerçek küçük YOLO ve paketin bus.jpg görüntüsüyle tam kare, 480 piksele ön küçültme ve parçalı çıkarım durumlarında dört adaptör aynı kutuları verdi. Video uyumsuz sınıf testinde 400 ve Türkçe açıklama alındı. Ağır eğitim yama ile taklit edilerek gerçek kütüphanede tam_kare=True kayıt oluştuğu doğrulandı.

Tüm test paketi (yönetici çalıştırdı): **308 geçti, 1 atlandı** (başlangıç 300 geçti, 1 atlandı).

Yönetici düzeltmesi: Codex'in eklediği "sınıf uyumu" denetimi, model listesindeki her modelin sınıf adlarını ayrı
süreçte Ultralytics açarak okuyordu (model başına 4–6 sn). Test takımı 30 sn'den 7 dk'ya çıktı; kullanıcı da Model
sekmesini her açışında bu bekleyişi yaşayacaktı. `backend/utils/cikarim.pt_sinif_adlari` .pt dosyasındaki sınıf
adlarını torch yüklemeden ~5 ms'de okur (hiçbir sınıf/kod yüklenmeyen güvenli okuyucu). Takım yeniden ~55 sn.

Codex bu görevin sonunda kullanım sınırına ulaştı (sabah 05:06'ya kadar); sonraki kodlama görevlerini Claude alt
ajanları yaptı.

Ara doğrulamada SAHI arka plan zamanlama testi 2 saniyelik sınırı 2,03 saniye ile aştı. Aynı test dosyası tek başına tekrar çalıştırıldığında 5 test 1 saniyede geçti. Eşik değiştirilmedi. Son tam çalışmada CPU iş parçacığı rekabetini azaltmak için OMP_NUM_THREADS=1 ve MKL_NUM_THREADS=1 kullanıldı.

# 4. Verdiğim kararlar ve emin olmadığım yerler

- Sınıf eşlemesi küçük harfli adla yapılır; çeviri veya sıra numarasıyla tahmin yürütülmez. Kısmi eşleşmede yalnız bilinen sınıflar tutulur. Sınıf adları okunamıyorsa video başlamaz.
- Meta yoksa tam kare/640; aktif öğrenme parçalı eğitiminde tam_kare=False. Yeni pipeline kayıtları tam_kare=True. Kullanıcının deneme modelindeki eğitim ayarları 640 ve özgün çözünürlüğü gösteriyordu; karşılaştırmada genislik=0 kullanıldı.
- **Kullanıcı için önemli:** Eski pipeline eğitimleri geriye dönük otomatik taranmadı. Bu değişiklikten önce üretilen model kütüphaneye elle eklenebilir; seçili model sessizce değiştirilmedi.
- Etiket işçisinin yalnız kendisine özgü yarım hassasiyet ayarı ortak çıkarıma taşınmadı; normal yollar Ultralytics varsayılan hassasiyetini kullanır. GPU hızı etkilenebilir; bu görevde kutu eşitliği ölçüldü, hız kıyaslanmadı.
- Varsayılan NMS IoU ortak 0.70 oldu. Açık kullanıcı eşikleri farklıysa kutu sayısı farklı olabilir. Güven kalibrasyonu, öneri temizliği, takip ve SAHI dilimleri çıkarımın üstündeki ayrı işlemlerdir; bunların nihai çıktıları aynı olmak zorunda değildir.
- Cihazlar veya modelin füzyon öncesi hazırlık sırası farklı olduğunda küçük sayısal farklar görüldü. Ortak çıkarım ilk tahminden önce modeli aynı cihazda hazırlıyor; regresyon testleri eşitlik toleransını gevşetmeden geçti.
- ByteTrack aynı imgsz ve ön küçültmeyi kullanır; takip kimliklerinin normal predict ile eşit olması beklenmez. Sınıf adı okuması dosya değişimine duyarlı, 128 kayıtlık önbellektedir.
- Bağımsız pipeline çağrısında kütüphane çıktı/modeller altındadır; web işinde çalışma/modeller kullanılır. Kütüphane yazımı başarısızsa eğitim sonucu hata olarak bildirilir; üretilmiş ağırlık korunur.
- Beş karelik sonuç genel doğruluk ölçümü değildir; yöneticinin önceki 10 kare ölçümüyle kareler/ayarlar aynı olmadığından sayıların aynı olması beklenmez.
- İlk test denemesinde Windows geçici klasör izni hatası alındı. Yeniden çalıştırmada PYTEST_ADDOPTS ile çalışma alanında ayrı test klasörü kullanıldı.
- Dosya satır sonları korundu. Commit yapılmadı.
