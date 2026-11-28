# Doğrulama 01 — KRİTİK ve YÜKSEK bulguların bağımsız yeniden sınanması

Tarih: 2026-11-25 · Ajan: doğrulayıcı · Kapsam: `denetim_01_backend.md`, `denetim_02_frontend.md`, `denetim_03_ml.md`, `denetim_04_test_performans.md` içindeki bütün KRİTİK ve YÜKSEK bulgular (22 adet) + veri kaybıyla ilgili 2 ORTA bulgu.

Kaynak kod değiştirilmedi, hata düzeltilmedi, eğitim başlatılmadı. Bütün betikler ve çıktılar: `gece_2026-11-25\gecici\dogrulayici\`. Backend sınamaları `gecici\uygulama_B` kopyası içe aktarılarak, **gerçek HTTP sunucusuyla** (werkzeug, 127.0.0.1:5104) ve uygulamanın kendi `veri_seti_yukle` yoluyla yapıldı; kopyanın dosyaları ve `veri_klasoru.json` özeti değişmedi (`35b36797…`).

## Önce bilinmesi gereken: kural ihlalim (indirme)

`v_ml_model.py` turnuvanın 28 "hazır" yönteminin hepsini denerken `*_dino` yöntemleri `torch.hub.load('facebookresearch/dinov2', …)` çağırdı ve **internetten indirme yaptı**. "İndirme yok" kuralını istemeden çiğnedim. Oluşan dosyalar (hepsi 25.11.2026 09:59–10:00, öncesinde `hub` klasörü yoktu):

- `C:\Users\talha\.cache\torch\hub\facebookresearch_dinov2_main\` (GitHub'dan depo; içindeki kod çalıştırıldı)
- `C:\Users\talha\.cache\torch\hub\checkpoints\dinov2_vits14_pretrain.pth` (88 MB)
- `C:\Users\talha\.cache\torch\hub\trusted_list` (boş)

Bunları silmedim (yazma iznim yalnız `dogrulayici\` klasörü). Yan etkisi: bundan sonra bu makinede DINOv2 kullanan kod (turnuva `*_dino`, deney dalı) indirme yapmadan çalışır; ML denetçisinin "DINOv2 indirilemediği için çalıştırılmadı" notu artık bu makine için geçerli değil. Silinmesi istenirse yukarıdaki üç yol yeterli.

## Özet tablo

| Kaynak | Başlık | Özgün | Hüküm | Önerilen önem | Betik |
|---|---|---|---|---|---|
| backend 1 | Dosya adının harf büyüklüğüyle sahiplik / test seti koruması atlatma | KRİTİK | **DOĞRULANDI** | KRİTİK | `v_backend.py` B1 |
| backend 2 | CSRF alt dize eşleşmesi, Host denetimi yok | KRİTİK | **DOĞRULANDI** (atlatma); kod çalıştırma zinciri sınanmadı | YÜKSEK | `v_backend.py` B2 |
| backend 3 | "Doğrudan" etiketçi sahipsiz etiketi eziyor | YÜKSEK | **DOĞRULANDI** | YÜKSEK | `v_backend.py` B3 |
| backend 4 | "Otomatik kabulü geri al" elle düzeltilmiş etiketi siliyor | YÜKSEK | **DOĞRULANDI** | YÜKSEK | `v_backend.py` B4 |
| backend 5 | Veri seti değişirken eski DURUM yeni `durum.json`'a yazılıyor | YÜKSEK | **KISMEN** (kilit yok: doğru; gerçek iş parçacıklarıyla bulaşma üretilemedi) | ORTA | `v_backend2.py` B5 |
| frontend B01 | Kayıt yoldayken yapılan düzenleme "Kaydedildi" sayılıp kayboluyor | YÜKSEK | **DOĞRULANDI** | YÜKSEK (tünel etiketçisi); yerelde ORTA | `v_frontend.js` |
| frontend B02 | 640 px önizleme fiilen devre dışı | YÜKSEK | **KISMEN** (hesap doğru; davranış bilinçli tasarım, önizleme yine ilk boyamayı veriyor) | ORTA | `v_frontend.js` |
| ML 1 | Arşiv deneyleri tek tekrar; kazanç ≈ gürültü | KRİTİK | **DOĞRULANDI** (sayılar biraz farklı; iki rastgele kol aynı protokolden değil) | YÜKSEK (araştırma sonucu; ürün hatası değil) | `v_ml_arsiv.py` |
| ML 2 | Pipeline bölmesinde komşu kare sızıntısı | KRİTİK | **DOĞRULANDI** | YÜKSEK | `v_ml_bolme.py` |
| ML 3 | "aktif" kolu tek video ailesine yığılıyor | YÜKSEK | **DOĞRULANDI** (%78–82 yalnız `makale` koşusunda; diğer koşuda %53) | YÜKSEK | `v_ml_arsiv.py` |
| ML 4 | al_turnuva: sınav seti `val` olarak veriliyor | YÜKSEK | **DOĞRULANDI** (kod okuma; eğitim gerektirir) | ORTA | — (`kos.py:67,83,92-94`) |
| ML 5 | al_turnuva `probcover_dino` ProbCover değil | YÜKSEK | **DOĞRULANDI** | ORTA | `v_ml_sentetik.py` §5 |
| ML 6 | al_turnuva entropi/marj sınıf skorlarını toplamına bölüyor | YÜKSEK | **KISMEN** (mekanizma doğru; "neredeyse gürültü" sınanmamış) | ORTA | `v_ml_sentetik.py` §6 |
| ML 7 | al_turnuva kancaları ikinci çağrıda çalışmıyor | YÜKSEK | **DOĞRULANDI** (belirti); kök neden açıklaması doğrulanamadı | ORTA | `v_ml_model.py` §7 |
| ML 8 | al_turnuva: 5 tekrarda Wilcoxon en küçük p = 0,0625 | YÜKSEK | **DOĞRULANDI** | ORTA | `v_ml_sentetik.py` §8 |
| ML 9 | Deney dalı `ozetle`: n=3 bootstrap GA, %24 yanlış pozitif | YÜKSEK | **DOĞRULANDI** (%25; 8 kolda %81, %89 değil) | ORTA | `v_ml_sentetik.py` §9 |
| ML 10 | TracIn girdileri eğitim dağılımında değil | YÜKSEK | **KISMEN** (boş etiket ve kare ezme doğrulandı; etkinin büyüklüğü ölçülmedi; özellik deney dalında ve varsayılan kapalı) | ORTA | `v_ml_model.py` §10 |
| ML 11 | Arşiv deneyleri izlenemiyor | YÜKSEK | **KISMEN** (kod sha farkı doğru; "rastgele kol tekrar üretilemiyor" ve "kayıtlı mAP farklı" yanlış yorum) | ORTA | `v_ml_arsiv.py` |
| test F1 (= backend 6) | Aynı kareye eşzamanlı kayıtta HTTP 500 | YÜKSEK (backend raporunda ORTA) | **KISMEN** (yalnız aynı dosyaya eşzamanlı yazımda) | ORTA | `v_backend.py` F1, `v_backend2.py` F1b |
| test F2 | Test takımı gerçek `calisma/durum.json`'u yeniden yazıyor | YÜKSEK | **DOĞRULANDI** — raporlanandan ağır: tur geçmişi siliniyor | YÜKSEK | `kopya\` + `test_normal.txt` |
| test F3 | Takım sıraya bağımlı | YÜKSEK | **DOĞRULANDI** (bozan dosya bulundu) | ORTA | `test_ters.txt` |
| test F4 | 129 ucun 56'sı birim testlerinde geçmiyor | YÜKSEK | **DOĞRULANDI** (57; statik eşleme) | ORTA | `v_test_kapsam.py` |
| backend 8 (ORTA) | Bozuk `etiketci.json` sessizce sıfırlanıyor | ORTA | **DOĞRULANDI** | ORTA–YÜKSEK | `v_backend3.py` |
| backend 7 (ORTA) | Model ön etiketi var olan etiketi eziyor | ORTA | **DOĞRULANAMADI** (yalnız kod okuma: `exists()` denetimi yok) | ORTA | `v_backend3.py` |

Sayım (22 KRİTİK/YÜKSEK bulgu): **DOĞRULANDI 16 · KISMEN 6 · ÇÜRÜTÜLDÜ 0 · DOĞRULANAMADI 0.** Önemi düşürülen 16, aynı kalan 6 (F2 aynı önemde ama raporlanandan ağır), yükselen 0. Ek 2 ORTA: 1 doğrulandı, 1 doğrulanamadı.

---

## Backend

### backend 1 — Harf büyüklüğüyle koruma atlatma · DOĞRULANDI · KRİTİK kalmalı

Kod raporda gösterildiği gibi (`goruntuler.py:32-40`, `kuyruk.py:60-65`, `servisler/etiketleme.py:49-72`; satırlar kaymamış). Çürütme denemesi: `before_request` kapısında, `find_image`'da ya da `label_path`'te adı kanonikleştiren bir katman yok.

Gerçek sunucuda, `veri_seti_yukle` ile yüklenmiş veri setinde, tünel başlıklı "doğrudan" etiketçi:

| İstek | Sonuç |
|---|---|
| `POST /api/labels/a.png`, `POST /api/labels/test.png` | 403, 403 |
| `GET /api/labels/TEST.PNG` | 200, test karesinin kutuları, `rol: "havuz"` |
| `POST /api/labels/A.PNG {"boxes": []}` | 200, `a.txt` boşaldı |
| `POST /api/labels/Test.png {"boxes": []}` | 200, `test.txt` boşaldı |

Diskte dosya adları `A.txt` / `Test.txt` oldu, sahiplik tablosuna `A.PNG` ve `Test.png` kayıtları eklendi, yedek yok.

Kapsam notları: (a) yalnız Windows gibi harfe duyarsız dosya sisteminde geçerli; proje Windows'ta çalışıyor. (b) Yazma yalnız "doğrudan" yetkide; "inceleme" yetkili etiketçi test karesinin kutularını **okuyabildi** (200), yazımı ayrı inceleme dosyasına gidiyor. (c) Saldırganın geçerli bir etiketçi anahtarı olmalı.

### backend 2 — CSRF / Host · DOĞRULANDI (atlatma) · önerim YÜKSEK

`yetki.py:47-51` raporda yazdığı gibi. Gerçek soket üzerinden:

| İstek (127.0.0.1'den, vekil başlığı yok) | Sonuç |
|---|---|
| `Origin: http://evil.example`, `text/plain` | 403 |
| `Origin: null` | 403 |
| `Origin: http://localhost.evil.example`, `text/plain` | 200, etiket silindi |
| HTML formunun üretebileceği gövde `{"boxes":[],"x":"=y"}`, `text/plain` | 200, etiket silindi |
| `POST /api/siniflar/ekle`, `Origin: http://127.0.0.1.evil.example:5000` | 200, `classes.txt`'ye sınıf eklendi |
| `POST /api/etiketci_ekle`, `Referer: http://evil.example/x?localhost` | 200, yanıtta anahtar |
| `GET /api/yollar`, `Host: evil.example:5104` (içinde localhost bile yok) | 200 |

