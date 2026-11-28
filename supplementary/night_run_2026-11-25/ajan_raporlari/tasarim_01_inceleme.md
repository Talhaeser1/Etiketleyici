# Tasarım 01 — Arayüz incelemesi (ekran görüntüleri, ölçümler, öneriler, taslaklar)

- **Tarih:** 2026-11-25 · **Ajan:** tasarımcı (UI/UX + ön yüz) · **Durum:** TAMAMLANDI
- **Kapsam:** uygulamanın geçici kopyası (`gecici/uygulama_P`), geçici veri (`gecici/veri_P`, 120 kare 3840×2160, 470 kutu: insan 390, tasit 80), port 5102, `--device cpu`.
- **Ana uygulamanın ve kopyanın kaynak kodu DEĞİŞTİRİLMEDİ.** Öneriler yalnız bu raporda ve `tasarim_taslaklari/` altındaki bağımsız HTML dosyalarında.
- **Araç:** Playwright + Edge (headless), tek tarayıcı, tek sayfa. Ölçümler `page.evaluate` ile hesaplanmış stil ve kutu ölçülerinden; betikler `gecici/tasarimci/` (`cek.py`, `olcum.js`, `analiz.py`, `taslak_uret.py`, `taslak_cek.py`).
- **Okuma kuralı:** Bölüm 2 yalnız ÖLÇÜLEN şeyleri içerir. Bölüm 3 ve sonrası GÖRÜŞtür (tasarımcı yargısı); her gözlem bir ekran görüntüsüne bağlıdır. Bölüm 4 hafızadan genel bilgidir, doğrulanmadı.

## 0. Kısa özet

