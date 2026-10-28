# aktif_ogrenme

## Bu klasör ne için?
Aktif öğrenme döngüsünün iş mantığı: hangi karenin önce etiketleneceği (öncelik), modelin güveninin kalibre
edilmesi ve kullanıcı davranışının kaydı. Servis katmanındadır. Refactor Adım 3'te kökteki beş dosya buraya
taşındı; plan Adım 4'te `app.py`'den `kuyruk.py`, `test_seti.py`, `model_etiket.py`, `analiz.py`, `emek.py` gelecek.

## İçindeki dosyalar
- `oncelik.py` — öncelik puanı ve gösterimi: bileşenler (belirsizlik, titreme, kopya, sınıf dengesi, pseudo
  kalite ...), `hesapla`, `yildiz`, `nedenler`, `gosterim`, `seviye`, ağırlık okuma/yazma (`agirlik_oku/yaz`).
- `kalibrasyon.py` — güven kalibrasyonu (Faz 4): `Sicaklik`, `Platt`, `Izotonik`, `SinifKalibratoru`,
  `guvenilirlik`, `ece_mce`, `ozet_metin`.
- `davranis.py` — kullanıcı davranışı kaydı (v3.7): `Gunluk` (davranis.jsonl'e satır yazar), `kayit_olustur`,
  `kutu_farki`, `sinif_ozeti`, `csv_metni`.
- `aktif_ogrenme.py` — `oncelik_puani`, `oncelikli_sirala`. **Hiçbir yerden import edilmiyor.**
- `hard_example.py` — `hard_example_bul`, `zor_ornekleri_kaydet`. **Hiçbir yerden import edilmiyor.**
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: kare seçimi, öncelik, kalibrasyon ve etiketleme emeği hesapları. Girmez: model eğitimi (`servisler/egitim/`),
etiket dosyası okuma/yazma yolu (`depolama/`), HTTP (`api/`).

## Bağımlılıklar
`oncelik.py`, `kalibrasyon.py`, `davranis.py` → `backend.utils.ortak`. Kullananlar: `app.py` (`davranis as D`,
`kalibrasyon as K`, `oncelik as P`), eğitim işçisi `egitim.py` (K, P), `egitim_pipeline.py` (K, P) ve testler.

## Dikkat
- `oncelik` ve `kalibrasyon` ayrı süreçteki eğitim işçisinde de çalışır: `backend.cekirdek.durum`'u import etmemeli.
- `test_takip_onizleme.py`, takip işçisinin bu iki modülü yüklemediğini tam modül adıyla denetler.

## İleride yapılabilecekler
- `davranis.py` ve `oncelik.py` (ağırlık dosyası) kendi okuma/yazmalarını yapar; ileride `depolama/`'ya ayrılabilir.
- `aktif_ogrenme.py` ve `hard_example.py` kullanılmıyor; kullanıcı karar vermeli.
