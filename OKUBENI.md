# Proje yapısı ve çalıştırma (katmanlı yapı)

Proje kökünden çalıştır:

    python run.py --images "C:/veri/images"

`python app.py ...` de aynı şekilde çalışır (app.py, run.py'yi çağıran kısa bir başlatıcıdır; seçenekler aynı).
`--images` verilmezse kayıtlı veri klasörü açılır ya da klasör web arayüzünden seçilir. Tarayıcı: http://127.0.0.1:5000

```
etiketleyicianasürüm/   (proje kökü; eski belgelerde etiketleyici/, etiketleyici_v5_11…, etiketleyici_v5_15)
├── run.py              başlatma: main() (argparse) ve app = create_app()
├── app.py              geriye uyum: python app.py ... = python run.py ...
├── requirements.txt, veri_klasoru.json, OKUBENI.md, CHANGELOG.md, claude.md
├── AGENTS.md, hafiza/  kodlama ajanlarının giriş noktası ve ortak proje hafızası
├── frontend/           arayüz: HTML, CSS, JS (tarayıcıda /static/... adresinden)
├── backend/            sunucu kodu; __init__.py içinde create_app()
│   ├── cekirdek/       sabitler (config), paylaşılan durum (durum), istek yetkisi (yetki)
│   ├── api/            HTTP uçları: 17 Flask blueprint'i (adresler eskisiyle aynı)
│   ├── servisler/      iş mantığı: ayarlar, etiketleme, tünel
│   │   ├── veri/           veri seti yükleme, içe aktarma, YOLO veri hazırlama
│   │   ├── aktif_ogrenme/  öneri sırası, test seti, öncelik, kalibrasyon, model etiketleri, analiz, emek
│   │   ├── kalite/         açıklama (XAI), dataset sağlığı
│   │   ├── model/          model kütüphanesi, indirme, SAHI
│   │   ├── egitim/         aktif öğrenme turları, izleyici, eğitim pipeline'ı ve geçmişi
│   │   ├── video/          video işlerinin sunucu tarafı, kare ayıklama
│   │   └── ekip/           etiketçi (arkadaş) modu ve paneli
│   ├── isciler/        ayrı süreçte çalışan işler: eğitim, videoyu etiketle, takip önizleme, video araçları, kare seçimi, AL deneyi
│   ├── depolama/       dosya yolları ve okuma/yazma: görüntüler, etiketler, sınıflar, çalışma klasörü
│   └── utils/          saf yardımcılar: ortak hesaplar, kutu, ekran kartı, dosya seçici
├── scripts/            bakım betikleri (sınıf sırası düzeltme)
├── testler/            pytest testleri, duman testi, elle çalıştırılan pipeline testi
├── docs/               belgeler; raporlar/ eski raporlar
└── weights/            hazır YOLO ağırlıkları (.pt, Git'e alınmaz)
```

Her klasörde ne olduğunu ve dikkat edilecekleri o klasörün `README.md` dosyası anlatır. Testler:
`python -m pytest -q testler` ve `python testler\duman_testi.py`.

> Not (2026-11-25): Bu dosyanın aşağısındaki sürüm başlıkları (v5.11'den v3.6'ya) o sürümlerin notlarıdır ve tarihsel
> kayıt olarak durur; en güncel sürüm notları `docs/CHANGELOG.md`'dedir (v5.12–v5.15 ve sonrası burada yoktur).
> Sonradan değişenler: `/modeller` artık `/model`'e, `/video`, `/video-etiketle` ve `/takip-onizleme` `/?tab=video`'ya
> yönlenir (ayrı sayfaları kaldırıldı); tema seçimi dört temadır (v5.12); yazı tipleri yerel IBM Plex Sans ve
> Space Grotesk'tir (v5.7, Barlow değil). Bu makinede testler üst klasördeki `.venv-test` ortamıyla çalışır (`AGENTS.md` §6).

# v5.11 — Mevcut modelden devam

Aktif öğrenme bölümünde iki seçenek vardır:

- **Mevcut modelle etiket öner:** yeniden eğitim yapmadan modeli ölçer/kalibre eder, etiketsiz havuz karelerine öneri hazırlar. Kutular yine kontrol/onay gerektirir.
- **Mevcut modelden eğitime devam et:** öğrenilmiş best.pt ağırlıklarını kullanarak yeni tur eğitir. Epoch sayacı yeniden başlar, öğrenilmiş ağırlıklar korunur. Parçalama aşaması normaldir.

Seçili model ve sınıf sırası uyumlu olmalıdır. Eğitim görünmüyorsa eski çıktı klasörünü Geçmiş eğitimi bul alanıyla bağlayın. Başlamış bir işin modeli güncellemeyle değişmez; mevcut işi uygulamadaki İptal düğmesiyle durdurup iptal tamamlandıktan sonra yeni işlemi başlatın. Tampon karelerin etiketleri silinmez.

# v5.10 — Eğitim sonuçları güncellemesi

ZIP'i yeni bir klasöre çıkarıp uygulamayı normal başlatın. Mevcut veri ve çalışma klasörlerinizi kullanın; görüntü ve etiketleri silmeyin. Eğitim sekmesinin başında sonuç merkezi bulunur. Kayıt görünmezse **Geçmiş eğitimi bul** alanına önceki eğitim çıktı klasörünü (ör. `C:\Users\Talha Eser\Downloads\testt1`) veya `models` altındaki ilgili model klasörünü yazın. Bu işlem yeniden eğitim yapmaz.

Son test sonuçları ve epoch doğrulama eğrileri ayrı gösterilir. Grafikler için eğitimden gelen `results.csv` dosyasını modelin yanında tutun. Hedef epoch ile tamamlanan epoch farklı olabilir. Eğri kaydı yoksa uygulama sayı/grafik uydurmaz. Etiketleme emeği CSV'leri eğitim metrikleri değildir.

# Etiketleyici (sürüm 4.5.1): model destekli etiketleme + aktif öğrenme

Sen kutuları düzeltirsin, model arka planda öğrenir. Belli sayıda kare etiketlenince YOLO kendiliğinden eğitilir,
etiketsiz karelere ön etiket koyar ve en kararsız olduğu kareleri sana önce gösterir.

## v4.7: Yeni arayüz, Modeller, Video araçları, kıyaslanan kareler

Tüm sayfalar aynı üst menüyü paylaşır: Etiketle, Videoda göster, Takip önizleme, Video araçları, Modeller
(static/ortak.css ve ortak.js). Yazı tipi Barlow (internet yoksa sistem yazı tipine düşer). Koyu ve açık tema.

- **Modeller** (/modeller): kendi best.pt'ni yolunu yazarak ekle. Ultralytics eğitim klasöründeki results.csv ve
  args.yaml okunur: mAP50, mAP50-95, kesinlik, duyarlılık, epoch eğrisi, girdi boyutu, sınıf uyumu. Ekleme eğitim
  turu başlatmaz, kare tahmin etmez, etiketlere dokunmaz; model Videoda göster'de hemen seçilebilir.
- **Video araçları** (/video-araclari): videoyu böl (başlangıç ve bitiş, çıktı dosyası) ya da karelere ayır (her N.
  kare, çıktı klasörü; adlar <önek>_<kare no>.jpg). Çıktı etiket klasörünün ya da images'ın içinde olamaz.
- **Takip önizleme → Kıyaslanan kareler**: her kararı listeler; satıra tıklayınca referans etiketli karedeki kutu ile o
  karede taşınan kutu yan yana, benzerlik, kamera ve nesne hareketiyle görünür.
- **Videoda göster**: "Bilgisayarından seç" kaldırıldı, video yolu yazılır. Model listesinde kendi modellerin de var.

## v4.6.2: Videoda göster (etikete dokunmaz)

Menüdeki **Videoda göster** (eski adı "Videoyu etiketle") artık varsayılan olarak **sadece video çıktısı** verir:
best.pt videoyu tarar, bulduğu kutuları videonun üzerine çizer (yeşil düz = model buldu + güven, turuncu kesikli = model
o karede kaçırdı, kareler arası tutarlılıkla dolduruldu). Çıktı: `<çalışma>/video_etiket/isler/<iş>/output/`
`etiketli_video.mp4`, `analiz/rapor.txt`, `analiz/kutular.jsonl`. Video sayfada oynar ve indirilebilir.

Bu modda veri setine, etiket klasörüne, etiketleyici listelerine (M) **hiçbir şey yazılmaz**: işçiye veri
seti yolu verilmez, kayıt fonksiyonu bağlanmaz, sunucu bu işlerden kare almaz (üç ayrı kilit, testle doğrulandı).

Eski "veri setine ekle" davranışı yalnızca sayfada açıkça seçilip onaylanırsa çalışır.

**Geri al:** Daha önce videodan veri setine eklenmiş, onaylamadığın kareler varsa sayfa bunu gösterir; "Bu kareleri veri
setinden çıkar" onları silmeden `<çalışma>/video_etiket/geri_alinan/<zaman>/` altına taşır. Onayladığın kareler ve
test/tampon kareleri yerinde kalır.

## v4.6.1: Kamera hareket telafisi (Etiketli Video Önizleme)

Drone kayınca ya da dönünce tüm görüntü kayar; kutunun içindeki optik akış bunu nesne hareketi sanabilir, kayma büyükse
akış hiç bulunamaz ve kutu yerinde kalırdı. Önizleme sayfasındaki **Kamera hareket telafisi kullan** (varsayılan açık):

1. Her ardışık kare çiftinde ORB noktaları eşleştirilir, RANSAC ile kamera dönüşümü bulunur (afin: kayma + dönme +
   yakınlaşma; Gelişmiş'ten homografi). İzlenen kutuların içindeki noktalar kullanılmaz: yürüyen insan kamera sanılmaz.
   ORB yetmezse faz korelasyonu (yalnızca kayma), o da yoksa kamera hareketi 0 sayılır ve raporda yazar.
2. Kutu önce kamera hareketiyle taşınır, sonra kalan fark (nesnenin kendi hareketi) ölçülür: küçük kutularda (< 40 px)
   alt piksel şablon eşleştirme, büyüklerde optik akış. Kutu = kamera hareketi + nesne hareketi.
3. Benzerlik (SSIM) kararı aynı. Kamera referanstan bu yana döndüyse ya da alçaldıysa, karşılaştırmadan önce referans
   kare de aynı dönüşümle hizalanır.

Yeni çıktılar: `analiz/kamera_hareketi.json` (kare kare kamera dx/dy, dönme, ölçek, eşleşme sayısı, matris) ve
`analiz/bbox_hareketleri.json` (her kutu için kamera / nesne / toplam hareket ve karar). `takip_raporu.txt` her karede
ikisini de yazar. dx/dy, sahnenin görüntüdeki kaymasıdır: drone sağa giderse sahne sola kayar, dx eksi olur.

Kutu kapatılırsa davranış v4.6 ile birebir aynıdır. Etiket klasörüne, veri setine hiçbir şey yazılmaz; YOLO çalışmaz.

**Hangi kodun çalıştığı:** "Videoyu etiketle" ve önizleme sayfalarının üstünde `Kod: <klasör> · v4.6.1` yazar; uygulama
açılırken konsolda da `Kod klasörü:` satırı çıkar. Bu yazıyı görmüyorsan eski klasörden çalışıyorsun.
`durum.tmp -> durum.json` PermissionError'ı yalnızca eski video_etiket.py'den gelir; sayfa artık bunu ayrıca söyler.

## v4.6: Etiketli Video Önizleme

Üst menüde **Etiketli video önizleme** (yeni sekmede /takip-onizleme). **Otomatik etiketleme değildir**: senin doğru
etiketlerini videoda gösterir ve etiketsiz karelerde kutuyu hareketle devam ettirir. Videoyu ve etiket klasörünü seç, BAŞLAT;
sonuç sayfada oynar ve indirilir.

- **Kesin kurallar:** labels klasörüne, veri setine (images), yeni .txt'ye hiçbir şey yazılmaz. YOLO / Ultralytics / torch
  çalışmaz ve içe aktarılmaz; "bu karede insan/taşıt var mı" sorusu hiç sorulmaz, nesne aranmaz. Çıktı klasörü etiket klasörü ya da
  veri seti içinde olamaz (sunucu ve işçi ikisi de reddeder). Modül, otomatik etiketleme koduyla (video_etiket.py, egitim.py ...)
  hiçbir bağ taşımaz; bu bir testle de doğrulanır.
- **Yalnızca senin etiketlerin:** "Model etiketlerini (M) referans alma" (varsayılan açık). Kontrol edip kaydetmediğin model
  etiketleri referans olmaz; kutu hiç gösterilmez. Kaydettiğin / D ile onayladığın kareler normal etiket sayılır.
- **Akış:** etiket dosyası olan kare = referans (yeşil düz kutu). Sonraki etiketsiz karelerde kutu seçilen yöntemle bir önceki
  kareden bu kareye taşınır (turuncu kesikli). Yeni etiketli kare gelince izler sıfırlanır ve o kare yeni referans olur. Boş etiket
  dosyası "nesne yok" demektir.
- **Takip yöntemi:** *Optik akış + mevcut bbox taşıma* (varsayılan: kutu içindeki noktaların LK akışı, yetmezse şablon kayması),
  *Kalman filtresi* (aynı ölçüm sabit hızlı filtreden geçer; ölçüm yoksa hızla ilerler), *Basit bbox hareket tahmini* (yalnızca
  kamera kayması; nesne sabit varsayılır).
- **Gösterme kararı (kareler benziyor mu):** taşınan kutunun bölgesi, referans karedeki kutuyla SSIM ile karşılaştırılır (taşıma
  hatası kadar küçük bir hizalama payıyla; bu nesne arama değil ölçümdür). Benzerlik eşiğin (%90) altındaysa o karede kutu gösterilmez;
  art arda 'kayıp tolerans' (3) kare benzemezse iz biter. Kutu kadraj dışına çıkarsa, ardışık iki kare arasında sahne değişikliği olursa
  ya da 'en fazla devam' (60 kare) aşılırsa da biter.
- **Çıktı** (`<çalışma>/takip_onizleme/isler/<iş>/output/`, ya da seçtiğin klasör):

      output/
        etiketli_video.mp4          yeşil düz = gerçek etiket, turuncu kesikli = taşınan kutu (sınıf ve ~benzerlik)
        analiz/
          benzer_kareler.json       kutusu devam ettirilen kareler (referans kare, yöntem, benzerlik, neden)
          atlanan_kareler.json      izi olduğu hâlde kutu gösterilmeyen kareler (neden)
          takip_raporu.txt          özet, ayarlar, karar kuralı ve kare kare: referans, benzerlik, karar

- Etiket adı `<video>_f000123.txt` ya da `<video>_000123.txt` olmalı (kare no 0 tabanlı; değilse Gelişmiş › kare numarası ofseti).
  Videoyu bilgisayardan seçersen kopya `girdi.mp4` adıyla saklanır; ön ek listesinden doğrusunu seç (sayfa öneriyi kendisi yapar).
- ffmpeg PATH'te varsa video H.264'e çevrilir (sayfada oynar); yoksa mp4v kalır (VLC vb. ile aç). Ses aktarılmaz.
- Komut satırından (proje kökünden): `python -m backend.isciler.takip_onizleme --is <is.json>`. Testler: `python testler/test_takip_onizleme.py`.

## v4.5.1: Dışarıdan modelde eğitimdeki önişleme

Dışarıdan eklenen, kareler küçültülerek eğitilmiş bir model (ör. 1280 px resim, imgsz 640) artık kareyi eğitimdeki gibi
görür: kare önce **eğitimdeki resim genişliğine** alan ortalamasıyla (cv2.INTER_AREA) küçültülür, sonra modele verilir.
Önceden 4K kare Ultralytics içinde tek adımda 640'a doğrusal ara değerle küçültülüyordu; 6 katlık küçültmede bu
yöntem piksellerin çoğunu atlar, 20-50 px'lik insanlar bozulur (sentetik 4K karede insan bölgelerinin eğitimdeki
görüntüye benzerliği SSIM 0,41; yeni yolla 1,00). Belirti: taşıt iyi, insan çok kötü çıkar.
"Dışarıdan model ekle" formunda "Eğitimdeki resim genişliği" (varsayılan 1280; küçültmeden eğitildiyse 0).
Videoyu etiketle bu değeri seçilen modelden kendisi alır ("Ön küçültme genişliği").

## v4.5: Dışarıdan model ekle

Model sekmesi › **Dışarıdan model ekle**: başka bir bilgisayarda eğittiğin best.pt'yi (dosya seçerek ya da yolunu
yazarak) ekle. Eğitim yapılmaz; model bu uygulamanın test setinde ölçülür, güveni kalibre edilir ve etiketsiz kareleri
tahmin eder. Sonuç normal bir tur gibi görünür: Turlar tablosunda "(dış)", Tur raporunda ve Videoyu etiketle'nin model
listesinde.

