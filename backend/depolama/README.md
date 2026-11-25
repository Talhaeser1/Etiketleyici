# depolama

## AL Laboratuvarı Atlas dosyaları

`atlas.py` içindeki `atlas_dosyasi(kok, tur, ad=None)`, `frontend/` altında var olan üretilmiş Atlas HTML dosyasının göreli yolunu döndürür. Ders ve makale adları mevcut dosya adlarıyla birebir eşleştirilir; kullanıcı girdisi dosya yoluna eklenmez.

## Kare seçimi kayıtları

`kare_secim.py`: `VektorOnbellek`, iptal denetimli SHA256 ve flush/fsync yapan JSONL yazımı.
Cache pickle açmaz; bozuk vektör yeniden hesaplanır. Video içeriği, kare no, model/revizyon ve dönüşüm
kimliği ayrılır. Kümeleme/puanlama yoktur; yöntemler [video servisinde](../servisler/video/README.md).

## Bu klasör ne için?
Diske okuma/yazma ve yol hesabı katmanı: görüntü listesi, etiket dosyalarının yeri, sınıf listesi, kayıtlı veri
klasörü ve çalışma klasörünün (calisma/) alt yolları. İş mantığı içermez. Refactor Adım 4'te `app.py`'deki bu
yardımcılar içerikleri değiştirilmeden buraya taşındı. Kod buradadır; verinin kendisi kullanıcının veri setinde ve
çalışma klasöründedir.

## İçindeki dosyalar
- `calisma.py` — `calisma(*p)` (çalışma klasörü altında yol; veri seti seçilmeden `<proje>/calisma`), `video_dizini`,
  `ve_dizini`, `arac_dizini` (iş klasörleri), `_tur_dizini` (eğitim turu klasörü).
- `goruntuler.py` — `goruntu_adlari()` (images klasöründeki resimler, doğal sıralı, 3 sn önbellek; önbellek
  klasöre bağlı, `st._ONB["yol"]`: klasör değişince süre dolmadan yeniden taranır), `find_image(ad)` (ad klasördeki
  adla harfi harfine aynı değilse 404: Windows'ta `A.PNG` ile `a.png` aynı dosyayı açar ama rol ve sahiplik kayıtları
  adı düz metin karşılaştırır; kare adı alan her yeni uç dosyaya `find_image` üzerinden ulaşmalı).
- `etiketler.py` — `label_path(resim)` (.txt yolu), `etiketli_kume()` (etiket dosyası olan kareler, 2 sn önbellek, klasöre bağlı,
  frozenset), `etiket_degisti()` (önbelleği geçersiz kılar; etiket yazan her kod çağırmalı), `etiket_yaz(resim,
  satirlar)` (etiket dosyasını yazar + `etiket_degisti`; boş dosya "nesne yok" demektir; Adım 6'da save_labels'tan).
- `siniflar.py` — `read_classes()` (classes.txt; dosya yoksa varsayılan `insan/tasit` yazar), `sinif_dosyasi_yaz`
  (önce yedek, sonra atomik yazım), `sinif_renkleri()` (çalışma klasöründeki `sinif_renkleri.json`).
- `veri_klasoru.py` — `veri_klasoru_kaydet`, `veri_klasoru_oku` (kökteki `veri_klasoru.json`), `_veri_modu_bul`
  (yolo / ayri / ayni düzen etiketi).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: dosya/klasör yolu hesabı ve basit okuma/yazma. Girmez: kararlar ve hesaplar (`servisler/`), HTTP (`api/`),
saf yardımcılar (`utils/`). Disk okuyan yeni bir yardımcı yazılırsa ilgili dosyaya konur.

## Bağımlılıklar
Import eder: `cekirdek.durum` (`st.CFG`, önbellekler `st._ONB`, `st._ETK`), `cekirdek.config` (`BASE`,
`VERI_KLASORU_DOSYASI`), `utils.ortak`; `siniflar.py` → `calisma.py`. Servis çağırmaz (`_veri_modu_bul` bu yüzden
burada). Kullananlar: `api/`, `run.py` ve hemen bütün `servisler/` modülleri.

## Dikkat
- `find_image` geçersiz adda Flask `abort(404)` çağırır (önceden de öyleydi); yalnızca istek içinde çağrılmalı.
- Yollar `st.CFG`'den çağrı anında okunur: testler `st.CFG`'yi değiştirince yeni yollar hemen geçerli olur.
- `read_classes()` classes.txt yoksa dosyayı oluşturur (yan etki, eski davranış).
- `veri_klasoru.json` proje kökündedir; `duman_testi.py` bu dosyanın üzerine yazar (bkz. `testler/README.md`).

## İleride yapılabilecekler
- Mevcut modüllerin (`davranis.py`, `egitim_gecmisi.py`, `model_kutuphane.py`, işçiler) kendi okuma/yazmaları
  bilerek buraya ayrılmadı.


## C4 deney kopyası

`deney.py` kaynak tarama, classes.txt okuma, içerik özetiyle gerçek dosya kopyası ve seçilmiş etiketleri açma içerir.
Kaynak dosyalara yazılmaz. Kopya images/kahin, kol labels ve eğitim parça klasörleri birbirinden ayrıdır.
