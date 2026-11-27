# 06 — Devam eden işler, yarım kalanlar, sıradaki adımlar

Son güncelleme: 2026-11-25 (gece çalışması sürerken). Oturum sonunda güncellenir.
Etiketler: KESİN / BELGEDE / ÇIKARIM. Tamamlanan madde silinmez; `~~üstü çizilir~~`, tarih ve kaynak yazılır.

## 1. Kaydedilmemiş (commit edilmemiş) çalışma — ana proje, dal `master`

**BELGEDE** — `git status` (2026-11-25): master son commit `22c7a68` (2026-11-07). Üstünde kaydedilmemiş işler var;
hepsi `geri-donus-20261125-calisma-agaci` etiketinde (`f565edc`) yedekli.

| İş | Tarih | Dosyalar | Durum |
|---|---|---|---|
| AL turnuva koşucusu | 2026-11-09 | `al_turnuva/` (izlenmiyor), `mdler/` (izlenmiyor) | Kod + 103 test; hiç koşturulmadı |
| Makale sitesi dersleri (SHIFT, Active Teacher, PPAL, CALD, MaxHerding) | 2026-11-09/10 | `docs/makale-sitesi/` (değişmiş + yeni) | Bitti görünüyor; commit yok |
| Atlas'ın uygulamaya aktarımı | 2026-11-10 | `backend/depolama/atlas.py`, `backend/api/sayfalar.py`, `frontend/sayfalar/al-lab-atlas/`, `al-lab-kopru.css`, `testler/test_al_lab_atlas.py` | Bitti görünüyor; commit yok |
| Belgeler | 2026-11-09/10 | `docs/ARCHITECTURE.md`, `CHANGELOG.md`, `FEATURES.md`, `KNOWN_ISSUES.md`, `TESTING.md`, `.gitignore` | Değişmiş |
| `SONUÇ.md` | 2026-11-07 | kök | Bir OpenCode alt görevinin (W1) raporu; kökte kalmış |

**Commit kararı kullanıcıya aittir** (ajanlar izinsiz commit/push yapmaz).

## 2. Birleştirilmemiş dallar

