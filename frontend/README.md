# frontend

Ortak `#toast` öğesi `#stage` dışında tutulur; böylece Etiketleme dışındaki sekmelerde de uyarılar görünür.
`kilavuz.html` ham analiz hazır değilken "Ham çıktı" düğmesini devre dışı bırakır.

## Kare Çıkarma sayfası (`?tab=kare`)

`#panel-kare` kabı: `#kcUst` (başlık + video seçimi), taşınan `#kareSecimPanel`, onun içinde `#kcTezgah`
(demo tezgâhı) ve `#kcKaynaklar`. İş başlatma/izleme `kare-secim.js` + `kare-secim.css` (yedi yöntem:
Çeşitli seç, Bulanık ele, Tekrar at, Eşit pencere, ★ Akıllı seç, Çelişenler, Az sınıf); kart ekleri, demolar ve
kaynakça `sayfalar/kare-cikarma.js` + `sayfalar/kare-cikarma.css`. Video `VM.video` ve `video-secildi` olayıyla
Video Merkezi'yle paylaşılır. Video sekmesinde yalnız `#vmKareGit` bağlantısı kaldı; `[data-sekme-git]` öğeleri
sayfa yenilemeden sekme değiştirir. Demo düğmeleri `data-geri-bildirim` taşır (ortak düğme geri bildirimi
birleştirmede bağlanacak). Kaynaklar yalnız doğrulanmış bağlantılardır (bkz. `sayfalar/README.md`).

## Bu klasör ne için?
Tarayıcıda çalışan arayüzün tamamı: HTML sayfaları, CSS ve JavaScript. Eskiden `static/` adını taşıyordu.
Flask bu klasörü `static_folder` olarak sunar, ama adres yolu `static_url_path="/static"` ile aynı kaldı:
tarayıcı dosyaları hâlâ `/static/...` adresinden ister. Arka uçtan (Python) ayrı bir klasör olması, arayüz
dosyalarının sunucu koduyla karışmamasını sağlar.

## İçindeki dosyalar
- `index.html` — ana uygulama: Etiketleme, Video, Model, SAHI, Eğitim, Raporlar, Kılavuz, Ayarlar sekmeleri. `/` adresi bunu döndürür (sunucu `</head>` öncesine tema betiği ekler).
- `kilavuz.html` — `/kilavuz`: kısayollar, kalibrasyon ve eşik grafikleri.
- `video.html` — `/video`: Videoda göster ve Video araçları sekmeleri; ikisi iframe ile `/takip-onizleme?embed=1` ve `/video-araclari?embed=1` açar.
- `takip_onizleme.html`, `video_araclari.html`, `video_etiket.html` — `/takip-onizleme`, `/video-araclari`, `/video-etiketle` sayfaları.
- `rapor.html` — tur raporu sayfası. `/rapor` adresi ana sayfaya yönlendirdiği için bu dosyaya yalnızca `/static/rapor.html` ile ulaşılıyor; kullanımı belirsiz.
- `video_araclari-inline.js`, `video_etiket-inline.js` — video araçlarını ana sayfada iframe yerine Shadow DOM içinde açar; stili `arac-gomulu.css`
  (gölgeye `ortak.css` de yüklenir: oradaki `main.duzen` bağımsız sayfa düzenini ezmek için kurallar `:host main.duzen`
  ile yazılır; sütunlar pencereye değil bölüm genişliğine göre). Bu bölümler `index.html`'de `blok tek-sutun`.
- `ortak.css`, `ortak.js` — v4.7 temel stil ve bağımsız sayfaların ortak üst menüsü (`?embed=1` ile menü gizlenir).
- `tasarim.css`, `tasarim.js` — v5.7 tasarım sistemi: renk token'ları, bölüm rayı, giriş hareketi, sayma.
- `model-secici.js` — tek aktif model (Paket 1): `/api/model/aktif`'i okur/yazar, `<select>` bağlar (`AktifModel.bagla`), değişince `aktif-model-degisti` olayı ve BroadcastChannel ile bütün sayfaları günceller.
  Yanıtlar sıra numarasıyla uygulanır (yalnızca en yeni istek). Kütüphane modelinin mAP50'si "doğrulama mAP50"
  diye yazılır (modelin kendi eğitimi), turlarınki düz "mAP50" (sabit test seti).
