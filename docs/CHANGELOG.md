## Refactor sonrası düzeltmeler

- Model > Modelle video tarama ve Video > Video kesme: başlık üstte, içerik altında normal akışta; form bölüm genişliğini
  kullanır (dar bölümde tek sütun, geniş bölümde form + durum iki sütun); zaman şeridi lejantı düzeldi.
- Etiketleme sol paneli: üst "ETİKETLEME ALANI / Görüntü koleksiyonu" bloğu kaldırıldı; kategoriler en üstte, liste kalan
  yüksekliği kullanır; rozet açıklamaları varsayılan kapalı "Kısayollar" bölümünde.
- Arayüz `api()` yardımcıları bağlantı / HTTP / JSON hatasını ayrı bildirir ("Failed to fetch" yerine "Sunucuya
  ulaşılamadı (URL) …").
- `video_etiket.isle()`: takip kapalıyken kullanıcı etiketlerini çizerken oluşan NameError düzeltildi.

## Refactor Adım 8 — Son kontrol

- OKUBENI.md: başa klasör ağacı, her klasörün tek satırlık açıklaması ve `python run.py`; eski yapıya göre yazılmış
  komutlar (`python takip_onizleme.py`, "cloudflared'ı app.py'nin yanına koy") ve Dosyalar listesi güncellendi.
- claude.md: tasarım sistemi yolu `frontend/`; katman kuralları, `st.` kuralı, url_prefix yasağı, ETIKETCI_UCLARI, işçiler.
- Kökteki CHANGELOG.md: refactor özeti. Kökte gereksiz dosya yok; boş `core/` (yalnızca `__init__.py`) silinmedi.

## Refactor Adım 6 — Route'lar blueprint'lere, main() run.py'ye

- 106 route `backend/api/` altında 14 blueprint'e, WebIsler'in 6 ucu `api/egitim_pipeline.py`'ye taşındı. url_prefix yok:
  112 kuralın adresi ve yöntemleri aynı; endpoint adları `<blueprint>.<eski ad>` oldu, `ETIKETCI_UCLARI` buna göre güncellendi.
- WebIsler artık `globals()` değil açık `WebIslerBaglami` alır (CFG, KILIT, read_classes, gpu_mesgul).
- Route içindeki uzun hesaplar servise: `servisler/kalite/saglik.py`, `aciklama.aciklama_hesapla` / `kirpinti_jpeg`,
  `depolama.etiketler.etiket_yaz`.
- `main()` → `run.py` (seçenekler ve davranış aynı). `app.py` kısa başlatıcı: `python app.py ...` eskisi gibi çalışır;
  `import app` sunucuyu başlatmaz, `app.app` dışa verilir.

## Refactor Adım 5 — Yetki ve create_app

- Yetki kodu `backend/cekirdek/yetki.py`'ye taşındı (`ETIKETCI_UCLARI`, `CEREZ`, `CEREZ_OMRU`, `ERISIM_YOK_SAYFASI`,
  `kimlik_coz`, `yetki_kapisi`, `etiketci_mi`). `yerel_mi` ve yönetici anahtarı parametreyle verilir.
- `backend/__init__.py`: `create_app()` Flask nesnesini (ad `app`, kök proje kökü, `/static` → `frontend/`), yetki kapısını
  ve 404/500 işleyicilerini kurar; `app.py` `app = create_app()` kullanır. Route'lar değişmedi.
- CSRF/Origin kontrolü, etiketçi kısıtı ve tünelden anahtarsız erişimin 403'ü Adım 3 koduyla aynı sonucu verir.

## Refactor Adım 4 — app.py yardımcıları katmanlara dağıtıldı

- `app.py`'deki route olmayan 114 ad (fonksiyon ve sabit) içerikleri değiştirilmeden 27 yeni dosyaya taşındı: `backend/depolama/` (5 dosya),
  `backend/utils/` (`bbox`, `gpu`, `pencere`), `backend/servisler/ayarlar.py`, `servisler/etiketleme.py` ve
  `servisler/{aktif_ogrenme,egitim,video,model,veri,kalite,ekip}/` altında 17 yeni dosya; `COKME_KODLARI` →
  `cekirdek/config.py`. `app.py` 4522 → 2605 satır.