1. 113 ekran görüntüsü alındı (4 tema × 5 çözünürlük etiketleme, 8 sekme × 4 çözünürlük, yoğun sekme 4 temada, ayrı sayfalar, dialoglar, durumlar). 105 ekranda otomatik ölçüm yapıldı (8 "tam sayfa" görüntüsü ölçülmedi).
2. **Renk kontrastı iyi:** 105 ekrandaki 6044 görünür metin öğesinden yalnız 1 gerçek düğme metni eşik altında (Spatial temada `/kilavuz` sayfasındaki `#sTemiz`, 2,61:1). Tema belirteçleri AA düzeyini karşılıyor.
3. **Asıl sorun alan ve düzen:** 1920×1080'de görüntü ekranın %49,3'ünü, 1366×768'de %35,3'ünü, 900×700'de %11,5'ini kaplıyor. 1366×768 ve altında sınıf düğmeleri ve kutu listesi görünür alanda değil (sağ panel içeriği 1316 px, görünen 658 px).
4. **Küçük nesne sorunu:** sığdırılmış ölçekte ortanca kutu 1920'de 22,5×24,9 px, 1366'da 13,5×15 px. Tuvaldeki sınıf etiketi 18 px yüksek, seçili kutunun 8 tutamağı 9×9 px: etiket ve tutamaklar nesnenin kendisinden büyük.
5. **Kutu rengi ayırt edilebilirliği:** kutu rengi ile kutu çevresindeki görüntünün parlaklık kontrastı ortanca 1,72 (insan, #E9AE3A) ve 1,18 (tasit, #4FA3E0). Çift kontur (koyu + açık) önerisi bunu matematiksel olarak ≥4,58'e çıkarır.
6. 7 taslak HTML + 23 taslak görüntüsü üretildi. Odak modu taslağında görüntü alanı 1920'de %49,3 → %91,3; üç sütun taslağında %64,7.

## 1. Ekran görüntüsü dizini

Klasör: `../ekran_goruntuleri/tasarim/` (113 PNG, 70 MB). Ad kalıbı: `<ekran>_<tema>_<mod>_<genişlik>[_durum].png`.
Temalar: `studio` (AI Studio Pro, koyu, varsayılan), `klasik` (Classic Dark, koyu), `uzay` (Spatial, AÇIK), `kontrol` (Mission Control, koyu).

**Önemli not (tema × açık/koyu):** uygulamada açık/koyu bağımsız bir anahtar değildir; mod temadan gelir (`frontend/tema.js:11`, `MODLAR`). Üç tema koyu, yalnız Spatial açıktır; sağ üstteki güneş/ay düğmesi Spatial ↔ AI Studio Pro arasında geçer. Bu yüzden "4 tema × açık/koyu = 8" değil, 4 birleşim vardır ve dördü de çekildi.

Çözünürlükler: 1920×1080, 1366×768, 1280×720, 900×700; etiketleme için ayrıca 2560×1440. `_tamsayfa` dosyaları sekmenin bütün içeriğini tek görüntüde verir (görüntü alanı yüksekliği içerik kadar büyütülerek alındı).

Açılışta kendiliğinden açılan pencere: `#dlgDuzen` ("Veri setini tek klasörde topla"). Açık hâli `etiketleme_studio_koyu_1920_acilis_dialog_acik.png`, kapatılmış hâli `..._acilis_dialog_kapali.png`. Diğer bütün görüntülerde pencere `localStorage` erteleme anahtarıyla kapalı tutuldu ("Yeni düzene taşı" düğmesine hiç basılmadı).

Boş durum (`..._bos_durum_taklit.png`) sunucu verisine dokunmadan, tarayıcıda `/api/info` yanıtındaki görüntü listesi boşaltılarak elde edildi; ekrandaki "Klasöre 120 yeni resim eklendi" bildirimi bu taklidin yan etkisidir, gerçek boş klasörde çıkmaz.


**Etiketleme ekranı** (34)

| Dosya | Not |
|---|---|
| [etiketleme_klasik_koyu_1280.png](../ekran_goruntuleri/tasarim/etiketleme_klasik_koyu_1280.png) |  |
| [etiketleme_klasik_koyu_1366.png](../ekran_goruntuleri/tasarim/etiketleme_klasik_koyu_1366.png) |  |
| [etiketleme_klasik_koyu_1920.png](../ekran_goruntuleri/tasarim/etiketleme_klasik_koyu_1920.png) |  |
| [etiketleme_klasik_koyu_2560.png](../ekran_goruntuleri/tasarim/etiketleme_klasik_koyu_2560.png) |  |
| [etiketleme_klasik_koyu_900.png](../ekran_goruntuleri/tasarim/etiketleme_klasik_koyu_900.png) |  |
| [etiketleme_kontrol_koyu_1280.png](../ekran_goruntuleri/tasarim/etiketleme_kontrol_koyu_1280.png) |  |
| [etiketleme_kontrol_koyu_1366.png](../ekran_goruntuleri/tasarim/etiketleme_kontrol_koyu_1366.png) |  |
| [etiketleme_kontrol_koyu_1920.png](../ekran_goruntuleri/tasarim/etiketleme_kontrol_koyu_1920.png) |  |
| [etiketleme_kontrol_koyu_2560.png](../ekran_goruntuleri/tasarim/etiketleme_kontrol_koyu_2560.png) |  |
| [etiketleme_kontrol_koyu_900.png](../ekran_goruntuleri/tasarim/etiketleme_kontrol_koyu_900.png) |  |
| [etiketleme_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1280.png) |  |
| [etiketleme_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1366.png) |  |
| [etiketleme_studio_koyu_1366_menu_solda.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1366_menu_solda.png) | Menü konumu: Solda |
| [etiketleme_studio_koyu_1366_paneller_kapali.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1366_paneller_kapali.png) | Q ve Shift+Q ile iki panel kapalı |
| [etiketleme_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920.png) |  |
| [etiketleme_studio_koyu_1920_acilis_dialog_acik.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_acilis_dialog_acik.png) | Açılışta kendiliğinden açılan #dlgDuzen |
| [etiketleme_studio_koyu_1920_acilis_dialog_kapali.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_acilis_dialog_kapali.png) | Dialog kapatıldıktan sonraki varsayılan açılış (ETİKETSİZ listesi boş) |
| [etiketleme_studio_koyu_1920_bos_durum_taklit.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_bos_durum_taklit.png) | Boş durum: /api/info yanıtındaki görüntü listesi tarayıcıda boşaltılarak taklit edildi (sunucu verisine dokunulmadı) |
| [etiketleme_studio_koyu_1920_kisayollar_acik.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_kisayollar_acik.png) | Sol alttaki 'Kısayollar' açılır bölümü |
| [etiketleme_studio_koyu_1920_kutusuz_kare.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_kutusuz_kare.png) | Etiketli ama kutusuz (nesnesiz) kare |
| [etiketleme_studio_koyu_1920_menu_solda.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_menu_solda.png) | Menü konumu: Solda |
| [etiketleme_studio_koyu_1920_paneller_kapali.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_paneller_kapali.png) | Q ve Shift+Q ile iki panel kapalı |
| [etiketleme_studio_koyu_1920_sadece_ciz_kilavuz_cizgi.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_sadece_ciz_kilavuz_cizgi.png) | Sadece çiz modu, fare tuvalde: kılavuz çizgileri |
| [etiketleme_studio_koyu_1920_secili_kutu_sigdirilmis.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_secili_kutu_sigdirilmis.png) | Sığdırılmış ölçekte seçili kutu: tutamaklar nesneyi örtüyor mu |
| [etiketleme_studio_koyu_1920_yakin_kucuk_nesneler.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_yakin_kucuk_nesneler.png) | Tekerlekle yakınlaştırılmış küçük nesneler |
| [etiketleme_studio_koyu_1920_yakin_secili_kutu.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_1920_yakin_secili_kutu.png) | Yakınlaştırılmış, seçili kutu ve tutamaklar |
| [etiketleme_studio_koyu_2560.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_2560.png) |  |
| [etiketleme_studio_koyu_900.png](../ekran_goruntuleri/tasarim/etiketleme_studio_koyu_900.png) |  |
| [etiketleme_uzay_acik_1280.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_1280.png) |  |
| [etiketleme_uzay_acik_1366.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_1366.png) |  |
| [etiketleme_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_1920.png) |  |
| [etiketleme_uzay_acik_1920_secili_kutu_sigdirilmis.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_1920_secili_kutu_sigdirilmis.png) |  |
| [etiketleme_uzay_acik_2560.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_2560.png) |  |
| [etiketleme_uzay_acik_900.png](../ekran_goruntuleri/tasarim/etiketleme_uzay_acik_900.png) |  |

**Ana sayfa sekmeleri** (52)

| Dosya | Not |
|---|---|
| [sekme_ayarlar_klasik_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_klasik_koyu_1920.png) |  |
| [sekme_ayarlar_kontrol_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_kontrol_koyu_1920.png) |  |
| [sekme_ayarlar_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_studio_koyu_1280.png) |  |
| [sekme_ayarlar_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_studio_koyu_1366.png) |  |
| [sekme_ayarlar_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_studio_koyu_1920.png) |  |
| [sekme_ayarlar_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 2250 px) |
| [sekme_ayarlar_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_studio_koyu_900.png) |  |
| [sekme_ayarlar_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/sekme_ayarlar_uzay_acik_1920.png) |  |
| [sekme_egitim_klasik_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_egitim_klasik_koyu_1920.png) |  |
| [sekme_egitim_kontrol_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_egitim_kontrol_koyu_1920.png) |  |
| [sekme_egitim_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_egitim_studio_koyu_1280.png) |  |
| [sekme_egitim_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_egitim_studio_koyu_1366.png) |  |
| [sekme_egitim_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_egitim_studio_koyu_1920.png) |  |
| [sekme_egitim_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_egitim_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 4949 px) |
| [sekme_egitim_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_egitim_studio_koyu_900.png) |  |
| [sekme_egitim_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/sekme_egitim_uzay_acik_1920.png) |  |
| [sekme_kare_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_kare_studio_koyu_1280.png) |  |
| [sekme_kare_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_kare_studio_koyu_1366.png) |  |
| [sekme_kare_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_kare_studio_koyu_1920.png) |  |
| [sekme_kare_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_kare_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 4787 px) |
| [sekme_kare_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_kare_studio_koyu_900.png) |  |
| [sekme_kilavuz_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_kilavuz_studio_koyu_1280.png) |  |
| [sekme_kilavuz_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_kilavuz_studio_koyu_1366.png) |  |
| [sekme_kilavuz_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_kilavuz_studio_koyu_1920.png) |  |
| [sekme_kilavuz_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_kilavuz_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 1450 px) |
| [sekme_kilavuz_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_kilavuz_studio_koyu_900.png) |  |
| [sekme_model_klasik_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_model_klasik_koyu_1366.png) |  |
| [sekme_model_klasik_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_model_klasik_koyu_1920.png) |  |
| [sekme_model_kontrol_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_model_kontrol_koyu_1366.png) |  |
| [sekme_model_kontrol_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_model_kontrol_koyu_1920.png) |  |
| [sekme_model_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_model_studio_koyu_1280.png) |  |
| [sekme_model_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_model_studio_koyu_1366.png) |  |
| [sekme_model_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_model_studio_koyu_1920.png) |  |
| [sekme_model_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_model_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 3403 px) |
| [sekme_model_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_model_studio_koyu_900.png) |  |
| [sekme_model_uzay_acik_1366.png](../ekran_goruntuleri/tasarim/sekme_model_uzay_acik_1366.png) |  |
| [sekme_model_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/sekme_model_uzay_acik_1920.png) |  |
| [sekme_rapor_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_rapor_studio_koyu_1280.png) |  |
| [sekme_rapor_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_rapor_studio_koyu_1366.png) |  |
| [sekme_rapor_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_rapor_studio_koyu_1920.png) |  |
| [sekme_rapor_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_rapor_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 1080 px) |
| [sekme_rapor_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_rapor_studio_koyu_900.png) |  |
| [sekme_sahi_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_sahi_studio_koyu_1280.png) |  |
| [sekme_sahi_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_sahi_studio_koyu_1366.png) |  |
| [sekme_sahi_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_sahi_studio_koyu_1920.png) |  |
| [sekme_sahi_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_sahi_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 1896 px) |
| [sekme_sahi_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_sahi_studio_koyu_900.png) |  |
| [sekme_video_studio_koyu_1280.png](../ekran_goruntuleri/tasarim/sekme_video_studio_koyu_1280.png) |  |
| [sekme_video_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sekme_video_studio_koyu_1366.png) |  |
| [sekme_video_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sekme_video_studio_koyu_1920.png) |  |
| [sekme_video_studio_koyu_1920_tamsayfa.png](../ekran_goruntuleri/tasarim/sekme_video_studio_koyu_1920_tamsayfa.png) | Tüm içerik (yükseklik 4312 px) |
| [sekme_video_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sekme_video_studio_koyu_900.png) |  |

**Ayrı sayfalar** (15)

| Dosya | Not |
|---|---|
| [sayfa_al_lab_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sayfa_al_lab_studio_koyu_1366.png) |  |
| [sayfa_al_lab_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_al_lab_studio_koyu_1920.png) |  |
| [sayfa_al_lab_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sayfa_al_lab_studio_koyu_900.png) |  |
| [sayfa_al_lab_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/sayfa_al_lab_uzay_acik_1920.png) |  |
| [sayfa_atlas_ders_ppal_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_atlas_ders_ppal_studio_koyu_1920.png) |  |
| [sayfa_atlas_makale_01_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_atlas_makale_01_studio_koyu_1920.png) |  |
| [sayfa_atlas_makaleler_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_atlas_makaleler_studio_koyu_1920.png) |  |
| [sayfa_atlas_ozgun_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_atlas_ozgun_studio_koyu_1920.png) |  |
| [sayfa_kilavuz_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sayfa_kilavuz_studio_koyu_1366.png) |  |
| [sayfa_kilavuz_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_kilavuz_studio_koyu_1920.png) |  |
| [sayfa_kilavuz_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sayfa_kilavuz_studio_koyu_900.png) |  |
| [sayfa_kilavuz_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/sayfa_kilavuz_uzay_acik_1920.png) |  |
| [sayfa_video_araclari_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/sayfa_video_araclari_studio_koyu_1366.png) |  |
| [sayfa_video_araclari_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/sayfa_video_araclari_studio_koyu_1920.png) |  |
| [sayfa_video_araclari_studio_koyu_900.png](../ekran_goruntuleri/tasarim/sayfa_video_araclari_studio_koyu_900.png) |  |

**Dialoglar** (6)

| Dosya | Not |
|---|---|
| [dialog_egitim_ayarlari_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/dialog_egitim_ayarlari_studio_koyu_1366.png) |  |
| [dialog_egitim_ayarlari_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/dialog_egitim_ayarlari_studio_koyu_1920.png) |  |
| [dialog_kilavuz_yardim_model_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/dialog_kilavuz_yardim_model_studio_koyu_1920.png) | Sayfa başındaki kılavuz (yardım) düğmesinin açtığı pencere |
| [dialog_sinif_yonetimi_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/dialog_sinif_yonetimi_studio_koyu_1920.png) |  |
| [dialog_sinif_yonetimi_studio_koyu_900.png](../ekran_goruntuleri/tasarim/dialog_sinif_yonetimi_studio_koyu_900.png) |  |
| [dialog_test_seti_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/dialog_test_seti_studio_koyu_1920.png) |  |

**Tema seçici** (5)

| Dosya | Not |
|---|---|
| [tema_secici_klasik_koyu_1920.png](../ekran_goruntuleri/tasarim/tema_secici_klasik_koyu_1920.png) |  |
| [tema_secici_kontrol_koyu_1920.png](../ekran_goruntuleri/tasarim/tema_secici_kontrol_koyu_1920.png) |  |
| [tema_secici_studio_koyu_1366.png](../ekran_goruntuleri/tasarim/tema_secici_studio_koyu_1366.png) |  |
| [tema_secici_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/tema_secici_studio_koyu_1920.png) |  |
| [tema_secici_uzay_acik_1920.png](../ekran_goruntuleri/tasarim/tema_secici_uzay_acik_1920.png) |  |

**Kısayol yardımı** (1)

| Dosya | Not |
|---|---|
| [kisayol_yardimi_kilavuz_sekmesi_studio_koyu_1920.png](../ekran_goruntuleri/tasarim/kisayol_yardimi_kilavuz_sekmesi_studio_koyu_1920.png) | Kısayol listesi (Kılavuz sekmesi) |

## 2. ÖLÇÜMLER (doğrulanan)

CSV tabloları: `tasarim_olcumleri/` (ayraç `;`, UTF-8 BOM, Excel'de doğrudan açılır).

| Dosya | İçerik |
|---|---|
| `ekran_ozet.csv` | 105 ekran × 26 sütun: metin sayısı, kontrast eşik altı, 12 px altı metin, tıklanabilir öğe, 24 px altı hedef, tuval ve görüntü yüzdesi, taşma, renk/yazı çeşitliliği, efekt sayıları |
| `kontrast_dusuk.csv`, `kontrast_dusuk_benzersiz.csv` | Eşik altı metinler: öğe, renkler, oran, tema |
| `yazi_boyutu.csv` | Ekran başına yazı boyu dağılımı |
| `kucuk_hedefler.csv`, `kucuk_hedefler_benzersiz.csv` | 24×24 px altı tıklanabilir öğeler |
| `tasma_binme.csv` | Yatay kaydırmalı kaplar, kırpılan metinler, görünüm dışına taşan öğeler, üst üste binen tıklanabilirler |
| `renk_yazitipi.csv` | Ekran başına kullanılan metin renkleri, yazı aileleri, boylar, ağırlıklar |
| `tuval_alani.csv` | Mevcut ekranlar ve taslaklar: tuval/görüntü alanı, ölçek, ekrandaki ortanca kutu boyu |
| `kutu_rengi_ayirt_edilebilirlik.csv` | 470 kutuda kutu rengi ile çevre görüntünün parlaklık kontrastı |
| `palet_oranlari.csv` | Mevcut 4 tema + önerilen 2 palet için kontrast oranları |

### 2.1 Yöntem ve sınırlar

- **Kontrast:** her görünür metin düğümü için hesaplanmış `color`; zemin, üst öğeler boyunca `background-color` katmanlarının alfa ile birleştirilmesiyle bulundu; üst öğelerin `opacity` çarpımı metin rengine uygulandı. Zemin zincirinde gradyan, `backdrop-filter` ya da opak olmayan zemin varsa (Spatial temada sık) zemin ekran görüntüsünden piksel örneklemesiyle (öğe kutusundaki en sık renk) doğrulandı. Eşik: normal yazı 4,5:1; büyük yazı (≥24 px ya da ≥18,66 px kalın) 3:1. Devre dışı (disabled) denetimler sayılmadı.
- **Görünürlük:** öğe, kutusunun ortasındaki `elementFromPoint` sonucu kendisi/çocuğu/atasıysa görünür sayıldı; açık modal pencerenin arkasındaki öğeler bu yüzden ölçüm dışıdır.
- **Tuval:** `#stage` kutusu ve görüntünün ekrandaki boyutu (`S.img` doğal boyutu × `S.view.s`).
- **Tuvale çizilen yazı ve kutular DOM öğesi değildir;** bunlar koddaki sabitlerden (`frontend/index.html:1125, 1129, 1696-1717`) ve görüntü pikselinden ayrıca hesaplandı (2.7, 2.8).
- **Ölçülmeyenler:** klavye gezinme sırası, ekran okuyucu, gerçek kullanıcıyla süre/tık ölçümü, GPU/CPU yükü, fare üzerine gelince çıkan ipuçları, eğitim sürerken görünen canlı göstergeler (eğitim başlatılmadı).

### 2.2 Tuval ve görüntü alanı (etiketleme alanı ne kadar yer buluyor)

Üst çubuk 60 px + sekme çubuğu 50 px = **110 px** (1080'in %10,2'si, 768'in %14,3'ü, 700'ün %15,7'si). Sol panel 230 px, sağ panel 300 px, sabit.
`fit()` görüntüyü tuvalin %97'sine sığdırıyor (`index.html:1641`).

| Ekran | Çözünürlük | Tuval (stage) | Tuval % | Görüntü | Görüntü % | Ortanca kutu (ekranda) |
|---|---|---|---|---|---|---|
| studio | 2560×1440 | 2030×1330 | 73,2 | 1969×1108 | 59,2 | 32,8×36,4 px |
| studio | 1920×1080 | 1390×970 | 65,0 | 1348×758 | **49,3** | 22,5×24,9 px |
| studio | 1366×768 | 836×658 | 52,4 | 811×456 | **35,3** | 13,5×15,0 px |
| studio | 1280×720 | 750×610 | 49,6 | 728×409 | 32,3 | 12,1×13,5 px |
| studio | 900×700 | 370×590 | 34,7 | 359×202 | **11,5** | 6,0×6,6 px |
| uzay (açık) | 1920×1080 | 1370×950 | 62,8 | 1327×746 | 47,7 | 22,1×24,5 px |
| kontrol | 1920×1080 | 1378×958 | 63,7 | 1335×751 | 48,3 | 22,2×24,7 px |
| studio, menü solda | 1920×1080 | 1326×1020 | 65,2 | 1286×723 | 44,8 | 21,4×23,8 px |
| studio, menü solda | 1366×768 | 772×708 | 52,1 | 749×421 | 30,1 | 12,5×13,8 px |
| studio, iki panel kapalı (Q, Shift+Q) | 1920×1080 | 1920×970 | 89,8 | 1673×941 | 75,9 | 27,9×30,9 px |
| studio, iki panel kapalı | 1366×768 | 1366×658 | 85,7 | 1135×638 | 69,0 | 18,9×21,0 px |

Okuma: "Menü solda" seçeneği 16:9 görüntüde görüntü alanını küçültüyor (1920'de %49,3 → %44,8), çünkü kazanılan 50 px yükseklik, kaybedilen 64 px genişliği karşılamıyor. Klasik ve studio temalarının ölçüleri aynı.

### 2.3 Renk kontrastı (DOM metinleri)

105 ekran, 6044 görünür metin öğesi (devre dışı 12 öğe hariç).

| Öğe | Ekran | Tema | Metin / zemin | Oran | Durum |
|---|---|---|---|---|---|
| `button#sTemiz` "Temizlenmiş öneriler" (13 px, 600) | `sayfa_kilavuz_uzay_acik_1920` | uzay/açık | #1C232A / #0A5BD3 | **2,61** | <3 (gerçek sorun: koyu yazı koyu mavi zeminde) |
| `span.adim-no` "1" (64 px) | `sekme_video_studio_koyu_1920`, `_1366` | studio | #191A21 / #191A21 | 1,00 | Yanlış pozitif sayılmalı: yalnız dış çizgisi görünen süs rakamı (dolgu rengi = zemin), bilgi taşımıyor |

Eşik üstünde kalan ama en düşük değerler (bilgi): sınıf düğmesindeki kısayol rakamı `button.cls > span.key` 5,42–5,65; liste satırındaki kutu sayısı `div.item > span.n` 5,65; bağlantılar 5,57–5,95; rozet harfleri 5,02–5,71. Devre dışı düğmeler (sayılmadı): `button#iptal` 3,88, sınıf yönetiminde "Sil" 4,04, atlas "← Önceki" 2,61.

Tema belirteçlerinin oranları (`palet_oranlari.csv`): metin/zemin 14,95–15,89; soluk metin/panel 6,72–7,38; vurgu/panel 5,93–11,39; düğme yazısı/vurgu 6,09–11,89.

**Sonuç (ölçüm):** dört temada da DOM metinlerinde kontrast yetersizliği yok denecek kadar az (1 öğe).

### 2.4 Yazı boyutu

- 12 px altındaki metin, bütün ekranlarda yalnız şu öğelerde: liste rozetleri `.rozet.t` / `.rozet.p` **10,5 px** (toplam 473 kez), kuyruk yöntemi düğmeleri `#kuyrukYontemleri .btn` **11 px** (124), kısayol tuşu `kbd` 11–11,5 px (123), ayar yardım işareti `.soru` 10,5 px (17).
- Etiketleme 1920: 127 metin öğesinin 25'i 12 px altı; boy dağılımı 10,5 (20) · 11 (5) · 12 (6) · 12,5 (6) · 13 (54) · 13,5 (6) · 14 (4) · 14,5 (3) · 15 (16) · 16 (6) · 19 (1). Ortanca 13 px.
- Tam sayfa sekmelerde 12 px altı metin yok (Kılavuz sekmesindeki `kbd` hariç, 18 öğe).
- Farklı yazı boyu sayısı: Etiketleme 11; Model sekmesi 15 (12 … 72 px, yarım piksellik 13,5 / 14,5 / 15,5 dâhil); Eğitim 13.
- Sayfa başlığı (`h1`) tam sayfa sekmelerde **72 px**; büyük sayılar 44 px.

### 2.5 Tıklanabilir hedef boyutu (24×24 px altı)

11 benzersiz öğe türü (`kucuk_hedefler_benzersiz.csv`):

| Öğe | Boyut | Nerede |
|---|---|---|
| `.box .del` (kutuyu sil, "×") | 17×21,8 px | Etiketleme, sağ panel kutu listesi (her satırda) |
| `label > .soru` (ayar yardımı "?") | 16×16 px | Eğitim ayarları penceresi (17 adet) |
| `#sinifYonet` ("Yönet") | 49,9×23,4 px | Etiketleme, Sınıf başlığı |
| `#simgeler > summary` ("Kısayollar") | 209×20,4 px | Etiketleme, sol alt |
| `details > summary` (çeşitli) | yükseklik 23,2 px | Eğitim, SAHI |
| Onay kutuları `#a_oto_egitim`, `#hassas`, `#uzerine` | 16–18 px | Eğitim ayarları, Video Araçları |
| `input#esik` (kaydırıcı) | 150×16 px | `/kilavuz` |
| `a.kucuk` ("Kavramlar") | 59,5×20,8 px | `/kilavuz` |

Görünür ekranda 24 px altı hedef sayısı: etiketleme 1920'de 5, 2560'ta 13 (daha çok kutu satırı göründüğü için), seçili kutu varken 10–12.
Tuvaldeki kutu tutamakları DOM öğesi değildir: çizim 9×9 px (`hs = 4.5`), yakalama yarıçapı 7 px, yani hedef çapı 14 px (`index.html:1129, 1713`).

### 2.6 Kalabalık: ekran başına görünür tıklanabilir öğe

| Ekran | 1920 | 1366 | 1280 | 900 |
|---|---|---|---|---|
| Etiketleme (studio) | 62 | 43 | 40 | 38 |
| Video | 26 | 21 | 20 | 12 |
| Kare Çıkarma | 15 | 15 | 14 | 13 |
| Model | 21 | 19 | 19 | 13 |
| SAHI | 15 | 15 | 14 | 13 |
| Eğitim | 25 | 22 | 22 | 13 |
| Raporlar | 18 | 18 | 18 | 16 |
| Kılavuz | 13 | 13 | 13 | 12 |
| Ayarlar | 21 | 18 | 17 | 15 |

Etiketleme 1920'deki 62 öğenin dağılımı: üst çubuk 6, sekmeler 11, sol panel 33 (4 görünür kuyruk düğmesi + 3 liste sekmesi + 25 kare satırı + Kısayollar), sağ panel 12. 2560'ta 93. Sekme sayfalarında yalnız görünür ilk ekran sayıldı; Model sekmesinin tamamı 3403 px, Kare Çıkarma 4787 px yüksekliğinde (`_tamsayfa` görüntüleri).

### 2.7 Küçük nesnelerde tutamak ve etiket (hesap)

Sabitler: tuval etiketi 18 px yüksek, yazı 12 px/600 (`index.html:1696, 1707`); tutamak 9×9 px, 8 adet; seçili çizgi 2,5 px, seçili olmayan 1,6 px.

| Çözünürlük | Ortanca kutu (ekranda) | Kutu alanı | 8 tutamağın kutu içine düşen alanı (4 köşe ×¼ + 4 kenar ×½ = 3 × 81 = 243 px²) | Komşu tutamak merkezleri arası |
|---|---|---|---|---|
| 2560 | 32,8×36,4 | 1194 px² | %20 | 16,4 px |
| 1920 | 22,5×24,9 | 560 px² | %43 | 11,3 px |
| 1366 | 13,5×15,0 | 203 px² | %100'ü aşar (tutamaklar birbirine değer) | 6,8 px (< 9 px: tutamaklar üst üste) |
| 1280 | 12,1×13,5 | 163 px² | %100'ü aşar | 6,1 px |
| 900 | 6,0×6,6 | 40 px² | %100'ü aşar | 3,0 px |

"insan" etiketi yaklaşık 46×18 px çiziliyor: 1920'de ortanca kutudan 2 kat geniş, 1366'da 3,4 kat geniş. Etiket yazısı kontrastı (#14181C, sınıf rengi üstünde): 10 sınıf renginde 4,97–10,57 (hepsi ≥4,5).

### 2.8 Kutu renginin görüntü üzerinde ayırt edilebilirliği

Yöntem: 120 karenin 470 kutusunda, kutu çizgisinin iç ve dış 2–3 piksellik çevresindeki ortalama görüntü rengi ile kutu rengi arasında WCAG parlaklık kontrastı (görüntüler 960 px genişliğe indirilerek). **Sınır:** yalnız parlaklık farkını ölçer; renk tonu farkını (ör. yeşil çim üstünde turuncu) ölçmez. Grafik öğeler için WCAG 1.4.11 eşiği 3:1'dir.

| Renk | Kutu | Ortanca oran | <1,5 | <2 | <3 |
|---|---|---|---|---|---|
| #E9AE3A (mevcut, insan) | 390 | 1,72 | 127 | 273 | 363 |
| #4FA3E0 (mevcut, tasit) | 80 | 1,18 | 74 | 79 | 80 |
| #FFFFFF (karşılaştırma) | 470 | 3,26 | – | 65 | 174 |
| #FFE500 (karşılaştırma) | 470 | 2,56 | – | 106 | 328 |

Tek renkli hiçbir çizgi bu görüntülerde 3:1'i güvenle tutmuyor. İç içe iki çizgi (biri siyaha yakın, biri beyaza yakın/sınıf rengi) kullanılırsa ikisinden biri her zemin için en az √21 ≈ 4,58:1 verir (hesap, ölçüm değil).

### 2.9 Taşma, kırpma, üst üste binme

- **Sayfa düzeyinde yatay taşma:** 105 ekranın hiçbirinde yok (900×700 dâhil).
- **Üst üste binen tıklanabilir öğe çifti:** 0.
- **Yatay kaydırmalı kaplar:** `#kuyrukYontemleri` her etiketleme ekranında (7 düğmeden yaklaşık 3,3'ü görünür; `etiketleme_studio_koyu_1920.png` sol üst); `#anaSekmeler` 900 px'te ("AL Laboratuvarı" kırpılıyor; `etiketleme_studio_koyu_900.png`); `/kilavuz`, `/al-lab`, `/video-araclari` sayfalarının menüsü 900 px'te.
- **Kırpılan metinler:** kare listesindeki dosya adları (`div.item > span`, 650 kez: "Ornek-Veri-1-RGB_009…" biçiminde, kare numarası görünmüyor); `#modelOzet` "Aktif model: Hazır mod…" ölçülen 90 ekranda; `#progress` "120 fotoğraf · %100 o…" 36 ekranda; `#fname` 900 px'te.
- **Görünür alan dışında kalan içerik (etiketleme sağ paneli):** içerik yüksekliği 1316 px (studio), 1432 px (uzay), 1411 px (kontrol). 1920×1080'de görünen 970 px: sınıf düğmeleri y=841'de (uzay'da y=927), kutu listesinden 3 satır görünüyor. **1366×768, 1280×720 ve 900×700'de sınıf düğmeleri ve kutu listesi görünür alanda değil** (görünen 658 / 610 / 590 px); önlerinde model uyarısı, model özeti ve veri klasörü var.

### 2.10 Tutarlılık: renk, yazı tipi, efekt

| Ekran | Metin rengi | Zemin rengi | Kenar rengi | Yazı ailesi | Yazı boyu | Ağırlık | backdrop-filter | Gölge | Sonsuz animasyon |
|---|---|---|---|---|---|---|---|---|---|
| Etiketleme, studio 1920 | 5 | 13 | 5 | 3 (Space Grotesk, IBM Plex Sans, monospace) | 11 | 5 | 0 | 2 | 0 |
| Etiketleme, klasik 1920 | 5 | 13 | 5 | 2 | 11 | 5 | 0 | 0 | 0 |
| Etiketleme, uzay 1920 | 5 | 16 | 6 | 3 | 11 | 5 | **8** | 7 | 0 |
| Etiketleme, kontrol 1920 | 5 | 13 | 6 | 4 | 11 | 5 | 0 | 7 | 0 |
| Model, studio 1920 | 3 | 8 | 1 | 3 | 15 | 5 | 0 | 0 | 0 |
| Model, uzay 1920 | 3 | 12 | 2 | 3 | 15 | 6 | 4 | 8 | 0 |
| Tema seçici, uzay 1920 | 3 | 26 | 4 | 3 | 7 | 4 | 5 | 27 | 0 |

Boşta (eğitim/işlem yokken) hiçbir ekranda sürekli dönen animasyon ölçülmedi. Kodda sürekli animasyon yalnız iş sürerken var: Mission Control'de nabız (`temalar.css:377, 407`), düğme içi dönen simge (`tasarim.css:383`), iskelet parıltısı (`index.html:330`). Tam sayfa sekmelerde bölümler 0,7 sn'lik kayarak belirme ile açılıyor ve büyük sayılar 0,9 sn sayarak doluyor (`tasarim.css:347`, `tasarim.js` `say()`); `prefers-reduced-motion` ile kapanıyor.

### 2.11 Parlaklık uçları (göz yorgunluğu için)

| Tema | Zemin göreli parlaklığı | Metin göreli parlaklığı | Tuval çevresi | Metin/zemin |
|---|---|---|---|---|
| studio | %0,66 (#121318) | %84,9 (#ECEDF3) | %0,37 (#0B0C10) | 15,88 |
| klasik | %0,48 (#0E0F11) | %79,3 | %0,27 (#08090A) | 15,40 |
| kontrol | %0,53 (#07111D) | %77,8 | %0,29 (#040A12) | 14,95 |
| uzay (açık) | %88,5 (#EEF2F8) | %0,9 | %1,52 (#1A2130) | 15,89 |

Saf siyah (#000) ya da saf beyaz (#FFF) zemin/metin belirteci yok; tuvaldeki tutamak dolgusu #FFF. Vurgu renkleri: studio #9B8AFB, kontrol #2EE6D6 (yüksek doygunluk), klasik #8FB0DB (düşük doygunluk).

## 3. UZMAN DEĞERLENDİRMESİ (görüş)

Aşağıdakiler tasarımcı yargısıdır; her madde bir görüntüye ve mümkünse 2. bölümdeki ölçüme bağlıdır.

### 3.1 Güçlü yanlar

1. **Renk sistemi sağlam.** Belirteç tabanlı dört tema, tutarlı kontrast (2.3). Classic Dark gerçekten efektsiz ve sakin (`etiketleme_klasik_koyu_1920.png`).
2. **Birincil eylem belli.** "✓ Onayla · sonraki [D]" ekrandaki tek dolu vurgu renkli düğme ve kısayolu üstünde yazıyor (`etiketleme_studio_koyu_1920.png`, sağ üst).
3. **Durum her zaman görünür:** dosya adı, çözünürlük, ilerleme, "Kaydedildi" (üst çubuk).
4. **Kategori sekmeleri (MODEL ÖNERDİ / ETİKETSİZ / ONAYLANDI)** sayılarıyla birlikte iş akışını anlatıyor (sol üst).
5. **Paneller klavyeyle kapanabiliyor** (Q, Shift+Q): görüntü alanı %49,3 → %75,9 (`etiketleme_studio_koyu_1920_paneller_kapali.png`). Özellik var ama keşfedilemiyor (bkz. 3.3).
6. **Tam sayfa sekmelerde bölüm rayı** ("Bu sayfada") uzun sayfada yön buldurur (`sekme_egitim_studio_koyu_1920.png`, sol).
7. Hiçbir çözünürlükte sayfa yatay taşmıyor, tıklanabilir öğeler üst üste binmiyor (2.9).

### 3.2 Etiketleme alanının kullanılabilirliği

1. **Tuval ekranın yarısından azını kullanıyor.** `etiketleme_studio_koyu_1920.png`: görüntünün üstünde ve altında 100'er px boş koyu bant, iki yanda 230 + 300 px panel. 16:9 görüntü için dar olan boyut yükseklik değil genişlik; iki sabit panel doğrudan görüntüyü küçültüyor. 1366×768 dizüstünde (MYO laboratuvarlarında yaygın sınıf) görüntü 811×456 px (`etiketleme_studio_koyu_1366.png`).
2. **Sağ panel etiketleme sırasında gerekmeyen bilgiyle başlıyor.** `etiketleme_studio_koyu_1366.png`, sağ sütun: "Bu model senin sınıflarını tanımıyor" uyarısı (210 px), "Model özeti" (190 px), "Veri klasörü" (yol üç satır). Etiketçinin her karede kullandığı "Sınıf" ve "Bu görüntüdeki kutular" bunların altında, 1366×768'de ekran dışı (2.9). Fareyle sınıf değiştirmek için önce paneli kaydırmak gerekiyor.
3. **Sınıf etiketleri küçük nesneleri örtüyor.** `etiketleme_studio_koyu_1920.png`, görüntünün ortası (x≈905–960, y≈405–445): iki kişinin etiketleri üst üste, alttaki "ins…" diye kesilmiş; `etiketleme_studio_koyu_900.png`: etiketler nesnelerden büyük, altındaki kişi görünmüyor. Tek sınıflı karede 11 kez "insan" yazmak bilgi vermiyor.
4. **Seçili kutunun tutamakları nesneyi kapatıyor.** `etiketleme_studio_koyu_1920_secili_kutu_sigdirilmis.png`, sol üst (x≈695–730, y≈230–265): 8 beyaz kare tutamak kutunun çevresini tamamen dolduruyor, içindeki kişi seçilemez hâle geliyor (2.7: %43; 1366'da tutamaklar birbirine değiyor). Yakınlaştırınca sorun kayboluyor (`..._yakin_secili_kutu.png`), ama her kutu için yakınlaştırmak yavaş.
5. **Kutu çizgisi zeminle karışıyor.** Sarı-turuncu çizgi sarımsı çim ve kırmızı koşu yolu üstünde zayıf (2.8: ortanca 1,72). Mavi "tasit" çizgisi gri asfalt/beton üstünde daha da zayıf (1,18). Çizgi 1,6 px.
6. **Araçlar dağınık.** Mod düğmeleri (Düzenle / Sadece çiz) üst çubukta, sınıflar sağ panelde, geri al/yinele/sığdır/yakınlaştırma için görünür düğme yok (yalnız kısayol). Etiketleme araçlarının ortak bir yeri yok; yeni kullanıcı "nasıl yakınlaştırırım, nasıl geri alırım" sorusunun yanıtını ekranda bulamıyor.
7. **Kısayollar görünmüyor.** Ekranda yalnız "D" yazıyor. Sol alttaki "Kısayollar" açılır bölümü kısayolları değil rozetlerin (M, T, D, –, Z) anlamını gösteriyor (`etiketleme_studio_koyu_1920_kisayollar_acik.png`): başlık yanıltıcı. Gerçek kısayol listesi Kılavuz sekmesinde (`kisayol_yardimi_kilavuz_sekmesi_studio_koyu_1920.png`); etiketleme ekranından çıkmayı gerektiriyor. Ayrıca listede "Q / E — önceki / sonraki sınıf" yazıyor ama Q paneli kapatıyor (frontend denetimi B06); Tab, Esc, X, ok tuşları listede yok.
8. **Sınıf seçimi:** sınıf düğmelerinde kısayol rakamı var (iyi) ama soluk ve sağda (5,65:1, 12 px); renk karesi 12 px. İki sınıfta sorun değil; 8–10 sınıfta listeyi taramak gerekir.
9. **Kutu listesindeki boyut yanıltıcı.** "insan 10×12" (`etiketleme_studio_koyu_1920.png`, sağ alt) 640 px'lik önizleme pikseli; başlıkta "3840×2160" yazıyor. Gerçek boyut 62×73 px (denetim B12 ile aynı kök). Küçük nesne çalışan biri için asıl bilgi özgün piksel boyutudur.
10. **Kare listesinde dosya adları ayırt edilemiyor.** `etiketleme_studio_koyu_1920.png`, sol sütun: "Ornek-Veri-1-RGB_009…" on kez alt alta; ayırt edici kare numarası kırpılan kısımda (2.9). Spatial temada yazı tipi daha dar olduğu için sığıyor (`etiketleme_uzay_acik_1920.png`).
11. **Açılışta boş liste.** `etiketleme_studio_koyu_1920_acilis_dialog_kapali.png`: 120 kare varken varsayılan seçili liste "ETİKETSİZ 0", altında "Bu listede kare yok" ve uzun bir "TOHUM kareleri" açıklaması. İlk izlenim "veri yok".
12. **Düzenle modunda da kılavuz çizgileri (artı imleç çizgileri) çiziliyor** (`etiketleme_studio_koyu_1920_secili_kutu_sigdirilmis.png`, yatay çizgi y≈397, dikey x≈910). Çizim modunda yararlı; düzenlerken görüntünün üstünden sürekli geçen iki çizgi dikkat dağıtır.

### 3.3 Düğmeler, birincil eylem, bilgi mimarisi

1. **İki satır üst gezinme (110 px)** her ekranda. Etiketleme sırasında sekme çubuğu nadiren kullanılır ama sürekli 50 px yer tutar.
2. **"Aktif model" bilgisi iki kez:** üst çubukta kırpılmış "Aktif model: Hazır mod…" ve sekme çubuğunun hemen altında çizgiye binen ikinci bir etiket "Aktif model: Hazır model: yolo11n.pt" (`sekme_model_studio_koyu_1920.png`, x≈476–700, y≈111–137; `etiketleme_studio_koyu_1920.png` sağ panel üstü). İkincisi çubuğun kenarına yapışık ve yarım kesilmiş gibi duruyor.
3. **Aynı uyarı her sekmede:** "Bu model senin sınıflarını tanımıyor" kutusu Video, Model, SAHI, Eğitim sekmelerinin en üstünde 165 px yer tutuyor (`sekme_video_studio_koyu_1366.png`, `sekme_sahi_studio_koyu_900.png`). Bir kez okunduktan sonra gürültü; kapatma düğmesi yok.
4. **Tam sayfa sekmelerde ilk ekran boş kalıyor.** `sekme_model_studio_koyu_1920.png`: uyarı + 72 px "Model" başlığı + alt yazı + üç kutucuklu şerit; asıl içerik (Etiket istatistikleri) y≈680'de başlıyor. 1366×768'de (`sekme_video_studio_koyu_1366.png`) ilk ekranda hiç işlem denetimi yok. 900×700'de SAHI sayfasında başlık iki kez yazılı ("SAHI · Küçük Nesne Analizi" ve hemen altında "SAHI Küçük Nesne Analizi").
5. **Model sekmesi 3403 px** (`sekme_model_studio_koyu_1920_tamsayfa.png`): veri klasörü yolu iki ayrı kutuda yineleniyor; "Sıradaki adım" sayfanın ortasında küçük bir kutu, "Kısaca" en altta. Kullanıcının asıl sorusu ("şimdi ne yapmalıyım?") sayfanın sonunda yanıtlanıyor. Sayfadaki tek dolu vurgu düğmesi "Modeli kütüphaneye ekle" — çoğu kullanıcı için birincil eylem bu değil.
6. **Sekme sayısı 10** ve ikisi Kılavuz/AL Laboratuvarı gibi öğrenme içerikli. "AL Laboratuvarı" altı çizili bağlantı olarak diğer sekmelerden farklı görünüyor (ayrı sayfaya gittiği için doğru bir ipucu, ama görsel olarak hata gibi duruyor). Kullanıcı yeni sayfa eklemekten çekinilmemesini istedi (tercihler A5); sayı azaltılması önerilmiyor, gruplama öneriliyor (5. bölüm Y6).
7. **Kuyruk yöntemi düğmeleri** (Akıllı seç, Çelişenler, Az sınıf, Tipik, Kapsama, PPAL, Rastgele) 230 px'lik sütunda yatay kaydırmalı; dördüncüsü "T" diye kesik (`etiketleme_studio_koyu_1920.png`, sol üst, x≈16–220, y≈126–152). Yedi seçeneğin dördü görünmüyor, 11 px yazıyla.
8. **Açılış penceresi** `#dlgDuzen` (`..._acilis_dialog_acik.png`): modal, arka planı kilitliyor; birincil (dolu) düğme dosyaları taşıyan "Yeni düzene taşı". Geri dönüşü zor işlem birincil, güvenli seçenek ikincil. (Kök neden: frontend denetimi B09.)
9. **Boş durum** (`..._bos_durum_taklit.png`): yalnız bir cümle, eylem düğmesi yok; metin "etiketleme sayfasında seçin" diyor ama kullanıcı zaten o sayfada. "✓ Onayla · sonraki" ve mod düğmeleri etkin görünmeye devam ediyor.

### 3.4 Karanlık tema kalitesi ve uzun oturum

1. **Zemin çok koyu, metin çok açık.** Üç koyu temada zemin parlaklığı %0,5–0,7, metin %78–85 (2.11); oran 15–16:1. AA için 4,5 yeter; 15:1 uzun oturumda yazıların "parlaması" (halo) hissini artırır, özellikle astigmatı olanlarda. Öneri paletinde 11–12:1.
2. **Tuval çevresi neredeyse siyah** (#0B0C10). Gündüz çekilmiş parlak drone görüntüsünün çevresinde siyah bant, göz bebeğinin sürekli iki uç arasında uyum yapmasına yol açar. Görüntü işleme araçlarında nötr koyu gri çevre tercih edilir.
3. **Vurgu doygunluğu:** studio moru (#9B8AFB) kabul edilebilir; Mission Control turkuazı (#2EE6D6) ve kehribarı (#FFB020) koyu lacivert üstünde çok canlı — kısa gösteri için etkileyici, 2 saatlik etiketleme için yorucu (`etiketleme_kontrol_koyu_1920.png`).
4. **Spatial (açık) tema:** panel arkasında renkli gradyan ve 8 öğede `backdrop-filter: blur(24–28px)` (2.10; `etiketleme_uzay_acik_1920.png`, sol sütunun pembe-mavi geçişi ve sağ sütunun yeşil-mor geçişi). Sol liste satırları bu gradyanın üstünde; seçili satır doygun mavi dolgu. Görsel olarak hoş, ama (a) renkli zemin görüntüdeki renk algısını etkiler, (b) bulanıklık 4K tuvalin yanında düşük donanımda kaydırmayı ağırlaştırabilir (ölçülmedi). Tuval çevresi burada koyu lacivert kalmış, bu doğru bir karar.
5. **Hareket:** boşta sürekli hareket yok (2.10) — iyi. Tam sayfa sekmelerde her bölümün 0,7 sn kayarak gelmesi ve sayıların 0,9 sn sayması ilk seferde hoş, günde 30 kez sekme değiştiren için bekleme. Kullanıcı "her düğme geri bildirim versin" istiyor (A3); bu hareket geri bildirim değil süsleme, kısaltılabilir (0,15–0,2 sn).
6. **Başlık yazı tipi Space Grotesk**, rakamlarda alışılmadık biçimler üretiyor ("120", "470", `sekme_model_studio_koyu_1920.png` y≈765). Veri ağırlıklı bir araçta sayıların anında okunması önemli; gövde yazı tipi (IBM Plex Sans) rakamlarda daha okunaklı.

### 3.5 Tipografi, boşluk, yoğunluk

1. Etiketleme ekranında 11 farklı yazı boyu (10,5 … 19 px), yarım piksellik ara değerlerle (12,5 / 13,5 / 14,5). 4–5 basamaklı bir ölçek (12, 13, 15, 18) yeter.
2. Tam sayfa sekmelerde boşluk cömert (bölümler arası 40–50 px, kart içi 45 px), etiketleme panellerinde sıkışık (kutu satırı 30 px, sil düğmesi 17 px). İki uç arasında orta yoğunluk yok.
3. Sağ paneldeki "Veri klasörü" yolu eş aralıklı yazıyla üç satıra bölünüyor (`etiketleme_studio_koyu_1920.png`, x≈1637–1900, y≈665–745): düşük değerli bilgi, yüksek görsel ağırlık.

### 3.6 Farklı çözünürlüklerde davranış

- **2560×1440:** düzen ölçeklenmiyor, paneller aynı genişlikte; tuval %73. Sorun yok, alan iyi kullanılıyor.
- **1366×768 / 1280×720:** çalışır ama görüntü ekranın üçte biri; sınıf ve kutu listesi görünmez (3.2-2).
- **900×700:** `etiketleme_studio_koyu_900.png` — tuval 370 px, görüntü 359×202 px (%11,5), kutular 6 px. Etiketleme fiilen yapılamaz. Paneller daralmıyor/kapanmıyor. Sekme çubuğu kaydırmalı ve son sekme kesik. Üst çubukta dosya adı "test1…", ilerleme "120 f…".
- Dialoglar 900 px'te sığıyor (`dialog_sinif_yonetimi_studio_koyu_900.png`).

## 4. KARŞILAŞTIRMA: CVAT, Label Studio, Roboflow

> **Uyarı:** Bu bölüm yalnız hafızadaki genel bilgiye dayanır; **doğrulanmadı**. İnternete çıkılmadı, o ürünlerin ekranları açılmadı, görselleri indirilmedi. Sürümler arasında düzen değişmiş olabilir. Amaç kalıp karşılaştırmasıdır, kopyalama değil (kullanıcı tercihi B9, C11).

| Kalıp | CVAT (hatırlanan) | Label Studio (hatırlanan) | Roboflow Annotate (hatırlanan) | Bu uygulama (ölçülen/görülen) |
|---|---|---|---|---|
| Sol dikey araç şeridi (imleç, kutu, çokgen, yakınlaştır…) | Var, simgeli dar şerit | Görüntü üstünde/yanında küçük araç çubuğu | Var, sağda/solda dar şerit | **Yok.** Mod üst çubukta iki yazılı düğme; diğer araçlar yalnız kısayol |
| Sağda nesne (kutu) listesi | Var: nesneler, gizle/kilitle, sınıf değiştir | Var: bölgeler listesi | Var: katmanlar/annotations | Var, ama sağ panelin en altında; boyut önizleme pikselinde; gizle/kilitle yok |
| Tuvalin ekranı doldurması | Tuval ana alan; üstte tek satır denetim | Ortada görüntü, altta/yanda sınıflar | Tuval neredeyse tam ekran | 1920'de görüntü %49,3; iki satır üst gezinme + iki sabit panel |
| Kısayol odaklı sınıf seçimi | Sınıfa kısayol atanabilir | Sınıf etiketlerinin yanında kısayol harfi/rakamı görünür | Kutudan sonra sınıf seçimi açılır, yazarak arama | 1–9 var ve rakam düğmede yazıyor (iyi); 1366'da düğmeler görünmüyor |
| Kare gezinmesi | Üstte kare kaydırıcısı ve oynatıcı düğmeleri | Görev listesi ayrı; görev içinde ileri/geri | Altta küçük resim şeridi | Sol panelde üç kategorili liste + üstte ‹ › + A/D |
| Kısayol yardımı | Ayrı pencere (F1 benzeri) | Ayar/kısayol listesi | Kısayol penceresi | Ayrı sekmede; etiketleme ekranında yalnız "D" |
| Model önerisi / ön etiketleme | Var (ayrı araç menüsü) | Var (tahminler ayrı katman) | Var (Label Assist) | Var ve iş akışının merkezinde: MODEL ÖNERDİ listesi, kararsızlık sırası |
| Görüntü ayarı (parlaklık/kontrast) | Var | Var | Var | Yok |

**Bu uygulamanın onlara göre güçlü yanları (görüş, ilk dördü ekranda görüldü):**
1. Aktif öğrenme akışı arayüzün içinde: kareler "model önerdi / etiketsiz / onaylandı" diye ayrılıyor, kuyruk yöntemi (Akıllı seç, Çelişenler, PPAL…) etiketleme ekranından seçiliyor. Diğerlerinde bu ya yok ya ayrı bir ürün katmanı.
2. Test/tampon kareleri rozetle ve bantla işaretli ("TEST karesi · eğitime girmez…"): ölçüm disiplini etiketçiye öğretiliyor.
3. Öğretici içerik (Kılavuz, AL Laboratuvarı, atlas dersleri) aynı uygulamada ve Türkçe, MYO düzeyinde.
4. Tek "Onayla · sonraki" eylemi kaydetme + onay + ilerlemeyi birleştiriyor: kare başına tek tuş.
5. Kurulumsuz yerel çalışma, veri dışarı çıkmıyor (kullanıcının veri gizliliği tercihiyle uyumlu, B7).

**Kullanmadığı ve işe yarayacak kalıplar:** araç şeridi, kutu listesinin sınıf seçimiyle birlikte en üstte olması, tuvalin alanı doldurması, etiketleme ekranında kısayol şeridi, kutu gizleme. Bunlar 5. bölümde ve taslaklarda kopyalanmadan, bu uygulamanın kendi akışına göre önerildi.

## 5. ÖNERİLER (etki × emek sırasıyla)

"Kazanç" sütunundaki sayılar ya 2. bölümdeki ölçümden ya da taslağın ölçümünden gelir; "tahmin" yazanlar ölçülmedi. **Hiçbiri uygulanmadı.** Etiketleme ekranı düzeni "istenmedikçe değişmez" (tercihler C2) olduğu için düzeni etkileyen her madde kullanıcı kararı gerektirir.

### 5.1 Hızlı kazanımlar (yalnız CSS değişkeni, boşluk, sıra, metin)

| No | Sorun (görüntü) | Öneri | Kazanç | Risk | Tercihlerle uyum |
|---|---|---|---|---|---|
| H1 | Sınıf ve kutu listesi 1366×768'de ekran dışı (`etiketleme_studio_koyu_1366.png`, sağ sütun) | Etiketleme sağ panelinde bölüm sırası: Sınıf → Kutular → (kapalı/altta) Model özeti, Veri klasörü. CSS `order` ile yapılabilir; id'ler değişmez | 1366/1280'de görünür sınıf düğmesi 0 → 2; kutu listesi 0 → yaklaşık 8 satır (hesap: 658 px − 80 px sınıf − başlıklar) | Düşük. Model uyarısı daha az görünür olur | C2: düzen değişikliği sayılır → onay gerekir. id sabit kalır |
| H2 | Tuval çevresi neredeyse siyah, zemin/metin 15–16:1 (`etiketleme_studio_koyu_1920.png`) | "Sakin Koyu" değerlerini **beşinci tema olarak** eklemek (mevcut dördüne dokunmadan) ya da yalnız `--stage` değerini #17191C'ye çekmek | Metin/zemin 15,9 → 12,3; zemin parlaklığı %0,66 → %1,22; tuval çevresi %0,37 → %0,96; bütün çiftler ≥4,5 (taslak D) | Düşük; beğeni öznel | C5: tema yalnız renk/yüzey değiştirir kuralına uyar. Kullanıcının hangi temayı sevdiği bilinmiyor → seçenek olarak sunulmalı |
| H3 | 10,5–11 px yazılar (rozet, kuyruk düğmeleri, kbd) | En küçük yazı 12 px | 12 px altı metin etiketleme 1920'de 25 → 0 | Rozetler 2–3 px genişler; dar sütunda dosya adı biraz daha kısalır | C10 (makale sitesi kuralı: en küçük 12 px) ile aynı yönde |
| H4 | `.box .del` 17×22 px, `.soru` 16×16 px, onay kutuları 16–18 px | En az 24×24 px (dolgu ile; simge aynı kalır) | 24 px altı hedef türü 11 → 0; yanlış kutuyu silme riski azalır (tahmin) | Kutu satırı 30 → 32 px | A3 ile uyumlu |
| H5 | Tam sayfalarda içerik y≈680'de başlıyor (`sekme_model_studio_koyu_1920.png`) | `h1` 72 → 30–32 px; uyarı kutusunu tek satır + "Model sekmesine git" bağlantısına indir; üst boşlukları yarıla | İlk ekranda içerik yaklaşık 330 px daha erken başlar (hesap: başlık bloğu 250 → 90 px, uyarı 165 → 48 px, boşluk −50 px); 1366×768'de ilk ekranda en az bir işlem bloğu görünür | Düşük; "gösterişli" başlık azalır | C1: v5.7 belirteçleriyle yapılır; başlık boyutu onaylı tasarımın parçası olabilir → onay |
| H6 | "Aktif model" iki kez ve ikincisi çizgiye binik (`sekme_model_studio_koyu_1920.png`, y≈111–137); üstteki kırpık | Alttaki etiketi kaldır; üsttekinin metnini kısalt ("Model: yolo11n") | Kırpılan `#modelOzet` 90 ekran → 0; bir yinelenen öğe gider | Çok düşük | A2 (seçili model her yerde görünsün) korunur |
| H7 | Dosya adlarının ayırt edici sonu kırpılıyor (`etiketleme_studio_koyu_1920.png`, sol sütun) | Ortak ön eki soluk göster ya da kırpmayı baştan yap (sonu görünür kalsın) | Listede kare numarası okunur (650 kırpılan satır → ayırt edilebilir) | Düşük | Uyumlu |
| H8 | `fit()` %97 + tuval çevresinde boş bant | Sığdırma çarpanını 1,0'a yaklaştır | Görüntü alanı +%6,3 (1/0,97² − 1); 1920'de %49,3 → %52,4 (hesap) | Kenardaki kutuların tutamakları tuval kenarına yapışır | Tek satır JS sabiti; CSS değil — küçük kod değişikliği |
| H9 | Spatial'da `#sTemiz` 2,61:1 | Düğme yazı rengini `--accent-ink` yap | Tek kontrast hatası kapanır | Yok | Uyumlu |
| H10 | "Kısayollar" başlığı rozet açıklaması gösteriyor | Başlığı "Rozetler ne demek?" yap; yanına Kılavuz'daki kısayol listesine bağlantı | Yanıltıcı etiket düzelir | Yok | C3 (sade Türkçe) |
| H11 | Bölüm belirme 0,7 sn, sayı sayma 0,9 sn | 0,2 sn'ye indir ya da yalnız ilk ziyarette oynat | Sekme değişiminde bekleme hissi azalır (tahmin) | Düşük | Onaylı v5.7 davranışı → onay |

### 5.2 Küçük kod değişiklikleri (tuval çizimi; düzen değişmez)

| No | Sorun (görüntü) | Öneri | Kazanç | Risk | Uyum |
|---|---|---|---|---|---|
| K1 | Etiketler nesneleri örtüyor (`etiketleme_studio_koyu_1920.png` orta; `_900.png`) | Etiketi yalnız seçili/üstüne gelinen kutuda göster; kutu ekranda 40 px'ten küçükse diğerlerinde gizle. Ayarlar'da "etiketleri hep göster" seçeneği | Sığdırılmış ölçekte örtülen alan: kutu başına 46×18 = 828 px² → 0; üst üste binen etiket kalmaz | Çok sınıflı karede sınıf yalnız renkten okunur → renk körlüğü için seçenek şart | C2: düzen değil çizim; yine de davranış değişikliği → onay. CHANGELOG gerekir |
| K2 | Kutu çizgisi zeminle karışıyor (2.8) | Çift kontur: 1 px koyu dış + 2 px sınıf rengi (taslak A/B'deki gibi) | En kötü durumda bile iki çizgiden biri ≥4,58:1 (hesap); bugün ortanca 1,72 / 1,18 | Çok küçük kutuda çizgi kalınlığı nesneye yaklaşır → dış kontur dışa çizilmeli | Uyumlu |
| K3 | Tutamaklar küçük kutuyu kapatıyor (`..._secili_kutu_sigdirilmis.png`) | Tutamakları kutunun dışına (köşelerden 6–8 px dışarı) al; kutu < 30 px iken yalnız 4 köşe tutamağı; yakalama yarıçapı aynı kalsın | Kutu içine düşen tutamak alanı 1920'de %43 → 0 (taslakta böyle çizildi) | Bitişik kutularda dış tutamaklar komşuyla karışabilir | Davranış değişikliği → onay |
| K4 | Kutu boyutu önizleme pikselinde ("10×12") | Özgün piksel göster ("62×73 px") | Küçük nesne kararı için doğru bilgi | Yok | Denetim B12 ile birlikte ele alınmalı |
| K5 | Düzenle modunda kılavuz çizgileri | Çizgileri yalnız "Sadece çiz" modunda ya da çizim sırasında göster | Düzenlerken görüntü üstünde 2 sürekli çizgi → 0 | LabelImg alışkanlığı olanlar isteyebilir → seçenek | Onay |
| K6 | Açılışta "ETİKETSİZ 0" seçili (`..._acilis_dialog_kapali.png`) | Açılışta ilk dolu listeyi seç (öneri > etiketsiz > onaylandı) | İlk ekranda "Bu listede kare yok" yerine kareler | Çok düşük | Uyumlu |

### 5.3 Yapısal değişiklikler (taslaklarla gösterildi)

| No | Sorun | Öneri | Kazanç (ölçülen: taslak) | Emek / risk | Uyum |
|---|---|---|---|---|---|
| Y1 | Görüntü ekranın %49,3'ü (1920), %35,3'ü (1366) | **Odak modu** (taslak A): tek tuşla (ör. H) açılan görünüm; tek satır 48 px üst çubuk, yüzen araç/sınıf/kutu panelleri. Mevcut düzen varsayılan kalır | Görüntü alanı 1920: %49,3 → **%91,3**; 1366: %35,3 → %87,8; 1280: %32,3 → %87,1; 900: %11,5 → %72,3. Ortanca kutu 1366'da 13,5×15 → 22×24 px | Orta-yüksek. Yüzen paneller kenardaki nesneleri örtebilir (taslakta üst kenardaki kutu kısayol şeridine yakın) → paneller sürüklenebilir/gizlenebilir olmalı. Bugünkü Q + Shift+Q zaten %75,9 veriyor: ara adım olarak bu ikisini tek tuşa bağlamak ve ekranda göstermek düşük emekli | C7 ("tuval daraltılmaz") ile aynı yönde. C2 → açık onay |
| Y2 | Araçlar dağınık, sınıf/kutu listesi altta, iki satır gezinme | **Üç sütun** (taslak B): 56 px araç şeridi · tuval · 320 px sağ panel (Sınıflar, Kutular, Kareler) · 28 px durum/kısayol çubuğu | Görüntü 1920: %49,3 → %64,7; 1366: %35,3 → %57,4. Sınıf ve kutu listesi her çözünürlükte görünür. Kısayollar sürekli ekranda | Yüksek: sol kare listesi sağa taşınır (alışkanlık), 230 px'lik liste 320 px'lik panelin alt yarısına iner (1080'de 7–15 satır) | C2 → açık onay; id'ler korunabilir |
| Y3 | 110 px iki satır gezinme | Etiketleme'de üst çubuk + sekmeleri tek 48 px satırda birleştir (her iki taslakta var); 1500 px altında sekmeler "menü"ye katlanır | Tuval yüksekliği +62 px: 1366×768'de 658 → 720 px (+%9,4); 1920'de 970 → 1032 | Orta. Dar ekranda sekmeler bir tık uzaklaşır | A5 (yeni sayfa eklemekten çekinme) ile çelişmez: menü sınırsız uzar |
| Y4 | Model sekmesi 3403 px, "sıradaki adım" sonda | Taslak C: en üstte "Sıradaki adım" (4 adımlı şerit + tek birincil düğme), altında veri durumu ve etkin model; ayrıntılar kapalı bölümlerde ama eylemler açıkta | Sayfa yüksekliği 3403 → yaklaşık 1000 px (taslak tek ekrana sığıyor); görünür tıklanabilir öğe 21 → 19 ama hepsi ilk ekranda; yazı boyu çeşidi 15 → 7 | Orta. Kapalı `<details>` içine önemli eylem konmamalı (tercihler B16: kullanıcı `best.pt` silme düğmesini kapalı bölümde bulamamıştı) → taslakta yalnız açıklama ve tam liste kapalı | B16'ya dikkat edilerek uyumlu; B11 (ham sayı yerine karşılaştırma) "Son eğitim" kartında korunmalı |
| Y5 | 900 px'te etiketleme kullanılamaz | 1100 px altında paneller çekmece olur (varsayılan kapalı), tuval tam genişlik | Görüntü %11,5 → en az %60 (hesap: 900×506 px görüntü) | Orta | KNOWN_ISSUES'taki mobil yerleşim maddesiyle birlikte |
| Y6 | 10 sekme tek sırada, 900 px'te kesik | Sekmeleri iki gruba ayır: iş (Etiketleme, Video, Kare Çıkarma, Model, SAHI, Eğitim, Raporlar) · yardım (Kılavuz, AL Laboratuvarı) · Ayarlar sağda simge | 900 px'te kesilen sekme 1 → 0 (tahmin) | Düşük-orta | A5 ile uyumlu |
| Y7 | Açılışta modal `#dlgDuzen`, tehlikeli eylem birincil | Kapatılabilir şerit; "Şimdilik böyle kalsın" birincil | Açılışta kilitlenen ekran → yok | Düşük; denetim B09 ile aynı öneri | B2/D5 (veri güvenliği) ile aynı yönde |
| Y8 | Boş durum yalnız bir cümle | `.bos-durum` bileşeni: kısa açıklama + "Veri klasörü seç" düğmesi; kare yokken Onayla ve mod düğmeleri pasif | Boş ekrandan çıkış 0 görünür eylem → 1 | Düşük | C1 (`.bos-durum` bileşeni zaten onaylı), A3 |

### 5.4 Önerilen sıra

1. H1, H3, H4, H6, H7, H9, H10 (bir oturumluk CSS/metin işi; H1 için onay).
2. K2, K1, K3 (küçük nesne etiketlemenin asıl darboğazı; birlikte denenmeli).
3. H2 (Sakin Koyu'yu beşinci tema olarak dene) ve H5.
4. Y3 + "Q/Shift+Q tek tuş" ara adımı; beğenilirse Y1 (odak modu).
5. Y4, Y7, Y8; sonra Y2 ya da Y5 (ikisi birbirinin alternatifi sayılabilir).

## 6. TASLAKLAR

Klasör: `../tasarim_taslaklari/` (README içinde). Hepsi kendi kendine yeten statik HTML; harici kaynak yok; yalnız görsel.
Taslaklarda en küçük yazı 12 px, 24 px altı hedef 0, kontrast eşik altı metin 0 (aynı ölçüm betiğiyle doğrulandı; palet sayfasındaki bilinçli "çizgi/panel" örnek kutucukları hariç).

| Taslak | Dosyalar | Ölçülen (1920×1080) |
|---|---|---|
| A — Odak modu | [A_odak_modu_koyu.html](../tasarim_taslaklari/A_odak_modu_koyu.html), [A_odak_modu_acik.html](../tasarim_taslaklari/A_odak_modu_acik.html) | Tuval 1920×1032 (%95,6), görüntü 1835×1032 (%91,3), 50 tıklanabilir öğe |
| B — Üç sütun | [B_uc_sutun_koyu.html](../tasarim_taslaklari/B_uc_sutun_koyu.html), [B_uc_sutun_acik.html](../tasarim_taslaklari/B_uc_sutun_acik.html) | Tuval 1544×1004 (%74,8), görüntü 1544×869 (%64,7), 46 tıklanabilir öğe |
| C — Sade Model sekmesi | [C_sade_model_koyu.html](../tasarim_taslaklari/C_sade_model_koyu.html), [C_sade_model_acik.html](../tasarim_taslaklari/C_sade_model_acik.html) | Tek ekran, 19 tıklanabilir öğe, 7 yazı boyu |
| D — Palet önerisi | [D_palet_onerisi.html](../tasarim_taslaklari/D_palet_onerisi.html) | 4 mevcut tema + 2 öneri, 9 renk çifti için oran |

Taslak görüntü alanları, diğer çözünürlükler (`tuval_alani.csv`): A — 2560: %93,5 · 1366: %87,8 · 1280: %87,1 · 900: %72,3. B — 1366: %57,4 · 1280: %54,8 · 900: %64,8 (sağ panel gizlenir).

**Önerilen palet (taslak D), mevcut değişken adlarıyla:**

| Değişken | studio (mevcut) | Sakin Koyu (öneri) | Sakin Açık (öneri) |
|---|---|---|---|
| `--bg` | #121318 | #1B1D21 | #E8EAED |
| `--panel` | #191A21 | #22252A | #F3F4F6 |
| `--panel-2` | #21222B | #2B2E35 | #E2E5E9 |
| `--line` | #2D2F3A | #40454F | #BFC5CE |
| `--text` | #ECEDF3 | #D9DCE2 | #1F2630 |
| `--muted` | #9EA1B2 | #A6ACB8 | #4E5867 |
| `--accent` | #9B8AFB | #A9A0EE | #4350B5 |
| `--accent-ink` | #120D2B | #16132B | #FFFFFF |
| `--accent-soft` | #2A2546 | #34304F | #D9DDF3 |
| `--stage` | #0B0C10 | #17191C | #2B2F36 |
| Metin/zemin | 15,88 | 12,28 | 12,64 |
| Soluk metin/panel | 6,77 | 6,75 | 6,54 |
| Vurgu/panel | 6,13 | 6,55 | 6,25 |
| Düğme yazısı/vurgu | 6,64 | 7,70 | 6,88 |

**Taslakların bilinen eksikleri:** etkileşim yok; yazı tipi Segoe UI (uygulamanın yerel yazı tipleri gömülmedi); A taslağında yüzen paneller görüntünün kenarındaki nesnelerin üstüne gelebilir (üst kenardaki iki kutu kısayol şeridinin hemen yanında); B taslağında kare listesi 7 satır örnekle gösterildi; C taslağındaki "İlk eğitimi başlat" akışı ve süre tahmini mevcut uygulamada bu biçimde yok, öneridir. Etiketçi (ziyaretçi) rolünün görünümü taslaklanmadı.

### Önce / sonra

Etiketleme, koyu — mevcut ↔ Taslak A (odak modu):
![önce/sonra A koyu](../tasarim_taslaklari/goruntu/once_sonra_A_odak_modu_koyu_1920.png)

Etiketleme, açık — mevcut Spatial ↔ Taslak A:
![önce/sonra A açık](../tasarim_taslaklari/goruntu/once_sonra_A_odak_modu_acik_1920.png)

Etiketleme, koyu — mevcut ↔ Taslak B (üç sütun):
![önce/sonra B koyu](../tasarim_taslaklari/goruntu/once_sonra_B_uc_sutun_koyu_1920.png)

Etiketleme, açık — mevcut Spatial ↔ Taslak B:
![önce/sonra B açık](../tasarim_taslaklari/goruntu/once_sonra_B_uc_sutun_acik_1920.png)

1366×768 — mevcut ↔ Taslak A ve Taslak B:
![önce/sonra A 1366](../tasarim_taslaklari/goruntu/once_sonra_A_odak_modu_koyu_1366.png)
![önce/sonra B 1366](../tasarim_taslaklari/goruntu/once_sonra_B_uc_sutun_koyu_1366.png)

900×700 — mevcut ↔ Taslak A:
![önce/sonra A 900](../tasarim_taslaklari/goruntu/once_sonra_A_odak_modu_koyu_900.png)

Model sekmesi — mevcut ↔ Taslak C (koyu ve açık):
![önce/sonra C koyu](../tasarim_taslaklari/goruntu/once_sonra_C_sade_model_koyu_1920.png)
![önce/sonra C açık](../tasarim_taslaklari/goruntu/once_sonra_C_sade_model_acik_1920.png)

Palet (tek görüntü): ![palet](../tasarim_taslaklari/goruntu/D_palet_onerisi_1920.png)

## 7. Yapılamayanlar, sınırlar, riskler

1. **Gerçek kullanıcıyla ölçüm yok:** kare başına süre/tık sayısı ölçülmedi; bu rapordaki "kazanç" değerleri alan, boyut ve oran ölçümleridir. Tık/süre kazancı için 2–3 öğrenciyle kısa bir deneme gerekir.
2. **Eğitim/video işi sürerken görünen ekranlar çekilmedi** (uzun iş başlatmama kuralı): canlı eğitim göstergesi, ilerleme çubukları, Mission Control nabız animasyonu yalnız koddan okundu.
3. **"MODEL ÖNERDİ" durumu (kesikli öneri kutuları, güven değerleri, "Bu kareyi neden önerdim?" paneli, ısı haritası) görülmedi:** kopya veri setinde eğitilmiş model ve öneri yok.
4. **Etiketçi (ziyaretçi) görünümü çekilmedi.**
5. **Boş durum taklit edildi** (sunucu yanıtı tarayıcıda değiştirildi); gerçek boş klasörle açılış denenmedi (kopyadaki `veri_klasoru.json` üzerine yazmamak için).
6. **Kontrast ölçümü DOM metinleriyle sınırlı;** tuval içi yazı ve çizgiler ayrıca hesaplandı. Spatial temada gradyan/bulanık zeminler piksel örneklemesiyle doğrulandı; ±0,3 sapma olabilir.
7. **Kutu rengi ölçümü yalnız parlaklık kontrastı;** ton farkı ve renk körlüğü benzetimi yapılmadı.
8. **Açık/koyu × 4 tema:** uygulama bunu desteklemediği için 8 değil 4 birleşim çekildi (1. bölümdeki not).
9. **Ortam notları:** çalışma klasörüne (`gecici/calisma_P_tasarim/ayarlar.json`) `oto_egitim: false` yazıldı ki 120 etiketli kareyle sunucu kendiliğinden CPU eğitimi başlatmasın. Sunucu yalnız kendi PID'i ile durduruldu (port 5102 kapalı; 5101'e dokunulmadı). Kopyadaki kaynak dosyalar değişmedi; `__pycache__` oluşmadı. İş bitiminde makinede 2 adet başsız Edge süreci görüldü; bu ajanın tarayıcısı `close()` ile kapatıldığı için başka bir ajana ait olabilecekleri düşünülerek dokunulmadı.
10. `tasarim_taslaklari/ornek_kare.jpg` araştırma verisinden küçültülmüş bir karedir; klasör dışarıyla paylaşılacaksa çıkarılmalı.

## 8. Kullanıcının karar vereceği noktalar

1. Etiketleme sağ panelinde Sınıf + Kutular en üste alınsın mı? (H1)
2. Tuval etiketleri yalnız seçili/üstüne gelinen kutuda görünsün mü; kutu çizgisi çift kontur olsun mu; tutamaklar dışa alınsın mı? (K1–K3)
3. "Sakin Koyu" beşinci tema olarak denensin mi, yoksa mevcut dört tema yeterli mi? (H2)
4. Odak modu (taslak A) mı, üç sütun (taslak B) mi, yoksa yalnız "tek satır üst çubuk" (Y3) mi ilerletilsin?
5. Tam sayfa başlıkları (72 px) ve bölüm belirme hareketi küçültülsün mü? (H5, H11)
6. Model sekmesi taslak C yönünde sadeleştirilsin mi? (Y4)

## 9. Hafızaya işlenecekler (yönetici için)

- 2026-11-25, bu rapor, **BELGEDE/ölçüm:** etiketlemede görüntü alanı 1920×1080'de %49,3, 1366×768'de %35,3; 1366 ve altında sınıf düğmeleri görünür alanda değil. → `04-sorunlar-ve-nedenleri.md`
- 2026-11-25, bu rapor, **BELGEDE/ölçüm:** dört temada DOM metin kontrastı AA düzeyinde (6044 öğede 1 hata: Spatial `/kilavuz #sTemiz`). → `03-kararlar.md` ya da `04`
- 2026-11-25, bu rapor, **BELGEDE:** tasarım taslakları `gece_2026-11-25/tasarim_taslaklari/` altında; kullanıcı kararı bekleyen 6 nokta (8. bölüm). → `06-devam-eden-isler.md`
