# Gece raporu — 2026-11-25

Bu rapor 24-25 Kasım 2026 gecesi ve sabahı yapılan işleri birleştirir. Ayrıntılı ajan raporları üst klasördeki
`..\gece_2026-11-25\ajan_raporlari\` altındadır; bu dosya onların özeti ve dizinidir.

**Etiketler:** *ÖLÇÜLDÜ / DOĞRULANDI* = çalıştırılıp görüldü. *KOD OKUMA* = koddan açık ama çalıştırılmadı.
*TAHMİN* = hesap ya da yorum. Bulguların hiçbiri düzeltilmedi; kaynak kodda değişiklik yok.

## 1. Önce bilmen gerekenler

1. **Klasör düzeni tamam.** Ana klasör `etiketleyicianasürüm` oldu, gereksizler `..\gereksiz\` altına taşındı, hiçbir
   dosya silinmedi. Testler taşıma öncesi ve sonrası birebir aynı.
2. **Etiketçi modunda bir kritik açık var** (bağımsız ajan gerçek sunucuda yeniden üretti): geçerli anahtarı olan
   "doğrudan" yetkili etiketçi, kare adını farklı büyük/küçük harfle yazarak (`A.PNG`, `Test.png`) başkasının ve test
   setinin etiketlerini silebiliyor. Arkadaşlarınla tünel açmadan önce düzeltilmeli (§7, K1).
3. **`pytest` gerçek tur geçmişini siliyor.** Varsayılan test koşusu projenin gerçek `calisma\durum.json` dosyasını
   boş hâliyle yeniden yazıyor. Bu gece dosya testlerden önce de boştu ve şu an yedekle aynı; veri kaybı olmadı. Ama
   gerçek tur geçmişin varken testleri çalıştırırsan silinir (§7, Y5).
4. **Bugünkü etiketçi modu kare başına 3,4 MB gönderiyor** (ÖLÇÜLDÜ). 1366×768 ve 1920×1080 pencerede her karede
   özgün dosya iniyor. 1.000 kare ≈ 3,4 GB upload. Prototipte aynı iş 0,21-0,43 MB ile yapıldı (§10).
5. **Kural ihlali:** doğrulayıcı ajan bir test betiğinde, yasak olmasına rağmen DINOv2 modelini indirdi (~88 MB,
   `C:\Users\talha\.cache\torch\hub\`). Silmedim; karar senin. Ayrıca Playwright tarayıcısı için ~210 MB indirildi
   ve eksik kaldığı için kullanılamadı (testler yüklü Edge ile yapıldı).
6. **Kullanım sınırı gece 02:13'te doldu**, 04:30'da yenilendi. Kurduğum saatlik devam görevi 8 kez başladı ama işi
   sürdürmedi (o oturumlarda ne olduğunu incelemedim; izin onayında beklemiş ya da çakışma kontrolünde çıkmış
   olabilir). Çalışma sabah 09:44'teki mesajınla devam etti. Yani "sabaha kadar kesintisiz" olmadı.

## 2. Proje özeti

YOLO nesne algılama modelleri için yerel web etiketleme aracı. Sunucu Python/Flask (17 blueprint), arayüz derleme
adımı olmayan düz HTML/CSS/JS. Kullanıcı kutuları düzeltir; yeterli kare etiketlenince YOLO ayrı süreçte eğitilir,
etiketsiz karelere ön etiket koyar ve en kararsız kareleri öne alır. Ek olarak SAHI, "neden önerdim" paneli, ısı
haritası, video etiketleme, kare çıkarma, etiketçi modu, AL Laboratuvarı ve makale atlası var. Ayrıntı:
`hafiza\01-proje-ozeti.md`.

## 3. Yapılan işlemler (sırayla)

| # | İşlem | Sonuç |
|---|---|---|
| 1 | Üç alt ajanla dosya/klasör incelemesi + import grafiği | Liste çıkarıldı, gereksiz adayları belirlendi |
| 2 | Git geri dönüş noktaları | 3 etiket (§4) |
| 3 | Test sanal ortamı `..\.venv-test` | pytest, flask, ultralytics, psutil, PyYAML, playwright, scipy kuruldu (sistem torch'u kullanılıyor) |
| 4 | Git dışı dosyaların yedeği `..\yedek_git_disi_20261125\` | 6 kök `.pt`, `weights\`, `calisma\`, `.opencode\`, ayarlar, tüm dalların git paketi (doğrulandı) |
| 5 | Taşıma öncesi testler | `testler`: 437 geçti, 2 atlandı, 32 e2e seçilmedi · `al_turnuva`: 103 geçti |
| 6 | A grubunun `..\gereksiz\` altına taşınması | 14 öğe, dosya sayıları önce/sonra eşit (§5) |
| 7 | Ana klasörün adının değiştirilmesi | `etiketleyici_v5_11_claude - Kopya` → `etiketleyicianasürüm` |
| 8 | `git worktree repair` | 5 worktree bağlantısı onarıldı, `git fsck` temiz, deney dalındaki 4 commit yerinde |
| 9 | Taşıma sonrası testler | Aynı sonuç; 439 + 103 test tek tek karşılaştırıldı, fark 0 |
| 10 | Proje hafızası `hafiza\` | 8 dosya (§6) |
| 11 | Markdown ve ajan kuralları düzenlemesi | 24 dosya (§6) |
| 12 | Teknik denetim (4 uzman ajan) + bağımsız doğrulama | §7 |
| 13 | Gerçek uygulama ve Playwright testleri | §8 |
| 14 | Performans ölçümleri | §9 |
| 15 | Online ortak etiketleme araştırması, sıkıştırma ölçümleri, 2 prototip | `ONLINE_ETIKETLEME_RAPORU.md`, §10 |
| 16 | Görsel tasarım incelemesi ve taslaklar | §11 |

## 4. Geri dönüş noktaları

| Ne | Nerede | İçerik |
|---|---|---|
| `geri-donus-20261125-master` | git etiketi → `22c7a68` | Son commit |
| `geri-donus-20261125-calisma-agaci` | git etiketi → `f565edc` | Gece başındaki kaydedilmemiş + izlenmeyen dosyalar (`.t`, `.t4` ve gitignore'dakiler hariç) |
| `geri-donus-20261125-md-oncesi` | git etiketi → `b827c1b` | Markdown düzenlemesinden hemen önceki durum (`hafiza\` dahil) |
| `..\yedek_git_disi_20261125\` | klasör, 208 MB | Git'in izlemediği model ve ayar dosyaları + `tum_dallar_ve_etiketler.bundle` |
| `..\gece_2026-11-25\gecici\tasima_kaydi.txt` | dosya | Her taşımanın kaynak → hedef kaydı |

Bir dosyayı eski hâline döndürmek için örnek: `git checkout geri-donus-20261125-md-oncesi -- claude.md`.
Commit, push ya da geçmiş değişikliği yapılmadı; yalnız etiket eklendi.

## 5. Klasör düzeni ve değişen dosyalar

**Üst klasör (`C:\Users\talha\Desktop\etiketleyiciProje`) şimdi:**

| Öğe | Ne |
|---|---|
| `etiketleyicianasürüm\` | Ana proje ve git deposu (`master`) |
| `etiketleyici_deney_20261107\` | `deney-2026-11-07` dalının çalışma kopyası (master'da olmayan 4 commit) — dokunulmadı |
| `gereksiz\` | Taşınan A grubu (437 MB) |
| `yedek_git_disi_20261125\` | Git dışı yedek |
| `.venv-test\` | Test sanal ortamı (590 MB) |
| `gece_2026-11-25\` | Bu gecenin tüm çıktıları (3,5 GB; 2,3 GB'ı `gecici\`) |

**`gereksiz\` altına taşınanlar:** `etiketleyici_deney_calistir\`, `gece-c-arka\`, iki `.zip` ve açıklama notları;
ana klasörden `gereksiz\ana\` altına: `.claude\worktrees\`, `.t\`, `.t4\`, `.pytest_cache\`, `al_turnuva\.pytest_tmp\`,
`runs\detect\val\`. B grubu (`frontend\themes\`, `mdler\al_literatur\*.log`) yerinde.

**Ana projede bu gece oluşan / değişen dosyalar:**

- Yeni: `hafiza\` (8 dosya), `ONLINE_ETIKETLEME_RAPORU.md`, `GECE_RAPORU.md`.
- Değişen (yalnız belge ve ajan ayarı; önce → sonra metinleri `markdown_01_degisiklikler.md` içinde): `AGENTS.md`,
  `claude.md`, `.claude\CLAUDE.md`, `opencode.json`, `PROGRESS.md`, `.opencode\ORKESTRA_REHBER.md`,
  `.opencode\agents\` (6 dosya), `OKUBENI.md`, `CHANGELOG.md`, `backend\README.md`, `backend\api\README.md`,
  `frontend\README.md`, `docs\README.md`, `docs\TODO.md`, `docs\TESTING.md`, `testler\README.md`, `scripts\README.md`.
- Kaynak kod (`.py`, `.js`, `.html`, `.css`), testler, etiketler, modeller: değişmedi. Gece başındaki anlık görüntüyle
  231 kod ve ayar dosyası içerik özeti üzerinden karşılaştırıldı: tek fark `opencode.json` (bilerek). Kök modeller,
  `calisma\` ve `veri_klasoru.json` yedekle birebir aynı. `D:\` altında son değişiklik tarihi 18.11.2026.

## 6. İkinci beyin, ajan düzeni ve Markdown değişiklikleri

**Hafıza (`hafiza\`):** `README.md` (dizin ve güncelleme kuralları), `01-proje-ozeti`, `02-kullanici-tercihleri`,
`03-kararlar`, `04-sorunlar-ve-nedenleri` (30 sorun), `05-denenen-yontemler` (15 deney), `06-devam-eden-isler`,
`07-ajan-calisma-duzeni`. Her madde tarih + kaynak + güven etiketi taşır: **KESİN** (senin sözün ya da açık onayın),
**BELGEDE** (bir belge yazmış), **ÇIKARIM** (ajanın yorumu). Yaklaşık 85 KESİN, 115 BELGEDE, 25 ÇIKARIM madde var.

**Erişilemeyen kaynaklar:** eski bilgisayardaki tüm Claude/Codex/OpenCode konuşmaları; bu makinede Codex ve OpenCode'da
projeye ait oturum yok. Hafıza yalnız proje belgelerine, git geçmişine, `D:\` arşivlerine ve bu gecenin oturumuna
dayanıyor. Kaynak listesi ve belgeler arası 34 çelişki: `hafiza_01_kaynak_taramasi.md`.

**Ajan düzeni:** `AGENTS.md` artık Codex, OpenCode ve Claude için ortak giriş noktası (okuma listesi, kesin sınırlar,
ajan rolleri tablosu, token kuralları, test komutu, rapor iskeleti). `claude.md` proje kod kuralları olarak kaldı;
yinelenen maddeler atıfa çevrildi. Hafıza kullanım talimatı yalnız `hafiza\README.md` içinde. Yeni ajan ya da skill
dosyası eklenmedi; mevcut 6 OpenCode ajanına "yazma alanı" ve hafıza okuma satırları eklendi.

**Çelişkiler:** 34'ün 15'i çözüldü (7 tam, 8 kısmen). Kalanlar dokunulmaması gereken dosyalarda (araştırma belgeleri,
tarihsel kayıtlar) ya da emin olunamadığı için bırakıldı.

**Dikkat:**
- `claude.md` içinde biçim temizliği yapıldı; git farkı dosyanın tamamını gösterir. Kural metni betikle
  karşılaştırılarak korundu.
- Hafızanın Codex ve OpenCode'da gerçekten yüklendiği DENENMEDİ (ikisi de bu makinede kurulu değil).
  `opencode.json` içine eklenen `instructions` alanı OpenCode'da hata verirse silinmeli.

## 7. Teknik denetim: tespit edilen hatalar

Dört uzman ajan toplam 89 bulgu yazdı. Kritik ve yüksek 22 bulguyu bağımsız bir ajan yeniden sınadı:
**16 doğrulandı, 6 kısmen doğrulandı, 0 çürütüldü.** Aşağıdaki önem dereceleri doğrulayıcının önerdiği derecelerdir.
Orta ve düşük bulgular yeniden sınanmadı; onlar için ilgili denetim raporuna bak.

### Kritik

| No | Bulgu | Kanıt | Durum |
|---|---|---|---|
| K1 | "Doğrudan" yetkili etiketçi, kare adını farklı büyük/küçük harfle yazarak sahiplik ve test seti korumasını atlıyor; başkasının ve test setinin etiketlerini siliyor, test kutularını okuyor. Windows'a özgü; geçerli etiketçi anahtarı gerekir. | `backend/depolama/goruntuler.py:32-40`, `backend/servisler/etiketleme.py:49-72` | DOĞRULANDI (gerçek sunucu) |

### Yüksek

| No | Bulgu | Kanıt | Durum |
|---|---|---|---|
| Y1 | Yönetici CSRF kontrolü alt dize eşleşmesi yapıyor (`localhost.evil.example` geçiyor), Host başlığı denetlenmiyor. Kötü bir web sayfası etiket silebilir, etiketçi anahtarı üretebilir. Kod çalıştırma zinciri sınanmadı. | `backend/cekirdek/yetki.py:47-51` | DOĞRULANDI (atlatma) |
| Y2 | "Doğrudan" etiketçi, sahip kaydı olmayan mevcut etiketi (içe aktarılmış veri, otomatik kabul) tek istekle eziyor. | `backend/servisler/etiketleme.py:64-68` | DOĞRULANDI |
| Y3 | "Otomatik kabulü geri al", sonradan elle düzeltilip kaydedilmiş etiketleri de yedeksiz siliyor. | `backend/api/aktif_ogrenme.py:219-233` | DOĞRULANDI |
| Y4 | Kayıt isteği yoldayken çizilen kutu "Kaydedildi" sayılıp sessizce kayboluyor. Tüneldeki etiketçide yüksek, yerelde orta. | `frontend/index.html:1472-1479` | DOĞRULANDI (Node'da; tarayıcıda §8) |
| Y5 | Varsayılan `pytest` koşusu gerçek `calisma\durum.json` içindeki tur geçmişini siliyor (bir testin başlattığı izleyici iş parçacığı sızıyor). | `testler/test_sinif_yonetimi.py`; KNOWN_ISSUES:101'de kısmen biliniyordu | DOĞRULANDI |
| Y6 | Eğitim pipeline'ının train/val/test bölmesi kare düzeyinde rastgele; test karelerinin en yakın eğitim karesi ortanca 8 kare ötede. Raporlanan mAP50 0,957 bu yüzden şişkin. | `backend/servisler/veri/veri_hazirla.py:143-164` | DOĞRULANDI |
| Y7 | Arşiv deneyleri tek tekrarlı; +100 karenin kazancı gürültü düzeyinde (kayıtlı değerlerle −0,006 / +0,010; iki rastgele kol arası 0,016). Bu veriden "yöntem rastgeleyi geçemedi" de "geçti" de çıkarılamaz. Ürün hatası değil, deney yorumu. | `D:\etiketleyici_deney_arsivi` sonuç dosyaları | DOĞRULANDI |
| Y8 | "aktif" seçim kolu tek video ailesine yığılıyor (`makale` koşusunda %78-82), 2 kat kutu etiketletiyor ve rastgeleden 0,03-0,04 düşük. Neden: çeşitliliksiz üst-k seçim. | arşiv sonuçları + seçim kodu | DOĞRULANDI |

### Orta (öne çıkanlar; tam liste raporlarda)

- **Aynı kareye eşzamanlı kayıtta HTTP 500:** geçici dosya adı yalnız süreç kimliğine bağlı. Yalnız aynı dosyaya aynı
  anda yazımda (%23-32); farklı karelerde 720 istekte 0 hata; dosya bozulmuyor. `backend/utils/ortak.py:69-81` (ÖLÇÜLDÜ).
- **Önizleme eşiği:** 846 px'ten geniş tuvalde her karede `?orijinal=1` ile özgün dosya iniyor. Belgelenmiş tasarım
  ama kota açısından pahalı. `frontend/index.html:1651-1658` (ÖLÇÜLDÜ, §10).
- **Bozuk `etiketci.json` sessizce sıfırlanıyor** (DOĞRULANDI); **model ön etiketi var olan etiketi ezebilir**
  (KOD OKUMA, doğrulanamadı).
- **Veri seti değişirken kilit yok:** gerçek iş parçacıklarıyla 50 denemede bulaşma üretilemedi.
  `backend/servisler/veri/veri_seti.py:79-93`.
- **`#dlgDuzen` sayfa açılışında kendiliğinden açılıyor**; Esc ile kapatınca erteleme yazılmıyor.
  `frontend/index.html:2467-2514` (bilinen sorunun kök nedeni).