- `tema.js`, `temalar.css` — dört tema (`data-gorunum`) ve menü konumu (`data-menu`); tercih tarayıcının localStorage'ında.
- `glass-v58.css`, `experience-v58.js` — v5.8 cam yüzeyler; canlı GPU/eğitim okumaları ve çözünürlük rehberi.
- `egitim-sonuclari.css`, `egitim-sonuclari.js` — Eğitim sonuçları paneli (gerçek epoch kayıtlarından grafik) ve
  "İncelenen eğitim" seçicisinin yanındaki iki düğme (`#runToolbarActions`): `#runRename` (başlığı `#runAd` yerinde
  düzenler, `prompt()` yok; düzenlenirken `yukle()` detayı yeniden çizmez). Panel ölçüm kayıtlarını
  (`olcum`) listelemez; `kutuphane_kopyasi` kayıtlarında "best.pt sil" kapalıdır
- `index.html` tek klasör düzeni: `duzenKontrol()` sayfa açılışında bir kez `/api/veri_seti/duzen`'e bakar; eski düzende
  `#dlgDuzen` penceresini açar (o klasör için `localStorage['duzenErtele:<kök>']` yoksa) ve Ayarlar › Veri Klasörü'ne
  `#avkDuzen` durum satırı + "Bu klasörü yeni düzene taşı" düğmesi koyar. Etiketçi modunda çalışmaz.
  (→ `POST /api/egitim/<id>/ad`) ve `#runWeightDelete` (→ `POST /api/egitim/<id>/agirlik/sil`).
  Olay dinleyicileri belgeye bağlı, çünkü detay her yenilenişte yeniden yazılır. Liste yalnızca
  `model_mevcut` kayıtları gösterir; `#runShowMissing` kutusu dosyasızları geri getirir.
  Tuzak: `#dbKartlar` özeti bu filtreden değil, yanıttaki `ozet` alanından (bütün kayıtlar) yazılır —
  yoksa dosyası silinmiş kayıtlarda kartlar "0 kayıt / Son eğitim Henüz yok" deyip sayfanın geri kalanıyla
  çelişiyor.
- `fonts/` — yerel yazı tipleri (IBM Plex Sans, Space Grotesk; SIL OFL lisansları yanında).
- `tema-onizleme/` — Ayarlar → Tema kartlarındaki dört önizleme görseli.
- `themes/` — v5.6 öncesi beş eski tema CSS'i. Hiçbir sayfa yüklemiyor (kod içinde `themes/` geçmiyor).

## Buraya ne girer, ne girmez?
Girer: tarayıcının indirdiği her şey (HTML, CSS, JS, yazı tipi, görsel). Girmez: Python kodu (`backend/` ya da
kökteki modüller), kullanıcı verisi ve model ağırlıkları (`weights/`), belgeler (`docs/`).

## Bağımlılıklar
Hiçbir Python modülünü import etmez. Sayfalar sunucunun `/api/...` uçlarını çağırır; `backend.create_app()` bu klasörü
`app.static_folder` üzerinden okur (`index()` ve `send_from_directory` çağrıları).

## Dikkat
- Klasör adı `frontend`, URL yolu `/static`. HTML içindeki `/static/...` adreslerini değiştirme.
- Sayfaların çağırdığı `/api/...` adresleri değişmemeli; sunucu tarafında taşınan route'lar aynı URL'yi korumalı.
- Element id'leri JavaScript ve testler tarafından kullanılıyor; değiştirme.
- `tasarim.css` ve `temalar.css` içindeki yorumlarda eski `static/` adı geçiyor; yalnızca yorum.

## İleride yapılabilecekler
- `themes/` klasörü ve `rapor.html` kullanılmıyor gibi görünüyor; silinip silinmeyeceğine kullanıcı karar vermeli.


## A2 — Ortak model rozeti ve yenileme
`model-secici.js` altı bölüme aynı `.model-rozet` bileşenini ekler; `AktifModel.etiket()` ve `aktif-model-degisti` ile günceller.
SAHI elle dosya seçildiyse gerçek dosya yolunu, aktif moddaysa aktif model adını gösterir. Stil `tasarim.css` tokenlarını kullanır.
Etiketleme yönetici ekranındaki `oneriModelUyari`, `/api/durum.oneri_model` ile görünür. Yenile düğmesi `/api/mevcut_model_oneri` işini başlatır, iş boyunca devre dışıdır.
`disEkle` artık `/api/modeller/ekle` ile gerçek kütüphane kaydı açar ve listeyi yeniler; ekleme kendiliğinden eğitim/tahmin başlatmaz. Sınıf uyumsuzluğu toast ve seçicideki uyarıyla belirtilir.

