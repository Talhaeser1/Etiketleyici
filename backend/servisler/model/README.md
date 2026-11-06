# model

## Video seçim entegrasyonu

`sahi_engine.on_kucult` INTER_AREA ile seçim ve kayıt koordinatlarını aynı tutar. Mevcut `normal_tahmin`
ve `sahi_tahmin` yeniden kullanılır; `sahi_tahmin(..., batch=None)` eski varsayılanı korur, seçim işçisi
OOM'da batch'i küçültür. SAHI Otomatik eğitim kaydına dayanır; eksik bilgide kapanır.
Altı yöntem/kaynak: [video README](../video/README.md). Model/ölçüm sayfasına video tarama eklenmedi.

## Bu klasör ne için?
Model dosyaları ve tahmin yöntemleriyle ilgili iş mantığı: kendi eğitilmiş modellerin kütüphanesi, SAHI (parçalı)
tahmin ve model/veri analizi. Servis katmanındadır. Refactor Adım 3'te kökteki dört dosya buraya taşındı; Adım
4'te `app.py`'den `indirme.py`, `sahi_is.py` ve `listeler.py` geldi.

## İçindeki dosyalar
- `model_kutuphane.py` — kendi `best.pt` modellerinin kütüphanesi (v4.7): `ekle` (kopyalar, meta.json yazar),
  `listele`, `sil`, `sonuclari_oku` (results.csv), `argumanlari_oku` (args.yaml), `sinif_adlari` (ayrı süreçte okur).
  imgsz sırası: açıkça verilen > args.yaml > 640; çelişkide `meta.imgsz_uyari`.
- `aktif._olcum_kopyalarini_birlestir`: ölçüm turunun `egitim_dis` kopyası bir kütüphane modeliyle aynı dosya
  (`ortak.dosya_ozeti[:16]` = kimlik) ve aynı tahmin ayarlarıysa tur satırı listeden çıkar, kütüphane satırına
  `birlesen_turlar` + test mAP'i (`olcum: "test"`) eklenir; `_bul("tur", n)` bu satıra çözülür.
  Eklemek eğitim başlatmaz, etiketlere dokunmaz.
- `sahi_engine.py` — harici `sahi` paketi gerektirmeyen parçalı tahmin: `sahi_tahmin`, `sahi_vs_normal`, `_nms`;
  v5.15: `kutulari_birlestir` (NMS/NMM, IoU/IOS, sınıf bazlı), `secenekleri_dogrula`, `goruntu_oku`, `parca_baslangiclari`.
  NMM'de büyüyen kutu ilk eşleşmeden sonra yalnızca `NMM_BUYUME_ESIGI` (0,8) kadar örttüğü kutuları yutar;
  yoksa kalabalık zincirleme tek kutuya birleşir.
- `sahi_degerlendirme.py` — v5.15: `etiket_yolu_bul`, `etiket_oku`, `eslestir` (TP/FP/FN, boyut grupları), `ozetle`.
  Ultralytics ve cv2'yi fonksiyon içinde yükler.
- `sahi_analiz.py` — `sahi_onerisi`: görüntü boyutuna göre SAHI kullanım önerisi.
- `indirme.py` — `DESTEKLENEN_MODELLER`, `_model_var_mi` (weights/, kök, cwd, ultralytics klasörü),
  `_model_indir_calistir(model_id, log)` (arka planda `YOLO(model_id)`; indirme yeri değişmedi).
