# Doğrulama 04 — (C) test seti onayı / otomatik eğitim, (D) kararsız birim testi

Bağımsız denetleyici: doğrulayıcı-eğitim. Durum: **TAMAMLANDI**.
Çalışma klasörü: `gece_2026-11-25\gecici\dogrulayici4\` (aşağıdaki bütün betik ve çıktı yolları buna göredir).
Doğrulanan sürümler: `yeni` = 1edab76, `eski_C` = c40fd4e, `eski_D` = 49dda46 (hepsi `git archive` ile temiz dışa aktarım).
Not: çalışma sırasında ana deponun HEAD'i 64eb51e'ye ilerledi; `git diff --stat 1edab76 HEAD` bu raporda sınanan dosyalarda fark göstermiyor.

## Özet hüküm

| Sorun | Hüküm | Kırmızı (eski) | Yeşil (yeni) | Gerileme | Açık kalan |
|---|---|---|---|---|---|
| **C** — test seti onayı sorulmadan eğitim başlatıyor | **GİDERİLDİ** | Onaydan 1,0–2,1 sn sonra izleyici 100 epoch'luk tur başlatıyor | Onay yollarının hiçbirinde eğitim başlamadı; `oto_beklet = "test_onay"` bellekte ve durum.json'da | Yok (bir muhafazakâr sapma, aşağıda) | Bildirim yanlış sekmeyi söylüyor; ölçüm turu çökerse sorulmadan eğitim (eskiden beri var) |
| **D** — kararsız test | **GİDERİLDİ** | 122/200, 14/30, 3/5 düşme | 0/200, 0/30, 0/5 düşme | Yok | Önbellek anahtarı kuramsal olarak bayat kalabilir (koşul dar) |

Gerçek eğitim hiç çalışmadı: 59 senaryo çıktısının hepsinde sahte olmayan işçi çağrısı 0, çocuk süreç 0, loopback dışı ağ denemesi 0 (`c_ozet.py` çıktısı). Geçen tek gerçek süreç, arayüzün `/api/sistem` isteğinden gelen `nvidia-smi`.

## Düzenek

- `dv.py`: kopyadaki uygulamayı aynı süreçte `create_app` + werkzeug `make_server` ile açar, gerçek `izleyici` iş parçacığı çalışır. `subprocess.Popen` süreç içinde sarılır: `backend.isciler.egitim --is` çağrısı `SahteIsci` nesnesine gider (çağrıyı, iş parçacığını, `is.json`'daki epoch/model bilgisini kaydeder; iptal bayrağını görünce `sonuc.json` yazıp kapanır). Loopback dışı `socket.connect` engellenir ve kaydedilir. `VERI_KLASORU_DOSYASI` `vk\` altına yönlendirilir.
- `c_sen.py <kopya> <senaryo>`: her senaryo ayrı süreç, gerçek HTTP istekleri. Çıktı: `cikti\<kopya>_<senaryo>.json` ve `.log`.
- Veri: Pillow ile üretilen 60 (ızgarada 40) küçük kare, `veri\` altında. 60 karede ilk eğitim eşiği 10, tur büyüklüğü 5.

---

## SORUN C

### C1 — yeniden üretim (kırmızı / yeşil)

| Kopya | Onaylanan kare | Onaydan önce 6 sn | Onaydan sonra | Çağrı | `oto_beklet` (bellek / durum.json) |
|---|---|---|---|---|---|
| eski_C | 0 | çağrı yok | **1,98 sn** | izleyici iş parçacığı, tur 1, 100 epoch, yolo11n.pt | yok / yok |
| eski_C | 6 | çağrı yok | **2,03 sn** | aynı | yok / yok |
| yeni | 0 | çağrı yok | 30 sn içinde yok | — | `test_onay` / `test_onay` |
| yeni | 6 | çağrı yok | 30 sn içinde yok | — | `test_onay` / `test_onay` |

Kanıt: `cikti\eski_C_c1_0.json`, `eski_C_c1_6.json`, `yeni_c1_0.json`, `yeni_c1_6.json`. `/api/test_seti` yanıtı yeni kopyada `oto_bekliyor: true` taşıyor.

### C2 — delme denemeleri (yeni kopya)

| # | Yol | Sonuç | Kanıt |
|---|---|---|---|
| 1 | `/api/test_seti` ızgarası: kaynak (etiketli, tum, son) × yerleşim (son, bas, bloklu) × sayı (0, 6, en çok) × tampon (0, 5) = 54 birleşim, her biri taze veri setinde | **eğitim başlamadı** (0/54). 36'sında bekleme kondu; 18'inde koşul zaten sağlanmıyordu (havuzda 0–5 etiketli kare kaldı) | `yeni_izgara.json` |
| 2 | `/api/bolum` (veri bölümü 80/10/10) | **eğitim başlamadı**, bekleme kondu. Eski: 0,95 sn'de başlıyor | `yeni_bolum.json` |
| 3 | Başarılı tur + `plato` beklemesi varken `sifirla` ile test setini değiştirme | **eğitim başlamadı**; plato kalkıyor, yerine `test_onay` konuyor. Eski: 2,06 sn'de başlıyor | `yeni_sifirla_plato.json` |
| 4 | Aynı durum, `/api/bolum` ile | **eğitim başlamadı**. Eski: 2,06 sn | `yeni_bolum_plato.json` |
| 5 | Başarılı tur var, koşul sağlanmıyor; `sifirla` ile test 10 → 0 (kareler havuza dönüp koşulu onay anında sağlıyor) | **eğitim başlamadı**, bekleme kondu. Eski: 2,06 sn | `yeni_sifirla_havuz.json` |
| 6 | Onaydan sonra sunucuyu yeniden başlatma (iki ayrı süreç) | **eğitim başlamadı**; `oto_beklet` durum.json'dan geri yükleniyor, 20 sn çağrı yok | `yeni_yeniden1.json`, `yeni_yeniden2.json` |
| 7 | Veri seti değiştirip geri dönme, aynı seti yeniden seçme | **eğitim başlamadı**; bekleme A setine dönünce duruyor | `yeni_veri_degis.json` |
| 8 | `/api/ayarlar`: oto_egitim kapat-aç, eşik 20/10, tur büyüklüğü, epoch, model, tampon, güvenli mod, oto kabul (13 kayıt) | **eğitim başlamadı**; bekleme hiçbirinde silinmedi | `yeni_ayarlar.json` |
| 9 | `test_orani` değiştirip (onay geri alınır) yeniden onaylama | **eğitim başlamadı** | `yeni_ayarlar.json` |
| 10 | Bekleme sürerken test setini 5 kez yeniden onaylama | **eğitim başlamadı** | `yeni_yeniden_onay.json` |
| 11 | Bekleme sürerken etiket kaydı, boş etiket, kuyruk, info, oto kabul, oto kabul geri al, model etiketle, iptal | **eğitim başlamadı** | `yeni_cesitli.json` |
| 12 | Klasöre 7 `.xml` etiket düşmesi | **eğitim başlamadı**; bekleme `ice_aktarma`ya dönüyor (yine bekleme) | `yeni_xml.json` |
| 13 | Etiketçi anahtarıyla `/api/egit`, `/api/oto_devam`, `/api/test_seti`, `/api/mevcut_model_oneri`, `/api/ayarlar`, `/api/bolum` | **eğitim başlamadı**; hepsi 403 | `yeni_etiketci.json` |
| 14 | Yarış: 200 deneme, her denemede iki eşzamanlı onay isteği + kilitli sıkı `oto_tetik` döngüsü (21,4 milyon tur) + gerçek izleyici | **eğitim başlamadı** (0/200), 200/200 bekleme kondu. Aynı düzenek eski kopyada 200/200 eğitim başlatıyor | `yeni_yaris.json`, `eski_C_yaris.json` |
| 15 | "Eğitmeden etiket öner" (`/api/mevcut_model_oneri`), tur iptal ya da hata ile biterse | **başladı (açık istekle)** yalnız ölçüm turu (0 epoch); sonrasında otomatik eğitim başlamadı (`iptal` / `hata` beklemesi) | `yeni_olcum_iptal_hata.json` |
| 16 | Aynı ölçüm turu yerel çökme koduyla (0xC0000005) biterse | **BAŞLADI (sorulmadan)**: izleyici 0,06 sn içinde tur 2'yi "otomatik, 100 epoch" başlattı; arayüz notu "Güvenli mod açıldı ve eğitim kendiliğinden yeniden başlatıldı" | `yeni_olcum_cokme.json` |
| 17 | oto_egitim kapalıyken onay, sonra Ayarlar'dan açma | **başladı (ayar değişikliğiyle)** 2,06 sn'de; onay anında bekleme konmamıştı. Eski kopyada aynı | `yeni_c3d.json`, `eski_C_c3d.json` |
| 18 | Erken onay (eşik 58, koşul sağlanmıyor), sonra eşiği 20'ye indirme | **başladı (ayar değişikliğiyle)** 2,08 sn'de. Eski kopyada aynı (2,06 sn) | `yeni_esik_dusur.json` |
| 19 | Erken onaydan sonra "doğrudan" yetkili etiketçinin kaydıyla eşiğin dolması | **başladı (koşul onaydan sonra sağlandı, belgelenmiş tasarım)** 1,97 sn'de. "İnceleme" yetkili kayıt başlatmıyor | `yeni_etiketci_esik.json` |

16. satır hakkında: `tur.py` `is_kontrol` çökme kodunda `oto_beklet`'i temizleyip `tur_baslat(manuel=False)` çağırıyor ve ölçüm turu (`dis`) ile gerçek eğitimi ayırmıyor. Kullanıcıya "yeniden eğitim yapılmayacak" denmiş bir iş, çökünce tam eğitime dönüşüyor. Bu yol c40fd4e'de de var (`eski_C_olcum_cokme.json`), 49dda46 ile gelmedi ve "test seti onayı" yolundan geçmiyor; bu yüzden C hükmünü değiştirmiyor, ama sorulmadan eğitim başlatan açık bir yol olarak kalıyor. Yalnız sahte işçinin dönüş koduyla gözlendi.

`oto_beklet = None` atayan yerler (kod okuması + yukarıdaki sınamalar): `tur_baslat(manuel=True)` (açık istek), `/api/oto_devam` (açık istek), `is_kontrol` çökme yolu (16. satır), `test_seti_uygula` içinde yalnız `plato` (ardından `test_onay` konuyor, 3–4. satır).

### C3 — akış ve gerileme

| # | Beklenen | Gözlenen | Kanıt |
|---|---|---|---|
| a | "Otomatik eğitimi sürdür" → izleyici başlatır | 2,08 sn'de, izleyici iş parçacığı, tur kaydı "otomatik", bekleme kalktı | `yeni_c3a.json` |
| b | "Şimdi eğit" → hemen, bekleme kalkar | İstek iş parçacığında anında, tur kaydı "elle", `oto_beklet` yok | `yeni_c3b.json` |
| c | Erken onay, sonra `POST /api/labels` ile eşik dolunca kendiliğinden | 9 etiketliyken 5 sn çağrı yok; 10. etiketten 1,88 sn sonra otomatik tur. Eski: 1,92 sn | `yeni_c3c.json` |
| c2 | Erken onay (test kareleri etiketsiz), test kareleri etiketlenince kendiliğinden | 6. test karesinden 1,97 sn sonra otomatik tur. Eski: 1,97 sn | `yeni_c3c2.json` |
| d | oto_egitim kapalı: bekleme konmaz, bir şey başlamaz | 8 sn çağrı yok, `oto_beklet` yok | `yeni_c3d.json` |
| e | `hata`, `iptal`, `ice_aktarma`, `plato` ezilmez | Dördü de onaydan sonra aynı kaldı, çağrı yok, `oto_bekliyor: false` | `yeni_c3e.json` |
| f | `oto_tetik` eski = yeni | 2688 durumluk ızgarada (oto_egitim, test_onay, test_eksik, havuz, kalan, meşgul, oto_beklet, tur_baslat sonucu) sıfır fark; `test_onay` beklemesinde 0 başlatma | `c3f.py`, `cikti\c3f_eski_C.json`, `c3f_yeni.json` |

Bir sapma (zararsız yönde): bekleme konduktan sonra test seti koşulu bozacak biçimde yeniden onaylanıp (etiketsiz 6 test karesi) sonra o kareler etiketlenirse, koşul ikinci onaydan sonra sağlandığı hâlde otomatik eğitim başlamıyor; `test_onay` beklemesi duruyor. Eski kopyada 1,92 sn'de başlıyordu. Kullanıcı "Otomatik eğitimi sürdür" ile devam edebiliyor. Kanıt: `yeni_bayat_bekleme.json`, `eski_C_bayat_bekleme.json`.

### C4 — Playwright (Edge, headless, sahte işçili sunucu)

Betik: `c_pw.py <kopya> <sec0|sec6|simdi>`. Çıktı: `cikti\pw_<kopya>_<koşu>.json`. Ekran görüntüleri: `gece_2026-11-25\ekran_goruntuleri\duzeltme_dogrulama\c_<kopya>_<koşu>_*.png` (49 dosya).

Önemli düzeltme: `#mdUyari`, `#bEgit`, "Test setini seç" ve "Otomatik eğitimi sürdür" **Eğitim** sekmesinde (`#panel-egitim`, "Aktif öğrenme durumu" bölümü); Model sekmesinde değil. Koşular Eğitim sekmesinde yapıldı.

