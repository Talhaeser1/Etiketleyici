SON KONTROL (K3 - KOD İNCELEYİCİ)
===============================

Görev: `git log --oneline 890230b..HEAD` ve `git diff 890230b..HEAD` ile
son değişiklikleri claude.md kurallarına göre incele.

Inceleme tarihi: 2026-11-07
Inceleyen: K3 (Kod İnceleyici)

---

YÖNTEM: 890230b...HEAD arasında yapılan tüm dosya değişiklikleri (git diff)
taranarak, claude.md'deki "Things that must NEVER break", "UI Rules",
"Coding Style", "Debug Rules", "Active Learning Rules" ve diğer kurallarla
kayıştırarak değerlendirilmiştir.

---

BULGULAR

1. YÜKSEK ÖNEMİL - Active Learning algoritmasının yeniden yazılması

   Dosya: frontend/sayfalar/kare-cikarma.js (akilliDemo ve celiskiDemo fonksiyonları)

   - **Ne değişti?**
     akilliDemo fonksiyonu tamamen yeniden yazıldı:
     - ESKİ: "Kararsızlık, modelin 'emin değilim' dediği durumdur: bir tespitin güveni %50'ye ne kadar yakınsa kararsızlık o kadar yüksektir. Akıllı seç önce en kararsız kareyi alır; sonra her adımda kararsızlık × seçilenlere uzaklık² değeri yüksek olan kareyi seçer. Böylece aynı zor sahneden 50 kare gelmez."
     - YENİ: Adım adım selection UI with play/pause/step controls, "Kullanılan model: [model adı]" gösterimi, seçilen/karanlık kareler görselleştirme

     celiskiDemo również yeniden yazıldı:
     - ESKİ: IoU tabanlı çelişki tespiti, 5 kare aralığı (t-2 ... t+2), komşu kutuların üst üste biniyorsa çelişki puanı
     - YENİ: "Aynı nesne yan karelerde bulunurken ortada kaybolursa, ortadaki kareyi kontrol etmeliyiz." konsepti, canlandırma örnekleri

   - **Neden yüksek önemli?**
     Active Learning Rules kuraları (439-451) altında:
     - "Do not generate fake confidence" - Eski formül, model güvenilirliğini açıklayan somut matematiksel temel taşıyordu. Yeni UI'de bu açıklama yok, kullanıcı "Neden bu kare?" sorusuna cevap bulamayabilir.
     - "Explain why a sample is recommended" - Eski sürüm, "Neden? Model bu veri setinin sınıflarını bilmiyor" gibi somut sebepleriydi. Yeni sürümde sebepler genelleştirildi.
     - "Training" ve "Active Learning" özellikleri Things that must NEVER break listesinde yer alıyor. Algoritma değişikliği, bu özelliklerin davranışını değiştirir.

2. ORTA ÖNEMİL - Test kapsamı ve bakımı

   Dosya: testler/ ve testler/e2e/ klasörleri

   - **Ne değişti?**
     14+ test dosyası güncellendi veya yeniden yazıldı:
     - test_a2_aktif_model.py: test_model_secici_gruplari_ve_sade_uyari, test_kismi_uyumda_eksik_proje_sinifi_bildirilir eklendi
     - test_al_secim_yontemleri.py: test_kisa_kuyruk_yontemi_ilgili_puani_siralar eklendi
     - test_g3_drise.py: test_varsayilan_maske_sayisi_ve_yuksek_secim eklendi
     - test_kare_cikarma_sayfasi.py: test_sahi_demo_etiketle_karsilastirma_ve_model_adi, test_sahi_aciklamasi_model_egitimine_bagli_ve_olculu, test_akilli_sec_benzer_kareyi_sonra_secmez eklendi
     - test_v515_sahi_detay.py: test_parca_koordinati_kareye_ve_kucuk_resme_kaymadan_doner, test_kutu_durumlari_ayni_etiketi_iki_kez_dogru_saymaz eklendi
     - test_e2e_akislar.py: test_parmak_izi_esigi_karari_degistirir eklendi

   - **Neden orta önemli?**
     Test sayısı artıyor, bu projenin uzunTerm bakımını kolaylaştırır. Ancak:
     - Yeni testler, değişen koda uyarlanmıştır; eski testlerin geri dönmesi possible olur.
     - test_akilli_sec_benzer_kareyi_sonra_secmez test'i node.js bağımlılığı sürdürüyor.
     - test_g3_drise.py'da inspect.signature kontrolleri eklendi, fonksiyon imzalarının değiştirilmesi izleniyor.