- **Nasıl eğitildi?** "Tam kareyle" (kareler küçültülerek eğitilmiş, ör. 1280 px resim, imgsz 640) ya da "640 px
  parçalarla" (bu uygulamadaki gibi). Yanlış seçilirse nesneler modele eğitimde gördüğünden çok farklı boyutta görünür.
- Modelin sınıfları veri setininkilerle aynı adla ve aynı sırada olmalı (0 insan, 1 tasit); değilse tur anlaşılır bir
  hatayla durur.
- Sonraki normal eğitim bu modelden devam etmez, ayarlardaki temel modelden başlar (iki model farklı ölçekte eğitildi).
- Videoyu etiketle artık bir video karesini, klasörde `<video>_009976.jpg` adıyla zaten varsa ikinci kez eklemez.

## v4.4: Videoyu etiketle (best.pt ile, kareler arası tutarlılıkla)

Üst menüde **Videoyu etiketle** (yeni sekmede /video-etiketle). Videoyu seç (ya da yolunu yapıştır; kopyalanmaz),
modeli seç (turların best.pt'leri), ayarları yap, BAŞLAT. İş ayrı bir süreçte çalışır; sayfa donmaz, İPTAL edilebilir.

- **Sorun:** model aynı insanı bazı karelerde bulup bazılarında kaçırıyor (var, yok, var, yok...).
- **1. geçiş:** her kare ByteTrack ile takip edilir; her tespit bir iz kimliği alır.
- **2. geçiş:** son (en fazla bakış + 2) kare bellekte tutulur ve:
  - **Boşluk doldurma:** aynı iz a. ve b. karede var, aradaki boşluk ≤ 30 ise ara karelerde kutu doğrusal ara
    değerle tahmin edilir; model o karede düşük güvenle (0,05) yeniden çalıştırılır, IoU ≥ 0,5 kutu varsa o
    kullanılır; yoksa kutu bölgesi son tespit edilen karedekiyle karşılaştırılır (cv2.matchTemplate ile hizalama +
    SSIM). Benzerlik ≥ eşik (varsayılan %90) ise etiketlenir.
  - **Geri ve ileri bakış:** iz başlamadan önceki ve bittikten sonraki kareler teker teker denenir; benzerlik eşiğin
    altına düştüğü ilk karede durulur (kişi o karede kadraja girmiş ya da çıkmıştır).
  - **En kısa iz:** 3'ten az tespiti olan iz doldurulmaz.
  - **Benzer kareyi atla:** kare son kaydedilenle çok benzerse kaydedilmez (takibi etkilemez).
- **Çıktı:** her N. kare `<video>_f000123.jpg` ve `.txt` olarak veri setine eklenir. Hepsi **M** (kontrol edilmedi);
  sol menüde **MODEL ÖNERDİ** listesinde kontrole gelir. D ile onaylanana kadar eğitime girmez.
  Yeni model bu karelerin etiketini kendi önerisiyle ezmez.
- **Sızıntıya karşı:** videodan gelen kareler test setine girmez; aynı videonun test karelerine ±60 kare yakın kareler
  kaydedilmez. Veri setinde aynı adla dosya varsa üzerine yazılmaz.
- **Özet:** `<calisma>/video_etiket/isler/<iş>/ozet.json` (sayılar, iz sayısı, doldurulan kutu, ayarlar) ve log.txt.
- Eğitim, Kılavuz analizi ve video etiketleme ekran kartını aynı anda kullanmaz.

## v4.2

- **Windows çökmesi (0xC0000005, "bellek şu olamaz written") düzeltmeleri.**
  - Çökme penceresi artık açılmaz; açılınca eğitim işlemi "Tamam"a basılana kadar asılı kalıyordu.
  - Çökmenin olduğu satır log.txt'ye yazılır (faulthandler) ve Model sekmesindeki hata kartında görünür.
  - Çökme algılanınca **güvenli mod** açılır (workers 0, batch 4, AMP kapalı) ve tur bir kez kendiliğinden
    yeniden başlar. Model sekmesindeki kartla kapatılabilir.
  - Windows'ta `workers` varsayılanı 0 oldu: her işçi PyTorch'u ayrıca yüklüyordu (sanal bellek hatası ve
    çökmelerin en sık sebebi). OpenCV'nin iş parçacıkları eğitim sürecinde kapatıldı (PyTorch ile çakışmasın).
- **Veri bölümü (eğitim / doğrulama / test).** Model sekmesinde ve Ayarlar › Veri bölümü'nde: etiketli karelerin
  nasıl ayrıldığı çubuk ve tabloyla, her kümenin ne işe yaradığı tek cümleyle. Hazır seçenekler **80/10/10**
  (varsayılan) ve **70/15/15**, istersen özel oran ve tampon. Komut satırından: `bolum = 70/15/15`.
  Tampon kaç etiketli kareyi boşa harcıyorsa yazılır.
- **Açıklanabilirlik: "Neden taşıt?"** Bir kutu seçince Etiket sekmesinde: güven (kalibre ve ham) ve kalite puanı,
  aynı yerde başka sınıf adayı var mı, boyutun etiketli sınıflara uyumu, önceki ve sonraki karede aynı yerde ne var
  ve etiketli verideki en benzer örnekler (küçük resimlerle). Lehine/aleyhine kanıt sayısıyla tek cümlelik özet.
  Modelin içine bakan ısı haritası gibi yöntemler ekran kartı ister; bu sürümde yok.
- **Tur raporu** (Model sekmesi › Tur raporu): her turun verisi (eğitim/doğrulama/test kare ve insan/taşıt sayıları,
  model bekleyen, etiketsiz, tampon), başarımı (sınıf başına TP, FP, FN, precision, recall, F1, AP50, AP50-95),
  karışıklık tablosu, eğitim ayrıntısı ve seçtiğin bir önceki turla farkı ("+100 kare, +30 insan, +40 taşıt").
  Test seti değiştiyse uyarır. Bütün turlar tek tabloda.
- **Kılavuz:** kavramlar (tohum, eğitim, doğrulama, test, tampon, bölüm) ve kopyala-yapıştır komutlar: başlatma,
  tünel, tünel kurulumu, durdurma, sürüm kontrolü, YOLO modelini indirme (Python ile ya da doğrudan), ekran kartı
  kontrolü, kare çıkarma, log'a bakma, yeni sürüm kurma, ziyaretçi zip'ini açma. Komutlar bu bilgisayardaki gerçek
  klasörlerle doldurulur.
- **Ziyaretçi ekranı hızlandı.** Tünelden gelen ziyaretçiye 4K kare aynı çözünürlükte ama JPEG kalite 80 ile gider
  (yaklaşık yarı boyut; bir kez üretilip saklanır). Sıradaki iki kare önceden iner. Ziyaretçinin durum sorgusu
  2 yerine 15 saniyede bir. Ziyaretçi listesi her karede ayrı dosya açmıyor.
- **Ziyaretçinin kendi kopyası:** zip açınca tek klasör çıkar: `images/`, `labels/`, `classes.txt`, `data.yaml`
  (Ultralytics doğrudan eğitebilir). "Bilgisayarımda klasör seç" de aynı düzende ve orijinal kalitede yazar.
- **Tohum** her yerde açıklandı: model yokken videonun her yerinden eşit aralıkla seçilen ilk kareler.
- **Filtreler göreli:** her filtre o sorunu en çok taşıyan karelerin en çok %20'sini gösterir (v4.1'de neredeyse her
  kare her filtreye giriyordu).
