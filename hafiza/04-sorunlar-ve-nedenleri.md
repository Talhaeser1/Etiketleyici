# 04 — Yaşanan sorunlar, kök nedenleri, önleyici kurallar

Son güncelleme: 2026-11-25. Ayrıntılı kayıt `docs/BUG_HISTORY.md` ve `docs/KNOWN_ISSUES.md`'dedir; burada yalnız
tekrar etme riski olan ve ders çıkarılan sorunlar özetlenir. Aksi yazılmadıkça maddeler **BELGEDE**'dir
(kök nedeni ajan raporu yazmış). "Kural" sütunu **ÇIKARIM**'dır (bu dosyayı derleyenin çıkardığı ders), belgede kural
olarak yazıyorsa ayrıca belirtilir. Hâlâ açık olanlar `06-devam-eden-isler.md`'de.

## A. Model ve tahmin

| # | Tarih | Sorun (belirti) | Kök neden | Çözüm | Tekrarını önleyen kural | Kaynak |
|---|---|---|---|---|---|---|
| S1 | 2026-11-06 | Kullanıcının YOLOv8n modeli videoda hiç tahmin yapmadı (**KESİN** belirti: `yapılıcak.md` satır 15) | İş kullanıcının modeliyle değil, kökteki hazır COCO `yolov8n.pt` ile çalıştı; Pipeline'da eğitilen model listeye girmiyordu, listede aynı adla yalnız hazır model vardı. Ölçüm: hazır model 1114 karede 0 ve 8 kutu; kullanıcının modeli 10 karede 1786 kutu | Pipeline modeli otomatik kütüphaneye girer; sınıf uyumsuzluğu uyarısı; sınıflar adla eşlenir | Model gösteren her ekranda modelin **kaynağı** (eğitilmiş / hazır COCO) ve sınıf uyumu görünsün | `docs/gece-raporu/00-SABAH-OKU.md` §2; `docs/BUG_HISTORY.md` "A1" |
| S2 | v5.12–5.13 | "Ben bir model seçiyorum, uygulama başka pt'ler buluyor"; ekranlar çelişik (%95 ↔ 0,51) | `egitim_agirligi()` yalnız kütüphane seçimini kabul ediyor, diğerlerinde sessizce "son uyumlu" ağırlığı arıyordu | Seçim varsa arama çalışmaz; uyuşmazlık görünür uyarı | Kullanıcının açık seçimi sessizce ezilmez; sessiz geri düşüş yerine görünür uyarı | `docs/BUG_HISTORY.md` "Seçilen model her yerde geçerli değildi" |
| S3 | v5.13 | Tam kare eğitilmiş model "Eğitmeden etiket öner"de mAP50 0,95 → 0,51; çime %92 "insan" | `tam_kare = bool(genislik)` varsayımı: tam kare model 640 px parçalarla çalıştırıldı, nesneler eğitimdekinden ~6 kat büyük göründü | Her modele açık `tam_kare` alanı; ölçüm turu eğitim sayılmaz | Modelin **eğitim ölçeği** ile tahmin ölçeği aynı olmalı; başka alandan türetme yapılmaz | `docs/BUG_HISTORY.md` "Seçili tam kare model..." |
| S4 | 2026-11-06/07 | SAHI bu modelde kötüleştiriyor (20 kare: normal 88 doğru/21 yanlış/4 kaçan; SAHI 480: 0/89/92; SAHI 640: 0/172/92; SAHI 960: 9/215/83) | S3 ile aynı kök: model 4K kare 640'a küçültülerek eğitildi; parçada nesne 4–8 kat büyük. Koordinat kayması yok (sentetik testle dışlandı) | Açıklamalar düzeltildi; demo doğru/yanlış/kaçırılan gösteriyor | "Daha çok kutu" başarı değildir; her model çıktısı etiketle karşılaştırılır. SAHI yalnız parçalarla/büyük girdiyle eğitilmiş modelde | `docs/gece-raporu/11-sahi-dogruluk.md` |
| S5 | v4.5.1 | Dış modelde taşıt iyi, insan çok kötü | 4K kare tek adımda doğrusal ara değerle 640'a küçültülüyordu (SSIM 0,41) | Önce eğitimdeki genişliğe `INTER_AREA` ile küçültme | S3 kuralı | `OKUBENI.md` "v4.5.1" |
| S6 | 2026-11-06 | "Akıllı seç" gerçek modelde "YOLO omurga vektörü alınamadı" | Ultralytics 8.4 ilk `predict()`'ten sonra ağı `predictor.model.model`'e taşır; kanca eski nesnedeydi. Testler sahte model kullandığı için görünmedi | Kanca çalışan ağa bağlanır; gerçek modelle test eklendi | Kütüphane iç yapısına dayanan kod en az bir **gerçek model** testiyle korunur | `docs/BUG_HISTORY.md` "B: Akıllı seçte SPPF..."; `docs/gece-raporu/07-...md` §1 |
| S7 | v5.15 | "Kendi best.pt'm kayboldu", listede "Tur 6", "dış", "Eğitimsiz ölçüm" | Model kaybolmadı: ölçüm için alınan birebir kopya listeye ikinci satır olarak giriyordu | Aynı içerik + aynı ayar tek satır | Aynı dosya listede bir kez; adlar kullanıcının verdiği/eğittiği adla | `docs/BUG_HISTORY.md` "Kendi best.pt'm kayboldu" |
| S8 | 2026-11-06 | Model listesi 4–6 sn bekliyordu | Her modelin sınıfını okumak için model yükleniyordu | 5 ms'ye indi (önbellek) | — | `docs/gece-raporu/00-SABAH-OKU.md` §4 |

