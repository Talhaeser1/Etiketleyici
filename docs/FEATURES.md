## AL Laboratuvarı — Atlas aktarımı (2026-11-10)
`/al-lab` yönetici sayfasında Atlas özeti "5 dakikada aktif öğrenme" girişine, yöntem sırası "Beş yöntem, beş ders" bölümüne eklendi. Beş ders `/al-lab/ders/<ad>`, 14 inceleme `/al-lab/makale/<no>`, aranabilir tablo `/al-lab/makaleler`, özgün yöntemler `/al-lab/ozgun` adresinde. Tezgâh kartları derslere, Kaynaklar incelemelere bağlanır; sayfa rotaları yalnız yöneticilere açıktır.

## C — AL Laboratuvarı'nda gerçek kısa deney (2026-11-06)
`frontend/sayfalar/al-lab-sonuc.json`, gerçek 100 → 100 deneyinin kalıcı sonucudur: 3 tekrar, rastgele/aktif/tipik/kapsama/PPAL kolları ve 15 epoch. Kaynak geçici `abdul_deney_cikti/kisa/sonuc.json` ile byte düzeyinde aynıdır. Hiçbir kol rastgele seçimi açıkça geçmemiştir; kısa deney genel üstünlük iddiası için yeterli değildir. Ekran ortalama ve standart sapmayı birlikte gösterir.

## G2 — "Bu kareyi neden önerdim?" paneli (2026-11-06)

Etiketleme ekranında önerilen (kuyruktaki) kare için yöneticiye iki örnek temelli açıklama sunar:

- **Ağır basan öncelik bileşenleri:** öncelik puanının bileşenlere dağılımı; katkı payları toplamı 1 olacak şekilde
  büyükten küçüğe çubuklarla gösterilir. Bu turda ölçülmeyen bileşenler ayrı satırda yazılır. Kare tipik/kapsama/ppal
  gibi bir toplu seçim yöntemiyle seçildiyse yöntemin kendi gerekçe metni de panelin başında görünür.
- **Modelin gözünde en çok benzeyen etiketli kareler:** başlık birebir budur. Yalnızca kullanıcı etiketli (test
  olmayan) kareler arasından, SPPF katmanı vektörlerinin kosinüs benzerliğiyle en fazla 6 kare; küçük resim ve
  iki ondalıklı kosinüs benzerliğiyle (yüzde değil) listelenir, tıklanınca kare açılır. Liste modelin karar gerekçesi değildir; panel bunu
  açıkça söyler (benzerlik ≠ nedensellik).