Sınamadıklarım: gerçek tarayıcıda DNS rebinding ve `.pt` yüklemeyle kod çalıştırma zinciri (denetçi de çalıştırmamış). Önemi düşürme gerekçem: saldırı, yöneticinin program açıkken bu uygulamayı hedefleyen bir sayfayı açmasını gerektiriyor; yanıt okumak (anahtar çalmak) ayrıca rebinding istiyor; güncel Chromium sürümleri genel sayfadan yerel adrese yapılan isteklerde izin soruyor (bunu burada sınamadım, bilgi olarak yazıyorum; form gönderimiyle üst düzey gezinme bu korumanın dışında kalabilir). Kod çalıştırma zinciri uçtan uca gösterilirse KRİTİK'e döner.

### backend 3 — Sahipsiz etiketi ezme · DOĞRULANDI · YÜKSEK

Önceden `a.txt` bulunan (sahip kaydı olmayan) veri setinde "doğrudan" etiketçinin listesi `["b.png","c.png"]`; yine de `GET /api/labels/a.png` → 200 (2 kutu), `POST … {"boxes": []}` → 200, dosya boşaldı, sahip etiketçi oldu. Koşul: etiketçiye "doğrudan" yetki verilmiş olmalı ve adresi elle çağırmalı. (Betiğimdeki "inceleme" satırı, önceki adımda sahiplik değiştiği için bu bulgu açısından anlamsız; değerlendirmeye almadım.)