- **Ayarlar sekmeli:** Temel · Veri bölümü · Öneri sırası · Gelişmiş · Komut satırı.

## v4.1: güven görünür, "model neden önerdi" filtreleri

- **Kutularda güven.** Modelin koyduğu her kutunun üstünde ve sağdaki kutu listesinde güveni yazar
  (ör. "taşıt 0,61"). v4.0'a kadar M karelerinde güven görünmüyordu, çünkü etiket dosyası güven taşımaz;
  artık kutu modelin tahminiyle eşleştirilip güveni geri getirilir. Kutuyu değiştirirsen güven kalkar
  (kutu artık senin).
- **Eşik bu karede ne yapıyor?** Kutu listesinin altında: kaç model kutusu gösteriliyor, en düşük güveni ne,
  eşiğin hemen altında (eşiğin yarısı ile eşik arası) kaç aday gizli kaldı ve hangi sınıftan. Eşiği değiştirince
  etkisini burada görürsün. Gizli adayları C ile gösterir, boşta tıklayarak eklersin.
- **MODEL ÖNERDİ filtreleri.** Listenin üstünde: Güveni düşük · Komşu karelerle tutarsız · Önceki modelle
  çelişiyor · Kutu sorunu (çakışma, sınıf karışıklığı, kesik/örtülü nesne) · Az etiketlenen sınıf ·
  **Gizli <sınıf> adayı** (model nesneyi gördü ama eşiğin altında kaldı: büyük olasılıkla eksik nesne; en olası
  kare en üstte) · Model emin. Her filtrenin yanında kaç kare olduğu yazar. D ile ilerlerken filtre içinde kalırsın.
