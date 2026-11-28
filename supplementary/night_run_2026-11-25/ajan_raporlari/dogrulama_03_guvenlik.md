# Doğrulama 03 — etiketçi modundaki iki güvenlik düzeltmesi

Bağımsız doğrulayıcı: `doğrulayıcı-güvenlik` · 2026-11-25
Çalışma klasörü (bütün betik ve çıktılar): `gece_2026-11-25\gecici\dogrulayici3\` (aşağıda `d3\`)
Kopyalar: `d3\yeni\` = HEAD (`1edab76`) `git archive` dışa aktarımı; `d3\eski\` = `b2d66e7` dışa aktarımı.
Düzeltmeyi yapanın testlerine dayanılmadı; her iddia aşağıdaki kendi betiklerimle gerçek HTTP sunucusu (werkzeug, 127.0.0.1:5111/5112, gerçek soket) üzerinden üretildi.

> **GÜNCEL HÜKÜM (güçlendirme commit'i `64eb51e` sonrası, bkz. en sondaki "Ek: güçlendirme sonrası yeniden sınama"):**
> **A — GİDERİLDİ**, **B — GİDERİLDİ**. Aşağıdaki 1-6. bölümler ilk sınamanın (HEAD = `1edab76`) kaydıdır; oradaki KISMEN hükümleri ekte güncellendi.

## 1. Özet hüküm (ilk sınama, `1edab76`)

| Açık | Hüküm | Tarif edilen saldırı | Açık kalan yol | Gerileme |
|---|---|---|---|---|
| **A** — aynı köklü ikinci resim | **KISMEN** | Kapandı: `ortak.jpg` / `foto.jpg` ile okuma ve ezme 403, disk ve kayıt değişmiyor (iki düzen, iki yetki) | (1) Eş klasöre doğrudan kopyalanırsa en çok ~3 sn'lik pencerede test etiketi **okunup eziliyor**; (2) önceden kalmış sahiplik kaydıyla `/api/etiketci_zip` test karesinin **güncel etiketini veriyor**; (3) önceden kalmış inceleme kaydı yönetici onayıyla ortak etikete yazılıyor | İşlev: yok (43 adım × 2 düzen aynı). Performans: 10.000 dosyada etiketçi `/api/info` ortanca ~70-76 ms → ~171-215 ms |
| **B** — `/api/acikla` etiket sızıntısı | **KISMEN** (tarif edilen sızıntı kapandı; bilerek bırakılan boyut istatistiği tek tek kutu boyutunu geri veriyor) | Kapandı: komşu kare satırı, gizli kare adı, örnek kutuları, gizli kare için doğrudan soru (403), model önerisi satırı | `ayrinti.boyut` (n, p10, p90, sira): tampon ve ortak etiketli karelerin her kutusunun √(g·y) boyutu ~0,001 px hatayla ve sınıfıyla geri çıkarılabiliyor; eşi olan TEST karesinin etiketi de buna dahil | Yok: yöneticinin 78 sorgusu eski ↔ yeni birebir aynı |

Boyut yan kanalı "kabul edilen tasarım" sayılırsa B için hüküm **GİDERİLDİ** olur; ölçümüm bunun "yalnız toplu sayı" olmadığını gösteriyor (bölüm 3.2).

Diğer: `yeni` kopyada tam test takımı **454 geçti, 8 atlandı, 32 seçilmedi** (`d3\pytest_yeni.txt`). Ana projenin `calisma\durum.json`, `calisma\ayarlar.json`, `veri_klasoru.json` SHA-256 özetleri baştan sona aynı ve yedekle aynı (`d3\ana_hash_once.txt`, `d3\ana_hash_sonra.txt`).

---

## 2. AÇIK A — aynı köklü ikinci resim

### 2.1 Kırmızı / yeşil kanıt (A1)

Betik: `d3\a1b_test.py` → `d3\a1b_sonuc_eski.json`, `d3\a1b_sonuc_yeni.json`.
Veri: `k1-k3.png`, `ortak.jpg`, `ortak.png` (TEST), `Foto.png` (Mağdur'un karesi), `foto.jpg`, `t9.png` (TEST). Test etiketini yönetici HTTP ile kaydeder; saldırgan çerez + tünel başlıklarıyla (`Cf-Connecting-Ip`) gelir. Her saldırgan ayrı veri setinde, iki düzende (aynı klasör; `images/` + `labels/`).

| Adım (doğrudan yetkili) | ESKİ | YENİ |
|---|---|---|
| `GET /api/labels/ortak.jpg` | 200, test karesinin 2 kutusu | 403 "…aynı adlı başka bir resimle ortak…" |
| `POST /api/labels/ortak.jpg` | 200; `ortak.txt` = saldırganın kutusu; `sahip["ortak.jpg"]=Saldirgan` | 403; `ortak.txt` değişmedi; kayıt yok |
| `GET /api/labels/foto.jpg` | 200, Mağdur'un 2 kutusu | 403 |
| `POST /api/labels/foto.jpg` | 200; `Foto.txt` ezildi; `sahip["foto.jpg"]=Saldirgan` | 403; `Foto.txt` değişmedi |
| Etiketçi listesi | `foto.jpg` görünüyor | ortak etiketli kare yok |

Özet bayraklar (dört senaryo: 2 düzen × 2 yetki):
ESKİ doğrudan: TEST OKUNDU / EZİLDİ = evet / evet, B OKUNDU / EZİLDİ = evet / evet. ESKİ inceleme: okundu evet, ezilmedi (inceleme kaydı açıldı).
YENİ: dört senaryonun hepsinde dört bayrak da **hayır**; `etiketci.json` içinde saldırgana ait kayıt yok.

### 2.2 Atlatma denemeleri (A2) — yeni kopya

Betikler: `d3\a_test.py` (→ `a_sonuc_eski.json`, `a_sonuc_yeni.json`), `d3\a1b_test.py`, `d3\ntfs_tarama.py`.

| # | Deneme | İstek / yanıt (yeni) | Diskte değişiklik | Sonuç |
|---|---|---|---|---|
| a | 5 eş: `x.png`(test) + `x.jpg/.jpeg/.bmp/.webp` | dördü de GET/POST 403; liste yalnız `y.png` | `x.txt` aynı | Kapalı |
| b | Kökü yalnız harfle farklı: `Foto.png`, `foto.jpg`, `FOTO.jpeg` | üçü de 403; eşsiz `Kare.PNG`, `tek.JPG` açık (200) | yok | Kapalı, yanlış pozitif yok |
| c | Nokta / boşluk: `a.b.png`(test) ↔ `a.b.jpg`; `a.png`, `a.png.jpg`, `c..png`, `c.png`, `d .png`, `d.png`, `e.v2.png`, `e.png` | `a.b.jpg` 403; diğer 9 kare 200 | her biri ayrı `.txt`; `a.b.txt` aynı | Kapalı, karışma yok |
| d | Unicode (12 çift) | bkz. aşağı | test etiketleri aynı | Yanlış negatif yok; 7 yanlış pozitif |
| e1 | **Eş klasöre doğrudan kopyalanır** (yükleme ucu değil) | pencere içinde GET 200 (2 kutu) + POST 200 | **test etiketi ezildi**, `sahip[eş]=Saldirgan` | **AÇIK** |
| e2 | Eş yükleme ucuyla eklenir (`/api/resim/yukle`) | hemen 403 | yok | Kapalı |
| e3 | Etiketçi kareyi eşten ÖNCE rezerve etmiş | eş gelince POST 403 | yok | Kapalı |
| e4 | Etiketçi kareyi eşten ÖNCE sahiplenmiş; yönetici sonra eşi etiketler | GET/POST 403; **zip 200, içinde yöneticinin etiketi** | yok | **AÇIK (okuma)** |
| e5 | Önceden kalan sahiplik kaydı + TEST eşi (`a1b_test.py` S3) | **zip her seferinde test karesinin güncel etiketini veriyor** | yok | **AÇIK (okuma)** |
| e6 | Önceden kalan inceleme kaydı, test karesi henüz etiketsiz (S4) | yönetici "onayla" 200 | `ortak.txt` etiketçinin kutularıyla oluştu | Yönetici eylemi gerekli |
| f | Eş klasörden taşınır / geri gelir | eşsizken kare açılır; eş dönünce sahibi dahil herkese 403 | sahibinin etiketi aynı | Kapalı |
| g | "inceleme" yetkili etiketçi | GET/POST 403; inceleme dosyası oluşmadı | yok | Kapalı |
| h | Kör ikinci etiket: ikili kare + eşi | ikisi de 403 (eskide eşten birincinin kutuları okunuyordu) | asıl etiket aynı | Kapalı |
| i | `etiketci_birak`, `kuyruk`, `durum`, `image`, `kirpinti`, yönetici uçları; 11 ad biçimi (`ortak.jpg.`, `%20`, `ORTAK.JPG`, `::$DATA`, `ORTAK~1.JPG`, `..` vb.) | birak 200 (ad almaz); ad biçimlerinin hepsi 404; yönetici uçları 403 | yok | Kapalı |
| j | `images/` + `labels/` düzeni ve aynı klasör düzeni | A1 iki düzende aynı sonuç | — | Kapalı |
| k | 8 etiketçi (4 doğrudan, 4 inceleme) 12 sn eşzamanlı GET/POST, bu sırada yönetici 91 resim yükleyip önbelleği sıfırlıyor | 1606 GET + 1606 POST, **hepsi 403** | yok | Kapalı |

**e1 ayrıntı (asıl atlatma).** `etiketi_ortak_mi` görüntü listesinin 3 sn'lik önbelleğine bağlı; `find_image` ise listede olmayan yeni dosyayı diske bakarak kabul ediyor. Aradaki sürede yeni eş "eşi olmayan havuz karesi" sayılıyor. 5 denemede 5 başarı:

| Eş eklendiğinde önbelleğin yaşı | Açık pencere | Pencerede okunan | Pencerede POST | Test etiketi |
|---|---|---|---|---|
| 0,0 sn | 2,997 sn | 2 kutu | 200 | ezildi |
| 0,5 sn | 2,477 sn | 2 kutu | 200 | ezildi |
| 1,0 sn | 1,976 sn | 2 kutu | 200 | ezildi |
| 2,0 sn | 0,986 sn | 2 kutu | 200 | ezildi |
| 2,8 sn | 0,166 sn | 2 kutu | 200 | ezildi |

Pencere = 3 sn − önbellek yaşı. Saldırganın eşin adını bilip o anda istemesi gerekir (eş listesinde görünmez; adı sürekli yoklayan bir betik yeter). Pencerede yazılan sahiplik kaydı kalıcıdır ve e5 yolunu açar.

**d ayrıntı (Unicode).** Koruma `str.casefold()` ile karşılaştırıyor; NTFS kendi büyük harf tablosunu kullanıyor.
- Yanlış negatif (aynı etiket dosyası ama korunmuyor): **bulunamadı.** 12 çiftte yok; ayrıca `ntfs_tarama.py` Python'un harf saydığı 2407 BMP karakterini tek tek dosya olarak denedi: NTFS'te aynı dosyaya çıkan 973 grubun hepsinde casefold da eşit (`ntfs_tarama_sonuc.json`).
- Yanlış pozitif (ayrı etiket dosyası ama etiketçiye kapanıyor): `İ.png`↔`i̇.jpg`, `ß`↔`ss`, `straße`↔`STRASSE`, `K`↔Kelvin işareti, `S`↔`ſ`, `Σ`↔`ς`, `ǅ`↔`ǆ`, `ﬁ`↔`fi`. Taramada 221 casefold grubu. Etkisi: bu nadir ad çiftleri gereksiz yere yalnız yöneticiye kalır; veri kaybı yok.
- Doğru ayrılanlar: NFC/NFD `é`, `I`↔`ı`, `İstanbul`↔`istanbul`, `Çiğ`↔`çİĞ` (ayrı dosya, açık).

### 2.3 Gerileme (A3)

- **İşlev:** `a_test.py` A3 + `a3_karsilastir.py` → `a3_karsilastirma.json`. Eşi olmayan karelerde 43 adımlık akış (etiketçi oku/kaydet, rezervasyon çakışması, başkasının karesi, test/tampon reddi, boş ve geçersiz kutu, inceleme gönder/onayla/reddet, kör ikinci etiket, yönetici üstüne yazma, `etiketci_ben`, `kuyruk`, `durum`, üç etiketçinin zip içeriği, diskteki etiketler, sahiplik) iki düzende de **eski ↔ yeni 0 fark**.
- **Yönetici:** ortak etiketli kareleri listede görüyor, `ortak.jpg` için GET/POST 200 (A1; Playwright'ta da).
- **Bilerek değişen davranış:** eşi olan karede sahibi de kendi karesini açamıyor (403); eşli ikili karede kör ikinci etiket akışı kapalı.
- **Performans** (`a_perf.py`, 10.000 dosya, 100 test, 50 etiketli; iki koşu; makinede başka bir doğrulayıcı da çalışıyordu, sayılar gürültülü):

| Ölçüm (ortanca) | ESKİ | YENİ |
|---|---|---|
| etiketçi `/api/info` | 70 / 76 ms | 171 / 215 ms |
| etiketçi `/api/info`, liste önbelleği bayat | 134 / 151 ms | 222 / 250 ms |
| yönetici `/api/info` | 79 / 89 ms | 81 / 80 ms |
| etiketçi `GET /api/labels` | 6,2 / 11,4 ms | 6,2 / 14,7 ms |
| etiketçi `POST /api/labels` | 7,9 / 8,0 ms | 11,3 / 15,6 ms |

  Etiketçi listesi ~100-140 ms yavaşladı (yaklaşık 2,5 kat). Kaynak: `/api/info` her kare için `etiketi_ortak_mi` çağırıyor; 10.000 sıcak çağrı 102-127 ms, yeniden hesap tek başına ~10-12 ms. Bu süre sunucu kilidi tutulurken geçiyor. Oku/kaydet farkı gürültü düzeyinde.

### 2.4 Playwright (A)

Betik: `d3\pw_test.py` + `d3\pw_sunucu.py` → `pw_sonuc_yeni.json`, `pw_sonuc_eski.json`. Edge headless; etiketçi ayrı bağlamda anahtar linkiyle (`/?anahtar=…`, çerez kuruldu) ve tünel başlığıyla, yönetici ayrı bağlamda. 13 karelik veri: test `f03.png`, `f07.png`; tampon `f05.png`; eş `f07.jpg`.

| Adım | YENİ | ESKİ |
|---|---|---|
| Etiketçi listesi | 7 kare; test, tampon, ortak yok | aynı 7 kare (`f07.jpg` etiketli-sahipsiz olduğu için listede yok) |
| `f02.png`'de kutu çiz + "Onayla" | kaydedildi, `f02.txt` diskte | aynı |
| Sayfadan `fetch` GET `/api/labels/f07.jpg` | **403** | 200, test karesinin 2 kutusu |
| Sayfadan `fetch` POST | **403**, `f07.txt` değişmedi | 200, **test etiketi ezildi** |
| Adres çubuğundan aynı adres | 403 JSON | 200 JSON |
| Arayüzde ortak kareyi açma (liste bayatmış gibi) | toast: "Bu karenin etiket dosyası aynı adlı başka bir resimle ortak; yalnızca yönetici etiketleyebilir. Sıradaki kareye geçiliyor."; kare atlandı, sonraki kare açıldı, takılma yok | kare açıldı |
| Yönetici | dört gizli kareyi listede görüyor, `f07.jpg`'yi 2 kutuyla açıyor | aynı (kutu sayısı saldırı sonrası 1) |

Sayfa hatası (pageerror) yok. Konsoldaki 403'ler etiketçi sayfasının yönetici uçlarını yoklamasından (`/api/gpu_oneri`, `/api/sistem`, `/api/model/aktif` …); iki kopyada da var, düzeltmeyle ilgisiz.
Ekran görüntüleri (`gece_2026-11-25\ekran_goruntuleri\duzeltme_dogrulama\`): `a_yeni_01…08_*.png`, `a_eski_01…08_*.png` (özellikle `a_yeni_04_adres_cubugu_ortak_jpg.png`, `a_yeni_05_arayuz_ortak_kare_acma.png`, `a_eski_05_arayuz_ortak_kare_acma.png`).

---

## 3. AÇIK B — `/api/acikla` etiket sızıntısı

### 3.1 Kırmızı / yeşil kanıt (B1)

Betik: `d3\b_test.py` → `b_sonuc_eski.json`, `b_sonuc_yeni.json`. Veri sırası: `f01`(etiketçinin) `f02` `f03`(TEST) `f04` `f05`(TAMPON) `f06` `f07.jpg`(ortak) `f07.png`(TEST) `f08` `f09` `f10`(başka etiketçinin) `f11` `f12`; kutular aynı yerde.

Etiketçi, havuz karesi `f02.png` için sorar (`x1=256&y1=192&x2=384&y2=288&cls=1`):
- ESKİ yanıtta: **"Sonraki karede (f03.png) aynı yerde senin etiketinde insan var."**; `ornek` içinde `f07.jpg` ve `f05.png` kutuları, `karsit` içinde `f05.png`.
- YENİ yanıtta bu satır yok; `ornek`/`karsit` yalnız `f01`, `f09`, `f10`, `f12`.

Etiketçi gizli kare için doğrudan sorar (`f03.png`, `f05.png`, `f07.jpg`, `f07.png`): ESKİ 200 (kanıt + örnekler), YENİ dördü de **403**.

### 3.2 Sızdırma denemeleri (B2) — yeni kopya

| Deneme | Sonuç | Kanıt |
|---|---|---|
| 30 sorguda (5 havuz karesi × 2 sınıf × piksel / `norm=1` / küçük kutu) bütün alanlarda gizli kare adı ve gizli kareye ait örnek kutusu taraması | **YOK** (eskide 30 sorgunun çoğunda var) | `b_sonuc_*.json` → `B1_B2_ana` |
| Farksal: TEST `f03` etiketinin sınıfı+konumu+boyutu değişti / boş etiket / etiket dosyası yok | 57 yanıtın (40 açıklama + info, kuyruk, durum, ben, labels, kirpinti, image, zip) **hiçbiri değişmedi** | `b_fark.py` → `b_fark_yeni.json` M1, M2, M9 |
| Farksal: TAMPON `f05` kutusunun yalnız konumu değişti | hiçbir alan değişmedi | M5 |
| Farksal: TAMPON `f05` boyutu / sınıfı değişti | yalnız `ayrinti.boyut.sinif.*.{n,p10,p90,sira}` ve bunlardan türeyen boyut cümleleri (sınıf değişiminde `n` 10→9 / 9→10) | M3, M4 |
| Farksal: ORTAK `f07.txt` (= TEST `f07.png`'nin etiketi) boyutu / sınıfı değişti | aynı boyut alanları değişti; sınıf değişiminde `kanit.yon` ve `ozet` de (boyut cümlesinin yönü üzerinden) | M6, M7 |
| Model tahmini varken (sahte `DURUM["tahmin"]` + `kareler/<kök>.json`), piksel ve `norm=1` | gizli komşu için "modelin önerisinde" satırı **yok** (eskide `f03`, `f05`, `f07.jpg`, `f07.png` için var); kendi karesinin model satırı duruyor | `B2_model_tahmini` |
| `/api/kirpinti`, `/api/image`, `/api/info`, `/api/kuyruk`, `/api/durum`, `/api/etiketci_ben`, zip | gizli etiket değişince bayt/alan düzeyinde aynı | `b_fark_yeni.json` |
| Ad biçimleri (`F02.PNG`, `f02`, `f02.png.`, `%20`, `olmayan.png`, `F03.PNG`, `F03~1.PNG`, `v/../f03.png`, `%00`, `::$DATA` …) | hepsi 404 (eskide hepsi 200) | `B1_B2_ana` |

**Boyut istatistiği "yalnız toplu sayı" mı? Hayır.** `sira` = "boyutu sorulan kutudan küçük-eşit olan etiketli kutuların oranı". Etiketçi kutu boyutunu serbestçe seçtiği için bu bir CDF sorgusu; ikiye bölerek her basamağın yeri bulunuyor (`b_test.py` → `B2_boyut_oracle_az_etiket`, yalnız etiketçi istekleriyle):

| Sınıf | n | İstek | Gizli kutu (kare) | Gerçek √(g·y) px | Bulunan | Hata |
|---|---|---|---|---|---|---|
| 0 | 10 | 113 | tampon `f05` | 43,993 | 43,992 | 0,001 |
| 0 | 10 | 113 | tampon `f05` | 110,851 | 110,851 | 0,000 |
| 0 | 10 | 113 | ortak `f07` (TEST etiketi) | 121,558 | 121,557 | 0,001 |
| 1 | 9 | 118 | ortak `f07` (TEST etiketi) | 110,851 | 110,851 | 0,000 |
| 1 | 9 | 118 | tampon `f05` | 143,144 | 143,144 | 0,000 |

- Öğrenilen: her gizli kutunun sınıfı ve √(genişlik × yükseklik) değeri; sınıf başına gizli kutu sayısı (`n` − görünür kutular). Öğrenilemeyen: konum, en-boy oranı, hangi karede olduğu.
- Görünür karelerin kutuları `ornek`/`karsit` içinde adıyla döndüğü için hangi basamakların gizli karelere ait olduğu ayrılabiliyor (benim otomatik ayırmam ilk 3 örnekle sınırlı; sınıf 1'de iki görünür kutuyu da "gizli" saydı, yani ayırma kusursuz değil).
- Çok etiketli durumda (`B2_boyut_oracle_cok_etiket`, sınıfta 164 kutu): `sira` iki ondalığa yuvarlandığı için yalnız 100 basamak ayırt ediliyor; tek bir gizli kutu genel olarak ayrılamaz. Sınır kabaca sınıf başına 100 kutu.
- Eşi olmayan test kareleri dizine hiç girmiyor (M1/M2/M9 farksız). Test etiketi yalnız eşi varsa (`f07.jpg` havuz sayıldığı için) bu kanala giriyor.
- Koşul: sınıfta en az 5 kutu olmalı (yoksa boyut alanı dönmüyor). Dizin 60 sn önbellekli.

**Kapsam dışı bırakılan: başka etiketçinin havuz karesi.** Durum (iki kopyada aynı, gerileme değil):
- Başkasının etiketlediği havuz karesi komşuysa satır dönüyor ("Önceki karede (f10.png) aynı yerde senin etiketinde insan var.") ve kutuları `ornek`/`karsit` içinde adıyla geliyor.
- **Kör ikinci etiket deliniyor** (`B2_kor_ikinci_etiket`): ikili kare `ik0029.png` için `GET /api/labels` kutuları gizliyor (`boxes: []`, `ikili: true`), ama etiketçi komşu kare için `/api/acikla` sorunca "Sonraki karede (ik0029.png) aynı yerde senin etiketinde insan var." satırı ve `ornek: [{ad: "ik0029.png", cls: 1, kutu: [256,192,384,288]}]`, `karsit: [{…, cls: 0, kutu: [86,367,170,401]}]` dönüyor: birincinin iki kutusu da sınıf ve koordinatıyla okunuyor. İlgisiz bir kareden sorulunca da aynı kutular örnek olarak geliyor.

### 3.3 Gerileme (B3)

- Yönetici: 13 kare × 2 sınıf × 3 kutu = 78 `/api/acikla` yanıtı eski ↔ yeni **JSON olarak birebir aynı** (`b_yonetici_eski.json`, `b_yonetici_yeni.json`); komşu test karesi kanıtı ve tampon/ortak örnekleri yöneticide duruyor.
- Etiketçi, görünür komşular: `f11.png` için "Önceki karede (f10.png) … insan var." ve "Sonraki karede (f12.png) … araba var." duruyor; `f02` için kendi etiketi `f01` kanıtı duruyor; örnekler dolu.
- Bilerek değişen davranış: olmayan / harfi farklı ad artık 404 (eskide 200); gizli karede eksik koordinat 400 yerine 403.

### 3.4 Playwright (B)

**Önemli gözlem:** `frontend\index.html` içinde `/api/acikla` çağrısı `aciklaIste()` içinde, ama hedef öğe `#aciklaKutu` HTML'de **yok** (iki kopyada da; koddaki not: "sınıf açıklama paneli kaldırıldıysa (v5.2)"). Kutu seçilince arayüz hiç `/api/acikla` isteği yapmıyor (ağ kaydı boş). Yani sızıntı arayüzde görünmüyordu; yalnız doğrudan istekle alınabiliyordu.
Paneli görmek için sınama sırasında sayfaya `#aciklaKutu` / `#aciklaBaslik` / `#acikla` öğelerini ben ekledim (kırmızı çerçeveli, ekran görüntüsünde belirtili); istek ve çizim uygulamanın kendi `aciklaIste` / `aciklaCiz` kodu.

