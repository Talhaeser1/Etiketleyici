# 06 — Literatür: "100 etiketten sonraki 100 etiket"

## 1. Ne yapıldı
- **Aktif öğrenme:** Modelin en çok öğreneceği kareleri seçip yalnız onları etiketletme fikri.
- Bir bulucu ajan bu konuda 19 makaleyi tek tek açıp doğruladı: başlık, yazar ve yıl kontrol edildi
  (`docs/literatur/00-liste.md`). Başlangıç listesindeki 12 makalenin hepsi bulundu, 7 makale de eklendi.
- 9 okuyucu ajan, en önemli 9 makaleyi paralel okudu. Her biri ayrı bir not yazdı:
  - nasıl çalışır,
  - bizim koda nereye girer,
  - RTX 3050'de çalışır mı,
  - öğrenciye bir paragraflık anlatım,
  - demo fikri.
- Sentez ajanı bu notları birleştirdi ve beş yöntem seçti (`docs/literatur/99-karar.md`):
  - **TypiClust:** Her gruptan "en tipik" kareyi seçer.
  - **ProbCover:** Etiketli karelerin "kapsamadığı" bölgelerden kare seçer.
  - **PPAL-DCUS:** Modelin en kararsız kaldığı kareleri seçer. Sınıfın zorluğunu da hesaba katar.
  - **D-RISE benzeri ısı haritası:** Model bir kutuyu bulurken resmin hangi bölgesine bakmış, onu gösterir.
  - **TracIn "etki tahmini":** İsteğe bağlı, ikinci aşamada eklenecek.
- Aynı belgede kodlama için yedi alt görevlik (G0–G6) bir liste ve bir sıralama var.

## 2. Hangi dosyalar değişti
- Yeni dosyalar `docs/literatur/` altında:
  - `00-liste.md`
  - `01-coreset.md`, `02-badge.md`, `03-typiclust.md`, `04-probcover.md`
  - `10-cald.md`, `14-ppal.md`, `15-temporal-coherence.md`
  - `18-tracin.md`, `19-drise.md`
  - `99-karar.md`
- Kodda değişiklik yok.

## 3. Nasıl denendi ve sonuç
- Her bağlantı açıldı. arXiv, CVF, PMLR ve NeurIPS sayfalarında başlık, yazar ve yıl tutuyor.
- Kısmen doğrulananlar:
  - **HiCAL (TGRS 2025):** Künye OpenAlex'ten doğrulandı. Makalenin metni açık erişimde değil, okunamadı. Bu yüzden
    okuyucu ajan atanmadı ve kararda kullanılmadı.
  - **MI-AOD:** CVF sayfası açılmadı (403 hatası). Yayın bilgisi arXiv'den ve yazarların sayfasından alındı.
- Önceki pilot deneyde her yöntem 50 kare seçti. Tek tohumla çalıştırıldı, mAP50-95 sonuçları:

  | Yöntem | mAP50-95 |
  |---|---|
  | İlk model | 0,555 |
  | Rastgele | 0,542 |
  | Belirsizlik | 0,592 |

  Tek tohum olduğu için bu bir kanıt sayılmaz. "100 → 100" deneyi bu yüzden en az 3 tekrarla yapılacak.

## 4. Verdiğim kararlar ve emin olmadığım yerler
Sentez ajanı açık sorular bıraktı. Kullanıcı uyuduğu için yönetici olarak şöyle karar verdim:
- **Deney havuzu:** Gerçek veriden yalnız okunarak, etiketli karelerden daha büyük ayrı bir kopya alınacak
  (`%TEMP%/abdul_deney_veri`). 150 karelik test kopyası 100 tohum + 100 seçim + test seti için yetmez.
- **Deneyin sürümü:** Gece önce "duman" sürümü çalışır (hattı sınamak için). Ardından zaman kalırsa "kısa" sürüm
  çalışır: 3 tekrar, 15 epoch. Tam sürüm yaklaşık 8 saat sürer; bu iş kullanıcıya bırakıldı.
- **"Neden önerdim" paneli:** Yalnız yönetici görür. Etiketçi uçlarına eklenmedi.
- **DINOv2:** Kurulmadı. Vektör kaynağı olarak YOLO'nun kendi iç vektörü (SPPF) kullanılıyor. Bu vektör küçük
  nesnelerden çok arka planı yansıtabilir; okuyucu ajanlar da bu riski yazdı.
- Henüz hiçbir yöntemin rastgele seçimden iyi olduğu kanıtlanmadı. Bunu "100 → 100" deneyi gösterecek.
