# aktif_ogrenme

`etki.py`: Detect başlığının son 1×1 Conv gradyanları, TracInCP iç çarpımı, dal normalizasyonu, Spearman sıra uyumu ve etiket/checkpoint anahtarı. Ağır hesap `isciler/etki.py` içindedir; sonuç olasılık değildir.

## Video kare seçimiyle paylaşım

Yeni [video seçimi](../video/README.md) `oncelik.hesapla`, `ham_olculer`, PQ ve `eslestir` yordamlarını çağırır;
kalibratör varsa yalnız kaydı okunur. Eksik öğretmen verisi uydurulmaz. `sinif_sayim(zorla=True)` aynı dosyada
değişen kutuları da yeniden sayar; Az sınıf güncel onaylı veriyi kullanır. Eğitim/test/tampon kodu değişmez.

## Bu klasör ne için?
Aktif öğrenme döngüsünün iş mantığı: hangi karenin önce etiketleneceği (öncelik), modelin güveninin kalibre
edilmesi ve kullanıcı davranışının kaydı. Servis katmanındadır. Refactor Adım 3'te kökteki beş dosya buraya
taşındı; Adım 4'te `app.py`'den `kuyruk.py`, `test_seti.py`, `model_etiket.py`, `analiz.py`, `emek.py` geldi.

## İçindeki dosyalar
- `oncelik.py` — öncelik puanı ve gösterimi: bileşenler (belirsizlik, titreme, kopya, sınıf dengesi, pseudo
  kalite ...), `hesapla`, `yildiz`, `nedenler`, `gosterim`, `seviye`, ağırlık okuma/yazma (`agirlik_oku/yaz`).
- `kalibrasyon.py` — güven kalibrasyonu (Faz 4): `Sicaklik`, `Platt`, `Izotonik`, `SinifKalibratoru`,
  `guvenilirlik`, `ece_mce`.
