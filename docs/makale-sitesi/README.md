# Aktif Öğrenme Atlası

`index.html` dosyasını çift tıklayarak açın. Sunucu, internet, CDN veya `fetch` gerekmez. arXiv bağlantıları isteğe bağlı dış kaynaklardır; siteyi kullanmak için açılmaları gerekmez.

## İçerik

- `index.html`: özet sayfası. Sırayla: sorun ve fikir, beş adımlık aktif öğrenme döngüsü, birer cümlelik benzetmeyle beş yöntem, bizim proje için önerilen yol, en altta aranabilir ve sıralanabilir makale tablosu (dar ekranda kartlar).
- `dersler.html`: beş dersin listesi, önerilen okuma sırasıyla.
- `dersler/ders-shift.html`, `ders-active-teacher.html`, `ders-ppal.html`, `ders-cald.html`, `ders-maxherding.html`: dersler.
- `pages/makale-01.html` … `pages/makale-14.html`: her makale için tek sayfa. Dersi olan makalede "Dersi aç" bağlantısı çıkar.
- `ozgun.html`: henüz denenmemiş özgün yöntemler.
- `css/site.css`: ortak tasarım dili (renk, yazı ve boşluk belirteçleri, açık/koyu tema, mobil düzen). `css/ders.css`: ders sayfaları.
- `js/site.js`: tema, makale tablosu, makale ve özgün yöntem sayfaları. `js/veri.js`: `window.MAKALELER` ve `window.OZGUN` (üretilir).
- `img/`: Codex'in görsel üretme aracıyla üretilmiş 6 WebP illüstrasyon (1200×750). `img/MANIFEST.txt` boyutları listeler.
- `ekran/`: bütün sayfaların 1280 ve 390 piksel Chromium görüntüleri (`audit.py` yeniler).

## Kurallar

- Başarı sayıları yalnız `docs/literatur/arama/makaleler.json` kaynağından gelir. Kayıtta sayı yoksa ya da yöntem kayıtlı değilse (SHIFT, MaxHerding) sayfa bunu açıkça yazar.
- Görseller ve çizimler fikir anlatır; deney sonucu göstermez. Derslerdeki örnek sayılar "oyuncak örnek" olarak işaretlidir.
- Model çıktısı gösteren çizimler doğru / yanlış / kaçırılan ayrımını ve tahmini hangi modelin ürettiğini belirtir.
- Örnekler geneldir (herhangi bir video ya da veri seti).
- Satır içi stil ve sabit renk yazılmaz; `css/site.css` belirteçleri ve `css/ders.css` sınıfları kullanılır. Yazı ağırlıkları 400/500/600, en küçük yazı 12 px, dokunma hedefi en az 44 px.

## Hangi dosya nereden gelir

`build.py` şunları üretir: `index.html`, `dersler.html`, `ozgun.html`, `pages/*.html`, `js/veri.js`. Bu dosyaları elle değiştirmeyin; değişikliği `build.py` içinde yapın. Ana sayfadaki yöntem sırası, benzetmeler ve ders kartları `build.py` içindeki `DERSLER` listesinden gelir.

Ders sayfaları (`dersler/ders-*.html`) elle yazılır; `build.py` onlara dokunmaz.

## Uygulamaya aktarım (tek kaynak)

`python docs/makale-sitesi/build.py`, bağımsız siteye ek olarak `frontend/sayfalar/al-lab-atlas/` içine uygulama kabuklu ders, makale, tablo ve özgün yöntem sayfalarını; CSS, JS ve görselleri yazar. `frontend/sayfalar/al-lab.html` içindeki `ATLAS:ozet`, `ATLAS:yontemler`, `ATLAS:makaleler` `BASLA/BITIS` çiftleri arasını da üretir. `frontend/sayfalar/al-lab-kopru.css`, uygulama renk belirteçlerini eşler.

`frontend/sayfalar/al-lab-atlas/` dosyalarını veya işaretleyiciler arasındaki metni elle değiştirmeyin; `build.py` ya da ders kaynağını değiştirip yeniden üretin. `js/site.js`, `body data-uygulama="1"` ile uygulama modunu seçer. `css/site.css` içindeki `BELIRTEC-BASLA/BITIS` bloğu uygulama kopyasından çıkarılır; renkler köprü CSS'den gelir.

## Dersler

İki ders türü vardır:

- **Anlatım dersi** (SHIFT, Active Teacher, CALD, MaxHerding): düz HTML. Bölümler: 30 saniyede özet ve görsel, hikâye, adım adım (her adımın kendi SVG çizimi), oyuncak sayılı örnek ve küçük deneme, bizim projede ne işe yarar, makale ne diyor, kendini dene, sözlük. Saf hesaplar `js/ders-<ad>.js` içinde `hesap` olarak sunulur.
- **PPAL**: aynı özet katmanı, ardından `js/ders.js` ile kurulan 12 adımlı etkileşimli gezgin. Hesaplar `js/ders-ppal.js` içindedir.

### Yeni ders

1. `dersler/ders-cald.html` dosyasını kopyalayın; başlıkları, bölümleri ve çizimleri değiştirin. SVG'lerde sabit renk yerine `css/ders.css` içindeki `f-*` (dolgu) ve `s-*` (çizgi) sınıflarını kullanın.
2. Saf hesapları `js/ders-<ad>.js` içine yazın ve `test_ders_<ad>.cjs` ile sınayın; dosya adını `test_ders.cjs` sonundaki listeye ekleyin.
3. Kapak görselini `img/ders-<ad>.webp` olarak ekleyin (1200×750).
4. `build.py` içindeki `DERSLER` listesine ve `audit.py` içindeki `DERSLER` demetine dersi ekleyin. Önceki ve sonraki dersin alt gezinme bağlantılarını güncelleyin.

## Veri ve doğrulama

Proje kökünden:

```
python docs/makale-sitesi/build.py
python docs/makale-sitesi/audit.py
node docs/makale-sitesi/test_ders.cjs
```

`audit.py` Chromium ile bütün sayfaları `file://` üzerinden 1280 ve 390 pikselde açar. Konsol hatalarını, yerel bağlantıları, şablon artıklarını, sayfa taşmasını, kaynak dışı sayıları, yüklenmeyen ya da alt metinsiz görselleri, derslerdeki yasak sözcükleri ve eksik içeriği, arama boş durumunu denetler; her oynat düğmesine basar ve ekran görüntülerini yeniler. Ayrıca 390 pikselde ders sayfalarındaki her SVG yazısının render boyutunu ölçer; 12 px'ten (0,3 px toleransla) küçük çıkan yazıları hata olarak raporlar.

Klavye: makale sayfalarında `←` ve `→` önceki/sonraki makaleye gider. Tema düğmesi tercihi yerel tarayıcıda saklar. Azaltılmış hareket tercihi etkinse zamanlı oynatma kapatılır; adımlara elle geçilebilir.
