# egitim

## Bu klasör ne için?
Tam kare (web) eğitimin iş mantığı: veri setini hazırlayıp YOLO'yu eğiten pipeline, eğitim geçmişinin okunması ve
web eğitim işlerinin ayrı süreçte yönetimi. Servis katmanındadır. Refactor Adım 3'te kökteki dört dosya buraya
taşındı; Adım 4'te `app.py`'den `tur.py` (aktif öğrenme turu yönetimi) geldi.

## İçindeki dosyalar
- `tur.py` — aktif öğrenme turları: `egitim_baslangici` (uyumlu son ağırlık), `tur_baslat` (eğitim işçisini
  `-m backend.isciler.egitim` ile başlatır), `tur_sonucunu_isle`, `is_kontrol` (çökmede güvenli modla yeniden dener),
  `oto_tetik(mesgul)`, `izleyici(mesgul)` (2 sn'lik arka plan döngüsü), `egitim_kayitlari`, `veri_bolumu`,
  `sinif_say_liste`, `log_son_satirlar`.
- `egitim_pipeline.py` — `EgitimPipeline`: veri hazırlama → eğitim (`_egit`) → test metrikleri → rapor; `egitim_baslat`.
  Düz model adı önce `weights/` altında aranır (`ortak.yerel_model`).
- `web_egitim.py` — web dataset/eğitim işleri: `ayar_hazirla` (istek doğrulama), `WebIsler` (6 URL'yi kaydeder:
  `/api/yolo_dataset_olustur`, `/api/egitim_pipeline` ve ikisinin `/durum`, `/iptal`'i), `worker` (ayrı süreç girişi).
- `egitim_gecmisi.py` — ortak eğitim geçmişi: `egitimleri_listele`, `egitim_detay`, `ozet`, `kaynak_ekle`,
  `egitimleri_karsilastir`. Ağırlık dosyalarını çalıştırmaz.
- `egitim_iyilestirme.py` — `egitim_iyilestirme_raporu`. **Hiçbir yerden import edilmiyor.**
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: eğitimi hazırlayan, başlatan ve sonuçlarını okuyan iş mantığı. Girmez: aktif öğrenme eğitim işçisi
(`isciler/egitim.py`), HTTP route'ları (`api/`), veri seti dönüştürme (`servisler/veri/`).

## Bağımlılıklar
`egitim_pipeline` → `utils.ortak`, `aktif_ogrenme` (K, P), `veri.veri_hazirla`, `cekirdek.config`, `web_egitim.atomik_yaz`.
`web_egitim` → `cekirdek.config.BASE`, `veri.veri_hazirla`, `egitim_gecmisi`, `egitim_pipeline` (son üçü fonksiyon içinde).
`egitim_iyilestirme` → `model.model_analiz`. `tur` → `cekirdek`, `depolama/`, `servisler/ayarlar`, `servisler/aktif_ogrenme/` (kuyruk, test_seti,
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

## İleride yapılabilecekler
- Dosya okuma/yazmaları (geçmiş, sonuç JSON'ları) kendi içinde; ileride `depolama/`'ya ayrılabilir.
- `egitim_iyilestirme.py` kullanılmıyor; kullanıcı karar vermeli.
