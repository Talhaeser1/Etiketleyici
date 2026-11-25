# Aktif Öğrenme Turnuvası — Plan (taslak, onay bekliyor)

Tarih: 2026-11-07 · Hazırlayan: Claude (yönetici) · Durum: **onay bekliyor, hiçbir şey başlatılmadı**

## 1. Ne yapmak istiyoruz?

Soru tek: **"Etiketlenecek kareyi akıllıca seçmek, rastgele seçmekten daha iyi bir model verir mi — hangi yöntem, hangi veride?"**

Şimdiye kadar bizim veride (yaklaşık 1000 video karesi) hiçbir yöntem rastgeleyi açıkça geçemedi. Bunun iki açıklaması olabilir:
- Yöntemler gerçekten işe yaramıyor (ya da bizim kodumuzda sorun var), **veya**
- Bizim veri çok benzer karelerden oluştuğu için rastgele zaten iyi.

Bunu ayırmak için yöntemleri **makalelerin kullandığı hazır veri setlerinde** (Pascal VOC 2007, COCO) da deneyeceğiz. Makalelerde fark çıkan yerde bizde de çıkarsa kodumuz doğru demektir; o zaman bizim veride fark çıkmaması verinin yapısından kaynaklanır.

Hedef: ~25 literatür yöntemi + 10 özgün yöntem = **~35 yöntem**, turnuva usulüyle.

## 2. Turnuva usulü (neden ve nasıl)

35 yöntemi her veride uzun uzun denemek günler sürer. Bunun yerine spor turnuvası gibi:

