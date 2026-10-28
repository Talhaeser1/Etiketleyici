# cekirdek

## Bu klasör ne için?
Uygulamanın her yerinden kullanılan iki temel parça: değişmeyen sabitler ve web sunucusunun paylaşılan global
durumu. Refactor Adım 2'de `app.py`'nin başındaki ve arasına dağılmış tanımlar içerikleri değiştirilmeden
buraya taşındı. Ayrı klasör olması, ileride taşınacak her modülün aynı durum nesnelerine tek bir yerden
ulaşmasını sağlar.

## İçindeki dosyalar
- `config.py` — `BASE` (proje kökü), `AGIRLIK_KLASORU` (`weights/`), `MODELLER`, `MIN_ETIKETLI`, `KUYRUK_SURUM`, `ONIZLEME_KALITE`,
  `ONIZLEME_KENAR`, `GIZLI_ALT_ORAN`, `BOYUT_ORNEK_KARE`, uzantı kümeleri (`VIDEO_UZANTI`, `RESIM_UZANTILAR`,
  `VERI_UZANTILAR`) ve `VERI_KLASORU_DOSYASI`.
- `durum.py` — paylaşılan durum: `CFG`, `KILIT`, `DURUM`, `ROL`, iş sözlükleri (`IS`, `ANALIZ`, `VIDEO`, `VE`,
  `TAKIP`, `ARAC`, `SAHI_IS`, `MODEL_INDIRME`), kilitler, `IZLEYICI_BASLATILDI`, `_XML_HATALI`, `_KIYAS` ve
  önbellekler (`_ETK`, `_MEO`, `_EMEK`, `_SINIF`, `_GOSTERIM`, `_ANALIZ_ONB`, `_ONB`, `_TARAMA`, `_DETAY`,
  `_GIZLI`, `_EGITIM_ONB`, `_BOYUT`, `_EKIP`).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: her katmanın ihtiyaç duyduğu sabitler, paylaşılan durum ve ileride `yetki.py` (Adım 5), `ayarlar.py`
(Adım 4). Girmez: iş mantığı (`servisler/`), disk okuma/yazma (`depolama/`), HTTP (`api/`).

## Bağımlılıklar
`config.py` yalnızca `pathlib`, `durum.py` `threading` ve `config.BASE` kullanır; başka proje modülü import
edilmez. `durum.py`'yi kullananlar: `app.py` ve app'i test eden 6 test. `config.py`'yi kullananlar: `app.py`,
`servisler/egitim/egitim_pipeline.py` (`AGIRLIK_KLASORU`), `servisler/egitim/web_egitim.py` (`BASE`).

## Dikkat
- Durum HER YERDE `from backend.cekirdek import durum as st` ile, `st.CFG`, `st.DURUM` şeklinde kullanılır.
  ASLA `from backend.cekirdek.durum import DURUM` yazma: testler ve kod `st.DURUM`'u değiştirebilir, doğrudan
  alınan ad eski nesnede kalır. Testlerde de yama `monkeypatch.setattr(st, "CFG", ...)` ile yapılır.
- Sabitler ise adıyla import edilir (`from backend.cekirdek.config import MIN_ETIKETLI`); `app.py` kendi
  kopyasını tutar, bu yüzden testler `A.MIN_ETIKETLI`'yi yamalar.
- `BASE = Path(__file__).resolve().parents[2]`: bu dosya taşınırsa düzeltilmeli. `CFG["calisma"]` varsayılanı
  ve `VERI_KLASORU_DOSYASI` proje kökünü göstermeye devam eder.
- İşçiler (ayrı süreçler) `durum.py`'yi görmez ve import etmemeli: sunucunun belleği orada değil. `config.py`'yi
  kullanabilirler (durum taşımaz).
