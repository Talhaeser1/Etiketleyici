# ANALİZ RAPORU — Etiketleyici_v5_1

> Amaç: Projeyi profesyonel bir AI Computer Vision platformuna dönüştürmek öncesi mevcut durumu analiz etmek. Hiçbir kod değiştirilmemiştir.

## 1. Klasör Yapısı

```
etiketleyici_v5_1/
├── app.py                  (3602 satır) — Flask sunucu, tüm API, UI servisi
├── egitim.py               (824 satır)  — eğitim işçisi (subprocess)
├── egitim_pipeline.py      (401 satır)  — yeni pipeline (untracked)
├── veri_hazirla.py         (466 satır)  — YOLO dataset hazırlama (untracked)
├── ortak.py                (612 satır)  — ortak hesaplar
├── etiketci.py             — etiketçi modu
├── kalibrasyon.py          — güven kalibrasyonu
├── oncelik.py              — öncelik puanı
├── davranis.py             — davranış kaydı
├── model_kutuphane.py      — dış model yönetimi
├── video_etiket.py         — videoyu etiketle
├── video_araclari.py       — video araçları
├── takip_onizleme.py       — takip önizleme
├── tunel.py                — Cloudflare tünel
├── kare_ayikla.py, sinif_sirasi_duzelt.py, duman_testi.py
├── static/                 — index.html (2681), ortak.css/js, sayfalar
├── testler/                — 7 test dosyası, 107 test
├── __pycache__/, .pytest_cache/
└── yolo11n.pt              — temel model
```

Çalışma zamanında oluşturulan: `<images>_calisma/` (ayarlar, turlar, parçalar, durum.json, oncelik.json).

## 2. Backend Mimarisi

- **Sunucu:** Flask (app.py), tek süreç, threading.RLock (KILIT).
- **Eğitim:** Ayrı subprocess (egitim.py), GPU kilitleri (gpu_mesgul).
- **Durum:** JSON tabanlı (durum.json), in-memory DURUM dict.
- **Ayarl:** ayarlar.json + AYAR_TANIM (60+ ayar).
- **Veri:** images/ + labels/ (aynı klasör varsayılan), classes.txt.
- **Modülerlik:** ortak.py torch/ultralytics içermez (hızlı açılış). video_araclari/model_kutuphane torch içermez.

## 3. Frontend Yapısı

- Tek sayfa `static/index.html` (2681 satır), tab tabanlı: Etiket, Model, Ayarlar.
- Ortak menü: Video araçları, Modeller, Videoda göster.
- Koyu/açık tema, panel toggle (sol/sağ).
- Model sekmesinde: veri bölümü, dış model ekle, etiketçi yönetimi, eğitim pipeline (v5.1), turlar tablosu.
- Etiket sekmesi: canvas, kutu çizme, liste, filtreler.

## 4. API Endpoint'leri

Toplam 80 route. Ana gruplar:
- Görüntü/etiket: `/api/info`, `/api/image/<name>`, `/api/labels/<name>`
- Eğitim: `/api/egit`, `/api/iptal`, `/api/durum`, `/api/oto_devam`, `/api/test_seti`
- Model: `/api/modeller`, `/api/dis_model_ekle`, `/api/turlar`
- Video: `/api/video_etiket/*`, `/api/takip/*`, `/api/video_araclari/*`
- Veri: `/api/veri_hazirla`, `/api/yolo_dataset_olustur`, `/api/onerilen_oran`, `/api/proje_yapisi`
- Pipeline: `/api/egitim_pipeline/*`
- Etiketçi: `/api/etiketci/*`

## 5. YOLO Eğitim Pipeline

- `tur_baslat()` (app.py) → egitim.py subprocess.
- Veri: etiketli kareler → doğrulama/eğitim/test ayrımı (O.kume_payi deterministik).
- Model: sıcak başlangıç (aynı model+sınıf+parça) else COCO.
- Parça tabanlı eğitim (640 tile) + Ultralytics.
- Sonuç: mAP50, mAP50-95, P, R, kalibrasyon, tur raporu.
- Dış model ekleme (v4.5): best.pt ölçülür, kalibre edilir.
- Yeni: egitim_pipeline.py (ayrı, tam kare eğitim, veri hazırlama dahil).

## 6. Video Sistemi

- `video_etiket.py`: videoyu tarar, ByteTrack, boşluk doldurma, geri/ileri bakış, H.264 çıktı.
- `video_araclari.py`: bölme, kareye ayırma.
- Güvenlik: veri setine yazma kilitleri (v4.6.2).

