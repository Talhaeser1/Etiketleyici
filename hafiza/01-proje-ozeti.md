# 01 — Proje özeti

Son güncelleme: 2026-11-25. Etiketler: KESİN / BELGEDE / ÇIKARIM (bkz. `README.md`).

## Amaç

- **KESİN** — Profesyonel, "eşi benzeri olmayan" bir YOLO etiketleme programı; ana amaç: 100 etiket alındıktan sonra
  alınacak **sonraki 100 etiketin en verimli kareler olması** (aktif öğrenme). Kaynak: `yapılıcak.md` satır 26, 34.
- **KESİN** — Hedef kitle MYO öğrencileri: her yöntem ne olduğu ve nasıl çalıştığı bilinmeden kullanılacak diye
  etkileşimli ve sade anlatılmalı ("sen bunu myo öğrencilerine hazırlıyorsun bunu unutma"). Kaynak: `yapılıcak.md` satır 26.
- **KESİN** — Arkadaşlarla internet üzerinden ortak etiketleme isteniyor; kota sınırlı, tüm görüntüler herkese
  gönderilmek istenmiyor (araştırma sürüyor). Kaynak: 2026-11-25 Claude Code oturumu, kullanıcı mesajı.
- **BELGEDE** — Araştırma yönü: sonuçlar bir bildiri/makaleye dönüşebilir ("yayın fırsatı"; eski klasör adı
  `Drone_XAI_Bildiri_Projesi`). Kaynak: `mdler/AL_TURNUVA_50_YONTEM.md` Bölüm 1 sonu; `D:\testt3\deney_rastgele_yeni\NOTLAR.txt`.
- **BELGEDE** — Veri: 4K drone videosu kareleri, 2 sınıf (`insan`, `tasit`); Teknofest sınıf sırası betiği var
  (`scripts/sinif_sirasi_duzelt.py`). Kaynak: `OKUBENI.md` "Dosyalar"; `D:\testt3\testt3_veri\classes.txt`.

## Mimari (özet; ayrıntı `docs/ARCHITECTURE.md`, her klasörün `README.md`'si)

- **BELGEDE** — Flask arka uç + vanilla JS ön yüz + Ultralytics YOLO/PyTorch. Yerel sunucu, `http://127.0.0.1:5000`.
  Kaynak: `.claude/CLAUDE.md`; `OKUBENI.md` başı.
- **BELGEDE** — Katmanlar: `backend/api` (Flask blueprint, yalnız HTTP) → `backend/servisler` (mantık) →
  `backend/depolama` (disk) → `backend/utils` (saf yardımcı). `backend/cekirdek` (config, durum, yetki) her katmandan
  içe alınabilir. İşçiler (`backend/isciler`) ayrı süreçtir: `python -m backend.isciler.<ad>`. Kaynak: `claude.md` "Project Structure".
- **BELGEDE** — URL'ler değişmez (blueprint'e `url_prefix` verilmez); etiketçinin çağırabildiği uçlar
  `ETIKETCI_UCLARI` (`backend/cekirdek/yetki.py`) listesindedir, yoksa 403. Kaynak: `claude.md` "Project Structure".
- **BELGEDE** — Roller: yalnız 127.0.0.1 yöneticidir; tünelden gelen etiketçi yalnız Etiket sekmesini görür.
  Tünel: Cloudflare (`--tunel` geçici adres, `--public-url` kalıcı alan adı). Kaynak: `OKUBENI.md` "v4.0: etiketçi modu".
- **BELGEDE** — Ön yüz: `frontend/` klasörü `/static/...` adresinden sunulur; tasarım sistemi `frontend/tasarim.css` +
  `tasarim.js`; ortak düğme geri bildirimi `frontend/ortak-dugme.js`; tek model seçici `frontend/model-secici.js`.
- **BELGEDE** — Sayfalar: Etiketleme, Video, Kare Çıkarma, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar,
  AL Laboratuvarı (`/al-lab`, yalnız yönetici). Kaynak: `docs/gece-raporu/14-son-kontrol-arayuz.md`; `docs/CHANGELOG.md` v5.7.
