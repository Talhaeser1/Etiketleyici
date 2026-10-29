# video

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
- `takip_is.py` — takip önizleme: `takip_ayar_temizle`, `takip_model_etiketleri` (salt okunur), `takip_yol`,
  `takip_kontrol`, `_kiyas_satirlari` (bbox_hareketleri.json önbelleği), `_video_karesi`.
- `arac_is.py` — video araçları: `arac_kontrol`, `_yasak_yol_mu` (çıktı etiket/görüntü klasörüne yazılamaz).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: videoyla ilgili, sunucu sürecinde ya da komut satırında çalışan iş mantığı. Girmez: ayrı süreçte çalışan
video işçileri (`isciler/video_etiket.py`, `takip_onizleme.py`, `video_araclari.py`), HTTP (`api/video*.py`).

## Bağımlılıklar
`kare_ayikla.py`: yalnızca standart kütüphane, numpy ve cv2; hiçbir modül onu import etmiyor, Kılavuz sayfası
komutunu gösteriyor. `*_is.py` → `cekirdek` (durum, `COKME_KODLARI`), `depolama/calisma`, `servisler/ayarlar`,
`utils.ortak`; kullananlar `app.py` ve `egitim/tur.py` (izleyici: `video_kontrol`, `video_etiket_kontrol`). `app.py` ve video işçileri yalnızca kare ad biçimini (`<video>_004530.jpg`) paylaşır.

## Dikkat
- Çalıştırma artık modül yoluyla (proje kökünden):
  `python -m backend.servisler.video.kare_ayikla --video "...\video.MP4" --cikti "...\yeni_kareler" --adet 1000`.
  Kılavuz sayfasındaki (`frontend/kilavuz.html`) kopyalanabilir komut buna göre güncellendi.
- Dosyanın kendi açıklamasındaki örnekler eski biçimi (`python kare_ayikla.py`) gösterir; içerik bilerek değiştirilmedi.
- Kare adı biçimi `video_etiket` işçisi ve `app.py` ile ortaktır; değiştirilirse ikisi de etkilenir.
- `*_kontrol` fonksiyonları sunucu kilidi (`st.KILIT`) tutulurken izleyiciden ya da route'tan çağrılır; işçi
  süreçleri bu dosyaları değil `isciler/`'i çalıştırır. Önizleme işleri etiket yazmaz (CLAUDE.md kuralı).