- **Uç:** `GET /api/oneri_neden/<path:name>?k=6` (yalnız yönetici, `ETIKETCI_UCLARI`'nda yok). Yanıt:
  `bilesenler[{ad,baslik,katki,deger,kaynak}]`, `olculmeyen[]`, `secim{yontem,metin}|null`, `baslik`,
  `benzerler[{ad,benzerlik}]`, `vektor{katman,model_sha256,not}|null`, `bos`.
- **Veri ve sınır:** yalnız `<tahmin>/ozet.json` ile `vektorler.npz` okunur; sunucuda model çalışmaz ve hiçbir dosya
  yazılmaz. Vektör kaydı yoksa ya da kare kayıtta değilse panel boş durum metni gösterir.

Kod: `backend/servisler/aktif_ogrenme/neden.py`, `backend/api/aktif_ogrenme.py`,
`frontend/sayfalar/neden-panel.js` ve `frontend/tasarim.css`; `index.html` yalnız `#nedenAc` düğmesini ve script yüklemesini taşır.

## G3 — D-RISE benzeri ısı haritası (2026-11-06)

Seçili kutu için "model bu kutuda nereye duyarlı?" sorusunu yanıtlayan 32×32 ısı haritası:

- **Model kareyi bugünkü gibi görür:** tam kare modelde imgsz'ye küçültülmüş bütün kare, parçalı modelde kutuyu en çok
  içeren parça çalıştırılır. Maskeler yalnız kutunun çevresine uygulanır (uzun kenarın 3 katı, en az 64 model pikseli);
  sahnenin geri kalanı olduğu gibi kalır.
- **Ağırlık:** `IoU × hedef sınıf güveni`. YOLOv8/11'de ayrı nesnelik puanı olmadığı için makaledeki tam formül
  kullanılamaz; bu yüzden ekranda "D-RISE benzeri" denir. N maske (10-2000, varsayılan 500) tohumlu üretilir ve toplu
  çıkarımla çalıştırılır.
- **Uç:** `GET /api/acikla_isi/<path:name>`; kutu `kutu=<sıra>` ya da `x1..y2 + cls` (`norm=1` ile 0-1) verilir.
  Yanıt: `izgara` (32×32, 0-1), `sure_ms`, `n_maske`, `izgara_hucre`, `p`, `seed`, `mod`, `taban_benzerlik`, `yontem`,
  `kirpinti`, `kutu`, `boyut`, `sinif`, `cihaz`, `not_`.
- **Sınırlar:** yalnız yönetici; GPU meşgulse ya da başka bir harita hesaplanıyorsa 409. Taban benzerlik 0,1'in
  altındaysa harita üretilmez ve nedeni yazılır ("Model bu kutuyu maskesiz karede de bulamıyor"). Dosya yazılmaz.
- **Arayüz:** "Isı haritasını hesapla" düğmesi (`#isiHesapla`) seçili kutu için haritayı kırpıntı üzerine bindirir,
  saydamlık kaydırıcısı ve süre/maske bilgisi gösterir. Şu an arayüzde yalnız N=500 vardır; 2000'lik "ayrıntılı"
  seçenek eklenmedi.

Kod: `backend/utils/drise.py` (proje içi import yok), `backend/servisler/kalite/aciklama.py`
(`isi_haritasi_hesapla`, `IsiMesgul`, `_isi_modeli`, `_ISI_KILIT`), `backend/utils/cikarim.py`
(`toplu_tahmin` + `_modeli_hazirla`, geriye uyumlu), `backend/api/etiketleme.py`,
`frontend/sayfalar/isi-haritasi.js` ve `frontend/tasarim.css`.

## G5 — Aktif Öğrenme Laboratuvarı (2026-11-06)
`/al-lab` (menü: "AL Laboratuvarı"). Meslek yüksekokulu düzeyinde, sade Türkçe eğitim sayfası:
- **5 dakikada aktif öğrenme:** belirsizlik, çeşitlilik/tipiklik, soğuk başlangıç, neden ölçüyoruz; döngü şeması ve sözlük.
- **Yöntem tezgâhı:** 400 noktalık tohumlu örnek veri (20 etiketli) tek büyük tuvalde; sekmelerle Rastgele, Belirsizlik (güven
  kaydırıcısı, kararsızlık ve entropi eğrisi), Core-Set ("Bir sonraki kareyi seç", etiketlileri başlangıç say anahtarı, en büyük
  boşluk), TypiClust (k kaydırıcısı, gruplar, etiketli grupların atlanması, nokta boyu = tipiklik), ProbCover (δ kaydırıcısı,
  örtme % ve saflık %), PPAL-DCUS (havuz oranı kaydırıcısı, aday havuzu). Ortak bütçe kaydırıcısı ve "Tohumu değiştir".
  Her kartta uygulamadaki dosya/fonksiyon, ayar adı (`secim: tipik` …) ve kaynak çapası. Klavye: sekmelerde ok/Home/End,
  bütün kaydırıcılar `aria-label`'lı; tuvalin `aria-label`'ı ve görünmez canlı bölge seçimi özetler.
- **100 → 100 deneyi:** kol başına tekrar noktaları, ortalama ± std ve rastgele ortalaması çizgisi (SVG, dış kütüphane yok);
  tablo `ozetle()`'nin eşli farkını ve yorumunu aynen gösterir; dürüstlük cümlesi. Sonuç yoksa boş durum + çalıştırma komutu.
- **Kaynaklar:** Core-Set, TypiClust, ProbCover, PPAL, Pourahmadi vd., Chen vd., Temporal Coherence (yalnız 00-liste.md bağlantıları).

## A3 — Düğme geri bildirimi (2026-11-06)
İş yapan düğmeler basılınca hemen renk değiştirir, dönen simge ve "Yenileniyor…" (ya da "Ekleniyor…", "Açılıyor…") yazar;
iş bitince "Güncellendi · saat", değişiklik yoksa "Zaten güncel", hata olursa kırmızı ve anlaşılır Türkçe mesaj gösterir,
birkaç saniye sonra eski yazısına döner. Ortak yardımcı `frontend/ortak-dugme.js` (`dugmeIsle`), stiller `tasarim.css`
(`.dugme-isliyor`, `.dugme-basarili`, `.dugme-hata`; azaltılmış harekette simge dönmez). Model sekmesindeki "Yenile"
model listesini de tazeler: yeni eklenen ya da yeni eğitilen model seçicilerde görünür.

## B — Kare Çıkarma sayfası (2026-11-06)
Videodan hangi karelerin etiketleneceğini seçen sayfa (`?tab=kare`). Yedi yöntem kartı: Çeşitli seç, Bulanık ele,
Tekrar at, Eşit pencere (yeni), ★ Akıllı seç, Çelişenler, Az sınıf. Her kartta ne işe yaradığı, ne zaman seçileceği,
önerilen ayar ve sayfa altındaki Kaynaklar bölümüne bağlı atıf vardır. **Demo tezgâhı** veri setindeki gerçek
karelerle çalışır ve hiçbir şey yazmaz: Laplace varyansının bulanıklıkla düşüşü, dHash parmak izi ve eşik kararı,
eşit pencere zaman çizgisi, aktif modelin SPPF vektörleriyle (model yoksa renk histogramı, ekranda yazılır)
2B nokta bulutu ve tarayıcıda k-means, akıllı seçin kararsızlık × uzaklık² sırası, gerçek etiketlerden çelişki
şeridi, aynı karede normal tahmin ile SAHI karşılaştırması (parça boyutu kaydırıcısı). Veri seti yoksa
"Önce bir veri seti aç" boş durumu görünür.

## A1 — Eğitimden çıkarıma tek model bilgisi (2026-11-06)
Pipeline modelleri “model · tarih · Pipeline” adıyla kütüphanede görünür. Model seçeneklerinde eşleşen/eşleşmeyen sınıflar, okunabilirlik ve Türkçe uyarı bulunur. Sınıf adları dosya yolu, boyutu ve değiştirilme zamanına göre önbelleğe alınır. Tam kare/parçalı karar ve özgün piksel kutuları bütün normal çıkarım yollarında ortaktır.

## v5.15 — Tek klasörlük veri seti düzeni ve kalıcı eğitim kayıtları

Bir veri seti için üretilen her şey tek klasörün içinde durur:

```
testt3/
├─ testt3_veri/      resimler + .txt etiketler + classes.txt
├─ testt3_calisma/   çalışma klasörü (turlar, modeller, durum.json …)
└─ testt3_egitim/    Eğitim Pipeline çıktıları (her koşu kendi <tarih-saat> klasöründe)
```

- **Seçim:** Ayarlar'da `testt3`'ü ya da `testt3/testt3_veri`'yi seçmek aynıdır. Eski (düz) düzen çalışmaya devam eder.
- **Taşıma:** Yüklü veri seti eski düzendeyse (resimler doğrudan klasörde, `testt3_calisma` yanında) sayfa açılınca
  "Veri setini tek klasörde topla" penceresi ne taşınacağını sayılarla gösterir. **Yeni düzene taşı**: dosyalar
  `testt3_veri`'ye, yandaki çalışma klasörü içeri taşınır (kopya yok, aynı diskte anında), çalışma klasöründeki
  kayıtlarda eski mutlak yollar düzeltilir (tahmin klasörü, model yolları …). Hiçbir dosya silinmez ya da üzerine
  yazılmaz; her adım `testt3/duzen_tasima_kaydi.json`'a yazılır; arada hata olursa yapılanlar geri alınır.
  **Şimdilik böyle kalsın**: o klasör için pencere bir daha kendiliğinden açılmaz; Ayarlar › Veri Klasörü'nde
  "Bu klasörü yeni düzene taşı" düğmesi kalır. İş sürerken taşınmaz. Uçlar: `GET /api/veri_seti/duzen` (plan, dokunmaz),
  `POST /api/veri_seti/duzen/tasi`.
- **Pipeline çıktısı:** "Çıktı klasörü" boş bırakılırsa `testt3/testt3_egitim/<tarih-saat>` kullanılır.
- **Hep kayıt tutulsun:** Her Pipeline eğitimi bitince küçük kayıtları (results.csv, grafik verisi, ayarlar, rapor,
  YOLO grafikleri) çalışma klasörüne de kopyalanır (`web_isler/pipeline_*/kayit/`). Çıktı klasörü taşınsa ya da
  silinse Eğitim geçmişi grafiklerini kaybetmez.
- **Taşınan eski eğitimi bağlama:** "Geçmiş eğitimi bul" ile bağlanan klasör, dosyası kayıtlı yerinde olmayan bir
  pipeline kaydının taşınmış hâliyse (koşu klasörü adı aynı; kütüphane kopyası varsa içerik özeti de aynı) yeni kayıt
  açılmaz: o kayda bağlanır, kayıtları çalışma klasörüne kopyalanır.

## v5.15 — SAHI gelişmiş seçenekleri

SAHI sekmesi > **Gelişmiş seçenekler (hepsi isteğe bağlı)**. Kapalıyken analiz önceki sürümdeki gibi çalışır.

- **Kutu birleştirme:** "Tam kare tahminini de ekle (FI)" büyük nesneleri geri getirir (makalede büyük nesne
  AP'sini kurtaran adım). "NMM" eşleşen kutuları tek kutuda birleştirir, "IOS" parça kenarında kesilen yarım kutuyu
  yakalar, "Sınıf bazlı" farklı sınıfların birbirini silmesini önler. Tek tıkla: "Önerilen birleştirme ayarlarını uygula".
- **Etiketlerle karşılaştır:** etiket (.txt) önce verilen klasörde, sonra görüntünün yanında, sonra `images` →
  `labels` klasöründe aranır; kutu ve poligon satırları okunur. Normal ve SAHI için doğru / yanlış alarm / kaçan,
  precision, recall, F1 ve küçük/orta/büyük nesne recall'u yan yana; parantez içinde SAHI'nin farkı. Tablo
  "SAHI yanlış alarm" ve "SAHI kaçan"a göre sıralanabilir.
- **Görüntü bazlı önizleme:** sonuç tablosunda satıra tıkla; katmanlar (normal mavi, SAHI yeşil, etiket sarı,
  parça ızgarası) açılıp kapanır; orijinal boyutta kaydırarak bakılabilir.
- **Detaylı rapor:** sınıf bazında normal/SAHI sayıları, kutu boyutu dağılımı, model adı, süre, `sahi_rapor.csv`.
- **Aktif modeli kullan:** Model sayfasında seçili modelin yolunu SAHI'nin model alanına yazar.

## Paket 3 — Tek best.pt

- **Tek model kuralı**: aktif model kaydı (`<çalışma>/aktif_model.json`) artık yalnızca listeleri değil, işin
  kendisini de yönetir. Seçtiğin `best.pt` şurada kullanılır: yeni eğitim turu, "Eğitmeden etiket öner"
  (etiketsiz karelere kutu önerisi) ve Video Merkezi / Videoyu etiketle. Hiç seçim yapılmamışken eski otomatik
  arama (uyumlu son eğitilmiş ağırlık) sürer.
- **Sınıf uyarısı**: seçtiğin modelin sınıf listesi uygulamanınkiyle tutmuyorsa model yine kullanılır, risk
  yazılır (`egitim_baslangici().sinif_uyari`). Seçim sessizce yok sayılmaz.
- **Liste yalnızca var olan modelleri gösterir**: "İncelenen eğitim" seçicisi, "Bütün eğitimler" tablosu,
  karşılaştırma seçicileri ve özet kartları yalnızca `best.pt`'si diskte duran kayıtları gösterir — kendi
  eğittiğin ya da dışarıdan aldığın modeller. Dosyası silinmiş kayıtlar listeden düşer; ölçümlerini görmek
  istersen seçicinin altındaki **"Dosyasız kayıtları da göster (N)"** kutusunu işaretle (tercih tarayıcıda
  saklanır). Süzme arayüzdedir: `/api/egitimler` bütün kayıtları döndürmeye devam eder (gösterge paneli).
- **Eğitime ad verme**: Eğitim > "İncelenen eğitim" seçicisinin yanındaki **"Yeniden adlandır"**. Verdiğin ad
  açılır listede, "Bütün eğitimler" tablosunda, karşılaştırma seçicilerinde ve detay başlığında `dış: tur_003`
  yerine görünür. Ad bir etikettir: diskteki dosya adı `best.pt` kalır, hiçbir yol değişmez. Adlar çalışma
  klasöründeki tek dosyada tutulur (`egitim_adlari.json`), eğitim çıktılarına dokunulmaz; bu yüzden dışarıdan
  bağlanan klasörler de adlandırılabilir. Boş ad verirsen varsayılan başlığa döner (uç: `POST /api/egitim/<id>/ad`).
- **Ağırlık silme**: Eğitim > "İncelenen eğitim" seçicisinin yanındaki **"best.pt sil"**. Yalnızca ağırlık silinir; kayıt, grafikler, `results.csv` ve rapor
  kalır ve kayıt listede "model dosyası yok" olarak görünmeye devam eder. İstenmeyen bir ağırlığın başlangıç
  modeli aramasına takılmasını böyle engellersin. Açıkça seçilmiş aktif modelin ağırlığı silinmez.
- **Model seçicisi aktif öğrenme bölümünde** (`#mdModel`): eğitim ve etiket önerisi için kullanılacak model
  düğmelerin yanında seçilir; değişiklik Video Merkezi ve Eğitim Pipeline'da da geçerli olur.
- **YOLO Dataset Oluştur** Video Merkezi'nin 5. adımı. Etiketli kareleri `images/labels` + train/val/test
  düzenine çevirir, eğitim çalıştırmaz.

## Paket 1 — Tek aktif model (her yerde geçerli)

- **Aktif model kaydı**: `<çalışma>/aktif_model.json` (`kaynak`, `kimlik`, `ad`, `yol`, `secildi`). Kaynaklar:
  `hazir` (weights/*.pt), `tur` (aktif öğrenme turunun best.pt'si), `kutuphane` (Model sayfasından eklenen best.pt).
  Anahtar biçimi `kaynak:kimlik`, ör. `tur:7`.
- **Uçlar**: `GET/POST /api/model/aktif`. Liste yalnızca dosyası diskte duran modelleri içerir; aktif model silinmişse
  `aktif: null` + `uyari` döner.
- **Ortak seçici** (`/static/model-secici.js`): `AktifModel.bagla(select)` listeyi doldurur, seçimi kaydeder ve
  `aktif-model-degisti` olayını yayar; `AktifModel.veri()`, `.sec(anahtar)`, `.etiket(model)` de kullanılabilir.
  Gömülü (Shadow DOM) bölümlerde ve bağımsız sayfalarda da çalışır.
- **Nerede görünür**: üst çubuk rozeti, Videoyu etiketle ekranı, Eğitim Pipeline "Model" listesi, Model sayfasındaki
  hazır model listesinin "Kullan" düğmesi. Seçim uygulama kapanıp açılınca korunur.
- Hazır ağırlık seçimi `ayarlar.model`'i de günceller; böylece aktif öğrenme turunun başlangıç ağırlığı seçimle aynı
  kalır. Dışarıdan eklenen model açıkça seçilirse tur o ağırlıktan devam eder (sınıf adları uyuşmazsa kullanılmaz).

## v5.12.1 — Tema görsel kalitesi ve menü konumu

- **Menü konumu** (`#menuSecici`): Üstte / Solda, her temada aynı. `<html data-menu>`, `window.TEMA.menuUygula()`, olay `menu-degisti`. Solda iken Etiketleme'de simge şeridi (CSS mask simgeleri, `title` ipucu).
- **Tema kartları**: gerçek ekran görüntüsü önizleme (720×450 JPG), "Önerilen" ve "Etkin" rozetleri görüntü üstünde, başlık/açıklama/palet tüm kartlarda aynı hizada, 4/2/1 sütun. Fareli geniş ekranda karta gelince 720 px önizleme (`#temaBuyuk`).
- Önizlemeleri yeniden üretmek: TESTING.md → v5.12.1.

## v5.12 — Tema sistemi (4 tema)

- **Ayarlar → Tema** (`#ayarlar-tema`, `#temaSecici`): dört kart; her kartta küçük önizleme, ad, açıklama, 4 renklik palet ve "Etkin" işareti. AI Studio Pro kartında "Önerilen" rozeti var. Native radio düğmeleri kullanıldığı için klavyeyle (Tab + ok tuşları) seçilebilir.
- **AI Studio Pro** (`studio`): antrasit, mor eylem + turkuaz işaret rengi, kenarlıksız tonal yüzeyler, bento ölçü kartları, tablo satır vurgusu. (v5.12.1: sol menü artık temaya bağlı değil, bkz. "Menü konumu".)
- **Classic Dark** (`klasik`): siyaha yakın, gölge/bulanıklık/giriş hareketi yok, küçük köşe yarıçapı, daha küçük başlıklar.
- **Spatial** (`uzay`): açık degrade zemin, buzlu cam üst bar/menü/diyalog, yarı saydam kartlar, büyük yarıçap. `prefers-reduced-transparency` açıkken düz paneller.
- **Mission Control** (`kontrol`): lacivert, turkuaz + kehribar, ızgara zemin, bölüm köşe işaretleri, başlıkta radar halkaları (süs), ölçüm sayıları eş aralıklı yazı tipinde. Canlı okumalar yalnızca mevcut `#gpuCanli` / `#egitimCanli` alanlarıdır; yeni veri üretilmez.
- Görsel karşılaştırma: `docs/theme-comparison.html` (4 tema yan yana, sayfa/ekran seçimi, tuval ve içerik genişliği tabloları, taşma/çakışma denetimi). Görüntüler `docs/theme-previews/`.
- Tema bütün sayfalarda geçerli: index.html'deki tüm sekmeler, rapor, kılavuz, video, video araçları, video etiket, takip önizleme ve bunların gömülü (iframe) hâlleri. Başka sekmede seçim değişince açık sayfalar `storage` olayıyla güncellenir.

## v5.11

Aktif öğrenmede eğitilmiş modelden devam etme; yeniden eğitmeden etiket önerme; başlangıç model yolunu görme. Tampon etiketlerin korunmasına dair doğru açıklama. Eğitim hazırlama ve tahmin süreçleri ayrı anlatılır.

## v5.10 — Eğitim sonuç merkezi

Tam kare ve aktif öğrenme geçmişi; seçilebilir eğitim, son test metrikleri, gerçek epoch eğrileri (mAP, P/R, box/cls/DFL loss, learning rate), sınıf kartları, süre, tamamlanan ve hedef epoch, ayarlar, YOLO görselleri ve CSV indirme. Geçmiş eğitimi bul alanı mevcut çıktı klasörünü bağlar; yeniden eğitim başlatmaz. Kullanım ve davranış CSV'leri etiketleme emeği kayıtları olarak ayrı kalır.


## Class Management (Sınıf yönetimi)
- Sınıf bölümündeki **Yönet** düğmesi (yalnızca yönetici) paneli açar: sınıf no, renk, ad, kısayol (1-9), kullanım (etiket/kutu sayısı).
- **Ekle:** yeni id = mevcut sınıf sayısı (hiçbir id kaymaz). **Yeniden adlandır:** yalnızca classes.txt'deki ad değişir, etiket dosyalarına dokunulmaz. **Renk:** `calisma/sinif_renkleri.json`'da saklanır (classes.txt biçimi değişmez).
- **Sil:** kullanılan sınıf (herhangi bir etiket dosyasında geçiyorsa) engellenir ve etkilenen etiket/kutu sayısı gösterilir. Kullanılmayan ama son olmayan sınıf da silinmez, çünkü sonraki sınıfların numarasını kaydırırdı; yalnızca kullanılmayan SON sınıf silinebilir.
- Her değişiklikten önce classes.txt, `calisma/yedek/classes_<zaman>.txt` olarak yedeklenir.
- API: `GET /api/siniflar`, `POST /api/siniflar/{ekle,yeniden_adlandir,sil,renk}`. Kod: `ortak.sinif_*`, `app.py` "sınıf yönetimi" bölümü.

## Design system (v5.7)
- `static/tasarim.css`: tokens (colors for light/dark, Space Grotesk + IBM Plex Sans), full-page layout, `.blok` two-column sections, `.olcu` big numbers, `.dagilim` bars, `.birak` drop zone, `.bos-durum` empty states.
- `static/tasarim.js`: builds the section rail for every full-page tab with 2+ sections (label from `data-ray` or the `h2`), scroll progress, one-time reveal, count-up for `[data-sayi]`, light/dark toggle (`window.MOD_UYGULA`), lazy `<details class="gomulu" data-src>` iframes. Respects `prefers-reduced-motion`.
- Events: `sekme-degisti` (fired by `sayfaSec`), `icerik-guncellendi` (fire after rendering dynamic content so counters/bars animate).


## v5.8
- Canlı GPU/epoch ve gerçek model metrikleri etiketleme/eğitim ekranında.
- Çözünürlük ve hedefe göre eğitim girdisi önerisi, 1080p/4K kılavuzu.
- Video araçları ve video tarama aynı sayfa içinde, klasör seçim/uygulama durumu görünür.
- Korunan özgün çözünürlükle YOLO export ve tam kare eğitim pipeline API'si.
# Arkadaş davetinde kayıt yetkisi

- Kişi başına inceleme veya doğrudan kayıt yetkisi davet oluştururken seçilir.
- İnceleme kayıtları çalışma klasörünün `inceleme/` bölümünde bekler; yönetici kutuları görür, onaylar veya reddeder.
- Eski davetlerin doğrudan kayıt hakkı sürer. Etiketsiz kareler, model eğitilmemiş olsa da arkadaş listesinde görünür.
- `--public-url` kalıcı Cloudflare tünelinin HTTPS adresini davet bağlantısına ekler.

# Video: videodan kare çıkar

Video sekmesinde altı seçim yöntemi, ortak 100 kare/±15/SAHI Otomatik/Hızlı/1280 px ayarları,
opsiyonel DINOv2/CLIP, disk vektör cache'i, mevcut YOLO SPPF temsili, ilerleme/ETA/iptal ve bilimsel JSONL.
Projeye ekleme mevcut kaydedici/aktarıcıyla yapılır; modelsiz kareler etiketsiz, modelli kareler M durumundadır.
Algoritmalar ve kaynaklar: [video servis README](../backend/servisler/video/README.md).



## A2 — Seçili modeli izleme (2026-11-06)
Etiketleme, Video, Kare seçimi, SAHI, Model ve Eğitim bölümleri kullanılan model için küçük bir rozet gösterir.
Öneriler farklı ağırlıktan geldiyse yönetici “Öneriler eski modelden (<ad>). Yeni modelle yenile” uyarısını görür. Düğme yeniden eğitim yapmadan ölçüm/tahmin turu açar; test seti onayı ve GPU uygunluğu kuralları devam eder.
“Kendi modelini ekle” modeli kütüphaneye kopyalar. Tam kare/parçalı, girdi boyutu ve genişlik korunur; model seçilebilir olur. Hiç sınıf eşleşmeyen model yanında “⚠ sınıfların uymuyor” yazar.

## C4 — Yeni seçimler ve deney (2026-11-06)

`secim`: aktif/rastgele yanında tipik, kapsama, ppal. TypiClust az temsil edilen kümelerin yoğun örneğini,
ProbCover henüz örtülmeyen komşuları, PPAL yüksek U toplamlı 4× bütçe havuzundan tohumlu rastgele kareleri seçer.
SPPF-GAP bir sahne özetidir; tipik nesne garantisi vermez. Vektörsüz eski turlar aktif sıraya gerekçeli döner.
Video panelinde aktif YOLO vektörü ve üç yeni yöntem seçilebilir; sklearn/faiss kurulumu gerekmez.

Deney ön ayarları: duman = 1 tekrar/2 kol/3 epoch; kisa = 3 tekrar/5 kol/15 epoch; tam = 3 tekrar/5 kol/25 epoch.
Varsayılan 100 tohum + 100 seçim, yolov8n.pt, 640 px parçalı eğitim. Test: test1_ adlı ayrı video; yoksa son %15 ve 10 kare tampon.
Tekrarın tüm kolları aynı 100 rastgele tohumla ve aynı başlangıç ağırlığıyla çalışır. JSON/CSV, grafik ve eşli fark raporu üretir.
## Etiketleme kuyruğu kısa yöntemleri

Etiketleme listesinin üstünde Akıllı seç, Çelişenler, Az sınıf, Tipik, Kapsama, PPAL ve Rastgele düğmeleri bulunur. Seçim mevcut `secim` ayarını kaydeder ve kuyruğu yeniden kurar.
## SAHI demo doğruluk karşılaştırması (2026-11-06)

Kare Çıkarma SAHI demosu model adını, etiketlerle IoU ≥ 0,5 karşılaştırmasını ve doğru/yanlış/kaçırılan kutuları ayrı çizgilerle gösterir. Hazır modelin sınıf uyumsuzluğu açıkça belirtilir.

## Model kaynağı ve sınıf uyumu

Model seçici eğitilmiş ve hazır COCO modellerini ayrı gösterir. Sınıf uyumsuzluğunda ilgili ekranlarda neden ve kendi modeli seçme yolu görünür; kısmi uyum ayrıca belirtilir.
## 2026-11-07 — Akıllı seç demo anlatımı
- Modelin kararsızlık çubukları ve etiketlere göre doğru/yanlış/kaçırılan sayıları küçük resimlerde görünür. Oynat, duraklat ve tek adım denetimleri seçimi gösterir.
- Çelişenler demosu açılışta ortadaki nesnenin kaçırıldığı örnek canlandırmayı ve etiketle karşılaştırmayı gösterir.
- Canlandırma için veri setindeki etiketlerden ekranda büyük ve tam görünen bir nesne seçilir.

## Bağımsız aktif öğrenme turnuvası (2026-11-09)

`al_turnuva/kos.py` VOC07, COCO veya yerel YOLO verisinde ortak seed ve sınav ayrımıyla seçim yöntemlerini karşılaştırır. Tur sonuçları JSON, eşli istatistik özeti Markdown olarak saklanır. Uygulama backend kodundan bağımsızdır.

Turnuva aşama 1–3 için 5 seed, her tur başlangıç ağırlığından eğitim, çoklu foto bütçesi ve kutu bütçesi raporu kullanır. SHIFT, MaxHerding, EBAL, PAL ve ComPAS seçimleri, video komşu bastırma sarmalayıcısı ve geçici sahte etiket kolu eklenmiştir. `liste --tablo` 50 literatür kaydını gösterir.

## Makale sitesi: özet, beş ders ve görseller (2026-11-10)

`docs/makale-sitesi/index.html` çift tıklamayla, sunucusuz açılır. Ana sayfa aktif öğrenmeyi kısa bir özetle anlatır: sorun, beş adımlık döngü, birer cümlelik benzetmeyle beş yöntem (SHIFT, Active Teacher, PPAL, CALD, MaxHerding) ve bizim proje için önerilen yol. Her yöntemin bir dersi vardır (`dersler/ders-*.html`): 30 saniyelik özet, hikâye, adım adım çizimler, oyuncak sayılı örnek, "bizim projede ne işe yarar", makalenin söylediği ve kendini deneme soruları. Başarı sayıları yalnız `docs/literatur/arama/makaleler.json` kaydından gelir; kayıtta sayı yoksa sayfa bunu açıkça yazar. Model çıktısı gösteren çizimler doğru / yanlış / kaçırılan ayrımını ve tahmini hangi modelin ürettiğini belirtir. Görseller `img/` altındadır ve fikir anlatır; deney sonucu değildir.
