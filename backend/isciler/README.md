# isciler

## Kare seçim işçisi

`python -m backend.isciler.kare_secim --is <is.json>`: altı [seçim yöntemini](../servisler/video/README.md)
tarama → seçim → ön etiket → mevcut `video_etiket.kare_kaydedici` akışında çalıştırır. Varsayılan 1280 px,
Hızlı tarama; yalnız seçilenlerde SAHI. Durum yüzdesi/ETA, iptal bayrağı, seçim JSONL ve aday vektör kaydı üretir.
Model/embedding yükleyicileri testte stub olabilir. Eğitim işçisi ve takip kodu değişmez.

## Bu klasör ne için?
Sunucunun **ayrı bir süreç** olarak başlattığı uzun işler. Böylece bir eğitim ya da video işi çökse bile etiketleme
arayüzü çalışmaya devam eder ve iş iptal edilebilir. Refactor Adım 3'te kökteki dört işçi buraya taşındı.

## İçindeki dosyalar
- `egitim.py` — aktif öğrenme eğitim işçisi: `--is` (bir tur: parçalama, eğitim, test, tahmin), `--video`
  (video testi), `--analiz` (Kılavuz için test tahmini). Sonuç ve ilerlemeyi iş klasörüne yazar.
- `video_etiket.py` — videoyu etiketle (v4.4, `KOD_SURUMU`): best.pt ile kareleri etiketler, kaçırılan karelerde
  kutuları tamamlar; "sadece videoda göster" modunda hiçbir şey kaydetmez. Giriş: `--is`.
- `takip_onizleme.py` — etiketli video önizleme (v4.6, `SURUM`): doğru etiketleri videoda gösterir, etiketsiz
  karelerde kutuyu takip eder. Otomatik etiketleme değildir; etiket klasörüne yazmaz. Giriş: `--is`.
  Sunucu artık bu işçiyi başlatmaz (takip uçları kaldırıldı); `video_etiket.py` `VideoYazici`'yı kullanır, testler
  işçiyi doğrudan çalıştırır.
- `video_araclari.py` — video bölme ve kareye bölme (v4.7, `SURUM`); YOLO çalıştırmaz, etikete yazmaz. Giriş: `--is`.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: sunucunun `subprocess` ile başlattığı, kendi `--is` dosyasından okuyan işler. Girmez: sunucu sürecinde
çalışan iş mantığı (`servisler/`), HTTP (`api/`). Web eğitim işçisi bilerek `servisler/egitim/web_egitim.py`'dedir.

## Bağımlılıklar
`egitim.py` → `utils.ortak`, `servisler.aktif_ogrenme` (kalibrasyon K, oncelik P). `video_etiket.py` → `utils.ortak`,
`isciler.egitim.cokme_korumasi`, `isciler.takip_onizleme` (fonksiyon içinde). `takip_onizleme.py`, `video_araclari.py`
proje modülü import etmez. `api/` ve `run.py` sabit/fonksiyon kullanır: `TP` (takip), `VA` (video araçları), `VET` (video etiket).

## Dikkat
- Başlatma biçimi: `python -u -m backend.isciler.<ad> --is <iş.json>`, `cwd` = proje kökü (`servisler/egitim/tur.py` ve `api/` böyle başlatır).
  Dosya yoluyla (`python backend\isciler\egitim.py`) çalıştırma: `backend.*` importları bulunamaz.
- İşçiler sunucunun belleğini GÖRMEZ: `backend.cekirdek.durum`'u ve `api/`'yi asla import etmemeli. Gerekeni iş
  dosyasından okur, sonucu dosyaya yazar.
- `takip_onizleme` ve `video_araclari`, `video_etiket` / `egitim` / ultralytics / torch'u yüklememeli; testler
  (`test_takip_onizleme.py`, `test_v47.py`) bunu tam modül adıyla denetler.
- `/api/surum` (`api/sayfalar.py`) `video_etiket.py`'nin yolunu gösterir; işçiler sonuçlarına
  `kod_yolu` olarak kendi dosya yolunu yazar.

## İleride yapılabilecekler
- İşçilerin iş/sonuç dosyası okuma-yazması kendi içlerinde; ileride `depolama/`'ya ayrılabilir.

## A1 — 2026-11-06

Etiket önerisi ve video utils/cikarim.py kullanır; kare seçiminin kare_tahmin adaptörü aynı normal çıkarımı çağırır. Sınıf indeksiyle geri dönüş yoktur. ByteTrack ortak imgsz/ön küçültmeyi kullanır, kimlik/takip davranışı ayrı kalır. Kare seçimi kutuları yalnız görüntü kaydında çıktı çözünürlüğüne ölçekler. Flask veya sunucu durumu import edilmez.


## C4 ekleri

`al_deney.py` DKS için tohum tahminini kâhin etiketiyle karşılaştırır; ÖTS için havuzu iki boyutta tahmin eder ve süreyi sonuç satırında saklar. GPU bellek hatasında ikinci boyut 1,5 kata iner. Bunlar yalnız deney kopyasında çalışır.

`al_deney.py --is is.json`: kaynak kopyası, tekrar başına ortak başlangıç, her kola ayrı açılmış etiketler,
eğitim alt süreci, JSON/CSV/grafik, iptal ve süre sınırı. Gerçek veri klasörüne hiçbir çıktı yazılmaz.
`egitim.py`: job seed (varsayılan 42), isteğe bağlı save_period, checkpoint_lr.json, zorluk.json,
tahmin/ozet.json U ve tahmin/vektorler.npz. `vektor_kaydet=False` deney kolunda gereksiz taramayı kapatır.
Vektör tam kare SPPF-GAP 640 geçişidir; tespit çıkarımı yine ortak cikarim yordamındadır.
`kare_secim.py`: tipik/kapsama için tüm karelerden YOLO vektörü, ppal için kutu entropi toplamı; hook finally ile kaldırılır.
`al_deney.py`, `tipik_dino` için yalnız deney kopyasından DINOv2 vektörleri çıkarır; `transformers` eksikse kolu gerekçesiyle atlar.
Deney işçisi isteğe bağlı tekil havuzu kopyadaki karelerde dHash ile oluşturur. Birden çok turda her kol kendi son ağırlığı ve kalan havuzuyla ilerler; her tur sonu sınav sonucu yazılır.

- `etki.py` — `--is <iş.json>` ile tek öneri karesinin etki hesabı. Yalnız tur/etiket/görüntü/checkpoint okur; tur altına önbellek, durum ve sonuç yazar. Flask veya sunucu durumunu içe aktarmaz.
