# v5.10 — Eğitim sonuçları

Proje, Flask tabanlı YOLO etiketleme uygulamasıdır. Görüntü ve videolardan kare hazırlama, etiketleme, veri seti bölme, tam kare model eğitimi, aktif öğrenme ve sonuç analizi içerir.

## Düzeltilen sorun

Tam kare eğitimleri ayrı dosyalara kaydedilirken model özeti, tur sayacı ve öğrenme CSV'si yalnız aktif öğrenme kayıtlarını okuyordu. Bu yüzden tamamlanmış eğitim başka ekranlarda yok görünüyordu. Ortak geçmiş okuyucusu iki akışı birleştirir; test setleri farklı olduğunda karşılaştırma uyarısı gösterir.

## Yeni sonuç ekranı

- Daha büyük yazılar ve cam tasarımla uyumlu metrik kartları.
- Eğitim seçimi, tamamlanan eğitim sayısı, gerçek/hedef epoch, süre ve veri bölünmesi.
- Son test mAP50, mAP50–95, precision, recall ve sınıf sonuçları.
- Gerçek epoch dosyasından altı grafik; son test ölçümüyle doğrulama ölçümü karıştırılmaz.
- Mevcut YOLO grafikleri, model yolu, eğitim ayarları ve indirilebilir epoch CSV'si.
- Rapor bağlantısı aynı uygulamanın yeni eğitim sonuçlarına gider.
- Gömülü video araçlarında daha okunabilir düğme ve alanlar.

## Önceki eğitimi gösterme

Mevcut veri ve çalışma klasörünü seçin. Eğitim görünmezse Eğitim → Geçmiş eğitimi bul alanına eski çıktı klasörünü veya model klasörünü yazın. Örneğin testt1 altında models klasörünüz varsa testt1 yolunu kullanın. Yeniden eğitim gerekmez; etiket ve görüntüler değiştirilmez.

Epoch grafiği için results.csv gerekir. Bu dosya yoksa mevcut son test raporu gösterilebilir, ancak geçmiş eğri ve GPU değerleri uydurulmaz. Bir çıktı kökünde birden fazla model varsa ortak metin raporu rastgele bir modele bağlanmaz.

## Doğrulama sınırı

Otomatik regresyon ve DOM/veri akışı testleri uygulandı. Gerçek Windows/GPU eğitimi bu ortamda çalıştırılmadı. Tarayıcı işlem kısıtı nedeniyle bu sürümün görsel ekran kontrolü tamamlanamadı. Paylaşılan eğitim değerleri uygulamaya sabit veri olarak eklenmedi.
