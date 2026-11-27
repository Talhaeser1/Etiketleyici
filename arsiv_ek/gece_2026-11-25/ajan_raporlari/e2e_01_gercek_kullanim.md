# E2E 01 — Gerçek kullanım senaryoları (Playwright, uçtan uca)

**Tarih:** 2026-11-25 · **Ajan:** e2e-testçi · **Durum:** tamamlandı (iki oturumda; ilk oturum kullanım sınırında kesildi, ikinci oturumda kalan senaryolar ve statik denetimin T listesi yapıldı)

## Ortam ve yöntem

- Kod: `gecici\uygulama_A` (kaynak dosyalara dokunulmadı). Veri: `gecici\veri_A` (120 kare, 3840×2160; 108 `Ornek-Veri-1-RGB_*` + 12 `test1_*`; sınıflar insan, tasit).
- Sunucu: `run.py --images veri_A --calisma calisma_A --port 5101 --device cpu`. Tarayıcı: Edge headless (`channel="msedge"`), 1440×900, tek tarayıcı.
- Her senaryonun betiği ve ham JSON sonucu: `gecici\e2e_testci\sNN_*.py`, `sonuc_sNN*.json`. Sunucu günlüğü: `sunucu.err.log`. Ekran görüntüleri: `ekran_goruntuleri\e2e\` (99 png).
- "Uzak etiketçi" denemelerinde tünel açılmadı: istek başlığına `Cf-Connecting-Ip` eklenerek sunucunun vekil algılaması yerelde tetiklendi.
- Ağ gecikmesi gereken denemelerde ya CDP ağ gecikmesi ya da sayfa içinde `fetch` sarmalayıcısı kullanıldı (kaynak dosya değişmedi).
- **Bitiş durumu:** sunucu ve tarayıcı kapatıldı (5101 boş). `veri_A` içindeki 121 `.txt` başlangıçtaki SHA-256 özetleriyle bayt bayt aynı (her senaryodan sonra doğrulandı). Uygulamanın kendi yazdığı tek fazlalık: `veri_A\sahi_rapor.json`.

## Özet tablo

| # | Senaryo | Sonuç | Not |
|---|---|---|---|
| 1 | Açılış | GEÇTİ (kusurlu) | 120 kare, sınıflar ve yol doğru; ilk açılış 10,3 sn; `#dlgDuzen` modal açılıyor; favicon 404; açılış listesi boş |
| 2 | Çiz, sınıf, taşı, boyutlandır, sil, geri al/yinele | GEÇTİ | `Q` kısayolu KALDI |
| 3 | Kaydet, diskte doğrula, yenile, değişmeden gezinme | GEÇTİ | dönüşüm hatası ≤ 0,0014 özgün piksel; 45 ileri + 10 geri gezinmede hiçbir dosya ve mtime değişmedi |
| 4 | Kareler arası geçiş, hızlı geçiş, kaydedilmemiş değişiklik | KALDI | hızlı geçişte yanlış kareye yazma yok; ama yükleme sırasında ve kayıt yoldayken çizilen kutu kayboluyor |
| 5 | Yakınlaştırma, kaydırma, küçük nesne | GEÇTİ | 1440×900'de her karede özgün dosya iniyor (T02) |
| 6 | Sınıf yönetimi | GEÇTİ | ekle, adlandır, renk, sil; etiket dosyaları değişmedi |
| 7 | Model ekleme, aktif seçme, ön etiketleme (CPU) | GEÇTİ | 18 sn; sınıf eşlemesi doğru; elle etiketler ezilmedi |
| 8 | Aktif öğrenme: sıra, neden paneli, oto kabul/geri al, test seti, kare seçimi | KALDI | test seti 0 kareyi kabul ediyor; "geri al" elle düzeltilmiş etiketi siliyor |
| 9 | Isı haritası (D-RISE) | GEÇTİ | 200 maske, CPU'da 10 sn |
| 10 | Sekmeler, sayfalar, tema, dialoglar, kısayollar | GEÇTİ (kusurlu) | 9 sekme + 14 sayfa konsol hatasız; açık/koyu düğmesi seçili temayı kaybettiriyor |
| 11 | GET uçları | GEÇTİ | veri seti yüklüyken 500 yok; veri seti seçilmeden 2 uç 500 |
| 12 | Veri seti durumu, sağlık, dışa aktarma | GEÇTİ | 96/12/12, etiketler kaynakla aynı |
| 13 | Eğitim formu, iptal | KISMEN | form doğrulaması KALDI; iptal GEÇTİ (5,2 sn); kasıtlı küçük eğitim SINANAMADI |
| 14 | Etiketçi modu | KALDI | yönetici uçları 31/31 kapalı; ama iki yoldan başkasının etiketi eziliyor |
| T | Statik denetim T01–T21 | 14 doğrulandı, 1 kısmen, 1 doğrulanmadı, 5 sınanamadı | ayrıntı aşağıda |

Sayım (14 senaryo): **temiz geçen 8** (2, 3, 5, 6, 7, 9, 11, 12), **kusurlu geçen 2** (1, 10), **kalan 3** (4, 8, 14), **kısmen 1** (13).

## Hata listesi

Etiketler: önem · yeniden üretim. "Statik" sütunu, bulgunun denetim raporlarındaki karşılığıdır.

### KRİTİK

