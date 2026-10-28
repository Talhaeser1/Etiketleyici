# raporlar

## Bu klasör ne için?
Önceki geliştirme turlarında yazılmış raporlar. Hepsi eskiden proje kökündeydi; refactor Adım 1'de içerikleri
değiştirilmeden buraya taşındı. Geçmiş kayıt niteliğindedir, güncel durumu anlatmaz.

## İçindeki dosyalar
- `ANALIZ_RAPORU.md` — v5.1 öncesi mevcut durum analizi (kod değiştirilmeden yapılmış inceleme).
- `KAPSAMLI_ANALIZ_RAPORU.md` — v5.6 kapsamlı analiz (2026-10-27); test sayısı 107'den 114'e.
- `TEKNIK_RAPOR.md` — v5.2 arayüz yeniden düzenlemesi (yalnızca frontend ve kullanıcı deneyimi).
- `TEKNIK_TEMIZLIK_RAPORU.md` — ölü kod temizliği ve yardımcıların `ortak.py` / `dataset_islemleri.py`'ye toplanması.
- `DEGISIKLIK_RAPORU_V58.md` — v5.8 proje incelemesi ve değişiklikleri.
- `DEGISIKLIK_RAPORU_V510.md` — v5.10 eğitim sonuçları özelliği.
- `EGITIM_DASHBOARD_RAPORU.md` — eğitim listesi/detay/karşılaştırma uçları ve dashboard bölümü.
- `ETIKETLEME_PLATFORM_RAPORU.md` — `/api/etiket_istatistik` ve "Etiket İstatistikleri" bölümü.
- `ETIKETLEME_UX_RAPORU.md` — geri al/yinele, klavye kısayolları, kaydetme öncesi kalite kontrolü.
- `MODEL_IYILESTIRME_RAPORU.md` — `/api/model_analiz`, `/api/veri_kalite` ve `model_analiz.py`.
- `MODEL_IYILESTIRME_SISTEMI_RAPORU.md` — `/api/iyilestirme_onerisi`, `hard_example.py`, `egitim_iyilestirme.py`.
- `SAHI_RAPORU.md` — `/api/sahi_tahmin`, `/api/sahi_oneri`, `sahi_engine.py`, `sahi_analiz.py`.

## Buraya ne girer, ne girmez?
Girer: bir geliştirme turunun sonunda yazılan tek seferlik raporlar. Girmez: sürekli güncellenen belgeler
(`docs/CHANGELOG.md`, `docs/FEATURES.md` vb. bir üst klasörde) ve kısa çalışma notları (`docs/notlar/`).

## Bağımlılıklar
Hiçbir kod bu dosyaları okumaz.

## Dikkat
- Raporlardaki dosya yolları yazıldıkları andaki yapıya göredir (ör. `static/index.html`, kökteki `duman_testi.py`).
  Geçmiş kaydı oldukları için düzeltilmez; güncel yollar `frontend/`, `testler/duman_testi.py`.