- **Kutusuz kare D / "Onayla" ile kaydedilmiyor**; hızlı D,D aynı kareyi iki kez gönderiyor; Q kısayolu panel aç/kapa
  ile çakışıyor, "önceki sınıf" çalışmıyor (`frontend/index.html:2287`).
- **`al_turnuva`** (hiç gerçek koşu görmedi, etkilenen sonuç yok): test seti eğitimde `val` olarak veriliyor
  (`kos.py:67`); `probcover_dino` ProbCover değil; 5 tekrarda Wilcoxon en küçük p = 0,0625 olabiliyor; 28 hazır
  yöntemin 7'si kurulu Ultralytics sürümünde kanca hatasıyla duruyor.
- **Deney dalı:** 3 tekrarlı bootstrap güven aralığı %25 yanlış pozitif veriyor; TracIn 4K kareyi 640×640'a ezip
  gradyan alıyor (varsayılan kapalı).
- **Testler:** takım sıraya bağımlı (bozan dosya `test_v58_web_egitim.py`); 129 ucun 57'si birim testlerinde hiç
  geçmiyor (yol geçişi, CSRF, eşzamanlı kayıt testi yok); bir test kararsız (7 koşuda 2 düştü); testlerin ~%13'ü
  yalnız kaynakta dize arıyor.