**K1 — Etiketçi kare adının harfini değiştirerek test karesinin ve yöneticinin etiketini eziyor** · YENİDEN ÜRETİLDİ 3/3 (s14 ilk koşu 1, s14b 2) · statik: backend bulgu 1
- Adımlar: yönetici bir kareyi arayüzden kaydeder (sahip = yönetici). Uzak "doğrudan" yetkili etiketçi `POST /api/labels/ornek-Veri-1-RGB_005937.jpg` (ilk harf küçük) ve `POST /api/labels/Test1_001920.jpg` gönderir.
- Beklenen: gerçek adla olduğu gibi 403. Gözlenen: gerçek adla 403, harfi değişmiş adla **200**; 8 satırlık test etiketi ve 4 satırlık yönetici etiketi tek kutuyla değişti; diskteki dosya adı da `Test1_001920.txt` oldu. Yönetici kareyi açınca yalnız "TEST karesi" şeridini görüyor, ezildiğine dair iz yok.
- Kanıt: `sonuc_s14b.json` → `bulgu1_harf_degisimi`; `s14b_04_test_karesi_ezildi.png`.

**K2 — Etiketçi, listesinde görünmeyen sahipsiz (önceden etiketli) karenin etiketini sıfırlıyor** · YENİDEN ÜRETİLDİ 1/1 · statik: backend bulgu 3
- Adımlar: "doğrudan" etiketçi `POST /api/labels/Ornek-Veri-1-RGB_005770.jpg {"boxes": []}`.
- Gözlenen: 200; dosya 273 bayt → 0 bayt. Kare etiketçinin listesinde yoktu. Hazır etiketli veri setiyle açılan her projede bütün etiketler bu durumda (sahip kaydı yalnız arayüzden kaydedince oluşuyor).
- Kanıt: `sonuc_s14_yonetici.json` → `bulgu3_sahipsiz_etiket_ezme`.

### YÜKSEK

**Y1 — Kayıt isteği yoldayken çizilen kutu "Kaydedildi" sayılıp kayboluyor** · YENİDEN ÜRETİLDİ 3/3 · statik: frontend B01 / T01
- Adımlar: kayıt 1,5 sn gecikmeli. Kutu çiz → Ctrl+S → yanıt gelmeden ikinci kutu çiz → yanıtı bekle → D → A.
- Gözlenen: yanıt gelince durum "Kaydedildi" oluyor (ekranda 2 yeni kutu var), D'de yeni POST gitmiyor, geri dönünce ikinci kutu yok, diskte tek yeni satır.
- Kanıt: `sonuc_s12.json` → `T01`; `s12_T01_iki_kutu_var_ama_Kaydedildi.png`.

**Y2 — Sonraki kare yüklenirken eski karede çizilen kutu sessizce kayboluyor** · YENİDEN ÜRETİLDİ 4/4 (ağ gecikmesi 150, 400, 1500, 1500 ms)
- Adımlar: D'ye bas, yeni kare gelmeden ekrandaki (eski) karede kutu çiz.
- Gözlenen: kutu eski karenin listesine ekleniyor, durum "Kaydedilmedi" oluyor; yeni kare gelince kutu yok, durum "Kaydedildi", iki dosya da değişmiyor. Yerelde geçiş ortalama 0,11 sn olduğu için pencere dar; tünelden bağlanan etiketçide geniş.
- Kanıt: `sonuc_s05b.json` → `c3_tekrar`; `s05_04_*.png`, `s05_05_*.png`.

**Y3 — "Otomatik kabulü geri al", sonradan elle düzeltilip kaydedilmiş etiketi de siliyor** · YENİDEN ÜRETİLDİ 1/1 (arayüzden) · statik: backend bulgu 4
- Adımlar: iki eğitimsiz ölçüm turu → "Çok eminleri kabul et (4)" → kabul edilen bir kareyi aç, kutu ekle, Ctrl+S (1 → 2 satır) → Eğitim sekmesinde geri al.
- Gözlenen: onay metni "Otomatik kabul edilen karelerin etiketleri silinecek", toast "4 karenin etiketi silindi"; elle düzeltilen karenin `.txt` dosyası da yok, yedek yok.
- Kanıt: `sonuc_s07.json` → `oto_kabul`.

