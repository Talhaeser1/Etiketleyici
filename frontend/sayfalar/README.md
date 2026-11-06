# sayfalar

## Bu klasör ne için?
`index.html` içindeki bir üst menü sayfasının kendi JS ve CSS dosyaları. `index.html` yalnız sekme düğmesini,
boş panel kabını ve yükleme satırlarını taşır; sayfanın kodu burada durur. Adres: `/static/sayfalar/...`.

## Dosyalar
- `kare-cikarma.js`: Kare Çıkarma sayfası (`#panel-kare`). Başlık ve video seçimi (`#kcUst`), yöntem kartlarına
  "Ne zaman seçmeliyim?" + demo düğmesi + kaynak atfı, demo tezgâhı (`#kcTezgah`, yedi demo), Kaynaklar
  (`#kcKaynaklar`). Sekme ilk açıldığında kurulur. Demolar yalnız `GET /api/kare_demo/...` çağırır.
- `kare-cikarma.css`: aynı sayfanın stilleri; yalnız `tasarim.css` token'ları (yeni renk yok).

## Bağımlılıklar
- `index.html` globalleri: `VM` (seçili video), `vmVideoGoster`, `window.SAYFA_SEC`; olaylar `video-secildi`,
  `sekme-degisti`.
- `kare-secim.js` iş başlatma ve durum izlemeyi yapar; bu dosya ona dokunmaz, yalnız kartlara ekleme yapar.

## Dikkat
- Kaynakça (`KAYNAK`) yalnız doğrulanmış bağlantıları içerir; test (`test_kaynaklar_yalniz_dogrulanmis_baglantilar`)
  başka bağlantıyı reddeder. Yeni kaynak eklemeden önce bağlantıyı doğrula ve teste ekle.
- Düğmeler `data-geri-bildirim` taşır; ortak düğme geri bildirimi (`ortak-dugme.js`) birleştirmede bağlanacak.
- Element id'leri (`kc*`, `ks*`) testlerde sabittir.