### Doğru bulunanlar

Yol geçişi denemeleri (18 biçim) hep 404. XSS taramasında kaçışsız kullanıcı/dosya adı yok. Frontend'in çağırıp
backend'de olmayan uç yok. IoU, NMS, mAP hesabı, kalibrasyon (ECE, sıcaklık, Platt, izotonik), D-RISE maskeleri, SAHI
koordinat dönüşümü ve ana uygulamanın TypiClust / k-merkez / rastgele seçimi sentetik girdilerle doğru çıktı.
SAHI'nin tam kare modelde kötüleşmesinin koddan görünen nedeni: parça yolu modelin eğitim ölçeğini uygulamıyor ve
varsayılan birleştirme sınıftan bağımsız NMS (KOD OKUMA).

### Sayılar (denetçilerin özgün dereceleriyle)

| Rapor | Kritik | Yüksek | Orta | Düşük |
|---|---|---|---|---|
| `denetim_01_backend.md` | 2 | 3 | 7 | 6 |
| `denetim_02_frontend.md` | 0 | 2 | 11 | 10 |
| `denetim_03_ml.md` | 2 | 9 | 12 | 6 |
| `denetim_04_test_performans.md` | 0 | 4 | 10 | 9 |

Doğrulama sonrası: 1 kritik, 8 yüksek; diğer 13'ü ortaya indi (`dogrulama_01.md`).

