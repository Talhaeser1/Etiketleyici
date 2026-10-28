# Kapsamlı Analiz Raporu: v5.6 (2026-10-27)

Başlangıç: `pytest testler` 107 geçti. Son durum: 114 geçti (7 yeni test). `duman_testi.py` tüm kontroller geçti,
`index.html` içindeki betiklerin sözdizimi `node --check` ile doğrulandı. Hiçbir dosya silinmedi.

## A. Bu turda düzeltilenler

| # | Sorun | Kök neden | Düzeltme |
|---|---|---|---|
| 1 | **Delete, seçim yokken son kutuyu siliyordu**, silme "kaydedilmedi" olarak işaretlenmiyordu | `index.html` sonuna sonradan eklenmiş ikinci `keydown` dinleyicisi (document). Asıl dinleyiciden (window) önce çalışıyor, `S.sel = -1` iken `splice(-1, 1)` yapıyordu | Yinelenen blok kaldırıldı |
| 2 | Ctrl+Z iki adım geri alıyordu | Aynı blok: iki ayrı geri alma yığını aynı anda çalışıyordu | Tek yığın (`S.undo`) |
| 3 | Ctrl+S her seferinde "Geçersiz kutu (NaN)" uyarısı veriyordu | `kaliteKontrol()` kutularda `cx/w` arıyordu, kutular `x1..y2` biçiminde | Kaldırıldı, doğrulama sunucuya taşındı (bkz. 6) |
| 4 | Redo yoktu (Ctrl+Y işe yaramıyordu) | — | `geriAl()` + `S.redo`: Ctrl+Y / Ctrl+Shift+Z. Yeni işlem redo'yu temizler, kare değişince ikisi de sıfırlanır |
| 5 | 400 ms'de bir `JSON.stringify(S.boxes)` | Aynı blokta `setInterval(_snap, 400)` | Kaldırıldı (gereksiz CPU yükü) |
| 6 | **Bozuk label yazılabiliyordu**: NaN, negatif ya da olmayan sınıf, tekrarlanan satır; eksik alan 500 hatası veriyordu; kenardan taşan kutu kayıyordu | `save_labels`, `cx` ile `w`'yi ayrı ayrı `[0,1]`'e kırpıyordu; `min(max(nan,0),1)` NaN'ı geçiriyordu | `ortak.etiket_temizle()`: köşeye çevir, kırp, doğrula, tekrarı at. Yanıtta `atilan` sayısı dönüyor, istemci uyarı gösteriyor |
| 7 | `etiket_oku` NaN/inf satırları okuyordu | `isfinite` kontrolü yoktu | Eklendi |
| 8 | **Zoom'da kutular kaymış görünüyor, küçük nesne seçilemiyor** | Etiketleme her zaman 640 px önizleme üzerinde yapılıyor. 4K karede 1 önizleme pikseli 6 gerçek piksel; yakınlaşınca kenar bulanıklaşıyor | Önizleme pikseli ekranda 1,25 pikselden büyük olunca özgün dosya (`?orijinal=1`) arkadan iniyor ve yalnızca çizimde kullanılıyor. Koordinat uzayı değişmediği için kayıtlı kutular etkilenmez. Kare değişince bellekten bırakılıyor |
| 9 | Firefox'ta tekerlekle zoom çok yavaştı | `deltaMode = 1` (satır) piksel sanılıyordu | Satır ve sayfa birimleri piksele çevriliyor, tek olaydaki sıçrama sınırlanıyor |
| 10 | Space basılıyken Alt+Tab yapılınca her tıklama pan oluyordu | `keyup` gelmiyordu | Pencere `blur` olunca Space ve pan sıfırlanıyor |
| 11 | Model güveni yalnızca sayıydı | — | Kutu listesinde "model yüksek emin / orta seviyede emin / emin değil (0,82)" |

Koordinat dönüşümü (`toImg`, `toScr`, imleç merkezli zoom) incelendi. Formül doğru, kanvaslarda CSS kenarlığı yok.
Kayma hissinin asıl nedeni 8. maddedeki çözünürlük sorunuydu.

## B. Kontrol edildi, sorun yok

