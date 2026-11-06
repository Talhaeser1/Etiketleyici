# Sabah raporu: gece çalışması (6 Kasım 2026)

Çalışma `gece-2026-11-06` dalında yapıldı, `main`'e birleştirilmedi. Gerçek veri klasörüne (`Downloads/testt3`) hiçbir şey
yazılmadı. Bütün denemeler `%TEMP%` altındaki kopyalarda yapıldı; `veri_klasoru.json` ilk hâline geri kondu.

## 1. Gece ne yapıldı

- **A (hatalar):**
  - Videonun neden hiç tahmin yapmadığı ölçülerek bulundu.
  - Etiket önerisi, video, kare seçimi ve SAHI tek bir tahmin fonksiyonunu kullanıyor.
  - Seçtiğin model her işte kullanılıyor.
  - Düğmeler tıklanınca görünür bir geri bildirim veriyor.
- **B (Kare Çıkarma sayfası):**
  - Üst menüde yeni sayfa: 7 yöntem kartı, her algoritma için canlı demo ve kaynaklar.
  - Yeni "Eşit pencere" yöntemi eklendi.
- **C (literatür ve aktif öğrenme):**
  - 19 makale, bağlantısı açılarak doğrulandı. 9'u okunup not çıkarıldı.
  - Seçim yöntemleri eklendi: TypiClust (tipik kare), ProbCover (kapsama) ve PPAL (kararsızlık).
  - "100 → 100" deneyi hem bir program olarak eklendi hem de gerçekten çalıştırıldı.
  - Etiketleme ekranına "Bu kareyi neden önerdim?" paneli ve ısı haritası eklendi.
  - Yeni sayfa: "AL Laboratuvarı" (`/al-lab`).
- **D (kapsamlı test):**
  - 31 tarayıcı testi (Playwright) yazıldı. Her test grubu 3 tur çalıştı.
  - Bulunan 2 uygulama hatası düzeltildi.

## 2. Sorduğun üç sorunun cevabı

**YOLOv8n modelin videoda neden hiç tahmin yapmadı?**
- Videodaki iki deneme senin modelinle değil, proje klasöründeki hazır `yolov8n.pt` ile çalışmıştı.
  - Hazır model COCO modelidir: genel nesneleri tanır, "insan" ve "taşıt" sınıflarını bilmez.
  - Ölçüm: hazır model 1114 karede 0 ve 8 kutu buldu. Senin modelin aynı videonun 10 karesinde 1786 kutu buldu.
- Neden karıştı: Pipeline'da eğittiğin model listeye hiç girmiyordu. Listede "yolov8n.pt" adıyla görünen tek şey hazır modeldi.
- Ne düzeltildi:
  - Pipeline'ın eğittiği model artık kendiliğinden model kütüphanesine giriyor.
  - Sınıfları uymayan modelin yanında "⚠ sınıfların uymuyor" yazıyor; video işi böyle bir modelle başlamıyor.
- **Senin yapacağın tek şey:** Eski modelin (`testt3_egitim/20261105-231417/models/yolov8n_1793913681/best.pt`) bu
  düzeltmeden önce eğitildi. Onu Model sekmesindeki "Kendi modelini ekle" ile bir kez ekle ve seç.

**"Yenile" düğmesi neden çalışmıyordu?**
- Çalışıyordu ama işe yaramıyordu: yalnız etiket sayılarını aynı veriyle yeniden çiziyordu. Model listesini hiç tazelemiyordu,
  bu yüzden yeni eklenen ya da eğitilen model görünmüyordu.
- Tıklanınca ekranda hiçbir şey değişmiyordu.
- Ne düzeltildi:
  - Düğme tıklanınca renk değiştiriyor ve "Yenileniyor…" yazıyor.
  - İş bitince "Güncellendi · saat" ya da "Zaten güncel" gösteriyor; hata olursa kırmızıya dönüyor.
  - Model listesini de tazeliyor.
  - Bu davranış programdaki diğer düğmelere de uygulandı (ortak yardımcı `frontend/ortak-dugme.js`).

