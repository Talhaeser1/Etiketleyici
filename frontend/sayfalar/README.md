# frontend/sayfalar

## Bu klasör ne için?
Ana uygulamadan (`index.html`) ayrı duran ve kendi dosyalarını taşıyan sayfalar.

- Üst menü sekmeleri: `index.html` yalnız sekme düğmesini, boş panel kabını ve yükleme satırını taşır; sayfanın
  JS/CSS kodu burada durur. Adres: `/static/sayfalar/...`.
- Bağımsız sayfalar: kendi HTML + JS + CSS üçlüsü olan sayfalar. Tarayıcı bunları `/static/sayfalar/...`
  adresinden alır; sayfanın kendi adresi `backend/api/sayfalar.py` içindeki rotadır.

## Dosyalar

### Kare Çıkarma (`#panel-kare`)
- `kare-cikarma.js`: Kare Çıkarma sayfası. Başlık ve video seçimi (`#kcUst`), yöntem kartlarına
  "Ne zaman seçmeliyim?" + demo düğmesi + kaynak atfı, demo tezgâhı (`#kcTezgah`, yedi demo), Kaynaklar
  (`#kcKaynaklar`). Sekme ilk açıldığında kurulur. Demolar yalnız `GET /api/kare_demo/...` çağırır.
  SAHI açıklaması modelin eğitim ölçeğine bağlı sonucu ve doğru / yanlış / kaçırılan karşılaştırmasını vurgular.
  Akıllı seç demosu benzer diye atlanan kareleri sonraki seçim adımlarında da dışlar.
- `kare-cikarma.css`: aynı sayfanın stilleri; yalnız `tasarim.css` token'ları (yeni renk yok).

### "Bu kareyi neden önerdim?" paneli (G2) — Etiketleme
- `neden-panel.js`: `index.html`'deki `#nedenAc` düğmesini `dugmeIsle` ile bağlar. Paneli (`#neden-panel`)
  "Bu görüntüdeki kutular" bölümünün altına JS ile ekler; Etiketleme ekranının yerleşimi değişmez. `GET /api/oneri_neden/<kare>`
  okur: ağır basan öncelik bileşenlerini `<progress>` yatay çubuk ve katkı yüzdesiyle, modelin öznitelik uzayında en çok
  benzeyen 6 etiketli kareyi küçük resim + iki ondalıklı benzerlik sayısıyla gösterir. Kareye tıklayınca ana ekranın kendi `load()`'u
  ile açar; kare değişince panel kapanır. Düğme yalnız kuyruktaki karede görünür.
- Panelin stilleri `../tasarim.css` içindedir (yeni renk yok).

### D-RISE benzeri ısı haritası (G3) — Etiketleme
- `isi-haritasi.js`: `#isiHesapla` düğmesini `dugmeIsle` ile bağlar. Seçili kutunun koordinatlarını
  (`kutu`, `x1..y2`, `cls`, `norm=1`, `n=200` varsayılan; seçicide 500/1000/2000) `GET /api/acikla_isi/<kare>` ucuna gönderir; dönen 32×32 ızgarayı üst
  tuvale (`#cvUst`) yarı saydam bindirir. Altında "Hesap süresi: X sn · N maske", saydamlık kaydırıcısı, Kapat ve
  "Isı haritası modelin bu kutu için nereye duyarlı olduğunu gösterir; nedensellik kanıtı değildir." notu yazılır.
  Etiket/kutu verisine dokunmaz; kare değişince bindirme çizilmez.
- Sonuç kutusunun stilleri `../tasarim.css` içindedir.

### Aktif Öğrenme Laboratuvarı (G5) — `/al-lab`
- `al-lab.html` — sayfa: "5 dakikada aktif öğrenme" girişi + şema + sözlük, yöntem tezgâhı (tek büyük nokta bulutu,
  altı yöntem sekmesi, her yöntemin kartı), "100 → 100 deneyi" sonucu, Kaynaklar. Üst menü `ortak.js` ile gelir.
  Satır içi stil yok. Kartlarda uygulamadaki karşılık `<code data-dosya="..." data-fonk="...">` ile yazılır; test bu
  dosya/fonksiyonun gerçekten var olduğunu denetler.
- `al-lab.js` — üstte saf hesap (tohumlu örnek veri, Rastgele / Belirsizlik / Core-Set / TypiClust / ProbCover /
  PPAL-DCUS'un oyuncak sürümleri, deney sonucu özeti `sonucOzetle`, dürüstlük metni `durustlukMetni`, satır içi SVG
  `grafikSvg`, tablo `tabloSatirlari`). Node'da `require` ile yüklenir (testler). Altta yalnız tarayıcı kodu: tuval
  çizimi, klavyeyle gezilen sekmeler (ok tuşları, Home/End), kaydırıcılar, deney yükleme.
- `al-lab.css` — sayfa stili; `tasarim.css` token'ları (`--bg`, `--panel`, `--accent`, `--isaret` …) ve `.olcu`,
  `.bos-durum`, `.tablo-kap` bileşenleri. Yeni renk yalnız tuval sahnesi için (`--lab-*`; sahne her temada koyu).