| Aşama | Veri | Kim girer | Ayar | Amaç | RTX 5070 süre (tahmin) |
|---|---|---|---|---|---|
| **0. Ön eleme (sağlamlık)** | küçük parça (VOC'tan 1000 foto) | 35 yöntemin hepsi | 1 tekrar, 1 tur, 5 epoch | Kodu bozuk olanı ayıklamak; "çalışıyor mu, mantıklı kare seçiyor mu" | ~1–2 saat |
| **1. Eleme** | Pascal VOC 2007 (~5 bin eğitim, ~5 bin sınav) | sağlam çıkan tümü | 3 tekrar, 2 tur, kısa eğitim | Umut vadedenleri bulmak | ~6–10 saat (1 gece) |
| **2. Final** | COCO'dan 20 bin foto havuz, COCO sınav seti (5 bin) | ilk 6–8 + zorunlu karşılaştırmalar | 3 tekrar, 3 tur, uzun eğitim | Makalelere yakın koşulda sınamak | ~8–12 saat (1 gece) |
| **3. Şampiyon** | tam COCO (118 bin) **ve** bizim veri | en iyi 2–3 + rastgele | 3 tekrar | Gerçek kazanç ve bizim uygulamaya uygunluk | ~10–15 saat |

**Zorunlu karşılaştırmalar** (her aşamada kalır, elenmez): Rastgele, Entropi, CoreSet. Böylece her sonucu bilinen bir ölçüte göre okuyabiliriz.

**Her turda süreç** (bugünkü deneyle aynı, adil düzen): aynı başlangıç fotoğrafları → yöntem yeni fotoğraf seçer → etiketleri hazır setten gelir → model yeniden eğitilir → ayrı sınav setinde puanlanır.

## 3. Kazananı nasıl seçeceğiz (önceden yazılmış kural)

Kurallar deney başlamadan yazılır ki sonuca göre kural değiştirilmesin:
- Ölçü: sınavda **mAP50-95** (ana), mAP50 (yardımcı).
- Her yöntem **aynı tekrarda aynı başlangıçla** rastgeleyle eşlenir → **eşli fark**.
- **Güven aralığı** (%95, bootstrap). Aralık 0'ı içeriyorsa "ayırt edilemedi".
- **Çoklu karşılaştırma düzeltmesi (Holm):** 35 yöntem denenince bazıları sırf şansla iyi görünür; bu düzeltme o "şans kazananlarını" eler. Önemli.
- Bir üst aşamaya çıkma: eşli fark > 0 ve 3 tekrarın en az 2'sinde kazanmış olmak; yer kalırsa en yüksek ortalama.
- Ayrıca kaydedilir: seçim süresi (saniye), GPU belleği, seçilen fotoğrafların sınıf dağılımı.

## 4. Denenecek yöntemler

### 4a. Literatür yöntemleri (~25) — liste taslak, Literatür Ajanı doğrulayacak
"Var" = kodda hazır. "Kaynak" sütunundaki her makale ajan tarafından arXiv/yayın sayfasından **açılıp doğrulanacak**; doğrulanamayan çıkarılır.

| # | Yöntem | Ne yapar (sade) | Aile | Kaynak (doğrulanacak) | Durum |
|---|---|---|---|---|---|
| 1 | Rastgele | Gelişigüzel seçer | ölçüt | — | var |
| 2 | En az güven | Modelin en emin olmadığı kutuları içeren foto | belirsizlik | klasik (Settles, AL survey) | yeni |
| 3 | Marj | İlk iki sınıf olasılığı birbirine en yakın olanlar | belirsizlik | klasik | yeni |
| 4 | Entropi (ortalama) | Kutu belirsizliklerinin ortalaması | belirsizlik | klasik | yeni |
| 5 | Entropi (toplam) | Toplamı — çok nesneli fotoya öncelik | belirsizlik | klasik | yeni |
| 6 | Aktif (uygulamanın puanı) | Bizim çok bileşenli öncelik puanı | hibrit | bizim | var |
| 7 | PPAL-DCUS | Kutu belirsizliği + sınıf zorluğu | belirsizlik | PPAL (CVPR 2024) | var |
| 8 | CALD | Görüntü bozulunca tahmin ne kadar değişiyor | tutarlılık | CALD | yeni |
| 9 | Çevirme tutarlılığı | Ayna görüntüde sonuç değişiyorsa seç | tutarlılık | TTA tabanlı AL | yeni |
| 10 | Komite (ara kayıtlar) | Eğitimin farklı anlarındaki modeller anlaşamıyorsa | komite | Query-by-Committee | yeni |
| 11 | Artırma topluluğu (BALD benzeri) | Farklı artırmalarla tahminler dağılıyorsa | komite | BALD | yeni |
| 12 | CoreSet | Etiketlilerden en uzak fotoları kapsar | çeşitlilik | Sener & Savarese (ICLR 2018) | yeni |
| 13 | k-means merkezleri | Kümelerin merkezine en yakın foto | çeşitlilik | klasik | yeni |
| 14 | Tipik (TypiClust) | Her kümeden en "tipik" foto | çeşitlilik | TypiClust (ICML 2022) | var |
| 15 | Kapsama (ProbCover) | Kapsanmamış bölgelerden seç | çeşitlilik | ProbCover (NeurIPS 2022) | var |
| 16 | Tipik + DINOv2 | 14, güçlü görüntü modeliyle | çeşitlilik | — | var |
| 17 | CoreSet + DINOv2 | 12, güçlü görüntü modeliyle | çeşitlilik | — | yeni |
| 18 | Kapsama + DINOv2 | 15, güçlü görüntü modeliyle | çeşitlilik | — | yeni |
| 19 | BADGE | Belirsizlik + çeşitlilik (gradyan uzayında k-means++) | hibrit | BADGE (ICLR 2020) | yeni |
| 20 | Cluster-Margin | Kümelerden sırayla en düşük marjlı | hibrit | Cluster-Margin (NeurIPS 2021) | yeni |
| 21 | Bilgi yoğunluğu | Belirsiz **ve** havuzda temsil gücü yüksek | hibrit | Settles & Craven (2008) | yeni |
| 22 | Sınıf dengeli belirsizlik | Az görülen sınıflara öncelik | hibrit | sınıf dengesizliği AL | yeni |
| 23 | Küçük nesne ağırlıklı | Küçük kutulara öncelik | hibrit | — | yeni |
| 24 | ALFA-Mix | Özellik karıştırınca etiket değişiyorsa | tutarlılık | ALFA-Mix (CVPR 2022) | uygulanabilirlik incelenecek |
| 25 | VAAL | Etiketli/etiketsiz ayırt edici ağ | çeşitlilik | VAAL (ICCV 2019) | isteğe bağlı (ağır) |

**Uygun değil, denenmeyecek (raporda gerekçesiyle):** Learning Loss ve MI-AOD — YOLO'nun yapısını değiştirmeyi gerektirir; bu, "uygulamadaki modelle aynı koşul" ilkesini bozar.

### 4b. Özgün yöntemler (10) — 3'ü hazır, 7'si aday
| # | Yöntem | Fikir (sade) | Durum |
|---|---|---|---|
| Ö1 | DKS — Düzeltme-Komşu | Modelin yanıldığı fotolara benzeyenler | kodda var |
| Ö2 | ÖTS — Ölçek Tutarlılığı | İki boyutta sonuç uyuşmuyorsa | kodda var |
| Ö3 | OSS — Olay Sınırı | Sahnenin aniden değiştiği anlar (video) | kodda var |
| Ö4 | Karışan sınıf çifti hedefleme | Sınavda en çok karışan iki sınıf (ör. insan↔taşıt) arasında kararsız kalınan fotolar | aday |
| Ö5 | Hata türü dengeleme | Model daha çok "kaçırıyor"sa kaçırma riskli, "yanlış alarm" veriyorsa alarm riskli fotoları seç | aday |
| Ö6 | Kapasite uyuşmazlığı | Küçük model (n) ile biraz büyüğü (s) farklı şey görüyorsa | aday |
| Ö7 | Boyut açığı | Etiketlilerde az bulunan nesne boyutlarını içeren fotolar | aday |
| Ö8 | Arka plan tuzağı | Boş arka planda çok sayıda zayıf "hayalet" tespit olan fotolar | aday |
| Ö9 | Bozulma dayanıklılığı | Bulanıklık/parlaklık değişince tespit kayboluyorsa | aday |
| Ö10 | Maliyet farkındalıklı | Belirsizlik / tahmini etiketleme emeği (kutu sayısı) — az emekle çok bilgi | aday |

"Özgün" demek: **bulabildiğimiz kadarıyla** aynısı yayımlanmamış. Özgünlük Denetçisi her aday için arama yapar; benzeri bulunursa yöntem kalır ama "X makalesine benzer" diye etiketlenir. Kesin "dünyada ilk" iddiası yapılmaz.

## 5. Ajanlar ve görevleri

Kod Codex ile, araştırma/denetim OpenCode ücretsiz modelleriyle yapılır; ben yalnız yönetir, doğrular ve sana raporlarım. Her ajanın çıktısı bir dosyadır; ben dosyayı kontrol etmeden sonraki aşamaya geçilmez.

| Ajan | Kim | Görev | Çıktı | Doğrulama |
|---|---|---|---|---|
| **A1 Literatür Araştırmacısı** | OpenCode (2 paralel) | 4a listesini kesinleştir: her yöntem için makale, arXiv bağlantısı, yöntemin bir paragraf özeti, YOLO'ya nasıl uyarlanır, makaledeki VOC/COCO sonucu (yalnız özetteki sayılar) | `literatur/yontemler.json`, `yontemler.md` | Ben bağlantıların bir kısmını açıp kontrol ederim; sayı uydurma yasak |
| **A2 Özgünlük Denetçisi** | OpenCode | Ö4–Ö10 için arXiv/Semantic Scholar araması; "benzeri bulundu: …" / "bulunamadı"; gerekirse aday değiştirme önerisi | `literatur/ozgunluk.md` | Bulunan makaleleri ben açarım |
| **A3 Yöntem Tasarımcısı** | Codex | Her yöntem için kısa tarif: girdi, puan formülü, seçim kuralı, beklenen davranış testi ("en kararsız fotoyu seçmeli") | `tasarim/yontem_kartlari.md` | A5 testleri bu karttan yazar |
| **A4 Kodlayıcılar** | Codex (5'erli gruplar) | Yöntemleri ortak bir "yöntem kayıt" yapısına ekle; mevcut 9 yöntemin davranışı değişmez | kopyada commitler | testler + A5 |
| **A5 Test ve Doğrulayıcı** | Codex + OpenCode denetçi | Her yönteme doğruluk testi; Aşama 0 ön elemesini çalıştır; kodu tasarım kartıyla karşılaştır | test sonuçları, `denetim/*.md` | tüm test paketi geçmeli |
| **A6 Altyapı** | Codex | Kaldığı yerden devam; ayrı sınav seti; VOC/COCO'yu bizim biçime çeviren betik; ev bilgisayarı kurulum betiği + Colab defteri; süre/maliyet ölçümü | `scripts/`, `colab/al_turnuva.ipynb`, `KURULUM_EV.md` | ben kısa bir deneme koşarım |
| **A7 Deney Koşucusu (Bekçi)** | betik | Aşamaları sırayla çalıştırır; takılırsa yeniden başlatır; internet/elektrik kesintisinden sonra kaldığı yerden sürer | `durum.txt`, sonuç klasörleri | saatlik raporum |
| **A8 Analist** | Codex | Her aşama sonunda istatistik (eşli fark, güven aralığı, Holm); "neden kazandı/kaybetti" hipotezleri; gerekirse takip deneyi önerir (kod değiştiremez) | `analiz/asama_N.md` | sayılar sonuc.json ile birebir |
| **A9 Raporcu** | Codex | Sade Türkçe rapor + makale sitesine "Turnuva sonuçları" sayfası (animasyonlu tablo/grafik) | `docs/gece-raporu/17-al-turnuvasi.md`, site sayfası | ben okurum |

## 6. Zaman çizelgesi (öneri)

| Gün | İş | Kim çalışır | Senin bilgisayarın |
|---|---|---|---|
| Gün 1 (gündüz) | A1, A2 araştırma → **sana liste onayı** | ajanlar | boş |
| Gün 1 (akşam) | A3 tasarım, A4 kodlama, A5 testler, A6 altyapı | Codex | yalnız kod yazılır |
| Gece 1 | Aşama 0 + Aşama 1 (VOC) | RTX 5070 | eğitim |
| Gün 2 | A8 analiz → **sana finalistler onayı** | ajanlar | boş |
| Gece 2 | Aşama 2 (COCO-20k) | RTX 5070 (veya Colab) | eğitim |
| Gece 3 | Aşama 3 (tam COCO + bizim veri) | Colab A100 önerilir | — |
| Gün 4 | A9 rapor + site, sana sonuç ve "uygulamaya hangisi eklensin" kararı | ajanlar | boş |

## 7. Donanım

- **Ev, RTX 5070 (12 GB):** Aşama 0–2 için yeterli; birim harcamaz. Gereken: güncel PyTorch (CUDA 12.8+; RTX 50 serisi eski sürümü tanımaz), ~25 GB disk (VOC + COCO), kod kopyası. Claude Code kuruluysa ben yönetirim; değilse tek komutluk betik.
- **Colab (600 birim):** Aşama 3 (tam COCO) veya evdeki bilgisayar meşgulken paralel deney. A100 saatte yaklaşık 10–15 birim (tahmin; Google değiştirebilir). Defter her aşamadan önce ölçüp "≈X saat, ≈Y birim" yazar ve onay ister.
- Veri setleri doğrudan çalıştığı makineye iner; Colab kullanılırsa senin internetinden geçmez.

## 8. Riskler ve önlemler

| Risk | Önlem |
|---|---|
| Codex 35 yöntemde hata yapar | Her yönteme davranış testi + Aşama 0 ön eleme; geçemeyen "elendi (hata)" olarak raporlanır |
| Şans kazananı (çok yöntem → bazıları tesadüfen iyi) | Holm düzeltmesi, eşli fark, en az 2/3 kazanma kuralı |
| Uydurma kaynak/sayı | Her bağlantı açılıp doğrulanır; özet dışı sayı yazılmaz |
| "Özgün" iddiasının yanlış çıkması | "Bulabildiğimiz kadarıyla" dili; benzeri bulunursa açıkça yazılır |
| Uzun deneyin yarıda kesilmesi | Her eğitimden sonra kayıt; kaldığı yerden devam (A6) |
| Ana projenin bozulması | Her şey kopyada (`deney-2026-11-07` dalı); birleştirme yalnız senin onayınla |
| Hiçbir yöntemin kazanmaması | Bu da sonuçtur: "bu tür veride rastgele yeterli" — uygulamada kullanıcıya dürüst öneri |

## 9. Senden beklenen kararlar

1. Bu planı onaylıyor musun (özellikle 35 yöntem ve turnuva kuralları)?
2. Aşama 0–2 evdeki RTX 5070'te, Aşama 3 Colab'da olsun mu?
3. Başlayınca ilk iş A1 + A2 (yalnız araştırma, eğitim yok); liste sana gelir, onayından sonra kodlama başlar.