## A3 — Ortak düğme geri bildirimi
`ortak-dugme.js` (`window.dugmeIsle`): `dugmeIsle(dugme, async () => {...}, { yukleniyor, basarili, degismedi, hata, mesaj })`
düğmenin `onclick`'ini bağlar; iş sürerken `aria-busy`/`aria-disabled` (odak düğmede kalır), bitince başarı/"Zaten güncel"
(`{degismedi:true}` ya da `false` dönerse)/hata durumu, 3,5 sn sonra eski yazı. `dugmeIsle.durum(dugme, {metin, kapali})`:
başka kod düğmenin yazısını/kilidini değiştirecekse bunu kullan (geri bildirim ekrandayken üstüne yazmaz).
`dugmeIsle.calistir(...)`: işi koddan başlatır. `mesaj: false`: hata zaten sayfada bir kutuda yazıyorsa toast açılmaz.
Dikkat: sarılan düğmeye sonradan düz `.onclick =` yazma, geri bildirimi ezer (test denetler). Dört sayfada defer'siz yüklenir.
`AktifModel.yukle({ zorla: true })`: yoldaki eski okumayı beklemeden yeni liste ister (Yenile, model ekleme, başka sekme haberi).

## C4 video seçenekleri

`kare-secim.js` video paneline tipik/kapsama/ppal düğmelerini ve aktif YOLO vektör seçeneğini ekler.
Mevcut kimlikler ve index.html korunur. Numpy kümeleme için paket kurulum uyarısı verilmez.

## G5 — Aktif Öğrenme Laboratuvarı
`sayfalar/al-lab.html`, `al-lab.js`, `al-lab.css` → `/al-lab` (ayrıntı: `sayfalar/README.md`). Menü bağlantısı iki yerde:
`sayfalar/al-lab-kopru.css` ve üretilen `sayfalar/al-lab-atlas/`, Atlas dersleri ve makale incelemelerini uygulamaya taşır.
`ortak.js` `SEKMELER`'de üçüncü öğesi yol olan `['al-lab', 'AL Laboratuvarı', '/al-lab']` (bu öğe `SAYFA_SEC` çağırmaz, gerçek
bağlantıdır) ve `index.html #anaSekmeler`'de `<a class="sekme yalniz-yonetici" data-sekme="al-lab" href="/al-lab">`.
Tuzak: index.html `#anaSekmeler .sekme` öğelerinin hepsine `onclick = sayfaSec(...)` bağlar; `tasarim.js` `a.sekme[href]`
öğelerinden bu işleyiciyi kaldırır, yoksa bağlantı önce Etiketleme'ye geçip geçmişi bozar. Sol menü simgesi `temalar.css`
(`[data-sekme="al-lab"]`).

## G2/G3 — Etiketleme açıklamaları
`sayfalar/neden-panel.js` öncelik katkısı, ham değer, kaynak ve iki ondalıklı kosinüs benzerliği gösterir.
`sayfalar/isi-haritasi.js` seçili kutu için varsayılan 200 maskeli D-RISE benzeri kaplamayı açıp kapatır; etiketleme ekranında 500, 1000 veya 2000 maske seçilebilir.
Her iki panelin stilleri `tasarim.css` içindedir; yönetici uçları etiketçi erişimine kapalıdır.
# Kare çıkarma metinleri

Yöntem kartları genel veri setleri için yazılır; Tipik, Kapsama ve PPAL notları yöntemin kendi ölçüsünü açıklar.

Etiketleme ekranındaki tek satırlık yöntem düğmeleri `/api/ayarlar` üzerinden veri seti kuyruğunu yeniden sıralar.
Kare Çıkarma SAHI demosu model adını, doğru/yanlış/kaçırılan sayılarını ve farklı çizgi biçimli kutuları gösterir.

Model seçici eğitilmiş ve hazır COCO modellerini ayırır; uyumsuz sınıflarda Model sekmesine geçiş düğmesi gösterir.