## B. Arayüz

| # | Tarih | Sorun | Kök neden | Çözüm | Kural | Kaynak |
|---|---|---|---|---|---|---|
| S9 | 2026-11-06 | "Yenile" çalışmıyor göründü (**KESİN** belirti: `yapılıcak.md` 15) | Düğme yalnız etiket sayılarını aynı veriyle yeniden çiziyordu, model listesini tazelemiyordu; dosya seçmek eklemek değil; hiçbir görsel tepki yoktu; süren okuma eski listeyi döndürüyordu | Üçü birlikte tazelenir; `dugmeIsle` ile geri bildirim | Her düğme: basıldı → sürüyor → bitti/hata durumlarını gösterir (kullanıcı tercihi A3) | `docs/BUG_HISTORY.md` "A3" |
| S10 | 2026-11-06 | Menüde sürüm boş (`/api/surum` 404) | Uç, silinen `api/takip.py` içindeydi; 404 `.catch(() => {})` ile yutuluyordu | Uç geri kondu | Dosya silmeden önce içindeki uçların çağıranı aranır; hata yutulmaz | `docs/BUG_HISTORY.md` "Menüde sürüm..." |
| S11 | 2026-11-06 | Model rozetleri boş, konsolda TypeError | `false?.dataset` opsiyonel zincirde durmaz | `null` kullanıldı | — | `docs/BUG_HISTORY.md` "B: Model rozetleri..." |
| S12 | v5.12 | AI Studio Pro'da etiketleme tuvali ~200 px daraldı | Sol menü bütün sekmelerde açıktı; etiketleme ızgarasında yan paneller sabit | Sol menü etiketlemede kapalı | Tema değişikliği çalışma alanını (tuval) ölçerek doğrulanır | `docs/BUG_HISTORY.md` "v5.12 — AI Studio Pro..." |
| S13 | refactor sonrası | "Failed to fetch" | Kodda hata bulunamadı; yalnız sunucu kapalıyken üretilebildi | `api()` bağlantı/HTTP/JSON hatasını ayrı bildirir | Belirsiz hata mesajı bırakılmaz | `docs/BUG_HISTORY.md` "Refactor sonrası — Failed to fetch" |
| S14 | Paket 3 | Kullanıcı `best.pt` sil düğmesini bulamadı | Düğme kapalı `<details>` içindeydi | Görünür yere taşındı | Önemli eylem gizli bölüme konmaz | `docs/CHANGELOG.md` "Paket 3" |
| S15 | 2026-11-07 | Parmak izi (dHash) demosunda eşik kararı değiştirmiyordu | Kaydırıcı en çok 20 bit, örnek fark 23 bit | Üst sınır 64 | Demo, gösterdiği örnekte gerçekten sonuç değiştirebilmeli | `docs/gece-raporu/15-h-i-denetim.md` H1 |

## C. Eğitim, performans, altyapı

| # | Tarih | Sorun | Kök neden | Çözüm | Kaynak |
|---|---|---|---|---|---|
| S16 | v4.2 | Windows çökmesi 0xC0000005 | Her veri işçisi PyTorch'u ayrıca yüklüyordu; çökme penceresi süreci asılı bırakıyordu | Windows'ta `workers=0`; güvenli mod (batch 4, AMP kapalı); faulthandler | `OKUBENI.md` "v4.2" |
| S17 | v3.6 | Arayüz donuyordu | 2 sn'lik durum isteği etiket klasörünü her resim için baştan tarıyordu (1000 karede 887 ms) | 2 sn'de en fazla bir tarama (6 ms) | `OKUBENI.md` "v3.6" |
| S18 | v5.10 | Tamamlanmış eğitim görünmüyordu | Aktif öğrenme ve pipeline ayrı kayıt tutuyordu; iş kaydı bellekteydi | Ortak `egitim_gecmisi` okuyucusu, diskten kurtarma | `docs/BUG_HISTORY.md` "v5.10" |
| S19 | sürekli | Sunucu yeniden başlayınca iş durumu/önizleme kayboluyor (SAHI, model indirme, pipeline, deney `jid`) | Durum sunucu belleğinde | Kısmen (pipeline diskten yüklenir); gerisi açık | `docs/KNOWN_ISSUES.md` "v5.15 SAHI", "G5" |
| S20 | 2026-11-06 | Isı haritası yavaş: 500 maske 206 sn (yolo11m, CPU, testlerle aynı anda) | Maske sayısı × çıkarım | Varsayılan 200 | `docs/gece-raporu/00-SABAH-OKU.md` §6 |