## 8. Gerçek uygulama ve Playwright testleri

Rapor: `..\gece_2026-11-25\ajan_raporlari\e2e_01_gercek_kullanim.md` · 99 ekran görüntüsü:
`..\gece_2026-11-25\ekran_goruntuleri\e2e\`. Uygulama geçici kod kopyasından, 120 karelik geçici veri kopyasıyla,
CPU'da ve yüklü Edge (headless) ile çalıştırıldı. `D:\testt3` değişmedi; test sonunda geçici verideki 121 etiket
dosyası başlangıçla bayt bayt aynıydı. Hepsi gerçek tarayıcıda / gerçek HTTP ile GÖZLENDİ.

**14 senaryo:** 8 temiz geçti, 2 kusurlu geçti, 3 kaldı, 1 kısmen.

| # | Senaryo | Sonuç |
|---|---|---|
| 1 | Açılış, konsol hataları | Kusurlu geçti |
| 2 | Kutu çizme, taşıma, boyutlandırma, silme, geri al / yinele | Geçti |
| 3 | Kaydetme, diskteki `.txt` doğrulaması, yeniden yükleme | Geçti |
| 4 | Kareler arası hızlı geçiş | **Kaldı** (çizilen kutu kayboluyor) |
| 5 | Yakınlaştırma, küçük nesnede çizim | Geçti |
| 6 | Sınıf yönetimi | Geçti |
| 7 | Model seçme ve ön etiketleme (CPU) | Geçti |
| 8 | Aktif öğrenme, otomatik kabul ve geri alma, test seti | **Kaldı** |
| 9 | Isı haritası / XAI | Geçti |
| 10 | Sekmeler, sayfalar, temalar, dialoglar, kısayollar | Kusurlu geçti |
| 11 | API uçları | Geçti (veri seti yüklüyken 93 GET ucunda 500 yok) |
| 12 | Veri seti yönetimi, dışa aktarma | Geçti |
| 13 | Eğitim sisteminin küçük doğrulaması | Kısmen |
| 14 | Etiketçi modu (yerel, iki tarayıcı bağlamı) | **Kaldı** |

**Tarayıcıda yeniden üretilen hatalar:**

| Önem | Hata | Tekrar |
|---|---|---|
| Kritik | K1 tarayıcıdan da doğrulandı: etiketçi kare adının harfini değiştirince test karesinin ve yöneticinin etiketini eziyor (gerçek adla 403, değişmiş adla 200; diskteki dosya adı da değişiyor). | 3/3 |
| Kritik* | Etiketçi, listesinde olmayan sahipsiz (önceden etiketli) karenin etiketini boş kutu listesi göndererek sıfırlıyor (273 → 0 bayt). §7'deki Y2 ile aynı kök neden; doğrulayıcı YÜKSEK demişti, e2e ajanı KRİTİK diyor. | 1/1 |
| Yüksek | Y4 tarayıcıda doğrulandı: kayıt isteği yoldayken ya da sonraki kare yüklenirken çizilen kutu "Kaydedildi" görünüp kayboluyor. | 3/3 ve 4/4 |
| Yüksek | Y3 arayüzden doğrulandı: "otomatik kabulü geri al" elle düzeltilmiş etiketi de siliyor. | 1/1 |
| Yüksek | **Yeni:** test seti penceresi 0 kareyi kabul ediyor; onayla birlikte sorulmadan 100 epoch'luk otomatik eğitim başlıyor. Arayüzden iptal 5,2 saniyede çalıştı. | 2/2 |
| Orta | 1440×900'de her karede özgün dosya iniyor: 5 karede 0,31 MB önizleme + 19,5 MB özgün. 1000×700'de inmiyor. | ölçüldü |
| Orta | Veri seti seçilmeden `/api/davranis.csv` ve `/api/davranis_ozet` 500 dönüyor (ilki biliniyordu). | — |

Statik denetimin tarayıcıda doğrulanması istenen 21 maddesinden 14'ü doğrulandı, 1'i kısmen, 1'i doğrulanmadı, 5'i
sınanamadı.

**Mevcut e2e takımı (32 test):** olduğu gibi çalışmadı (Playwright'ın kendi tarayıcısı yok). Kaynak değiştirilmeden
Edge kanalıyla çalıştırılınca 17 geçti, 15'i kurulum hatası verdi: testler eski bilgisayardaki sabit bir video yolunu
(`C:/Users/Talha Eser/...MP4`) arıyor. Ayrıca düğme testi çoğu sekmede yalnız 1 düğmeye tıklayıp geçiyor.

**Sınanamayanlar:** kasıtlı küçük eğitim (arayüzde en küçük imgsz 640; CPU'da 5 dakikaya sığmaz); eğitim formundaki
geçersiz değerlerin sunucuda reddi; kütüphane modelini arayüzden aktif seçme; kare seçiminin 7 yöntemi; model indirme,
tünel ve klasör seçme penceresi açan uçlar (bilerek çağrılmadı).

**Geride kalan test artıkları (silinmedi):** `..\gece_2026-11-25\gecici\disa_aktarim_A` (387 MB) ve mevcut e2e
takımının `%LOCALAPPDATA%\Temp\abdul_e2e\d3` altına kurduğu küçük veri.

## 9. Performans ölçümleri

Hepsi ÖLÇÜLDÜ; koşul: CPU (torch'un CPU sürümü kurulu), 120 adet 3840×2160 kare, geçici kod ve veri kopyası.

| Ölçüm | Değer |
|---|---|
| Sunucu açılışı | 1,10 sn |
| Bellek (süreç RSS) | boşta 58,7 MB · gezinmede tepe 68,8 MB · ısı haritası sonrası 225 MB · SAHI tepe 392 MB |
| Önizleme | ilk istek medyan 86 ms (p95 126 ms) · ikinci istek 7 ms (p95 23 ms) |
| 120 karede ardışık gezinme | soğuk 13,0 sn · sıcak 2,7 sn |
| Etiket oku / kaydet | 6,4 ms / 7,5 ms (medyan) |
| `/api/info` / `/api/durum` | 24 ms / 13 ms (medyan) |
| Isı haritası (200 maske) | ilk 25,9 sn · sonraki 9,0 sn |
| Tek kare çıkarım | ~205 ms |
| Test takımı | 437 test 42-64 sn |

**Ölçülemeyenler:** GPU ve VRAM kullanımı (uygulama bu makinede GPU'yu kullanamıyor; `nvidia-smi` yalnız boşta
194-259 MiB / 6144 MiB gösterdi), eğitim süresi ve belleği, satır kapsamı (coverage kurulu değil).

**Koddan görülen yavaşlık adayı (KOD OKUMA):** `/api/info` her istekte tüm etiket dosyalarını kilit altında okuyor;
120 karede sorun değil, binlerce karede ölçülmeli. Ayrıntı: `denetim_04_test_performans.md`.

## 10. Online ortak etiketleme

Tam rapor: [`ONLINE_ETIKETLEME_RAPORU.md`](ONLINE_ETIKETLEME_RAPORU.md) (7 çözüm, karşılaştırma tabloları, 2 prototip).

- **Öneri:** mevcut düzen (kendi bilgisayarın + tünel) kalır; görüntü yolu değişir: uzun kenar 1920 AVIF/WebP, içerik
  özetli kalıcı önbellek adresi, yakınlaşınca 512 px tam çözünürlüklü karo, kira süreli kare sahiplenme, sürüm
  numaralı kayıt. Gerekçe: görüntüler dış hizmete çıkmaz, hesap ve kart gerekmez, etiketçi modu zaten var.
- **Bugün (ÖLÇÜLDÜ):** kare başına 3,43-3,48 MB. 1.000 kare ≈ 3,4 GB upload + 3,4 GB download.
- **Prototip (ÖLÇÜLDÜ, yerel):** kare başına 0,21 MB (AVIF), 0,27 MB (WebP), 0,43 MB (AVIF + ortalama 5 karo); aynı
  kareye dönüşte 0 bayt. Bugüne göre 8-17 kat az. 14 sınamanın 14'ü geçti (iki etiketçi aynı kareyi alamıyor, çakışan
  kayıt 409 dönüyor, 500 yok).
- **Sıkıştırma (ÖLÇÜLDÜ, 40 kare):** kareler 3840×2160, ortalama 3,1 MB; en küçük nesne 30 px, insan ortancası 84×76 px.
  1920 WebP q60 = 313 KB, YOLO vekil recall değişmiyor (0,946). 1280'de recall 0,887'ye, en küçük insanlarda 0,63'e
  düşüyor: yalnız önizleme için uygun.
- **Tahmin:** önerilen çözümde 1.000 kare ≈ 0,28-0,55 GB, 10.000 kare ≈ 2,8-5,5 GB upload.
- **Ön koşul:** K1, Y1, Y2, Y4 ve eşzamanlı kayıt hatası tünel açmadan önce düzeltilmeli.
- **Yapılamayanlar:** gerçek tünel/internet üzerinden ölçüm; bulut çözümlerinin denenmesi (hesap ve yükleme gerekir);
  insan gözüyle 1920 yeterliliği; Türkiye'de upload'un kotadan düşüp düşmediği; R2/Oracle için kart zorunluluğu.

## 11. Görsel tasarım

Rapor: `..\gece_2026-11-25\ajan_raporlari\tasarim_01_inceleme.md` · 113 ekran görüntüsü:
`..\gece_2026-11-25\ekran_goruntuleri\tasarim\` · taslaklar: `..\gece_2026-11-25\tasarim_taslaklari\` (7 bağımsız
HTML + önce/sonra görselleri; ana uygulamaya hiçbiri uygulanmadı).

**Ölçümler (ÖLÇÜLDÜ):**

| Ölçüm | Değer |
|---|---|
| Görüntü alanının ekrana oranı | 2560'ta %59 · 1920'de %49 · 1366'da %35 · 1280'de %32 · 900×700'de %12 |
| Kontrast | 6044 metin öğesinde 1 hata (`/kilavuz` `#sTemiz`, 2,61:1); dört tema AA düzeyinde |
| Kutu çizgisi ile çevre görüntü kontrastı (470 kutu) | insan ortanca 1,72 · taşıt 1,18 |
| Sığdırılmış ölçekte ortanca kutu | 1920'de 22,5×24,9 px · 1366'da 13,5×15 px (tutamaklar 9×9 px) |
| Etiketleme ekranı, 1920 | 62 tıklanabilir öğe · 12 px altı 25 metin · 24 px altı 11 hedef türü |