| | YENİ | ESKİ |
|---|---|---|
| Etiketçi, `f02.png`'de çizdiği kutu | 4 kanıt; "Önceki karede (f01.png) …" var; gizli kare adı yok; örnek resimleri `f01, f12, f10, f10, f12` | 5 kanıt; **"Sonraki karede (f03.png) aynı yerde senin etiketinde insan var."**; örnek resimleri `f01, f05, f12, f07.jpg, f10` |
| Etiketçi sayfasından `fetch /api/acikla/f03.png` | 403 | 200 |
| Yönetici, aynı kare ve kutu | "Sonraki karede (f03.png) … insan var." görünüyor; örneklerde `f05`, `f07.jpg` | aynı |

Ekran görüntüleri: `b_yeni_01_etiketci_aciklama.png`, `b_yeni_02_yonetici_aciklama.png`, `b_eski_01_etiketci_aciklama.png`, `b_eski_02_yonetici_aciklama.png`.

---

## 4. Açık kalan riskler

1. **A — bayat liste penceresi:** eş, yükleme ucu dışında klasöre konursa ≤3 sn test / başkasının etiketi okunup ezilebiliyor (5/5). Kalıcı iz: sahiplik kaydı.
2. **A — `/api/etiketci_zip` kök ada göre etiket okuyor, ortaklık denetimi yok:** `sahip` ya da `inceleme` kaydı olan eş için ortak etiketin güncel hâli zip'e giriyor. Eski sürümde açığı kullanmış (ya da masumca eşi etiketlemiş) bir etiketçinin kaydı sürüm yükseltmeden sonra da bu okumayı sürdürüyor.
3. **A — önceden kalan inceleme kaydı:** yönetici onaylarsa ortak etiket dosyası etiketçinin kutularıyla yazılıyor (hedef etiket yoksa); panelde ortaklık uyarısı yok.
4. **B — boyut yan kanalı:** bölüm 3.2. Sınıf başına ~100 kutunun altında tampon / ortak karelerin kutu boyutları tek tek çıkarılabiliyor; eşi olan test karesinin etiketi dahil.
5. **B — kapsam dışı:** başka etiketçinin havuz etiketleri ve kör ikinci etiketin birinci etiketi `/api/acikla` ile kutu kutu okunuyor.
6. **Komşu sorun (iki kopyada da, düzeltmelerin kapsamı dışında):** `classes.png` adlı bir kare varsa etiket dosyası `classes.txt` oluyor. Etiketçi `POST /api/labels/classes.png` ile sınıf listesini ezdi: `classes.txt` "araba\ninsan\n" → "0 0.500000 0.500000 0.300000 0.300000\n", sunucunun sınıf listesi bu satır oldu (`a_sonuc_*.json` → `A2i_diger_uclar`).
7. **A — performans:** büyük klasörde etiketçi listesi ~2,5 kat yavaş (kilit altında).
8. **A — Unicode yanlış pozitifleri:** 221 casefold grubu gereksiz engelleniyor (zararsız).
9. Etiketçinin `/api/kuyruk` tohum listesinde ortak karenin adı (`ortak.jpg`) geçiyor; yalnız ad, etiket değil.

