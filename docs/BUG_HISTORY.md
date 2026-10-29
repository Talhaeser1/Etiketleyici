## Model > "Modelle video tarama" (ve Video > "Video kesme") yerleşimi bozuktu

- **Belirti:** Bölüme kaydırınca başlık ve açıklama formun üstüne biniyordu; form ~410 px dar bir sütuna sıkışıyordu;
  zaman şeridi lejantı "model buldudoldurulduyok" diye birleşik görünüyordu.
- **Neden 1 (üst üste binme):** `tasarim.css` geniş ekranda (>1280 px) `.blok-bas`'ı `position: sticky` yapar; normalde
  başlık kendi sol sütunundadır. Bu iki bölüm `glass-v58.css`'te `:has()` ile tek sütuna zorlanmıştı ama başlık yapışkan
  kaldı: aynı sütunda, ~1600 px'lik form kaydırılırken üstünde sabit duruyordu.
- **Neden 2 (dar sütun):** Gömülü sayfa Shadow DOM'a `ortak.css`'i de yükler. Oradaki bağımsız sayfa düzeni
  `main.duzen { grid-template-columns: minmax(330px, 410px) 1fr; max-width: 1260px; padding: … }`, gömülü betiğin kendi
  `.duzen` kuralından daha özgül olduğu için kazanıyordu; ayrıca sütun geçişi pencere genişliğine bağlıydı.
- **Neden 3 (lejant):** lejant stili yalnızca `body.arac .lejant` altındaydı; gölgede `body.arac` yok.
- **Düzeltme:** iki bölüm `class="blok tek-sutun"`: tek sütun, başlık normal akışta (`tasarim.css`); `:has()` kuralı
  kaldırıldı. `arac-gomulu.css`: `:host` kapsayıcı sorgusu (`container-type: inline-size`), `:host main.duzen` ile
  ortak.css'ten özgül düzen: dar bölümde tek sütun, ≥1100 px bölümde form + durum iki sütun; lejant kuralları.
  Bağımsız sayfalar (`/video-etiketle`, `/video-araclari`) `arac-gomulu.css` yüklemediği için değişmedi.

## Refactor sonrası — "Failed to fetch" (Video → Yolu aç, Veri kaynağı → Bu klasörleri kullan)

- **Belirti:** İki düğme "Failed to fetch" gösterdi.
- **İnceleme:** Bu proje klasöründen başlatılan gerçek sunucuda (`run.py`) iki istek HTTP düzeyinde ve headless Chrome'da
  (CDP ile Network/Console kaydı) yeniden üretildi: `POST /api/video/yol` (boşluklu ve Türkçe karakterli yolda kısa
  video) ve `POST /api/veri_seti/sec` (`{"mod": "ayni", "yol": ...}`; geçici klasör ve testt3) — ikisi de 200, JSON
  geçerli, sunucu ayakta. Olay günlüğünde python çökmesi yok; kodda sunucuyu kapatan yol yok. "Failed to fetch"
  yalnızca sunucu çalışmıyorken yeniden üretilebildi (`net::ERR_CONNECTION_REFUSED`): istek anında sayfanın bağlı
  olduğu sunucu yoktu (kapanmış / yeniden başlatılmış / başka port). Kodda bu belirtiyi üreten bir hata bulunamadı.
- **Düzeltme (teşhis edilebilirlik):** `api()` yardımcıları (index.html ve 5 bağımsız sayfa/inline betik) bağlantı
  hatasını ("Sunucuya ulaşılamadı (URL) …"), HTTP hatasını (sunucunun mesajı / "Sunucu hatası (kod)") ve JSON olmayan
  yanıtı ayrı bildirir. Önceden bağlantı hatası çıplak "Failed to fetch" idi; JSON olmayan başarılı yanıt sessizce `{}`
  oluyordu.

## Refactor sonrası — video_etiket.isle(): tanımsız `job` (NameError)

- **Belirti:** Takip kapalı "videoda göster" işinde, etiket dosyası (`<önek>_fNNNNNN.txt`) olan ilk karede iş
  `NameError: name 'job' is not defined` ile düşüyordu (refactor öncesinden; "Failed to fetch" ile ilgisi yok: işçi ayrı
  süreçtir, sunucuyu etkilemez).