- `app.py`'de kalanlar: route'lar, yetki kodu (Adım 5), `main()`, `WebIsler` bağlamı, `WEB_ISLER`'a bağlı
  `gpu_mesgul()`, `sinif_liste_yaniti`, `sinif_hazir_mi` ve dört route sabiti (Adım 6).
- İmza değişiklikleri (davranış aynı): `utils.gpu.gpu_mesgul(...)` durumu parametre alır; `izleyici(mesgul)`,
  `oto_tetik(mesgul)`, `veri_seti_yukle(..., *, mesgul)`; `_sahi_calistir(..., log)`, `_model_indir_calistir(id, log)`.
- URL'ler, endpoint adları ve 90 parametresiz GET yanıtının gövdesi değişmedi.

## Refactor Adım 3 — Mevcut dosyalar backend/ altına

- Kökteki 25 Python modülü ve `core/logger.py` katmanlarına taşındı; kökte yalnızca `app.py` kaldı.
- İşçiler artık `python -u -m backend.isciler.<ad>` ile başlatılır (`cwd` = proje kökü, önceden de öyleydi).
- Web eğitim işçisi `python -m backend.servisler.egitim.web_egitim` ile başlatılır; proje kökü `PYTHONPATH`'e eklenir, `cwd` eskisi gibi verilmez.
- `/api/surum` yeni işçi dosya yollarını gösterir.
- Kılavuz sayfasındaki "Videodan kare çıkar" komutu: `python -m backend.servisler.video.kare_ayikla ...` (eski `python kare_ayikla.py` artık çalışmazdı).
- Komut satırı araçları modül yoluyla: `python -m backend.servisler.veri.veri_hazirla`, `python -m backend.servisler.video.kare_ayikla`.
- URL haritası ve endpoint adları değişmedi (112 kural).

## Refactor Adım 1 — Risksiz taşımalar

- `static/` → `frontend/`. Flask `static_folder=frontend`, `static_url_path="/static"`: tarayıcı adresleri (`/static/...`) aynı.
- Model ağırlıkları `weights/` altında. Düz model adı (`yolo11n.pt`) önce `weights/` altında aranır (`ortak.yerel_model`); yoksa Ultralytics'in eski davranışı korunur (çalışma klasöründe arar ya da indirir). İndirme yeri değişmedi: dosya çalışan sürecin geçerli klasörüne iner.
- Web eğitim işçisi: açık yol verilmiş ama dosya yoksa torch/ultralytics yüklenmeden "Model dosyası bulunamadı" hatası yazılır (önceden aynı hata, yükleme sonrası geliyordu; Windows'ta 10 sn'yi aşıyordu).
- Raporlar `docs/raporlar/`, notlar `docs/notlar/` (bozuk adlar `sıra1.txt`, `sıra2.txt` olarak düzeltildi), `sinif_sirasi_duzelt.py` `scripts/`, `duman_testi.py` ve `test_pipeline.py` `testler/` altında.
- URL haritası değişmedi (112 kural).

## v5.12.1 — 28 Ekim 2026 — Tema görsel kalitesi

