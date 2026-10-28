# backend

## Bu klasör ne için?
Sunucu tarafının (Flask + YOLO) katmanlı yeni evi. Refactor sırasında kökteki Python modülleri ve `app.py`'nin
içi adım adım buraya taşınacak. Şu an (Adım 2) yalnızca `cekirdek/` kod içeriyor; uygulama hâlâ kökteki
`app.py` üzerinden çalışıyor ve sabitleri ile ortak durumu `cekirdek/`'ten alıyor.

## İçindeki dosyalar
- `__init__.py` — paket işareti. İleride (Adım 5) `create_app()` buraya gelecek.
- `cekirdek/` — sabitler (`config.py`) ve paylaşılan global durum (`durum.py`). Kendi README'si var.
- `api/`, `servisler/` (alt klasörleriyle), `isciler/`, `depolama/`, `utils/` — şimdilik yalnızca boş
  `__init__.py` içeriyor; içleri sonraki adımlarda dolacak ve README'leri o adımlarda yazılacak.

## Buraya ne girer, ne girmez?
Girer: sunucunun Python kodu, katmanına göre (HTTP → `api/`, iş mantığı → `servisler/`, disk → `depolama/`,
saf yardımcı → `utils/`, ayrı süreçte çalışan işler → `isciler/`). Girmez: arayüz (`frontend/`), model
ağırlıkları (`weights/`), belgeler (`docs/`), testler (`testler/`), bakım betikleri (`scripts/`).

## Bağımlılıklar
Şu an `cekirdek/` dışında kod yok. Kullananlar: kökteki `app.py` ve app'i test eden 6 test dosyası
(`from backend.cekirdek import durum as st`). Kökteki diğer modüller `backend/`'i henüz import etmiyor.

## Dikkat
- Paket adresleri proje köküne göredir (`backend.cekirdek...`): uygulama ve testler proje kökü `sys.path`'teyken çalışır.
- Import yönü: `api` → `servisler` → `depolama` → `utils`; `cekirdek` her katmandan import edilebilir.
- `isciler/` ayrı süreçte çalışacak; `cekirdek/durum.py`'yi ve `api/`'yi asla import etmemeli.
- URL'ler değişmeyecek: blueprint'lere `url_prefix` verilmeyecek (Adım 6).

## İleride yapılabilecekler
- Adım 3–6: kökteki modüllerin, `app.py` yardımcılarının ve route'ların bu klasöre taşınması.
