# CHANGELOG — Etiketleyici

## Katmanlı yapıya geçiş (refactor, Adım 0–8)

Davranış, URL'ler ve arayüz değişmedi; yalnızca dosyaların yeri ve modül sınırları değişti. Ayrıntılı adım notları
`docs/CHANGELOG.md`'de, mimari `docs/ARCHITECTURE.md`'de, her klasörün açıklaması kendi README.md'sinde.

- **Başlatma:** `python run.py --images ...` (yeni giriş noktası; `main()` buraya taşındı). `python app.py ...` aynen
  çalışır: app.py `run.py`'yi çağıran kısa başlatıcıdır ve `app` nesnesini dışa verir.
- **Adım 1:** raporlar → `docs/raporlar/`, `.pt` → `weights/`, testler → `testler/`, bakım betiği → `scripts/`,
  `static/` → `frontend/` (tarayıcı adresi `/static/...` aynı). `.gitignore` eklendi.
- **Adım 2:** `backend/` iskeleti; sabitler `backend/cekirdek/config.py`, paylaşılan durum `backend/cekirdek/durum.py`
  (her yerde `st.CFG`, `st.DURUM`).
- **Adım 3:** kökteki 25 modül ve `core/logger.py` → `backend/utils`, `servisler/*`, `isciler/`. İşçiler
  `python -m backend.isciler.<ad>` ile başlar. Kılavuz'daki kare ayıklama komutu modül yoluna güncellendi.
- **Adım 4:** `app.py`'nin route olmayan yardımcıları → `depolama/`, `servisler/`, `utils/` (27 yeni dosya).
- **Adım 5:** yetki → `backend/cekirdek/yetki.py`; `backend.create_app()` uygulamayı kurar.
- **Adım 6:** 112 uç `backend/api/` altında 15 blueprint'e (url_prefix yok; endpoint adları `<blueprint>.<ad>`,
  `ETIKETCI_UCLARI` buna göre); WebIsler açık bağlamla; uzun route hesapları servislere.
- **Adım 7–8:** README denetimi; OKUBENI.md, claude.md ve bu dosya güncellendi.

Not (2026-11-25): Yukarıdaki sayılar refactor günündeki durumdur. Güncel sayım 17 blueprint, 135 uç
(`backend/api/README.md`); güncel sürüm notları `docs/CHANGELOG.md`'dedir. Aşağıdaki "Önceki kayıt" bölümündeki yedek
yolu eski makineye aittir, bu makinede yoktur.

Kullanıcı kararlarıyla plandan ayrılan yerler: ayarlar `servisler/ayarlar.py`'de (cekirdek değil); `COKME_KODLARI`
config'te, `basarili_turlar` test_seti'nde, `model_etiket_kokleri`/`oneri_kutulari` kuyruk'ta (döngüsüz import için);
`gpu_mesgul`, `kimlik_coz`/`yetki_kapisi` bağımlılıklarını parametreyle alır.

Bulunup dokunulmayanlar (docs/KNOWN_ISSUES.md): veri seti seçilmeden `/api/davranis.csv` ve `/api/davranis_ozet` 500;
`isciler/video_etiket.py` `isle()` içinde tanımsız `job`; `utils/logger.py` import edilince `logs/` açar (kullanılmıyor);
hiçbir yerden import edilmeyen modüller; `duman_testi.py` `veri_klasoru.json`'un üzerine yazar; boş `core/` klasörü.

---

## Önceki kayıt: Etiketleyici_v5_1

## [Hazırlık] Güvenlik aşaması

### Backup
- Konum: `C:\Users\Talha Eser\Downloads\proje2\etiketleyici_v5_1_backup_20261026_084343`
- İçerik: 144 dosya (tam kopya, .git dahil)

### Değiştirilecek dosyalar (planlanan)
- `app.py` — blueprint/modüler endpoint ayrımı (ileride)
- `static/index.html` — section kartları UI yeniden düzenleme
- `veri_hazirla.py` — DRY (ortak import), ölü kod temizliği
- `egitim_pipeline.py` — duplicate API ile birleştirme

### Değiştirilmeyecek (dokunulmaz) dosyalar
- etiketci.py, takip_onizleme.py, video_etiket.py, ortak.py, kalibrasyon.py, oncelik.py, davranis.py, model_kutuphane.py, video_araclari.py

### Önce/Sonra karşılaştırma sistemi
- Git baseline commit: `0732aca`
- Karşılaştırma komutu: `git diff HEAD -- <dosya>`
- Backup klasörü ile dosya düzeyinde diff: `diff -r backup/ current/`

### Sürüm geçmişi
- v4.7 baseline (commit 0732aca)
- v5.1 dev (mevcut working tree)

---
*Bu dosya güvenlik aşamasında oluşturulmuştur. Kod değişikliği yapılmamıştır.*