- **BELGEDE** — `al_turnuva/`: uygulamadan bağımsız aktif öğrenme deney koşucusu (backend'i içe almaz). Kaynak: `al_turnuva/README.md`.
- **BELGEDE** — `docs/makale-sitesi/`: çevrimdışı "Aktif Öğrenme Atlası"; `build.py` aynı kaynaktan
  `frontend/sayfalar/al-lab-atlas/` kopyasını üretir (elle düzenlenmez). Kaynak: `docs/makale-sitesi/README.md`.

## Çalıştırma ve test

| İş | Komut (proje kökünden) | Kaynak |
|---|---|---|
| Uygulama | `python run.py --images "<klasör>"` (`python app.py ...` aynı) | `OKUBENI.md` başı |
| Birim testleri | `python -m pytest testler -q` | `AGENTS.md` §6 |
| Tarayıcı testleri | `python -m pytest testler/e2e -m e2e -q` (Playwright; varsayılan koşuda seçilmez) | `pytest.ini`; `docs/gece-raporu/00-SABAH-OKU.md` §4 |
| Turnuva testleri | `python -m pytest al_turnuva/testler -q` | `al_turnuva/README.md` |
| Makale sitesi | `python docs/makale-sitesi/build.py` | `docs/makale-sitesi/README.md` |

- **BELGEDE** — 2026-11-25 ölçümü (taşıma öncesi = sonrası): `testler` 437 geçti / 2 atlandı / 32 e2e seçilmedi;
  `al_turnuva` 103 geçti. Kaynak: `..\gece_2026-11-25\ILERLEME.md` "Kayıtlar".
- **KESİN** — Test bağımlılıkları üst klasördeki `.venv-test` sanal ortamındadır. Kaynak: 2026-11-25 oturumu, kullanıcı mesajı.
- **BELGEDE** — Playwright'ın kendi Chromium'u bu makinede eksik; yüklü Edge `channel="msedge"` ile çalışıyor;
  kota nedeniyle yeni indirme yapılmaz. Kaynak: `..\gece_2026-11-25\ILERLEME.md`.
- **BELGEDE** — `testler/duman_testi.py`, `veri_klasoru.json`'un üzerine yazar; sonra elle geri konmalı. Kaynak: `docs/KNOWN_ISSUES.md` "v5.12 — Tema".

## Klasör düzeni (2026-11-25 sonrası adlar)

Üst klasör: `C:\Users\talha\Desktop\etiketleyiciProje`

| Yol | Ne | Not |
|---|---|---|
| `etiketleyicianasürüm\` | Ana proje, git deposu (dal `master`, `22c7a68`) | Eski ad: `etiketleyici_v5_11_claude - Kopya` |
| `etiketleyici_deney_20261107\` | git worktree, dal `deney-2026-11-07` (master'da olmayan 4 commit) | SİLME; `etiketleyici_deney_20261107.txt` |
| `gereksiz\` | Taşınan gereksiz dosyalar ve eski worktree'ler (`gece-c-arka`, `etiketleyici_deney_calistir`, ajan worktree'leri) | Kalıcı silme yok |
| `yedek_git_disi_20261125\` | Git dışı yedek: `.pt` dosyaları, `weights\`, `calisma\`, `.opencode\`, tüm dalların bundle'ı | `ILERLEME.md` |
| `gece_2026-11-25\` | Bu gecenin raporları, taslaklar, geçici kopyalar | |
| `.venv-test\` | Test sanal ortamı | |

Ana proje içi: `backend/`, `frontend/`, `testler/`, `scripts/`, `docs/`, `weights/`, `al_turnuva/`, `mdler/`
(planlar ve Codex görev/günlük dosyaları), `hafiza/` (bu klasör), `.opencode/` (OpenCode ajan/skill tanımları).

Git etiketleri (geri dönüş): `geri-donus-20261125-master` → `22c7a68`; `geri-donus-20261125-calisma-agaci` → `f565edc`.

## Önemli yollar

- **KESİN** — Test verisi `D:\testt3` (orijinal değiştirilmez); deney arşivi `D:\etiketleyici_deney_arsivi`. Kaynak: 2026-11-25 oturumu.
- **BELGEDE** — Uygulama, veri klasörünün yanına `<klasör>_calisma` yazar (modeller, tahminler, ayarlar). Kaynak: `OKUBENI.md` "Çalıştırma".
- **BELGEDE** — Belgelerdeki `C:\Users\Talha Eser\...`, `Downloads\testt3`, `Surumler\etiketleyici_v5_15\...`,
  `%TEMP%\abdul_*` yolları ESKİ makineye aittir; bu makinede yoktur. `veri_klasoru.json` hâlâ eski bir `%TEMP%` yolunu gösterir.
  Kaynak: `veri_klasoru.json`; `mdler/GECE_PLANLANAN.md`.

## Makine

- **KESİN** — Yeni makine: i5-12450HX, 7,7 GB RAM, RTX 3050 6 GB; şu an torch CPU sürümü kurulu. Kaynak: 2026-11-25 oturumu.
- **BELGEDE** — Python 3.12.10 (2026-11-25 `python --version`).
- **BELGEDE** — Ağır deneyler başka bir makinede (RTX 5070 12 GB, "ev bilgisayarı") koşturuldu/planlandı; o makineye
  buradan erişim yok. Kaynak: `mdler/AL_TURNUVA_PLANI.md` §7; `D:\etiketleyici_deney_arsivi\*\sonuc.json` (`ayar`, GPU alanı).
- **BELGEDE** — Bulut seçeneği: Colab (600 birim) plan belgesinde anılıyor. Kaynak: `mdler/AL_TURNUVA_PLANI.md` §7.

## Sürüm

- **ÇIKARIM** — Güncel uygulama sürümü v5.15 + 2026-11-06/07 gece işleri + (kaydedilmemiş) 2026-11-09/10 turnuva ve Atlas.
  `claude.md` başlığı hâlâ "v5.6" der (bayat). Kaynak: `docs/CHANGELOG.md` başlıkları; commit `213e258`.