**Kare çıkarırken SAHI ne işe yarıyor?**
- 4K karede bir insan yaklaşık 30 piksel boyundadır. Model kareyi 640 piksele küçültünce o insan 5 piksele iner ve kaybolur.
- SAHI resmi parçalara bölüp her parçaya ayrı bakar, böylece küçük nesneler parçada yeterince büyük kalır.
- Örnek bir karede normal tahmin 8 kutu, SAHI 33 kutu buldu.
- Kare seçerken iki işe yarar: küçük nesneli kareleri kaçırmazsın ve seçilen karelere daha iyi ön etiket gelir.
- Bedeli yavaşlıktır. Bu yüzden uygulama videoyu önce hızlı tarar, SAHI'yi yalnız seçilen karelerde açar.
- Kare Çıkarma sayfasında bunu kaydırıcıyla deneyebilirsin.

## 3. "100 → 100" deneyinin sonucu

- **Deney düzeni:**
  - 100 etiketli tohum kareden başlandı; her yöntem 100 kare daha seçti, sonra küçük bir eğitim yapıldı.
  - Etiketler senin etiketlerinden kopyalandı, yani deneyde "doğru cevap" olarak senin etiketlerin kullanıldı.
  - Test seti ayrı bir videodan (`test1`, 152 kare) alındı.
  - 3 tekrar × 5 yöntem, her eğitim 15 epoch; deney toplam 203 dakika sürdü.
- **Sonuç: Hiçbir yöntem rastgele seçimi açıkça geçemedi.** Farkların hepsi tekrarlar arasındaki oynamadan küçük
  ("ayırt edilemedi").

| Yöntem | mAP50-95 (ortalama ± sapma) | Rastgeleye göre fark |
|---|---|---|
| aktif (mevcut) | 0,577 ± 0,006 | +0,003 ± 0,019 |
| rastgele | 0,574 ± 0,013 | — |
| ppal | 0,567 ± 0,012 | −0,007 ± 0,021 |
| tipik | 0,559 ± 0,006 | −0,015 ± 0,008 |
| kapsama | 0,552 ± 0,023 | −0,022 ± 0,029 |

- Grafik: `ekran/deney-kisa.png`. Aynı sonuç AL Laboratuvarı sayfasında da görünüyor.
- Yorum: 15 epoch ve 3 tekrarla bu veri setinde yöntemler arasında fark görünmedi. Daha uzun deney ("tam", yaklaşık 8 saat)
  farkı gösterebilir de göstermeyebilir de.

## 4. Test sonuçları

| | Başlangıç | Bitiş |
|---|---|---|
| Normal testler (`python -m pytest testler -q`) | 300 geçti, 1 atlandı | 408 geçti, 2 atlandı |
| Tarayıcı testleri (`python -m pytest testler/e2e -m e2e -q`) | yok | 31 geçti |

- Tarayıcı testlerinin kapsamı:
  - 136 düğmeye tek tek basıldı.
  - Etiketle → kaydet → yeniden aç akışı denendi.
  - Farklı veri setleri denendi: tek sınıf, Türkçe karakterli ve boşluklu yol, boş etiket, 4K ve 1080p.
  - SAHI, iş iptali, aynı işi iki kez başlatma ve 390 piksel mobil genişlik denendi.
- Bulunan uygulama hataları ve durumları:
  - Başka sekmedeyken çıkan uyarılar görünmüyordu. Düzeltildi.
  - "Ham çıktı" düğmesi, sonuç hazır değilken basılınca tepki vermiyordu. Artık o durumda kapalı görünüyor.
  - Açık hata yok.
