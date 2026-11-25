# backend

## Video kare seçimi

`api/kare_secim.py` → `servisler/video/kare_secim_is.py` → ayrı `isciler/kare_secim.py`;
saf seçim `servisler/video/kare_secim.py`, vektörler `kare_vektor.py`, disk kayıtları `depolama/kare_secim.py`.
Yeni blueprint yalnız dört yönetici ucu ekler. Mevcut VE iş yuvası ve kare aktarımı paylaşılır.
Yöntemler ve kaynaklar: [video README](servisler/video/README.md).

## Bu klasör ne için?
Sunucu tarafının (Flask + YOLO) katmanlı evi. Refactor Adım 3'te kökteki modüller, Adım 4'te `app.py`'nin
yardımcıları, Adım 5'te yetki ve uygulama kurulumu, Adım 6'da route'lar (blueprint'ler) buraya taşındı. Kökte
yalnızca başlatıcılar kaldı: `run.py` (`main()`, `app = create_app()`) ve geriye uyum için kısa `app.py`.

## İçindeki dosyalar
- `__init__.py` — `create_app()`: Flask nesnesi (ad `app`, kök proje kökü, `frontend/` → `/static`), 17 blueprint'in
  kaydı (url_prefix yok), yetki kapısı (`before_request`) ve 404/500 işleyicileri. Importları fonksiyon içindedir: bu dosya işçiler dahil her
  `backend.*` importunda çalışır, işçiler Flask'ı ve `cekirdek.durum`'u yüklememeli.
- `cekirdek/` — sabitler (`config.py`), paylaşılan global durum (`durum.py`) ve istek yetkisi (`yetki.py`).
- `utils/` — saf yardımcılar (`ortak.py`, `bbox.py`, `gpu.py`, `pencere.py`, `cikarim.py`, `drise.py`).
- `servisler/` — iş mantığı: `ayarlar.py`, `etiketleme.py`, `tunel.py` ve `veri/`, `kalite/`, `model/`,
  `aktif_ogrenme/`, `ekip/`, `egitim/`, `video/`.
- `depolama/` — disk yolu hesabı ve okuma/yazma (`calisma`, `goruntuler`, `etiketler`, `siniflar`, `veri_klasoru`, `kare_secim`, `deney`, `atlas`).
- `isciler/` — sunucunun ayrı süreç olarak başlattığı işler (`egitim`, `video_etiket`, `takip_onizleme`, `video_araclari`, `kare_secim`, `al_deney`).
- `api/` — HTTP katmanı: 17 blueprint (`sayfalar`, `etiketleme`, `egitim`, `egitim_pipeline` ...; tablo api/README.md'de).
Her dolu alt klasörün kendi README'si var.

## Buraya ne girer, ne girmez?
Girer: sunucunun Python kodu, katmanına göre (HTTP → `api/`, iş mantığı → `servisler/`, disk → `depolama/`,
saf yardımcı → `utils/`, ayrı süreç → `isciler/`). Girmez: arayüz (`frontend/`), ağırlıklar (`weights/`),
belgeler (`docs/`), testler (`testler/`), bakım betikleri (`scripts/`).

## Bağımlılıklar
`run.py`, `api/` ve testler alt paketleri `from backend.<katman>... import <modül> as <kısaltma>` ile kullanır (`O`, `D`, `E`,
`K`, `P`, `TN`, `TP`, `MK`, `EGECMISI`, `VA`, `VET` kısaltmaları korundu). Import yönü: `api` → `servisler` →
`depolama` → `utils`; `cekirdek` her yerden; `servisler` `isciler`'deki sabit/fonksiyonları kullanabilir. Adım 4'te
taşınan yardımcılar adıyla import edilir (`from backend.depolama.siniflar import read_classes`); route gövdeleri
değişmedi.

## Dikkat
- Paket adresleri proje köküne göredir: uygulama ve testler proje kökü `sys.path`'teyken çalışır. Ayrı süreçler
  `-m` ile başlatılır (işçiler `cwd` = proje kökü; web eğitim işçisi `PYTHONPATH` = proje kökü).
- `isciler/` `cekirdek/durum.py`'yi ve `api/`'yi asla import etmemeli.
- URL'ler değişmemeli: blueprint'lere `url_prefix` verilmez; endpoint adları `<blueprint>.<fonksiyon>`'dur ve
  etiketçiye açık olanlar `cekirdek/yetki.py`'deki `ETIKETCI_UCLARI`'nda yazılıdır.

## İleride yapılabilecekler
- Mevcut modüllerin (davranis, egitim_gecmisi, model_kutuphane, işçiler) kendi okuma/yazmaları `depolama/`'ya
  ayrılabilir (bu refactor'da bilerek ayrılmadı).


## C4 deney kaydı

`create_app()` deney blueprint'ini de kaydeder. Yeni işçi ve servisin bağımsız importu Flask yüklemez.
Ayrıntı: [aktif öğrenme](servisler/aktif_ogrenme/README.md).
