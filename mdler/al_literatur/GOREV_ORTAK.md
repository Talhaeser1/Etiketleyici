# Ortak görev tanımı — Aktif öğrenme (AL) literatür taraması

## Proje bağlamı
YOLO (Ultralytics, YOLOv8n/YOLO11n) ile nesne tespiti etiketleme aracı. Senaryo:
1. Başlangıçta ~100 kare/fotoğraf etiketlenir, model eğitilir (ör. mAP %70 düzeyi).
2. Etiketsiz havuzdan **sonraki 100 kare** bir AL yöntemiyle seçilir, etiketlenir, model yeniden eğitilir.
3. Soru: hangi seçim yöntemi rastgele seçime göre en büyük mAP artışını verir (düşük bütçe, 100+100 rejimi)?
Bizim veri: video kareleri (birbirine çok benzeyen ardışık kareler). Bugüne kadar kodumuzdaki yöntemler
(entropi benzeri öncelik puanı, TypiClust, ProbCover, PPAL-DCUS) rastgeleyi açıkça geçemedi.
Deneyler Pascal VOC 2007 ve COCO üzerinde de yapılacak (RTX 5070, 12 GB).

## Kurallar
- **Sayı uydurmak YASAK.** Bir başarı sayısı (mAP, % etiket, rastgeleye fark) yalnız makalenin özetinde,
  tablosunda veya resmi sayfasında gördüysen yazılır; yanına nereden aldığını (özet/Tablo X) yaz.
  Göremediysen "sayı doğrulanamadı" yaz.
- Her makale için arXiv/OpenReview/CVF bağlantısı ver ve bağlantıyı gerçekten açıp başlığı doğrula.
- Kod deposu varsa (GitHub) bağlantısını ver.

## Her yöntem için istenen alanlar (Markdown tablo + altında kısa not)
| Alan | Açıklama |
|---|---|
| Yöntem | kısa ad |
| Makale | başlık, yazarlar (ilk yazar et al.), yıl, yayın yeri (CVPR/ICCV/NeurIPS/arXiv...) |
| Bağlantı | arXiv / CVF / OpenReview |
| Kod | GitHub (varsa) |
| Aile | belirsizlik / çeşitlilik / hibrit / tutarlılık / komite / yarı-denetimli+AL / temel-model / video |
| Ne yapar | 1–2 cümle sade Türkçe |
| Görev ve veri | tespit mi sınıflandırma mı; VOC07 / COCO / diğer |
| Model | Faster R-CNN / RetinaNet / SSD / YOLO ... |
| Rapor edilen sonuç | ör. "VOC07, %10 etiketle mAP 72.3, rastgele 69.1 (Tablo 2)" |
| Rastgeleye kazanç | puan farkı (mAP puanı) — yoksa "yok" |
| Düşük bütçe uygunluğu | 100+100 rejiminde çalışır mı? (soğuk başlangıç sorunu var mı) |
| YOLO'ya uyarlama | kolay / orta / zor + neden (mimari değişikliği gerekiyor mu?) |
| Hesap maliyeti | seçim için ek ileri geçiş, MC dropout, topluluk, vb. |

Ayrıca bizim senaryoyla **birebir örtüşen** (YOLO + düşük bütçe AL, video kareleri AL, ardışık kare tekrarı,
"rastgele neden güçlü" analizleri) makaleleri ayrı bir bölümde listele.
