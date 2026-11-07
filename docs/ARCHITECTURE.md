## G2/G3 — Neden paneli ve ısı haritası (2026-11-06)

- **G2 — "Bu kareyi neden önerdim?" paneli:** `api/aktif_ogrenme.py` (`GET /api/oneri_neden/<path:name>`, `k` 1-6,
  varsayılan 6, yönetici) → `servisler/aktif_ogrenme/neden.py` → `servisler/aktif_ogrenme/{oncelik,kuyruk}.py`,
  `depolama/etiketler.py`. `neden_paneli` yalnız `st.DURUM["tahmin"]` ve `st.DURUM["kuyruk_secim"]` okur;
  `<tahmin>/ozet.json` ile `vektorler.npz` (`lru_cache`, mtime anahtarlı) üzerinden bileşen paylarını (toplam 1) ve
  kosinüs benzerliğiyle en fazla 6 etiketli kareyi üretir. Sunucuda model çalışmaz, dosya yazılmaz. Ön yüz:
  `frontend/sayfalar/neden-panel.js` ve `frontend/tasarim.css`; `index.html` yalnız `#nedenAc` düğmesini ve `<script defer>` satırını taşır.
- **G3 — D-RISE benzeri ısı haritası:** `api/etiketleme.py` (`GET /api/acikla_isi/<path:name>`) →
  `servisler/kalite/aciklama.py:isi_haritasi_hesapla` → `utils/drise.py` + `utils/cikarim.py`
  (`toplu_tahmin`, `_modeli_hazirla`; geriye uyumlu) + `servisler/model/aktif.py`. `utils/drise.py` proje içi modül
  import etmez; maske üretimi, örtme, IoU, benzerlik ve birikim saf numpy'dir, model `tahminci` fonksiyonuyla dışarıdan
  verilir. Tek eşzamanlı harita `_ISI_KILIT` ve `IsiMesgul` ile sınırlanır (409); model `_isi_modeli` ile mtime
  anahtarlı önbellekte tutulur. Diske yazılmaz. Ön yüz: `frontend/sayfalar/isi-haritasi.js` ve `frontend/tasarim.css`; `index.html`
  `#isiHesapla` düğmesini ve script yüklemesini taşır.
- Katman kuralı korunur: api → servisler → depolama → utils. İşçiler değişmedi. İki uç da yönetici ucudur,
  `ETIKETCI_UCLARI`'nda yer almaz.

## B — Kare Çıkarma demo katmanı (2026-11-06)
`backend/api/kare_demo.py` (blueprint `kare_demo`, url_prefix yok, yalnız GET, yönetici) →
`backend/servisler/video/kare_demo.py`. Servis seçim işçisinin fonksiyonlarını yeniden kullanır
(`kare_ayikla.olc/keskinlik/dhash/sec/pencerelere_bol`, `kare_secim.celiski_puanlari`,
`sahi_engine.normal_tahmin/sahi_tahmin`, `YoloVektorHook`); demo kopyası yoktur. Örnekler `st.CFG["images"]`
içinden eşit aralıkla en fazla 36 görüntüdür; ölçümler, YOLO vektörleri ve SAHI sonuçları `functools.lru_cache`
ile bellekte tutulur (anahtar: klasör + ad/boyut/mtime, model alanları, parça boyutu). Model çıkarımı tek kilitle
sıralanır; eğitim/GPU işi sürerken model çalıştırılmaz. Diske yazılmaz. Eşit pencere yöntemi işçide
`kare_secim.esit_pencere_sirasi` ile çalışır (pencereler `kare_ayikla.pencerelere_bol`).
Ön yüz: `frontend/sayfalar/kare-cikarma.{js,css}`; `index.html` yalnız sekme düğmesi, `#panel-kare` kabı
(`#kcUst`, taşınan `#kareSecimPanel` + içindeki `#kcTezgah`, `#kcKaynaklar`) ve yükleme satırlarını taşır.

