# docs

## Bu klasör ne için?
Projenin belgeleri: sürüm notları, özellik ve mimari açıklamaları, test kayıtları, eski raporlar ve notlar.
Kod içermez; uygulama bu klasörden hiçbir şey okumaz. `claude.md` her görevde buradaki ilgili dosyanın
güncellenmesini ister (hata → BUG_HISTORY, özellik → FEATURES vb.).

## İçindeki dosyalar
- `CHANGELOG.md` — davranış değişiklikleri, sürüm sürüm (en yenisi üstte).
- `FEATURES.md` — eklenen özellikler ve nasıl kullanıldıkları.
- `ARCHITECTURE.md` — mimari kararlar ve bileşenlerin ilişkisi.
- `BUG_HISTORY.md` — düzeltilen hatalar: belirti, neden, düzeltme.
- `KNOWN_ISSUES.md` — bilinen, henüz düzeltilmemiş sorunlar.
- `TESTING.md` — eklenen testler ve çalıştırılan doğrulamaların sonuçları.
- `TODO.md` — ileride yapılacak işler.
- `harita.md` — arayüz haritası: sayfa → bileşen → backend fonksiyonu/uç tablosu (`etiketleyici iş akışı.md` Paket 0 çıktısı).
- `architecture.dot`, `architecture.png`, `architecture.svg` — Graphviz mimari diyagramı (kaynak + çıktılar).
- `theme-comparison.html` — dört temayı yan yana gösteren karşılaştırma sayfası (çift tıklayıp açılır).
- `theme-previews/` — o sayfanın ekran görüntüleri ve ölçümleri (`olcumler.js`); eski turlar alt klasörlerde.
- `raporlar/` — kök klasörden taşınan eski geliştirme raporları (her biri `README.md`'de tek satırla).
- `notlar/` — kök klasörden taşınan çalışma notları.
- `gece-raporu/` — 2026-11-06 gece çalışmasının numaralı raporları (`00-SABAH-OKU.md` özet) ve `ekran/` görüntüleri.
- `literatur/` — aktif öğrenme / XAI makale notları (`00-liste.md`, makale başına dosya, `99-karar.md`, `arama/`).
- `makale-sitesi/` — AL Laboratuvarı Atlas'ının kaynağı ve üretim betiği (`build.py`; kendi `README.md`'si var).

## Buraya ne girer, ne girmez?
Girer: insanların okuduğu belgeler ve görseller. Girmez: kod, test (`testler/`), betik (`scripts/`), kullanıcı
verisi. Kökte `OKUBENI.md`, `CHANGELOG.md`, `claude.md`, `AGENTS.md` (ajanların giriş noktası) ve `PROGRESS.md` kalır;
bunlar `docs/` dışındadır. Kullanıcı tercihleri, kararlar ve açık işler kökteki `hafiza/` klasöründedir.

## Bağımlılıklar
Hiçbir şeyi import etmez, hiçbir kod tarafından kullanılmaz. `theme-comparison.html` yalnızca
`theme-previews/olcumler.js` dosyasını yükler.

## Dikkat
- Kökteki `CHANGELOG.md` ile `docs/CHANGELOG.md` ayrı dosyalardır. Güncel sürüm notları `docs/CHANGELOG.md`'de;
  kökteki daha eski kayıtlar içerir. Refactor notu kökteki dosyaya eklendi ("Katmanlı yapıya geçiş").
- `raporlar/` içindeki dosyalar geçmiş kayıtlardır; içlerindeki `static/` gibi eski yollar düzeltilmez.

## A1 — 2026-11-06

A1 model tahmin düzeltmesi ve ölçüm tablosu gece-raporu/02-model-tahmin-hatasi.md içinde; ilgili mimari, özellik, hata ve test kayıtları güncellendi.


## A2 raporu
`gece-raporu/03-aktif-model-her-yerde.md`: işlere göre model kaynağı tablosu, öneri kaydı/uyarısı, kütüphane ekleme, test sonuçları ve kararlar.

## C4 — 2026-11-06

[Seçim yöntemleri ve gerçek deney raporu](gece-raporu/07-secim-yontemleri-ve-deney.md): yapılanlar, dosyalar, test ve duman ölçümleri.

## G2/G3 — 2026-11-06

[Panel ve ısı haritası raporu](gece-raporu/08-neden-paneli-ve-isi-haritasi.md): uygulama, testler, gerçek ekran ölçümü ve G6 sınırı.
