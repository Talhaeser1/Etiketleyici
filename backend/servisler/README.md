# servisler

## Bu klasör ne için?
İş mantığı katmanı: etiketleme, aktif öğrenme, eğitim, model, video, veri ve ekip işleri. HTTP'yi bilmez (o
`api/`'nin işi) ve sunucuyla aynı süreçte çalışır. Refactor Adım 3'te kökteki modüller konularına göre alt
klasörlere taşındı; plan Adım 4'te `app.py`'deki yardımcı fonksiyonlar da buraya dağıtılacak.

## İçindeki dosyalar
- `tunel.py` — Cloudflare hızlı tüneli (`--tunel` ile): `bul` (cloudflared'ı PATH'te ve verilen klasörde arar),
  `baslat` (arka planda başlatır, adresi kendi `DURUM` sözlüğüne yazar). Betik değil, sunucu kullanır.
- `veri/` — YOLO veri hazırlama ve dataset yardımcıları.
- `kalite/` — etiket kalitesi ve istatistikleri (şu an kullanılmıyor).
- `model/` — model kütüphanesi, SAHI tahmini, model analizi.
- `aktif_ogrenme/` — öncelik, kalibrasyon, kullanıcı davranışı kaydı.
- `ekip/` — etiketçi (arkadaş) modu: davet, yetki, kare ayırma, inceleme.
- `egitim/` — tam kare eğitim pipeline'ı, eğitim geçmişi, web eğitim işleri.
- `video/` — kare ayıklama.
- `__init__.py` — paket işareti. Her alt klasörün kendi README'si var.

## Buraya ne girer, ne girmez?
Girer: sunucu sürecinde çalışan iş mantığı. Girmez: route'lar (`api/`), disk yolu ve okuma/yazma (`depolama/`),
saf yardımcılar (`utils/`), ayrı süreçte çalışan işler (`isciler/`), sabitler ve paylaşılan durum (`cekirdek/`).

## Bağımlılıklar
Kural: `servisler` → `depolama` → `utils`; `cekirdek` her yerden kullanılabilir; `isciler`'deki sabit/fonksiyonlar
import edilebilir. `tunel.py` yalnızca standart kütüphaneyi kullanır; `app.py` onu `tunel as TN` olarak kullanır.

## Dikkat
- `tunel.py`'nin `DURUM`'u tünelin kendi durumudur (adres, hata); `backend/cekirdek/durum.py` ile karıştırılmamalı.
- `app.py` tüneli `TN.baslat(BASE, port)` ile başlatır: cloudflared proje kökünde de aranır (eskisi gibi).

## İleride yapılabilecekler
- Adım 4: `app.py`'den `etiketleme.py` ve alt klasörlere yardımcıların taşınması.
