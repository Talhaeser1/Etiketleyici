# video

## Bu klasör ne için?
Video iş mantığı (sunucu sürecinde ve komut satırında çalışanlar). Servis katmanındadır. Refactor Adım 3'te kökteki
`kare_ayikla.py` buraya taşındı; plan Adım 4'te `app.py`'den `video_is.py`, `etiketle_is.py`, `takip_is.py` ve
`arac_is.py` gelecek. Ayrı süreçte çalışan video işleri burada değil, `isciler/`'dedir.

## İçindeki dosyalar
- `kare_ayikla.py` — videodan ya da hazır kare klasöründen etiketleme için kare seçer: keskinlik (`keskinlik`,
  `tipik_keskinlik`), benzerlik (`dhash`, `hamming`) ve zaman pencereleriyle (`pencerelere_bol`, `adet_kadar_sec`);
  `videodan_yaz`, `klasorden_yaz`. Komut satırı aracıdır (`main`); sunucu import etmez.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: videoyla ilgili, sunucu sürecinde ya da komut satırında çalışan iş mantığı. Girmez: ayrı süreçte çalışan
video işçileri (`isciler/video_etiket.py`, `takip_onizleme.py`, `video_araclari.py`), HTTP (`api/video*.py`).

## Bağımlılıklar
Yalnızca standart kütüphane, numpy ve cv2; proje modülü import etmez. Hiçbir modül import etmiyor; Kılavuz
sayfası komutunu gösteriyor. `app.py` ve video işçileri yalnızca kare ad biçimini (`<video>_004530.jpg`) paylaşır.

## Dikkat
- Çalıştırma artık modül yoluyla (proje kökünden):
  `python -m backend.servisler.video.kare_ayikla --video "...\video.MP4" --cikti "...\yeni_kareler" --adet 1000`.
  Kılavuz sayfasındaki (`frontend/kilavuz.html`) kopyalanabilir komut buna göre güncellendi.
- Dosyanın kendi açıklamasındaki örnekler eski biçimi (`python kare_ayikla.py`) gösterir; içerik bilerek değiştirilmedi.
- Kare adı biçimi `video_etiket` işçisi ve `app.py` ile ortaktır; değiştirilirse ikisi de etkilenir.
