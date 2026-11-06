# D1 — Düğmeler

## 1. Ne yapıldı

5101 portunda yalnız geçici veri kopyasıyla 9 ana sekme ve 3 bağımsız sayfa gezildi. Görünür, etkin düğmeler tıklandı; gizli ve devre dışı düğmeler envantere alındı. Tarayıcıdan çıkan mutasyon istekleri engellendi. Veri taşıma iletişim kutusunda iptal ve engellenmiş onay yolları ayrıca denendi.

| Sayfa | Düğme sayısı | Envanter (kimlik veya görünen ad) |
| --- | ---: | --- |
| Etiketleme | 14 | `oneriModelYenile`, `bKlasor`, `sinifYonet`, sınıf seçimleri ve kapatma düğmeleri, `nedenAc`, `isiHesapla` |
| Video | 15 | `vmImagesSec`, `vmLabelsSec`, `vmLabelsTemizle`, `vmVeriUygula`, `vmVideoYukle`, `vmVideoYolAc`, `vmGoster`, `vmIptal`, `vmEtiketCikar`, `ydOlustur`, `ac`, `tBol`, `tKare`, `baslat`, `iptal` |
| Kare Çıkarma | 24 | Çeşitli seç, Kareleri grupla, Bulanık ele, Bulanıklığı artır, Tekrar at, İki kareyi karşılaştır, Eşit pencere, Videoyu pencerelere böl, Akıllı seç, Ağırlıkları değiştir, Çelişenler, Bir kutuyu gizle, Az sınıf, Tipik seç, Kapsama seç, PPAL seç, `kcSekme-keskinlik`, `kcSekme-dhash`, `kcSekme-esit`, `kcSekme-cesitli`, `kcSekme-akilli`, `kcSekme-celiski`, `kcSekme-sahi`, `ksIptal` |
| Model | 11 | Yardım, `istYenile`, `miaVeri`, Kullanılıyor, dört İndir, Kullan, `disGpuOner`, `disEkle` |
| SAHI | 12 | Yardım, `sahiModelSec`, `sahiAktifModel`, `sahiDosyaSec`, `sahiKlasorSec`, `sahiOnerilen`, `sahiVarsayilan`, `sahiEtiketSec`, `sahiCalistir`, `sahiIptal`, `sahiOnceki`, `sahiSonraki` |
| Eğitim | 16 | `esYenile`, `historyImport`, `dbKarsilastir`, `cozUygula`, `epBaslat`, `epIptal`, `bEgit`, `bMevcutOneri`, `bIptal`, `bAyar`, Test setini seç, 80/10/10, 70/15/15, Özel, Uygula, değiştir |
| Raporlar | 1 | Yardım |
| Kılavuz sekmesi | 1 | Yardım |
| Ayarlar | 11 | Yardım, `duzenAc`, `avkKokSec`, `avkImagesSec`, `avkLabelsSec`, `avkTekSec`, `avkUygula`, `resimYukleBtn`, `ayarAyarlarAc2`, `dsSaglikBtn`, `ekipEkle` |
| `/kilavuz` | 15 | `sTemiz`, `sHam`, 13 Kopyala |
| `/video-araclari` | 5 | `ac`, `tBol`, `tKare`, `baslat`, `iptal` |
| `/al-lab` | 11 | `sekme-rastgele`, `sekme-belirsizlik`, `sekme-coreset`, `sekme-typiclust`, `sekme-probcover`, `sekme-ppal`, `tohumDegistir`, `csIleri`, `csHepsi`, `csSifirla`, `deneyYenile` |

## 2. Hangi dosyalar değişti

`frontend/index.html`: ortak toast tüm sekmelerde görünür, boş etiketçi adı uyarılır. `frontend/kilavuz.html`: hazır olmayan ham analiz düğmesi devre dışı. `testler/e2e/`, `pytest.ini`: tarayıcı testi ve işaretleyici. `docs/TESTING.md`, `docs/BUG_HISTORY.md`, `docs/CHANGELOG.md`, `frontend/README.md`, `testler/README.md`: açıklamalar. Ekranlar `docs/gece-raporu/ekran/e2e-*.png`; düğme ve hata dökümleri aynı dizindeki `.json` dosyalarında.

## 3. Nasıl denendi ve sonuç

`python run.py --help` ile `--images`, `--calisma`, `--device`, `--port` seçenekleri doğrulandı. Test fixture'ı `--device cpu` kullanır. D1 testi baştan üç kez koşuldu: **13/13, 13/13, 13/13 geçti**. Son envanterde 136 düğme, sıfır beklenmedik konsol/ağ/GET HTTP hatası ve sıfır geri bildirimsiz etkin düğme vardı. `python -m pytest testler -q --tb=short`: **408 geçti, 2 atlandı, 13 e2e varsayılan olarak seçilmedi**.
Tarayıcı bağlamı oturum boyunca paylaşıldı; tekrar koşularında oluşan geçici Windows soket tükenmesi böyle giderildi. Son üç turda yalnız pytest önbellek yolu için `PytestCacheWarning` görüldü; test başarısını etkilemedi.

