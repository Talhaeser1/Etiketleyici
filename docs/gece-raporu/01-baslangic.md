# 01 — Başlangıç ve hazırlık

## 1. Ne yapıldı
- `gece-2026-11-06` dalı açıldı; gece öncesi durum `02be5a1` olarak kaydedildi (`yapılıcak.md` dahil).
- `veri_klasoru.json` yedeklendi: `%TEMP%/veri_klasoru.json.yedek`. İş bitince geri konacak.
- Gerçek veri klasörüne (`Downloads/testt3/testt3_veri`) yalnız okumak için bakıldı. İçinden 150 etiketli kare
  (eşit aralıkla seçildi) + `classes.txt` `%TEMP%/abdul_test_veri/` klasörüne kopyalandı.
- Kullanıcının YOLOv8n ile eğittiği model (`testt3_egitim/20261105-231417/models/yolov8n_1793913681/best.pt`) ve
  eğitim kayıtları `%TEMP%/abdul_test_model/` klasörüne kopyalandı.
- Başlangıç testi çalıştırıldı.

## 2. Hangi dosyalar değişti
- Kodda değişiklik yok. Yeni: `docs/gece-raporu/01-baslangic.md`.

## 3. Nasıl denendi ve sonuç
- `python -m pytest testler -q` → **300 geçti, 1 atlandı**. Bu sayı gece boyunca düşmemeli.
- Araçlar:
  - Codex CLI 0.166.0, ChatGPT ile girişli; `codex exec` deneme komutu çalıştı.
  - OpenCode v2.1.4; `opencode run` deneme komutu çalıştı.
  - Ekran kartı: RTX 3050 6 GB. Ultralytics 8.4.175, torch 2.14 (CUDA açık).
  - Playwright Python paketi kurulu değil (Aşama D'de kurulacak).

## 4. Verdiğim kararlar ve emin olmadığım yerler
- Görevde okunması istenen `RULES.md`, `AUDIT.md` ve `PROGRESS.md` projede **yok**. Kurallar için `claude.md`
  kullanıldı. AUDIT.md'ye yapılan atıflar (tek çıkarım fonksiyonu, `tam_kare` meta'sı, "Kendi modelini ekle")
  görev metnindeki açıklamaya göre yorumlandı. `PROGRESS.md` sabah raporunda yeni olarak oluşturulacak.
- Test kopyasına yalnız etiketi boş olmayan kareler alındı. Boş etiket durumu Aşama D'de ayrıca denenecek.