| Dal | Konum | İçerik | Durum | Kaynak |
|---|---|---|---|---|
| `deney-2026-11-07` (`942ebc9`) | `..\etiketleyici_deney_20261107` (worktree) | D1 özgün yöntemler (DKS/ÖTS/OSS), D2 DINOv2, D3 TracIn, D6 tekil havuz/çok tur/eşli istatistik; 31 dosya, +1009/−53 | master'da YOK; **korunacak (KESİN)**; birleştirme kararı kullanıcıya sorulacak | `..\etiketleyici_deney_20261107.txt`; `mdler/GECE_PLANLANAN.md` madde 4 |
| `gece-2026-11-06` (`b45c992`) | yalnız dal | Gece işleri | master'ın geçmişinde (birleşmiş) | `git log` |
| `gece-c-arka`, `worktree-agent-a3c0…`, `worktree-agent-a54d…` | `..\gereksiz\` altında worktree | 2026-11-06 ajan dalları | master'a birleştirilmiş (`504f9bb`, `66f56d9`, `32c49f6`) | `git log` |
| `etiketleyici_deney_calistir` (`aa282cc`, kopuk HEAD) | `..\gereksiz\` | Deneyin çalıştığı donmuş kopya | Arşiv | `mdler/GECE_PLANLANAN.md` |

Not: deney dalı master'dan sonra oluşan kaydedilmemiş işlerle (bölüm 1) aynı dosyalara dokunuyor
(`docs/*.md`, `backend/api/README.md`); birleştirmede çakışma beklenir (**ÇIKARIM**).

## 3. Açık araştırma soruları

1. **KESİN (hedef) / açık soru** — Sonraki 100 etiketi rastgeleden daha verimli seçen bir yöntem var mı? Şu ana kadar
   bulunamadı (bkz. `05-denenen-yontemler.md`).
2. **BELGEDE** — "Neden rastgeleyi geçemiyoruz?" için üç aday neden: benzer kareler, zayıf model, küçük sınav seti/gürültü.
   D6 araçları (tekil havuz, çok tur, eşli GA) bunları ayırmak için yazıldı ama koşturulmadı. Kaynak: `mdler/GECE_PLANLANAN.md` madde 0.
3. **BELGEDE** — Kod mu bozuk, veri mi böyle? Turnuva (VOC/COCO) bunu ayırmak için planlandı; plan "onay bekliyor",
   hiçbir aşama koşmadı. Kaynak: `mdler/AL_TURNUVA_PLANI.md` §1, §9.
4. **BELGEDE** — Denenmemiş adaylar: DKS, ÖTS, OSS, tipik_dino, SHIFT, komşu bastırma, sahte etiket kolu, TracIn tabanlı seçim.
5. **BELGEDE** — 2026-11-17/18 deneylerindeki XAI tabanlı seçim (`xai_yetersiz`) mAP50'de rastgelenin biraz üstünde,
   mAP50-95'te değil; tek tekrar. Kodu bu depoda yok. Kaynak: `D:\etiketleyici_deney_arsivi\*\sonuc.csv`.
6. **BELGEDE** — SAHI ancak parçalarla eğitilmiş modelde işe yarar; "SAHI eğitim verisi hazırla" adımı TODO. Kaynak: `docs/TODO.md` "SAHI (v5.15 sonrası)".
7. **KESİN** — Arkadaşlarla internet üzerinden ortak etiketleme: kota sınırlı, tüm görüntüler gönderilmeyecek. Araştırma
   bu gece sürüyor (`..\gece_2026-11-25\ajan_raporlari\online_*.md`). Mevcut altyapı: Cloudflare tüneli + etiketçi modu
   (ziyaretçiye JPEG kalite 80, önceden yükleme). Kaynak: OTURUM 2026-11-25; `OKUBENI.md` "v4.0", "v4.2".

## 4. Kullanıcıdan karar bekleyenler

| # | Soru | İlk soruldu | Kaynak |
|---|---|---|---|
| 1 | `deney-2026-11-07` dalı master'a birleştirilsin mi? | 2026-11-07 | `mdler/GECE_PLANLANAN.md` madde 4 |
| 2 | Turnuva planı (50 yöntem, VOC/COCO, RTX 5070 / Colab) onaylanıyor mu? | 2026-11-07 / 11-09 | `mdler/AL_TURNUVA_PLANI.md` §9 |
| 3 | Kaydedilmemiş 2026-11-09/10 işleri commit edilsin mi? | 2026-11-25 | bölüm 1 |
| 4 | Açıklama paneli etiketçilere de görünsün mü? | 2026-11-06 | `docs/literatur/99-karar.md` §5 "Açık sorular" 5 |
| 5 | Çağıranı olmayan uçlar silinsin mi ("adres değişmemeli" kuralı nedeniyle karar gerekli) | 2026-11-06 | `docs/TODO.md` satır 27 |
| 6 | `frontend/themes/*.css` ve `--theme` enjeksiyonu kaldırılsın mı? (şimdilik yerinde — KESİN) | v5.12 | `docs/TODO.md` satır 26 |
| 7 | Master'da DINOv2 (`transformers`) kurulsun mu? | 2026-11-06 | `docs/gece-raporu/00-SABAH-OKU.md` §6 madde 3 |
| 8 | Bu makinede torch'un CUDA sürümü kurulsun mu? (şu an CPU) | 2026-11-25 | OTURUM 2026-11-25 (makine bilgisi); **ÇIKARIM:** GPU işleri bunu gerektirir |

## 5. Bilinen açık hatalar (özet; tam liste `docs/KNOWN_ISSUES.md`, `AKTIF_SORUNLAR.txt`)

**ORTA** (`AKTIF_SORUNLAR.txt`, 2026-11-07)
- `#dlgDuzen` "Veri setini tek klasörde topla" penceresi açılışta arka planı kilitliyor (masaüstünde doğrulanmalı).
- Bazı düğmeler (Klasör seç, Resimleri Yükle, Analiz Et, Link oluştur) headless testte 1,5 sn'de bitmiyor (masaüstünde doğrulanmalı).
- SAHI, tam kareyle eğitilmiş modelde kötüleştiriyor.

**DÜŞÜK**
- Testlerde sahte süreç nesnesi `tur.py` izleyicisinde uyarı üretiyor (ürün hatası değil).
- Model sekmesinde dosya seçmeden "Modeli kütüphaneye ekle" konsola hata yazıyor.

**Diğer** (`docs/KNOWN_ISSUES.md`)
- Uygulama genelinde ortak GPU rezervasyonu yok ("G3").
- Mobilde (390 px) etiketleme tuvali 0–2 px ("v5.12 — Tema").
- Veri seti seçilmeden `/api/davranis.csv` ve `/api/davranis_ozet` 500 ("Refactor Adım 2").
- `duman_testi.py` `veri_klasoru.json`'u eziyor ("Paket 1").
- Ağırlık silme geri alınamaz, yedek almaz ("Paket 3") — kullanıcının "kalıcı silme yok" tercihiyle çelişir (**ÇIKARIM**; düzeltme istenmedi).
- Atlas HTML dosyaları etiketçilere açık `/static/...` yolundan erişilebilir (içerik eğitim amaçlı) ("Atlas", 2026-11-10).
- OpenCV `mp4v` videoları tarayıcıda oynamaz (ffmpeg yoksa).
- AL Laboratuvarı, sunucu yeniden başlayınca son deneyi bulamaz ("G5").

**KESİN** — Mevcut hatalar kendiliğinden düzeltilmez; düzeltme için kullanıcı isteği gerekir (OTURUM 2026-11-25).

## 6. Yapılacaklar (belgelerde yazan; öncelik sırası kullanıcıya ait)

- `docs/TODO.md`: taşıma "Geri al" düğmesi; SAHI dilimli ince ayar; sınıf silme/yeniden numaralama akışı; mobil etiketleme
  düzeni; tema tercihini sunucuda saklama; ölü kod temizliği kalanları; `/api/deney/son`; AL Lab "açıklama araçları" kartı.
- `mdler/GECE_PLANLANAN.md`: gece deneyi (D6 → 9×3 eğitim → rapor 16 → analist) — **uzun eğitim; 2026-11-25 kararıyla
  kullanıcı açıkça istemeden başlatılmaz.** Belgedeki yollar ve `kuyruk5.sh` eski makineye ait.
- `mdler/AL_TURNUVA_50_YONTEM.md` §5: turnuva aşamaları (RTX 5070 gerekir; bu makine 6 GB).

## 7. 2026-11-25 gece çalışmasının sonucu (güncellendi: 2026-11-25 sabah)

**BELGEDE** — Kaynak: kökteki `GECE_RAPORU.md` (özet ve dizin), `ONLINE_ETIKETLEME_RAPORU.md`,
`..\gece_2026-11-25\ajan_raporlari\` (ayrıntı). Gece işi bitti; kaynak kodda değişiklik yapılmadı, bulguların hiçbiri
düzeltilmedi (düzeltme için kullanıcı isteği gerekir).

Bu geceden kalan açık işler (hepsi öneri; sıra ve karar kullanıcıya ait):

- ~~Kare adının büyük/küçük harfiyle sahiplik ve test seti korumasının atlanması~~ ve ~~testlerin gerçek
  `calisma\durum.json` tur geçmişini silmesi~~ — 2026-11-25'te kullanıcı isteğiyle düzeltildi (`04` S31, S32;
  bağımsız doğrulama `..\gece_2026-11-25\ajan_raporlari\dogrulama_02_duzeltmeler.md`).
- ~~Aynı köklü ikinci resimle ortak etiketin ezilmesi~~, ~~`/api/acikla` etiket sızıntısı~~, ~~test seti onayının
  sorulmadan eğitim başlatması~~ ve ~~kararsız model değişimi testi~~ — 2026-11-25'te kullanıcı isteğiyle düzeltildi
  (`04` S33–S36; bağımsız doğrulama `..\gece_2026-11-25\ajan_raporlari\dogrulama_03_guvenlik.md` ve
  `dogrulama_04_egitim_ve_test.md`).
- **2026-11-25 doğrulamalarında bulunan, düzeltilmeyen ayrı sorunlar** (kaynak: `dogrulama_03_guvenlik.md`,
  `dogrulama_04_egitim_ve_test.md`): ~~`classes.png` adlı bir kare üzerinden `classes.txt` (sınıf listesi) ezilebiliyor
  (etiket ve görüntü aynı klasördeyken)~~ (düzeltildi 2026-11-25, `04` S37; okuyan taraflar sınıf dosyasını hâlâ harfe
  duyarlı sabit `classes.txt` adıyla ayıklıyor: `etiketler.py:32`, `utils/ortak.py:201`, `kalite/saglik.py:24`,
  `veri/ice_aktar.py:99` — `Classes.txt` ya da özel adlı dosya etiket sayılabilir, düzeltilmedi); sahipsiz etiketli havuz karesinin etiketi etiketçi tarafından adıyla okunabiliyor;
  veri klasörü hızla değiştirilirken nadiren diğer klasörün etiketi dönebiliyor; bekleme sürerken ölçüm turu çökme koduyla
  biterse `is_kontrol` sorulmadan eğitim başlatabiliyor (yalnız sahte dönüş koduyla gözlendi); otomatik eğitimi ayarlardan
  açmak ya da eşiği düşürmek koşul hazırsa sormadan başlatıyor; 10.000 dosyalı klasörde etiketçinin kare açma/kaydetme
  isteği ~55-60 ms (her istekte klasör taraması).
- **Etiketçi modunun kalan açıkları** (tünel açmadan önce): CSRF alt dize eşleşmesi; sahipsiz etiketin ezilmesi;
  "otomatik kabulü geri al"ın elle düzeltilmiş etiketi silmesi; kayıt yoldayken çizilen kutunun kaybolması; aynı kareye
  eşzamanlı kayıtta HTTP 500. Kanıtlar: `GECE_RAPORU.md` §7-§8.
- **Eğitim bölmesinde komşu kare sızıntısı**; arşiv deneyleri tek tekrarlı, sonuçları gürültü düzeyinde
  (`05-denenen-yontemler.md` okunurken bu not dikkate alınmalı).
- **Online ortak etiketleme**: öneri ve yol haritası `ONLINE_ETIKETLEME_RAPORU.md`; bugün kare başına 3,4 MB, prototipte
  0,21-0,43 MB (ölçüldü). Uygulama kararı verilmedi.
- **Tasarım önerileri ve taslaklar** (`..\gece_2026-11-25\tasarim_taslaklari\`): uygulanmadı; etiketleme düzenine
  dokunanlar kullanıcı onayı ister.
- **Kullanıcının vereceği kararlar**: `GECE_RAPORU.md` §14 (indirilen DINOv2 dosyaları, `..\gereksiz\` ve
  `..\gece_2026-11-25\gecici\` klasörlerinin akıbeti, B grubu, hafızanın git'e eklenmesi, deney dalının birleştirilmesi,
  CUDA'lı PyTorch).
- Mevcut 32 e2e testinin 15'i eski bilgisayardaki sabit video yolunu arıyor; Playwright'ın kendi tarayıcısı kurulu
  değil (yüklü Edge kanalıyla çalışıyor).