| Koşu | Eski (c40fd4e) | Yeni (1edab76) |
|---|---|---|
| "Test setini seç" → 0 kare → Onayla | 1,03 sn'de eğitim (izleyici, 100 epoch); arayüz "Tur 1 · Başlatılıyor" | 20 sn eğitim yok; bekleme uyarısı + "Otomatik eğitimi sürdür" görünüyor |
| "Test setini seç" → 6 kare → Onayla | 1,05 sn'de eğitim | 20 sn eğitim yok; uyarı + düğme görünüyor |
| "Otomatik eğitimi sürdür" | — | 1,16–1,52 sn'de eğitim (izleyici), uyarı kalkıyor, ilerleme çubuğu açılıyor |
| "İlk eğitimi başlat" (onaysızken) → pencere → Onayla | 0,84 sn'de, tur "elle" | 0,83 sn'de, tur "elle", `oto_beklet` yok; bildirimde bekleme cümlesi yok ("Tur 1 başladı.") |

Yeni kopyadaki ek gözlemler (`pw_yeni_sec0.json`, `pw_yeni_sec6.json`):
- Bildirim (toast): "Test seti onaylandı: 6 kare. Yanındaki 10 kare tampon olarak kullanılmayacak. Otomatik eğitim, Model sekmesinde sen başlatana kadar bekliyor."
- **Kusur:** bildirim "Model sekmesinde" diyor, ama Model sekmesinde bu konuda hiçbir metin ya da düğme yok (`MODEL_sekmesinde_bekleme_bildirimi`: "otomatik eğitim" ve "bekliyor" geçmiyor, `#mdUyari` görünmüyor; `c_yeni_sec6_5b_model_sekmesi.png`). Uyarı ve düğme Eğitim sekmesinde.
- Uyarı metni: "Test seti onaylandı; otomatik eğitim onayını bekliyor. Etiketli kare sayısı yeterli olduğu için eğitim hemen başlayabilir (100 epoch). Sen başlatana kadar beklenir." Anlaşılır; taşma yok.
- Epoch tutarlılığı: uyarı 100 epoch diyor, ayar `ilk_epoch = 100`. `ilk_epoch` 7 yapılınca uyarı "7 epoch" oldu ve "sürdür" ile başlayan işin epoch'u 7 idi.
- Sayfa yenilenince uyarı duruyor, yenilemede eğitim başlamıyor.
- Okunabilirlik (uygulamanın kendi tema düğmesiyle): koyu modda yazı/zemin kontrastı 14,84, açık modda 16,77; düğme 13,53 / 17,61 (`c_yeni_sec6_8_sayfa_mod_acik.png`, `..._mod_koyu.png`).
- Konsol hatası 0, sayfa hatası 0, dış istek 0 (altı koşunun hepsinde).
- Onaysızken görünen eski uyarı metni hâlâ "Eğitim, test setini onaylayınca başlar." diyor; yeni davranışla çelişiyor (`c_yeni_sec0_1_onaysiz.png`; metin `pw_yeni_sec0.json` ilk adımında).