- `davranis.py` — kullanıcı davranışı kaydı (v3.7): `Gunluk` (davranis.jsonl'e satır yazar), `kayit_olustur`,
  `kutu_farki`, `sinif_ozeti`, `csv_metni`.
- `kuyruk.py` — öneri sırası: `rol` (test / tampon / havuz), `roller_guncelle`, `sinif_sayim`, `oncelik_agirlik`,
  `oncelik_baglam`, `tohum_listesi`, `kuyruk_kur`, `ham_olculer`, `gizli_adaylar`, `kuyruk_gosterim`,
  `model_etiket_kokleri`, `oneri_kutulari`.
- `test_seti.py` — dondurulmuş test seti: `test_seti_hesapla` / `_kur` / `_uygula` / `_kontrol`, `test_onayli`,
  `basarili_turlar`, `sayimlar`, `dogrulama_ayir` (kare adından sabit doğrulama ayrımı).
- `model_etiket.py` — modelin ön etiketleri: `model_etiketlenebilir`, `model_etiketi_yaz`, `kare_seviyeleri`,
  `seviye_sayimlari`, `m_etiketlerini_yenile`. `model_etiketi_yaz` tahminlerin aktif modele ait olduğunu kendisi
  kontrol ETMEZ: çağıran bir kez kontrol eder (`model_etiketlenebilir()` ya da `tahmin_aktif_modele_ait()`).
- `analiz.py` — Kılavuz analizi: `analiz_durumu`, `analiz_kontrol` (işçi bitince), `_analiz_hesapla` (önbellekli).
- `emek.py` — `davranis_kaydet` (kayıt yazılamasa da etiket kaydı başarılı), `emek_kayitlari`, `emek_ozeti`.
- `neden.py` — "Bu kareyi neden önerdim?" paneli (G2): `neden_paneli(ad, k=6)` ve `benzer_kareler`. Tahmin
  dizinindeki `ozet.json` (`ham_olculer`) ile `vektorler.npz` (SPPF-GAP, kosinüs) okunur; `oncelik.hesapla`
  katkıları toplam 1 olacak şekilde paylaştırılır; `kuyruk_secim.neden` varsa seçim yönteminin gerekçesi eklenir.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: kare seçimi, öncelik, kalibrasyon ve etiketleme emeği hesapları. Girmez: model eğitimi (`servisler/egitim/`),
etiket dosyası okuma/yazma yolu (`depolama/`), HTTP (`api/`).

## Bağımlılıklar
`oncelik.py`, `kalibrasyon.py`, `davranis.py` → `backend.utils.ortak`. Kullananlar: `api/` (`davranis as D`,
`oncelik as P`), `analiz.py` (K), `emek.py` ve `veri/veri_seti.py` (D), eğitim işçisi `egitim.py` (K, P),
`egitim_pipeline.py` (K, P) ve testler. Yeni beş dosya →
`depolama/`, `servisler/ayarlar`, `cekirdek`; `model_etiket` → `kuyruk`, `test_seti` → `kuyruk` + `model_etiket`.
Kullananları: `api/`, `servisler/egitim/tur.py`, `veri/veri_seti.py`, `etiketleme.py`, `kalite/aciklama.py`.
`neden.py` → `cekirdek.durum`, `depolama.etiketler`, `oncelik` ve `kuyruk`; kullananı `api/aktif_ogrenme.py`
(`oneri_neden` ucu).

## Dikkat
- `oncelik` ve `kalibrasyon` ayrı süreçteki eğitim işçisinde de çalışır: `backend.cekirdek.durum`'u import etmemeli.
- `test_takip_onizleme.py`, takip işçisinin bu iki modülü yüklemediğini tam modül adıyla denetler.
- Döngüsel import olmasın diye (kullanıcı kararı) `model_etiket_kokleri`, `oneri_kutulari` `kuyruk.py`'de,
  `basarili_turlar` `test_seti.py`'dedir (plan `model_etiket.py` / `egitim/tur.py` diyordu).
- `emek.davranis_kaydet` Flask `g`'den kimliği okur: yalnızca istek içinde çağrılır.

## İleride yapılabilecekler
- `davranis.py` ve `oncelik.py` (ağırlık dosyası) kendi okuma/yazmalarını yapar; ileride `depolama/`'ya ayrılabilir.
- Kullanılmayan `aktif_ogrenme.py` ve `hard_example.py` 2026-11-06 ölü kod temizliğinde silindi.


## A2 — Önerilerin hangi modelden geldiği
`model_etiket.tahmin_model_durumu()` kayıtlı öneri SHA-256'sını aktif ağırlıkla karşılaştırır; `{model, eski}` döndürür.
Kayıt yoksa eski `son_basarili.agirlik` okunur; kaynak doğrulanamıyorsa eski/bilinmeyen sayılır.
`model_etiketlenebilir` ve M etiketi yenileme aynı kontrolü kullanır. Eski öneriler otomatik olarak yeni modelin önerisi sayılmaz.

## C4 ekleri

`ozgun_secim.py`: DKS için hatalı tohum komşuları, ÖTS için kutu/IoU farkı, OSS için ardışık SPPF ve tespit sayısı geçişi. `toplu_secim.sec` bunları seçim API'si olarak sunar; DKS referans/hata puanı ve ÖTS çift tahmini çağıran taraftan ister. `tam` ön ayarı üç kolu da içerir.

`toplu_secim.py`: saf ortak seçici; tipik/kapsama/ppal ile deneyin aktif/rastgele kolları.
`deney.py`: ön ayarlar, test ayırma, iş dosyası, eşli sonuç özeti, grafik ve sunucu süreç sahibi.
`gece` ön ayarı tekil havuzu açar; eşli farkın %95 aralığı tekrarlar üzerinden bootstrap ile hesaplanır. Grafik tur başına sınav eğrisidir.
`etki.py` önbellek anahtarı checkpoint ve etiket içeriğini özetler; yalnız dosya zamanına dayanmaz.
`oncelik.py`: ortak ikili entropi, DCUS toplamı ve ağırlığı sıfır zorluk_entropi bileşeni.
`kuyruk.py`: eski seçim dallarını korur; yeni seçimde etiketli/test/tampon dışlanır, vektör eksikse neden_yok yazar.
Deney servisinin modül düzeyi importları Flask/durum yüklememeli; ayrı işçi de kullanır.

## G2 — "Bu kareyi neden önerdim?" paneli

`neden.py` salt okurdur: tahmin dizinindeki `ozet.json` (`ham_olculer`) ve `vektorler.npz` (SPPF-GAP, kosinüs)
dosyalarını okur; hiçbir dosya yazmaz, etiketlere dokunmaz. `oncelik.hesapla` katkılarını toplam 1 olacak şekilde
paylaştırır, veri olmayan bileşenleri ayrı listeler; `kuyruk_secim.neden` varsa seçim yönteminin gerekçesini ekler.
Vektör kaydı yoksa "Bu tur için vektör kaydı yok; bir sonraki tahmin turunda oluşur." döner. Benzerlik listesi modelin
karar gerekçesi değildir (metinler bunu söyler). Uç: `GET /api/oneri_neden/<path:name>?k=6`, yalnız yönetici
(`ETIKETCI_UCLARI`'nda yok). Test: `testler/test_g2_neden_panel.py`.
`tipik_dino`, mevcut TypiClust seçicisini DINOv2 kare vektörleriyle çalıştırır; yalnız `tam` ön ayarındadır.