- **Video önizleme (16. madde):** `takip_onizleme.py` yalnızca `<iş>/analiz/` altına yazıyor (`benzer_kareler.json`,
  `atlanan_kareler.json`, `kamera_hareketi.json`, `bbox_hareketleri.json`, `takip_raporu.txt` ve video). Etiket klasörü
  yalnızca okunuyor; çıktı klasörünün etiket klasörü içinde olması reddediliyor. Her kare için karar ve neden
  loglanıyor (SSIM benzerliği, kamera ve nesne hareketi). Uçtan uca test:
  `test_uctan_uca_mp4_etiket_klasorune_dokunmaz_ve_model_etiketi_referans_olmaz`.
- **Görüntü önbelleği:** 640 px önizleme diskte önbellekli, ETag/304 var, sıradaki 2 kare önceden indiriliyor.
  `etiketli_kume()` 2 sn önbellekli.
- **Açıklama (XAI) altyapısı:** `/api/acikla` her öneri için kanıt listesi (boyut, şekil, benzer etiketli örnekler,
  karşıt sınıf örnekleri) döndürüyor ve sağ panelde gösteriliyor. SHAP benzeri bir yöntem bu uç noktaya yeni bir
  `kanit` kaynağı olarak eklenebilir.

## C. Senin kararını bekleyen konular (kod yazılmadı)

1. **Class Form ekranı yok.** Sınıflar `classes.txt`'den okunuyor, renkler sabit paletten geliyor, kısayollar 1–9.
   Ekleme ve yeniden adlandırma güvenli. **Silme** ise bütün `.txt` dosyalarındaki sınıf numaralarının kaydırılmasını
   gerektirir (geri dönüşü zor, eğitilmiş modellerin sınıf sırasını bozar). Önerim: ekle, yeniden adlandır, renk ve
   kısayol özgürce yapılabilsin; silme yalnızca hiç kullanılmamış sınıfta izinli olsun, aksi hâlde önce yedek alınıp
   onay istensin.
2. **Polygon çizimi yok.** Uygulama yalnızca YOLO bbox (dikdörtgen) destekliyor. Polygon, YOLO-seg formatı, yeni eğitim
   görevi ve yeni doğrulama anlamına gelir. Ayrı bir faz olarak planlanmalı.
3. **1000 / 5000 / 10000 resim performans ölçümü (FPS, bellek, CPU, GPU):** gerçek bir veri seti klasörü gerekiyor.
   Yol verirsen ölçüm betiği yazılıp çalıştırılabilir. `renderList` her seferinde tüm listeyi DOM'a yazıyor; 10.000+
   karede sanal liste (yalnızca görünen satırlar) ilk iyileştirme adayı.
4. **Thumbnail ızgarası / lazy loading:** liste şu an metin tabanlı. Küçük resim ızgarası istenirse önizleme önbelleği
   üzerine 128 px ikinci bir önbellek kurulabilir.
5. **Sınıf silme / dataset analizi / active learning / SAHI ölçümü / log süreleri:** önceki turların raporları
   (`ANALIZ_RAPORU.md`, `SAHI_RAPORU.md`, `MODEL_IYILESTIRME_*`) bu modüllerin iskeletini anlatıyor. `aktif_ogrenme.py`,
   `istatistik.py`, `etiket_kalite.py`, `hard_example.py`, `sahi_analiz.py` 20–50 satırlık iskeletler. İşlevsel hâle
   getirmek her biri için ayrı bir iş.

## D. Diğer bulgular (düzeltilmedi, düşük risk)

- Git'te `__pycache__/*.pyc` dosyaları izleniyor. `.gitignore` eklenmeli.
- Kökte 10 ayrı rapor `.md` dosyası ve `sıra1.txt`, `sıra2.txt`, `bitti.txt`, `cfg_access.txt` notları var.
  Birleştirilmeleri önerilir.
- `yolo11m.pt` ve `yolo11n.pt` depo kökünde ve izlenmiyor. Commit edilmemeli.
- `app.py` 4180 satır, `index.html` 3700 satır. Blueprint ve JS modüllerine bölmek ileride bakımı kolaylaştırır.
  Davranış riski taşıdığı için bu turda yapılmadı.
