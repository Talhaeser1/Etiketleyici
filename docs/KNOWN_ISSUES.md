## Refactor sonrası fark edildi (önceden var, düzeltilmedi)

- Veri kaynağı değiştirildikten hemen sonra konsolda `TypeError: Cannot read properties of undefined (reading 'labeled')`
  (`kategori()` ← `gorunumBilgi()`): `S.images` yeni veri setine geçtiği anda `S.order` bir an eski setin sıralarını
  tutuyor. İşlem başarıyla tamamlanır; refactor öncesi kodda da aynı (taban kodla tarayıcıda denendi).

## Refactor Adım 4'te fark edildi (önceden var, düzeltilmedi)

- ~~`isciler/video_etiket.py` `isle()` içinde tanımsız `job`~~ — düzeltildi (BUG_HISTORY).
- `backend/utils/logger.py` import edildiği anda geçerli klasörde `logs/etiketleyici.log` oluşturur. Modül hiçbir yerden
  import edilmediği için uygulamayı etkilemez; Adım 4 import taramasında bu yüzden kökte boş bir `logs/` oluştu ve silindi
  (tarama artık geçici klasörde çalışır).
- Servis katmanında Flask'a dokunan yardımcılar (eski davranış): `depolama.goruntuler.find_image` ve
  `video_is._video_id` `abort(404)`, `etiketleme.etiketci_kare_kontrol` `jsonify` yanıtı, `emek.davranis_kaydet`
  `flask.g` kullanır; yalnızca istek içinde çağrılmalı.

## Refactor Adım 3'te fark edildi (önceden var, düzeltilmedi)

- **Hiçbir yerden import edilmeyen modüller** (kullanılmayan kod olabilir; taşındı, silinmedi): `servisler/kalite/etiket_kalite.py`, `servisler/kalite/istatistik.py`, `servisler/aktif_ogrenme/aktif_ogrenme.py`, `servisler/aktif_ogrenme/hard_example.py`, `servisler/veri/dataset_islemleri.py`, `servisler/egitim/egitim_iyilestirme.py` (ve yalnızca onun kullandığı `servisler/model/model_analiz.py`), `utils/logger.py`. Eski raporlarda adı geçen bazı uçlar (ör. `/api/etiket_istatistik`) bugünkü URL haritasında yok.
- **pytest sırasında arada bir arka plan iş parçacığı uyarısı**: bir test `veri_seti_yukle()` ile izleyici iş parçacığını başlatıyor; sonraki testler `CFG`'yi varsayılana döndürünce iş parçacığı `<proje>/calisma/durum.json` yazmaya çalışıp `FileNotFoundError` basıyor (klasör yok). Zamanlamaya bağlı; test sonuçlarını etkilemiyor (165 passed).
- `egitim_pipeline` ↔ `web_egitim` karşılıklı import ediyor (ikisi de fonksiyon içinde, refactor öncesinden).

## Refactor Adım 2'de fark edildi (önceden var, düzeltilmedi)

- Veri seti seçilmeden `GET /api/davranis.csv` ve `GET /api/davranis_ozet` 500 döner: `CFG["davranis"]` yalnızca `veri_seti_yukle()` içinde kurulur, öncesinde `KeyError: 'davranis'`. Adım 1 kodunda da aynı (bütün parametresiz GET uçları iki adımda karşılaştırıldı). Refactor davranış değiştirmediği için dokunulmadı.

## v5.12 — Tema

- Tema tercihi tarayıcıya özeldir (localStorage); başka bilgisayarda ya da tarayıcıda varsayılan temayla açılır. Gizli pencerede yalnızca o oturum boyunca hatırlanır.
- ~~**`duman_testi.py` proje kökünden çalışmıyor**~~ — refactor Adım 1'de giderildi: dosya `testler/duman_testi.py`'ye taşındı; `KOK = Path(__file__).resolve().parent.parent` artık doğru klasörü (proje kökü) gösteriyor. Çalıştırma: `python testler\duman_testi.py`.
- **`duman_testi.py`, `veri_klasoru.json`'un üzerine yazar** (açık): sunucuyu `app.py --images <geçici klasör>` ile başlattığı için `main()` kayıtlı veri klasörünü geçici klasörle değiştirir. Test sonrası dosya elle geri konmalı; testin davranışı refactor'da bilerek değiştirilmedi.
- **Tema öncesinden kalan, temayla ilgisiz (tema katmanı kapatılınca da aynı ölçüldü):**
  - Mobilde (390 px) Etiketleme tuvali 0–2 px genişlikte: ızgara sabit `230px 1fr 300px`, telefona sığmıyor. Etiketleme düzenini değiştirmek ayrı bir istek gerektirir (CLAUDE.md); çözüm önerisi TODO.md'de.
  - ~~Bağımsız Kılavuz sayfası (`/kilavuz`) yatay taşıyordu~~ — v5.12.1'de düzeltildi (BUG_HISTORY).
  - Devre dışı düğmeler (ör. Model kütüphanesinde "Kullanılıyor") `opacity: .4` ile soluk; WCAG devre dışı kontrolleri kontrast şartından muaf tutar ama okunması zor.
- Menü "Solda" seçiliyken (v5.12.1, her temada): 1100 px'te içerik sütunu 208 px daralır; Etiketleme tuvali 64 px daralır (1440 px'te 910 → 846 px). Varsayılan "Üstte" bu bedeli ödemez.
- Sol menü yalnızca ana uygulamada (index.html) var; bağımsız sayfalar (`.ust-menu`) üst menüyü korur, renkleri temadan alır.
- Tema seçili kart vurgusu CSS `:has()` kullanır (Chrome/Edge 105+, Firefox 121+, Safari 15.4+). Eski tarayıcıda seçim çalışır, yalnızca kart kenar vurgusu görünmez.
- `testler/test_v58_web_egitim.py::test_pipeline_failure_is_reported_not_404` arka plan iş parçacığını 10 sn bekler; makine yüklüyken (ör. aynı anda geliştirme sunucusu + tarayıcı) bir kez zaman aşımına düştü, tekrar çalıştırmalarda geçti. Tema değişikliğiyle ilgisi yok (app.py aynı).

## v5.10 — Eski kayıt sınırları

Eski eğitimde results.csv/grafik_verisi.json saklanmadıysa epoch eğrisi üretilemez; son test metrikleri mevcutsa yine gösterilir. Geçmiş GPU telemetrisi kaydedilmemişse geri üretilemez. Dosya tarihi kullanılan kayıtlarda tarih tahmini olarak işaretlenir. Bir çıktı kökünde birden fazla model varsa ortak egitim_raporu.txt rastgele bir modele atanmaz. Kullanıcının Windows/GPU ortamında gerçek eğitim ayrıca denenmelidir.



- Browsers cannot play `mp4v` (MPEG-4 Part 2) videos produced by OpenCV; the preview player stays black for such files although the file is correct. Downloading the video works. Fix needs an H.264 writer (ffmpeg) — not done.
- SAHI and model-download job state lives in memory: restarting the server forgets a running job.
- Pages outside index.html (rapor, kılavuz, video tools) use the new colors and fonts but not the new layout yet.


- Web pipeline iş durumu sunucu belleğinde tutulur; sunucu yeniden başlarsa eski işin tarayıcıda canlı durumu geri yüklenmez. Çıktı/iş günlüğü çalışma klasöründe kalır.
- Gerçek GPU eğitimi ve 4K VRAM sınırları, kullanıcının kendi CUDA ortamında doğrulanmalıdır.
