# egitim

## Bu klasör ne için?
Tam kare (web) eğitimin iş mantığı: veri setini hazırlayıp YOLO'yu eğiten pipeline, eğitim geçmişinin okunması ve
web eğitim işlerinin ayrı süreçte yönetimi. Servis katmanındadır. Refactor Adım 3'te kökteki dört dosya buraya
taşındı; Adım 4'te `app.py`'den `tur.py` (aktif öğrenme turu yönetimi) geldi.

## İçindeki dosyalar
- `tur.py` — aktif öğrenme turları: `egitim_baslangici` (önce seçili aktif model, seçim yoksa uyumlu son ağırlık), `tur_baslat` (eğitim işçisini
  `-m backend.isciler.egitim` ile başlatır), `tur_sonucunu_isle`, `is_kontrol` (çökmede güvenli modla yeniden dener),
  `oto_tetik(mesgul)`, `izleyici(mesgul)` (2 sn'lik arka plan döngüsü), `egitim_kayitlari`, `veri_bolumu`,
  `sinif_say_liste`, `log_son_satirlar`.
- `egitim_pipeline.py` — `EgitimPipeline`: veri hazırlama → eğitim (`_egit`) → test metrikleri → rapor; `egitim_baslat`.
  Düz model adı önce `weights/` altında aranır (`ortak.yerel_model`).
- `web_egitim.py` — web dataset/eğitim işleri: `ayar_hazirla` (istek doğrulama), `WebIsler` (6 URL'yi kaydeder:
  `/api/yolo_dataset_olustur`, `/api/egitim_pipeline` ve ikisinin `/durum`, `/iptal`'i), `worker` (ayrı süreç girişi).
- `egitim_gecmisi.py` — ortak eğitim geçmişi: `egitimleri_listele`, `egitim_detay`, `ozet`, `kaynak_ekle`,
  `egitimleri_karsilastir`, `agirlik_sil` (kaydın `best.pt`'sini siler; kayıt/grafik/rapor kalır, `korunan`
  eşleşirse PermissionError), `adlar`/`ad_yaz` (kullanıcının kayda verdiği ad; `<çalışma>/egitim_adlari.json`
  haritası, eğitim çıktılarına dokunulmaz, listedeki her kayda `ad` alanı olarak eklenir).
  Ağırlık dosyalarını çalıştırmaz.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: eğitimi hazırlayan, başlatan ve sonuçlarını okuyan iş mantığı. Girmez: aktif öğrenme eğitim işçisi
(`isciler/egitim.py`), HTTP route'ları (`api/`), veri seti dönüştürme (`servisler/veri/`).

## Bağımlılıklar
`egitim_pipeline` → `utils.ortak`, `veri.veri_hazirla`, `cekirdek.config`, `web_egitim.atomik_yaz`.
`web_egitim` → `cekirdek.config.BASE`, `veri.veri_hazirla`, `egitim_gecmisi`, `egitim_pipeline` (son üçü fonksiyon içinde).
`tur` → `cekirdek`, `depolama/`, `servisler/ayarlar`, `servisler/aktif_ogrenme/` (kuyruk, test_seti,
model_etiket, analiz), `veri.ice_aktar`, `video` (video_is, etiketle_is), `egitim_gecmisi`. Kullananlar: `api/`
(`egitim_gecmisi as EGECMISI`, `WebIsler`, `tur`), `veri/veri_seti.py` (izleyici), testler.

## Dikkat
- Web işçisi ayrı süreçtir: `python -m backend.servisler.egitim.web_egitim <tür> <iş klasörü>`, proje kökü
  `PYTHONPATH`'e eklenir. `cwd` bilerek verilmez: işçi sunucunun klasöründe çalışır, Ultralytics indirme yeri değişmez.
- İşçi `backend.cekirdek.durum`'u import etmez; ayarları iş klasöründeki `config.json`'dan okur.
- Eksik açık model yolu işçide, torch yüklenmeden önce reddedilir; bu kontrol `EgitimPipeline._egit`'e taşınmamalı
  (sahte YOLO'lu uçtan uca test bozulur).
- `WebIsler` uçlarını `api/egitim_pipeline.py`'deki blueprint'e kaydeder (Adım 6; açık bağlam `WebIslerBaglami`);
  bu uçlar yönetici uçlarıdır, `ETIKETCI_UCLARI`'nda yoktur.
- `egitim_pipeline` ↔ `web_egitim` karşılıklı import eder, ama ikisi de fonksiyon içindedir ve refactor öncesinden var.
- `izleyici` / `oto_tetik` ekran kartı kontrolünü `mesgul` parametresiyle alır (`api/egitim_pipeline.gpu_mesgul`):
  `WEB_ISLER` api katmanında kurulduğu için servis onu import etmez. İzleyici süreç başına bir kez başlar
  (`st.IZLEYICI_BASLATILDI`, `veri_seti_yukle(..., mesgul=...)` içinde).
- `durum.json` tur ağırlıklarını mutlak yolla saklar; çalışma klasörü taşınınca `egitim_gecmisi._tasinmis_yol` yolun
  tur klasöründen sonraki kuyruğunu bugünkü kökte arar. Ölçüm turu `is.json` (`dis_model`) **ya da** tur kaydındaki
  `dis` ile tanınır: `is.json` sonradan ezilebiliyor.
- Kayıttaki model yolu yoksa `_kutuphane_kopyalari` model kütüphanesinde `meta.kaynak`'ı TAM o yol olan kopyayı
  kullanır (`kutuphane_kopyasi: true`, `egri_yedek` = kütüphanenin mAP eğrisi). `agirlik_sil` bu kopyayı silmez.
- "Hep kayıt tutulsun": `web_egitim._kayitlari_sakla` eğitim bitince `kayitlari_kopyala` ile results.csv, grafik verisi,
  ayarlar, rapor ve YOLO grafiklerini `web_isler/pipeline_*/kayit/`'a kopyalar (best.pt değil). `_kayit` çıktı
  klasöründe results.csv yoksa oraya düşer. `kaynak_ekle` bağlanan klasör taşınmış bir pipeline kaydıysa
  `egitim_tasimalari.json`'a yazıp o kayda bağlar (ad + varsa içerik özeti eşleşmeli). Pipeline "Çıktı klasörü" boşsa
  `duzen.egitim_cikti_varsayilani` (yalnızca tek klasör düzeninde).

## İleride yapılabilecekler
- Dosya okuma/yazmaları (geçmiş, sonuç JSON'ları) kendi içinde; ileride `depolama/`'ya ayrılabilir.
- Kullanılmayan `egitim_iyilestirme.py` 2026-11-06 ölü kod temizliğinde silindi.

## A1 — 2026-11-06

Başarılı EgitimPipeline.calistir best.pt dosyasını model_kutuphane.ekle ile kaydeder; tam_kare=True, imgsz ve varsa genislik saklanır. WebIsler çalışma/modeller hedefini verir; bağımsız çağrı çıktı/modeller kullanır. Aktif öğrenme turunun parçalı eğitim kaydı tam_kare=False taşır. Kütüphane kaydı başarısızsa sonuç hata verir, eğitim ağırlığı korunur.


## A2 — Seçili başlangıç ve öneri kaynağı
`tur.egitim_baslangici` açık hazır model seçimini eski eğitim aramasından önce döndürür.
Başarılı turun tahmin modeli, `tahmin/model.json` ve `DURUM.tahmin.model` içine kimlik, ad ve SHA-256 ile kaydedilir.
Tur başlangıcındaki `aktif_secim` saklanır: iş sırasında yapılan yeni seçim, tur tamamlanınca ezilmez.
Ölçüm turları yeni iş türü değildir; mevcut `dis` akışı kullanılır.

## C4 eğitim tohumu

`tur.py` eğitim işine seed=42 geçirir; deney işçisi tekrar başına farklı seed verir.
Etki tahmini ayarı eğitim işçisinde isteğe bağlı checkpoint ve öğrenme hızı kaydını açar.
