# Denetim 03 — ML / algoritma doğruluğu (denetçi-ml)

Tarih: 2026-11-25 · Kapsam: aktif öğrenme, al_turnuva, deney dalı (TracIn/DINOv2), YOLO kullanımı, SAHI, XAI (D-RISE), kalibrasyon, kare seçimi, takip; geçmiş deney arşivleri.
Kural: kaynak koda ve D:\ arşivlerine **yazılmadı**; hiçbir hata düzeltilmedi; eğitim başlatılmadı. Geçici betikler ve çıktılar yalnız
`C:\Users\talha\Desktop\etiketleyiciProje\gece_2026-11-25\gecici\denetci_ml\` altında.

Etiketler: **DOĞRULANDI** (betik çalıştırıldı) · **KOD OKUMA** · **ŞÜPHE** · **BİLİNEN** (docs/KNOWN_ISSUES.md ya da AKTIF_SORUNLAR.txt'de var).
Ortam: `.venv-test` (ultralytics 8.4.218, torch 2.15.0+cpu). Gerçek eğitim ortamındaki Ultralytics sürümü farklı olabilir.

Önem sayıları: **KRİTİK 2 · YÜKSEK 9 · ORTA 12 · DÜŞÜK 6**

---

## 1. Özet tablo

| No | Önem | Etiket | Başlık | Dosya:satır |
|---:|---|---|---|---|
| 1 | KRİTİK | DOĞRULANDI | Arşiv deneyleri tek tekrar; +100 rastgele karenin kazancı (−0,004…+0,015) rastgele–rastgele farkından (0,018) küçük: deney "yöntem işe yaramıyor" sonucunu taşıyamaz | D:\etiketleyici_deney_arsivi\*\sonuc.json; `backend/servisler/aktif_ogrenme/deney.py:11-13` |
| 2 | KRİTİK | DOĞRULANDI | Eğitim Pipeline bölmesi kare düzeyinde rastgele: test karelerinin en yakın eğitim karesi 4–8 kare ötede (video sızıntısı); raporlanan mAP50 0,957 şişkin | `backend/servisler/veri/veri_hazirla.py:143-164`; `egitim_pipeline.py:130-134` |
| 3 | YÜKSEK | DOĞRULANDI | "aktif" kolu seçimin %78–82'sini tek video ailesinden (2021/2021a) alıyor, 2 kat kutu etiketletiyor ve rastgeleden −0,03…−0,04 düşük (GA sıfırı dışlıyor) | `backend/isciler/al_deney.py:118-123`; `toplu_secim.py:16-23` |
| 4 | YÜKSEK | KOD OKUMA | al_turnuva: sınav (test) seti eğitimde `val` olarak veriliyor → best.pt test setinde seçiliyor | `al_turnuva/kos.py:67,79-87,92` |
| 5 | YÜKSEK | DOĞRULANDI | al_turnuva `probcover_dino` ProbCover değil: yarıçap = ortanca uzaklık, örtülen noktalar düşülmüyor → 20 seçimin 20'si tek yoğun kümeden | `al_turnuva/yontemler.py:365-372` |
| 6 | YÜKSEK | DOĞRULANDI | al_turnuva belirsizlik ölçüleri (entropi/marj/BALD) sigmoid sınıf skorlarını toplamı 1'e bölüyor: güven 0,06 ile 0,30 aynı entropi; 2 sınıfta ölçü neredeyse gürültü | `al_turnuva/yontemler.py:72-92`; `baglam.py:7-16` |
| 7 | YÜKSEK | DOĞRULANDI | al_turnuva kancaları Ultralytics 8.4.218'de yalnız ilk çağrıda çalışıyor: denenen 12 yöntemin 7'si `RuntimeError` ile duruyor | `al_turnuva/baglam.py:35-42,112-127` |
| 8 | YÜKSEK | DOĞRULANDI | al_turnuva istatistiği: 5 tekrarda Wilcoxon'un alabileceği en küçük p = 0,0625; Holm ile birlikte hiçbir yöntem "anlamlı" çıkamaz; turlar bağımsız çift sayılıyor | `al_turnuva/analiz.py:40-51,70`; `kos.py:25-26` |
| 9 | YÜKSEK | DOĞRULANDI | Deney dalı `ozetle`: 3 tekrarla yüzdelik bootstrap GA'sı → H0 altında %24 yanlış "rastgeleden yüksek/düşük"; 8 kolda en az bir yanlış karar %89 | deney dalı `backend/servisler/aktif_ogrenme/deney.py:76-86` |
| 10 | YÜKSEK | DOĞRULANDI (kısmen KOD OKUMA) | TracIn: 4K kare 640×640'a ezilerek gradyan alınıyor (model 640 parçayla eğitildi); sahte etiket tam kare tahminden; boş etikette kutu dalı gradyanı 0 | deney dalı `backend/isciler/etki.py:23-32,79,90-99` |
| 11 | YÜKSEK | DOĞRULANDI | Arşiv deneyleri denetlenen kodla üretilmemiş (kod sha, kollar, ön ayar farklı); aynı seed'le iki koşuda rastgele kol yalnız 5/100 ortak kare seçmiş; kayıtlı mAP master ile yeniden hesapta +0,006…0,010 farklı | D:\etiketleyici_deney_arsivi\*\is.json, sonuc.json |
| 12 | ORTA | DOĞRULANDI | al_deney doğrulama ayrımı: ikinci eğitimin 20 doğrulama karesinin 10'u ilk eğitimde eğitim verisiydi | `backend/isciler/al_deney.py:83-91` (dalda `:168-176`) |
| 13 | ORTA | DOĞRULANDI | master `ozetle`: "\|ort\| > 2·std" kuralı (n=3) %7,4 yanlış pozitif; çoklu karşılaştırma düzeltmesi yok; tek tekrarda her sonuç "ayırt edilemedi" | `backend/servisler/aktif_ogrenme/deney.py:57-73` |
| 14 | ORTA | DOĞRULANDI (makale kısmı ŞÜPHE) | `kapsama_sec` örtme dolunca kalan bütçeyi en küçük kare numaralarından dolduruyor (N=300: 100 seçimin 75'i) | `backend/servisler/video/kare_secim.py:109-110` |
| 15 | ORTA | DOĞRULANDI | al_turnuva `typiclust_dino`: etiketli kümeleri yok sayıyor, k = bütçe, tipiklik = bütün küme ortalaması (K=20 komşu değil) | `al_turnuva/yontemler.py:342-364` |
| 16 | ORTA | KOD OKUMA | al_turnuva `dcus_ppal` PPAL değil (zorluk = 1+ort. entropi, ortalama entropi, k-merkez); kayıt adı "PPAL – DCUS+CCMS" | `al_turnuva/yontemler.py:8,376-383` |
| 17 | ORTA | DOĞRULANDI | al_turnuva önbellek anahtarı tohum/epoch/model içermiyor; `--yeniden` bayrağı hiçbir yerde kullanılmıyor → eski sonuç sessizce yeniden kullanılır | `al_turnuva/kos.py:181-186,195-204,263` |
| 18 | ORTA | KOD OKUMA | al_turnuva eğitimine `seed` ve `imgsz` verilmiyor: her tekrar eğitim seed'i 0, tam kare 640 (4K'da 40 px nesne ≈ 6,7 px) | `al_turnuva/kos.py:79-81,93`; `baglam.py:61,123` |
| 19 | ORTA | DOĞRULANDI | D-RISE ızgarası min–max normalize: maskeden hiç etkilenmeyen modelde bile 0–1 arası "sıcak nokta" üretir | `backend/utils/drise.py:105-113`; `kalite/aciklama.py:314` |
| 20 | ORTA | KOD OKUMA | TracIn dalları ayrı ayrı L2 normlanıyor → skor gradyan kosinüsü; TracInCP (Pruthi vd. 2020) ham iç çarpımdır | deney dalı `backend/servisler/aktif_ogrenme/etki.py:72-78` |
| 21 | ORTA | KOD OKUMA | Uygulamada doğrulama kümesi kare adının özetiyle seçiliyor: komşu video kareleri eğitim/doğrulamaya dağılır; kalibrasyon bu kümeden öğreniliyor | `backend/servisler/aktif_ogrenme/test_seti.py:121-128`; `isciler/egitim.py:352-390` |
| 22 | ORTA | KOD OKUMA · BİLİNEN (neden yeni) | SAHI tam kareyle eğitilmiş modelde kötüleşiyor: parça yolu modelin eğitim ölçeğini (ön küçültme) uygulamıyor + varsayılan birleştirme sınıftan bağımsız NMS | `backend/servisler/model/sahi_engine.py:20,190-207,221-224` |
| 23 | ORTA | KOD OKUMA | Arşiv deneylerinde doğrulama 576 etiketli kare (100 karelik bütçenin 5,8 katı): gerçek senaryoda o etiketler eğitime girerdi | D:\…\tekrar_0\baslangic\is.json |
| 24 | DÜŞÜK | DOĞRULANDI · BİLİNEN | DCUS toplamı düşük güvenli çok adayı öne çıkarır (60 kutu p=0,06 → 23,6; 5 kutu p=0,5 → 6,0); PPAL 2. aşama rastgele | `oncelik.py:35-41`; `toplu_secim.py:19-22` |
| 25 | DÜŞÜK | DOĞRULANDI | Otomatik kalibrasyon yöntemi aynı veride ECE ile seçiliyor: zaten kalibre 60 örnekte %17 Platt seçildi | `kalibrasyon.py:232-248` |
| 26 | DÜŞÜK | KOD OKUMA | Deney dalında `cv2.imread` Türkçe karakterli yolda None döner (DINOv2 ve TracIn girişleri) | dal `isciler/al_deney.py:127`; `isciler/etki.py:24` |
| 27 | DÜŞÜK | KOD OKUMA | Sınıf sırası veri setleri arasında farklı (teknofest: 0=tasit; testt3: 0=insan; XAI projesi: person/vehicle); ad eşlemesi eş anlamlıları kullanmıyor | `backend/utils/cikarim.py:57-60` |
| 28 | DÜŞÜK | KOD OKUMA · BİLİNEN | SPPF-GAP vektörü 640'a küçültülmüş tam kareden; `deterministic=False`; ProbCover δ uyarlaması | `isciler/egitim.py:288,593-598` |
| 29 | DÜŞÜK | KOD OKUMA | Pipeline varsayılanı tam kare `imgsz=640`: yüksek çözünürlüklü karede küçük nesneler birkaç piksele iner | `egitim_pipeline.py:148,185` |

---

## 2. Bulgu ayrıntıları

### 1 — KRİTİK · Deneyin ayırt etme gücü yok (tek tekrar, kazanç ≈ gürültü)
**Kanıt** (`t03_arsiv_bootstrap.py` → `t03_cikti.txt`; arşivdeki `test_tahmin.json` dosyalarından master'ın `ortak.py` ölçümüyle yeniden hesap, 486 test karesi):

| | başlangıç (100 kare) | rastgele (+100) | aktif | xai_yetersiz | aktif_xai |
|---|---:|---:|---:|---:|---:|
| deney_xai_v3_kisa_seed42 mAP50-95 | 0,4697 | 0,4661 | 0,4358 | 0,4601 | 0,4393 |
| deney_makale_seed42 mAP50-95 | 0,4697 | 0,4843 | 0,4457 | 0,4771 | 0,4438 |

- İki koşuda `tekrar = 1`, seed 42, aynı tohum, aynı başlangıç modeli (0,4697 = 0,4697).
- 100 rastgele kare eklemek birinde **−0,004**, diğerinde **+0,015** getirdi. İki rastgele kol arasındaki fark **0,018**.
- xai_yetersiz − rastgele: −0,006 ve −0,007; kare-bootstrap %95 GA [−0,015, +0,003] ve [−0,018, +0,004] (sıfırı içeriyor).
- Test karelerinin %66'sı tek diziden (`2024_frame`, 319/486); dizi (küme) bootstrap'ında aralıklar 2–4 kat geniş.

**Etki:** Etiket sayısını iki katına çıkarmanın kazancı gürültüyle aynı büyüklükte. Bu koşulda hiçbir seçim yöntemi rastgeleyi ölçülebilir biçimde geçemez; "XAI seçimi işe yaramıyor" sonucu çıkarılamaz. Çıkarılabilen tek sonuç: "aktif" kolu belirgin biçimde kötü (bulgu 3).
**Olası nedenler (koddan):** kollar başlangıç modelinin best.pt'sinden 15 epoch daha ince ayarlanıyor (`al_deney.py:126`); test dizileri havuzdakilerden tamamen farklı videolar (ortak dizi 0 — sızıntı yok, ama havuzdan seçimle kapatılacak açık da sınırlı).
**Yeniden üretim:** `python t03_arsiv_bootstrap.py`.
**Öneri (uygulanmadı):** önce rastgele kolla öğrenme eğrisini ölç (100/200/400/800) ve eğrinin dik olduğu bölgede karşılaştır; en az 5 tohum × 3 eğitim tekrarı; her kol sıfırdan (ön eğitimli ağırlıktan) eğitilsin; fark için kare değil dizi düzeyinde aralık ver.

### 2 — KRİTİK · Pipeline bölmesinde video sızıntısı
**Kanıt** (`t02_turnuva_ve_bolme.py` bölüm E, `D:\testt3\testt3_egitim\20261105-231417\hazirlama_raporu.json`): `shuffle=True`, 914/114/114. Test karelerinin 113'ünün aynı dizide eğitim karesi var; en yakın eğitim karesine kare numarası farkı ortanca **8** (dizide ardışık örnek adımı 5–7). Doğrulama için ortanca 7.
`bolme_yap` bütün kareleri karıştırıp dilimliyor; `veri_sizintisi_kontrol` yalnız aynı dosya adını arıyor.
**Etki:** `egitim_raporu.txt`'deki mAP50 0,9566 / mAP50-95 0,6533 neredeyse aynı karelerde ölçülmüş; yeni videodaki başarımı göstermez. Aynı veriyle zamansal ayrık testte arşiv deneyleri 0,47 mAP50-95 veriyor.
**Öneri (uygulanmadı):** bölmeyi video/dizi ya da zaman bloğu düzeyinde yap (uygulamanın `test_seti_hesapla` mantığı: blok + tampon); rapora "komşu kare uyarısı" ekle.

### 3 — YÜKSEK · "aktif" kolu tek videoya ve kalabalık karelere yığılıyor
**Kanıt** (`d01_arsiv_ozet.py`, `d03_arsiv_secim.py`):
- Seçilen 100 karenin dizi dağılımı (makale koşusu): aktif → 2021a 46 + 2021 32 = **%78**; rastgele → 6 diziye yayılmış.
- Havuz sırasında ardışık çift: aktif 36, rastgele 2.
- Seçilen karelerdeki kutu: aktif 1127 (ve 886), rastgele 469 (ve 569) → 2 kat etiketleme emeği.
- aktif − rastgele: −0,030 ve −0,039; kare-bootstrap GA [−0,038, −0,021] ve [−0,049, −0,028]; dizi-bootstrap da sıfırı dışlıyor.

**Neden (koddan):** `sec("aktif")` yalnız puana göre sıralayıp ilk 100'ü alıyor (`toplu_secim.py:16-23`); çeşitlilik ya da zamansal bastırma yok (`yakinlik_uygula` deneyde çağrılmıyor). Öncelik puanında yoğunluk, kopya, entropi gibi bileşenler kalabalık sahnede birlikte yükseliyor.
**Etki:** "belirsizlik işe yaramıyor" değil, "çeşitliliksiz üst-k seçimi video verisinde kopya seçiyor" sonucu. Kutu bütçesiyle bakılırsa fark daha da büyür.
**Öneri (uygulanmadı):** aktif kola dizi başına üst sınır ya da zamansal pay; sonuçları foto ve kutu bütçesiyle ayrı raporla.

### 4 — YÜKSEK · al_turnuva: test seti model seçiminde kullanılıyor
`_train` veri dosyasını `val = dataset['sinav']` ile yazıyor (`kos.py:67`), `best.pt`'yi döndürüyor (`:83`), `_evaluate` aynı `sinav` üzerinde ölçüyor (`:92-94`). En iyi epoch test setinde seçiliyor.
**Etki:** raporlanan mAP iyimser; epoch sayısı arttıkça yanlılık artar. Kollara eşit uygulanır ama küçük farkları (≈0,01) bulanıklaştırır.
**Öneri (uygulanmadı):** havuzdan ayrı bir doğrulama dilimi ya da `last.pt` ile ölçüm.

### 5 — YÜKSEK · al_turnuva ProbCover uygulaması yanlış
**Kanıt** (`t02`, bölüm A): 150 noktalı yoğun küme + 5 seyrek küme. Turnuva `probcover_dino` 20 seçim → **[20,0,0,0,0,0]**. Ana uygulamanın `kapsama_sec`'i → [11,3,2,1,2,1].
**Neden:** yarıçap bütün çiftlerin ortanca uzaklığı (her top havuzun yarısını kaplar); döngü yalnız seçilen noktayı `remaining`'den çıkarıyor, örtülenleri çıkarmıyor; etiketliler ön-örtülmüyor.
**Makale:** Yehuda vd., NeurIPS 2022 — δ-top çizgesi, açgözlü en çok *örtülmemiş* komşu, örtülenlere gelen kenarlar silinir (docs/literatur/04-probcover.md adım 4).
**Etki:** turnuvadaki "ProbCover" satırı yoğunluk sıralamasıdır; sonucu makale yöntemine mal edilemez.

### 6 — YÜKSEK · al_turnuva belirsizlik ölçüleri yalnız sınıf karışıklığını ölçüyor
**Kanıt** (`t02` bölüm B; gerçek model: `t04_model.py ana` — sınıf vektörü toplamı 0,876, softmax değil):

| ham sınıf skoru | normalize | entropi | en_az_guven |
|---|---|---:|---:|
| [0,06, 0,002] | [0,968, 0,032] | 0,143 | 0,94 |
| [0,30, 0,01] | [0,968, 0,032] | 0,143 | 0,70 |
| [0,95, 0,01] | [0,99, 0,01] | 0,058 | 0,05 |

Nesnenin var olup olmadığı belirsizliği (YOLO'da asıl belirsizlik) kayboluyor. `entropi_ort`, `entropi_toplam`, `entropi_max`, `marj`, `tta_bald`, `bilgi_yogunlugu`, `cluster_margin`, `ebal`, `dcus_ppal` bu `_prob`'u kullanıyor.
**Etki:** insan/taşıt gibi nadiren karışan 2 sınıfta bu yöntemler rastgeleye yakın sıralama üretir; "entropi rastgeleyi geçemedi" sonucunun doğrudan yöntemsel nedeni olabilir. Ana uygulamadaki `ikili_entropi(güven)` bu hatayı taşımıyor.

### 7 — YÜKSEK · al_turnuva kancaları ikinci çağrıda çalışmıyor (Ultralytics 8.4.218)
**Kanıt** (`t05_kanca.py` → `t05_cikti.txt`, yolov8n.pt, CPU): `tahminler()` → `ozellik('yolo')` = `IndexError`; `tahminler()` → `tahmin_tta()` = `RuntimeError: Ham sınıf olasılıkları alınamadı`. Yöntem düzeyinde TAMAM: entropi_ort, coreset_yolo, kmeans_merkez, sahne_degisimi, kucuk_nesne. HATA: cluster_margin, bilgi_yogunlugu, cevirme_tutarliligi, olcek_tutarliligi, tta_bald, compas, badge_yaklasik.
**Neden:** ilk `predict` ağı kaynaştırıp `predictor.model` içine kopyalıyor; sonraki kancalar `model.model`'e takılıyor ve tetiklenmiyor (ana uygulamanın `kare_vektor._calisan_ag` işlevi bunu çözüyor, turnuva kullanmıyor).
**Etki:** bu sürümde sayılan yöntemler hiç sonuç üretemez (hata gürültülü, sessiz yanlış sonuç yok). Eğitim ortamındaki sürüm farklıysa davranış değişebilir — orada sınanmadı.

### 8 — YÜKSEK · al_turnuva istatistiği anlamlılığa ulaşamaz
**Kanıt** (`t01_temel.py` bölüm 10): hepsi pozitif farklarda Wilcoxon p: n=3 → 0,25; n=5 → **0,0625**; n=6 → 0,031. Ön ayarlar en çok 5 tekrar (`kos.py:25-26`). `ozetle` çiftleri `(seed, tur)` anahtarıyla kuruyor: aynı tohumun 2–3 turu bağımsız gözlem sayılıyor (sahte tekrar). Holm doğru uygulanmış (elle örnek tuttu) ama ~27 yöntemle eşik daha da düşer.
**Etki:** tek turlu 5 tekrarda "anlamlı fark yok" sonucu tasarım gereği; çok turluda p değerleri iyimser.
**Öneri (uygulanmadı):** tohum başına tek özet (ör. AUBC) üzerinden eşli test; önceden seçilmiş az sayıda karşılaştırma.

### 9 — YÜKSEK · Deney dalı: 3 tekrarla bootstrap güven aralığı
**Kanıt** (`t01` bölüm 10): fark ~ N(0,1), n=3: "ayırt edildi" oranı **0,237** (n=5: 0,157; nominal 0,05). 8 kol: en az bir yanlış karar **0,89**. n=3'te aralık pratikte [min, maks]; "üç farkın işareti aynı" ölçütüne iner.
**Etki:** dalın "rastgeleden yüksek/düşük" etiketi güvenilmez; master'daki 2·std kuralından (bulgu 13) daha gevşek.

### 10 — YÜKSEK · TracIn girdileri modelin eğitim dağılımında değil
- `batch_yap` kareyi `cv2.resize(img, (boyut, boyut))` ile en-boy oranını bozarak 640×640'a indiriyor (`etki.py:27`); model 640 piksellik özgün çözünürlüklü parçalarla eğitildi. `job["egitim"]` kare adlarıdır, gerçek eğitim örnekleri parçalardır.
- Sorgu karesinin sahte etiketi `predict(tam kare, conf=0.25)` ile üretiliyor (`:90`), varsayılan imgsz 640: parçayla eğitilmiş model küçültülmüş 4K karede az/hiç kutu bulur.
- **DOĞRULANDI** (`t04_model.py deney`): boş etiketli sorguda kutu dalı gradyan normu **0,000000**, sınıf dalı 347; normalizasyondan sonra kutu dalı 0 kalır → skor yalnız "arka plan" sınıf gradyanlarının benzerliği.
- Doğru bulunanlar: `tracin_skor` işareti/boyutu, epoch→öğrenme oranı eşlemesi (`epoch5.pt` → anahtar "6"), Spearman (0,8). Eğitim kipinde BN koşu istatistikleri değişiyor ama gradyan sıradan etkilenmiyor (kosinüs 1,0000).
**Etki:** "destekleyen/karşı kareler" listesi modelin gerçek eğitim sinyalini yansıtmaz. AKTIF_SORUNLAR "TracIn denenecek" diyor: bu hâliyle seçim ölçütü olarak kullanılmamalı.
**Öneri (uygulanmadı):** gradyanı eğitimde kullanılan parçalar üzerinde al; sahte etiketi `Isci.kare_tahmin` (parçalı) ile üret; boş etiketli sorguyu reddet.

### 11 — YÜKSEK · Arşiv deneyleri izlenemiyor
**Kanıt** (`d02_arsiv_protokol.py`, `d03_arsiv_secim.py`): ön ayar `makale`, kollar `xai_yetersiz`/`aktif_xai`, `imgsz 1280`, `xai_secim.py` — master'da ve deney dalında yok. `al_deney.py` sha: arşiv `3515bdc8…`/`7da8ba40…`, master `b566ff0b…`, dal `bc35d88b…`. Aynı seed'le iki koşuda ortak seçim: rastgele **5/100** (şans düzeyi), aktif 19/100. Kayıtlı mAP50-95 (ör. 0,4580) master'la yeniden hesapta 0,4661.
**Etki:** bu koşuların hangi kodla üretildiği bu depolardan doğrulanamıyor; rastgele kol seed ile tekrar üretilemiyor. Master'ın `sec("rastgele")` işlevi tekrar üretilebilir (`t01` bölüm 8).

### 12 — ORTA · al_deney doğrulama ayrımı
`nval = len(adlar)//10; dogrulama = adlar[:nval]`. İlk eğitim: tohumun ilk 10'u. İkinci eğitim (tohum+seçilen): ilk 20 → 10..19 arası kareler başlangıç ağırlığının eğitiminde kullanıldı (`t01` bölüm 11: 10 kare). best.pt seçimi ve kalibrasyon bu kümeden. Kollara eşit; test seti etkilenmiyor.