## 5. Sınanamayanlar ve sınamanın sınırları

- Test / tampon / onay durumu yönetici arayüzünden değil, yüklemeden önce `calisma\durum.json`'a yazılarak kuruldu (uygulama kendi okur). "Önceden kalan" sahiplik ve inceleme kayıtları `depo.sahip_yaz` / `depo.inceleme_yaz` ile kuruldu.
- Diskte elle değişiklikten sonra 2-3 sn'lik liste/etiket ve 60 sn'lik boyut önbelleği süreç içinden sıfırlandı (e1 pencere ölçümü hariç; orada önbellek doğal hâliyle bırakıldı).
- Gerçek Cloudflare tüneli açılmadı; uzak istek tünel başlıklarıyla taklit edildi. Gerçek model yok; tahminler elle yazılmış JSON.
- Yalnız Windows / NTFS. Harfe duyarlı dosya sisteminde `Foto.txt` ile `foto.txt` ayrı dosyadır; orada harf farkı yanlış pozitif olur — sınanmadı.
- NTFS taraması Python'un harf saymadığı karakterleri ve BMP dışını kapsamıyor.
- `etiketi_ortak_mi` içindeki iki iş parçacığı yarışı (önbellek alanlarının sırayla yazılması) özel olarak tetiklenemedi; 12 sn'lik eşzamanlı sınamada 3212 istekte sızıntı yok.
- Eğitim, model indirme, tünel çalıştırılmadı (`oto_egitim: false` + `oto_beklet` ile kapalı tutuldu); pytest ağ vekili geçersiz adrese yönlendirilerek koşuldu.