- **Tema ve menü ayrıldı.** Tema yalnızca renk, yüzey ve yazıyı değiştirir. Menü konumu Ayarlar → Tema altında ayrı bir seçim: **Üstte** (varsayılan, her temada) / **Solda**. AI Studio Pro artık kendiliğinden sol menüye geçmez; v5.12'de sol menüyle açılan AI Studio Pro kullanıcıları üst menüyle açılır, isterse "Solda"yı seçer. Tercih `localStorage['etiketleyici_menu']`.
- Solda: tam sayfalarda 208 px yazılı + simgeli menü; Etiketleme'de 64 px simge şeridi (sekme adı ipucunda). 1100–1499 px'te sayfa içi "Bu sayfada" listesi gizlenir.
- Ayarlar → Tema yeniden düzenlendi: başlık + kısa açıklama üstte, altında tam genişlikte kartlar (4 / 2 / 1 sütun, container query). Kart önizlemeleri gerçek ekran görüntüleri (`static/tema-onizleme/*.jpg`); fareyle kartın üstüne gelince büyük önizleme.
- Tam sayfa başlığı küçüldü (üst boşluk 88 → 56 px, en büyük yazı 84 → 72 px). Ayarlar'daki üst kartlar en uzun kardeşinin boyuna uzamıyor. "Bu sayfada" listesi yalnızca 3+ bölümlü sayfalarda.
- AI Studio Pro: bölümler kenarlıksız, derinlik yüzey tonuyla; etiketleme tuvali kenardan kenara, yan paneller kutusuz liste; seçili kare mor çizgi + koyu mor zemin.
- Classic Dark: bölümler kutu yerine ince çizgiyle ayrılır; tek yazı tipi (IBM Plex Sans), ince başlık ağırlıkları; vurgu yalnızca ana eylem ve odakta.
- Spatial: zeminde renkli yumuşak alanlar; üst düzey bölümler gerçek buzlu cam (blur 24 px), iç içe yüzeyler bulanıklaştırmaz.
- Mission Control: bölümlerde ve tuvalde dört köşe hedef işareti; kayıt durumu (`#saveState`, `.dirty`) ve model durumu (`#modelOzet`, `.calisiyor`) için durum lambaları.
- Dört ölçülük satırlar (`.olculer`) 3+1 kırılmıyor: 4 sütun ya da 2×2.
- Backend değişmedi: app.py aynı, url_map 112 → 112.

## v5.12 — 28 Ekim 2026 — Dört tema

- Ayarlar → "Renk modu" seçicisi (Sistem/Koyu/Açık) yerine **Ayarlar → Tema** bölümü: AI Studio Pro (varsayılan), Classic Dark, Spatial, Mission Control. Kart tıklanınca tema hemen uygulanır.
- Tercih `localStorage['etiketleyici_tema']`'da saklanır. Eski `etiketleyici_mod` tercihi korunur: daha önce **Açık** seçen kullanıcı Spatial ile, Koyu ya da hiç seçmeyen AI Studio Pro ile açılır. "Sistemle aynı" (otomatik) seçeneği kalktı; her temanın kendi açık/koyu karakteri var.
- Üst menüdeki ay/güneş düğmesi artık Spatial ↔ AI Studio Pro arasında geçer.
- AI Studio Pro'da geniş ekranda (≥1100 px) ana sekmeler sol menüye taşınır. **Etiketleme sekmesinde menü üstte kalır**: görüntü tuvali diğer temalarla aynı genişliktedir (1440 px'te 890 px).
- AI Studio Pro, 1100–1499 px: sol menü varken sayfa içi bölüm listesi ("Bu sayfada") gizlenir; içerik sütunu 1440 px'te 1125 px (diğer temalar 1047 px).
- Spatial dışındaki temalarda glass-v58 bulanıklığı kapatılır.
- Backend değişmedi: app.py aynı, url_map 112 → 112 rota.

## v5.11 — 28 Ekim 2026

- Tampon açıklaması düzeltildi: etiketler korunur, ölçüm güvenilirliği için kareler eğitim dışında tutulur.
- Aktif öğrenme, seçili model ve sınıf sırasıyla uyumlu son tamamlanmış tam kare/aktif öğrenme modelinin best.pt ağırlıklarını kullanır. Parça boyutu değişimi ağırlıkları sıfırlamaz.
- Mevcut modelle etiket öner düğmesi: yeniden eğitim olmadan mevcut test/kalibrasyon/tahmin akışı. İşin başlangıç ağırlığı ve yeni tur davranışı ekranda görünür.

## v5.10 — 28 Ekim 2026

