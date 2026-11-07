# video

## Videodan kare çıkar

`kare_secim.py` saf seçimleri; `kare_vektor.py` isteğe bağlı DINOv2/CLIP ve aynı YOLO'daki SPPF hook'unu;
`kare_secim_is.py` doğrulama, eğitim metadata'sı ve mevcut kare numaralarını içerir. Ayrı süreç
`backend.isciler.kare_secim` tarar; Flask ve sunucu durumu işçiye import edilmez.

- **Eşit pencere** (`esit`): `kare_secim.esit_pencere_sirasi` kareleri bütçe kadar eşit zaman penceresine böler
  (`kare_ayikla.pencerelere_bol`) ve her pencereden yakınlık/test kurallarını geçen en keskin kareyi alır.
- **Demolar:** `kare_demo.py` Kare Çıkarma sayfasının salt okunur hesaplarıdır; yukarıdaki fonksiyonları yeniden
  kullanır, diske yazmaz, sonuçları bellekte önbellekler. `YoloVektorHook` kancayı çalışan ağa
  (`predictor.model.model`, yoksa `model.model`) bağlar (Ultralytics 8.4).
- **Çeşitli seç:** L2 normlu 224 px DINOv2/CLIP vektörleri → FAISS varsa FAISS, yoksa sklearn MiniBatchKMeans;
  her dolu kümeden en keskin/merkeze yakın kare. Alternatif k-merkez (core-set). Kaynaklar:
  [DINOv2 (Oquab vd. 2023)](https://arxiv.org/abs/2304.07193), [CLIP (Radford vd. 2021)](https://arxiv.org/abs/2103.00020),
  [Sener & Savarese, ICLR 2018](https://arxiv.org/abs/1708.00489). Vektör cache anahtarı video SHA256/model/revizyon/dönüşüm/sürümleri içerir.
- **Bulanık ele:** mevcut `olc(kare, genislik=640)` ile Laplacian; en düşük floor(N×p/100) elenir.
  Eski CLI'nin `olc` varsayılanı 960 olarak korunur.
- **Tekrar at:** mevcut dHash/Hamming + en az aralık; ortak yakınlık da ayrıca uygulanır.
- **Akıllı seç:** mevcut öncelik puanı → 2× aday → aynı YOLO SPPF GAP/L2 → seed'li D²×puan seçimi.
  [PPAL](https://arxiv.org/abs/2211.11612) ve [BADGE (Ash vd., ICLR 2020)](https://arxiv.org/abs/1906.03671)
  esinli uyarlamadır; birebir algoritma iddiası yoktur. Hook context çıkışında kaldırılır.
- **Çelişenler:** t±k ile mevcut sınıf bazlı açgözlü IoU eşleştirmesi; iki yönlü eşleşmeyen/toplam kutu oranı.
  [Temporal Coherence](https://arxiv.org/abs/1908.11757) fikrinin trackersız sadeleştirmesi; özgün takip/graf uygulanmaz.
- **Az sınıf:** güncel insan onaylı sayımla `(max(N)/max(1,Nc))**alfa` × kutu belirsizliği toplamı.
  [Box-Level Class-Balanced Sampling](https://arxiv.org/abs/2508.17849) sınıf dengeleme kaynağıdır.
- **SAHI:** imgsz/eğitim genişliği ≈1 (%5 tolerans) ise açık, <1 ise kapalı; bilinmiyorsa kapalı+uyarı.
  1280 ön küçültme üzerinde 640 parçalar/640 çıkarım. Hızlı: yalnız ön etiket; Tam: puanlamada da.
  [Akyon vd., ICIP 2022](https://arxiv.org/abs/2202.06934).
- **Yakınlık:** seçim sonrası açgözlü ±15; mevcut test payı 60 bağımsız korunur. Mevcut kare/etiketler dışlanır.
  Zamansal seçim kaynağı [arXiv:1911.09168](https://arxiv.org/abs/1911.09168); eşikler proje kararıdır.

Modelli kareler mevcut `video_etiket_kayit_al` ile M durumunda alınır; modelsizlerde .txt oluşturulmaz.
Kayıtlar: `<çalışma>/kare_secim/secimler.jsonl`, işte `secim.jsonl` ve gerçek aktarım için `aktarim.jsonl`.
Model eğitimi/test/kalibrasyon değiştirilmez. Yalnız sınıf sayımının `zorla=True` yolu güncel içerikleri okur.
Kısıt: 224 px temsiller sahneyi ayırır, küçük nesneyi garanti etmez; kurallar bütçeyi azaltabilir.

## Bu klasör ne için?
Video iş mantığı (sunucu sürecinde ve komut satırında çalışanlar). Servis katmanındadır. Refactor Adım 3'te kökteki
`kare_ayikla.py`, Adım 4'te `app.py`'den `video_is.py`, `etiketle_is.py`, `takip_is.py` ve `arac_is.py` buraya
taşındı. Ayrı süreçte çalışan video işleri burada değil, `isciler/`'dedir.

## İçindeki dosyalar
- `kare_ayikla.py` — videodan ya da hazır kare klasöründen etiketleme için kare seçer: keskinlik (`keskinlik`,
  `tipik_keskinlik`), benzerlik (`dhash`, `hamming`) ve zaman pencereleriyle (`pencerelere_bol`, `adet_kadar_sec`);
  `videodan_yaz`, `klasorden_yaz`. Komut satırı aracıdır (`main`); sunucu import etmez.
- `video_is.py` — video testi: `_video_id` (geçersizse `abort(404)`), `video_meta_olustur`, `video_kontrol`.
- `etiketle_is.py` — videoyu etiketle: `ve_ayar_temizle`, `test_kare_numaralari`, `video_etiket_kayit_al` (işçinin
  karelerini veri setine alır), `video_etiket_kontrol`, `video_kareleri_onaysiz`.
- `takip_is.py` — yalnızca `takip_yol` (video araçlarının yol doğrulaması). Takip önizleme uçları kaldırılınca
  yalnız onların kullandığı yardımcılar 2026-11-06'da silindi.
- `arac_is.py` — video araçları: `arac_kontrol`, `_yasak_yol_mu` (çıktı etiket/görüntü klasörüne yazılamaz).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: videoyla ilgili, sunucu sürecinde ya da komut satırında çalışan iş mantığı. Girmez: ayrı süreçte çalışan
video işçileri (`isciler/video_etiket.py`, `takip_onizleme.py`, `video_araclari.py`), HTTP (`api/video*.py`).

## Bağımlılıklar
`kare_ayikla.py`: yalnızca standart kütüphane, numpy ve cv2; hiçbir modül onu import etmiyor, Kılavuz sayfası
komutunu gösteriyor. `*_is.py` → `cekirdek` (durum, `COKME_KODLARI`), `depolama/calisma`, `servisler/ayarlar`,
`utils.ortak`; kullananlar `api/` ve `egitim/tur.py` (izleyici: `video_kontrol`, `video_etiket_kontrol`). `api/` ve video işçileri yalnızca kare ad biçimini (`<video>_004530.jpg`) paylaşır.

## Dikkat
- Çalıştırma artık modül yoluyla (proje kökünden):
  `python -m backend.servisler.video.kare_ayikla --video "...\video.MP4" --cikti "...\yeni_kareler" --adet 1000`.
  Kılavuz sayfasındaki (`frontend/kilavuz.html`) kopyalanabilir komut buna göre güncellendi.
- Dosyanın kendi açıklamasındaki örnekler eski biçimi (`python kare_ayikla.py`) gösterir; içerik bilerek değiştirilmedi.
- Kare adı biçimi `video_etiket` işçisi ve `api/` ile ortaktır; değiştirilirse ikisi de etkilenir.
- `*_kontrol` fonksiyonları sunucu kilidi (`st.KILIT`) tutulurken izleyiciden ya da route'tan çağrılır; işçi
  süreçleri bu dosyaları değil `isciler/`'i çalıştırır. Önizleme işleri etiket yazmaz (CLAUDE.md kuralı).


## C4 ekleri

`kare_secim.py` saf numpy Lloyd/k-means++, tipik temsilci ve bloklu ProbCover/δ içerir.
`kare_secim_is.py` tipik/kapsama/ppal yöntemlerini ve yolo vektörünü doğrular. Mevcut kare vektörleri ön-örtmeye girer.
Modeli olmayan istek reddedilir; eski DINOv2/CLIP bağımlılık denetimleri sürer, numpy k-means ek paket istemez.
Kare Çıkarma SAHI demosu tahminlerin özgün piksel kutularını ve normal/SAHI ayrıntılarını salt okunur API'ye iletir; arayüz özgün boyuttan küçük resme ölçekler.
Akıllı seç demosu, etkin modelin tahminlerini varsa mevcut etiketlerle karşılaştırıp doğru/yanlış/kaçırılan sayılarını döndürür.
`GoruntuVektoru("dinov2")`, ilk kullanımda `facebook/dinov2-small` ağırlıklarını indirir; CLS vektörünü döndürür.