### 13 — ORTA · master `ozetle`
`abs(ort) <= 2*std` (n=3) ≈ t > 3,46; H0 altında yanlış pozitif 0,074 (`t01`). Kol sayısı kadar karşılaştırma düzeltmesiz. `tekrar=1` iken `std=None` → her zaman "ayırt edilemedi" (arşivdeki dört kolun hepsi böyle).

### 14 — ORTA · `kapsama_sec` doygunlukta sıraya düşüyor
`min(kalan, key=(-yeni_örtülen, kare_no))`: yeni örtülen 0 olunca en küçük numara. `t02` bölüm C: rastgele vektörlerde N=300 → 75 seçim, N=800 → 32 seçim "yeni=0" ve indeksler 0,1,2,3… Video benzeri veride (20 sahne × 40 kopya) görülmedi. Makalenin bu durumda rastgele seçtiğini hatırlıyorum ama emin değilim (**ŞÜPHE**). δ uyarlaması **BİLİNEN**.

### 15–18 — ORTA · al_turnuva diğer sapmalar
- **15** TypiClust (Hacohen vd., ICML 2022): küme sayısı |L|+B, etiketlisi en az kümeden, K=20 komşuyla tipiklik. Turnuva: k = B, etiketliler yok; `t02`: etiketli kümelerden de seçiyor. Ana uygulamanın `_tipik_sec`'i tanıma uygun (kümeler arası dağılım dengeli: [19,18,20,21,22]).
- **16** PPAL (Yang vd., CVPR 2024): zorluk katsayısı + entropi toplamı + CCMS/k-medoids. Turnuvadaki `dcus_ppal` bunların hiçbiri değil. Ana uygulamada katsayı formülü doğru (`zorluk_katsayisi(1)=1,2`), sapmalar belgeli.
- **17** `onbellek/<veri>/seed{n}/tur0/best.pt` ve `sonuclar/<veri>/<yöntem>/seed{n}/turN.json` tohum boyutu, epoch, model değişse de yeniden kullanılır; `--yeniden` yalnız argparse'ta tanımlı (`t05` bölüm D).
- **18** `model.train(...)` çağrısında `seed` yok (Ultralytics varsayılanı 0): "tekrar" yalnız veri örneklemesini değiştirir. `imgsz` yok → 640 tam kare; yerel drone verisinde küçük nesneler kaybolur.