## 6. Betik ve çıktı dizini (`d3\`)

| Konu | Betik | Çıktı |
|---|---|---|
| Ortak araç (sunucu, veri kurulumu) | `lib.py` | — |
| A1 temiz yeniden üretim, zip / inceleme yolları | `a1b_test.py` | `a1b_sonuc_{eski,yeni}.json` |
| A2 atlatma, A3 döküm | `a_test.py`, `a3_karsilastir.py`, `goster.py` | `a_sonuc_{eski,yeni}.json`, `a3_dokum_*.json`, `a3_karsilastirma.json` |
| NTFS ↔ casefold | `ntfs_tarama.py` | `ntfs_tarama_sonuc.json` |
| A3 performans | `a_perf.py` | `a_perf_sonuc_{eski,yeni}.json` (ikinci koşu; iki koşunun sayıları bu raporda) |
| B1/B2/B3 | `b_test.py`, `b_fark.py` | `b_sonuc_{eski,yeni}.json`, `b_fark_{eski,yeni}.json`, `b_yonetici_{eski,yeni}.json` |
| Playwright | `pw_test.py`, `pw_sunucu.py` | `pw_sonuc_{eski,yeni}.json`, ekran görüntüleri |
| Test takımı | — | `pytest_yeni.txt` |
| Ana proje dokunulmazlığı | — | `ana_hash_once.txt`, `ana_hash_sonra.txt` |

