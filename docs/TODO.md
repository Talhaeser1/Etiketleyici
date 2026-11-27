## Kare Çıkarma sayfası

- Gömme paketleri (transformers/open_clip) kurulursa Çeşitli seç demosunda DINOv2 vektörünü de göster.

(2026-11-06: `data-geri-bildirim` taşıyan demo düğmeleri ve sayfa içi bağlantılar `dugmeIsle` ile bağlandı.)

## Tek klasör düzeni sonrası

- Başarılı taşımayı geri alan bir "Geri al" düğmesi (`duzen_tasima_kaydi.json`'dan).
- `images/` + `labels/` düzenindeki veri setlerini de `<ad>_veri` altına taşıma.

## SAHI (v5.15 sonrası)

- Dilimli ince ayar (SF, makale Bölüm 3): veri setini parçalara bölüp etiketleri kırpan bir "SAHI eğitim verisi
  hazırla" adımı (YOLO Dataset Oluştur'a seçenek olarak).
- Video etiketlemede SAHI'yi isteğe bağlı tahmin yöntemi olarak sunma.
- Doğruluk ölçümüne sınıf adı eşleştirmesi (model `names` ↔ `classes.txt`) ve mAP50.


- Class Management: delete a non-last unused class safely (needs an explicit id-remap/relabel flow with preview + backup of label files).
- Class Management: custom keyboard shortcuts (currently 1-9 = class order) and shortcuts for classes beyond 9.
- Class Management: second-labeler drafts in the etiketçi store are not scanned for class usage.
- Etiketleme mobil düzeni: 900 px altında sol listeyi ve sağ paneli açılır panele çevirip tuvali tam genişlik yapma (şu an 390 px'te tuval 0 px; tema öncesinden beri).
- Tema: tercihi sunucuda kullanıcı bazında saklama (şu an tarayıcıya özel).
- Menü konumu "Solda": bağımsız sayfalara (.ust-menu) da uygulama.
- Kullanılmayan frontend/themes/*.css (eski adıyla static/themes; 2026-11-25 kullanıcı kararı: şimdilik yerinde kalacak — `hafiza/02-kullanici-tercihleri.md` C5) ve sunucunun data-theme enjeksiyonunu (eski --theme) kaldırma kararı.
- Ölü kod temizliği, kalanlar (KNOWN_ISSUES "Ölü kod taraması 2026-11-06"): çağrılmayan uçlar (adres değişmemeli kuralı nedeniyle karar gerekli), frontend ölü JS/CSS, IoU kopyalarının `utils/bbox`ta birleştirilmesi.


## C4 — Seçilmeden bırakılanlar (2026-11-06)

- PPAL kutu düzeyi CCMS, DINOv2 karşılaştırması ve daha fazla tekrar: temel deney sonucundan sonra.
- Core-Set etiketli başlangıç merkezleri; BADGE ayrı kolu (eğitim maliyeti); Temporal Coherence hareket telafisi.
- CALD ek çıkarım maliyeti; Learning Loss/MI-AOD/Choi/Box-Level mimari müdahalesi nedeniyle bu işte seçilmedi.
- Haussmann/Elezi büyük bütçe ve sözde etiket odaklı; Chen ilk 100 kareyi seçiyor; Pourahmadi merkez seçimi zaten var.
- HiCAL açık tam metni bulunmadan uygulanmayacak. Influence Functions yerine ayrı G6 TracIn; G2/G3/G5 diğer görevlerin kapsamı.

## G5 sonrası (2026-11-06)
- `/api/deney/son` (ya da `durum`'da `id` yokken `deneyler/al_100_100` altındaki en yeni tamamlanmış klasör): sunucu yeniden
  başlasa da AL Laboratuvarı son deneyi bulsun. `backend/api/deney.py` G4'ün dosyası olduğu için G5'te dokunulmadı.
- AL Laboratuvarı'na açıklama araçları kartı (benzerlik ≠ etki, D-RISE maske animasyonu) G2/G3 birleşince eklenebilir.

## G2/G3 sonrası (2026-11-06)

- G2 ("Bu kareyi neden önerdim?" paneli) ve G3 (D-RISE benzeri ısı haritası) tamamlandı; kod ve testler
  `backend/servisler/aktif_ogrenme/neden.py`, `backend/utils/drise.py`, `backend/servisler/kalite/aciklama.py`,
  `testler/test_g2_neden_panel.py`, `testler/test_g3_drise.py` içinde.
- **G6 TracIn etki tahmini hâlâ açık:** 2. faz, isteğe bağlı; "benzer kare" ile "etkili kare" ayrımı panelde
  gösterilecek (bkz. `docs/literatur/99-karar.md` bölüm 3.6 ve G6).
  Not (2026-11-25): TracIn `deney-2026-11-07` dalında yapıldı (commit `a09c42b`); `master`'da yok, birleştirme kararı
  kullanıcıda (`hafiza/06-devam-eden-isler.md`).
- Isı haritası N=2000 "ayrıntılı" seçeneği arayüze eklenmedi; uç 10-2000 aralığını kabul ediyor, ekranda yalnız
  N=500 var. Daha ayrıntılı harita istenirse önce süre/maske maliyeti ölçülmeli.
- AL Laboratuvarı'na "açıklama araçları" kartı (benzerlik ≠ etki, D-RISE maske animasyonu) artık G2/G3 koduna
  bağlanabilir; G6 gelmeden "etki" bölümü boş kalmalı.

## C kısa deney sonrası (2026-11-06)
- Gerçek kısa 100 → 100 sonucu AL Laboratuvarı'na kondu. Daha uzun eğitim ve daha fazla tekrar, yöntemlerin üstünlüğü hakkında karar vermeden önce ayrıca ölçülmeli. G6 TracIn açık kalır.