## 7. Takip Sistemi

- `takip_onizleme.py`: etiketli kareleri videoda göster, etiketsiz karelerde kutu taşıma (optik akış/Kalman/bbox).
- Kamera hareket telafisi (v4.6.1).
- Kesin kural: labels/veri setine hiçbir şey yazılmaz (testle doğrulanmış).

## 8. Etiketleme Sistemi

- Sol menü: MODEL ÖNERDİ / ETİKETSİZ / ONAYLANDI.
- Aktif öğrenme: model etiketsiz karelere ön etiket, kararsızlık sıralaması.
- Güven kalibrasyonu (sıcaklık/Platt/izotonik).
- Öncelik modülü (oncelik.py) modüler bileşenler.
- Pseudo label kalitesi, 3 seviye, otomatik kabul.
- Davranış kaydı (davranis.py).
- Etiketçi modu (roller, kare ayırma, tutarlılık).

## 9. Test Sistemi

- `testler/`: 7 dosya, pytest.
- 107 test geçiyor.
- `test_araclar_etiket_ve_yolo_koduna_bagli_degil`: ultralytics/torch import edilmemesi kontrolü.

---

## DOKUNULMAMASI GEREKEN DOSYALAR (yüksek risk)

1. `etiketci.py` — roller, kare ayırma, tutarlılık; değişiklik veri kaybına yol açabilir.
2. `takip_onizleme.py` — "hiçbir şey yazılmaz" kuralı testle korunuyor.
3. `video_etiket.py` — veri seti yazma kilitleri.
4. `ortak.py` — mAP, parçalama; eğitim sonuçlarını etkiler.
5. `kalibrasyon.py` — güven kalibrasyonu.
6. `oncelik.py` — öncelik bileşenleri.
7. `davranis.py` — davranış kaydı formatı.
8. `model_kutuphane.py` — dış model okuma (testler bağımlı).
9. `video_araclari.py` — testler bağımlı.

## RİSKLİ DEĞİŞİKLİKLER

- `app.py` monolitik (3602 satır): endpoint ekleme/düzenleme merge çatışması riski.
- `static/index.html` (2681 satır): UI değişikliği tüm sayfayı etkiler.
- `AYAR_TANIM` değişikliği: eski ayarlar.json ile uyumsuzluk.
- `DURUM` şeması değişikliği: mevcut projeler bozulabilir.
- Veri bölümü (dogrulama_ayir, test_seti_hesapla): değişiklik öğrenme eğrisini sıfırlar.
- `KILIT` (RLock) kullanımı: deadlock riski.

## MEVCUT ÇALIŞAN ÖZELLİKLERİ BOZACAK NOKTALAR

- `images/` ve `labels/` yapısını değiştirmek (etiketleme bozulur).
- `classes.txt` formatını değiştirmek.
- `durum.json` şemasını değiştirmek (mevcut projeler).
- `calisma/` klasör konumunu değiştirmek.
- `O.kume_payi` hash fonksiyonunu değiştirmek (veri sızıntısı).
- GPU kilit mantığını değiştirmek (çökme).
- Test seti seçimi mantığını değiştirmek (mAP geçersiz).

## PROFESYONELLEŞTİRME İÇİN ÖNERİLEN YAKLAŞIM

1. **Modülerleştirme:** app.py'yi blueprint'lere böl (etiket, model, video, veri, ayar).
2. **Veri yönetimi:** Yeni modül `veri_yonetimi.py` (proje yapısı, dataset oluşturma) — mevcut etiketleme dokunmadan.
3. **YOLO Dataset:** `veri_hazirla.py` mevcut; normal/depolama mod, resize, bölme zaten var.
4. **Model yönetimi:** kart tabanlı UI + indirme durumu (API mevcut).
5. **Eğitim:** ayarları proje içinde kaydet (egitim_ayarlari.json mevcut); sonuç dosyaları kopyalanıyor.
6. **Grafikler:** grafik_verisi.json'dan chart.js ile çizim.
7. **Eğitim geçmişi:** egitimler/ klasörü altında tur bazlı.
8. **Reproducibility:** seed + deterministic (egitim.py'de yapıldı).

## SONUÇ

Proje fonksiyonel ve test edilmiş. Profesyonelleştirme için modülerleştirme ve UI yeniden düzenleme gerekli, ancak mevcut çalışan özellikler korunmalı. Hiçbir kod değiştirilmemiştir. Rapor: `ANALIZ_RAPORU.md`.  
Created file successfully: ANALIZ_RAPORU.md