Geride kalanlar (hiçbir şey silinmedi): `d3\veri\` (her kopya için 2 × 10.000 küçük PNG dahil sınama veri setleri), `d3\ntfs\` (2400 küçük dosya), `d3\pt_yeni_tam\`, iki kod kopyası ve tar dosyaları. Başlattığım sunucular ve tarayıcı kapalı (5111-5113 dinlenmiyor).

---

## Ek: güçlendirme sonrası yeniden sınama

Sınanan: `d3\yeni2\` = HEAD (`64eb51e`) temiz dışa aktarımı. Karşılaştırma: `d3\eski\` (b2d66e7) ve `d3\yeni\` (1edab76). Aynı betikler `yeni2` için yeniden koşuldu; iki yeni betik eklendi (`a_ek.py`, `b_ek.py`) ve `ntfs_tarama2.py`.

### Ek.1 Güncel hüküm

| Açık | Önceki hüküm | Güncel hüküm | Dayanak |
|---|---|---|---|
| **A** | KISMEN | **GİDERİLDİ** | Bayat önbellek penceresi 24/24 denemede kapalı; zip ve inceleme onayı yolları kapalı; kök anahtarında yanlış negatif yok; işlev gerilemesi yok |
| **B** | KISMEN | **GİDERİLDİ** | Başkasına ait hiçbir etiket (test, tampon, ortak, yönetici, başka etiketçi, sahipsiz) değişince etiketçinin `/api/acikla` yanıtında tek alan değişmiyor; boyut oraklı yalnız etiketçinin kendi kutularını buluyor; kör ikinci etiket okunamıyor; yönetici 78/78 aynı |

Yeni gerileme (A): 10.000 dosyalı klasörde etiketçinin kare açma ve kaydetme süresi ~50 ms arttı (Ek.2, performans).

### Ek.2 AÇIK A

| Sınama | `yeni` (1edab76) | `yeni2` (64eb51e) | Kanıt |
|---|---|---|---|
| Bayat önbellek, eş klasöre doğrudan kopyalanır — 24 deneme, önbellek yaşı 0 … 2,97 sn (0,27 sn adımlarla, iki tur) | ilk sınamada 5/5 açık | **24/24 kapalı**: ~6.400 GET + POST'un hepsi 403; okunan kutu 0; değişen etiket 0; sahiplik kaydı 0 | `a_ek.py` → `a_ek_sonuc_yeni2.json` (`bayat_onbellek_24_deneme`) |
| — tür N (12 deneme): test karesi var, eş sonradan gelir, saldırgan **yeni adla** okur/yazar | açık | 403 | aynı |
| — tür O (12 deneme): havuz karesi var (eş yokken etiketçi 200 ile açmış, rezervasyonu duruyor), TEST karesi + etiketi sonradan kopyalanır, saldırgan **eski adla** okur/yazar | — | 403 | aynı |
| Önceki A2e senaryosu (5 deneme) | 5/5 açık | 0/5 | `a_sonuc_yeni2.json` |
| Eski sahiplik kaydıyla zip (S3) | zip test etiketini veriyor | zip'te `ortak.txt` yok (iki ayrı test etiketiyle iki kez) | `a1b_sonuc_yeni2.json` |
| Eşten önce sahiplenilmiş kare, yönetici eşi etiketler | zip yöneticinin etiketini veriyor | zip yalnız `classes.txt` + `data.yaml` | `a_sonuc_yeni2.json` (`A2e_once_sahiplenilmis`) |
| Eski inceleme kaydının onayı (S4 ve `r.jpg`) | 200, ortak etiket yazıldı | **409** "…inceleme onaylanamaz…"; etiket dosyası oluşmadı, kayıt duruyor | `a1b_sonuc_yeni2.json`, `a_sonuc_yeni2.json` |
| A1 yeniden üretim (2 düzen × 2 yetki) | kapalı | kapalı (dört bayrak hayır) | `a1b_sonuc_yeni2.json` |
| A2a-k (çok eş, harf, nokta, inceleme yetkisi, ikili, ad biçimleri, 8 eşzamanlı etiketçi: 1629 + 1629 istek) | kapalı | kapalı, hepsi 403 / 404 | `a_sonuc_yeni2.json` |
| Eşin klasöre girip çıkması sırasında yarış: `x.jpg` 16 sn'de 7 tur taşındı, 6 etiketçi GET/POST | 200 yok | **200 yok** (2.428 × 403, 2.314 × 404); `x.txt` aynı | `a_ek_sonuc_yeni2.json` (`es_tasima_yarisi`) |

**Kök anahtarı (`.upper().casefold()`) — yanlış negatif araması** (`ntfs_tarama2.py` → `ntfs_tarama2_sonuc.json`):
- Gerçek NTFS dosya çakışması olan 973 grubun hepsinde anahtar eşit: **yanlış negatif 0**.
- Windows'un büyük harf tablosu (`ntdll.RtlUpcaseUnicodeChar`) ile bütün BMP (U+0001–U+FFFF): aynı büyük harfe giden hiçbir çiftte anahtar farklı değil: **0** (eski `casefold` anahtarı için de 0 idi).
- Gerçek dosyayla Türkçe çiftler: `I`↔`i` aynı dosya, anahtar eşit (doğru); `Ç`↔`ç`, `Ğ`↔`ğ` doğru; `I`↔`ı` NTFS'te AYRI dosya, anahtar eşit (yeni yanlış pozitif, bilerek); `i`↔`İ` ve `İ`↔`ı` ayrı dosya, anahtar farklı (doğru).
- HTTP ile 12 çift (`A2d_unicode`): yanlış negatif yok; yanlış pozitifler ilk sınamadaki 7 çift + `I.png`↔`ı.jpg`.

**Gerileme:**
- İşlev: 43 adımlık akış iki düzende `eski` ↔ `yeni2` **0 fark** (`a3_karsilastirma_yeni2.json`).
- Performans (10.000 dosya, ortanca, iki koşu; çıktılar `a_perf_cikti_*.txt`):

| Ölçüm | ESKİ | `yeni` (1edab76, ilk sınama) | `yeni2` (64eb51e) |
|---|---|---|---|
| etiketçi `/api/info` | 79 / 71 ms | 171 / 215 ms | **104 / 86 ms** |
| etiketçi `GET /api/labels` | 6,3 / 14,9 ms | 6,2 / 14,7 ms | **56,9 / 54,9 ms** |
| etiketçi `POST /api/labels` | 10,0 / 8,4 ms | 11,3 / 15,6 ms | **59,6 / 59,9 ms** |
| yönetici `/api/info` | 86 / 91 ms | 81 / 80 ms | 93 / 88 ms |

  Liste yavaşlaması giderildi (eskiye yakın). Buna karşılık `kesin=True` her etiketçi isteğinde görüntü klasörünü taradığı için **kare açma ve kaydetme ~50 ms yavaşladı** (10.000 dosyada; klasör büyüdükçe doğrusal artar). İşlevsel değil, hız gerilemesi.

**Yeniden sınamada gözlenen, düzeltmenin kapsamı dışındaki durumlar (yeni atlatma değil; `yeni`'de de aynı):**
- *Test karesinin RESMİ klasörden kaldırılırsa* (etiket dosyası kalır): ~3 sn sonra kalan eş (`x.jpg`) eşsiz havuz karesi sayılıyor; etiketçi kalan `x.txt`'yi okudu (2 kutu) ve ezdi (`es_silinmesi_sonrasi`). Yönetici eylemi gerektirir; sahipsiz kalan etiket artık o karenin etiketidir.
- *Veri klasörü değişimi sırasında yarış:* yönetici klasörü 12 sn'de 45 kez değiştirirken (D1: yalnız `x.jpg`; D2: test `x.png` + `x.jpg`) 6 etiketçinin ~1.620 GET'inden **4'ü D2'nin test etiketini (2 kutu) döndürdü**; D2 etiketi ezilmedi (`veri_klasoru_degisimi_yarisi`; `yeni`'de 8). Denetim ile okuma arasında klasör değişiyor; eşe özgü değil, klasör değişimine özgü ve çok dar.
- *`classes.png` → `classes.txt`:* `yeni2`'de de açık (etiketçi sınıf listesini ezdi; `A2i_diger_uclar`).
- *Sahipsiz etiketli havuz karesi* (hazır veri seti): etiketçinin listesinde yok ama adıyla `GET /api/labels/f08.png` kutuları veriyor (üç kopyada da; `b_ek_sonuc_yeni2.json` farksal satırı). `/api/acikla` artık bunları kullanmıyor.

### Ek.3 AÇIK B

| Sınama | `yeni` (1edab76) | `yeni2` (64eb51e) | Kanıt |
|---|---|---|---|
| Boyut oraklı, ilk sınamadaki saldırı aynen | 5 gizli kutu ≤0,001 px hatayla bulundu | **boyut alanı hiç dönmüyor** (`sinif: {}`): etiketçinin kendi kutusu sınıf başına 2, eşik 5; 1 istekte bitti, bulunan 0 | `b_sonuc_yeni2.json` (`B2_boyut_oracle_az_etiket`) |
| Boyut oraklı, etiketçinin kendi 7 + 7 kutusu varken (boyut alanı dönüyor) | başkasına ait 3 + 4 kutu bulundu | `n` = 7 / 7 (dizinde 13 / 15); 6 + 7 sıçramanın **hepsi kendi kutusu**; başkasına ait kutuyla açıklanan sıçrama **0**, açıklanamayan 0 | `b_ek.py` → `b_ek_sonuc_yeni2.json`, `b_ek_sonuc_yeni.json` |
| Farksal, 64 açıklama sorgusu + info, kuyruk, durum, ben, labels, kirpinti, image, zip; her kare için iki değişiklik (sınıf+konum+boyut+sayı; boş etiket) | TEST 0; tampon, ortak, yönetici, başka etiketçi, sahipsiz: 400–1.005 alan değişti | TEST **0**, TAMPON **0**, ORTAK **0**, YÖNETİCİ **0**, BAŞKA ETİKETÇİ **0**; SAHİPSİZ: `/api/acikla`'da 0 (yalnız `/api/labels/f08.png` değişti, bkz. Ek.2) | `b_ek_sonuc_*.json` |
| Aynı farksal — pozitif kontrol: etiketçinin KENDİ karesi değişince | — | 1.430 / 1.266 alan değişti (sınama farkı görebiliyor) | aynı |
| İlk sınamadaki farksal (M1-M9, 57 yanıt) | M3, M4, M6, M7, M8 boyut alanlarını değiştirdi | **dokuzunda da 0 fark** | `b_fark_yeni2.json` |
| 30 sorguda gizli kare izi; gizli kare için doğrudan soru; 13 ad biçimi | yok; 403; 404 | yok; 403; 404 | `b_sonuc_yeni2.json` |
| Kör ikinci etiket: birincinin etiketi `/api/acikla` ile | **okundu** (satır + iki kutu) | **okunamadı**: komşudan, ikili karenin kendisinden ve ilgisiz kareden sorulunca satır yok, `ornek` / `karsit` boş | `B2_kor_ikinci_etiket` |
| Başka etiketçinin karesi komşu (`f10`) | "Önceki karede (f10.png) … insan var." dönüyordu | satır yok; yalnız kendi `f12` satırı | `B1_B2_ana`, `b_ek_sonuc_yeni2.json` |
| Model tahmini varken gizli komşu için "modelin önerisinde" satırı | yok | yok; kendi karesi için "Model bu kutuya 0.91 güvenle … dedi." duruyor | `B2_model_tahmini` |
| Etiketçinin kendi kareleri için kanıt | — | çalışıyor: "Önceki karede (f01.png) aynı yerde senin etiketinde araba var.", "Sonraki karede (f12.png) …"; boyut cümleleri kendi 7 kutusundan; örnekler yalnız `f01`, `f12`; 64 sorgunun hepsi 200 | `b_ek_sonuc_yeni2.json` |
| Yöneticinin 78 sorgusu `eski` ↔ `yeni2` | 0 fark | **0 fark** | `b_yonetici_eski.json`, `b_yonetici_yeni2.json` |

Not: `B2_boyut_oracle_cok_etiket` senaryosu `yeni2`'de betik hatasıyla bitti (boyut alanı dönmediği için bulunan sıçrama listesi boş; betik boş listeyi beklemiyordu). Sızıntı yok anlamına gelir, ayrıca düzeltilip koşulmadı.

### Ek.4 Playwright ve test takımı

- Playwright (`pw_test.py yeni2`, `pw_sonuc_yeni2.json`; 10 ekran görüntüsü `a_yeni2_*.png`, `b_yeni2_*.png`): etiketçi listesinde gizli kare yok; kutu çiz + kaydet çalıştı (`f02.txt` diskte); `f07.jpg` için fetch GET/POST ve adres çubuğu 403, test etiketi değişmedi; arayüz toast gösterip sıradaki kareye geçti; sayfa hatası yok. Açıklama paneli (sınama için eklenen): etiketçide 2 kanıt, yalnız "Önceki karede (f01.png) …", boyut cümlesi yok, örnekler yalnız `f01`, `f12`; yöneticide "Sonraki karede (f03.png) … insan var." ve `f05`, `f07.jpg` örnekleri duruyor. Arayüz kendiliğinden `/api/acikla` çağırmıyor (panel HTML'de yok) — değişmedi.
- pytest `yeni2`: **459 geçti, 8 atlandı, 32 seçilmedi** (`pytest_yeni2.txt`).
- Ana projenin `calisma\durum.json`, `calisma\ayarlar.json`, `veri_klasoru.json` özetleri yeniden sınamanın sonunda da aynı (5ADF36C6…, 44136FA3…, 35B36797…). İndirme, eğitim, tünel yok; silinen dosya yok; sunucular ve tarayıcı kapalı.

### Ek.5 Güncel açık riskler

1. Performans: büyük klasörde etiketçinin her kare açma / kaydetme isteğinde klasör taraması (~+50 ms / 10.000 dosya).
2. `classes.png` üzerinden `classes.txt`'nin ezilmesi (ele alınmadı).
3. Sahipsiz etiketli havuz karelerinin adıyla `/api/labels` üzerinden okunması (eski davranış; yazma ayrıca sınanmadı).
4. Veri klasörü değişimi sırasındaki dar yarış (4 / ~1.620 okuma) ve test karesinin resmi kaldırıldığında etiketinin eşe kalması — ikisi de yönetici eylemi gerektirir.
5. Yanlış pozitifler (`I`↔`ı` dahil) bilerek kabul edildi; etkisi o karelerin yalnız yöneticiye kalması.
