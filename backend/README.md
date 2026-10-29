# backend

## Bu klasör ne için?
Sunucu tarafının (Flask + YOLO) katmanlı evi. Refactor Adım 3'ten sonra kökteki bütün Python modülleri burada;
kökte yalnızca `app.py` kaldı. Adım 4'te `app.py`'nin route olmayan yardımcıları `servisler/`, `depolama/`,
`utils/` ve `cekirdek/config.py`'ye dağıtıldı. `app.py`'de route'lar, yetki kodu, `main()`, `WebIsler` bağlamı ve
`WEB_ISLER`'a bağlı `gpu_mesgul()` kaldı. Adım 5'te yetki `cekirdek/yetki.py`'ye, uygulama kurulumu `create_app()`'e
geçti; `app.py` `app = create_app()` ile başlar (route'lar Adım 6'da taşınacak).

## İçindeki dosyalar
- `__init__.py` — `create_app()` (Adım 5): Flask nesnesi (ad `app`, kök proje kökü, `frontend/` → `/static`), yetki
  kapısı (`before_request`) ve 404/500 işleyicileri. Importları fonksiyon içindedir: bu dosya işçiler dahil her
  `backend.*` importunda çalışır, işçiler Flask'ı ve `cekirdek.durum`'u yüklememeli.
- `cekirdek/` — sabitler (`config.py`) ve paylaşılan global durum (`durum.py`).
- `utils/` — saf yardımcılar (`ortak.py`, `bbox.py`, `gpu.py`, `pencere.py`, kullanılmayan `logger.py`).
- `servisler/` — iş mantığı: `ayarlar.py`, `etiketleme.py`, `tunel.py` ve `veri/`, `kalite/`, `model/`,
  `aktif_ogrenme/`, `ekip/`, `egitim/`, `video/`.
- `depolama/` — disk yolu hesabı ve okuma/yazma (`calisma`, `goruntuler`, `etiketler`, `siniflar`, `veri_klasoru`).
- `isciler/` — sunucunun ayrı süreç olarak başlattığı işler (`egitim`, `video_etiket`, `takip_onizleme`, `video_araclari`).
- `api/` — şimdilik yalnızca boş `__init__.py`; Adım 6 (blueprint'ler) dolduracak.
Her dolu alt klasörün kendi README'si var.

## Buraya ne girer, ne girmez?
Girer: sunucunun Python kodu, katmanına göre (HTTP → `api/`, iş mantığı → `servisler/`, disk → `depolama/`,
saf yardımcı → `utils/`, ayrı süreç → `isciler/`). Girmez: arayüz (`frontend/`), ağırlıklar (`weights/`),
belgeler (`docs/`), testler (`testler/`), bakım betikleri (`scripts/`).

## Bağımlılıklar
`app.py` ve testler alt paketleri `from backend.<katman>... import <modül> as <kısaltma>` ile kullanır (`O`, `D`, `E`,
`K`, `P`, `TN`, `TP`, `MK`, `EGECMISI`, `VA`, `VET` kısaltmaları korundu). Import yönü: `api` → `servisler` →
`depolama` → `utils`; `cekirdek` her yerden; `servisler` `isciler`'deki sabit/fonksiyonları kullanabilir. Adım 4'te
taşınan yardımcılar adıyla import edilir (`from backend.depolama.siniflar import read_classes`); route gövdeleri
değişmedi.

## Dikkat
- Paket adresleri proje köküne göredir: uygulama ve testler proje kökü `sys.path`'teyken çalışır. Ayrı süreçler
  `-m` ile başlatılır (işçiler `cwd` = proje kökü; web eğitim işçisi `PYTHONPATH` = proje kökü).
- `isciler/` `cekirdek/durum.py`'yi ve `api/`'yi asla import etmemeli.
- URL'ler değişmeyecek: blueprint'lere `url_prefix` verilmeyecek (Adım 6).

## İleride yapılabilecekler
- Adım 6: route'ların (`api/`) blueprint'lere taşınması.