- **Düzeltme:** test seti satırı artık gerçekte nasıl seçildiğini yazıyor ("tüm karelerden" / "etiketlilerden").

## v4.0: etiketçi modu (arkadaşların etiketler, sen eğitirsin)

### Kurulum (bir kez)

Cloudflare'in tünel programını kur (hesap gerekmez). PowerShell'de:

    winget install --id Cloudflare.cloudflared

Sonra PowerShell'i kapatıp yeniden aç. (winget yoksa cloudflared-windows-amd64.exe dosyasını Cloudflare'in GitHub
sayfasından indirip adını cloudflared.exe yap ve proje köküne, run.py / app.py'nin yanına koy.)

### Her seferinde

    python app.py --images "C:\...\Ornek-Veri-1_1000" --tunel

Terminalde "[Tünel] Açık: https://....trycloudflare.com" satırı çıkar. Model ve eğitim sekmesinde **Etiketçiler**
bölümünden arkadaşının adını yazıp **Link oluştur**'a bas; link panoya kopyalanır, ona gönder.

- **Adres her açılışta değişir.** Programı yeniden başlatınca linkleri panelden tekrar kopyalayıp gönder
  (kişinin gizli anahtarı değişmez, yalnızca baştaki adres değişir).
- **Dizüstün açık kalmalı;** program onda çalışır. Eğitim sürerken de etiketleme yapılabilir.
- 4K kareler 3-5 MB olduğu için açılma hızı senin internetinin yükleme hızına bağlıdır.

### Kurallar

- **Roller.** Yalnızca bu bilgisayardan (127.0.0.1) gelen istekler yöneticidir. Tünelden gelen istekler hiçbir zaman
  yönetici olamaz (Cloudflare her isteğe kendi başlığını ekler). Etiketçi yalnızca Etiket sekmesini görür; eğitim,
  ayarlar, test seti, Kılavuz ve dışa aktarma uçları sunucuda da kapalıdır.
