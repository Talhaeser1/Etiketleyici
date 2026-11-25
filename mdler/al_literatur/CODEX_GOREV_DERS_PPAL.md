# Codex görevi: Makale sitesine "Dersler" bölümü + ÖRNEK ders (PPAL)

Kullanıcı bu örneği onaylarsa aynı kalıpla 4 ders daha yapılacak. Bu yüzden kalıp **yeniden kullanılabilir** olsun.

## Yer ve kısıtlar
- Site: `docs/makale-sitesi/` (çevrimdışı, `file://` ile çift tıklayınca açılır; CDN, fetch, sunucu YOK).
- Mevcut stil/tema: `css/site.css`, `js/site.js` (açık/koyu tema düğmesi `#theme`, ok tuşlarıyla gezinme). Mevcut sayfaların
  davranışını BOZMA; yeni stiller `css/ders.css`, yeni betik `js/ders.js` + `js/ders-ppal.js` (dersin verisi ve demoları).
- Yeni dosyalar: `dersler.html` (5 ders kartı), `dersler/ders-ppal.html` (örnek ders).
- Üst gezinmeye (index.html, ozgun.html, pages/*.html ve build.py şablonu) **"Dersler"** bağlantısı ekle. build.py yeniden
  çalıştırılınca bağlantı kaybolmamalı (şablona ekle, sonra `python docs/makale-sitesi/build.py` çalıştır).
- 3B YOK. Tüm görseller elle üretilen **SVG** (2B). Grafik kütüphanesi yok.
- Her etkileşim klavyeyle de kullanılabilir (düğme/range input), `aria-label` var; `prefers-reduced-motion` desteklenir.
- 390 px mobilde yatay taşma yok.
- Örnekler genel (insan, araba, kedi, köpek, bisiklet); drone örneği YOK.
- Sayılar yalnız aşağıda verilenler; uydurma yok.

## dersler.html
Başlık "Dersler — 5 yöntemi sıfırdan öğren". Kısa giriş: "Her ders bir yöntemi adım adım, oynayarak öğretir." 5 kart:
1. **PPAL** — "Zor sınıfa dikkat et, sonra çeşitli seç" → `dersler/ders-ppal.html` (hazır)
2. **CALD / TTA tutarlılığı** — "Fotoğrafı aynala; model fikrini değiştiriyorsa öğret" (yakında)
3. **SHIFT** — "Videoda sahne değişince kare al" (yakında)
4. **MaxHerding** — "Havuzu en iyi kapsayan kareleri seç" (yakında)
5. **Active Teacher (sahte etiket)** — "Model emin olduğu yerleri kendi etiketlesin" (yakında)
"Yakında" kartları tıklanamaz, gri, `aria-disabled="true"`.

## Ders sayfası kalıbı (ders-ppal.html)
Üstte: başlık, alt başlık, **ilerleme çubuğu** ve 12 adımlık **adım gezgini** (1…12 numaralı düğmeler, "← Önceki" / "Sonraki →",
klavyede ←/→). Aynı anda tek adım görünür (`section.adim` gizle/göster). Adım numarası URL hash'inde (`#adim-5`) tutulur;
yenilemede aynı adım açılır. Son adımda "Dersi bitirdin" kutusu. Her adımda solda **anlatım** (madde madde), sağda **etkileşimli
çizim**; mobilde alt alta. Her adımın altında sarı "Akılda kalsın" kutusu (1 cümle).

Sağ kenarda (masaüstü) / en altta (mobil) her adımda görünen **"Algoritma"** paneli: aşağıdaki sözde kod; o adımın satırları vurgulu.
```
1  model ← etiketli fotolarla eğit
2  her sınıf c için zorluk d_c hesapla (eğitim sırasında, EMA)
3  w_c ← 1 + αβ·log(1 + γ·d_c)
4  her etiketsiz foto I için:
5      U(I) ← Σ kutular  w_sınıf · entropi(kutu)
6  aday ← U'ya göre en yüksek δ·b foto
7  her aday çifti için benzerlik S(A,B) (aynı sınıf nesneleri eşleştir)
8  seçilen ← k-Center-Greedy(aday, b, S)   (+ k-means++ iyileştirme)
9  seçilenleri insana etiketlet → 1'e dön
```

## 12 adımın içeriği (metinler sade Türkçe; MYO öğrencisi, sıfırdan)

### Adım 1 — Sorun ne?
Anlatım:
- Elimizde 1000 fotoğraf var, sadece 100'ünü etiketleyecek vaktimiz var.
- "Etiketlemek" = fotoğraftaki her nesnenin etrafına kutu çizip adını yazmak.
- Rastgele seçersek çok benzer fotoğraflar seçebiliriz; model aynı şeyi tekrar tekrar öğrenir.
- PPAL'in sorusu: "Modele en çok şey öğretecek 100 foto hangisi?"
Etkileşim: 24 küçük foto kutucuğu (SVG; basit şekillerle insan/araba/kedi sahneleri, bazıları neredeyse aynı — aynı renk tonunda
"kopya" grupları). "Rastgele 6 seç" düğmesi → seçilenler çerçevelenir; altta "seçilenlerde kaç kopya var" sayacı. "Yeniden"
düğmesi. Akılda kalsın: "Her fotoğraf aynı değerde değildir."

### Adım 2 — Model bir kutuda ne kadar emin? (olasılık)
Anlatım:
- Model her kutu için "bu %80 araba" gibi bir olasılık söyler.
- %50 ise model yazı-tura atıyor gibidir: en kararsız hali.
- YOLO gibi tek aşamalı modellerde her kutu için "bu sınıf mı, değil mi" iki seçenek vardır (makalede C' = 2).
Etkileşim: bir araba kutusu + kaydırıcı p (0.01–0.99). Çubuk grafik: "araba" p, "değil" 1−p. Kutunun rengi kararsızlıkla
değişir (yeşil emin → kırmızı kararsız). Akılda kalsın: "Kararsızlık, olasılık %50'ye yaklaştıkça artar."

### Adım 3 — Kararsızlığı ölçmek: entropi
Anlatım:
- Entropi = "ne kadar şaşkın" puanı. Formül: H = −p·log p − (1−p)·log(1−p).
- p = 0.5 → H en büyük (≈0.693); p = 0.99 → H ≈ 0.056 (neredeyse emin).
- Sadece formülü ezberleme: eğri tepe gibidir, tepe %50'de.
Etkileşim: H(p) eğrisi (SVG) + adım 2'deki kaydırıcıyla hareket eden nokta; anlık H değeri 3 basamak. Düğmeler "p=0.5", "p=0.9",
"p=0.99" hızlı ayar. Akılda kalsın: "Entropi = modelin şaşkınlık puanı."

### Adım 4 — Bir fotoğrafın puanı: kutuları topla
Anlatım:
- Bir fotoğrafta birden çok kutu olur. PPAL kutu entropilerini **toplar** (ortalama almaz).
- Toplamak, çok nesneli ve kararsız fotoğrafları öne çıkarır.
- Dikkat (bizim deneyden): toplam, kutu sayısı çok olan kareleri seçmeye eğilimlidir; etiketleme emeği de artar.
Etkileşim: bir foto, içinde 4 kutu (insan, araba, kedi, bisiklet); her kutunun p kaydırıcısı; tablo: sınıf | p | entropi;
alt satır "Foto puanı U = toplam". "Kutu ekle"/"Kutu sil" düğmeleri (en az 1, en çok 6). Akılda kalsın: "Foto puanı = kutu
şaşkınlıklarının toplamı."

### Adım 5 — Bazı sınıflar daha zor: zorluk ölçüsü q
Anlatım:
- Eğitim sırasında model, gerçek kutuyla kendi tahminini karşılaştırır.
- İki şeye bakar: sınıfı ne kadar doğru buldu (P) ve kutuyu ne kadar iyi oturttu (IoU = iki kutunun örtüşme oranı).
- Zorluk: q = 1 − P^ξ · IoU^(1−ξ). Makalede ξ = 0.6.
- P ve IoU büyükse q küçük (kolay); küçükse q büyük (zor).
Etkileşim: iki kutu (yeşil gerçek, mavi tahmin) — IoU kaydırıcısı mavi kutuyu kaydırır ve IoU canlı hesaplanır;
P kaydırıcısı; ξ kaydırıcısı (0–1, varsayılan 0.6). Sonuç q büyük yazıyla. Akılda kalsın: "Zorluk = yanlış sınıf + kötü kutu."

### Adım 6 — Sınıf zorluğunu biriktirmek (EMA)
Anlatım:
- Her eğitim adımında o sınıfın ortalama q'su hesaplanır, ama eski değer hemen unutulmaz.
- EMA (üstel hareketli ortalama): d ← m·d + (1−m)·(yeni ortalama q). Makalede m = 0.99; başlangıçta d = 1 (her sınıf zor sayılır).
- O adımda sınıf hiç görünmezse momentum küçülür (m ← 0.99·m): az görülen sınıf geç güncellenir.
Etkileşim: 3 sınıf (insan kolay q≈0.2, araba orta q≈0.4, kedi zor q≈0.7; her adımda ±0.05 gürültü, sabit tohumlu).
"1 adım", "10 adım", "100 adım", "Sıfırla" düğmeleri; çizgi grafikte 3 sınıfın d değeri zamanla düşüp kendi seviyesine yaklaşır.
"Kedi bu adımda görünmesin" onay kutusu (momentum kuralını gösterir). Akılda kalsın: "Zorluk yavaş yavaş öğrenilir, bir adımla değişmez."

### Adım 7 — Zorluğu ağırlığa çevirmek: w
Anlatım:
- w = 1 + αβ·log(1 + γ·d), γ = e^(1/α) − 1. Makalede α = 0.3, β = 0.2.
- d = 0 → w = 1 (normal); d = 1 → w = 1 + β = 1.2 (en çok %20 fazla önem).
- Yani zor sınıfın kutuları puanda biraz daha ağır basar; aşırı değil.
Etkileşim: w(d) eğrisi; α ve β kaydırıcıları (α 0.1–1, β 0–1); adım 6'daki 3 sınıfın d değerleri eğri üzerinde nokta olarak.
Akılda kalsın: "Zor sınıf = biraz daha fazla puan."

### Adım 8 — DCUS: zorlukla düzeltilmiş foto puanı
Anlatım:
- U(I) = Σ w_sınıf · entropi(kutu). Adım 4'ün toplamı, ama her kutu kendi sınıfının w'su ile çarpılır.
- Böylece "kararsız + zor sınıf" fotoğrafları öne geçer.
Etkileşim: 8 fotoluk liste (her birinin kutuları sabit veri), iki sütun sıralama: "Sadece entropi" ve "DCUS". Anahtar
"Zorluk katsayısı: açık/kapalı" → sıralamanın nasıl değiştiğini oklarla göster (yer değiştiren fotolar vurgulu). Akılda kalsın:
"DCUS = entropi + sınıf zorluğu."

### Adım 9 — Aday havuzu: δ·b
Anlatım:
- En yüksek puanlı b foto doğrudan seçilmez. Önce **δ·b** tane aday ayrılır (makalede δ = 4).
- Neden? En kararsız fotolar çoğu zaman birbirine çok benzer (videoda ardışık kareler gibi). Adaydan çeşitli olanları seçeceğiz.
- Makalede δ = 1 (havuz = bütçe) olunca sonuç DCUS'un tek başına sonucuyla aynı çıkıyor: çeşitlilik payı kalmıyor.
Etkileşim: 24 foto puana göre sıralı şerit; b kaydırıcısı (1–6), δ kaydırıcısı (1–6) → ilk δ·b foto "aday" rengiyle; kopya
grupları aynı renkte, aday içinde kaç kopya var sayacı. Akılda kalsın: "Önce geniş aday listesi, sonra çeşitlilik."

### Adım 10 — İki foto ne kadar benzer? (CCMS, 2B vektör uzayı)
Anlatım:
- Model her nesne için bir **öznitelik vektörü** çıkarır: nesneyi anlatan sayı listesi. Burada 2 sayıya indirip düzlemde gösteriyoruz.
- Benzerlik ölçüsü kosinüs: iki ok aynı yöne bakıyorsa benzer (1), dik ise ilgisiz (0).
- PPAL yalnız **aynı sınıftaki** nesneleri karşılaştırır (araba ↔ araba). A'daki her nesne B'deki en benzer aynı sınıf nesneyle eşleşir;
  aynı sınıf yoksa 0. Puan cos + 1. Nesneler model güveni t ile ağırlıklanır; A→B ve B→A ortalaması alınır.
- Formül: S'(A,B) = Σ t_i · s_i / Σ t_i ;  S(A,B) = ½ (S'(A,B) + S'(B,A)).
Etkileşim: sol: A ve B fotoları (renkli nesneler). Sağ: 2B düzlem, her nesne bir ok (renk = sınıf). Okların uçları **sürüklenebilir**
(fare ve dokunma; klavyeyle ok tuşu alternatifi). Eşleşme çizgileri ve her eşleşmenin s değeri, alt kısımda S'(A,B), S'(B,A), S(A,B)
canlı hesaplanır. Hazır düğmeler: "Neredeyse aynı kareler", "Farklı sahneler", "Ortak sınıf yok". Akılda kalsın: "Benzerlik nesne
nesne, sınıf sınıf ölçülür."

### Adım 11 — Çeşitli seçmek: k-Center-Greedy
Anlatım:
- Amaç: seçilen fotolar birbirine olabildiğince **benzemesin**.
- Kural: her adımda, şimdiye kadar seçilenlerin hepsine en uzak (en az benzer) adayı seç.
- Makalede sonra k-means++ ile 100 tur iyileştirme yapılır (merkez = kümesindeki diğerlerine toplam benzerliği en yüksek foto).
Etkileşim: 2B düzlemde 16 aday nokta (4 küme halinde; her nokta bir foto, rengi DCUS puanı). b kaydırıcısı (1–6).
"1 adım seç" düğmesi: en uzak noktayı vurgular, ona çizgi çeker, mesafeyi yazar; "Hepsini seç", "Sıfırla". Karşılaştırma anahtarı
"Sadece en yüksek puanlı b'yi seç" → seçilenlerin tek kümede toplandığı görülür; altta "kaç farklı küme kapsandı: x/4".
Akılda kalsın: "Kararsız ama birbirinden farklı."

### Adım 12 — Makalede ne yapmışlar, sonuç ne, bizde ne oldu?
Anlatım (kart kart):
- **Kurulum:** RetinaNet + ResNet-50 (MMDetection), Pascal VOC 07+12 eğitim, VOC07 test. Başlangıç %5 etiket, her tur +%2,5, 6 tur;
  her tur 26 epoch; 3 farklı başlangıçla ortalama. Ayarlar: δ=4, ξ=0.6, m=0.99, α=0.3, β=0.2.
- **Sonuç (Tablo 1, mAP):** çubuk grafik, 3 bütçe (%7,5 / %10 / %20), 4 seri:
  Rastgele 51.5 / 57.6 / 66.6 · Entropi 58.5 / 63.2 / 70.9 · Sadece DCUS 60.5 / 64.4 / 71.6 · PPAL (DCUS+CCMS) 60.8 / 66.2 / 72.6.
  Seri aç/kapa düğmeleri; çubuğa gelince değer.
- Makalenin dersi: belirsizlik erken turlarda, çeşitlilik sonraki turlarda daha önemli.
- **Bizim senaryoda dikkat:** YOLOv8n + video kareleriyle yapılan bir çalışmada (Le ve ark. 2026) PPAL rastgeleyi yalnız +0,83 mAP50-95
  geçti ve fark istatistiksel olarak belirsiz. Bizim uygulamadaki PPAL-DCUS uyarlaması da video karelerinde rastgeleyi geçemedi.
  Muhtemel neden: ardışık kareler çok benzer; makaledeki çeşitlilik adımı (CCMS) bizde DINOv2 vektörüyle yaklaşık yapılıyor.
- **Veri şeması** (SVG akış şeması, kutular+oklar): Etiketsiz foto → YOLO → her kutu {sınıf, olasılık p, güven t, kutu xyxy,
  öznitelik vektörü f} → DCUS (entropi × w) → U(I) → aday δ·b → CCMS benzerlik matrisi → k-Center-Greedy → seçilen b foto → insan.
  Yan girdi: eğitimden gelen sınıf zorluğu d_c → w_c.
- **Neye bağlı** (bağımlılık haritası, SVG): U ← (entropi ← p) ve (w ← d ← q ← P, IoU, ξ; EMA m; α, β); seçim ← (aday ← U, δ, b) ve
  (S ← f, t, sınıf). Bir düğüme tıklayınca o düğümün tanımı ve hangi adımda anlatıldığı (tıklayınca o adıma gider) gösterilir.
- **Mini sınav** (4 soru, çoktan seçmeli, anında açıklamalı geri bildirim; puan):
  1. p=0.5 olan kutunun entropisi nasıldır? (en yüksek ✔ / en düşük / sıfır)
  2. w neden en fazla 1+β olur? (d en fazla 1 olduğu için ✔ / α yüzünden / rastgele)
  3. δ=1 olursa ne olur? (çeşitlilik adımı etkisiz kalır ✔ / daha çeşitli seçer / hata verir)
  4. CCMS iki fotoyu karşılaştırırken neyi eşleştirir? (aynı sınıftaki nesneleri ✔ / piksel renklerini / dosya adlarını)
- **Sözlük:** etiket, kutu, olasılık, entropi, IoU, EMA, öznitelik vektörü, kosinüs benzerliği, aday havuzu, bütçe (b), çeşitlilik.
- Kaynak: Yang ve ark., *Plug and Play Active Learning for Object Detection*, CVPR 2024, arXiv 2211.11612 (bağlantı, yeni sekme).

## Kabul ölçütü
- `dersler.html` ve `dersler/ders-ppal.html` `file://` ile konsol hatasız açılır; tüm düğme/kaydırıcı/sürükleme çalışır.
- Tüm hesaplar (entropi, IoU, q, EMA, w, U, S, k-Center) `js/ders-ppal.js` içinde saf fonksiyonlar; `window.DersPPAL.hesap` altında
  dışa açık (test için).
- `audit.py` yeni sayfaları da kapsar (sayfa listesine ekle) ve geçer; 1280 ve 390 px ekran görüntüleri `ekran/` altına.
- README.md (site) güncellenir: Dersler bölümü ve kalıbın nasıl kopyalanacağı.
- Commit atma.