**Y4 — Test seti penceresi 0 kareyi kabul ediyor; onayla birlikte 100 epoch'luk otomatik eğitim başlıyor** · YENİDEN ÜRETİLDİ 2/2
- Adımlar: Eğitim › "Test setini seç" → Kaç kare = 0 → Onayla.
- Gözlenen: pencere hatasız kapanıyor (`#tSayi` `min="0"`), `test_onay=true`, test 0 kare, tampon 0. Saniyeler içinde "tur 1, otomatik, 100 epoch, yolo11n" CPU'da başladı (tur kaydında `test_kare: 0`, imza `00000000`). Kullanıcıya eğitimin başlayacağı sorulmadı.
- Kanıt: `sonuc_s14_yonetici.json` → `test_seti`; `sonuc_s13_iptal.json`; `s13_01_egitim_suruyor.png`.
- Ek: aynı uyarı düğmesine gerçek fare tıklaması 30 sn boyunca başarısız oldu; düğme her ~2 sn'de DOM'dan sökülüp yeniden yazılıyor (T11: 10 sn'de 5 yeniden yazım).

### ORTA

| No | Bulgu | Yeniden üretim | Kanıt |
|---|---|---|---|
| O1 | 1440×900'de yakınlaştırma yapmadan her karede özgün dosya iniyor: hızlı 5 karede 5 önizleme (0,31 MB) + 5 özgün (**19,5 MB**); yavaş 5 karede 17,8 MB. 1000×700'de (ölçek 0,71) özgün inmiyor. Tünel için tasarlanan 640 px önizleme büyük pencerede işlevsiz. (T02) | 10/10 kare | `sonuc_s12.json` → `T02_*` |
| O2 | Kutusuz kare D ya da "Onayla · sonraki" ile onaylanamıyor: POST gitmiyor, dosya oluşmuyor, toast "Etiketlenecek kare kalmadı. Hepsi onaylandı." diyor ama kare ETİKETSİZ'de kalıyor. Ctrl+S ile 0 baytlık dosya yazılıp onaylanıyor. (T03) | 2/2 | `s12_T03_kutusuz_kare_onaylanamiyor.png` |
| O3 | Görüntüsü açılamayan karede D takılı kalıyor: 3 basışta 3 kez "Görüntü açılamadı: The source image cannot be decoded.", kare atlanmıyor. (T04) | 3/3 | `s12_T04_*.png` |
| O4 | Yavaş kayıtta D, D aynı kareyi iki kez kaydediyor; `emek.jsonl`'a aynı kare için iki satır yazılıyor (emek ölçümü şişer), 2 basışta 1 kare ilerliyor. (T05) | 1/1 | `sonuc_s12.json` → `T05` |
| O5 | Etiketçi Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar sekmelerini görüyor; Ayarlar'da "Veri Klasörü: Henüz seçilmedi" formu çıkıyor. Açılışta ~20 adet 403, sonra 32 sn'de 8 adet `/api/sistem` 403. (T08) | 2/2 | `s14b_03_etiketci_sekme_*.png`; `sonuc_s14_yonetici.json` → `T08_etiketci_32sn` |
| O6 | Etiketçinin kaydı reddedilince (kare bu arada yöneticiye geçti: "Kaydedilemedi: Bu kareyi Yönetici etiketledi") başka kareye geçemiyor; her geçiş önce kaydetmeyi deniyor. Çizdiği kutular kayıp, sayfayı yenilemesi gerekiyor. | 1/1 | `sonuc_s14c.json` → `B_*` (`deniz_acik` değişmedi); `s14c_02_*.png` |
| O7 | Eğitim Pipeline formunda istemci doğrulaması yok: epochs −5, 1,5; workers 99; mosaic 5; lr0 −1 olduğu gibi gönderiliyor. 0 ve boş değerler sessizce varsayılana dönüyor (epochs 0 → **100**, lr0 0 → 0,01, seed 0 → 42, batch 0 → −1). Sunucunun bu değerleri reddedip etmediği SINANAMADI (gerçek eğitim başlatma riski). | 14/14 deneme | `sonuc_s13.json` → `egitim_formu.denemeler` |
| O8 | "Ayarları Aç" (Ayarlar sekmesi) sayfa yeni açılmışken ayar alanı olmayan boş pencere açıyor (0 girdi); Eğitim › "Eğitim ayarları" 43 girdiyle açıyor. (T10) | 1/1 | `s12_T10_ayarlar_ilk_acilis.png` |
| O9 | `#dlgDuzen` temiz profilde her açılışta modal çıkıyor, arka plan tıklanamıyor, kısayollar çalışmıyor. Esc ile kapanıyor ama yenileyince yine açılıyor; "Şimdilik böyle kalsın" kalıcı (localStorage), fakat `localhost` ↔ `127.0.0.1` değişince yeniden açılıyor. (T09, AKTIF_SORUNLAR ORTA-1) | 6/6 taze bağlam | `s01_dialog_acik.png`; `sonuc_s10.json` → `dlgDuzen` |
| O10 | Klavye erişimi: açılışta Tab ×5 odağı hiç taşımıyor (hep `BODY`); liste öğesinde Enter kareyi açmıyor; `#mDraw` üstünde Space modu değiştirmiyor (Enter değiştiriyor); `#simgeler` Space ile açılmıyor. (T13) | 1/1 | `sonuc_s12.json` → `T13` |
| O11 | Veri seti seçilmeden `/api/davranis.csv` ve `/api/davranis_ozet` 500 (`KeyError: 'davranis'`). İlki bilinen, ikincisi listede yoktu. | 1/1 | `sonuc_s11b.json` |

### DÜŞÜK

| No | Bulgu | Yeniden üretim |
|---|---|---|
| D1 | `Q` tuşu "önceki sınıf" yerine sol paneli kapatıyor (Kılavuz "Q / E: önceki / sonraki sınıf" diyor; `index.html:2287` dalı 2290'ı gölgeliyor). `E` çalışıyor. (T06) | 3/3 |
| D2 | Açık/koyu düğmesi seçili temayı kaybettiriyor: Klasik ya da Kontrol seçiliyken düğme Uzay'a, ikinci basış Studio'ya götürüyor. | 2/2 |
| D3 | Bütün kareler etiketliyken açılışta ETİKETSİZ (0 kare) listesi seçili; D/A çalışmıyor, açıklama "0 kare. Üstteki kareler TOHUM kareleri…" diyor. | 3/3 |
| D4 | `/favicon.ico` 404: her sayfa açılışında konsol hatası. | her açılış |
| D5 | Ok tuşuyla ince ayar 1 önizleme pikseli = özgünde 6 piksel (`cx` farkı 0,001563). Kutu listesi boyutu önizleme pikselinde yazıyor ("9×12"; özgünde 56×70). "Kutu çok küçüldü" sınırı 1 önizleme pikseli. (T12) | 1/1 |
| D6 | Sekme değiştirip dönünce yakınlaştırma sığdırmaya sıfırlanıyor (11,26 → 1,38). (T17) | 1/1 |
| D7 | SAHI örtüşme alanına 0 yazılınca istek `overlap: 0.2` gidiyor. (T18) | 1/1 |
| D8 | `#epLr0` varsayılan değeri (0,01; min 0,0001, step 0,001) tarayıcıya göre geçersiz (`:invalid`). | 14/14 |
| D9 | Olmayan kare/görüntü için 404 iletisi yanıltıcı: "İşlem adresi tanımlı değil … Güncel uygulamayı yeniden başlat". `/api/kirpinti` parametresiz çağrıda JSON yerine HTML 400 dönüyor. | 1/1 |
| D10 | SAHI analizi veri klasörüne `sahi_rapor.json` yazıyor. | 1/1 |
| D11 | Dosya seçmeden "Modeli kütüphaneye ekle" konsola hata yazıyor (AKTIF_SORUNLAR DÜŞÜK-2); kutu seçmeden "Isı haritasını hesapla" da aynı. Kullanıcıya toast doğru gösteriliyor. | 1/1 |
| D12 | `/rapor` sayfasında `src`'si boş 2 `<img>`. | 1/1 |

### Bilgi / gözlem (hata sayılmadı)

- Sığdırılmış görünümde 1 ekran pikseli 4,35 özgün piksele denk: 36×30 özgün piksellik kutuda ölçülen hata 4,1 piksele kadar. 6× yakınlaştırmada hata 0.
- Tutamakla boyutlandırmada kenar imlecin altına atlıyor (tutma noktasının farkı korunmuyor): ölçülen sapma 0,7 önizleme pikseli.
- Kare seçimi bütçe 3 istenince 1, 2, 1 kare verdi ("yakınlık ve tekrar kuralları"); 20 karelik 4 sn'lik videoda beklenebilir, ayrıca incelenmedi.
- SAHI tek karede: normal 3 doğru / 0 yanlış; SAHI 0 doğru / 14 yanlış (bilinen ORTA-3 ile uyumlu).
- CPU süreleri: eğitimsiz ölçüm + 6 kare tahmin 18 sn ve 14 sn; D-RISE 200 maske 10 sn; otomatik eğitim 190 sn'de hâlâ epoch 1/100 idi (CPU yavaşlığı, hata değil).

## Senaryo ayrıntıları

**1. Açılış.** 120 kare, `insan, tasit`, veri yolu sağ panelde doğru. İlk yükleme 10,3 sn (önizlemeler ilk kez üretildi; sonraki açılışlar ~1 sn). Konsol: yalnız favicon 404.

**2–3. Çizim ve kayıt.** Çizim hatası 0,2–0,4 önizleme pikseli (fare tam sayı piksel). Sınıf: `2`, panel tıklaması, `E` çalışıyor. Taşıma (+30, +20) ve köşe boyutlandırma doğru. Ok tuşları: 1 px, Shift 10 px, Alt boyut. Geri al 9 adım başa döndü, yinele simetrik, Ctrl+Shift+Z çalışıyor. Delete, Backspace, listeden × siliyor; geri alınabiliyor. Ctrl+S: diskte satır sayısı doğru, sınıf doğru, koordinatlar 0–1 aralığında, beklenenle fark ≤ 3,8·10⁻⁷ (≤ 0,0014 özgün piksel), önceki satırlar bayt bayt aynı (CRLF korunuyor). Yenileme sonrası kutular aynı (fark 0,0002 px). Eklenen kutu silinip kaydedilince dosya bayt bayt eski hâline döndü. Görüntü dışına taşan çizim kırpılıyor; tek tık kutu oluşturmuyor; Esc çizimi iptal ediyor.

**4. Geçiş.** 45 × D + 10 × A + ok tuşları + düğme: hiçbir `.txt` ve mtime değişmedi. 10 × D (100 ms): 10 kare ilerledi, dosya değişmedi. Kirliyken 10 × D: yalnız doğru kare, tek POST. Yavaş ağda aynı. Sekme değiştirip dönünce kaydedilmemiş kutu duruyor; liste tıklaması otomatik kaydediyor; kirliyken yenilemede `beforeunload` çıkıyor. Kalanlar: Y1, Y2.

**5. Yakınlaştırma.** Tekerlekte imleç altındaki nokta sabit (5 adımda kayma 0). Ölçek sınırları 0,05–40. Boşluk + sürükle ve orta tuş kaydırıyor, kutu oluşturmuyor. F sığdırıyor.

**6. Sınıf yönetimi.** Ekleme (Enter dahil), aynı ad / büyük harf farkı / boş / 60 karakter üstü reddi, yeniden adlandırma, renk (`sinif_renkleri.json` ve panel), kullanılan sınıfın sil düğmesi kapalı ve API 409, ortadaki kullanılmayan sınıf 409, sondan silme, her değişiklikte `classes.txt` yedeği: hepsi beklendiği gibi. `<img onerror>` adlı sınıf betik çalıştırmadı. Satır sonu içeren ad "a b" olarak yazıldı. Etiket dosyaları hiç değişmedi; `classes.txt` sonunda bayt bayt aynı.

**7. Model ve ön etiketleme.** `gecici\model_A\best.pt` yol yazılarak kütüphaneye eklendi (0,2 sn), sınıf uyumu "insan, tasit eşleşti". Olmayan yol ve boş form doğru iletiyle reddedildi. Aktif model API ile seçildi (kütüphane modelinin "Kullan" düğmesini otomasyonla bulamadım: arayüzden seçim SINANAMADI); üst rozet "Senin modelin: best.pt · mAP50 %91,6" oldu. "Eğitmeden etiket öner": 18 sn, 12 test karesinde mAP50 0,916. 5 öneri karesinde 28 kutu: 21'i gerçek etiketle aynı sınıfta eşleşti, **yanlış sınıf 0**, 5 eşleşmeyen. Öneriler dosyaya yazılmadı (yalnız "Hepsini etiketle" sonrası M olarak yazıldı), 114 elle etiket değişmedi. M karesi D ile onaylanınca dosya bayt bayt aynı kaldı, listeden çıktı.

**8. Aktif öğrenme.** MODEL ÖNERDİ listesi sunucu kuyruğuyla aynı sırada; yıldız, başlık ve neden metinleri geliyor; filtreler (Güveni düşük 2, Komşu karelerle tutarsız 2, Gizli insan adayı 1, Model emin 3) çalışıyor; denetim karesinde öneri gizli. "Bu kareyi neden önerdim?" paneli 0,1 sn'de açıldı, bileşen yüzdeleri ve kaynakları yazıyor (benzer kare küçük resimleri görünüm dışında kaldığı için yüklenip yüklenmediği doğrulanamadı). Otomatik kabul tek turla 400 (doğru), iki turla 4 kare. Kalanlar: Y3, Y4. Kare seçimi: opencv ile üretilen 4 sn'lik video yol yazılarak açıldı; `esit`, `bulanik`, `tekrar` yöntemleri 7–9 sn'de bitti, seçilen kareler model etiketiyle (M) projeye eklendi, mevcut etiketler değişmedi. Diğer 7 yöntem bu oturumda çalıştırılmadı.

**9. Isı haritası.** Kutu seçmeden "Önce bir kutu seç". 200 maske: "Hesap süresi: 10 sn", bindirme çizildi; kare değişince sonuç kutusu gizlendi. 500/1000/2000 maske denenmedi.

**10. Sekmeler ve sayfalar.** 9 sekmenin hepsi açıldı, konsol/ağ/JS hatası yok, yatay taşma yok. `?tab=`, `/modeller`, `/sahi`, `/rehber`, `/video` doğru sekmeyi açıyor; bilinmeyen sekme Etiketleme'ye düşüyor. 14 ayrı sayfa (kılavuz, video araçları, AL lab, makaleler, özgün, 5 ders, 3 makale, rapor) 200, hatasız; iç bağlantıların hepsi 200. 4 tema uygulanıyor ve yenilemede korunuyor; menü "Solda" çalışıyor. Kılavuz pencereleri (Model, SAHI, Raporlar, Kılavuz, Ayarlar) açılıp Esc ile kapanıyor; Etiketleme, Video, Kare, Eğitim sekmelerinde kılavuz düğmesi bulunamadı. Kısayollar: A/←, D/→, Ctrl+S, Delete, Backspace, 1–9, E, W, S, C, X, F, Tab, Shift+Tab, Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z, Shift+Q, Boşluk+sürükle, tekerlek çalışıyor; yalnız Q kaldı. Model sekmesindeyken D/Delete etkisiz (doğru). SAHI tek görüntüde çalıştı.

**12. Veri seti.** Sağlık: puan 80, 120 görüntü / 120 etiket / 470 kutu, "data.yaml bulunamadı". Bozuk satır ve geçersiz sınıf eklenince rapor yakaladı (1 bozuk dosya, 1 geçersiz sınıf). YOLO dataset: `gecici\disa_aktarim_A` (387 MB), 96/12/12, `data.yaml` doğru, 120 etiket kaynakla aynı, bölümler arası çakışma yok, kaynak değişmedi. Klasör seçici uçları çağrılmadı.

**13. Eğitim.** Kasıtlı küçük eğitim başlatılmadı: Pipeline formunda en küçük imgsz 640 (320 seçilemiyor). İptal testi, Y4'te kendiliğinden başlayan tur üzerinde yapıldı: "Çalışan turu iptal et" → toast "İptal ediliyor…" → 5,2 sn'de durdu, tur "iptal · Kullanıcı iptal etti", otomatik eğitim "beklemede", 20 sn içinde yeniden başlamadı. "Yeni tur eğit" doğru uca (`/api/egit`) istek atıyor (yakalandı).

**14. Etiketçi.** Davet: boş ad ve aynı ad reddediliyor, link panoya kopyalanıyor (0,06 sn). Anahtarsız ve yanlış anahtarlı uzak erişim 403 sayfası. Etiketçi 31 yönetici ucunun 31'inde 403 aldı; `/api/durum` yalnız 4 alan döndürüyor; test, tampon ve yöneticinin kareleri gerçek adla 403. İkinci etiketçi, birincinin açık karesini listesinde görmüyor ve 409 alıyor. Yönetici aynı kareyi açınca "Bu kareyi şu an … etiketliyor. Kaydedersen onun çalışmasının üstüne yazarsın." şeridi çıkıyor. Yönetici önce kaydederse etiketçinin kaydı reddediliyor (bilgilendiriliyor; O6). İnceleme yetkilisinin kaydı ana dosyaya yazılmıyor, kuyrukta görünüyor, "Onayla" ile aktarılıyor. Erişim kapatılınca uzak etiketçi sayfa ve API'de 403. Kalanlar: K1, K2, O5, O6.

## Statik denetimin T listesi

| T | Sonuç | Ölçüm |
|---|---|---|
| T01 | DOĞRULANDI 3/3 | Y1 |
| T02 | DOĞRULANDI | O1; önizleme `naturalWidth` 640 |
| T03 | DOĞRULANDI | O2 |
| T04 | DOĞRULANDI | O3 |
| T05 | DOĞRULANDI | O4 |
| T06 | DOĞRULANDI | D1 |
| T07 | SINANAMADI | başsız tarayıcıda sekme gizleme güvenilir taklit edilemedi; görünürken 32 sn'de 11 `/api/durum` isteği sayıldı |
| T08 | DOĞRULANDI | O5 |
| T09 | DOĞRULANDI (a–e) | O9 |
| T10 | DOĞRULANDI | O8 |
| T11 | DOĞRULANDI (c) | `#mdUyari` ve `#mdTurlar` 10 sn'de 5'er kez yeniden yazıldı; (a) odak ve (b) `<details>` ayrıca denenmedi |
| T12 | DOĞRULANDI | D5 |
| T13 | DOĞRULANDI | O10 (`#mDraw` Enter ile çalışıyor) |
| T14 | SINANAMADI | sunucuyu iş sürerken durdurmak diğer senaryoları bozardı |
| T15 | DOĞRULANMADI | `/rapor` Eğitim sekmesini açtı, `#egitim-sonuclari` görünür alanda (üstten 526 px); adreste `#` yok |
| T16 | SINANAMADI | renk isteği sayfa geçişinde iptal oldu; yalnız hesap: `#14181C` yazı / `#202020` zemin kontrastı ≈ 1,1 |
| T17 | DOĞRULANDI | D6 |
| T18 | DOĞRULANDI | D7 |
| T19 | SINANAMADI | boş veri klasörüyle ayrı sunucu gerekiyordu |
| T20 | SINANAMADI | axe-core kurulu değil, indirme yasak |
| T21 | KISMEN | pencere kapalıyken "Analiz Et" 0,36 sn; "Link oluştur" 0,06 sn; "Resimleri Yükle" 4 sn'de dosya seçici açmadı; "Klasör seç" düğmesi form kapalı olduğu için görünmüyordu |

## Konsol hataları dökümü

| Hata | Nerede | Sayı | Değerlendirme |
|---|---|---|---|
| `Failed to load resource: 404` (`/favicon.ico`) | her sayfa açılışı | her açılışta 1 | D4 |
| `Düğme işi başarısız: Modeli kütüphaneye ekle Error: Bir .pt dosyası seç ya da yolunu yaz.` | Model sekmesi | 1 | D11 |
| `Düğme işi başarısız: Isı haritasını hesapla Error: Önce bir kutu seç.` | Etiketleme | 1 | D11 |
| `403 (FORBIDDEN)` | etiketçi bağlamı | açılışta ~20, sonra 4 sn'de 1 | O5 |
| `500` (`/api/image/...`), `400` (`/api/sahi_tahmin`, `/api/egitim_pipeline`) | T04, T18, S13 | — | test kasıtlı üretti |
| `net::ERR_ABORTED /api/sistem` | sayfa geçişlerinde | 2 | geçiş sırasında iptal, hata değil |

Yakalanmamış JS istisnası (`pageerror`): **hiçbir senaryoda yok**.

## API uç tablosu (GET, veri seti yüklü, sunucu 127.0.0.1:5101)

93 uç: 200 × 66, 400 × 3, 404 × 24. **500 yok.** En yavaşlar: `/api/kare_demo/veri` 4664 ms, `/api/dataset/saglik` 776 ms, `/api/etiketci_zip` 309 ms, `/api/acikla/Ornek-Veri-1-RGB_003800.jpg` 209 ms; ortanca 11 ms. Son iki satırın süresi ölçülmedi.

| Uç | Kod | Süre (ms) | Bayt | Not |
|---|---|---|---|---|
| `/` | 200 | 87 | 308807 |  |
| `/video` | 200 | 14 | 308807 |  |
| `/video-etiketle` | 200 | 15 | 308807 |  |
| `/takip-onizleme` | 200 | 10 | 308807 |  |
| `/modeller` | 200 | 22 | 308807 |  |
| `/video-araclari` | 200 | 63 | 10904 |  |
| `/rapor` | 200 | 26 | 308807 |  |
| `/kilavuz` | 200 | 47 | 46498 |  |
| `/al-lab` | 200 | 23 | 34826 |  |
| `/al-lab/ders/cald` | 200 | 33 | 26909 |  |
| `/al-lab/ders/shift` | 200 | 25 | 31418 |  |
| `/al-lab/ders/maxherding` | 200 | 21 | 28203 |  |
| `/al-lab/ders/active-teacher` | 200 | 28 | 30564 |  |
| `/al-lab/ders/ppal` | 200 | 26 | 7251 |  |
| `/al-lab/ders/yok` | 404 | 6 | 18 | olmayan kaynak (beklenen) |
| `/al-lab/makale/1` | 200 | 25 | 2919 |  |
| `/al-lab/makale/14` | 200 | 25 | 2882 |  |
| `/al-lab/makale/15` | 404 | 6 | 18 | iş/sonuç yok (beklenen) |
| `/al-lab/makaleler` | 200 | 29 | 2628 |  |
| `/al-lab/ozgun` | 200 | 25 | 1942 |  |
| `/model` | 200 | 10 | 308807 |  |
| `/sahi` | 200 | 23 | 308807 |  |
| `/rehber` | 200 | 10 | 308807 |  |
| `/modela` | 200 | 21 | 308807 |  |
| `/api/surum` | 200 | 13 | 248 |  |
| `/health` | 200 | 14 | 67 |  |
| `/favicon.ico` | 404 | 5 | 18 | D4 |
| `/api/info` | 200 | 45 | 11040 |  |
| `/api/image/Ornek-Veri-1-RGB_003800.jpg` | 200 | 10 | 54084 |  |
| `/api/image/Ornek-Veri-1-RGB_003800.jpg?orijinal=1` | 200 | 22 | 3403378 |  |
| `/api/image/yok.jpg` | 404 | 5 | 200 | olmayan kaynak (beklenen) |
| `/api/labels/Ornek-Veri-1-RGB_003800.jpg` | 200 | 7 | 408 |  |
| `/api/labels/yok.jpg` | 404 | 2 | 202 | olmayan kaynak (beklenen) |
| `/api/kuyruk` | 200 | 10 | 436 |  |
| `/api/durum` | 200 | 17 | 2517 |  |
| `/api/acikla/Ornek-Veri-1-RGB_003800.jpg?x1=0.61&y1=0.58&x2=0.63&y2=0.62&cls=0&norm=1` | 200 | 209 | 1603 |  |
| `/api/acikla/Ornek-Veri-1-RGB_003800.jpg` | 400 | 7 | 43 | eksik parametre (beklenen) |
| `/api/kirpinti/Ornek-Veri-1-RGB_003800.jpg?x1=2300&y1=1200&x2=2400&y2=1350` | 200 | 69 | 3252 |  |
| `/api/kirpinti/Ornek-Veri-1-RGB_003800.jpg` | 400 | 9 | 167 | eksik parametre (beklenen) |
| `/api/acikla_isi/Ornek-Veri-1-RGB_003800.jpg` | 400 | 7 | 71 | eksik parametre (beklenen) |
| `/api/analiz` | 200 | 5 | 161 |  |
| `/api/oncelik` | 200 | 9 | 8957 |  |
| `/api/oneri_neden/Ornek-Veri-1-RGB_003800.jpg` | 200 | 4 | 290 |  |
| `/api/egri.csv` | 200 | 25 | 136 |  |
| `/api/arac/durum` | 404 | 11 | 42 | iş/sonuç yok (beklenen) |
| `/api/davranis.csv` | 200 | 29 | 1333 |  |
| `/api/davranis_ozet` | 200 | 9 | 514 |  |
| `/api/emek.csv` | 200 | 8 | 758 |  |
| `/api/deney/durum` | 200 | 10 | 46 |  |
| `/api/deney/yok/sonuc` | 404 | 9 | 35 | olmayan kaynak (beklenen) |
| `/api/egitimler` | 200 | 13 | 63 |  |
| `/api/egitim/yok` | 404 | 12 | 41 | olmayan kaynak (beklenen) |
| `/api/egitim/yok/epoch.csv` | 404 | 4 | 76 | olmayan kaynak (beklenen) |
| `/api/egitim/yok/gorsel/results.png` | 404 | 11 | 232 | olmayan kaynak (beklenen) |
| `/api/egitim/karsilastir` | 200 | 10 | 39 |  |
| `/api/egitim/karsilastir?a=x&b=y` | 200 | 7 | 39 |  |
| `/api/sistem` | 200 | 199 | 249 |  |
| `/api/gpu_oneri` | 200 | 6 | 125 |  |
| `/api/etiketci_incele/x` | 404 | 6 | 54 | olmayan kaynak (beklenen) |
| `/api/etiketci_ben` | 200 | 21 | 81 |  |
| `/api/etiketci_zip` | 200 | 309 | 22379496 |  |
| `/api/kare_demo/veri` | 200 | 4664 | 2812 |  |
| `/api/kare_demo/kucuk/Ornek-Veri-1-RGB_003800.jpg` | 404 | 17 | 84 | iş/sonuç yok (beklenen) |
| `/api/kare_demo/keskinlik/Ornek-Veri-1-RGB_003800.jpg` | 404 | 7 | 84 | iş/sonuç yok (beklenen) |
| `/api/kare_demo/dhash` | 404 | 7 | 84 | iş/sonuç yok (beklenen) |
| `/api/kare_demo/pencere` | 200 | 14 | 2903 |  |
| `/api/video/kare_secim/bilgi` | 200 | 17 | 2754 |  |
| `/api/video/kare_secim/yok/durum` | 404 | 18 | 226 | olmayan kaynak (beklenen) |
| `/api/modeller` | 200 | 15 | 17405 |  |
| `/api/model/aktif` | 200 | 13 | 17334 |  |
| `/api/desteklenen_modeller` | 200 | 16 | 663 |  |
| `/api/model_indir/durum` | 200 | 4 | 37 |  |
| `/api/sahi/durum` | 200 | 10 | 113 |  |
| `/api/sahi_oneri` | 200 | 10 | 70 |  |
| `/api/sahi/onizleme` | 404 | 8 | 197 | iş/sonuç yok (beklenen) |
| `/api/sahi/csv` | 404 | 8 | 46 | iş/sonuç yok (beklenen) |
| `/api/siniflar` | 200 | 48 | 154 |  |
| `/api/yollar` | 200 | 6 | 416 |  |
| `/api/rapor` | 200 | 13 | 413 |  |
| `/api/veri_seti/durum` | 200 | 10 | 420 |  |
| `/api/veri_seti/duzen` | 200 | 10 | 465 |  |
| `/api/dataset/saglik` | 200 | 776 | 234 |  |
| `/api/video/bilgi` | 200 | 11 | 99 |  |
| `/api/video/yok/kaynak` | 404 | 7 | 206 | olmayan kaynak (beklenen) |
| `/api/video/yok/kare/0` | 404 | 7 | 206 | olmayan kaynak (beklenen) |
| `/api/video/yok/durum` | 404 | 7 | 204 | olmayan kaynak (beklenen) |
| `/api/video/yok/tespit` | 404 | 7 | 206 | olmayan kaynak (beklenen) |
| `/api/video_etiket/bilgi` | 200 | 13 | 498 |  |
| `/api/video_etiket/durum` | 404 | 8 | 42 | iş/sonuç yok (beklenen) |
| `/api/video_etiket/yok/dosya/x.jpg` | 404 | 8 | 230 | olmayan kaynak (beklenen) |
| `/api/yok_boyle_bir_uc` | 404 | 6 | 206 | olmayan kaynak (beklenen) |
| `/api/yolo_dataset_olustur/durum` | 200 | – | – |  |
| `/api/egitim_pipeline/durum` | 200 | – | – |  |

Veri seti **seçilmeden** (süreç içi Flask test istemcisi, 44 GET): 500 dönenler `/api/davranis.csv` ve `/api/davranis_ozet` (`KeyError: 'davranis'`). Diğerleri 200, 400 ("Veri kümesi seçilmemiş") ya da 404. Tam liste: `sonuc_s11b.json`.

Model çalıştıran üç demo ucu (`/api/kare_demo/vektor`, `/celiski`, `/sahi`) çağrılmadı.

## Mevcut e2e takımının sonucu (`uygulama_A\testler\e2e`)

- **Olduğu gibi çalıştırılamadı:** `conftest.py` `playwright.chromium.launch()` çağırıyor; `chromium_headless_shell-1255` kurulu değil (`Executable doesn't exist …`). Kanal için ortam değişkeni ya da pytest seçeneği yok.
- Kaynak değiştirmeden, `-p pw_kanal` eklentisiyle (launch çağrısına `channel="msedge"` ekliyor; `gecici\e2e_testci\pw_kanal.py`) ve `E2E_SOURCE` / `E2E_DATA` ortam değişkenleriyle (8 karelik `gecici\e2e_kaynak`) çalıştırıldı: **17 geçti, 15 hata, 57,7 sn.** Günlük: `gecici\e2e_testci\mevcut_e2e.log`.
- Geçenler: `test_dugmeler` × 12, `test_veri_duzeni_onay_iptal`, SAHI dayanıklılık × 4.
- 15 hatanın hepsi kurulum hatası: `test_e2e_akislar.py` sabit yol bekliyor (`C:/Users/Talha Eser/Downloads/HYZ_2025_Ornek_Veriler/Ornek-Veri-1-RGB.MP4`); bu makinede yok. `test_video_isi_iptal` aynı nedenle.
- Takımın zayıflığı: `test_dugmeler` düğmelerin çoğuna tıklamıyor. Dökümde Etiketleme'de 1 düğme tıklandı, 11'i "durum değişti" diye atlandı; Eğitim 1/15, Kare 1/14, SAHI 1/10, Video 1/11. Test yine de "geçti" diyor.
- Yan etki: takım `uygulama_A\docs\gece-raporu\ekran\` altına döküm yazdı ve d3 verisini `%LOCALAPPDATA%\Temp\abdul_e2e\d3` altına (gecici dışına) kurdu.

## Sınanamayanlar

| Konu | Neden |
|---|---|
| Kasıtlı küçük eğitim (1 epoch, imgsz ≤ 320) | arayüzde en küçük imgsz 640; kural gereği atlandı |
| Eğitim formundaki geçersiz değerlerin sunucuda reddi | gerçek eğitim başlatma riski |
| Etiketçi önce kaydeder, yönetici eski kopyayla sonra kaydeder (son yazan kazanır mı) | temiz denemede etiketçi O6 yüzünden ikinci kareye geçemedi; önceki deneme kare karışıklığı nedeniyle geçersiz |
| Kütüphane modelini arayüzden aktif seçme | düğme otomasyonla bulunamadı; API ile seçildi |
| "Neden önerdim" panelindeki küçük resimler | görünüm dışında, tembel yükleme |
| Model indirme düğmeleri, tünel, tkinter klasör seçici uçları | talimat gereği dokunulmadı |
| `#dlgDuzen` "Yeni düzene taşı" | veri kopyasının düzenini değiştirirdi |
| Kare seçiminin 7 yöntemi, D-RISE 500+ maske, `kare_demo` model uçları, Video etiketleme / takip önizleme işleri | süre ve bellek (boş RAM ~0,9 GB) |
| T07, T14, T16, T19, T20 | yukarıdaki tabloda |

## Geride bırakılanlar

- `gecici\calisma_A`: test sırasında oluşan durum (10 etiketçi kaydı, 3 tur, kütüphanede `best.pt`, test seti 12/10, otomatik eğitim "beklemede"). `durum.json`'daki `model_etiket` listesinde, etiketleri yedekten geri yüklenen 4 kare hâlâ "M" görünüyor.
- `gecici\disa_aktarim_A` (387 MB), `gecici\model_A`, `gecici\video_A`, `gecici\e2e_kaynak`, `gecici\e2e_tmp`, `gecici\e2e_testci\kare_secim_ciktisi` (kare seçiminin eklediği 4 kare buraya taşındı), `gecici\e2e_testci\yedek_etiket`.
- `uygulama_A\veri_klasoru.json` artık mevcut e2e takımının son kullandığı klasörü gösteriyor (uygulamanın kendi yazdığı dosya).