- **Kişiye özel link ve iki yetki.** Yeni davette "İnceleme kuyruğuna" seçilirse arkadaşın kayıtları
  `<calisma>/inceleme/` klasörüne gider ve Ayarlar → Etiketçiler → İnceleme bekleyen etiketler bölümünde
  kutularını görüp onaylayana kadar ana eğitim etiketlerine karışmaz. "Doğrudan ana etiketlere" seçilirse
  kayıtlar anında ana etiket klasörüne gider. Eski davetler doğrudan kayıt davranışını korur.
  Linkteki anahtar ilk girişte çereze taşınır ve adres çubuğundan silinir. Panelde
  **Erişimi kapat** ile bir kişiyi anında dışarıda bırakırsın; etiketledikleri silinmez.
- **Kare ayırma.** Biri bir kareyi açınca o kare 10 dakika ona ayrılır; başkası açamaz ve listesinde görmez.
  Başka kareye geçince ya da kaydedince serbest kalır.
- **Test ve tampon kareleri** yalnızca sende. Arkadaşların listesinde hiç görünmez. Test seti onaylanmadan
  arkadaşların etiketleme yapamaz.
- **Z rozeti.** Arkadaşının etiketlediği kareler listede **Z** rozetiyle görünür; tıklayınca **Z (Ahmet)** olur.
  Arkadaşının ekranında da sağ üstte **Z**, tıklayınca **Z (adı)** yazar.
- **Kişi başına kayıt.** Panelde herkesin kare sayısı, kare başına süresi ve model önerisini değiştirme oranı görünür.
  Davranış kaydında kullanıcı "Z:Ahmet" olarak geçer.
- **Tutarlılık.** Karelerin %5'i iki kişiye verilir. İkinci kişi birincinin kutularını (ve model önerisini)
  görmeden çizer; ikinci etiket asıl etiketin yerine geçmez, `<calisma>/tutarlilik/` içinde ayrı saklanır.
  Panel iki kişinin uyumunu (aynı nesneleri aynı sınıfla bulma oranı, F1) ve kutu kenarlarının uyumunu (IoU) gösterir.
  Uyum %80'in altındaysa kutu çizme kuralını birlikte netleştirin.
- **Arkadaşının kendi kopyası.** Etiket sekmesindeki **Bilgisayarımda klasör seç** ile bir klasör seçerse, kaydettiği
  her kare resim ve YOLO .txt olarak oraya da yazılır (Chrome ve Edge). Brave ve Firefox bu özelliği desteklemez;
  onlar **Hepsini indir (zip)** ile etiketlediklerini tek dosyada alır.

Kayıtlar: `<calisma>/etiketci.json` (kişiler ve kimin hangi kareyi etiketlediği), `<calisma>/tutarlilik/`.

### Kalıcı Cloudflare tüneli (kendi alan adınla)

Cloudflare hesabına eklenmiş, DNS yönetimi Cloudflare'de olan bir alan adı gereklidir. Quick Tunnel adresi
`trycloudflare.com` altında geçicidir. Windows PowerShell'de `cloudflared tunnel login` ve
`cloudflared tunnel create etiketleyici` çalıştır; verilen UUID'yi ve JSON kimlik dosyası yolunu kaydet.
`%USERPROFILE%\.cloudflared\config.yml` dosyasını şu içerikle oluştur (UUID, kullanıcı ve alan adını değiştir):

```yaml
tunnel: UUID
credentials-file: C:\Users\KULLANICI\.cloudflared\UUID.json
ingress:
  - hostname: etiket.ornek.com
    service: http://127.0.0.1:5000
  - service: http_status:404
```

`cloudflared tunnel route dns etiketleyici etiket.ornek.com` komutunu bir kez çalıştır.
Sonraki açılışlarda iki ayrı PowerShell penceresi kullan:

```powershell
python app.py --images "C:\veri\images" --public-url https://etiket.ornek.com
cloudflared tunnel run etiketleyici
```

İkinci komut ayrı pencerede çalışır. `--tunel` seçeneğini bu kurulumda kullanma: o geçici bir adres üretir.
Adres sabit kalır; bilgisayar, uygulama ve tünel açık olduğu sürece arkadaşların erişebilir.
Cloudflare tüneli Windows hizmeti olarak da çalıştırılabilir; hizmetin yapılandırma ve kimlik dosyası
yollarını Cloudflare belgelerine göre ayarlamak gerekir.

## v3.9 (Faz 4): güven kalibrasyonu ve tam belirsizlik puanı

- **Neden?** YOLO'nun güveni gerçek bir olasılık değildir; genellikle aşırı güvenlidir. Test verisinde ham güveni
  0,80–0,87 olan kutuların yalnızca %38'inin doğru çıktığı görüldü. Bu puanla eşik seçmek, kararsızlığı ölçmek ya
  da modelin kendi etiketine güvenmek yanıltıcıdır.
- **Nasıl?** Her eğitimden sonra doğrulama karelerinde (eğitimde kullanılmayan kareler) modelin kutuları gerçek
  etiketlerle eşleştirilir ve sınıf başına bir düzeltme öğrenilir (kalibrasyon.py). Test seti bu işte kullanılmaz;
  yalnızca kalibrasyonun ne kadar işe yaradığını (ECE, MCE) ölçmek için kullanılır.
- **Yöntem (Ayarlar → Güven kalibrasyonu):**
  - *Sıcaklık, yetmezse Platt* (varsayılan): önce sıcaklık ölçekleme (tek parametre T) denenir. Model her güven
    seviyesinde sistematik iyimserse sıcaklık bunu düzeltemez; o sınıf için Platt (eğim + kayma) seçilir.
    Seçim yalnızca doğrulama karelerine bakılarak yapılır.
  - *Yalnızca sıcaklık*, *Platt*, *izotonik regresyon* (çok veri ister) ve *kapalı* da seçilebilir.
- **Ne değişti?** Etiketsiz karelerdeki bütün kararlar kalibre güvenle verilir: ön etiket eşiği, kararsızlık,
  entropi, pseudo label kalitesi ve seviyeler. **Ön etiket eşiği artık bir olasılıktır**: 0,55 = "yaklaşık %55
  olasılıkla doğru". Aynı eşikte eskisinden daha az ama daha doğru kutu görürsün. Daha çok kutu istersen eşiği
  düşür; en iyi eşiği Kılavuz sayfası gösterir.
- **Ne değişmedi?** Öğrenme eğrisi (mAP) ham çıktıyla ölçülür. Sıcaklık ve Platt sınıf içinde sırayı değiştirmediği
  için mAP zaten aynı kalır; denemede birebir aynı çıktı.
- **Tam belirsizlik puanı (Modül 2).** Yıldızları belirleyen puan artık on bileşenden oluşur ve hiçbiri ham güveni
  kullanmaz: kalibre kararsızlık, entropi, öğretmen-öğrenci anlaşmazlığı, pseudo label kalitesi, kopya, titreme,
  oynaklık ve üç yeni bileşen: **sınıf karışıyor** (aynı yerde farklı sınıf ya da önceki model başka sınıf demiş),
  **nesneler kesik ya da örtülü** (konum belirsizliği) ve **kutu kenarları oynuyor** (kutu kararlılığı).
