# 08 — Neden paneli ve ısı haritası

## 1. Ne yapıldı

Etiketleme ekranına iki açıklama aracı eklendi. “Bu kareyi neden önerdim?” paneli, öneri puanına hangi ölçümlerin katkı yaptığını gösterir. Ayrıca modelin özelliklerine göre benzer olan, daha önce kullanıcı tarafından etiketlenmiş en fazla altı kareyi listeler. Benzer görünmek, modelin o karelerden etkilenerek karar verdiğini kanıtlamaz. Vektör kaydı yoksa panel bunu açıkça söyler.

“Isı haritasını hesapla” düğmesi seçili kutunun çevresini 500 farklı maskeyle örter. Model her örtülmüş görüntüyü yeniden inceler. Kutuyu bulma başarısındaki değişim, görüntünün üzerine renk olarak çizilir. Bu, modelin duyarlılığını gösterir; neden-sonuç kanıtı değildir. İşlem yalnız düğmeye basılınca çalışır ve etiket kaydetmez.

## 2. Hangi dosyalar değişti

- `backend/api/aktif_ogrenme.py`, `backend/api/etiketleme.py`: yalnız yöneticiye açık iki uç.
- `backend/servisler/aktif_ogrenme/neden.py`: öneri bileşenleri ve benzer etiketli kareler.
- `backend/servisler/kalite/aciklama.py`, `backend/utils/drise.py`, `backend/utils/cikarim.py`: maskeler, toplu model çıkarımı ve ısı haritası.
- `frontend/index.html`, `frontend/sayfalar/neden-panel.js`, `frontend/sayfalar/isi-haritasi.js`, `frontend/tasarim.css`: düğmeler, panel ve çizim. Mevcut etiketleme yerleşimi korunur.
- `testler/test_g2_neden_panel.py`, `testler/test_g3_drise.py`: hesaplama, erişim, metin ve hata denetimleri.
- İlgili klasör README dosyaları ile `docs/CHANGELOG.md`, `FEATURES.md`, `TESTING.md`, `TODO.md`, `ARCHITECTURE.md`: kullanım ve sınırlar.

## 3. Nasıl denendi ve sonuç

Gerçek veri klasörü `C:/Users/Talha Eser/Downloads/testt3` yalnız okunur. Tarayıcı denemesi geçici `abdul_test_veri` kopyasında yapılır; kaynak görüntüler ve etiketler değiştirilmez.

- Hedefli G2/G3 testleri: **20 geçti, 43,55 sn**.
- Tam takım `python -m pytest testler -q`: **408 geçti, 2 atlandı, 214,42 sn**. Dış süreç sınırı 600 sn tutuldu. Varsayılan geçici dizin erişilemediğinden `--basetemp` ve `cache_dir`, izinli `abdul_deney_cikti` altına yönlendirildi.
- Playwright ile Etiketleme ekranında ilk `Ornek-Veri-1-RGB_000000.jpg` karesinin ilk insan kutusunda gerçek harita hesaplandı. Model `yolo11m_1793171688/best.pt`, cihaz CPU: **500 maske, hesap 206,297 sn; tarayıcı isteği 207,417 sn**. HTTP 200 ve gerçek 32×32 ızgara alındı; maskesiz taban benzerlik 0,6682. 10 dakika aşılmadı, N=200 denenmedi. Aynı sırada testler de CPU kullanıyordu; bu süre tek iş performans karşılaştırması değildir.
- G2 için geçici veri kopyasında tahmin turu ve vektör kaydı yoktu. Tohum kuyruğunda normalde gizli olan düğme Playwright ile açıldı; gerçek API'nin dürüst boş durumu görüntülendi. Bu ekran dolu katkı/benzer kare listesini doğrulamaz; bunların kuralları otomatik testlerle denetlendi.
- Yenilenen görüntüler: [`g2-panel.png`](ekran/g2-panel.png) ve [`g3-isi-haritasi.png`](ekran/g3-isi-haritasi.png).
- Kökteki beş geçici `.test-*` klasörü silindi, kalan yok. Gerçek `testt3` verisi yalnız okundu; tarayıcı geçici kopyada çalıştı. Sunucu kapatıldı ve 5093 portunun kapalı olduğu doğrulandı.

Otomatik testler katkı paylarının toplamını, benzer karelerin kullanıcı etiketli olmasını, maske hesabını, erişim denetimini, hata yanıtlarını ve etiketlerin değişmemesini denetler. Tarayıcı ölçümü ise gerçek modelle bir kutu için kullanılabilirliği ve hesaplama süresini gösterir; tüm görüntülerde aynı kaliteyi kanıtlamaz.

## 4. Verdiğim kararlar ve emin olmadığım yerler

- Başlık “Modelin gözünde en çok benzeyen etiketli kareler” olarak sabitlendi. Benzerlik puanı yüzde değil, iki ondalıklı kosinüs benzerliğidir.
- Yeni uçlar `ETIKETCI_UCLARI` listesine eklenmedi. Etiketçi erişimi 403, GPU meşgulken ısı haritası isteği 409 döner.
- Yeni stiller `tasarim.css` içinde tutuldu. Birleştirmeden kalan `index.html` çatışması giderildi.
- Tam kare modeli bütün küçültülmüş sahneyi, parçalı model kutuyu içeren parçayı görür; yalnız kutunun çevresi maskelenir. Mevcut uygulamada alt sınır 64 model pikselidir. Tasarım belgesindeki en az 320 piksellik bağımsız kırpıntıdan bu sapma, modelin gördüğü çevreyi korumak içindir.
- Makaledeki tüm sınıf olasılıkları yerine mevcut çıkarımın hedef sınıf güveni ve kutu örtüşmesi kullanılır. Bu nedenle adı “D-RISE benzeri”dir.
- Harita tek model, kutu ve maske örneklemesine bağlıdır. Küçük nesneler ile farklı modellerde aynı kalite veya süre beklenemez. Maskesiz görüntüde kutu yeterince bulunamazsa harita verilmez.
- G6 TracIn etki tahmini açık kaldı. Arayüzde 2000 maskelik ayrıntılı seçenek de henüz yok; varsayılan 500 maske kullanılıyor.
- GPU meşguliyet denetimi istek başlangıcındadır. Harita başladıktan sonra başka bir GPU işinin başlamasını önleyen ortak rezervasyon yoktur; aynı anda ikinci harita ise kilitle engellenir.