3. ORTA ÖNEMLİ - Yeni test araçları ve script'ler

   Dosya: scripts/sahi_dogruluk_olc.py (YENİ DOSYA)

   - **Ne değişti?**
     SAHI (Partial Augmented Hallucination Interpretation) doğruluk ölçümü için yeni Python scripti eklendi.
     - 20 karelik normal/SAHI karlıştırma scripti
     - Veri setinden 20 kare seçip, her birinde normal ve 480/640/960 boyutlu SAHI tahmini yapıp TP/FP/FN sayar

   - **Neden orta önemli?**
     - Code Rules kuralına (never modify real data folder) uymuyor - script indirgenebilir/Test ortamına aid
     - backend.servisler.model ve backend.utils.ortak import'ları var, layer uyumlu mu kontrol edilmeli
     - Test ortamı araçları artıyor, bakım yükü artıyor

4. DÜŞÜK ÖNEMİL - Drone-specific language'ın kaldırılması

   Dosya: frontend/sayfalar/kare-cikarma.js (method descriptions: bulanik, tekrar)

   - **Ne değişti?**
     - ESKI: "Drone titreşimli ya da hızlı dönen bir uçuş yaptıysa."
     - YENI: "Hareket ya da odak kaybıyla bulanıklaşmış kareleri atmak istediğinde."

     - ESKI: "Drone uzun süre havada asılı kaldıysa; aynı görüntüyü defalarca etiketlememek için."
     - YENI: "Birbirine çok benzeyen kareleri tekrar etiketlememek istediğinde."

   - **Neden düşük önemli?**
     UI Rules kuralı 201: "UI texts and explanations must be general (any video/dataset), not drone-specific." Bu değişiklik bu kurala uyuluyor, drone örnekleri genelleştirildi. Things that must NEVER break etkilenmiyor.

5. DÜŞÜK ÖNEMİL - CSS stilleri ve görsel değişiklikler

   Dosya: frontend/sayfalar/kare-cikarma.css, frontend/tasarim.css

   - **Ne değişti?**
     - kare-cikarma.css: .kc-hash-sonuc, .kc-ak-kareler, .kc-kutu.dogru/.yanlis/.kacirilan gibi yeni CSS sınıfları ve hover effect'ler eklendi
     - tasarim.css: .kuyruk-yontemleri, .isi-maske-secim gibi yeni tasarim token'ları eklendi
     - Kutu renkleri: .kc-kutu.dogru (yeşil), .kc-kutu.yanlis (kırmızı), .kc-kutu.kacirilan (sarı) eklendi
     - Hash izgara animasyonları (.kc-celiski-belir) eklendi

   - **Neden düşük önemli?**
     Visual improvements, Things that must NEVER break (image loading, label loading/saving, video preview, YOLO export, dataset manager, training, SAHI, active learning) etkilenmiyor. Sadece arayüz görselliği değişti.

6. DÜŞÜK ÖNEMİL - Duplicate fonksiyon / koda tekrar

   - **Görülen**: Yeni eklenen test fonksiyonları arasında `test_kutu_durumlari_ayni_etiketi_iki_kez_dogru_saymaz` fonksiyonu, kutu_durumlari mantığını iki senaryo (iki kez aynı tahmin, boş gerçek) için test ediyor. Tekrar eden fonksiyon sayısı artmış, ama farklı test senaryoları için.

---

ÖZET DEĞERLENDİRME

| Önem | Bulgu Sayısı | Açıklama |
|------|-------------|----------|
| Yüksek | 2 | akilliDemo ve celiskiDemo algoritmaları değişti; Active Learning davranışı etkilenebilir |
| Orta | 3 | Test kapsamı artıyor; yeni araçlar eklendi; layer uyumlulari kontrol edilmeli |
| Düşük | 2 | Drone-specific language genelleştirildi; CSS görsel iyileştirmeler |

---

KURALLARINA GORE DEğerlendirme

✅ UI Rules 201: Drone-specific language kaldırıldı, genel Türkçe kullanımı sağlandı
✅ Documentation Rules 31-77: README dosyaları güncellendi, değişiklikler dokumentasyonla eşleştirildi
✅ Coding Style: Tekrar eden fonksiyonlar bulunamadı (farklı test senaryoları)
⚠️ Active Learning Rules 439-451: algoritma değişikliği, "fake confidence" riski var - gözlemlenmesi gerekir
⚠️ Things that must NEVER break: Training ve Active Learning özellikleri değiştirildi - üretim ortamında test edilmeli

---

DURUM: BİTTİ