- **Neden:** `isle()` sınıf listesini çağıranın değişkeni `job`'dan okuyordu; `isle()` içinde böyle bir ad yok.
- **Düzeltme:** liste ayar sözlüğünden (`a["siniflar"]`; `videoda_goster()` oraya koyuyor). Test:
  `test_takip_kapali_kullanici_etiketlerini_cizer`.

## v5.12.1 — Ayarlar'da sayfanın kendisi kayıyordu (üst bar ekrandan çıkıyordu)

- **Belirti:** AI Studio Pro ve Classic Dark'ta Ayarlar → Tema'ya kaydırınca `<html>` 110 px kayıyor, üst bar görünmez oluyordu (`documentElement.scrollHeight` pencereden 40–973 px uzun).
- **Neden:** Tema seçicideki görünmez `<legend class="gorunmez">` `position: absolute` idi ve kaydırılan `<aside>` içinde konumlu atası yoktu. Kapsayıcı blok belgenin kendisi olunca öğe `<aside>`'ın kırpmasından kaçıp belgeyi uzattı; `scrollIntoView` ("Bu sayfada" bağlantıları da kullanır) bu yüzden `<html>`'i kaydırdı. Spatial'da `backdrop-filter`, Mission Control'de `position: relative` tesadüfen kapsayıcı blok oluşturduğu için orada görünmedi.
- **Düzeltme:** `.tema-bolumu`, `.tema-secici`, `.menu-secici` `position: relative`. Ölçüm: 208 ölçümün hiçbirinde `<html>` kaymıyor.

## v5.12.1 — Önceden var olan taşmalar (tema öncesinden)