### 19 — ORTA · D-RISE normalizasyonu
`t01` bölüm 7: maskeden etkilenmeyen sahte dedektörde ham harita 0,741–1,025 (düz), `izgaraya_indir` sonrası 0,0–1,0. Ekranda gerçek duyarlılıkla ayırt edilemez. Öneri (uygulanmadı): ağırlıkların değişim katsayısı düşükse "model bu bölgeye duyarsız" de ya da sabit ölçek kullan.
Doğru bulunanlar: maske üretimi RISE tanımına uygun (ortalama 0,4996, [0,1], aynı seed aynı maske); harita hedef bölgede tepe yapıyor; yanlış sınıfta benzerlik 0; kırpıntı↔özgün koordinat dönüşümü tutarlı. Benzerliğin IoU×güven olması belgeli ("D-RISE benzeri").

### 20–23 — ORTA
- **20** `dallari_normalize_et` sorgu ve eğitim gradyanlarını dal başına birim norma getiriyor; sonuç η ağırlıklı kosinüs toplamı. Ekranda "TracIn benzeri" denmeli.
- **21** `dogrulama_ayir` `kume_payi(ad) < oran`: aynı videonun komşu kareleri iki kümeye düşer. Kalibratör bu karelerde öğrenildiği için test ECE'si doğrulamadakinden kötü çıkar (arşiv: testte 0,151 → 0,136).
- **22** SAHI: `normal_tahmin` modelin `meta`'sındaki ön küçültmeyi ve imgsz'yi uygular; `sahi_tahmin` özgün çözünürlükten 1024'lük parça kesip imgsz 640'a verir. Tam kareyle eğitilmiş modelde nesneler eğitimdekinden birkaç kat büyük görünür (3840 genişlikte ≈3,75×). Varsayılan yol sınıftan bağımsız IoU-NMS: `t01` bölüm 2'de aynı yerdeki farklı sınıf kutusu silindi. `kare_secim.sahi_karari` aynı ölçek gerekçesiyle SAHI'yi kapatıyor. Dilimleme kapsaması, koordinat geri taşıma ve TP/FP/FN eşlemesi doğru (`t01` bölüm 4–5).
- **23** Arşivde `dogrulama` 576 kare (2026e, 2026d_batch13, 2021b); eğitim 100–200 kare.