### backend 4 — Oto kabul geri al · DOĞRULANDI · YÜKSEK

`oto_kabul_kareler=["a.png","b.png"]`; yönetici `a.png`'yi farklı kutuyla kaydetti (200). Kare listede kaldı; `POST /api/oto_kabul_geri` → `sayi: 2`, `a.txt` ve `b.txt` silindi, yedek yok. `oto_kabul_kareler`'i kayıtta temizleyen başka kod aradım: yalnız `video_etiket.py:193`. Sınır: listeyi gerçek `/api/oto_kabul` ile değil elle doldurdum (tahmin klasörü gerekir); kayıt ve geri alma gerçek uçlardan.

### backend 5 — Veri seti yarışı · KISMEN · önerim ORTA

Doğru olan: `veri_seti_yukle` ve `/api/veri_seti/sec` `st.KILIT` almıyor; `CFG.update` ile `DURUM.clear` arasında pencere var (`veri_seti.py:79-93`). Denetçinin kanıtı, pencereye elle yerleştirilmiş bir `durum_yaz()` çağrısı (kendisi de belirtmiş).

Kanca kullanmadan denedim: arka planda izleyicinin gerçek adımı (`with st.KILIT: test_seti_kontrol()`) çalışırken taze A veri setinden olgun B'ye geçiş. 1 ms aralıkla 40 deneme (15'i aşağıdaki geçici dosya çakışmasıyla düştü, 25 geçerli) + gerçek 2 sn aralıkla 25 deneme: **B'nin tur geçmişi hiç bozulmadı.** Ayrıca izleyici `durum_yaz`'ı koşulsuz değil, yalnız bir iş bittiğinde / test seti yeniden seçildiğinde çağırıyor ve GPU meşgulken veri seti değiştirilemiyor. Sonuç: tasarım kusuru gerçek, veri kaybı ancak çok dar bir zamanlamayla; "DOĞRULANDI" etiketi bir benzetime dayanıyor.