- `sahi_is.py` — `_sahi_calistir(..., log, ayar=None)` (arka plan işi, `st.SAHI_IS`), `_sahi_onizleme` (ilk görsel,
  base64 JPEG); v5.15: `onizleme_ciz` (katmanlı çizim), `csv_metni`, `onizleme_kaydi` (önizleme kutuları
  `<çalışma>/sahi_onizleme/*.jsonl`'de; `st.SAHI_IS["kutular"]` yalnızca dosya yolu + satır ofsetleri tutar).
- `listeler.py` — `model_listesi`: başarılı turların `best.pt` dosyaları (yeniden eskiye).
- `aktif.py` — tek aktif model kaydı (Paket 1): `secenekler` (üç kaynağı tek listede toplar: hazır ağırlıklar,
  turlar, kütüphane; yalnızca diskte var olanlar), `oku` (kaydı doğrular, silinmişse uyarı), `sec` (yazar ve
  hazır ağırlıkta `ayarlar.model`'i de günceller), `agirlik`, `egitim_agirligi`. Kayıt: `<çalışma>/aktif_model.json`.
  v5.12: `egitim_agirligi` tur ve kütüphane seçimlerini (`EGITILMIS_KAYNAKLAR`) koşulsuz kabul eder — seçilen
  best.pt eğitimde, etiket önerisinde ve videoda aynıdır. Sınıf listesi tutmazsa model yine kullanılır,
  `sinif_uyari` doldurulur (sessizce başka ağırlığa düşmek kullanıcının seçimini görünmez biçimde eziyordu).
  `acik_secim()`: yalnızca kayıt dosyasını okur (model listesi çıkarmaz). Açık seçim varken bir EĞİTİM turu bitince
  `tur._aktif_modeli_ilerlet` seçimi o tura geçirir (ölçüm turu geçirmez). `sec("hazir", …)` `ayarlar.model`'i
  yalnızca değer farklıysa yazar.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: model dosyasını okuyan, karşılaştıran, tahmin yöntemini uygulayan iş mantığı. Girmez: eğitim (`servisler/egitim/`),
ayrı süreçte çalışan tahmin işleri (`isciler/`), model ağırlıklarının kendisi (`weights/`).

## Bağımlılıklar
Eski dört dosya proje modülü import etmez (standart kütüphane, numpy; sahi_engine'de fonksiyon içi ultralytics/cv2).
Yeni dördü → `cekirdek`, `utils.ortak`, `depolama/calisma`, `servisler/ayarlar`, `aktif_ogrenme/test_seti`;
onları `api/` (modeller, sahi, video, takip, video_etiket, egitim) ve `servisler/egitim/tur.py` kullanır.
Kullananlar:
`api/` (`model_kutuphane as MK`, fonksiyon içinde `sahi_engine.sahi_vs_normal` ve `sahi_analiz.sahi_onerisi`),
`testler/test_v47.py`, `testler/test_v57_arka_plan.py`.

## Dikkat
- `aktif.py` → `servisler/ayarlar` ve `listeler` import eder; `servisler/egitim/tur.py` de `aktif.py`'yi import eder.
  Döngü oluşmaması için `aktif.py` eğitim katmanından hiçbir şey import etmemeli.
- Aktif model ile `ayarlar.model` aynı şey değildir: `ayarlar.model` aktif öğrenme turunun *başlangıç ağırlığıdır* ve
  yalnızca hazır ağırlık seçilince güncellenir (köprü). Tur/kütüphane modeli seçmek onu değiştirmez; onlar
  `egitim_agirligi()` üzerinden geçer.
- `oku()` hiç seçim yapılmamışken son turu **varsayılan** döndürür (`varsayilan: True`). Bir ağırlığı korumak ya da
  silmeyi engellemek gereken yerlerde (`/api/egitim/<id>/agirlik/sil`) bu bayrağa bakılmalı: yalnızca açıkça
  seçilmiş model korunur, yoksa "karıştıran ağırlığı sil" hiç çalışmaz.
- SAHI işi sunucuda arka plan iş parçacığında çalışır (`sahi_is._sahi_calistir`); `sahi_engine` sunucu belleğindeki
  durumu bilmez, yalnızca kendisine verilen yolları kullanır.
- `_sahi_calistir` ve `_model_indir_calistir` günlüğü `log` parametresiyle alır (route `app.logger` verir); servis
  `app` nesnesini import etmez.
- Testler `sahi_engine`'i `sys.modules["backend.servisler.model.sahi_engine"]` ile sahtesiyle değiştirir.

## İleride yapılabilecekler
- `model_kutuphane.py` kendi klasör okuma/yazmasını yapar; ileride `depolama/`'ya ayrılabilir.
- Kullanılmayan `model_analiz.py` 2026-11-06 ölü kod temizliğinde silindi.

## A1 — 2026-11-06

Model kütüphanesi tam_kare alanını saklar. sinif_adlari 128 kayıtlık, dosya boyutu/mtime anahtarlı önbellek kullanır. Aktif seçeneklerin sinif_uyumu alanında eslesen, eslesmeyen, biliniyor, uyumlu, uyari bulunur. Hazır model metası yoksa tam kare/640 kabul edilir. SAHI normal kolu ortak çıkarımı ve model metasını kullanır; SAHI dilim birleştirmesi ayrıdır.
Kare Çıkarma SAHI demosu `sahi_degerlendirme.kutu_durumlari` ile her tahmini etikete IoU ≥ 0,5 ve sınıf eşitliğiyle eşler; aynı etiket yalnız bir tahmine verilir.

Aktif model seçeneklerinin `sinif_uyumu.eksik` alanı modelin tanımadığı proje sınıflarını listeler; kısmi uyum uyarısında kullanılır.