**Öneriler ve kazançları:**

1. Sağ panelde Sınıf ve Kutular en üste: 1366×768 ve altında sınıf düğmeleri şu an ekran dışında, görünür olur.
2. Çift konturlu kutu, etiket yalnız seçili kutuda, tutamaklar kutunun dışında: küçük nesne örtülmez; çizgi her zeminde
   en az 4,58:1 (hesap).
3. Odak modu (taslak A): görüntü alanı 1920'de %49 → %91, 1366'da %35 → %88. Ara adım: mevcut Q + Shift+Q zaten %76
   veriyor.
4. "Sakin Koyu" paleti beşinci tema olarak: tuval çevresi siyahtan nötr koyu griye; bütün çiftler en az 4,5:1.
5. Tam sayfa sekmelerinin sadeleştirilmesi: Model sekmesi 3403 px → tek ekran (taslak C).

CVAT / Label Studio / Roboflow karşılaştırması ajanın genel bilgisine dayanır, doğrulanmadı. Etiketleme ekranı
düzenine dokunan öneriler `claude.md` gereği senin onayını ister.

## 12. Tamamlanamayan görevler

| Görev | Neden |
|---|---|
| GPU / VRAM ölçümü | torch'un CPU sürümü kurulu |
| Eğitim sisteminin gerçek doğrulaması | uzun eğitim yasak; arayüzde en küçük imgsz 640 olduğu için CPU'da küçük deneme de yapılamadı (yalnız iptal sınandı) |
| Mevcut 32 e2e testinin 15'i | eski bilgisayardaki sabit video yolunu arıyor |
| Gerçek tünel üzerinden internet tüketimi | tünel açmak harici hizmet kullanmak demek |
| Codex / OpenCode'da hafıza yüklemesinin denenmesi | ikisi de bu makinede kurulu değil |
| Eski konuşmalardan tercih çıkarma | eski bilgisayardaki oturumlara erişim yok |
| Orta ve düşük bulguların bağımsız doğrulaması | yalnız kritik ve yüksekler yeniden sınandı |
| DINOv2 ve uçtan uca TracIn | indirme ve eğitim gerektirir |
| Gerçek kullanıcıyla süre / tık ölçümü | kullanıcı yoktu |
| Gece boyu kesintisiz çalışma | kullanım sınırı 02:13-04:30; devam görevi çalışmadı |