- **Kılavuz'da yeni bölüm:** "Güven kalibrasyonu": güvenilirlik diyagramı (önce / sonra), sınıf başına ECE ve MCE,
  seçilen yöntem ve canlı bir örnek. Eski turlarda "Test tahminlerini hazırla" düğmesi kalibrasyonu da ölçer
  (yalnızca teşhis; o turun önerileri değişmez, kalibrasyon bir sonraki eğitimde uygulanır).
- **Maliyet:** eğitimden sonra doğrulama karelerinde bir tahmin geçişi (varsayılan en çok 80 kare;
  `kalibrasyon_kare` ayarı). Kalibrasyonun kendisi işlemcide birkaç milisaniye sürer; ek VRAM yoktur.
- **Kutu biçimi:** `kareler/*.json` içindeki her kutu `[x1, y1, x2, y2, sınıf, kalibre güven, kalite puanı, ham güven]`.
  Eski dosyalar (6 ya da 7 değerli) okunmaya devam eder.

## v3.8 (Faz 2 + Faz 3)

### Faz 2: öncelik puanı ve akıllı sıralama

- **Öncelik puanı modüler (oncelik.py).** Hangi karenin önce gösterileceği tek formülle değil, bağımsız
  bileşenlerin ağırlıklı toplamıyla belirlenir. Yeni bileşen eklemek bir fonksiyon yazıp `@bilesen` ile
  işaretlemekten ibarettir. Ağırlıklar Ayarlar penceresinden ve `<calisma>/oncelik.json` dosyasından ayarlanır.
- **Sınıf dengesi.** Az etiketlenmiş sınıfı içeren kareler öne alınır (ters frekans ağırlığı). Sınıf histogramı
  her kayıtta anında güncellenir.
- **Sayı yerine yıldız.** Listedeki 0,82 gibi puanlar kaldırıldı; beş kademeli yıldız ve Etiket sekmesinde
  "Bu kare neden gösteriliyor?" paneli geldi (sebepler doğal dille yazılı).

### Faz 3: pseudo label kalitesi, üç seviye, öğretmen-öğrenci

- **Öğretmen-öğrenci (ek maliyet yok).** Öğretmen, bir önceki turun modelidir. Yeniden çıkarım yapılmaz:
  o turun tahminleri zaten diskte durur, iki liste karşılaştırılır. İki model aynı karede farklı şeyler
  görüyorsa kare öncelikli kontrole girer. Deep Ensemble'ın faydası 6 GB ekran kartında bedava elde edilir.
- **Self Check.** Anlaşmazlığın turlar boyunca hareketli ortalaması tutulur (oynaklık). Tek turda değil,
  sürekli kararsız kalan kareler yakalanır.
- **Pseudo Label Quality (PQ).** Her kutu bir kalite puanı alır: güven, öğretmenle uyuşma, kutu kararlılığı
  (IoU), çakışma şüphesi ve boyut makullüğü (o sınıfın etiketli verideki ortanca boyutuna göre).
  Kutu puanları `kareler/*.json` içinde 7. değer olarak saklanır.
- **Üç seviye (Modül 3).** Kare puanına göre: **AI çok emin** / **AI orta emin** / **AI emin değil**.
  Seviye, Etiket sekmesindeki panelde ve listedeki M rozetinin renginde görünür. Sınırlar Ayarlar'dan
  değiştirilir (`pq_yuksek`, `pq_dusuk`).
- **Smart Validation.** Model kendi etiketini sorgular: kalite puanı `pq_kutu_esigi`nin altındaki kutular
  etiket dosyasına hiç yazılmaz. Böylece o kutular eğitime girmez ve kullanıcının silmesi gerekmez.
- **Otomatik kabul (isteğe bağlı).** "AI çok emin" kareler tek tıkla doğrudan kabul edilebilir: etiketleri
  yazılır, M işareti konmaz, bir sonraki eğitime katılırlar. En az iki başarılı tur gerekir; kabul edilen
  kareler listelenir ve **tek tıkla geri alınır**. Varsayılan olarak hiçbir şey otomatik kabul edilmez.
- **Seviyeye göre etiketleme.** "Yalnızca emin olduklarını" düğmesi, yalnızca seviye 1 ve 2 kareleri M olarak
  etiketler; emin olunmayanlar kullanıcıya bırakılır.
- **Yeni öncelik bileşenleri:** model kendi etiketine güvenmiyor (0,10), iki model anlaşamıyor (0,15),
  her eğitimde değişiyor (0,05). Diğer ağırlıklar bu üçü için yeniden dengelendi.

**Geriye dönük uyumluluk:** eski turların özet dosyalarında yeni ölçüler yoktur; o bileşenler atlanır ve kalan
ağırlıklar normalize edilir. Seviye bilgisi olmayan turlarda eski "Evet, etiketle" kartı gösterilir.
Öğretmen karşılaştırması ilk turda yapılamaz (karşılaştıracak önceki tur yoktur), ikinci turdan itibaren başlar.

## v3.7'de neler değişti (Faz 1)

- **Büyüteç kaldırıldı.** Kutu çizerken ve köşe tutarken imlecin yanında çıkan büyütülmüş görüntü artık yok; fare normal
  imleç olarak kalır. Kenarı piksel piksel oturtmak için tekerlekle yakınlaştır ya da kutuyu seçip ok tuşlarını kullan
  (1 piksel, Shift ile 10; Alt + ok ile boyut). B tuşu artık bir şey yapmaz.
- **Sol menü sadeleşti: üç kategori.** Her kare bunlardan birindedir, sayıları yanında yazar. Kategoriye tek tıklayınca
  o listenin ilk karesi açılır.
  - **MODEL ÖNERDİ**: modelin kutu önerdiği etiketsiz kareler ve M kareleri. Modelin en kararsız olduğu kare en üstte.
  - **ETİKETSİZ**: henüz ne etiketi ne model önerisi olan kareler. Önce test kareleri (T), sonra tohum kareler, sonra
    zaman sırası. Model yokken çalışma bu listede yürür.
  - **ONAYLANDI**: senin etiketlediğin ya da D ile onayladığın kareler.

  Test seti, tampon, denetim ve öncelik eskisi gibi çalışır; yalnızca ayrı liste olarak gösterilmez. Rozetler (T, D, M, –)
  ve görüntünün üstündeki şerit karenin türünü söyler. Tampon kareler hiç kullanılmadığı için listelerde görünmez.
- **Daha az tıklama.** Başlıktaki **✓ Onayla · sonraki** düğmesi D ile aynıdır. Bir iş listesi bitince (ör. MODEL ÖNERDİ)
  program öteki iş listesine (ETİKETSİZ) kendiliğinden geçer.