### 24–29 — DÜŞÜK
Tabloda özetlendi. Ek: mAP kusursuz tahminde 0,995 verir (Ultralytics `compute_ap` ile birebir aynı: 0,8283 = 0,8283); bu hata değil.

---

## 3. Doğru bulunanlar (çalıştırılarak)

| Konu | Sonuç | Betik |
|---|---|---|
| IoU (`ortak.iou_matrisi`, `drise.iou`) | 1/3 beklenen = 0,3333 | t01 §1 |
| Sınıf başına NMS | beklenen [0,2,3] | t01 §2 |
| mAP50, mAP50-95 | Ultralytics `compute_ap` ile aynı; IoU 0,6 kutu → 0,2985 | t01 §3 |
| Parça konumları | 3840/2160/1280/700 tam kapsama, örtüşme ≥ 133 px | t01 §4 |
| `parca_birlestir` | kesik+tam birleşiyor; yan yana ayrı nesneler korunuyor | t01 §4 |
| ECE / MCE | elle örnek 0,1 / 0,2; sabit 0,9 güven, 0,6 doğruluk → 0,3 | t01 §6 |
| Sıcaklık / Platt / izotonik | T=2,503 (2,5); a,b = 0,498, −0,505 (0,5, −0,5); monoton | t01 §6 |
| TypiClust, k-merkez, PPAL havuzu, rastgele seed (ana uygulama) | tanıma uygun, tekrar üretilebilir | t01 §8 |
| Holm düzeltmesi | elle örnekle aynı | t02 §D |
| Test/havuz ayrımı (arşiv) | ortak dizi 0; test etiketleri kollara aynı | d02 |
| Takip/tamamlama (`video_etiket.py`) | kod okuma: IoU, ara değer, hız tahmini, SSIM hizalama tutarlı; hata görülmedi | — |

