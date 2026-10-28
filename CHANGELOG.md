# CHANGELOG — Etiketleyici_v5_1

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