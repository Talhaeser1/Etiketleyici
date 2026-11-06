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
- `kare-cikarma.css`: aynı sayfanın stilleri; yalnız `tasarim.css` token'ları (yeni renk yok).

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
- `al-lab-sonuc.json` — **depoda yok, isteğe bağlı.** Yönetici `scripts/al_deney_calistir.py` çıktısındaki `sonuc.json`'ı
  buraya kopyalarsa sayfa sunucudan bağımsız olarak onu gösterir. Yoksa sayfa sessizce `GET /api/deney/durum` →
  `GET /api/deney/<id>/sonuc`'a düşer; o da yoksa `.bos-durum` ve çalıştırma komutu görünür.

## Bağımlılıklar
- `index.html` globalleri: `VM` (seçili video), `vmVideoGoster`, `window.SAYFA_SEC`; olaylar `video-secildi`,
  `sekme-degisti`.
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
- Oyuncak yöntemler uygulamadaki kuralları taklit eder, kodun kendisi değildir. Uygulamadaki kural değişirse kart
  metni ve `al-lab.js` birlikte güncellenmeli.
- `/api/deney/durum` yalnız bu sunucu oturumunda başlatılan son deneyi bilir; sunucu yeniden başlarsa eski deney
  görünmez (bkz. docs/KNOWN_ISSUES.md). Kalıcı gösterim için `al-lab-sonuc.json` kullan.
