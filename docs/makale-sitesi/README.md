# Aktif Öğrenme: Bize Yarayan Makaleler

`index.html` dosyasını çift tıklayarak açın. Sunucu, internet, CDN veya `fetch` gerekmez. Makale ve özgün yöntem verileri `js/veri.js` içindeki `window.MAKALELER` ve `window.OZGUN` değişkenlerinde bulunur. arXiv bağlantıları isteğe bağlı dış kaynaklardır; siteyi kullanmak için açılmaları gerekmez.

## İçerik

- `index.html`: aranabilir ve sütunları sıralanabilir tablo, makale kartları ve öğrenme döngüsü.
- `pages/makale-01.html` … `pages/makale-14.html`: her makale için tek sayfa, yöntem çizimi, kaynak sayı ve gezinme.
- `ozgun.html`: henüz denenmemiş üç yöntem, adım animasyonları ve esin alınan makaleler.
- `css/site.css`: ortak açık/koyu tema ve mobil düzen.
- `js/site.js`: yerel veriyle sayfa oluşturma, etkileşimler ve ok tuşlarıyla gezinme.
- `ekran/`: tüm sayfaların 1280 ve 390 piksel Chromium görüntüleri.

Görseller site kodunda üretilen özgün SVG çizimleridir. Yöntem çizimleri deney sonucu göstermez. Başarı bölümündeki sayılar yalnız `docs/literatur/arama/makaleler.json` kaynağından gelir. Kayıtta sayı yoksa bu açıkça yazılır.

## Veri ve doğrulama

Kaynak JSON değişirse proje kökünden `python docs/makale-sitesi/build.py` komutunu çalıştırın. Bu komut yalnız bu klasördeki HTML kabuklarını ve `js/veri.js` dosyasını üretir. Ardından `python docs/makale-sitesi/audit.py` komutunu çalıştırın. Denetim Chromium ile bütün sayfaları `file://` üzerinden açar; konsol hatalarını, yerel bağlantıları, şablon artıklarını, mobil taşmayı ve kaynak sayıları kontrol eder. Her oynat düğmesine basar ve ekran görüntülerini yeniler.

Klavye: makale sayfalarında `←` ve `→` önceki/sonraki makaleye gider. Tema düğmesi tercihi yerel tarayıcıda saklar. Azaltılmış hareket tercihi etkinse otomatik döngü ve zamanlı oynatma kapatılır; adımlara elle geçilebilir.
