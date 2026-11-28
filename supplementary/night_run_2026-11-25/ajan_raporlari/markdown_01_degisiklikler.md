# markdown-düzenleyici — değişiklik raporu (2026-11-25)

Kapsam: ajan/kural dosyalarının tek kaynak ilkesine göre düzenlenmesi, hafıza okuma talimatları, bayat bilgi düzeltmeleri.
Yapılmayanlar: dosya silme/taşıma yok, yeni ajan ya da skill dosyası yok, kaynak koda ve testlere dokunulmadı,
`git add` / commit yapılmadı. Geri dönüş: etiket `geri-donus-20261125-md-oncesi` (izlenen dosyalar);
`.opencode\` ve `.claude\` için `..\yedek_git_disi_20261125\`; `hafiza\README.md` ve `07` için bu raporun (c) bölümü.

Testler (önce / sonra, aynı komut): `..\.venv-test\Scripts\python.exe -m pytest testler -q -p no:cacheprovider`
- Önce: 437 geçti, 2 atlandı, 32 e2e seçilmedi (67,8 sn).
- Sonra: 437 geçti, 2 atlandı, 32 e2e seçilmedi (48,5 sn). Fark yok.

## (a) İncelenen dosyalar

Tamamı okundu: `AGENTS.md`, `claude.md`, `.claude\CLAUDE.md`, `opencode.json`, `PROGRESS.md`, kök `CHANGELOG.md`,
`.opencode\ORKESTRA_REHBER.md`, `.opencode\agents\*.md` (6), `.opencode\skills\*\SKILL.md` (8), `.opencode\plans\README.md`,
`hafiza\README.md`, `hafiza\02`, `hafiza\07`, `backend\README.md`, `backend\api\README.md`, `docs\README.md`, `docs\TODO.md`,
`docs\notlar\README.md`, `testler\README.md`, `scripts\README.md`, kaynak taraması raporu (Ç1–Ç34).

Kısmen okundu: `OKUBENI.md` (ilk 70 satır + başlık listesi), `frontend\README.md` (ilk 60 satır), `docs\ARCHITECTURE.md`
(satır 1–16, 48–122), `docs\TESTING.md` (baş + arama sonuçları), `docs\KNOWN_ISSUES.md` (başlıklar + arama sonuçları).

Yalnız otomatik denetimden geçti (arama + "adı geçen dosya diskte var mı" betiği): `docs\FEATURES.md`,
`frontend\sayfalar\README.md`, `backend\**\README.md` (13 dosya), `testler\e2e\README.md`, `docs\harita.md`.

Koddan / dosya sisteminden doğrulananlar: blueprint sayısı (çalışan uygulama: 17), kural sayısı (135 + `static`),
`backend\api\sayfalar.py` rotaları, `backend\isciler|utils|depolama|cekirdek` dosya listeleri, `frontend\` dosya listesi,
dal adı (`master`), `a09c42b`'nin master'da olmadığı, `9047d85`, Codex `config.toml`'da profil olmadığı, tam test koşusu.

Not: Projede `RULES.md` ve `AUDIT.md` yok; `SKILL.md` dosyaları yalnız `.opencode\skills\` altında (8 adet).

## (b) Tekrar ve çelişki haritası

### Tekrar haritası (önce)

| Kural | Geçtiği yerler (önce) | Tek kaynak (sonra) |
|---|---|---|
| Önce ara, yalnız ilgili dosyayı oku, bütün projeyi tarama | `claude.md` "Development Rules" (3 madde), `claude.md` "Token Optimization" (3 madde), `AGENTS.md` (2 madde), `hafiza\07` §7 | `AGENTS.md` §5; diğerleri atıf |
| Büyük kod bloğu / değişmeyen kodu yineleme | `claude.md` "Token Optimization", `AGENTS.md` | `AGENTS.md` §5 |
| Kısa yanıt: değişen dosyalar, neden, test, kalan sorun | `claude.md` "Token Optimization" ("Only report"), `claude.md` "Response Format", `AGENTS.md`, `hafiza\02` E10 | `claude.md` "Response Format" |
| Önce ilgili test, sonra tam takım; test etmeden "başarılı" deme | `claude.md` "Testing", `AGENTS.md`, rehber madde 9, `hafiza\02` D8 | ilke `claude.md` "Testing"; komut `AGENTS.md` §6 |
| Gerçek veriye yazma / kullanıcı dosyasını silme | `claude.md` "Safety", `AGENTS.md`, `.claude\CLAUDE.md`, rehber "Koruyucu sınırlar", 4 uzman ajan, `hafiza\02` B, `hafiza\07` §4 | tam metin `hafiza\07` §4; `AGENTS.md` §3 özet (bilinçli tek tekrar, aşağıda) |
| Commit/push/silme açık onay ister | rehber, 5 ajan dosyası, `hafiza\07` §4 | `hafiza\07` §4 + `AGENTS.md` §3 özet; ajan dosyalarındaki kopya yerinde bırakıldı (her biri bağımsız sistem istemi) |
| "ORTAK GÜVENLİK SÖZLEŞMESİ" paragrafı | 4 uzman ajan dosyasında birebir aynı | Bırakıldı: OpenCode alt ajanı yalnız kendi dosyasını sistem istemi olarak alır; kaldırmak güvenliği zayıflatır |
| "`AGENTS.md`, `RULES.md`, `PROGRESS.md` oku" | rehber madde 1, 6 ajan dosyası | `AGENTS.md` §1 okuma listesi; hepsi oraya yönlendirildi |
| İki onay ifadesi | rehber (3 yer), orkestra ajanı, 4 uzman, 2 skill, `plans\README.md` | Rehber; koşulu rehberdeki yeni "Çalışma kipi" bölümü belirler |
| Rapor içeriği | `claude.md` "Response Format", rehber madde 10, uzman ajanlar, `hafiza\07` §6 | iskelet `AGENTS.md` §7; ilkeler `hafiza\07` §6 |

### Çelişkiler ve bayat bilgiler

Kaynak taramasındaki Ç1–Ç34'e ek olarak bu taramada bulunanlar (Y = yeni):

| # | Bulgu | Durum |
|---|---|---|
| Y1 | `claude.md` "Do not generate long reports unless requested" ↔ `yapılıcak.md` satır 5 "her çıktıdan sonra numaralı özet .md" | Çözüldü: `claude.md`'ye "rapor istendiğinde `AGENTS.md` rapor iskeleti" koşulu eklendi |
| Y2 | `AGENTS.md` "`rg` ile ara" ↔ bu makinede `rg` kurulu değil (PowerShell: komut bulunamadı) | Çözüldü: "(yoksa aracın kendi arama aracıyla)" eklendi |
| Y3 | `frontend\README.md` var olmayan 4 dosyayı güncelmiş gibi listeliyor (`video.html`, `takip_onizleme.html`, `video_etiket.html`, `video_etiket-inline.js`; v5.14'te kaldırıldı) | Düzeltildi |
| Y4 | `backend\README.md` işçi / utils / depolama / çekirdek listeleri eksik (`al_deney`, `kare_secim`, `cikarim`, `drise`, `atlas`, `deney`, `yetki`) | Düzeltildi |
| Y5 | `backend\api\README.md` tablosunda `/al-lab*` rotaları ve 3 blueprint yok; "112 kural" güncel sanılabilir | Düzeltildi (not + satır) |
| Y6 | Hafıza "oturumu yöneten ana ajan günceller" ↔ OpenCode Orkestra'nın düzenleme izni yalnız `.opencode/plans/` | Çözüldü: "yazamayan ajan raporuna 'hafızaya işlenecekler' koyar" kuralı (`hafiza\README.md`, rehber madde 10) |
| Y7 | `hafiza\02` B5 "`AGENTS.md` son madde" ve `hafiza\01` satır 42 (test komutu kaynağı `AGENTS.md`) artık `AGENTS.md` §3 / §6'yı gösteriyor | Düzeltilmedi (yetkim yok) — orkestratör iki atfı güncellemeli |
| Y8 | `docs\harita.md` satır 26, 178: `frontend/takip_onizleme.html` ve `/api/takip/*` (v5.14'te kaldırıldı) | Düzeltilmedi (dosya yetki listemde yok) |
| Y9 | `.opencode\skills\etiket-gorsel-plan\SKILL.md` kökte `ORNEK_PLAN_ONIZLEME.html` örneğine atıf yapıyor; dosya yok | Düzeltilmedi: metin "yoksa kendi HTML'ini yaz" diyor, yanlış yönlendirmiyor |
| Y10 | `docs\KNOWN_ISSUES.md` ve bazı `backend\**\README.md` dosyaları artık olmayan modülleri anıyor (`utils/logger.py`, `hard_example.py`, `egitim_iyilestirme.py`, `model_analiz.py`, `dataset_islemleri.py`, `kalite/etiket_kalite.py`, `kalite/istatistik.py`) | Düzeltilmedi: cümlelerin "silindi" mi "duruyor" mu dediği tek tek okunmadı; emin değilim |
| Y11 | `docs\TODO.md` satır 50–51 "ekranda yalnız N=500 var" ↔ varsayılan 200 (commit `9047d85`) | Düzeltilmedi: ekrandaki seçenekleri koddan kesin doğrulayamadım |

## (c) Yapılan değişiklikler (24 dosya)

### Ajan / kural dosyaları

1. **`AGENTS.md`** — yeniden düzenlendi (10 → 81 satır). Neden: bütün ajanların tek giriş noktası olması.
   Önce: "Proje kuralları `claude.md` dosyasındadır… Bu dosya yalnız token tasarrufu kurallarını ekler." + 8 madde.
   Sonra: §1 Oturum başında oku (hafıza README → 02 → göreve göre → `claude.md` → araca özgü dosya), §2 Hangi kural
   nerede (tek kaynak tablosu; `claude.md` ile `.claude/CLAUDE.md` farkı), §3 Kesin sınırlar özeti, §4 Ajan rolleri
   tablosu (uzmanlık/görev, yazabildiği yer, dokunamadığı), §5 Token tasarrufu (eski 8 maddenin 5'i aynen; "son yanıt
   kısa" → `claude.md` "Response Format"; test maddesi → §6; "gerçek veriye yazma" → §3), §6 Proje komutları (bu makinenin
   test komutu ve güncel sayı), §7 Rapor iskeleti. Çözdüğü: Ç12, Ç3 (güncel sayı tek yerde), Ç30 (özet), Y2.
2. **`claude.md`** — (i) biçim: kaçışlı Markdown (`\#`, `\-`, `BUG\_HISTORY`) ve satır arası çift boşluk kaldırıldı.
   Mekanik işlem; ters eğik çizgiler ve boşluklar atılınca eski ve yeni metin birebir eşit (betikle doğrulandı, 4970
   karakter). Satır sonları özgün CRLF. (ii) içerik, 6 küçük düzenleme:
   - Başlık: `# YOLO Labeling Tool v5.6` → `# YOLO Labeling Tool — project rules` + 3 satır (önce `AGENTS.md`). **Ç8**
   - "Development Rules": 3 madde ("Search before reading files / Read only files… / Do not scan…") → tek madde + `AGENTS.md` atfı.
   - "Token Optimization": 8 satırlık gövde → "The token rules are written once, in `AGENTS.md`…".
   - "Testing": + "Test commands for this machine: `AGENTS.md`". - "Safety": + kesin sınırlar atfı.
   - "Response Format": + rapor istendiğinde `AGENTS.md` iskeleti (**Y1**).
   Diğer bütün kurallar (belge güncelleme, mimari, UI, hata ayıklama, performans, video önizleme, AL) kelimesi kelimesine korundu.
3. **`.claude\CLAUDE.md`** — başa okuma talimatı + üç `@` satırı (`@../AGENTS.md`, `@../hafiza/README.md`,
   `@../hafiza/02-kullanici-tercihleri.md`: Claude Code bu dosyaları oturuma kendiliğinden yükler).
   `Downloads/testt3` → `` `D:\testt3`; eski belgelerde Downloads/testt3 `` (**Ç16**).
   "kodu Codex (`--profile kod`/`hizli`) ve OpenCode… yazar" → profil ifadesi ayrı parantezli nota alındı: "bu makinede
   tanımlı değil" (**Ç31**). Diğer satırlar aynen.
4. **`opencode.json`** — `"instructions": ["hafiza/README.md", "hafiza/02-kullanici-tercihleri.md"]` eklendi
   (OpenCode `AGENTS.md`'yi zaten kendisi yükler; bu satır iki hafıza dosyasını da yükletir). Geçerli JSON (ayrıştırıldı).
5. **`.opencode\ORKESTRA_REHBER.md`**
   - Madde 1: "`AGENTS.md` (varsa), `RULES.md` (varsa), `PROGRESS.md` (varsa)" → "`AGENTS.md` ve onun 'Oturum başında oku'
     listesindeki hafıza dosyaları… (`RULES.md` bu projede yoktur…)". **Ç23**
   - Madde 10: sonuç raporuna "hafızaya işlenecekler" eklendi (**Y6**).
   - Koruyucu sınırlar: korunan dosya listesinde `RULES.md` → `AGENTS.md`, `claude.md`, `hafiza/`; bağlam kaybında
     `PROGRESS.md` → `hafiza/06-devam-eden-isler.md`.
   - Yeni bölüm "Çalışma kipi": normal oturumda iki onay aynen; kullanıcı açıkça gece/başıboş talimatı verdiyse soru ve
     onay ifadesi beklenmez, yalnız güvenli ve geri alınabilir iş, koruyucu sınırlar ve araç izinleri aynen. Eski kural
     silinmedi. **Ç30**
   - Ajan seçimi: yazma alanı ve rol tablosu atfı.
6. **`.opencode\agents\etiket-frontend|video|model|egitim.md`** (4 dosya, aynı üç değişiklik)
   - "varsa `AGENTS.md`, `RULES.md`, `PROGRESS.md` dosyalarını oku" → "`AGENTS.md` … ardından §1'deki hafıza dosyaları". **Ç23**
   - `PLANI ONAYLIYORUM` cümlesine gece kipi koşulu (rehbere atıf). **Ç30**
   - "değişen dosyalar ve riskleri bildir" + "(rapor iskeleti: `AGENTS.md` §7)"; yeni satır **Yazma alanı** (ajan başına
     klasör/dosya listesi; bütün yollar diskte doğrulandı).
7. **`.opencode\agents\etiket-orkestra.md`** — okuma cümlesi (**Ç23**), "Uzmanlık ve yetki" ve "Çalışma kipi" paragrafları (**Ç30**).
8. **`.opencode\agents\etiket-kontrol.md`** — okuma cümlesi (**Ç23**) + `hafiza/04` (hata daha önce görüldü mü); rapora
   "doğrulanan / tahmin ayrı".
9. **`PROGRESS.md`** — başa 3 satırlık not: dosya 2026-11-06 gecesinin kaydı; güncel durum `hafiza/06`; G6 TracIn
   sonradan `deney-2026-11-07` dalında yapıldı (`a09c42b`), master'da yok. İçerik aynen. **Ç25**, **Ç3**

### Hafıza (yalnız tutarlılık)

10. **`hafiza\README.md`** (54 → 59 satır; sınır 80)
    - Önce: "Proje kuralları burada tekrarlanmaz: kod kuralları `claude.md`, token kuralları `AGENTS.md`, OpenCode onay
      akışı `.opencode/ORKESTRA_REHBER.md` içindedir. Çelişki olursa…"
      Sonra: "…Bütün ajanların giriş noktası kökteki `AGENTS.md`'dir (…); kod kuralları `claude.md`, OpenCode onay akışı…
      Hafızayı kullanma ve güncelleme talimatı yalnız bu dosyadadır."
    - "Güncelleme kuralları"na iki madde eklendi: **Nereye** (tercih → 02; karar → 03; sorun → 04; deney → 05; açık iş →
      06; ajan düzeni → 07) ve **Yazamayan ajan** (raporuna "hafızaya işlenecekler" koyar).
11. **`hafiza\07-ajan-calisma-duzeni.md`**
    - §1 tablo: `AGENTS.md` satırı "Token tasarrufu kuralları; `claude.md`'ye yönlendirir | Codex, OpenCode, Claude" →
      "Ortak giriş noktası (2026-11-25 düzenlemesi): … | Hepsi (önce bu)"; `claude.md` satırı "Hepsi (önce bu)" →
      "Hepsi (kod/belge değiştirmeden önce)"; `.claude/CLAUDE.md` satırına `@` notu; yeni `opencode.json` satırı.
    - §4: "`AGENTS.md` son madde" → "`AGENTS.md` §3 (eski "son madde")".
    - §5 son paragraf: rehbere "Çalışma kipi" eklendiği notu. §6: rapor iskeleti ve yazma alanı atfı (ÇIKARIM etiketiyle).
    - §7: "Kurallar `AGENTS.md` ve `claude.md` "Token Optimization" bölümündedir" → "Kurallar `AGENTS.md` §5'tedir; `claude.md`… atıf yapar".

### Bayat bilgi düzeltmeleri (her biri koddan / diskten doğrulandı)

12. **`backend\README.md`** — "15 blueprint" → "17 blueprint" (2 yer; `create_app().blueprints` = 17). Çekirdek + `yetki.py`;
    utils + `cikarim.py`, `drise.py`; depolama + `kare_secim`, `deney`, `atlas`; işçiler + `kare_secim`, `al_deney`. **Ç1**, Y4
13. **`backend\api\README.md`** — `sayfalar.py` satırına `/al-lab` rotaları; tablo altına not: tabloda olmayan 3 blueprint,
    güncel sayım 17 blueprint / 135 kural, "112 kural" Adım 6 günündeki sayı. **Ç1**, **Ç2**, Y5
14. **`frontend\README.md`** — var olmayan `video.html`, `takip_onizleme.html`, `video_etiket.html` satırları →
    "`video_araclari.html` … (diğerleri v5.14'te kaldırıldı; adresler `/?tab=video`'ya yönlenir)"; `video_etiket-inline.js` notu. Y3
15. **`OKUBENI.md`** — ağaç kökü `etiketleyici/` → `etiketleyicianasürüm/ (… eski adlar)`; `AGENTS.md, hafiza/` satırı;
    "15 Flask blueprint'i" → 17; işçi satırına "kare seçimi, AL deneyi"; ağaçtan sonra 5 satırlık not: alttaki sürüm
    başlıkları tarihsel, güncel notlar `docs/CHANGELOG.md`, sonradan değişenler (`/modeller`, video adresleri, dört tema,
    yazı tipleri). **Ç1**, **Ç15**, **Ç9** (not), **Ç10** (not)
16. **kök `CHANGELOG.md`** — refactor bölümünün sonuna 3 satırlık not (sayılar o güne ait; güncel 17 / 135; yedek yolu eski
    makineye ait). Geçmiş kayıtlar değişmedi. **Ç1**, **Ç2**, **Ç17**
17. **`docs\README.md`** — dosya listesine `gece-raporu/`, `literatur/`, `makale-sitesi/`; "Kökte … kalır" cümlesine
    `AGENTS.md`, `PROGRESS.md`, `hafiza/`; "Adım 8'de … eklenecek" → "eklendi". (Kaynak taraması §4.5)
18. **`docs\TODO.md`** — "static/themes/*.css" → "frontend/themes/*.css (… kullanıcı kararı: şimdilik yerinde kalacak)" (**Ç22**);
    G6 TracIn maddesine deney dalı notu (**Ç25**).
19. **`docs\TESTING.md`** — başa 3 satırlık not: güncel komut ve sayı; alttaki kayıtların tarihsel olduğu; eski makine
    yolları. **Ç3**, **Ç16**, **Ç17**
20. **`testler\README.md`** — çalıştırma satırına `.venv-test` notu; `test_pipeline.py` satırına "betikte sabit yazılı
    eski makine yolu; bu makinede yok… çalıştırılmamalı" (yol betikte gerçekten sabit: `testler\test_pipeline.py`). **Ç16**, **Ç17**
21. **`scripts\README.md`** — dosya listesine `aktif_model_sec.py` (betiğin kendi belge dizgisinden) ve diğer üç betiğe
    atıf; "(kökteki modüller, ileride `backend/`)" → "(`backend/`)".

Çözülen çelişki: 15 Ç numarası (tam: Ç1, Ç8, Ç12, Ç23, Ç25, Ç30, Ç31; kısmen/notla: Ç2, Ç3, Ç9, Ç10, Ç15, Ç16, Ç17, Ç22)
+ 6 yeni bulgu (Y1–Y6).

## (d) Bilerek yapılmayanlar

- **Ç4, Ç5, Ç6, Ç13, Ç14, Ç19, Ç24, Ç26–Ç29, Ç33**: `docs\gece-raporu\`, `mdler\`, `AKTIF_SORUNLAR.txt`, `makalebuldum.md`,
  `SONUÇ.md` içinde — dokunulmayacaklar listesinde.
- **Ç7, Ç11** (sınıf sayısı / sınıf sırası): hangisinin doğru olduğu koddan değil veriden anlaşılır; emin değilim.
- **Ç18, Ç21**: `veri_klasoru.json`, `.gitignore` — yasak. **Ç20**: üst klasördeki `.txt` — ana klasör dışında.
- **Ç32**: `al_turnuva\README.md` yetki listemde yok. **Ç34**: iki çalışma kopyasının belgelerini birleştirmek kullanıcı kararı.
- **Ç10 tam düzeltme**: `OKUBENI.md`'nin eski sürüm bölümleri yeniden yazılmadı; yalnız üstüne not kondu (bölümler sürüm kaydı).
- **`docs\ARCHITECTURE.md`**, **`docs\KNOWN_ISSUES.md`**, **`docs\FEATURES.md`**, **`frontend\sayfalar\README.md`**: değişiklik yok.
  ARCHITECTURE'daki "takip" blueprint'i ve `static/` yolları "Refactor Adım N" / "v5.12" başlıklı tarihsel adım kayıtlarında;
  KNOWN_ISSUES için bkz. Y10; diğer ikisinde doğrulanabilir bir olgusal hata bulmadım (tam okunmadılar).
- **`.opencode\skills\*`** (8 dosya) ve **`.opencode\plans\README.md`**: değişmedi. Onay koşulu tek yerden (rehber "Çalışma
  kipi") yönetiliyor; sekiz dosyaya aynı cümleyi eklemek yeni tekrar olurdu.
- **Dört uzman ajandaki ortak güvenlik paragrafı** birleştirilmedi (bkz. tekrar haritası).
- **`claude.md` dili** İngilizce bırakıldı (dosyanın kendi dili).
- **Yeni ajan / skill** eklenmedi: 6 ajan + 8 skill yeterli (UI/UX için `etiket-uiux`, test için `etiket-test` var).
- OpenCode ve Codex bu oturumda çalıştırılıp denenmedi (ikisi de bu kabukta PATH'te bulunamadı); `instructions` ve `@`
  satırlarının gerçekten yüklendiği **doğrulanmadı**.

Gereksiz adayları (silinmedi, taşınmadı):
- `SONUÇ.md` (kök) — tek bir OpenCode alt görevinin raporu.
- `PROGRESS.md` — yerini `hafiza\06` aldı; yalnız tarihsel.
- `docs\notlar\README.md` — anlattığı `sıra1.txt` / `sıra2.txt` klasörde yok.
- kök `CHANGELOG.md` "Önceki kayıt: Etiketleyici_v5_1" bölümü — eski makinenin yedek planı.
- `frontend\rapor.html` — README'ye göre "kullanımı belirsiz" (kod; dokunmadım).

## (e) Kullanıcının karar vermesi gereken noktalar

1. **`claude.md` biçim temizliği kabul mü?** Kurallar aynı, yalnız kaçış işaretleri ve boş satırlar gitti; git farkı
   bütün dosyayı gösterir. İstenmezse: `git checkout geri-donus-20261125-md-oncesi -- claude.md` (6 içerik düzenlemesi de geri gider).
2. **`.claude\CLAUDE.md`'deki üç `@` satırı kalsın mı?** Her Claude Code oturumuna yaklaşık 250 satır (AGENTS + hafıza
   README + 02) yükler. Claude Code ilk seferde içe aktarma onayı sorabilir.
3. **`opencode.json` `instructions`**: OpenCode açılışta hata verirse bu 4 satır silinmeli (denenemedi).
4. **Uzmanların "Yazma alanı" satırları** benim önerimdir (klasör yapısından türetildi); sınırlar doğru mu?
5. **OpenCode'da gece çalışması**: uzmanların `edit: ask` / `bash: ask` izinleri kimse yokken yazmayı durdurur. İzinleri
   gevşetmek güvenlik ayarıdır; yapmadım.
6. **`.opencode\` git'te yok sayılıyor** (`.gitignore`): ajan ve skill tanımları ile bu geceki değişiklikleri sürüm
   denetiminde değil. `hafiza\` ve `.claude\CLAUDE.md` de henüz izlenmiyor. İzlensinler mi?
7. **Codex `kod` / `hizli` profilleri** bu makinede yeniden tanımlansın mı?
8. Açık kalan içerik çelişkileri: Ç11 (sınıf sırası), Ç18 (`veri_klasoru.json` var olmayan klasörü gösteriyor), Y8, Y10, Y11.

## (f) Son durumda ajan düzeni

```
Her ajan ──► AGENTS.md  (giriş: okuma listesi, sınır özeti, roller, token, komutlar, rapor iskeleti)
                │
                ├─► hafiza/README.md ─► hafiza/02-kullanici-tercihleri.md      (her oturum)
                │        └─► göreve göre 01 / 03 / 04 / 05 / 06 / 07
                ├─► claude.md                                    (kod ya da belge değişecekse)
                └─► araca özgü:
                     Claude Code : .claude/CLAUDE.md  (kendiliğinden yüklenir; @ ile AGENTS + hafıza README + 02)
                                   + kök claude.md    (kendiliğinden yüklenir)
                     Codex       : AGENTS.md          (kendiliğinden yüklenir) → listeyi elle okur
                     OpenCode    : AGENTS.md + opencode.json "instructions" (hafıza README + 02)
                                   etiket-orkestra ─► .opencode/ORKESTRA_REHBER.md ─► skills: etiket-prompt, etiket-gorsel-plan
                                        ├─► etiket-frontend (skills: etiket-frontend, etiket-uiux)
                                        ├─► etiket-video    (skill: etiket-video)
                                        ├─► etiket-model    (skill: etiket-model)
                                        ├─► etiket-egitim   (skill: etiket-egitim)
                                        └─► etiket-kontrol  (skill: etiket-test; salt okunur; hafiza/04)
Hafızaya yazan: yalnız yönetici ajan (hafiza/README.md "Güncelleme kuralları"); diğerleri raporda "hafızaya işlenecekler".
```

## (g) `git diff --stat` (yalnız dokunduğum dosyalar)

İzlenen ve bu oturumdan önce temiz olan dosyalar:

```
 AGENTS.md         |  81 ++++++++++-
 CHANGELOG.md      |   4 +
 OKUBENI.md        |  13 +-
 PROGRESS.md       |   4 +
 backend/README.md |  12 +-
 claude.md         | 402 ++++++++++--------------------------------------------
 docs/README.md    |   8 +-
 docs/TODO.md      |   4 +-
 opencode.json     |   4 +
 scripts/README.md |   5 +-
 testler/README.md |   2 +
 11 files changed, 193 insertions(+), 346 deletions(-)
```

`claude.md` satır sayısındaki büyük fark biçim temizliğindendir (çift boş satırlar).

Bu oturumdan önce de kaydedilmemiş değişikliği olan izlenen dosyalar (yalnız benim payım; iş öncesi kopyaya göre):

```
 backend/api/README.md | 6 +++++-
 frontend/README.md    | 6 +++---
 docs/TESTING.md       | 4 ++++
```

Git'in izlemediği / yok saydığı dosyalar (iş öncesi kopyaya göre):

```
 .claude/CLAUDE.md                   | 10 insertions(+), 2 deletions(-)
 .opencode/ORKESTRA_REHBER.md        | 10 insertions(+), 4 deletions(-)
 .opencode/agents/etiket-egitim.md   |  3 insertions(+), 1 deletion(-)
 .opencode/agents/etiket-frontend.md |  3 insertions(+), 1 deletion(-)
 .opencode/agents/etiket-kontrol.md  |  2 insertions(+), 2 deletions(-)
 .opencode/agents/etiket-model.md    |  3 insertions(+), 1 deletion(-)
 .opencode/agents/etiket-orkestra.md |  5 insertions(+), 1 deletion(-)
 .opencode/agents/etiket-video.md    |  3 insertions(+), 1 deletion(-)
 hafiza/07-ajan-calisma-duzeni.md    | 11 insertions(+), 6 deletions(-)
 hafiza/README.md                    |  7 insertions(+), 2 deletions(-)
```