- Gece bulunup düzeltilen önemli hatalar:
  - Model listesi her modelin sınıfını okumak için 4–6 saniye bekliyordu; artık 5 milisaniyede okuyor.
  - YOLO iç vektör kancası gerçek modelde hiç çalışmıyordu. Bu yüzden "Akıllı seç" gerçek modelde hata veriyordu.
  - `/api/surum` ucu silinmişti, menüdeki sürüm alanı boş kalıyordu.

## 5. Yeni sayfalar ve nasıl açılır

`python run.py` ile programı aç, sonra:
- **Kare Çıkarma:** Üst menüde "Kare Çıkarma" sekmesi. Video sekmesinde de bu sayfaya bir bağlantı var.
- **AL Laboratuvarı:** Üst menüde "AL Laboratuvarı" ya da doğrudan `http://localhost:<port>/al-lab`.
- **"Bu kareyi neden önerdim?"** ve **ısı haritası:** Etiketleme ekranında, yalnız yönetici görür.

## 6. Emin olmadığım yerler ve senin kararın gerekenler

1. **Isı haritası yavaş:** Ölçüm büyük model (`yolo11m`), ekran kartı olmadan (CPU) ve testler aynı anda çalışırken yapıldı.
   500 maske 206 saniye sürdü. Ekran kartında ve küçük modelle çok daha kısa sürmesi beklenir ama ölçülmedi. Önerim:
   varsayılanı 200 maskeye indirmek.
2. **Tam deney (yaklaşık 8 saat) çalıştırılsın mı?** Komut:
   `python scripts/al_deney_calistir.py --veri <kopya klasör> --on-ayar tam --cikti <yeni klasör>`.
3. **DINOv2 kurulsun mu?** "Çeşitli seç" yöntemi bu kurulum olmadan kapalı. Kurmak için `pip install transformers`
   gerekir; model ilk kullanımda indirilir.
4. **TracIn "etki tahmini" (G6) yapılmadı.** Ekran kartına sığıyor ama eğitimde ara kayıt (checkpoint) açılmalı.
5. **`gece-2026-11-06` dalı incelenip `main`'e birleştirilsin mi?**
6. **Proje kökünde `.test-a1-*` klasörleri kaldı.** Codex bunları erişimi kapalı bıraktı; yönetici olarak silmen
   gerekebilir. Git bunları yok sayıyor.
7. **Codex kullanımı:** Gece bir kez haftalık sınıra takıldı, sıfırlama hakkın kullanıldı. Şu an 5 saatlik pencerede yaklaşık
   %55, haftalıkta yaklaşık %9 kullanıldı. Ücretsiz OpenCode modellerinin çoğunun sınırı doldu; çalışanlar:
   `nemotron-3.5-lightning-free`, `beam-free`.

## 7. Bütün özet dosyaları

| No | Dosya | Konu |
|---|---|---|
| 00 | `00-SABAH-OKU.md` | Bu rapor |
| 01 | `01-baslangic.md` | Hazırlık, yedek, başlangıç testi |
| 02 | `02-model-tahmin-hatasi.md` | YOLOv8n videoda neden tahmin yapmadı, tek çıkarım fonksiyonu |
| 03 | `03-aktif-model-her-yerde.md` | Seçilen model her işte |
| 04 | `04-yenile-dugmeleri.md` | Yenile ve düğme geri bildirimi |
| 05 | `05-kare-cikarma-sayfasi.md` | Kare Çıkarma sayfası ve demolar |
| 06 | `06-literatur-taramasi.md` | Literatür taraması |
| 07 | `07-secim-yontemleri-ve-deney.md` | Yeni seçim yöntemleri ve 100 → 100 deneyi |
| 08 | `08-neden-paneli-ve-isi-haritasi.md` | "Neden önerdim?" paneli ve ısı haritası |
| 09 | `09-al-laboratuvari.md` | AL Laboratuvarı sayfası |
| 10 | `10-kapsamli-test.md` | Playwright testleri (D1, D2, D3) |

Literatür notları: `docs/literatur/` (00-liste, 9 okuma notu, 99-karar).