## A1 — Ortak çıkarım sınırı (2026-11-06)
`backend/utils/cikarim.py` proje/Flask/durum modülü import etmez. YOLO ancak ağırlık yolu verildiğinde fonksiyon içinde yüklenir. `cikarim_ayari(meta, ayar)` tam_kare, imgsz, on_genislik, parca, conf, iou üretir; `tahmin_et` özgün piksel koordinatlarını döndürür. `sinif_eslemesi` yalnız ad eşler. İlk çıkarım öncesi cihaz taşıması ortak yapılır; CPU/GPU üzerinde farklı füzyon sırasından doğan sayısal farklar önlenir. Eski parçalama ve parça birleştirme kodu buraya taşınmış, ortak.py adları geriye uyumlu importla korunmuştur.
Pipeline servis katmanında `model_kutuphane.ekle` çağırır. Web servisinin verdiği kütüphane kökü çalışma klasörüdür; bağımsız pipeline çağrısında çıktı/modeller kullanılır. Pipeline tam_kare=True, aktif öğrenme tur kaydı parçalı eğitimde False taşır. İşçilerde sunucu durumu veya Flask importu eklenmez. Kare seçiminde kayıt çözünürlüğü çıkarımdan sonra uygulanır. SAHI işi kütüphane/yan meta.json bilgisini normal kola aktarır.

## v5.15 — Tek klasör düzeni

- `backend/servisler/veri/duzen.py` (yalnızca standart kütüphane): `proje_koku`, `veri_klasoru_coz`, `proje_calisma`,
  `egitim_cikti_varsayilani`, `plan` (dokunmaz), `uygula` (taşır + `yollari_duzelt` + geri alma). Kilit, iş kontrolü ve
  yeniden yükleme API katmanında (`api/veri_seti.py`, `st.KILIT` altında).
- Çalışma klasörü türetme: yeni düzende `<kök>/<kök>_calisma`, değilse eski kural (`<etiketler>_calisma` kardeş).
- `egitim_gecmisi`: `kayitlari_kopyala` (`web_egitim` işçisi eğitim bitince çağırır), `_kayit` çıktı klasöründe
  kayıt yoksa `<iş>/kayit/`'a düşer; `egitim_tasimalari.json` {kayıt: yeni best.pt} taşınan eğitimi bağlar.

## Refactor Adım 6 — HTTP katmanı

- `backend/api/`: sayfalar, etiketleme, davranis, ekip, siniflar, aktif_ogrenme, egitim, egitim_pipeline, modeller, video,
  video_etiket, takip, arac, sahi, veri_seti (tablo: `backend/api/README.md`). `create_app()` hepsini url_prefix'siz kaydeder.
- Giriş: `run.py` (`app = create_app()`, `main()`); `app.py` → `from run import app, main`.
- `gpu_mesgul` bağlaması ve `WEB_ISLER` `api/egitim_pipeline.py`'de (WebIsler URL kaydı bu blueprint'e). Diğer blueprint'ler
  bunları oradan alır; `servisler` api'yi import etmez (izleyiciye `mesgul` parametresiyle verilir).
- Plan sırasından tek sapma: WebIsler taşıması sonda değil `takip`'ten sonra yapıldı, çünkü sonraki blueprint'ler
  `gpu_mesgul`'a ihtiyaç duyuyordu ve blueprint'ler `app`'i import edemez.

## Refactor Adım 5 — Uygulama fabrikası

- `backend.create_app()` uygulamayı kurar; importları fonksiyon içindedir (paket `__init__`'i işçilerde de çalışır,
  işçiler Flask'ı ve `cekirdek.durum`'u yüklememeli; denetlendi).
- `cekirdek/yetki.py` yalnızca flask ve `cekirdek.durum` import eder; `servisler.ekip.etiketci.yerel_mi` / `YONETICI`
  `create_app` içindeki `before_request` sarmalayıcısıyla parametre olarak verilir.

## Refactor Adım 4 — Katmanlar dolduruldu

- `depolama/`: `calisma`, `goruntuler`, `etiketler`, `siniflar`, `veri_klasoru` (yol hesabı ve okuma/yazma; servis çağırmaz).
- `servisler/`: `ayarlar.py` (plandaki `cekirdek/ayarlar.py` yerine, kullanıcı kararı), `etiketleme.py`,
  `aktif_ogrenme/{kuyruk,test_seti,model_etiket,analiz,emek}`, `egitim/tur`, `video/{video_is,etiketle_is,takip_is,arac_is}`,
  `model/{indirme,sahi_is,listeler}`, `veri/{veri_seti,ice_aktar}`, `kalite/aciklama`, `ekip/panel`.