- Tam kare eğitim ve aktif öğrenme kayıtları ortak eğitim geçmişinde gösterilir. Yeniden açılışta pipeline sonucu diskten yüklenir.
- Son test metrikleri ile epoch doğrulama eğrileri ayrı etiketlenir; farklı test setleri arasında başarı sıralaması yapılmaz.
- Eğitim sonuçları: tamamlanan/hedef epoch, süre, veri bölünmesi, sınıf sonuçları ve altı gerçek CSV grafiği. Eski /rapor bağlantısı aynı uygulamaya döner.
- Geçmiş eğitim klasörü yeniden bağlanabilir. Yeni eğitimler model yanında egitim_sonucu.json saklar.
- Büyük yazılar, uyumlu metrik kartları ve gömülü video araçlarında okunabilir kontroller.


- Added Graphviz architecture diagram (docs/architecture.*). Docs only, no code changes.

- Fixed startup crash in static/index.html: setup dialog (#kurulum) moved before the main script so init() runs and images/labels load again.

- Behavior change: the test-set dialog no longer opens automatically on load. Use the "Test setini seç" notice button or "Şimdi eğit".

- Added Class Management panel (add / rename / color / delete-unused-last-class) with backups and used-class protection. YOLO txt format, labels and training pipeline unchanged. `/api/info` now also returns `renkler`.

- Fixed: returning to the Etiketleme tab now re-renders the image list, canvas and boxes (static/index.html `sayfaSec`). No backend/data change.

## v5.7 (2026-10-27)
- New design system for full-page tabs (Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar): large type, section rail that fills while scrolling, one-time section reveal, count-up numbers. Fonts are bundled locally (static/fonts, SIL OFL), so the app no longer loads Google Fonts.
- The 5 themes (default/glass/neo/cyber/material) are replaced by one design with light/dark/system mode (`data-mod`, localStorage `etiketleyici_mod`). Theme CSS files are kept but no longer loaded. The server `--theme` flag no longer overrides the user's choice.
- Video page rebuilt as 4 steps. Upload starts automatically on drop/select and shows progress. "Video Oluştur" removed (it did exactly what "Videoda göster" does). "Etiket Çıkar" renamed "Kareleri çıkar" (it extracts frames, not labels). Action buttons stay disabled until a video is loaded. "Video Araçları" tab merged into the Video page (old `?tab=videoarac` links redirect).
- Model page rebuilt: class distribution bars, one analysis view (coverage ring, metrics, next steps) instead of three buttons writing into one box, model list shows size/speed/VRAM and the active model.
- Embedded pages (video scan, video tools) load only when opened.
- `POST /api/sahi_tahmin` now starts a background job and returns 202; progress via `GET /api/sahi/durum`, cancel via `POST /api/sahi/iptal`.
- `POST /api/model_indir` now downloads in the background (202); status via `GET /api/model_indir/durum?id=`.
- Status polling (`/api/durum`) pauses while the browser tab is hidden.
- Labeling shortcuts only act on the Etiketleme tab. Q / Shift+Q toggle the left/right panel (the tooltip promised this, but the shortcut did not exist).


## v5.8
- Dataset oluşturma ve eğitim pipeline düğmeleri artık bağlı API'lere gider, durum/iptal çalışır.
- Dataset yalnızca kopyalanır; dolu/çakışan çıktı reddedilir ve kopyalama hatası açıkça bildirilir.
- Video/model aracı içeriği sekme içinde açılır; veri kaynağı seçimi ayrıca uygulanır.
- Eğitim metrikleri ve GPU telemetrisi canlı gösterilir; pipeline sonucu eğitim geçmişine eklenir.
# Arkadaşlar ve kalıcı tünel

İki davet yetkisi eklendi: inceleme bekleyen dosyalar onaylanmadan eğitim etiketlerine yazılmaz;
doğrudan yetki mevcut kayıt yolunu kullanır. Arkadaşlar model önerisi olmadan etiketsiz kareleri
görebilir. Kalıcı Cloudflare alan adı için `--public-url` eklendi.