## D. Süreç ve ajan çalışması

| # | Tarih | Sorun | Kök neden / durum | Önleyici kural (ÇIKARIM) | Kaynak |
|---|---|---|---|---|---|
| S21 | 2026-11-06 | Codex gece haftalık sınıra takıldı; belge adımı yarım kaldı | Kullanım sınırı; ücretsiz OpenCode modellerinin çoğu doldu | Uzun işte ajan sınırı riski plana yazılır; yarım kalan adımı yönetici tamamlar ve raporda belirtir | `docs/gece-raporu/00-SABAH-OKU.md` §6 madde 7; `07-...md` §4 |
| S22 | 2026-11-06…09 | Kökte `.test-a1-*`, `.t`, `.t4` klasörleri kaldı, silinemedi | Codex sandbox'ı klasörleri erişimi kapalı bıraktı (Windows izinleri) | Test geçici klasörü proje dışına (`--basetemp`) verilir | `00-SABAH-OKU.md` §6 madde 6; `mdler/al_literatur/codex_kosucu.log` son rapor |
| S23 | 2026-11-07 | Tam deney kaldığı yerden devam edemedi (27 eğitimin 5'inde durduruldu) | Deney işçisinde devam özelliği yok | Uzun deney başlamadan önce "kaldığı yerden devam" şartı (turnuva koşucusunda var) | `mdler/GECE_PLANLANAN.md` satır 3; `al_turnuva/README.md` |
| S24 | 2026-11-07 | TracIn denetçi raporu yazılamadı | İnternet kesintisi | Deney internetsiz çalışır; ajan raporu için bağlantı gerekir | `mdler/GECE_PLANLANAN.md` madde 4, "İnternet bekçisi" |
| S25 | sürekli | `duman_testi.py` `veri_klasoru.json`'u eziyor | Test gerçek sunucuyu `--images <geçici>` ile başlatıyor, seçim kalıcı yazılıyor | Testten sonra dosya geri konur; şu an dosya eski makinedeki bir `%TEMP%` yolunu gösteriyor | `docs/KNOWN_ISSUES.md` "Paket 1 sırasında..."; `veri_klasoru.json` |
| S26 | 2026-11-07 | OpenCode "K1 Testçi" raporu çelişkili: "YÜKSEK önemli hata" der, aynı raporda 450 test geçti | Sahte süreç nesnesinin uyarısı hata sanıldı; `AKTIF_SORUNLAR.txt` bunu "DÜŞÜK, ürün hatası değil" diye düzeltti | Ücretsiz model raporları yönetici tarafından doğrulanmadan aktarılmaz | `docs/gece-raporu/14-son-kontrol-testler.md`; `AKTIF_SORUNLAR.txt` "DÜŞÜK 1" |
| S27 | 2026-11-25 | Belgelerdeki yollar ve sayılar bayat (eski makine yolları, "15 blueprint", "v5.6") | Proje başka bilgisayardan kopyalandı; belgeler değişiklikten sonra güncellenmedi | Bkz. `..\gece_2026-11-25\ajan_raporlari\hafiza_01_kaynak_taramasi.md` "Çelişkiler" | bu tarama |
| S31 | 2026-11-25 | Etiketçi kare adının harfini değiştirerek (`TEST.PNG`) test karesinin ve başkasının etiketini ezebiliyordu | Windows dosya sistemi harfe duyarsız; `find_image` yalnız `exists()` bakıyordu, rol ve sahiplik kayıtları adı düz metin karşılaştırıyordu | DÜZELTİLDİ (kullanıcı isteğiyle): `find_image` yalnız klasördeki adı kabul eder. Kural: kare adı alan her uç dosyaya `find_image` üzerinden ulaşır | `docs/BUG_HISTORY.md` 2026-11-25; `testler/test_kare_adi_harf_korumasi.py` |
| S32 | 2026-11-25 | `pytest` gerçek `calisma/durum.json` tur geçmişini siliyordu | Bir testin başlattığı izleyici iş parçacığı sızıyor, `CFG` varsayılana dönünce testin boş `DURUM`'unu gerçek klasöre yazıyordu | DÜZELTİLDİ (kullanıcı isteğiyle, yalnız test tarafı): `testler/conftest.py` `gercek_calisma_korumasi`. Kural: `st.CFG`'yi sıfırdan kuran test `calisma`'ya geçici klasör verir | `docs/BUG_HISTORY.md` 2026-11-25; `testler/test_gercek_calisma_korumasi.py` |
| S33 | 2026-11-25 | Etiketçi aynı köklü ikinci resimle (`ortak.jpg`) test karesinin (`ortak.png`) etiketini okuyup ezebiliyordu | Etiket dosyası kök addan, rol ve sahiplik tam addan bakıyor | DÜZELTİLDİ (kullanıcı isteğiyle): etiketi ortak kare etiketçiye açılmaz. Kural: etiketçiye açılan her yeni uç `etiketci_kare_kontrol` / `etiketi_ortak_mi`'den geçer | `docs/BUG_HISTORY.md`; commit `ba8b24d` |
| S34 | 2026-11-25 | `/api/acikla` etiketçiye komşu test / tampon karesinin etiketini sızdırıyordu | Uç etiketçiye açık ama rol denetimsizdi | DÜZELTİLDİ: etiketçi yalnız havuz karesi için sorar, kanıt ve örnekler yalnız havuzdan. Kural: etiketçiye açık uç başka karelerin verisini döndürüyorsa rol süzgeci ister | `docs/BUG_HISTORY.md`; commit `c40fd4e` |
| S35 | 2026-11-25 | Test seti onaylanınca sorulmadan 100 epoch'luk otomatik eğitim başlıyordu | İzleyicinin tek engeli test seti onayıydı; eşik zaten geçmişse onay eğitimi dolaylı başlatıyordu | DÜZELTİLDİ: koşullar onay anında sağlanıyorsa `oto_beklet="test_onay"`; kullanıcı "sürdür" ya da "Şimdi eğit" der | `docs/BUG_HISTORY.md`; commit `49dda46` |
| S36 | 2026-11-25 | Kararsız test `test_oneri_sha_model_degisimi_ve_ayni_dosya_kopyasi` (40 koşuda 22 düşme) | Aynı boyutta art arda iki yazma Windows'ta çoğu kez aynı değişme zamanını alır; `dosya_ozeti` önbelleği eski özeti döndürür | DÜZELTİLDİ (yalnız test): değişme zamanı açıkça ileri alınır. Kural: aynı dosyayı art arda yazan test, zaman damgasına güvenmez | `docs/BUG_HISTORY.md`; commit `1edab76` |
| S37 | 2026-11-25 | `classes.png` adlı kare kaydedilince sınıf listesi `classes.txt` eziliyordu (etiketçi de yapabiliyordu) | Etiket dosyası kök addan türetilir; kökü `classes` olan resmin etiket dosyası sınıf listesiyle aynı dosyadır | DÜZELTİLDİ: böyle resim kare sayılmaz (`goruntuler.sinif_dosyasiyla_cakisir`), yükleme reddeder. Kural: `label_path` ile yazan/silen/taşıyan her yol adın bu denetimden geçtiğinden emin olmalı | `docs/BUG_HISTORY.md`; `..\gece_2026-11-25\ajan_raporlari\dogrulama_05_classes.md` |

## E. Deney yorumlama tuzakları

| # | Sorun | Açıklama | Kaynak |
|---|---|---|---|
| S28 | Tek tohumlu pilot yanıltıcı | 2026-11-04 pilotta belirsizlik rastgeleyi +0,049 mAP50-95 geçti; 3 tekrarlı deneyde hiçbir yöntem geçemedi. Pilotun kendi notu: "Makaleye doğrudan konulmamalı", "birden fazla seed gereklidir" | `D:\testt3\XAI_ARASTIRMA_CIKTI\metrikler\`; `docs/gece-raporu/00-SABAH-OKU.md` §3 |
| S29 | Ardışık video kareleri | Kareler birbirine çok benzediği için rastgele seçim zaten güçlü; belirsizlik yöntemleri komşu kareleri yığar | `mdler/AL_TURNUVA_50_YONTEM.md` §0, §1 (Le ve ark. 2026) |
| S30 | Karşılaştırılamayan ölçümler | Pilot ve sonraki deneyler farklı bölünme, imgsz ve eğitim biçimiyle yapıldı; aynı tabloda sıralanmamalı. Farklı test setleri arasında başarı sıralaması yapılmaz | `D:\testt3\deney_100_100_800\OKU_BENI.txt`; `docs/CHANGELOG.md` "v5.10" |