## 13. Önerilen sıra (hiçbiri uygulanmadı)

1. K1: kare adını tek biçime indirgeyerek karşılaştır (sahiplik ve test seti kontrolünden önce).
2. Y5: testlerin gerçek `calisma\` klasörüne yazmasını engelle; o zamana kadar gerçek tur geçmişin varken test çalıştırma.
3. Y1, Y2, Y3, Y4 ve eşzamanlı kayıt hatası: etiketçi modunu arkadaşlarına açmadan önce.
   Ayrıca test seti penceresinin 0 kareyle onaylanıp sorulmadan 100 epoch'luk eğitim başlatması (§8).
4. Önizleme yolu: `ONLINE_ETIKETLEME_RAPORU.md` yol haritasının ilk adımı; kota tüketimini en çok bu düşürür.
5. Y6: bölmeyi video/komşu kare gruplarına göre yap; mAP'leri ondan sonra karşılaştır.
6. Y7, Y8: aktif öğrenme deneylerini çok tekrarlı ve aynı havuzdan seçimle yinele; `al_turnuva`'yı koşturmadan önce
   orta bulgularını gider.
7. Tasarım: öneri 1 ve 2 küçük CSS/çizim değişiklikleri; odak modu ve yeni palet senin kararın.

## 14. Senin vermen gereken kararlar

- İndirilen DINOv2 dosyaları (`C:\Users\talha\.cache\torch\hub\`, ~88 MB) kalsın mı?
- `..\gereksiz\` (437 MB) ve `..\gece_2026-11-25\gecici\` (2,3 GB) ne zaman silinecek? Ben silmedim.
- B grubu (`frontend\themes\`, Codex günlükleri) taşınsın mı?
- `claude.md` biçim temizliği ve `.claude\CLAUDE.md` içindeki üç `@` satırı (oturum başına ~250 satır yük) kalsın mı?
- `hafiza\`, `.opencode\` ve bu raporlar git'e eklensin mi? `deney-2026-11-07` dalı `master`'a birleştirilsin mi?
- `veri_klasoru.json` eski bilgisayardaki geçici bir yolu gösteriyor; uygulamayı açınca veri klasörünü yeniden seç.
- PyTorch'un CUDA sürümü kurulsun mu (GPU şu an kullanılmıyor)?
- Saatlik devam görevi `etiketleyici-gece-devam` iş bitince silindi; görev dosyası
  `C:\Users\talha\.claude\scheduled-tasks\etiketleyici-gece-devam\SKILL.md` diskte duruyor (silmedim).

## 15. Dizin

| Dosya (`..\gece_2026-11-25\ajan_raporlari\`) | İçerik |
|---|---|
| `denetim_01_backend.md` | Backend, mimari, veri güvenliği |
| `denetim_02_frontend.md` | Arayüz kodu, API uyum tablosu |
| `denetim_03_ml.md` | YOLO, aktif öğrenme, XAI, geçmiş deneylerin değerlendirmesi |
| `denetim_04_test_performans.md` | Test kapsamı ve kalitesi, performans ölçümleri |
| `dogrulama_01.md` | Kritik ve yüksek bulguların bağımsız doğrulaması |
| `e2e_01_gercek_kullanim.md` | Playwright gerçek kullanım testleri |
| `tasarim_01_inceleme.md` | Görsel tasarım incelemesi |
| `online_01_web_arastirmasi.md` | Online çözümler, resmî ücretsiz katman limitleri |
| `online_02_sikistirma_olcumleri.md` | Sıkıştırma ölçümleri |
| `hafiza_01_kaynak_taramasi.md` | Hafıza kaynakları, 34 çelişki |
| `markdown_01_degisiklikler.md` | Markdown değişikliklerinin önce → sonra listesi |

İlerleme kaydı: `..\gece_2026-11-25\ILERLEME.md`.
