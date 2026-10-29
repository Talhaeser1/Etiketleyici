# weights

## Bu klasör ne için?
Hazır YOLO model ağırlıklarının (`yolo11n.pt`, `yolo11m.pt` vb.) yeri. Eskiden proje kökünde duruyorlardı.
Kod değil, veri klasörüdür; büyük ikili dosyaları kaynak koddan ayrı tutar.

## İçindeki dosyalar
- `yolo11n.pt` — YOLO11 nano (yaklaşık 5,4 MB). Ayarlardaki varsayılan model.
- `yolo11m.pt` — YOLO11 medium (yaklaşık 38,8 MB).
- `README.md` — bu dosya. Klasörde Git'in izlediği tek dosya budur.

## Buraya ne girer, ne girmez?
Girer: adıyla seçilen hazır ağırlıklar (Ayarlar'daki model listesi, Model Yönetimi). Girmez: eğitim
turlarının çıktısı (`best.pt`, `last.pt`; veri setinin çalışma klasöründe `turlar/` altında kalır) ve
Modeller sayfasından eklenen kendi modellerin (çalışma klasöründeki `modeller/` kütüphanesine kopyalanır).

## Bağımlılıklar
Kod içermez. `backend/cekirdek/config.py` bu klasörü `AGIRLIK_KLASORU` olarak tanımlar;
`backend.utils.ortak.yerel_model(model, AGIRLIK_KLASORU)` düz bir model adı verildiğinde önce buraya bakar.
Kullananlar: `servisler/egitim/tur.py` (aktif öğrenme turu), `servisler/model/sahi_is.py` (SAHI),
`servisler/ayarlar.py` (model listesi), `servisler/model/indirme.py` ("model var mı"), `api/etiketleme.py` (`/api/durum`)
ve `servisler/egitim/egitim_pipeline.py` (web eğitim işçisi).

## Dikkat
- `.pt` dosyaları Git'e alınmaz (`.gitignore` içinde `*.pt`). Bilgisayar değiştirirken bu dosyaları elle kopyala.
- Arama sırası: önce `weights/<ad>`. Yoksa ad hiç değiştirilmeden Ultralytics'e verilir ve Ultralytics eski
  davranışıyla dosyayı çalışan sürecin geçerli klasöründe arar; orada da yoksa indirir.
- İndirilen dosya **çalışan sürecin geçerli klasörüne** düşer, otomatik olarak buraya **inmez**. Uygulama proje
  kökünden açılırsa (`python run.py` / `python app.py`) dosya proje köküne iner. Aktif öğrenme işçisi `cwd=proje kökü` ile,
  web eğitim işçisi sunucunun klasörüyle çalışır. Kökte biriken bir `.pt` dosyasını istersen buraya taşı.
- İndirme davranışı bu refactor'da bilerek değiştirilmedi (Model Yönetimi'ndeki "İndir" düğmesi de aynı).
- Klasör içeren yollar (`C:\...\best.pt`) ve kökteki `.pt` dosyaları eskisi gibi çalışır; model listesi ikisini de gösterir.

## İleride yapılabilecekler
- İndirmeleri doğrudan bu klasöre yönlendirmek (davranış değişikliği olduğu için yapılmadı).
- Kılavuz sayfasındaki "YOLO modelini indir" komutu dosyayı proje köküne koyar; çalışır, ama `weights/`'e yönlendirilebilir.