- **Davranış kaydı.** Her kaydetmede `<çalışma klasörü>/davranis.jsonl` dosyasına bir satır yazılır: karede geçen
  süre, eklenen / model adayından eklenen / silinen / taşınan / boyutu değişen / sınıfı değişen kutu sayısı ve geri
  alma sayısı (ayrı ayrı). Ayrıca karenin açılıştaki kutuları kayıttakilerle karşılaştırılır: modelin her kutusu için
  "onaylandı / düzeltildi / sınıfı değişti / silindi", kullanıcının çizdiği her yeni kutu için "model kaçırdı".
  Model sekmesindeki "davranış kaydı CSV" bağlantısıyla Excel'e alınır. Sonraki sürümlerde öncelik puanı ve sınıfa
  göre ayarlar bu kayıttan öğrenecek. Birden çok kişi etiketliyorsa `--kullanici ad` ile başlat (varsayılan:
  bilgisayardaki oturum adı). Eski `emek.jsonl` ve "İnsan emeği" özeti aynen sürer.
- Başlıkta "v3.7" yazar.

## v3.6'da neler değişti

- **Donma düzeltildi.** Arayüz her 2 saniyede bir durum bilgisi ister. v3.5'te bu istek, etiket klasörünü her resim için
  bir kez baştan tarıyordu (1.000 karede yaklaşık 1.100 tarama) ve bu sırada kaydetme ile kare geçişi bekliyordu.
  Artık klasör 2 saniyede en fazla bir kez taranır. 1.000 karelik denemede istek 887 ms'den 6 ms'ye indi.
- **Kılavuz çizgileri hafifledi.** Görüntü üç katmanda çizilir: resim, kutular, kılavuz çizgileri ve büyüteç.
  Fare kıpırdayınca yalnızca en üst katman çizilir; 4K resim yalnızca yakınlaştırma ve kaydırmada yeniden çizilir.
- **Kopya ve grup kutular azaldı.** Model önerileri sana gösterilmeden önce iki filtreden geçer:
  grup kutusu filtresi (yan yana iki nesneyi birden içine alan büyük kutuyu atar) ve kopya kutu sınırı
  (aynı sınıftan %50'den fazla örtüşen iki öneriden düşük güvenlisini atar; v3.5'te bu sınır %70 idi).
  Eski modellerin önerilerine de uygulanır; M etiketlerine uygulanması için Model sekmesinde "M etiketlerini yenile"ye bas.
  Parça birleştirme de daha temkinli: kesik bir nesne yanındaki başka bir nesneyle tek kutuda birleşmez.
  Öğrenme eğrisi eski turlarla karşılaştırılabilsin diye ham model çıktısıyla ölçülmeye devam eder.
- **Kutuyu düzgün çizmek kolaylaştı.** Büyüteç (B ile aç/kapat), ok tuşlarıyla 1 ve 10 piksel kaydırma,
  Alt + ok ile kenar boyutlandırma, Tab ile üst üste binmiş kutular arasında gezinme.
  Dikkat: kutu seçiliyken → ve ← artık kutuyu kaydırır; sonraki kare için D'ye bas (ya da önce Esc ile seçimi kaldır).
- **Kılavuz sayfası.** Model sekmesindeki "Kılavuz" düğmesi yeni sekmede açılır: TP, FP, FN, precision, recall, F1,
  AP, mAP50, mAP50-95, karışıklık tablosu, MC Dropout ve Deep Ensemble; hepsi senin modelinin test sonuçlarıyla.
  Güven eşiği kaydırıcısıyla her eşikte sonuçları görürsün. v3.5 ile eğitilmiş modeller test tahminlerini
  saklamıyordu: sayfadaki "Test tahminlerini hazırla" düğmesi son modelle test karelerini bir kez tahmin eder
  (40 karede yaklaşık 1-2 dakika). Sonraki turlarda bu kendiliğinden yapılır.
- **Küçük işler.** Model sekmesinin başında sade bir "Kısaca" özeti var. Öneri listesindeki puanın üstüne gelince
  hesabı görünür (öncelik = 0,7 × kararsızlık + 0,3 × titreme). Başlıkta "v3.6" yazar.
- **Yeni ayarlar** (Gelişmiş): `oneri_nms` (kopya kutu sınırı, 0,5) ve `grup_filtre` (açık).

## Dosyalar

Klasör yapısı bu dosyanın başında; ayrıntı her klasörün README.md'sinde. Sık bakılanlar:

- run.py: sunucuyu başlatır (komut satırı seçenekleri); app.py aynı işi yapan kısa başlatıcı
- backend/api/: arayüzün çağırdığı uçlar (etiketleme, eğitim, video, ekip ...)
- backend/isciler/egitim.py: eğitim işçisi (sunucu kendisi başlatır, elle çalıştırma)
- backend/isciler/video_etiket.py: videoyu etiketle (takip, boşluk doldurma, geri/ileri bakış)
- backend/utils/ortak.py: ortak hesaplar (parçalama, mAP, titreme)
- backend/servisler/ekip/etiketci.py: etiketçi modu (roller, kare ayırma, sahiplik, tutarlılık)
- backend/servisler/tunel.py: Cloudflare hızlı tüneli
- backend/servisler/aktif_ogrenme/: kalibrasyon.py (sıcaklık, Platt, izotonik, ECE/MCE), oncelik.py (öncelik,
  yıldız ve sebep, pseudo label kalitesi), davranis.py (kullanıcı davranışı kaydı)
- testler/: birim testleri (`python -m pytest testler -q`, pytest gerekir)
- frontend/index.html: arayüz; frontend/kilavuz.html: Kılavuz sayfası (ölçütler ve canlı sonuçlar)
- scripts/sinif_sirasi_duzelt.py: sınıf sırasını Teknofest sırasına (tasit=0, insan=1) çevirir

## Çalıştırma

    python run.py --images "C:/veri/resimler"

(`python app.py --images ...` de çalışır.)

Tarayıcı: http://127.0.0.1:5000

Etiketler resimlerle AYNI klasörde durur: kare_1.jpg yanında kare_1.txt, sınıf listesi classes.txt.
Ayrı etiket klasörü istersen --labels ile verebilirsin. Modeller, tahminler ve ayarlar
`<resim klasörü>_calisma` klasörüne yazılır (değiştirmek için --calisma).

## LabelImg (.xml) etiketleri

