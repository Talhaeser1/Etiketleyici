# kalite

## Bu klasör ne için?
Etiket ve veri kalitesiyle ilgili iş mantığı. Servis katmanındadır. Refactor Adım 3'te kökteki `etiket_kalite.py`
ve `istatistik.py` buraya taşındı; plan Adım 4'te `app.py`'den `aciklama.py` (`/api/acikla`, `/api/kirpinti`
hesapları) ve `saglik.py` (`/api/dataset/saglik` hesabı) de gelecek.

## İçindeki dosyalar
- `etiket_kalite.py` — `kutu_kalite_kontrol(boxes, img_w, img_h)`: kutuları denetleyip uyarı listesi döndürür.
  **Hiçbir yerden import edilmiyor.**
- `istatistik.py` — `etiket_istatistikleri`: etiketleme istatistikleri. **Hiçbir yerden import edilmiyor.**
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: etiketlerin ve veri setinin kalitesini ölçen, uyarı ve istatistik üreten iş mantığı. Girmez: aktif öğrenme
puanları (`servisler/aktif_ogrenme/`), model başarısı analizleri (`servisler/model/`), HTTP (`api/`).

## Bağımlılıklar
İkisi de yalnızca standart kütüphaneyi kullanır (typing, pathlib, os); proje modülü import etmez. Kullanan yok.

## Dikkat
- `docs/raporlar/ETIKETLEME_PLATFORM_RAPORU.md` bir `/api/etiket_istatistik` ucundan söz eder; bu uç bugünkü
  URL haritasında yok. Dosyalar o geliştirmeden kalmış olabilir (belirsiz).

## İleride yapılabilecekler
- İki dosya da kullanılmıyor; tutulup tutulmayacağına kullanıcı karar vermeli.
