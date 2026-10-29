# kalite

## Bu klasör ne için?
Etiket ve veri kalitesiyle ilgili iş mantığı. Servis katmanındadır. Refactor Adım 3'te kökteki `etiket_kalite.py`
ve `istatistik.py` buraya taşındı; Adım 4'te `app.py`'den `aciklama.py` geldi; Adım 6'da `/api/acikla`, `/api/kirpinti`
ve `/api/dataset/saglik` route'larının içindeki hesap buraya alındı (`aciklama.py`, `saglik.py`).

## İçindeki dosyalar
- `etiket_kalite.py` — `kutu_kalite_kontrol(boxes, img_w, img_h)`: kutuları denetleyip uyarı listesi döndürür.
  **Hiçbir yerden import edilmiyor.**
- `istatistik.py` — `etiket_istatistikleri`: etiketleme istatistikleri. **Hiçbir yerden import edilmiyor.**
- `aciklama.py` — açıklama (XAI) yardımcıları: `boyut_dizini` (onaylı kutuların sınıf başına boyutları, önbellekli),
  `_kare_kutulari` (karenin kutuları: kullanıcı etiketi varsa o, yoksa model önerisi), `aciklama_hesapla(ad, kutu, cls,
  norm)` (/api/acikla kanıtları), `kirpinti_jpeg(yol, x1, y1, x2, y2)` (/api/kirpinti JPEG), `ACIKLAMA_ORNEK`.
- `saglik.py` — `dataset_saglik(images_dir, labels_dir, classes)`: eksik/yetim/bozuk etiket, bozuk resim, data.yaml,
  sağlık puanı (salt okunur; /api/dataset/saglik).
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: etiketlerin ve veri setinin kalitesini ölçen, uyarı ve istatistik üreten iş mantığı. Girmez: aktif öğrenme
puanları (`servisler/aktif_ogrenme/`), model başarısı analizleri (`servisler/model/`), HTTP (`api/`).

## Bağımlılıklar
`etiket_kalite` ve `istatistik` yalnızca standart kütüphaneyi kullanır; kullanan yok. `aciklama` → `cekirdek`,
`depolama/` (etiketler, goruntuler, siniflar), `servisler/aktif_ogrenme/kuyruk`, `servisler/ayarlar`, `utils` (ortak, bbox); `saglik` →
`utils.ortak`. Kullananlar: `api/etiketleme.py`, `api/veri_seti.py`.

## Dikkat
- `docs/raporlar/ETIKETLEME_PLATFORM_RAPORU.md` bir `/api/etiket_istatistik` ucundan söz eder; bu uç bugünkü
  URL haritasında yok. Dosyalar o geliştirmeden kalmış olabilir (belirsiz).

## İleride yapılabilecekler
- İki dosya da kullanılmıyor; tutulup tutulmayacağına kullanıcı karar vermeli.