- `utils/`: `bbox`, `gpu`, `pencere` (proje modülü import etmez; `gpu_mesgul` durumu ve `WEB_ISLER.active`'i parametre alır).
- Döngüsüz olsun diye (kullanıcı kararı): `COKME_KODLARI` → `cekirdek/config.py`, `basarili_turlar` → `test_seti.py`,
  `model_etiket_kokleri` + `oneri_kutulari` → `kuyruk.py`, `_veri_modu_bul` → `depolama/veri_klasoru.py`.
- Modüller yardımcıları adıyla import eder; modül düzeyinde döngü yok, yasak import yok (denetlendi). Tek fonksiyon içi
  döngü refactor öncesinden kalan `egitim_pipeline` ↔ `web_egitim`.
- `WEB_ISLER` `app.py`'de kaldığı için sıfır argümanlı `gpu_mesgul()` bağlaması da orada; izleyiciye `mesgul` parametresiyle,
  arka plan işlerine `app.logger` `log` parametresiyle verilir (servisler `app`'i import etmez).

## Refactor Adım 3 — Modül yerleşimi

- `backend/utils/` (`ortak`, `logger`), `backend/servisler/{veri,kalite,model,aktif_ogrenme,ekip,egitim,video}/` ve `servisler/tunel.py`, `backend/isciler/` (`egitim`, `video_etiket`, `takip_onizleme`, `video_araclari`). Her klasörün README'si dosyaları ve bağımlılıkları listeler.
- `app.py` modül kısaltmalarını korur (`from backend.servisler.ekip import etiketci as E` ...); gövdesi değişmedi.
- `AGIRLIK_KLASORU` `backend/cekirdek/config.py`'de; `ortak.yerel_model(model, klasor)` klasörü parametre olarak alır (utils proje modülü import etmez).
- İşçiler `cekirdek.durum` ve `api` import etmez (denetlendi); `servisler` → `isciler` sabit/fonksiyon kullanımı plan kuralına uygun.
- `core/` klasöründe yalnızca `__init__.py` kalmıştı; 2026-11-06 ölü kod temizliğinde silindi.

## Refactor Adım 2 — backend/ iskeleti ve çekirdek

- `backend/` paketi ve alt paketleri oluşturuldu (`api`, `servisler/*`, `isciler`, `depolama`, `utils`; şimdilik boş).
- `backend/cekirdek/config.py`: `BASE` (= proje kökü) ve 11 sabit, `app.py`'den aynen. `app.py` bunları adıyla import eder.
- `backend/cekirdek/durum.py`: sunucunun 30 paylaşılan durum nesnesi (`CFG`, `DURUM`, `KILIT`, iş sözlükleri, önbellekler). `app.py` her yerde `st.X` kullanır (`from backend.cekirdek import durum as st`); `global DURUM` kaldırıldı (fonksiyon nesneyi yeniden bağlamıyordu).
- `WebIsler(app, globals())` yerine `_WebIslerBaglami()`: `CFG`, `KILIT` gibi adları çağrı anında önce `st`'de, sonra `app.py`'de çözer. Açık nesneye geçiş Adım 6'da (Tuzak 3).

## Refactor Adım 1 — Klasör düzeni

- Arayüz `frontend/` (URL yolu `/static`), model ağırlıkları `weights/` (Git'e alınmaz), belgeler `docs/` (`raporlar/`, `notlar/`), bakım betikleri `scripts/`, testler `testler/`. Python modülleri şimdilik kökte; plan Adım 2'den itibaren `backend/` altına taşınacak.
- `ortak.AGIRLIK_KLASORU` ve `ortak.yerel_model()`: düz model adını `weights/` altında çözen tek yer. Kullananlar: `app.py` (aktif öğrenme işi, SAHI, model listesi, `_model_var_mi`, `/api/durum`) ve `egitim_pipeline.py`. `ortak.py` taşınınca bu yol `backend/cekirdek/config.py`'ye geçmeli.

## v5.12.1 — Tema ve düzen ayrımı

- İki bağımsız eksen: `data-gorunum` (tema: token + yüzey kuralları) ve `data-menu` (düzen: üst/sol). İkisi de `static/tema.js` içinde, `<head>`'de eşzamanlı uygulanır. Sol menü kuralları `:root[data-menu="sol"]` altında, tema adına bakmaz; renkleri token'lardan alır.
- `temalar.css` bölümleri: token'lar → ortak düzeltmeler → menü konumu → tema seçici → dört tema. Ortak düzen düzeltmeleri (başlık boşluğu, `.kart-satir` hizası, `.olculer` 4'lü ızgara, taşma düzeltmeleri) `tasarim.css`'te; temadan bağımsız.
- `static/tema-onizleme/{studio,klasik,uzay,kontrol}.jpg`: kart önizlemeleri; uygulamanın gerçek etiketleme ekranından üretilir (TESTING.md).

## v5.12 — Tema katmanı

- `static/tema.js` (yeni, `<head>` içinde eşzamanlı): `<html data-gorunum>` ve uyumlu `data-mod` (koyu/acik) değerini ilk boyamadan önce ayarlar, yanlış tema yanıp sönmez. API: `window.TEMA.{aktif, uygula, mod, VARSAYILAN}`, olay `tema-degisti`. Önceden her sayfada kopyalanmış satır içi `etiketleyici_mod` betiğinin yerini alır.
- `static/temalar.css` (yeni, tasarim.css / glass-v58.css / egitim-sonuclari.css'ten sonra): dört temanın token'ları + temaya özgü az sayıda kural + tema seçici bileşeni. Bileşenler token'ları kullandığı için ayrı bileşen CSS'i kopyalanmadı.
- `tasarim.js` `MOD_UYGULA` geriye uyumlu kaldı, artık `window.TEMA`'ya devreder.
- Sunucunun enjekte ettiği `data-theme` (eski `--theme` bayrağı) dokunulmadan bırakıldı; yeni sistem ayrı `data-gorunum` özniteliğini kullanır, böylece app.py değişmedi.
- `static/themes/*.css` (v5.6 öncesi) hâlâ yüklenmiyor.

## v5.11

app.egitim_baslangici seçili model/sınıf sırasına uygun son tamamlanmış ağırlığı ortak geçmişten seçer; eski son_basarili kayıtlarıyla uyumludur. tur_baslat bu ağırlıkla tur_epoch kullanır ve kaynak bilgisini iş/tur kaydına yazar. /api/mevcut_model_oneri yalnız yöneticiye açık olup GPU meşguliyetini kontrol eder ve mevcut dis_model iş akışını epochs=0 ile çalıştırır. Bu akış model kopyasını kullanır, kaynak ağırlığını değiştirmez. Tahmin etiketleri mevcut inceleme/onay akışında kalır.

## v5.10 — Ortak eğitim okuma katmanı

egitim_gecmisi.py aktif tur sonuçlarını, web_isler/pipeline_* kayıtlarını ve kullanıcının egitim_kaynaklari.json ile bağladığı klasörleri normalleştirir. /api/durum, /api/egitimler ve /api/egri.csv aynı okuyucuyu kullanır; liste üç saniye önbelleklenir. /api/egitim/<id> detay, epoch.csv ve izinli PNG raporlarına erişim sağlar. Yönetici yetkisi korunur; model ağırlıkları çalıştırılmaz. static/egitim-sonuclari.js gerçek CSV satırlarından SVG eğrileri çizer. Aktif öğrenmenin DURUM turlar verisi değiştirilmez. Pipeline final sonucu hem iş klasöründe hem model yanında saklanır.



## Architecture Diagram

Generated with Graphviz: [architecture.dot](architecture.dot) -> [architecture.png](architecture.png) / [architecture.svg](architecture.svg).
Note: the XAI module is drawn dashed because no XAI code exists in the repo yet.

- v5.7: UI = static/index.html (logic) + static/ortak.css (base) + static/tasarim.css / tasarim.js (design system, view only). Long jobs (training, video preview, video tools, SAHI, model download) never run inside a request: subprocess or background thread + status endpoint.


- v5.8: `web_egitim.py` Flask route'larını kaydeder; `veri_hazirla.py` ve `egitim_pipeline.py` ayrı işçi sürecinde çalışır. İş konfigurasyonu, ilerleme, sonuç ve günlük seçili veri setinin `calisma/web_isler/` altında saklanır. `static/*-inline.js` önceki video araçlarının markup/olaylarını iframe kullanmadan Shadow DOM içinde izole eder.

- v5.15: SAHI = `servisler/model/sahi_engine.py` (parçalama, toplu tahmin, NMS/NMM birleştirme) +
  `sahi_degerlendirme.py` (etiket bulma/okuma, TP/FP/FN eşleştirme; proje modülü import etmez) +
  `sahi_is.py` (arka plan işi, rapor/CSV, önizleme çizimi). Görüntü bazlı kutular `st.SAHI_IS["kutular"]`'da
  durur ve `/api/sahi/durum` yanıtına konmaz; `/api/sahi/onizleme` tek görüntüyü çizer.
# Video kare seçimi eklentisi

Yeni dört API ucu, mevcut `st.VE` süreç yuvasını kullanır. İş dosyası model/video/proje/ayarları sabitler;
işçi Flask veya sunucu durumu import etmez. Saf numpy seçimi, isteğe bağlı model adaptörleri ve disk cache'i
ayrı modüllerdedir. `video_etiket.kare_kaydedici` iki akış tarafından paylaşılır; kopya kayıt uygulaması yoktur.
`video_etiket_kayit_al` yeni işlerde test/mevcut kareleri aktarımda yeniden kontrol eder. Eğitim/test seçimi
ve kalibrasyon koduna değişiklik yapılmaz. Ayrıntı: [video README](../backend/servisler/video/README.md).



## C4 — Deney ve seçim sınırları (2026-11-06)

`api/deney.py` → `servisler/aktif_ogrenme/deney.py` → `depolama/deney.py` → `utils/ortak.py`.
`isciler/al_deney.py` sunucudan bağımsız orkestratördür; `python -m backend.isciler.egitim --is ...` alt süreciyle
mevcut eğitim, kalibrasyon ve test ölçümünü kullanır. Ortak çıkarım `utils/cikarim.py` üzerinden sürer.
İşçi Flask, api veya cekirdek.durum yüklemez. Sunucudaki süreç sahipleri st.DENEY içindedir; arka plan GPU kontrolüne de görünür.
Yeni blueprint url_prefix içermez ve ETIKETCI_UCLARI listesine eklenmez.

Uçlar: POST /api/deney/baslat, GET /api/deney/durum (?id=...), GET /api/deney/<jid>/sonuc,
POST /api/deney/<jid>/iptal. Başlatma gövdesi: {"veri":"klasör", "on_ayar":"duman", "ayar":{}}.
API çıktıyı çalışma/deneyler/al_100_100/<jid> içine koyar; CLI --cikti açıkça belirler.

Ortak `toplu_secim.sec` kuyruk/video/deneyi aynı seçicilere bağlar. `vektorler.npz`: adlar, float32 L2 vektorler,
katman, model_sha256. `kuyruk_secim`: yontem, ayar, ad başına tur/metin/deger; geri dönüşte neden_yok.
Deney sonuc.json: durum, ayar, test, tampon, tekrarlar (seed/tohum/test), satirlar (kol/tekrar/secilen/metrik/süre),
ozet (ortalama/std ve rastgeleye göre eşli fark), kaynak/kod/model özetleri. Tek tekrarda std null, yorum ayırt edilemedi.

## D1 — Özgün seçimlerin veri akışı (2026-11-07)

`toplu_secim.sec` DKS, ÖTS, OSS için `ozgun_secim.py` içindeki saf puanlayıcıları çağırır. `al_deney.py` başlangıç modelinden tohum karelerinin kâhin etiketlerine göre vekil hata puanını ve havuzun iki ölçekli tahminlerini üretir. Aynı başlangıç ağırlığı her kolun devam eğitiminde kullanılır. ÖTS süre/boyut bilgisi deney sonucuna yazılır; kaynak etiketler yalnız deney kopyasına alınır.
## DINOv2 deney kolu

`al_deney.py`, deney kopyasındaki karelerden dört karelik parçalarla DINOv2 vektörleri çıkarır. `toplu_secim.sec`, `tipik_dino` için mevcut TypiClust yolunu kullanır. Eksik `transformers` yalnız bu kolu atlatır.

## D3 — Etki tahmini

`GET /api/oneri_etki/<path:name>` turdaki `is.json` ayarını ve checkpoint'leri denetler. Hazır sonuç yoksa 202 ve iş durumu döndürür; GPU boşsa `python -m backend.isciler.etki` sürecini başlatır. İşçi sunucu durumu/API/Flask içe aktarmaz. `servisler/aktif_ogrenme/etki.py` son Detect 1×1 Conv gradyanını ve TracInCP iç çarpımını hesaplar. Kutu ve sınıf dalları ayrı normalize edilir. Tur altındaki gradyan önbelleği etiket mtime/boyutu ve checkpoint içeriğiyle geçersizleşir. Etiket/görüntü dosyalarına yazılmaz.
Checkpoint dosyası `epochN.pt` sıfır tabanlıdır; `checkpoint_lr.json` anahtarı `N+1` kullanılır. Yeniden deneme varsa yalnız son `egitimN/weights` dizini işlenir.

## D6 — Deney turları ve tekil havuz

`deney.is_kur` ön ayarı ve tur kapasitesini doğrular. İşçi kaynak kopyasından sonra yalnız eğitim havuzuna mevcut `kare_ayikla.dhash/hamming` yordamlarıyla tekil filtre uygular; test ve tampon ayrımı korunur. Her tekrar ortak tohum eğitimiyle başlar; sonraki seçimlerde her kolun kendi son ağırlığı, tahmini ve kalan havuzu kullanılır. `sonuc.json` her turu ve eşli tekrarları yeniden örnekleyen bootstrap özetini taşır.

