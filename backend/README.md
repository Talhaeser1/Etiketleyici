# backend

## Bu klasör ne için?
Sunucu tarafının (Flask + YOLO) katmanlı evi. Refactor Adım 3'ten sonra kökteki bütün Python modülleri burada;
kökte yalnızca `app.py` kaldı. `app.py` şimdilik route'ları, yetki kapısını, `main()`'i ve yardımcı fonksiyonları
tutuyor; bunlar Adım 4–6'da `servisler/`, `depolama/`, `cekirdek/` ve `api/`'ye dağıtılacak.

## İçindeki dosyalar
- `__init__.py` — paket işareti. İleride (Adım 5) `create_app()` buraya gelecek.
- `cekirdek/` — sabitler (`config.py`) ve paylaşılan global durum (`durum.py`).
- `utils/` — saf yardımcılar (`ortak.py`, kullanılmayan `logger.py`).
- `servisler/` — iş mantığı: `veri/`, `kalite/`, `model/`, `aktif_ogrenme/`, `ekip/`, `egitim/`, `video/`, `tunel.py`.
- `isciler/` — sunucunun ayrı süreç olarak başlattığı işler (`egitim`, `video_etiket`, `takip_onizleme`, `video_araclari`).
- `api/`, `depolama/` — şimdilik yalnızca boş `__init__.py`; Adım 4 (depolama) ve Adım 6 (api) dolduracak.
Her dolu alt klasörün kendi README'si var.

## Buraya ne girer, ne girmez?
Girer: sunucunun Python kodu, katmanına göre (HTTP → `api/`, iş mantığı → `servisler/`, disk → `depolama/`,
saf yardımcı → `utils/`, ayrı süreç → `isciler/`). Girmez: arayüz (`frontend/`), ağırlıklar (`weights/`),
belgeler (`docs/`), testler (`testler/`), bakım betikleri (`scripts/`).

## Bağımlılıklar
`app.py` ve testler alt paketleri `from backend.<katman>... import <modül> as <kısaltma>` ile kullanır (`O`, `D`, `E`,
`K`, `P`, `TN`, `TP`, `MK`, `EGECMISI`, `VA`, `VET` kısaltmaları korundu). Import yönü: `api` → `servisler` →
`depolama` → `utils`; `cekirdek` her yerden; `servisler` `isciler`'deki sabit/fonksiyonları kullanabilir.

## Dikkat
- Paket adresleri proje köküne göredir: uygulama ve testler proje kökü `sys.path`'teyken çalışır. Ayrı süreçler
  `-m` ile başlatılır (işçiler `cwd` = proje kökü; web eğitim işçisi `PYTHONPATH` = proje kökü).
- `isciler/` `cekirdek/durum.py`'yi ve `api/`'yi asla import etmemeli.
- URL'ler değişmeyecek: blueprint'lere `url_prefix` verilmeyecek (Adım 6).

## İleride yapılabilecekler
- Adım 4–6: `app.py` yardımcılarının, yetkinin ve route'ların bu klasöre taşınması.