---

## SORUN D

### D1 — tanı

Dosya sistemi ölçümü (`d1_olc.py`, `cikti\d1_olc.json`, C: NTFS, 2000'er deneme):

| İki yazma arasında | Aynı `st_mtime_ns` |
|---|---|
| hiçbir şey | 1926 / 2000 (%96,3) |
| 4 stat + 4 özet (testteki işe benzer) | 1787 / 2000 (%89,4) |
| 1 ms bekleme | 0 / 2000 |
| 5 ms / 20 ms bekleme | 0 / 2000 |

Nedensellik (`mut_D\testler\test_dv_d1.py`, eski test gövdesi + kayıt; `cikti\d1_kayit.jsonl`, `d1_ozet.txt`; 300'er tekrar):

| Kip | mtime eşit | Düşen | Önbellek isabeti |
|---|---|---|---|
| doğal (49dda46 gövdesi) | 118 | 118 (tam olarak aynı tekrarlar) | 118 isabet = 118 düşme |
| mtime elle eşitlendi | 300 | 300 | 300 |
| mtime +1 sn | 0 | 0 | 0 |

Düşme ile "mtime eşit" birebir örtüşüyor; başka kaynak görülmedi. Ek denetimler: önbellek süslemesi kaldırılınca (utime olmadan) 0/20 düşme (`d4_mut.txt` M8); test tek başına, dosyasıyla ve tam takımda aynı oranda düşüyor (sıra bağımlılığı yok); `tmp_path` her testte farklı olduğu için önbellek anahtarı testler arasında çakışmıyor.

### D2 — tekrar koşuları (`d2_kos.py`, `cikti\d2.csv`; her koşu taze süreç)

| Kapsam | Koşu | 49dda46 düşen | 1edab76 düşen |
|---|---|---|---|
| Test tek başına | 200 | 122 | 0 |
| Dosyasıyla (`test_a2_aktif_model.py`) | 30 | 14 | 0 |
| Tam takım | 5 | 3 | 0 |
| Tam takım, ters dosya sırası | 1 | 2 başarısız + 1 hata + hedef test | 2 başarısız + 1 hata |

Ters sıradaki 2 başarısızlık iki kopyada aynı ve bu işle ilgisiz: `test_v511_model_devam.py::test_job_uses_checkpoint_and_correct_epoch_count[False/True]` (`yama('goruntu_adlari'): 2 farklı nesne var`). Eski kopyada bunlara hedef test de eklendi.

Tam takım, temiz dışa aktarımda (`temiz\` = 1edab76): 5/5 koşuda **454 geçti, 8 atlandı, 32 seçilmedi**. Model dosyalarını kopyaladığım `yeni\` kopyada 460 geçti, 2 atlandı (6 test model dosyası varken çalışıyor).

### D3 — düzeltme bir ürün hatasını gizliyor mu?

Sonuç: **yalnız test sorunu; kuramsal, düşük olasılıklı gerçek risk** (koşul: aynı yol + aynı boyut + aynı `st_mtime_ns` + farklı içerik, aynı sunucu süreci içinde).

Önbellekli `dosya_ozeti` çağrı yerleri: `model_etiket.tahmin_model_durumu` (aktif model ve son başarılı ağırlık), `tur.tur_sonucunu_isle` (biten turun best.pt'si), `aktif._olcum_kopyalarini_birlestir` (ölçüm turu kopyaları). Model kütüphanesi kimliği (`model_kutuphane._ozet_sha`) önbelleksiz, bu riskin dışında.

Kanıt (`d3_kanit.py`, `cikti\d3_kanit.json`):
- Boyut ayırt etmiyor: `D:\testt3\XAI_ARASTIRMA_CIKTI\egitimler\A, B, C, D\weights\best.pt` dördü de 5 480 666 bayt, dört farklı içerik özeti. Aynı mimaride turlar arası boyut aynı kalabiliyor.
- Gerçek boyutta (5,48 MB) aynı yola art arda yazma, NTFS: 40 denemede aynı mtime 0, bayat özet 0. Bu boyutta yazma tek saat adımından uzun sürüyor.
- Kurgu: aynı boyutta iki farklı dosya, aynı mtime, `shutil.copy2` ile aynı hedefe → özet bayat kalıyor. mtime 100 ns farklıysa bayat kalmıyor.
- Uygulamada aynı yola üst üste yazan yer bulamadım: tur klasörleri tur numarasıyla, kütüphane içerik özetiyle adlanıyor; işçi best.pt'yi eğitim sırasında yeniliyor ama sunucu özeti işçi bittikten sonra alıyor.
- `D:` exFAT ve oradaki best.pt değişme zamanlarının hepsi 2 sn'nin katı. Böyle kaba çözünürlüklü bir birimde aynı yola saniyeler içinde aynı boyutlu farklı model yazılırsa önbellek bayat kalabilir. `D:` salt okunur olduğu için orada yazma ölçümü yapılmadı.

### D4 — testin anlamı (`d4_mut.py`, `cikti\d4_mut.txt`; yalnız `mut_D` kopyasında)

| Mutant | Koşu | Düşen |
|---|---|---|
| M0 değişiklik yok (yeni test) | 20 | 0 |
| M1 test: `os.utime` çıkarıldı (= 49dda46) | 20 | 10 |
| M2 test: içerik geri yazılmadı (utime var) | 5 | 5 |
| M3 test: aynı boyutta farklı içerik yazıldı (utime var) | 5 | 5 |
| M4 ürün: önbellek mtime'a bakmıyor | 5 | 5 |
| M5 ürün: özet karşılaştırması hep "aynı" | 5 | 5 |
| M6 ürün: özet karşılaştırması ters | 5 | 5 |
| M7 ürün: içerik yerine yol karşılaştırması | 5 | 5 |
| M8 ürün: önbellek yok + test: utime yok | 20 | 0 |

Test hâlâ "aynı içerikli kopya aynı model sayılır, farklı içerik eski sayılır" sözleşmesini sınıyor; `os.utime` satırı içerik denetimini gevşetmiyor. `mut_D` özgün hâline döndürüldü.

---

## Ana proje bütünlüğü

`calisma\durum.json`, `calisma\ayarlar.json`, `veri_klasoru.json`: başta ve sonda alınan SHA-256 özetleri aynı (`ana_ozet_bas.txt`, `ana_ozet_son.txt`) ve üçü de `yedek_git_disi_20261125\` yedeğiyle bayt düzeyinde aynı. Ana projeye yazmadım; git'te yalnız `show`, `diff`, `log`, `archive`, `status`, `rev-parse` kullandım. Sonda benden kalan süreç ve 5114–5116'da dinleyen yok.

## Açık kalan riskler

1. **Ölçüm turu çökmesi → sorulmadan tam eğitim** (C2 satır 16). Eskiden beri var; `test_onay` beklemesini de aşıyor.
2. **Bildirim yanlış sekmeyi söylüyor** ("Model sekmesinde"; doğrusu Eğitim sekmesi). `tur_baslat`'ın "Model sekmesi > Test setini seç" hata metni de aynı eski adı kullanıyor.
3. **Onaysız uyarı metni** "Eğitim, test setini onaylayınca başlar." yeni davranışla çelişiyor.
4. **Bayat bekleme** (C3 sapma): koşul bozulup yeniden sağlanınca otomatik eğitim kendiliğinden başlamıyor; uyarı metni o sırada "eğitim hemen başlayabilir" demeye devam ediyor.
5. **Ayar değişikliğiyle başlama** (C2 satır 17–18): oto_egitim'i açmak ya da eşiği düşürmek, koşul hazırsa 2 sn içinde eğitim başlatıyor; soru yok. Eski davranışla aynı.
6. **Uyarıdaki epoch sayısı** `ilk_model_var`'a göre seçiliyor, `tur_baslat` ise başlangıç ağırlığının eğitilmiş olup olmamasına göre. Uyumlu bir pipeline/kütüphane modeli varken ilk tur için metin 100, iş 30 epoch gösterebilir. Yalnız kod okuması; sınanmadı.
7. **`dosya_ozeti` önbelleği** (D3): kaba zaman çözünürlüklü birimlerde dar bir koşulda bayat kalabilir.

## Sınanamayanlar

- Gerçek eğitim işçisi ve gerçek çökme (bilerek çalıştırılmadı; çökme yalnız sahte dönüş koduyla).
- `D:` (exFAT) üzerinde yazma/mtime ölçümü (salt okunur).
- `eski_C` ızgarasının tamamı: 2/54 birleşimden sonra süre için durduruldu (ikisi de eğitim başlattı); eski davranış C1, bolum, sıfırla, yarış ve Playwright koşularıyla zaten gösterildi.
- Playwright'ta `yeni sec0` koşusunun sonundaki iptal adımı: ilk sürümde tarayıcı onay penceresi kabul edilmediği için iptal gitmedi (düzenek eksiği, sonraki koşularda düzeltildi; `sec6` ve `simdi` koşularında iptal sonrası 7 sn yeni tur başlamadı).
- 6. maddedeki epoch tutarsızlığı ve çok sınıflı/çok büyük veri setleri.