Aynı kilitsizliğin gerçekten gözlediğim sonucu: geçiş sırasında `durum_yaz` çakışınca `veri_seti_yukle` `PermissionError` ile düşüyor (40 denemenin 15'i) — bu F1 / backend 6 ile aynı kök neden.

### test F1 = backend 6 — Eşzamanlı kayıtta HTTP 500 · KISMEN · önerim ORTA

Aynı bulgu iki raporda iki ayrı önemle sayılmış (backend: ORTA, 360'ta 46; test: YÜKSEK, 240'ta 78). Benim ölçümüm: 6 istemci × 60 kayıt, **aynı kare** → 360'ta 81 HTTP 500 (%22,5); dosya içeriği sağlam, artık `.tmp` yok. Oran koşudan koşuya değişiyor (%13–33).

Çürütme denemesi: **farklı karelere** yazan 6 yönetici sekmesi → 360/360 başarılı; 6 farklı etiketçi, 6 farklı kare → 360/360 başarılı, `etiketci.json` geçerli. Tek istemci ardışık 100 kayıt → 0 hata. Yani hata yalnız aynı dosyaya aynı anda yazılınca oluşuyor; etiketçiler arasında rezervasyon bunu engelliyor. Gerçek tetikleyiciler: aynı kareyi iki sekmede açan yönetici, frontend B05 (hızlı D,D aynı kareyi iki kez POST ediyor) ve izleyici ile istek aynı anda `durum.json` yazarsa. Veri bozulmuyor, istek reddediliyor → ORTA.

### backend 8 (ORTA) — Bozuk `etiketci.json` · DOĞRULANDI

Yarıya kesilen dosyadan açılış: 0 etiketçi, 0 sahip, uyarı yok, eski anahtar geçersiz. İlk `ekle()` sonrası diskte 1 etiketçi, 0 sahip; klasörde yedek yok. Sahiplik tablosu boşalınca backend 3 bütün etiketler için geçerli olur; bu yüzden ORTA'nın üst sınırında.

### backend 7 (ORTA) — Model ön etiketi · DOĞRULANAMADI

Yalnız `model_etiketi_yaz` gövdesinde `exists()` denetimi olmadığını okudum; tahmin klasörü kurup çalıştırmadım.

---

## Frontend

### B01 — Kayıt yoldayken düzenleme · DOĞRULANDI · YÜKSEK

`index.html:1458-1480` raporda yazdığı gibi; `save()` içinde kilit / devre dışı bırakma yok. `index.html`'den alınan gerçek `save()` gövdesiyle:

```
[kutu ekle, kayıt 150 ms] sunucuya giden kutu=2 | ekrandaki kutu=3 | S.dirty=false | "Kaydedildi"
[kutu sil,  kayıt 150 ms] sunucuya giden kutu=2 | ekrandaki kutu=1 | S.dirty=false | "Kaydedildi"
[kayıt 5 ms, düzenleme 20 ms sonra]              S.dirty=true (kayıp yok)
```

Kayıp, düzenleme istek dönmeden yapılır ve sonrasında başka düzenleme yapılmazsa oluşuyor. Yerelde pencere birkaç ms; tünelden bağlanan etiketçide yüzlerce ms (Ctrl+S ardından tek tuşla silme / ok tuşuyla kaydırma yeter). Sınır: sahte ağ ve sahte DOM; gerçek tarayıcıda sınanmadı.

### B02 — Önizleme · KISMEN · önerim ORTA

Hesap doğru: eşik 1,25, sığdırma çarpanı 0,97; 16:9 önizlemede tuval 825×464 css px'ten büyükse özgün dosya hemen isteniyor (846×700 → 1,28; 700×500 → 1,06 inmez). `ONIZLEME_KENAR = 640` (denetçinin emin olmadığı nokta doğru). Kare değişince bekleyen indirme iptal edilmiyor.

Abartılı bulduğum: bu bir kaza değil, kodun yorumunda (`index.html:1648-1650`, v5.6) açıkça yazan tasarım — önizleme önce gösterilir, özgün dosya arkadan gelir. Önizleme "devre dışı" değil; ilk boyamayı hâlâ o sağlıyor ve özgün dosya `max_age=3600` ile önbelleğe alınıyor. Geriye kalan gerçek sorun: tünel etiketçisinde bant genişliği tasarrufunun kaybolması ve iptal edilmeyen indirmeler. Gerçek istek sayısı tarayıcıda ölçülmedi.

---

## ML

### ML 1 — Tek tekrar, kazanç ≈ gürültü · DOĞRULANDI · önerim YÜKSEK

Arşivden okuduğum: iki koşuda `tekrar = 1`, seed 42, aynı tohum, havuz ve test; test karelerinin 319/486'sı (%66) `2024_frame`; havuz–test ortak dizi yok.

Kendi mAP uygulamamla (101 nokta, `test_tahmin.json` + `labels`) yeniden hesap, **arşivde kayıtlı değerlerle 4 basamak aynı** çıktı:

| | başlangıç | rastgele | aktif | xai_yetersiz | aktif_xai |
|---|---:|---:|---:|---:|---:|
| xai_v3_kisa | 0,4639 | 0,4581 | 0,4271 | 0,4530 | 0,4276 |
| makale | 0,4639 | 0,4740 | 0,4356 | 0,4710 | 0,4339 |

Düzeltmeler: rapordaki tablo master'ın ölçüm koduyla hesaplanmış değerler (hepsi ≈0,008 yüksek). Kayıtlı / bağımsız değerlerle: +100 rastgele karenin kazancı **−0,006 ve +0,010** (rapor: −0,004 / +0,015); iki rastgele kol arası fark **0,016** (rapor: 0,018). xai_yetersiz − rastgele: −0,005 ve −0,003; kare-bootstrap GA [−0,013, +0,003] ve [−0,015, +0,008] — sıfırı içeriyor. Sonuç değişmiyor.

Raporda olmayan önemli ayrıntı: iki rastgele kol **aynı protokolden çekilmemiş**. `xai_v3_kisa` koşusunda bütün kollar 500 karelik `ortak_aday_panel` içinden seçmiş (100/100); `makale` koşusunda bütün havuzdan (panelde 23/100 ≈ şans). `al_deney.py` de iki koşu arasında farklı. Yani 0,016 "saf gürültü" değil, seçim havuzu + kod farkı + eğitim gürültüsünün toplamı; yine de tek tekrarlı bir deneyin ayırt edemeyeceği büyüklüğü gösteriyor. Dizi-bootstrap'ta rastgele(k2) − rastgele(k1) GA [−0,022, +0,036].

Önem: uygulama hatası değil, deney sonucunun yorumuyla ilgili; veri kaybı ya da yanlış ürün davranışı yok → YÜKSEK.

### ML 2 — Pipeline bölmesi · DOĞRULANDI · önerim YÜKSEK

`hazirlama_raporu.json`: `shuffle: true`, 914/114/114. Test karelerinin 113'ünün aynı dizide eğitim karesi var; en yakın eğitim karesine uzaklık ortanca **8 kare** (çeyrekler 5,5 / 8 / 13,5), dizinin ardışık örnek adımı ortanca 8; doğrulama için ortanca 7. Gerçek `bolme_yap` sentetik iki videoda da aynı sonucu veriyor (ortanca 6 = adım), `veri_sizintisi_kontrol` boş dönüyor. `egitim_raporu.txt`: mAP50 0,9566, mAP50-95 0,6533.

Abartılı bulduğum: "aynı veriyle zamansal ayrık testte 0,47" kıyası farklı veri setleri arasında (testt3 ↔ teknofest_birlesik); şişkinliğin büyüklüğünü göstermez. Ölçüm yanıltıcı ama veri kaybı yok; `shuffle` kapatılabiliyor → YÜKSEK.

### ML 3 — "aktif" kolu yığılıyor · DOĞRULANDI · YÜKSEK

`makale` koşusu: aktif → 2021a 46 + 2021 32 = %78 (aktif_xai %82); havuzda bu iki dizinin payı %25. Havuz sırasında ardışık çift: aktif 36, rastgele 2. Kutu: aktif 1127 / 886, rastgele 469 / 569. aktif − rastgele: −0,031 ve −0,039; kare ve dizi bootstrap aralıkları sıfırı dışlıyor.
Düzeltme: "%78–82" yalnız `makale` koşusu; `xai_v3_kisa`'da aktif kolunda 2021a + 2021 = %53 (en büyük iki dizi 2021a + 2025b = %68).

### ML 4–8 — al_turnuva · ortak not

`al_turnuva/` **hiç koşturulmamış**: `sonuclar/` ve `onbellek/` klasörleri yok, klasör git'te izlenmiyor, `hafiza/05-denenen-yontemler.md` de "hiçbir aşama koşturulmadı" diyor. Bu beş bulgu geçmiş hiçbir sonucu geçersiz kılmıyor; turnuva koşturulmadan önce düzeltilmesi gereken gizli kusurlar. Bu yüzden beşi için de önerim ORTA. ML raporunun 4. bölümündeki "al_turnuva sonuçları ayrıca şüpheli" cümlesi var olmayan sonuçlara atıf yapıyor.

- **ML 4 · DOĞRULANDI (kod okuma).** `kos.py:67` `_yaml_dataset(..., files, dataset['sinav'])` → `val` = sınav; `:83` `best.pt`; `:92-94` aynı sınav üzerinde `val`. Çalıştırmak eğitim gerektirir.
- **ML 5 · DOĞRULANDI.** Kendi verimle dört küme yapısı: [120,12,12,12,12] → [20,0,0,0,0]; [60,40,30,20,10] → [20,0,0,0,0]; [200,8,8,8] → [20,0,0,0]; eşit beş kümede [0,11,9,0,0]. Ortanca yarıçaplı top havuzun %50'sini kapsıyor. Örtülenleri düşen açgözlü sürüm aynı veride bütün kümelere dağılıyor.
- **ML 6 · KISMEN.** Mekanizma doğru: [0,06; 0,002], [0,30; 0,01] ve [0,60; 0,02] aynı entropiyi (0,143) veriyor; `_bel` iki karede 0,1425 = 0,1425. "2 sınıfta neredeyse gürültü" ise gösterilmemiş: ölçü iki sınıf skorunun oranına bağlı, sentetik 5000 kutuda güvenle Spearman −0,69, "öteki sınıf" skoruyla +0,68, nesne var/yok entropisiyle −0,14. Gerçek modelde davranışı ölçülmedi.
- **ML 7 · DOĞRULANDI (belirti).** Gerçek `Baglam` sınıfı, yolov8n, Ultralytics 8.4.218: `tahminler()` → `ozellik('yolo')` `IndexError`; ters sırada `RuntimeError`. 28 "hazır" yöntemin tamamını denedim: **21 çalıştı, 7 hata** (badge_yaklasik, cluster_margin, bilgi_yogunlugu, cevirme_tutarliligi, olcek_tutarliligi, tta_bald, compas). Rapor "12 yöntemin 7'si" diyor; doğru oran 28'de 7. Kök neden açıklamasını ("kanca yalnız ilk çağrıda çalışır") doğrulayamadım: aynı katmana art arda üç `predict`'te kanca üçünde de tetiklendi; hata ikinci ve farklı türde bir kanca takılınca çıkıyor. Hata gürültülü, sessiz yanlış sonuç yok.
- **ML 8 · DOĞRULANDI.** Wilcoxon en küçük iki yönlü p: n=3 → 0,25; n=5 → 0,0625; n=6 → 0,031. Ön ayarlarda en çok 5 tekrar. Holm, 27 yöntem, hepsi 0,0625 → 1,0. Sahte tekrar: 5 tohum × 3 tur bağımsız çift sayılınca H0 altında p<0,05 oranı 0,25 (4000 benzetim).

### ML 9 — Deney dalı `ozetle` · DOĞRULANDI · önerim ORTA

Dalın gerçek `ozetle` işleviyle, H0 altında: n=3 → tek kolda yanlış karar **0,250** (rapor 0,237; kuram: GA = [min, maks], üç fark aynı işaretliyse 2·(1/2)³ = 0,25), n=5 → 0,145. 8 kolda en az bir yanlış karar **0,81** (rapor 0,89; kollar aynı rastgele tabanını paylaştığı için bağımsız değil, bağımsız olsaydı 0,90). Önem: arşivdeki bütün koşular `tekrar = 1`, o durumda GA `None` ve yorum her zaman "ayırt edilemedi"; bu kusur henüz hiçbir sonucu etkilememiş ve master'da değil. Master `ozetle` (ML 13) aynı veride 0,076.

### ML 10 — TracIn · KISMEN · önerim ORTA

Doğruladıklarım (deney dalı kodu): boş etiketli sorguda kutu dalı gradyan normu 0,000000, sınıf dalı 347,3; normalizasyon sonrası (0, 1). `batch_yap` 810×1080 kareyi 640×640'a eziyor (en-boy oranı korunmuyor). `predict` çağrısında `imgsz` yok.
Doğrulamadıklarım: bunun "destekleyen / karşı kare" sıralamasını ne kadar bozduğu (gerçek checkpoint dizisi gerekir). Önem: özellik deney dalında, `etki_tahmini` ayarı açık değilse hiç çalışmıyor, çıktı yalnız bilgi amaçlı.

### ML 11 — Arşiv izlenebilirliği · KISMEN · önerim ORTA

Doğru: arşiv `al_deney.py` özeti `7da8ba40…`, master `b566ff0b…`, dal `bc35d88b…`; `xai_secim.py`, `makale` ön ayarı master'da ve dalda yok. İki koşu arasında `al_deney.py`, `drise.py`, `xai_secim.py` de farklı.

Yanlış yorumlanan iki kanıt:
1. "Aynı seed'le rastgele kol yalnız 5/100 ortak → tekrar üretilemiyor": iki koşu farklı havuzdan seçiyor (500'lük panel ↔ bütün havuz, ML 1'e bakınız). 5/100 beklenen sonuç (şans ≈ 3,8); tekrar üretilemezlik kanıtı değil.
2. "Kayıtlı mAP master'la yeniden hesapta +0,006…0,010 farklı": bağımsız uygulamam kayıtlı değerleri 4 basamağa kadar yeniden üretiyor. Fark arşivde değil, master'ın ölçüm kodunda. Master'ın ölçümünün neden ≈0,008 yüksek verdiği ayrıca incelenmeli (bakmadım).

---

## Test ve performans

### F2 — Testler gerçek `calisma/durum.json`'u yazıyor · DOĞRULANDI · YÜKSEK (raporlanandan ağır)

Kod kopyasının bir kopyasında (`dogrulayici\kopya`) `calisma/durum.json`'a tur geçmişi içeren işaretli bir dosya koyup varsayılan takımı çalıştırdım (436 geçti, 1 düştü — düşen test kopyada `docs/` olmamasından). Koşudan sonra dosya:

```
{"turlar": [], "sonraki_tur": 1, "test": [], "tampon": [], "test_surum": 2}
```

**İşaretli tur geçmişi silindi.** Denetçi "şu anki dosyada kayıp yok (turlar: [])" demiş; bunun nedeni onun dosyasının zaten boş olması. `<proje>/calisma` altında gerçek tur geçmişi olan bir kurulumda `pytest` çalıştırmak onu siler. `veri_klasoru.json` değişmedi. Kaynak: `test_sinif_yonetimi.py:21-37` gerçek `veri_seti_yukle` çağırıyor, izleyici başlıyor, fixture yalnız `CFG`'yi geri alıyor.

### F3 — Sıra bağımlılığı · DOĞRULANDI · önerim ORTA

Dosyalar ters sırada: aynı üç test bozuldu (`test_v511_model_devam` ×2 düştü, `test_v515_hata_taramasi::test_bayat_secim…` hata), ileti aynı `LookupError: yama('goruntu_adlari'): 2 farklı nesne var`. İkisi tek başına 33/33 geçiyor. Denetçinin bulamadığı bozan dosya: **`test_v58_web_egitim.py`** — bu dosya önce çalışınca üç test bozuluyor; denediğim diğer beş dosyayla bozulmuyor. Hangi satırın bıraktığını aramadım. Önem: varsayılan sırada takım geçiyor; ürün davranışını etkilemiyor.

### F4 — Test kapsamı · DOĞRULANDI (statik) · önerim ORTA

Kendi regex eşlememle: 129 uç dekoratörü, **57**'sinin adresi `testler/test_*.py` içinde geçmiyor (rapor: 56), 55'i e2e'de de yok. Raporun saydığı 12 örnek ucun hepsi tanımlı ve hiçbiri birim testlerinde geçmiyor (yalnız pytest'in toplamadığı `duman_testi.py`'de). Bu bir kusur değil risk ölçüsü ve metin eşlemesi; satır kapsamı ölçülmedi. Not: backend 4'teki `oto_kabul_geri` tam da bu testsiz uçlardan.

---

## Raporlar arası çelişkiler ve birleştirilmesi gerekenler

1. **backend 6 = test F1.** Aynı kök neden (`metin_yaz` geçici adı), iki ayrı bulgu, iki ayrı önem (ORTA / YÜKSEK), üç ayrı oran (%13 / %33 / benim %23). Tek bulgu, ORTA. Frontend **B05** (hızlı D,D aynı kareyi iki kez POST ediyor) bunun gerçek tetikleyicisi; backend 5'teki gözlenen `PermissionError` de aynı kökten.
2. **ML 11 ↔ ML 1.** ML 11 "rastgele kol seed ile tekrar üretilemiyor" derken ML 1 iki rastgele kolu "aynı tohum, saf gürültü" sayıyor. İkisi de iki koşunun farklı seçim havuzu kullandığını gözden kaçırmış.
3. **ML raporu ↔ arşiv.** ML 1 tablosundaki mAP değerleri master ölçümüyle; arşivdeki kayıtlı değerler bağımsız hesapla tutuyor. Raporda hangi değerlerin kullanılacağı netleştirilmeli.
4. **ML 2 ve ML 21** aynı kök: video karelerinin kare düzeyinde ayrılması (pipeline bölmesi ve uygulamanın doğrulama ayrımı). Tek başlık altında toplanabilir.
5. **ML 9 ve ML 13** aynı işlevin (`ozetle`) dal ve master sürümleri.
6. **backend 1, 3, 8** aynı korumanın (sahiplik denetimi) üç ayrı açığı; kök nedenleri farklı ama düzeltme tek yerde (`etiketci_kare_kontrol` + kanonik ad). **backend 2, 10, 11** tek saldırı zincirinin halkaları.
7. **test F8** (CSRF, eşzamanlı kayıt, yol geçişi testsiz) **F4**'ün alt kümesi.
8. **frontend B02 ↔ test F19.** Çelişki yok ama birlikte okunmalı: F19 önizleme önbelleğinin çalıştığını ölçmüş; B02'ye göre tipik masaüstünde her karede ayrıca özgün dosya da iniyor, F19'un gezinme ölçümü bunu içermiyor.

## Çürütülen / abartılı bulunanlar

Tümüyle çürütülen bulgu yok. Abartılı ya da koşullu bulunanlar:

- **backend 5** — veri kaybı yalnız yerleştirilmiş kancayla gösterilmiş; gerçek iş parçacıklarıyla 50 geçerli denemede 0. YÜKSEK → ORTA.
- **test F1** — "kayıtların %32,5'i" yalnız aynı dosyaya eşzamanlı yazımda; farklı karelerde 720 istekte 0 hata. YÜKSEK → ORTA.
- **frontend B02** — "fiilen devre dışı" değil; belgelenmiş tasarım tercihi. YÜKSEK → ORTA.
- **backend 2** — atlatma kesin; KRİTİK etiketi çalıştırılmamış kod çalıştırma zincirine dayanıyor. KRİTİK → YÜKSEK.
- **ML 1, ML 2** — bulgular doğru; uygulama kusuru değil ölçüm / deney yorumu. KRİTİK → YÜKSEK. ML 2'deki 0,47 kıyası farklı veri setleri arasında.
- **ML 4–8** — turnuva hiç koşturulmamış; etkilenen sonuç yok. YÜKSEK → ORTA.
- **ML 6** — "neredeyse gürültü" gösterilmemiş.
- **ML 7** — "12'de 7" yerine 28 hazır yöntemde 7; kök neden açıklaması tutmuyor.
- **ML 9** — 8 kolda %89 değil %81; henüz hiçbir sonucu etkilememiş. YÜKSEK → ORTA.
- **ML 10** — deney dalında, varsayılan kapalı özellik. YÜKSEK → ORTA.
- **ML 11** — iki kanıtı yanlış yorum (yukarıda). YÜKSEK → ORTA.
- **test F3, F4** — doğru ama ürün davranışını etkilemiyor. YÜKSEK → ORTA.

Raporlanandan **ağır** çıkan: **test F2** (tur geçmişi siliniyor).

## Doğrulanamayanlar ve sınanmayanlar

- backend 2: gerçek tarayıcıda DNS rebinding; `.pt` yüklemeyle kod çalıştırma zinciri; tarayıcının yerel ağ izni davranışı.
- backend 4: `oto_kabul_kareler` listesinin gerçek `/api/oto_kabul` ile oluşması (liste elle dolduruldu).
- backend 7: model ön etiketinin ezmesi (yalnız kod okuma).
- frontend B01, B02: gerçek tarayıcı ve gerçek ağ gecikmesiyle; B02'de gerçek istek sayısı.
- ML 4: test setinde model seçiminin mAP'i ne kadar şişirdiği (eğitim gerekir).
- ML 6: gerçek modelde ölçünün sıralama gücü.
- ML 7: eğitim ortamındaki Ultralytics sürümünde davranış; kök neden.
- ML 10: sıralamanın gerçek checkpoint dizisiyle ne kadar bozulduğu.
- ML 11: master ölçüm kodunun neden ≈0,008 yüksek verdiği.
- test F3: `test_v58_web_egitim.py` içinde durumu bırakan satır.
- Dört raporun ORTA ve DÜŞÜK bulguları (backend 7 ve 8 dışında) bu turda sınanmadı.

## Betikler ve çıktılar

Klasör: `C:\Users\talha\Desktop\etiketleyiciProje\gece_2026-11-25\gecici\dogrulayici\`

| Betik | Çıktı | İçerik |
|---|---|---|
| `v_backend.py` | `v_backend_cikti.txt`, `v_backend_sonuc.json` | backend 1–4, F1 (gerçek HTTP) |
| `v_backend2.py` | `v_backend2_sonuc.json` | F1b (farklı kareler), backend 5 (gerçek iş parçacıkları) |
| `v_backend3.py` | `v_backend3_cikti.txt` | backend 8, 7 |
| `v_frontend.js` | `v_frontend_cikti.txt` | B01, B02 (Node, gerçek `save()` gövdesi) |
| `v_ml_arsiv.py` | `v_ml_arsiv_cikti.txt` | ML 1, 3, 11 (D:\ yalnız okundu; bağımsız mAP + bootstrap) |
| `v_ml_bolme.py` | `v_ml_bolme_cikti.txt` | ML 2 |
| `v_ml_sentetik.py` | `v_ml_sentetik_cikti.txt` | ML 5, 6, 8, 9 (+13) |
| `v_ml_model.py` | `v_ml_model_cikti.txt` | ML 7, 10 (yolov8n, CPU) — indirmeyi tetikleyen betik |
| `v_test_kapsam.py` | `v_test_kapsam_cikti.txt` | F4 |
| `kopya\` | `test_normal.txt`, `test_ters.txt` | F2, F3 (kod kopyasının kopyasında pytest) |

Çalıştırma (proje üst klasöründen): `$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; .\.venv-test\Scripts\python.exe .\gece_2026-11-25\gecici\dogrulayici\<betik>`. `v_ml_sentetik.py` ve `v_ml_model.py` ana proje ve deney dalı yollarını (ve model dosyasını) bağımsız değişken olarak alır.
