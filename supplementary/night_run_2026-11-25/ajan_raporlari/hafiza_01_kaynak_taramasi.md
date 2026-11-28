# hafıza-arşivci — kaynak taraması raporu (2026-11-25)

Çıktı: `C:\Users\talha\Desktop\etiketleyiciProje\etiketleyicianasürüm\hafiza\` (8 dosya, 745 satır).
Yazılan yerler yalnız `hafiza\` ve bu rapor. Başka dosya değiştirilmedi, taşınmadı, silinmedi; git add/commit yapılmadı;
paket kurulmadı; `D:\` altına yazılmadı.

## 1. Oluşturulan dosyalar

| Dosya | Satır | Konu |
|---|---|---|
| `README.md` | 54 | Dizin, güven etiketleri, güncelleme kuralları |
| `01-proje-ozeti.md` | 91 | Amaç, mimari, çalıştırma/test, klasörler, yollar, makine |
| `02-kullanici-tercihleri.md` | 123 | Onaylanan / reddedilen / tasarım / kodlama / çalışma biçimi |
| `03-kararlar.md` | 96 | Tarihli karar günlüğü |
| `04-sorunlar-ve-nedenleri.md` | 61 | 30 sorun: kök neden, çözüm, kural |
| `05-denenen-yontemler.md` | 115 | 15 deney + yöntem durumu tablosu |
| `06-devam-eden-isler.md` | 98 | Kaydedilmemiş işler, dallar, açık sorular, açık hatalar |
| `07-ajan-calisma-duzeni.md` | 107 | Orkestrasyon, yetki, raporlama, token |

Her oturumda okunacak ikili (README + 02) = 177 satır (hedef ≤ 280).
Etiket sayıları (metinde geçiş sayısı, açıklama satırları dahil; yaklaşık): KESİN ≈ 85, BELGEDE ≈ 115, ÇIKARIM ≈ 25.
`04` ve `05`'teki tablo satırları (≈ 60) dosya başındaki toplu "BELGEDE" etiketine bağlıdır.

## 2. Taranan kaynaklar

### Tamamı okundu
- Kök: `yapılıcak.md`, `claude.md`, `AGENTS.md`, `AKTIF_SORUNLAR.txt`, `CHANGELOG.md`, `PROGRESS.md`, `SONUÇ.md`,
  `OKUBENI.md`, `opencode.json`, `veri_klasoru.json`, `requirements.txt`, `.gitignore`, `pytest.ini`, `.claude\CLAUDE.md`.
- `.opencode\ORKESTRA_REHBER.md`.
- `mdler\GECE_PLANLANAN.md`, `mdler\AL_TURNUVA_PLANI.md`, `mdler\al_literatur\GOREV_ORTAK.md`, `CODEX_GOREV_KOSUCU.md`,
  `CODEX_GOREV_KOSUCU_2.md`.
- `al_turnuva\README.md`, `docs\README.md`, `docs\TODO.md`, `docs\notlar\README.md`, `docs\raporlar\README.md`,
  `docs\literatur\ozgun-yontemler.md`.
- `docs\gece-raporu\`: 00, 01, 07, 11, 12, 13, 14-arayüz, 14-testler, 15.
- Üst klasör: `etiketleyicianasürüm.txt`, `etiketleyici_deney_20261107.txt`, `gece_2026-11-25\ILERLEME.md` (baş kısmı).

### Kısmen okundu (başlıklar + seçilmiş bölümler)
- `docs\CHANGELOG.md` (başlıklar; 2026-11-10, gece özeti, Paket 1/3, v5.7–v5.12.1), `docs\BUG_HISTORY.md` (başlıklar; ~12 kayıt),
  `docs\KNOWN_ISSUES.md` (başlıklar; ~10 bölüm), `docs\ARCHITECTURE.md` (yalnız başlıklar), `docs\literatur\99-karar.md`
  (§1, §5), `mdler\AL_TURNUVA_50_YONTEM.md` (§0–§1, §3–§6; 50 satırlık tablonun ilk 17 satırı), `makalebuldum.md` (ana tablo),
  `docs\makale-sitesi\README.md` (ilk 50 satır), `testler\README.md` (ilk 40 satır),
  `docs\gece-raporu\` 03, 04, 05, 08, 09, 10 (yalnız "kararlar" bölümleri).
- `mdler\al_literatur\codex_*.log` (3 dosya, 0,4–1 MB): yalnız baş ve son 2,5 KB + kullanıcı satırı araması.
  Sonuç: kullanıcı sözü yok; "user" satırı Claude'un Codex'e yazdığı tek cümlelik görevdir.
- Git: `git log --all` (96 commit, 6 dal, 2 etiket), `git status`, `git worktree list`, `git diff --stat 22c7a68 942ebc9`,
  deney dalının belge farkları (`docs\CHANGELOG`, `FEATURES`, `KNOWN_ISSUES`, `BUG_HISTORY`, rapor 07).

### Okunmadı (zaman/bağlam sınırı — hafızada bunlara dayanan madde yok ya da başlık düzeyinde)
- `docs\FEATURES.md`, `docs\TESTING.md`, `docs\harita.md`, `docs\raporlar\*.md` (tek tek), `docs\literatur\01…19-*.md`,
  `docs\literatur\00-liste.md`, `docs\literatur\arama\M1–M3.md`, `docs\makale-sitesi\DENETIM.md`,
  `mdler\al_literatur\c1…c5_*.md`, `CODEX_GOREV_DERS_PPAL.md`, `backend\**\README.md`, `frontend\README.md`,
  `frontend\sayfalar\README.md`, `scripts\README.md`, `.opencode\agents\*.md` ve `skills\*` (yalnız adlar ve iki satır).
  → Markdown düzenleyici ajan bu dosyaları kendi gözüyle taramalı.

### Alt ajanlara yaptırılan (salt okunur Explore ajanları)
- **Deney verisi envanteri** (`D:\testt3`, `D:\etiketleyici_deney_arsivi`): klasör yapısı, özet dosyaları. Sayıların bir
  bölümünü kendim kaynak dosyadan yeniden okuyup doğruladım: iki arşiv deneyinin `sonuc.csv` + `sonuc.json` `ozet`,
  `METRIK_OZET.csv`, `random_100\results.csv` son satırlar, `deney_100_100_800\OKU_BENI.txt`. **Doğrulamadıklarım**
  (hafızada "alt ajan okuması / doğrulanamadı" notuyla): `testt3_egitim` rapor metrikleri, başlangıç modeli satırı
  (0,751 / 0,464), kalibrasyon ECE değerleri, rastgele kollarının yalnız 5 ortak karesi, sınıf örnek sayıları.
- **Oturum kayıtları** (`.codex`, `.local\share\opencode`, `.config\opencode`): aşağıda.

## 3. Erişilemeyen / boş kaynaklar

1. **Eski makinedeki konuşmalar** (`C:\Users\Talha Eser\...`): Claude Code, Codex ve OpenCode oturumlarının hiçbiri bu
   makinede yok. Tüm sqlite/log/json dosyalarında bu yol 0 kez geçiyor.
2. **Bu makinedeki Codex** (`C:\Users\talha\.codex`): 2026-11-22'de yeni kurulmuş; `sessions\`, `history.jsonl`, `AGENTS.md`,
   `memories\` yok; `state_5.sqlite` `threads` 0 satır. `config.toml`'da `[profiles.*]` yok (`kod` / `hizli` profili yok).
3. **Bu makinedeki OpenCode**: `opencode.db` oturum tabloları 0 satır; kayıtlı 2 proje bu projeyle ilgisiz (okunmadı).
   `.config\opencode` altında ayar/ajan/skill yok.
4. **ChatGPT web**: `.codex\.codex-global-state.json` içinde "etiketleyici" adlı bir ChatGPT projesi (2026-10-27) ve
   `codex.db` kataloğunda konuyla ilgili görünen sohbet başlıkları var (ör. "Projeyi Özetle ve Geliştir", "XAI Açıklama
   Yöntemleri", "YOLOv8n Eğitimi"). Yerelde yalnız BAŞLIK var, içerik yok; başlıklar kullanıcı sözü sayılmadı, hafızaya girmedi.
5. **Bu geceki oturumun `.jsonl` dökümü**: talimat gereği açılmadı; kararlar görev metninden alındı.
6. **Başka makine ("metineser", RTX 5070)**: 2026-11-17/18 deneylerinin kodu (`gece_calisma_20261117`, `xai_yetersiz` ve
   `aktif_xai` kolları) ne ana depoda ne deney dalında var. Yalnız çıktıları `D:\etiketleyici_deney_arsivi`'nde.
7. **Eski makinenin `%TEMP%` çıktıları**: `abdul_deney_cikti\kisa|duman|gece`, `gece2\` (kuyruk betikleri, analiz, durum).
   Kısa deneyin `sonuc.json` kopyası `frontend\sayfalar\al-lab-sonuc.json` olarak duruyor.
8. **`Drone_XAI_Bildiri_Projesi(_duzeltilmis)`** klasörü: `D:\testt3` dosyalarında atıf var, diskte yok.
9. **`docs\notlar\sıra1.txt`, `sıra2.txt`**: `docs\notlar\README.md` anlatıyor ama klasörde yalnız `README.md` var.
10. **`D:\testt3\nms_tekrar_test_sonuclari`**: boş klasörler; içerik yok.
11. `docs\gece-raporu\16-tam-deney-ve-yeni-yontemler.md` ve `17-al-turnuvasi.md`: planlarda adı geçiyor, yok.

**Gizlilik notu:** Oturum taraması yapan alt ajan, klasör yapısını çıkarırken `C:\Users\talha\.config\opencode\service.json`
dosyasını (bir servis parolası içeriyor) istemeden bir kez okuduğunu bildirdi. İçerik bana aktarılmadı, hiçbir dosyaya
yazılmadı. `.codex\auth.json` ve `.sandbox-secrets\` açılmadı. `mdler\GECE_PLANLANAN.md`'deki ağ adları hafızaya alınmadı.

## 4. Belgeler arası ÇELİŞKİLER ve bayat bilgiler (Markdown düzenleyici ajan için girdi)

### 4.1 Sayılar
| # | Çelişki | Nerede | Gözlenen |
|---|---|---|---|
| Ç1 | Blueprint sayısı "15" | `OKUBENI.md:18`, `backend\README.md:16,25`, kök `CHANGELOG.md:18` | `backend\api\` altında `Blueprint(` içeren 17 modül (`deney`, `kare_demo`, `kare_secim` eklendi; `takip` silindi). Çalışan uygulamada sayım yapılmadı (sistem Python'unda flask yok; `.venv-test` kullanılmadı) |
| Ç2 | Rota sayısı 112 / 106 / 80 | kök `CHANGELOG.md:18` (112), `docs\CHANGELOG.md:336,346` (112), `backend\api\README.md:24` ve `docs\CHANGELOG.md:279` (106), `docs\raporlar\ANALIZ_RAPORU.md:51` (80) | Farklı tarihlerin sayıları; güncel değer ölçülmedi |
| Ç3 | Test sayıları | `PROGRESS.md` (408/2), rapor 12 (413), 13 (415), `14-son-kontrol-testler.md` (418 + 32 e2e = 450), codex günlüğü (419), `GECE_PLANLANAN.md` (424/427/436, deney dalı), `ILERLEME.md` (437/2/32 e2e) | Zamanla arttı; e2e 31 ↔ 32 |
| Ç4 | Makale sayısı | rapor 06 ve `00-SABAH-OKU` (19 doğrulandı, 9 okundu), `makalebuldum.md` ve commit `c40b50f` (14 makale), `AL_TURNUVA_50_YONTEM.md` (~95 makale, 50 yöntem), `SONUÇ.md` ("16 `makaleler.json`'da yok") | Kapsamları farklı ama belgelerde açıklanmıyor |
| Ç5 | Isı haritası varsayılanı | rapor 08 §4 ("varsayılan 500") ↔ commit `9047d85`, `AKTIF_SORUNLAR.txt`, rapor 15 (200) | Güncel: 200 |
| Ç6 | Turnuva tekrar/yöntem sayısı | `AL_TURNUVA_PLANI.md` (35 yöntem, 3 tekrar), `CODEX_GOREV_KOSUCU.md` (aşama 1: 3 seed) ↔ `AL_TURNUVA_50_YONTEM.md`, `CODEX_GOREV_KOSUCU_2.md`, `al_turnuva\README.md` (50 yöntem, 5 seed) | Eski plan "yerini aldı" notu yalnız yeni belgede; eski belgede işaret yok |
| Ç7 | Sınıf örnek sayısı | `D:\testt3\XAI_ARASTIRMA_CIKTI\00_veri_denetimi.json` (0: 3452) ↔ `testt3_egitim\...\hazirlama_raporu.json` (0: 3589) | Alt ajan okuması; neden doğrulanmadı |

### 4.2 Sürüm ve ad
| # | Çelişki | Nerede |
|---|---|---|
| Ç8 | `claude.md` başlığı "YOLO Labeling Tool v5.6"; güncel durum v5.15 + sonrası | `claude.md:1`; `docs\CHANGELOG.md` |
| Ç9 | `OKUBENI.md`: yapı başlığının altında "v5.11" ile başlıyor, sonra "Etiketleyici (sürüm 4.5.1)"; v5.12–v5.15 ve gece işleri yok | `OKUBENI.md:39,54` |
| Ç10 | `OKUBENI.md` kaldırılmış özellikleri güncelmiş gibi anlatıyor: `/modeller` sayfası, "Takip önizleme" (`/takip-onizleme`), ayrı "Video araçları" sayfası, "Koyu ve açık tema", yazı tipi "Barlow" | `OKUBENI.md` "v4.7", "v4.6"; karşıtı `docs\notlar\README.md`, `docs\CHANGELOG.md` v5.7 / v5.12 / v5.14 |
| Ç11 | Sınıf sırası: "0 insan, 1 tasit" ↔ "Teknofest sırası tasit=0, insan=1" (betik) ↔ arşiv verisi `teknofest_birlesik` 0=tasit, 1=insan ↔ `D:\testt3\testt3_veri\classes.txt` insan, tasit | `OKUBENI.md:167,504,462`; arşiv `sonuc.json` |
| Ç12 | Dosya adı büyük/küçük harf: git'te `claude.md`; `docs\KNOWN_ISSUES.md` ve araçlar "CLAUDE.md" diyor; ayrıca ayrı bir `.claude\CLAUDE.md` var. İki dosyanın rolü hiçbir yerde açıklanmıyor | kök; `.claude\` |
| Ç13 | Dal adı "main" ↔ gerçek dal `master` | `docs\gece-raporu\00-SABAH-OKU.md:3`, §6 madde 5 |
| Ç14 | "`gece-2026-11-06` … `main`'e birleştirilmedi" ↔ dal master'ın geçmişinde (birleşmiş) | `00-SABAH-OKU.md:3`; `git log` |
| Ç15 | Ana klasör adı: belgelerde `etiketleyici/`, `etiketleyici_v5_15`, `etiketleyici_v5_11_claude - Kopya` ↔ güncel `etiketleyicianasürüm` | `OKUBENI.md:11`; `mdler\GECE_PLANLANAN.md`; `ILERLEME.md` "Sabit bilgiler" |

### 4.3 Bayat yollar
| # | Bayat yol | Nerede | Güncel |
|---|---|---|---|
| Ç16 | `Downloads/testt3` (gerçek veri) | `.claude\CLAUDE.md`, `SONUÇ.md`, `docs\gece-raporu\00`, `01`, `docs\literatur\00-liste.md` vb. | `D:\testt3` |
| Ç17 | `C:\Users\Talha Eser\...` | `OKUBENI.md:50`, kök `CHANGELOG.md:37` (yedek yolu), `veri_klasoru.json`, `docs\gece-raporu\ekran\e2e-*.json`, `frontend\sayfalar\al-lab-sonuc.json`, codex günlükleri | Bu makinede yok |
| Ç18 | `veri_klasoru.json` → `...\Temp\abdul_e2e\d1` (e2e testinden kalma; `git status`'ta değişmiş görünüyor) | kök | Uygulama açılışta var olmayan klasörü gösterecek (denenmedi) |
| Ç19 | `Surumler/etiketleyici_v5_15/...`, `%TEMP%/gece2/kuyruk5.sh`, `internet_bekci.ps1`, `%TEMP%/abdul_deney_*` | `mdler\GECE_PLANLANAN.md` | Yok |
| Ç20 | `etiketleyicianasürüm.txt`: "yanındaki `etiketleyici_deney_calistir` ve `gece-c-arka`" ve "içindeki `gereksiz_silinebilir`" | üst klasör | İkisi de artık `gereksiz\` altında |
| Ç21 | `.gitignore` satırı `gereksiz_silinebilir/` | kök | Klasör taşındı |
| Ç22 | `static/...` yolları | `docs\raporlar\*`, `docs\CHANGELOG.md` eski kayıtlar, `docs\TODO.md:26` | `frontend/` (raporlar için "düzeltilmez" notu var; TODO satırı güncel belgede) |
| Ç23 | `.opencode\ORKESTRA_REHBER.md` `RULES.md`'ye atıf yapıyor; `01-baslangic.md` `RULES.md`, `AUDIT.md` yok diyor | ilgili dosyalar | Yok |

### 4.4 Durum bilgisi çelişkileri
| # | Çelişki | Nerede |
|---|---|---|
| Ç24 | "DINOv2 kurulmadı" ↔ deney dalında kuruldu (D2, `aa282cc`) | `AKTIF_SORUNLAR.txt` "KARAR" ↔ `mdler\GECE_PLANLANAN.md` |
| Ç25 | "G6 TracIn: Yapılmadı (TODO)" ↔ deney dalında yapıldı (D3, `a09c42b`) | `PROGRESS.md`, `docs\TODO.md:48` ↔ deney dalı |
| Ç26 | "3 özgün yöntemden TracIn (G6) denenecek": TracIn üç özgün yöntemden (DKS/ÖTS/OSS) biri değil | `AKTIF_SORUNLAR.txt` "KARAR" ↔ `docs\literatur\ozgun-yontemler.md` |
| Ç27 | "tam deney şimdilik hayır" ↔ aynı tarihli gece deneyi planı | `AKTIF_SORUNLAR.txt` ↔ `mdler\GECE_PLANLANAN.md` |
| Ç28 | `AKTIF_SORUNLAR.txt` tarihi 2026-11-07; 2026-11-09/10 işleri (turnuva, Atlas) ve bugünkü taşıma yok | kök |
| Ç29 | `14-son-kontrol-testler.md` kendi içinde çelişkili: "YÜKSEK önemli hata" + "450 test geçti"; `AKTIF_SORUNLAR.txt` aynı konuyu "DÜŞÜK, ürün hatası değil" sayıyor | `docs\gece-raporu\` |
| Ç30 | `.opencode` rehberi iki zorunlu onay ve netleştirme sorusu ister ↔ 2026-11-25 gece kuralı "soru sorma, onay isteme" | `.opencode\ORKESTRA_REHBER.md` ↔ kullanıcı kararı |
| Ç31 | `.claude\CLAUDE.md` "Codex (`--profile kod`/`hizli`)" ↔ bu makinede o profiller yok | `.claude\CLAUDE.md` ↔ `.codex\config.toml` |
| Ç32 | `al_turnuva\README.md` "~12 GB VRAM önerilir", planlar RTX 5070 ↔ bu makine RTX 3050 6 GB, torch CPU; `01-baslangic.md` "torch 2.14 (CUDA açık)" eski makineye ait | ilgili dosyalar |
| Ç33 | Turnuva komut bayrakları: `AL_TURNUVA_50_YONTEM.md` §5 `--kaynak <klasör>` ve §3 "`--yeniden`" ↔ `al_turnuva\README.md` `--yol`, varsayılan sıfırdan eğitim, `--ince-ayar` | `mdler\` ↔ `al_turnuva\` |
| Ç34 | Deney dalının `docs\*.md` dosyaları ile master'ın kaydedilmemiş `docs\*.md` değişiklikleri aynı dosyalarda ayrışmış | iki çalışma kopyası |

### 4.5 Düzen / biçim sorunları
- `docs\README.md`: dosya listesi `gece-raporu\`, `literatur\`, `makale-sitesi\` klasörlerini içermiyor; "kökte OKUBENI, CHANGELOG,
  claude.md kalır" diyor, oysa kökte ayrıca `AGENTS.md`, `AKTIF_SORUNLAR.txt`, `PROGRESS.md`, `SONUÇ.md`, `makalebuldum.md`,
  `yapılıcak.md` var; "Adım 8'de … eklenecek" cümlesi gerçekleşmiş bir işi gelecek zamanla anlatıyor.
- İki ayrı `CHANGELOG.md` (kök ve `docs\`); kökteki eski "v5.1 hazırlık / yedek" kaydını ve bayat yedek yolunu taşıyor.
- `claude.md`: Markdown işaretleri kaçışlı (`\#`, `\-`, `\---`) ve her satır arası çift boş; başlıklar düz metin olarak görünür.
- `yapılıcak.md` satır 7: `&#x20;` artığı. (Kullanıcının birincil kaynağı — içeriği değiştirilmemeli.)
- `docs\KNOWN_ISSUES.md`, `docs\BUG_HISTORY.md`, `docs\CHANGELOG.md`: başlık düzeyleri karışık (`#` ve `##`), tarih sırası
  karışık (yeni kayıtlar hem başa hem sona eklenmiş), Türkçe/İngilizce karışık, başlıksız paragraflar var.
- `SONUÇ.md` (kök): tek bir OpenCode alt görevinin raporu; kökte kalmış, izlenmiyor.
- `.gitignore` `.opencode/` klasörünü yok sayıyor → OpenCode ajan/skill tanımları sürüm denetiminde değil (yalnız
  `yedek_git_disi_20261125\`'te yedekli). `mdler\` ve `al_turnuva\` izlenmiyor. `hafiza\` yok sayılmıyor (izlenebilir).
- `OKUBENI.md` klasör ağacı `al_turnuva\`, `mdler\`, `hafiza\`, `.opencode\`'u içermiyor.
- `docs\notlar\README.md` var olmayan `sıra1.txt` / `sıra2.txt` dosyalarını anlatıyor.

## 5. Emin olamadığım noktalar

1. `yapılıcak.md` satır 26 "mns kesinlikle olsun": NMS olduğu ÇIKARIM; hangi özelliğin istendiği belirsiz.
2. Turnuva planını (35 → 50 yöntem) kullanıcının onaylayıp onaylamadığı: belge "onay bekliyor" diyor, sonrası yok.
3. 2026-11-07 gece deneyinin (9 × 3) hiç başlatılıp başlatılmadığı: rapor ve çıktı yok.
4. Kullanıcının dört temadan hangisini tercih ettiği ve gece 2026-11-06 çıktılarını beğenip beğenmediği: kaynak yok.
5. `claude.md` içindeki kuralların hangilerinin kullanıcının kendi sözü olduğu: yalnız "v5.7 design system was approved by
   the user" cümlesi açık onay bildiriyor; diğerleri BELGEDE olarak etiketlendi. Commit `890230b` (drone örneği yok, etiketle
   karşılaştırma) büyük olasılıkla kullanıcı isteğiydi ama kanıtı yok → BELGEDE bırakıldı.
6. `AKTIF_SORUNLAR.txt` "KARAR" bölümündeki maddelerin kullanıcının mı yöneticinin mi kararı olduğu: BELGEDE bırakıldı.
7. `testt3_egitim` rapor metriklerinin (mAP50 0,957) doğrulama mı test mi olduğu; pilot (D-02) değerlendirme seti.
8. 2026-11-17/18 deneylerinin hangi kod sürümüyle ve kim tarafından koşulduğu (yalnız dosya yolları biliniyor).
9. "KESİN (belge)" alt etiketi benim eklememdir: kullanıcı onayını/kararını bir belge bildiriyor ama kullanıcının kendi
   cümlesi yok. Orkestratör bunu KESİN ya da BELGEDE'ye indirgemek isteyebilir (7 madde: `02` A10, A11, C1; `03` K-RF-4,
   K-RF-6, K-V57-1 ve `02`'deki tekrarları).
10. Güncel blueprint ve rota sayısı çalışan uygulamadan ölçülmedi (Ç1, Ç2).

## 6. Öneriler (uygulanmadı)

- `AGENTS.md` / `claude.md` / `.claude\CLAUDE.md` başına tek satır: "Önce `hafiza/README.md` ve
  `hafiza/02-kullanici-tercihleri.md` oku." (Bu dosyalar başka ajanın işi; dokunmadım.)
- `hafiza\` klasörünün git'e eklenmesi kullanıcı kararıdır (şu an izlenmiyor).
- Gece bitince `06-devam-eden-isler.md` §7 ve `03-kararlar.md` güncellenmeli.