---

## 4. Geçmiş deneylerin yöntemsel değerlendirmesi

**"Hiçbir yöntem rastgeleyi geçemedi" — hata mı, gerçek mi?**

1. **xai_yetersiz için: karar verilemez.** Fark (−0,006) rastgele kolun kendi oynaklığının (0,018) üçte biri; tek tekrar. Bulgu 1.
2. **aktif ve aktif_xai için: gerçek ve açıklanabilir.** Üst-k seçim tek videoya yığılıyor (bulgu 3). Bu bir uygulama hatası değil, çeşitliliksiz seçimin video verisindeki bilinen sonucu.
3. **Protokol kazancı bastırıyor.** 100 → 200 karede rastgele bile kazandırmıyor; test başka videolardan. Öğrenme eğrisi bu noktada düz.
4. **al_turnuva sonuçları ayrıca şüpheli:** test üzerinde model seçimi (4), yanlış ProbCover (5), sınıf-karışıklığına indirgenmiş belirsizlik (6), ulaşılamayan anlamlılık (8), 640 tam kare (18). Turnuvanın sonuç dosyaları depoda yoktu; bu maddeler koddan.
5. **`XAI_ARASTIRMA_CIKTI` (A/B/C/D, 50'şer kare, tek tohum):** ilk model 0,555; A 0,542, B 0,592, C 0,553, D 0,564. Tek koşu; kendi `EK_METRIKLER.json` dosyası da "pilot, makaleye konulmamalı" diyor. A/B/C/D'nin hangi yöntem olduğu dosyalardan çıkarılmadı.
6. **`testt3_egitim` (mAP50 0,957):** bulgu 2 nedeniyle karşılaştırma tabanı olarak kullanılamaz.
7. **`deney_100_100_800`, `deney_rastgele_yeni`:** yalnız OKU_BENI/NOTLAR okundu. NOTLAR "rastgele 100, eski XAI 900 aday havuzundan seçilmedi" diyor: iki kolun havuzu farklı, karşılaştırma eşli değil.

**Kod–protokol tutarlılığı:** arşivdeki eğitim işi alanları (parça 1280, örtüşme 0,2, batch 4, patience 0, 15 epoch, başlangıç = baslangic/best.pt) master `al_deney.egit` ile aynı kalıpta; doğrulama ayrımı, kollar ve XAI ayarları farklı sürümden (bulgu 11).

---

## 5. Yetişmeyen / sınanmayan alanlar

- `sahi_is.py`, `sahi_analiz.py`, `tur.py` ve `egitim_gecmisi.py` yalnız aramayla tarandı; satır satır okunmadı.
- `model_etiket.py`, `davranis.py`, `emek.py`, `isciler/kare_secim.py`, `kare_secim_is.py`, `takip_onizleme.py`, `scripts/` okunmadı.
- CALD, Core-Set'in uygulama içi kullanımı ve `akilli_sec` makaleyle karşılaştırılmadı; `makalebuldum.md` ve `mdler/al_literatur/` notları ayrıntılı okunmadı (yalnız docs/literatur 03/04/14/99 arandı).
- DINOv2 (`GoruntuVektoru`, turnuva `_dino_features`) yalnız kod okuma: ağırlık indirmek yasak olduğu için çalıştırılmadı. Okumada hata görülmedi (CLS, ImageNet normalizasyonu, 224×224 en-boy bozan yeniden boyutlama).
- TracIn uçtan uca (gerçek checkpoint dizisi) çalıştırılmadı; yalnız parçaları sınandı.
- Bulgu 7 yalnız `.venv-test` sürümünde sınandı.
- Gerçek GPU eğitimi, 4K kareyle parçalı tahmin ve SAHI'nin gerçek modelde ölçümü yapılmadı.
- Arşivde `deney_100_100_800` CSV'leri ve `XAI_ARASTIRMA_CIKTI` alt klasörleri açılmadı.

## 6. Betikler ve çıktılar

Klasör: `C:\Users\talha\Desktop\etiketleyiciProje\gece_2026-11-25\gecici\denetci_ml\`

| Betik | Çıktı | İçerik |
|---|---|---|
| t01_temel.py | t01_cikti.txt | IoU, NMS, mAP, parça, SAHI, kalibrasyon, D-RISE, seçim, istatistik |
| t02_turnuva_ve_bolme.py | t02_cikti.txt | turnuva ProbCover/TypiClust, `_prob`, kapsama doygunluğu, Holm, pipeline sızıntısı |
| t03_arsiv_bootstrap.py | t03_cikti.txt | arşiv mAP yeniden hesabı, eşli bootstrap |
| t04_model.py (ana / deney) | t04a_cikti.txt, t04b_cikti.txt | gerçek yolov8n ile kanca ve TracIn parçaları |
| t05_kanca.py | t05_cikti.txt | turnuva kancaları, yöntem düzeyinde |
| d01–d03_arsiv_*.py | d03_cikti.txt (d01/d02 konsol) | arşiv özetleri, protokol, seçim dağılımı |