- `al-lab-kopru.css` — Atlas site belirteçlerini uygulamanın `tasarim.css` belirteçlerine bağlar.
- `al-lab-atlas/` — `python docs/makale-sitesi/build.py` ile üretilen dersler, makaleler, tablo, özgün yöntemler ve varlıklar; elle düzenlenmez.
- `al-lab.html` içindeki `ATLAS:ozet`, `ATLAS:yontemler`, `ATLAS:makaleler` işaretleyici blokları aynı betik tarafından üretilir; elle düzenlenmez.
- `al-lab-sonuc.json` — **gerçek kısa deney sonucu depoda bulunur.** 100 → 100, 3 tekrar × 5 kol, 15 epoch; kaynak `abdul_deney_cikti/kisa/sonuc.json` ile birebir aynıdır. Hiçbir kol rastgeleyi açıkça geçmedi (ayırt edilemedi). Yönetici yeni `scripts/al_deney_calistir.py` çıktısındaki `sonuc.json`'ı
  buraya kopyalarsa sayfa sunucudan bağımsız olarak onu gösterir. Yoksa sayfa sessizce `GET /api/deney/durum` →
  `GET /api/deney/<id>/sonuc`'a düşer; o da yoksa `.bos-durum` ve çalıştırma komutu görünür.

## Bağımlılıklar
- `index.html` globalleri: `VM` (seçili video), `vmVideoGoster`, `window.SAYFA_SEC`; olaylar `video-secildi`,
  `sekme-degisti`.
- G2/G3 panelleri `index.html`'in satır içi betiğindeki globalleri kullanır: G2 için `S`, `byName`, `load`, `api`,
  `esc`, `nedenGuncelle`; G3 için `S`, `W`, `H`, `toScr`, `ctxUst`, `cvUst`, `api`, `esc`, `ustCiz`, `draw`.
  `index.html` mevcut `tasarim.css` ile iki `<script defer>` taşır; panel ve sonuç kutusunu JS kurar.
- `kare-secim.js` iş başlatma ve durum izlemeyi yapar; Kare Çıkarma dosyası ona dokunmaz, yalnız kartlara ekleme yapar.
- `/static/ortak.css`, `tasarim.css`, `temalar.css`, `tema.js`, `ortak.js` (menü), `ortak-dugme.js` ("Sonucu yenile"
  geri bildirimi). Dış kütüphane yok; ağsız çalışır.

## Dikkat
- Kaynakça (`KAYNAK`) yalnız doğrulanmış bağlantıları içerir; test (`test_kaynaklar_yalniz_dogrulanmis_baglantilar`)
  başka bağlantıyı reddeder. Yeni kaynak eklemeden önce bağlantıyı doğrula ve teste ekle.
- Düğmeler `data-geri-bildirim` taşır; `ortak-dugme.js` bağlantısı (dugmeIsle) sayfa kurulumunda yapılır.
- Element id'leri (`kc*`, `ks*`, `bulut`, `butce`, `kSayisi`, `delta`, `havuzOrani`, `csIleri`, `deneyYenile` …)
  testler ve JS için sabittir.
- AL Laboratuvarı hiçbir şey yazmaz: etiket, ayar, veri seti değişmez. Deney uçları yalnız okunur (yönetici;
  etiketçi 403 alır, sayfa da etiketçiye kapalıdır).
- G2 ve G3 yalnız yöneticiye açıktır (uçlar `ETIKETCI_UCLARI`'nda yoktur, etiketçi 403 alır). İkisi de salt okunurdur:
  etiket, kutu ve ayar yazmaz. Isı haritası bir nedensellik kanıtı değildir; dürüstlük notu ve "bakarak karar" yasağı
  `test_g2_neden_panel.py` / `test_g3_drise.py` ile sabitlenmiştir.
- Oyuncak yöntemler uygulamadaki kuralları taklit eder, kodun kendisi değildir. Uygulamadaki kural değişirse kart
  metni ve `al-lab.js` birlikte güncellenmeli.
- `/api/deney/durum` yalnız bu sunucu oturumunda başlatılan son deneyi bilir; sunucu yeniden başlarsa eski deney
  görünmez (bkz. docs/KNOWN_ISSUES.md). Kalıcı gösterim için `al-lab-sonuc.json` kullan.
SAHI demosu etiketlerle IoU ≥ 0,5 eşleşmesini iki yöntem için ayrı gösterir; kutu sayısını başarı ölçüsü saymaz.
# Kare Çıkarma demo güncellemesi (2026-11-07)
Parmak izi demosunda 64 bitin tamamı eşikle karşılaştırılabilir; karar ve farklı bitler görünürdür.
Akıllı seç demosu oynat/duraklat/adım denetimleriyle küçük resimlerde seçimi gösterir.
Çelişenler demosu açılışta ortadaki eksik kutuyu ve etiketle karşılaştırmayı gösterir.