- **Kılavuz sayfası 214–476 px yatay taşıyordu:** `.komut` grid öğesi varsayılan `min-width: auto` yüzünden en uzun `<pre>` satırına göre genişliyor, `<pre>`'nin `overflow-x: auto`'su hiç devreye girmiyordu. `min-width: 0` eklendi.
- **Etiketleme yan panelinde uzun klasör yolu ekran dışına çıkıyordu:** `#panel-etiketleme { overflow-wrap: anywhere }`.
- **Eğitim → veri bölünmesi tablosu mobilde kutusundan 47 px genişti** (Mission Control'ün eş aralıklı rakamlarıyla ekranı 2 px taşırıyordu): `#mdBolum { overflow-x: auto }`.
- **"Link oluştur" düğmesi iki satıra bölünüyordu:** `#ekipEkle { flex: none; white-space: nowrap }`.
- **Dört ölçülük satırda sonuncusu tek başına alt satıra düşüyordu** (auto-fit 3+1): `.olculer` dört öğede 4 sütun / 2×2.
- **AI Studio Pro'da seçili kare listede okunmuyordu** (v5.12.1 geliştirmesi sırasında): ortak `:is()` listesindeki `.item.cur .yildiz b` seçicisi özgüllüğü yükseltip tema kuralını eziyordu; tema kuralı `#list` ile kapsandı.

## v5.12 — AI Studio Pro sol menüsü çalışma alanını daraltıyordu

- **Belirti:** AI Studio Pro'da Etiketleme tuvali 1440 px ekranda ~690 px, diğer temalarda 890–910 px. Model ve Eğitim sayfalarında model satırları kırılıyordu ("YOLO11n (nano)", "~2 GB VRAM" iki satıra bölünüyordu).
- **Neden:** Sol menü kuralı (`temalar.css`, `min-width: 1100px`) bütün sekmelerde açıktı ve 200 px sütun alıyordu. Etiketleme ızgarasında sol liste (230 px) ve sağ panel (300 px) sabit olduğundan kaybın hepsi tuvalden çıkıyordu. Tam sayfa sekmelerde ise sayfanın kendi bölüm listesi (220 px) de durduğu için iki sol menü üst üste geliyordu.
- **Düzeltme:** Sol menü artık yalnızca `body[data-sekme]:not([data-sekme="etiketleme"])` için geçerli. 1100–1499 px arasında AI Studio Pro bölüm listesini gizliyor. Ölçülen: tuval 1440 px'te 890 px (temasız taban değerle aynı), içerik sütunu 1125 px.
- **Ayrıca:** Spatial'da seçili tema kartının vurgu kenarı kayboluyordu. Kimlik seçici içeren bir `:is()` listesi özgüllüğü yükseltip `.tema-kart:has(input:checked)` kuralını eziyordu; `.tema-kart` ayrı bir kurala alındı.

## v5.11 — Aktif öğrenme başlangıç ağırlığı

Önceki seçim yalnız DURUM.son_basarili kaydına bakıyor, parça boyutu değişince veya tam kare pipeline modeli kullanıldığında başlangıç modeline dönüyordu. Ortak eğitim geçmişindeki uyumlu mevcut ağırlıklar artık seçilir. Seçili model, sınıflar ve sınıf sırası korunur; eğitim işçisi gerçek model sınıflarını da doğrular. Yeni tur epoch sayacı yeniden başlar; bu checkpoint ağırlıklarıyla yeni optimizasyon turudur, optimizer/yarım epoch resume değildir.

## v5.10 — Tamamlanmış eğitim görünmüyordu

Kök neden: özet ve CSV yalnız aktif öğrenmenin durum.json/turlar kayıtlarını okuyordu; pipeline web_isler ve çıktı/models altında ayrı kayıt tutuyordu. Bellekteki iş kaydı uygulama kapanınca kayboluyordu. Ortak egitim_gecmisi okuyucusu ve diskten durum kurtarma eklendi. Sıfır metrikler korunur; BOM okunur; örnek sonuc.json gerçek eğitim sayılmaz; aynı model yolu iki kez sayılmaz. CSV varsa tamamlanan epoch kaynağı CSV'dir. /rapor artık yeni eğitim ekranına yönlenir.


## Images and YOLO labels not visible (static/index.html)
- Symptom: empty image list, no image on canvas, no boxes; dataset, `/api/info`, `/api/image/*` and `/api/labels/*` were all fine (HTTP 200, correct data).
- Root cause: the "Veri Seti Seç" dialog markup (`#kurulum`) was placed after the main `</script>`. The inline script runs while the page is parsed, so `$('#kurulumSec').onclick = ...` hit `null` and threw `TypeError: Cannot set properties of null`. The script aborted before `resize(); init()`, so `bilgiYukle()` never ran and `S.images` stayed empty. Earlier cache/list-refresh fixes could not help because the data-loading code never executed.
- Fix: moved the `#kurulum` dialog markup above the main `<script>`. No logic changed.
- Verified: headless Chrome (CDP) shows 968 images loaded, selected labeled image renders (640x360 preview) with 7 boxes, no JS exceptions.

## Test-set dialog auto-opened and blocked shortcuts (static/index.html)
- Symptom: on a dataset without a confirmed test set, "Test seti kaç kare olsun?" opened by itself; while any `<dialog>` is open the global keydown handler returns early, so Delete / Ctrl+Z / Ctrl+S did nothing and the app looked broken.
- Root cause: `mdGuncelle()` auto-called `testSor(false)` once per page load when `!test_onay`.
- Fix: removed the auto-open. The existing yellow notice ("Test seti henüz onaylanmadı" + "Test setini seç" button) and the "Şimdi eğit" button still open the same dialog on demand.
- Verified (headless Chrome, scratch copy of dataset): no dialog on fresh dataset; Delete, Ctrl+Z, Ctrl+Y, Ctrl+S work; notice button opens the dialog.

## Etiketleme view not restored after visiting another tab (static/index.html)
- Symptom: after Etiketleme → Eğitim/Rapor/Kılavuz/Ayarlar → Etiketleme, the image list looked empty and the canvas/boxes were blank.
- Root cause: tabs are panels in one SPA; leaving Etiketleme sets `#sol` and `#stage` to `display:none`. While hidden, canvas size/`fit()` are computed from a 0x0 rect (and the list scroll offset is lost), and `sayfaSec('etiketleme')` only toggled classes, so nothing re-measured or re-rendered on return. `S.images`/`S.idx`/labels were never lost (verified: `/api/info` 968 images, 967 labeled).
- Fix: `sayfaSec()` now, on entering Etiketleme with loaded images, runs `renderList(true); resize(); fit(); renderBoxes();` in `requestAnimationFrame` (after layout). No data reload, no `location.reload()`.
- Follow-up (headless Chrome/CDP trace, 2nd report): in-page tab switches (Eğitim/Rapor/Kılavuz/Ayarlar and back, real menu clicks) never call `bilgiYukle`/`listeKur`/`klasorDegistiMi`; `S.images`=968, `S.order`, `S.idx`, `S.liste`, `#list .item` count and boxes were identical before/after. Only reproducible defect: opening with `?tab=egitim` leaves canvas 0x0 until `resize()` (the fix above repairs that). A full reload (`/rapor` -> `/`) restores the saved list. Fresh profile with no saved `etiketleyici_liste` opens ETİKETSİZ = 1 item (967 of 968 are labeled), which looks like a "vanished" list. The user-reported empty list is NOT reproduced; cause unconfirmed.

## Hiding the side panels did not enlarge the canvas (static/index.html)
- Symptom: after hiding the left/right panel, the canvas stayed the same size and an empty column remained.
- Root cause: the collapse rules set `grid-template-columns` on `body`, but the 3-column grid is `#sayfaGovde` (body is a flex column), so the 230/300 px tracks never changed. The canvas was also re-measured once after 100 ms while the transition lasts 250 ms.
- Fix: rules target `#sayfaGovde:not(.tam)`; a ResizeObserver on `#stage` re-measures every frame and fits once on `transitionend`.
- Side effect fixed: `body.sag-kapali aside { width: 0 }` also applied on full-page tabs, so with the right panel hidden the Video/Model pages were blank.
- Verified (headless Chromium): canvas 1390 → 1620 (left hidden) → 1920 px (both hidden); Q / Shift+Q restore it.

## SAHI analysis and model download froze the page (app.py)
- Root cause: `/api/sahi_tahmin` processed a whole folder inside one request; `/api/model_indir` blocked until the download finished; `/api/sahi/girdi_sec` opened tkinter in a Flask worker thread (Tk is not thread-safe; on Windows this can hang or crash). The folder picker already used a subprocess, SAHI did not.
- Fix: background threads with progress/cancel endpoints; SAHI pickers use the subprocess helpers (`_klasor_penceresi`, new `_dosya_penceresi`).
- Measured: `/api/durum` takes ~17 ms with 1200 images on Linux, so the 2 s polling alone is not the freeze cause; it now pauses when the browser tab is hidden.

## Labeling shortcuts fired on other tabs (static/index.html)
- Symptom: pressing D/A on the Video or Model page changed the hidden frame; Delete removed a box that was not visible.
- Root cause: the window keydown handler had no tab check.
- Fix: it returns early unless the active tab is Etiketleme.

## Eğitim tab layout (static/index.html)
- The page header `div.sayfa-bas` was never closed, so all sections were inside the header. Closed it; removed the stray `</div>`.


## v5.8 — eğitim/dataset düğmeleri 404
- Kök neden: `static/index.html` iki API yoluna istek yapıyor, `app.py` bunları tanımlamıyordu. Klasör içeriği bu hatayı oluşturamazdı.
- Çözüm: `web_egitim.py` ile uç noktalar, iş durumu ve iptal eklendi; geçersiz yol 400 ile açıklanıyor.
- Dataset kopyalamadaki hata artık sessizce başarı raporu üretmiyor. Eğitim pipeline'ında test ölçümü başarısızlığı başarı olarak sunulmuyor.
# Arkadaş ekranında boş model kuyruğu

Etiketçi arayüzü kategori düğmelerini gizliyor ve listeyi yalnızca `oneri` olarak sabitliyordu.
Model henüz yoksa sunucu uygun etiketsiz kareler gönderse bile arkadaş onları açamıyordu.
Kategori seçimi açıldı ve başlangıç listesi eldeki karelere göre seçiliyor; test onayı ve
kare ayırma kuralları korunuyor.