## 4. Verdiğim kararlar ve emin olmadığım yerler

Boş girişle alınan doğrulama konsol kayıtları ve tarayıcıdaki güvenlik engelinin ürettiği 400 yanıtları beklenen sonuç olarak ayrı kaydedilir; beklenmedik konsol, ağ ve GET 4xx/5xx hataları testi düşürür. İlk açılışta gizli veya devre dışı olan düğmeler envanterde görünür, tıklanmaz. Native dosya seçicileri ve gerçek eğitim/silme işlemleri çalıştırılmadı. Bu koşullarda gerçek eğitim sonrası veya dosya seçimi sonrası açılan dinamik düğme yolları doğrulanmış sayılmaz.

# D2 — Veri ve akışlar

## 1. Ne yapıldı

Geçici `abdul_e2e/d2` altında altı küçük görüntü, 1080p ve 4K örnek, tek ve iki sınıflı klasörler, boş etiket ve `Deneme Klasörü ğüşıöç` adlı veri klasörü hazırlandı. Kaynak video yalnız okunarak ilk yaklaşık 10 saniyesi 320×180 kısa videoya dönüştürüldü. Tarayıcıda etiket kaydı ve yeniden açma, etkin model rozetleri ile SAHI/video/öneri istekleri; API'de on kare seçimi yöntemi ve 100 → 100 deneyinin başlatma/durum/iptal yolu denendi.

## 2. Hangi dosyalar değişti

`testler/e2e/test_e2e_akislar.py`, `testler/e2e/conftest.py`, `docs/TESTING.md`, bu rapor ve `docs/gece-raporu/ekran/e2e-d2-*.png`.

## 3. Nasıl denendi ve sonuç

`python run.py --help` ile `--images`, `--calisma`, `--device` ve `--port` doğrulandı. `python -m pytest testler/e2e/test_e2e_akislar.py -m e2e -q --tb=short` üç kez baştan çalıştırıldı: **13/13, 13/13, 13/13 geçti**. Birleşik D1+D2: **26 geçti**. `python -m pytest testler -q --tb=short`: **408 geçti, 2 atlandı, 26 E2E seçilmedi**. Sunucular her tur sonunda kapandı.

## 4. Verdiğim kararlar ve emin olmadığım yerler

Model gerektirebilen kare seçimi işlerinde gerçek uzun işlem ve GPU çalıştırılmadı; her yöntemin başlatma, durum ve iptal yolu doğrulandı. SAHI, video etiketleme ve öneri tarayıcı istekleri gövdeleri denetlenip ağır arka plan işlemlerini çalıştırmamak için yakalandı. Deney başlatılıp iptal edildi; eğitim sonucunun kalitesi bu testin kapsamında değildir. Gerçek veri klasörü açılmadı veya yazılmadı.

# D3 — SAHI ve dayanıklılık

## 1. Ne yapıldı

5103 portunda izole geçici görselle SAHI gerçek CPU modeli iki parça boyutunda (256, 512 px) ve NMS/IoU ile NMM/IOS ayarlarında çalıştırıldı. Eşzamanlı ikinci başlatmanın 409 yanıtı, iş sırasında yenileme ve bitişte arayüzün toparlanması sınandı. Kısa videodan kare seçimi işi başlatılıp iptal edildi. 390 px mobil genişlikte yatay taşma ve düğme erişimi denetlendi.

## 2. Hangi dosyalar değişti

`testler/e2e/test_e2e_sahi_dayaniklilik.py`, `testler/e2e/conftest.py`, `testler/e2e/README.md`, `docs/TESTING.md`, bu rapor ve `docs/gece-raporu/ekran/e2e-d3-*.png`.

## 3. Nasıl denendi ve sonuç

`python run.py --help` ile sunucu seçenekleri doğrulandı. D3 dosyası baştan üç başarılı tur çalıştırıldı: **5/5, 5/5, 5/5 geçti**. Birleşik Playwright kapsamı **31 test** (D1: 13, D2: 13, D3: 5). Sunucu her koşunun sonunda kapandı.
`python -m pytest testler/e2e -m e2e -q`: **31 geçti**. `python -m pytest testler -q`: **408 geçti, 2 atlandı, 31 E2E seçilmedi**.

| Bulgu | Bulunan | Düzeltilen | Açık |
| --- | ---: | ---: | ---: |
| Uygulama hatası | 0 | 0 | 0 |
| Test varsayımı/seçici hatası | 3 | 3 | 0 |

## 4. Verdiğim kararlar ve emin olmadığım yerler

SAHI gerçek `yolo11n.pt` modeliyle CPU üzerinde çalıştırıldı; büyük veri setinde uzun GPU taraması yapılmadı. Mobil test SAHI ekranında 390 px genişliği kapsar. Gerçek veri klasörüne erişilmedi.