Klasörde kare_1.jpg yanında kare_1.xml (Pascal VOC, LabelImg'in varsayılanı) ya da kare_1.json (LabelMe) varsa program onu kendiliğinden
YOLO formatına (kare_1.txt) çevirir; .xml olduğu gibi kalır. Sınıf adları classes.txt ile eşlenir
("Taşıt" = "tasit", "person" = "insan", "car" = "tasit" gibi); tanımadığı ad (örn. UAP) yeni sınıf olarak eklenir.
Bir seferde 5'ten fazla kare içe aktarılırsa otomatik eğitim bekletilir: birkaç kareye bakıp sınıflar doğruysa
Model sekmesinde "Otomatik eğitimi sürdür"e bas. .xml'i sonradan değiştirirsen aynı adlı .txt'yi sil, yeniden aktarılır.

## "Etiketleyeyim mi?" (toplu model etiketi)

Model eğitildikten sonra Model sekmesinde "Model, etiketsiz N kareye kutu önerdi. Bu kareleri etiketleyeyim mi?"
kartı çıkar. Evet dersen bu kareler modelin kutularıyla etiketlenir ve M ile işaretlenir. M kareler sen açıp
D ile onaylayana kadar eğitimde kullanılmaz (model kendi hatalarını öğrenmesin diye). Her yeni modelden sonra M kareler
yeni önerilerle kendiliğinden güncellenir; eşiği değiştirince "M etiketlerini yenile" ile hemen güncelleyebilirsin. MODEL ÖNERDİ listesi M kareleri
en şüpheliden başlayarak gösterir. Test, tampon ve denetim kareleri asla model tarafından etiketlenmez.

## Test seti nasıl seçilir

Program ilk açılışta sorar: test seti kaç kare olsun, nereden (etiketli karelerinden ya da tüm karelerden) ve
hangi kısımdan (sondan, baştan ya da karışık: videonun 4 farklı yerinden bloklar). Model sekmesi > Sayılar > "değiştir"
ile sonradan da değiştirilebilir; o zaman öğrenme eğrisi sıfırlanır.
Onaylayana kadar eğitim başlamaz; onaylayınca test seti sabitlenir. Her test karesinin önündeki ve arkasındaki
10 kare "tampon"dur, hiç kullanılmaz (test karesine çok benzeyen kareler eğitime girmesin).

## Hazır etiketli veri eklemek

Etiketli resimleri (aynı adlı .jpg + .txt çiftleri) uygulama açıkken bile klasöre atabilirsin.
Birkaç saniye içinde listeye girerler; açınca kutuları görünür ve eğitimde kullanılırlar.
Sınıf numaraları classes.txt ile aynı sırada olmalı (şu an insan=0, tasit=1).
Eşikler (ilk eğitim, tur büyüklüğü) elle değiştirmediysen güncel resim sayısına göre kendiliğinden ayarlanır.
Test seti: test karelerinden hiçbirini henüz etiketlemediysen, resim ekledikçe son %10'a göre yeniden seçilir;
etiketlemeye başladığın an ve ilk başarılı turdan sonra sabitlenir.

## Akış

1. Test seti: son %10 kare (ETİKETSİZ listesinin en üstünde, T rozetli). Elle, dikkatle etiketle. Eğitime hiç girmez,
   sadece her turdan sonra başarıyı (mAP) ölçmek için kullanılır. Hemen önündeki 10 kare "tampon"dur, hiç kullanılmaz.
2. Tohum kareler: ETİKETSİZ listesi test karelerinden sonra eşit aralıklarla seçilmiş 100 kare gösterir. Bunları elle etiketle.
3. Eşik dolunca (ve test seti tamamsa) ilk eğitim kendiliğinden başlar. Beklemeden başlatmak için Model sekmesinde "Şimdi eğit".
4. Model bitince kareler MODEL ÖNERDİ listesine geçer: en kararsız kareler önce. Model önerileri kesikli çizgiyle gelir.
   Yanlışları sil, eksikleri ekle, D ile onayla. Boş bir yere tıklarsan modelin o noktadaki aday kutusu eklenir.
5. Her "tur büyüklüğü" kadar yeni karede model önceki modelden devam ederek yeniden eğitilir.
   Eğitim sürerken etiketlemeye devam edebilirsin.
6. Model sekmesindeki öğrenme eğrisi düzleşince (art arda 3 turda artış 0,01'den az) otomatik eğitim durur.

Kare türleri: T = test, – = tampon, D = denetim (rastgele seçilir, model önerisi bilerek gizlenir).

## Kısayollar

W: tek kutu çiz (LabelImg gibi; kutu bitince düzenleme moduna döner) · S: düzenle modu · Q / E: önceki / sonraki sınıf
X: kılavuz çizgileri (imleçten resmin iki ucuna uzanan çizgiler) · C: model adayları · D: kaydet + sonraki
Ok tuşları: seçili kutuyu 1 piksel kaydır (Shift: 10) · Alt + ok: sağ / alt kenarı büyüt-küçült
Tab / Shift + Tab: kutular arasında gez (imleç üst üste kutuların üstündeyse yalnızca onlar arasında)

## Ayar komutu ve kopyalama

Ayarlar penceresinde "Ayarları kopyala" tüm ayarları okunur biçimde panoya kopyalar (yardım isterken yapıştır).
Alttaki "Ayar komutu" kutusuna `ayar = değer` satırları yapıştırıp "Uygula"ya basınca ayarlar değişir, sonuç satır satır yazılır.
Örnek:
    conf_on_etiket = 0.45
    tur_epoch = 30

## Ayarlar (Model sekmesi > Ayarlar)

Her ayarın altında açıklaması vardır. En önemlileri:

- İlk eğitim eşiği (100), tur büyüklüğü (verinin %5'i)
- İlk epoch (100) ve tur epoch (30) üst sınırdır: doğrulama başarısı 10 epoch üst üste artmazsa
  (erken durdurma sabrı) eğitim kendiliğinden biter, yani model öğrenmeyi bırakana kadar eğitilir.
- Model: yolo11n / yolo11s (6 GB için önerilen), parça boyutu (640), batch (-1 = otomatik)
- Ön etiket güven eşiği (0,25), seçim yöntemi (aktif / rastgele), kararsızlık ve titreme ağırlıkları (0,7 / 0,3)

Model, parça boyutu ya da sınıf listesi değişirse sonraki tur sıfırdan (ilk epoch ile) eğitilir.
Test seti ilk başarılı turdan sonra kilitlenir; öğrenme eğrisi hep aynı test setiyle ölçülsün diye.

## Rastgele ve aktif seçimi karşılaştırma deneyi

Etiket klasörünün iki kopyasını al (aynı test ve tohum etiketleriyle). Birini aktif, diğerini rastgele seçimle,
farklı resim klasörleriyle (kopya) çalıştır. Model sekmesinden iki eğriyi CSV olarak indirip Excel'de karşılaştır.

## Sorun giderme

- "Ekran kartı kullanılamıyor": PyTorch'un CUDA sürümü kurulu değil. Kontrol:
  python -c "import torch; print(torch.cuda.is_available())"  → True olmalı.
- yolo11n.pt'yi terminalden indirmek (yarıda kalırsa aynı komut kaldığı yerden devam eder):
  curl.exe -L -C - --retry 20 -o yolo11n.pt https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo11n.pt
  Doğru boyut: 5613764 bayt. "Model dosyası bozuk" hatasında dosyayı silip yeniden indir.
- Bellek hatası: Ayarlar'da batch'i 4 yap ya da daha küçük model seç (işçi önce kendisi küçültmeyi dener).
- Bilgisayar eğitimde çok yavaşlıyorsa: Ayarlar'da workers değerini 2 ya da 0 yap.
- Her turun ayrıntılı kaydı: <labels>_calisma/turlar/tur_XXX/log.txt
