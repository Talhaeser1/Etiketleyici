# cekirdek

## Bu klasör ne için?
Uygulamanın her yerinden kullanılan temel parçalar: değişmeyen sabitler, web sunucusunun paylaşılan global
durumu ve istek yetkisi. Refactor Adım 2'de `app.py`'nin başındaki ve arasına dağılmış tanımlar içerikleri değiştirilmeden
buraya taşındı. Ayrı klasör olması, ileride taşınacak her modülün aynı durum nesnelerine tek bir yerden
ulaşmasını sağlar.

## İçindeki dosyalar
- `config.py` — `BASE` (proje kökü), `AGIRLIK_KLASORU` (`weights/`), `MODELLER`, `MIN_ETIKETLI`, `KUYRUK_SURUM`, `ONIZLEME_KALITE`,
  `ONIZLEME_KENAR`, `GIZLI_ALT_ORAN`, `BOYUT_ORNEK_KARE`, uzantı kümeleri (`VIDEO_UZANTI`, `RESIM_UZANTILAR`,
  `VERI_UZANTILAR`), `VERI_KLASORU_DOSYASI` ve `COKME_KODLARI` (alt süreç çökme kodlarının açıklaması; Adım 4'te
  `app.py`'den geldi).
- `durum.py` — paylaşılan durum: `CFG`, `KILIT`, `DURUM`, `ROL`, iş sözlükleri (`IS`, `ANALIZ`, `VIDEO`, `VE`,
  `ARAC`, `SAHI_IS`, `MODEL_INDIRME`), kilitler, `IZLEYICI_BASLATILDI`, `_XML_HATALI` ve
  önbellekler (`_ETK`, `_MEO`, `_EMEK`, `_SINIF`, `_GOSTERIM`, `_ANALIZ_ONB`, `_ONB`, `_TARAMA`, `_DETAY`,
  `_GIZLI`, `_EGITIM_ONB`, `_BOYUT`, `_EKIP`).
- `yetki.py` — `ETIKETCI_UCLARI` (etiketçinin açabileceği endpoint adları), `CEREZ`, `CEREZ_OMRU`, `ERISIM_YOK_SAYFASI`,
  `kimlik_coz(yerel_mi, yonetici)`, `yetki_kapisi(yerel_mi, yonetici)` (CSRF/Origin kontrolü + kimlik + etiketçi
  kısıtı), `etiketci_mi()`. Adım 5'te `app.py`'den geldi.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: her katmanın ihtiyaç duyduğu sabitler, paylaşılan durum ve istek yetkisi. Plandaki
`ayarlar.py` buraya gelmedi: çalışma klasörüne eriştiği için `servisler/ayarlar.py` oldu (kullanıcı kararı). Girmez: iş mantığı (`servisler/`), disk okuma/yazma (`depolama/`), HTTP (`api/`).

## Bağımlılıklar
`config.py` yalnızca `pathlib`, `durum.py` `threading` ve `config.BASE` kullanır; başka proje modülü import
edilmez (`yetki.py` yalnızca flask). `durum.py`'yi kullananlar: `run.py`, `api/`, `depolama/` (5 dosyanın 4'ü),
Adım 4'te taşınan servis modülleri ve 6 test. `config.py`'yi kullananlar: `run.py`, `api/`, `depolama/`, servisler ve
`egitim_pipeline.py` (`AGIRLIK_KLASORU`), `web_egitim.py` (`BASE`). İşçiler ikisini de kullanmaz.

## Dikkat
- `yetki.py` `servisler.ekip.etiketci`'yi import etmez (cekirdek yalnızca utils'i import eder): `yerel_mi` ve
  yönetici anahtarı (`E.YONETICI`) parametreyle gelir; bağlamayı `backend.create_app()` yapar. `ETIKETCI_UCLARI`
  blueprint endpoint adlarıdır (`etiketleme.get_labels`, `ekip.etiketci_ben`, `sayfalar.index`, `static` ...); yeni
  etiketçi ucu eklenirse buraya tam adıyla yazılmalı.
- Durum HER YERDE `from backend.cekirdek import durum as st` ile, `st.CFG`, `st.DURUM` şeklinde kullanılır.
  ASLA `from backend.cekirdek.durum import DURUM` yazma: testler ve kod `st.DURUM`'u değiştirebilir, doğrudan
  alınan ad eski nesnede kalır. Testlerde de yama `monkeypatch.setattr(st, "CFG", ...)` ile yapılır.
- Sabitler ise adıyla import edilir (`from backend.cekirdek.config import MIN_ETIKETLI`); her modül kendi
  kopyasını tutar, bu yüzden testler `A.MIN_ETIKETLI`'yi yamalar.
- `BASE = Path(__file__).resolve().parents[2]`: bu dosya taşınırsa düzeltilmeli. `CFG["calisma"]` varsayılanı
  ve `VERI_KLASORU_DOSYASI` proje kökünü göstermeye devam eder.
- İşçiler (ayrı süreçler) `durum.py`'yi görmez ve import etmemeli: sunucunun belleği orada değil. `config.py`'yi
  kullanabilirler (durum taşımaz).


## C4 süreç durumu

`durum.DENEY` çalışma kökü başına deney süreç sahibini tutar. HTTP ve otomatik eğitim izleyicisi aynı meşguliyet bilgisini görür.
İşçiler bu modülü yüklemez; iptal ve ilerleme yalnız iş klasörü dosyalarıyla aktarılır.
`yetki.py`: D3 etki ucu yöneticiye özeldir; etiketçi izin listesine eklenmez. Panel de yöneticiye özeldir.
