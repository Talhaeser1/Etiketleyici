# servisler

## Bu klasör ne için?
İş mantığı katmanı: etiketleme, aktif öğrenme, eğitim, model, video, veri ve ekip işleri. HTTP'yi bilmez (o
`api/`'nin işi) ve sunucuyla aynı süreçte çalışır. Refactor Adım 3'te kökteki modüller konularına göre alt
klasörlere taşındı; Adım 4'te `app.py`'deki yardımcı fonksiyonlar da buraya dağıtıldı.

## İçindeki dosyalar
- `tunel.py` — Cloudflare hızlı tüneli (`--tunel` ile): `bul` (cloudflared'ı PATH'te ve verilen klasörde arar),
  `baslat` (arka planda başlatır, adresi kendi `DURUM` sözlüğüne yazar). Betik değil, sunucu kullanır.
- `ayarlar.py` — ayarlar: `AYAR_TANIM`, `AYAR_ADI`, `AYAR_SINIR` (videoyu etiketle),
  `ayarlar_oku`, `ayar_dogrula`, `ayar_yaz_tek`, `durum_yaz` (`st.DURUM` → durum.json), `dinamik_varsayilan`,
  `model_secenekleri`. Plan `cekirdek/ayarlar.py` diyordu; çalışma klasörüne ve görüntü listesine eriştiği için
  burada (kullanıcı kararı).
- `etiketleme.py` — etiketleme ekranı: `onizleme` (640 px JPEG önizleme önbelleği), `etiketci_kare_kontrol`
  (etiketçi bu kareyi açabilir/kaydedebilir mi; hata yanıtı `jsonify` ile), `guven_ekle` (kutulara model güveni).
- `veri/` — YOLO veri hazırlama, veri setinin yüklenmesi, etiketlerin içe aktarılması.
- `kalite/` — açıklama (XAI) yardımcıları; etiket kalitesi ve istatistikleri (bu ikisi kullanılmıyor).
- `model/` — model kütüphanesi, SAHI tahmini ve işi, model indirme, tur modelleri listesi.
- `aktif_ogrenme/` — öncelik, kalibrasyon, davranış kaydı, öneri sırası, test seti, model etiketleri, analiz, emek.
- `ekip/` — etiketçi (arkadaş) modu: davet, yetki, kare ayırma, inceleme ve yönetici paneli verisi.
- `egitim/` — aktif öğrenme turları ve izleyici, tam kare eğitim pipeline'ı, eğitim geçmişi, web eğitim işleri.
- `video/` — kare ayıklama ve video işlerinin (test, videoyu etiketle, takip, araçlar) sunucu tarafı.
- `__init__.py` — paket işareti. Her alt klasörün kendi README'si var.

## Buraya ne girer, ne girmez?
Girer: sunucu sürecinde çalışan iş mantığı. Girmez: route'lar (`api/`), disk yolu ve okuma/yazma (`depolama/`),
saf yardımcılar (`utils/`), ayrı süreçte çalışan işler (`isciler/`), sabitler ve paylaşılan durum (`cekirdek/`).

## Bağımlılıklar
Kural: `servisler` → `depolama` → `utils`; `cekirdek` her yerden kullanılabilir; `isciler`'deki sabit/fonksiyonlar
import edilebilir. `tunel.py` yalnızca standart kütüphaneyi kullanır; `run.py` ve `ekip/panel.py` onu `tunel as TN` olarak kullanır.
Alt modüller birbirini adıyla import eder (`from backend.servisler.ayarlar import ayarlar_oku`). Modül düzeyinde
döngü yok (Adım 4'te denetlendi); yeni bir döngü çıkarsa fonksiyon içi importla geçiştirilmemeli.

## Dikkat
- `tunel.py`'nin `DURUM`'u tünelin kendi durumudur (adres, hata); `backend/cekirdek/durum.py` ile karıştırılmamalı.
- `run.py` tüneli `TN.baslat(BASE, port)` ile başlatır: cloudflared proje kökünde de aranır (eskisi gibi).
- Yardımcılar adıyla import edildiği için testler `monkeypatch.setattr(A, ...)` yerine `yama(ad, ...)` fixture'ını
  kullanır (`testler/conftest.py`): ad, onu import eden her modülde değiştirilir.

## İleride yapılabilecekler
- `etiketleme.py`, `video/video_is.py`, `aktif_ogrenme/emek.py` Flask'a (`jsonify`, `abort`, `g`) dokunur; route'lar
  taşınınca HTTP kısmı `api/`'ye alınabilir (davranış değişmesin diye bu refactor'da bırakıldı).


## C4 ayarları

`ayarlar.py`: secim tipik/kapsama/ppal seçenekleri, kapsama_derece=20, ppal_havuz=4, etki_tahmini=False.
Deney ve ortak seçiciler aktif_ogrenme altındadır; sunucusuz kullanılabilen modüller durum yüklemez.
