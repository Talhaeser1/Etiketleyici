# Denetim 02 — Frontend (HTML/CSS/JS, tarayıcı davranışı, erişilebilirlik)

- **Tarih:** 2026-11-25 · **Ajan:** denetçi-frontend · **Tür:** statik kod denetimi (kaynak kod DEĞİŞTİRİLMEDİ, uygulama çalıştırılmadı, tarayıcı açılmadı)
- **Kapsam:** `etiketleyicianasürüm/frontend/` (index.html 4406 satır + 11 JS + CSS katmanları + bağımsız sayfalar), sözleşme için `backend/api/*.py`
- **Yöntem:** `index.html` betiğinin tamamı (satır 1124–4393) okundu; diğer JS dosyaları okundu ya da desenle tarandı. Dört konu Node betiğiyle makineyle doğrulandı. Betikler: `gece_2026-11-25/gecici/denetci_frontend/`
  - `mantik_test.js` — `save / load / git / siradaki` ve `keydown` dinleyicisi **index.html'in gerçek metninden çıkarılıp** sahte DOM/ağ ile çalıştırıldı (kopya kod değil)
  - `apikontrol.js` — frontend'deki 141 `/api/...` başvurusu ↔ backend'deki 129 rota
  - `idkontrol.js` — JS'in eriştiği id'ler HTML'de var mı (5 sayfa)
  - `csskontrol.js`, `a11ykontrol.js` — CSS katman sayımı, etiketsiz denetim taraması
- **Etiketler:** **DOĞRULANDI** = betik/grep ile kesinleşti (nasıl olduğu yazılı) · **KOD OKUMA** = okuyarak vardığım sonuç, çalıştırılmadı · **ŞÜPHE** = aday, kanıt eksik · **BİLİNEN** = `docs/KNOWN_ISSUES.md` ya da `AKTIF_SORUNLAR.txt`'te zaten yazıyor
- **Sınır:** Hiçbir bulgu gerçek tarayıcıda görülmedi. "DOĞRULANDI" kod mantığının doğrulandığını söyler; ekrandaki etkisi için sondaki "Tarayıcıda doğrulanması gerekenler" listesine bakılmalı.

## Özet

| Önem | Sayı |
|---|---|
| KRİTİK | 0 |
| YÜKSEK | 2 |
| ORTA | 11 |
| DÜŞÜK | 10 |
| BİLGİ (temiz çıkan taramalar) | 2 |

En önemli iki şey: (1) kayıt isteği yoldayken yapılan düzenleme "Kaydedildi" sayılıp sessizce kayboluyor; (2) "640 px önizleme" tasarımı normal masaüstü pencerede fiilen devre dışı: her karede özgün (4K) dosya da iniyor. İkisi de en çok tünelden bağlanan etiketçiyi etkiler.

XSS taramasında kaçışsız basılan kullanıcı/dosya/etiketçi adı **bulunamadı** (B24). `createObjectURL` hiç kullanılmıyor (B25).

## Özet tablo

| No | Önem | Etiket | Başlık | Dosya:satır |
|---|---|---|---|---|
| B01 | YÜKSEK | DOĞRULANDI | Kayıt yoldayken yapılan düzenleme "Kaydedildi" sayılıp kayboluyor | index.html:1472-1479 |
| B02 | YÜKSEK | DOĞRULANDI (hesap) | 640 px önizleme fiilen devre dışı: her karede özgün dosya iniyor, iptal edilmiyor | index.html:1651-1658, 1641 |
| B03 | ORTA | DOĞRULANDI | Kutusuz (nesnesiz) kare D / "Onayla" ile kaydedilmiyor | index.html:1485, 1617 |
| B04 | ORTA | DOĞRULANDI | Açılamayan görüntüde D takılı kalıyor | index.html:1495-1506, 1599-1610 |
| B05 | ORTA | DOĞRULANDI | Hızlı D,D aynı kareyi iki kez kaydediyor (emek/davranış kaydı çift) | index.html:1485-1488, 2284 |
| B06 | ORTA | DOĞRULANDI | Q kısayolu çakışıyor: "önceki sınıf" hiç çalışmıyor | index.html:2287, 2290, 899 |
| B07 | ORTA | DOĞRULANDI | Etiketçide durum yoklaması sekme bir kez gizlenince kalıcı duruyor | index.html:2571-2579, 2630 |
| B08 | ORTA | KOD OKUMA | Etiketçi modunda yönetici uçlarına sürekli boşuna istek (4 sn'de bir) | experience-v58.js:38-50, yetki.py:13-18 |
| B09 | ORTA | BİLİNEN + kök neden | `#dlgDuzen` açılışta arka planı kilitliyor | index.html:2467, 2490, 2509, 2511-2514 |
| B10 | ORTA | DOĞRULANDI | Ayarlar sekmesindeki "Ayarları Aç" formu kurmadan pencere açıyor | index.html:2334-2336, 3333-3339 |
| B11 | ORTA | KOD OKUMA | Model paneli 2 sn'de bir baştan yazılıyor (açık `<details>` kapanır, odak kaybolur); `/api/durum` iki ayrı döngüden çekiliyor | index.html:2583, 2959, 2628; experience-v58.js:40 |
| B12 | ORTA | KOD OKUMA | Ok tuşu adımı ve en küçük kutu sınırı önizleme pikselinde: 4K'da 6 özgün piksel | index.html:2212-2216, 2170, 1827 |
| B13 | ORTA | DOĞRULANDI | Klavye erişimi: Tab Etiketleme'de yutuluyor, Space düğmede yutuluyor, liste öğeleri klavyeyle açılmıyor | index.html:2262-2265, 2279, 1923, 1940 |
| B14 | DÜŞÜK | KOD OKUMA | Hata durumunda bitmeyen / gizli sekmede süren yoklama döngüleri | index.html:3579-3587, 3776-3778, 4043; video_araclari-inline.js:84, 100; kare-secim.js:125 |
| B15 | DÜŞÜK | DOĞRULANDI | Ölü kod: olmayan öğelere bağlı "neden/açıkla" paneli, eski gösterge paneli yedekleri, `#kurulum` | index.html:1967-2023, 4121-4173, 4244-4305, 1106-1122 |
| B16 | DÜŞÜK | DOĞRULANDI | Tema: sunucunun `data-theme` enjeksiyonu ve `frontend/themes/` ölü; `rapor.html` rotasız; üç ayrı renk mekanizması | sayfalar.py:31-36, 63-65; themes/*.css |
| B17 | DÜŞÜK | DOĞRULANDI | `video_araclari.html` ↔ `video_araclari-inline.js` aynı kodun iki kopyası (95/98 satır) | video_araclari.html:136-176 |
| B18 | DÜŞÜK | KOD OKUMA | Temadan bağımsız sabit renkler (tuval etiket yazısı, rozetler, grafik renkleri) | index.html:1709, 171-176, 2673, 2718 |
| B19 | DÜŞÜK | DOĞRULANDI | Etiketsiz form denetimleri, adsız dialoglar, eksik sekme rolleri, küçük tıklama hedefleri | index.html:527, 724, 1030, 122, 204 |
| B20 | DÜŞÜK | KOD OKUMA | `değer || varsayılan` 0'ı yutuyor (SAHI örtüşme 0 → 0,2) | index.html:3802, 3462 |
| B21 | DÜŞÜK | KOD OKUMA | Kayıt geri bildiriminde küçük tutarsızlıklar (kare yokken "Kaydedildi", atılan kutular ekranda kalıyor) | index.html:1459, 2269, 1473-1474 |
| B22 | DÜŞÜK | KOD OKUMA | Yükleme sürerken yapılan düzenleme eziliyor; sekmeye her dönüşte yakınlaştırma sıfırlanıyor; açılışta zorla yeniden tarama | index.html:1509-1531, 2322, 4245 |
| B23 | DÜŞÜK | ŞÜPHE | `/rapor` yönlendirmesindeki `#egitim-sonuclari` çapası siliniyor | index.html:2320; tasarim.js:154 |
| B24 | BİLGİ | DOĞRULANDI (tarama) | XSS: kaçışsız kullanıcı verisi bulunamadı | — |
| B25 | BİLGİ | DOĞRULANDI (grep) | ObjectURL / bellek / localStorage | — |

---

## Bulgu ayrıntıları

### B01 — YÜKSEK — DOĞRULANDI — Kayıt yoldayken yapılan düzenleme "Kaydedildi" sayılıp kayboluyor

`save()` sunucu yanıtını bekledikten sonra koşulsuz `setDirty(false)` çağırıyor. İstek yoldayken eklenen/taşınan kutu sunucuya gitmemiş oluyor ama kare "temiz" işaretleniyor; sonraki D kaydetmeden geçiyor.

`frontend/index.html:1472-1479`
```js
const yanit = await api('/api/labels/' + encodeURIComponent(name), { boxes, emek, davranis });
...
S.boxes.forEach(b => { delete b.m; });
if (em) emekBaslat('duzenleme');
S.pre = false;
setDirty(false); renderList(false); renderBoxes(); bannerGuncelle(); draw();
```
**Nasıl doğrulandı** (`mantik_test.js` TEST3, gerçek `save`/`git` gövdeleri, 100 ms'lik sahte kayıt): 1 kutuyla `save()` başlatıldı, 20 ms sonra 2. kutu eklendi.
```
TEST3 ... sunucuya giden kutu sayısı = 1 | ekrandaki kutu = 2 | S.dirty = false
  ardından D: POST atıldı mı -> 0 (0 ise 2. kutu kalıcı olarak kayboldu)
```
**Etki:** Yerelde kayıt birkaç ms sürdüğü için pencere dar; tünelden bağlanan etiketçide (yüzlerce ms) Ctrl+S'ye basıp çizmeye devam eden kişi kutu kaybeder, ekranda uyarı yok. `beforeunload` da `S.dirty` false olduğu için uyarmaz.
**Aynı kökten ŞÜPHE:** `save()` dönüşte `S.images[S.idx]` ve `S.boxes`'a yazıyor (1474-1476); yanıt, başka kare açıldıktan sonra dönerse yeni karenin durumu değişir. TEST4'te (200 ms kayıt + listeden başka kare) bu **oluşmadı**, çünkü `load()` kendi kaydını bekliyor; değişken gecikmeli ağda olasılığı dışlayamadım.
**Öneri:** `save()` başında kutuların anlık görüntüsünü al; yanıt gelince `snapshot() === gönderilen` ise temiz işaretle. Kare adı/indeksi de başta yakalanıp dönüşte o kullanılmalı.

### B02 — YÜKSEK — DOĞRULANDI (hesap) — 640 px önizleme fiilen devre dışı

Sunucu bant genişliği için 640 px önizleme gönderiyor (`etiketleme.py:90-92`: "tünelden bağlanan ziyaretçi 4K ham dosya yerine ~60 KB indirir"). İstemci ise ölçek 1,25'i geçince özgün dosyayı istiyor; `fit()` sonrası ölçek normal pencerede zaten 1,25'in üstünde.

`frontend/index.html:1652-1657`
```js
if (!S.img || S.hiRes || S.idx < 0 || !S.gw || S.gw <= W() * 1.05 || S.view.s < 1.25) return;
const img = new Image(), kayit = { img, hazir: false };
S.hiRes = kayit;
...
img.src = '/api/image/' + encodeURIComponent(S.images[S.idx].name) + '?orijinal=1';
```
`frontend/index.html:1641` — `const s = Math.min(r.width / w, r.height / h) * 0.97;`

**Nasıl doğrulandı** (TEST6; eşik ve çarpan koddan regex ile okundu, 640×360 önizleme):
```
tuval 846×700 css px -> fit ölçeği 1.28 -> özgün (orijinal=1) HEMEN indirilir
tuval 910×760 css px -> fit ölçeği 1.38 -> HEMEN indirilir
tuval 700×500 css px -> fit ölçeği 1.06 -> indirilmez
```
846 ve 910 px, KNOWN_ISSUES'ta 1440 px ekran için yazan tuval genişlikleri. Yani tipik masaüstünde kullanıcı hiç yakınlaştırmadan her karede özgün dosya iner.
**İkinci sorun:** kare değişince `S.hiRes = null` yapılıyor (1509) ama süren indirme iptal edilmiyor (`img.src` sıfırlanmıyor). Hızlı D ile art arda geçişte özgün dosya indirmeleri üst üste biner.
**Emin olmadığım:** önizlemenin her zaman 640 px genişlikte olduğunu backend yorumundan aldım, `onizleme()` gövdesini okumadım. Gerçek istek sayısı tarayıcıda ölçülmeli (T02).
**Öneri:** eşiği "önizleme pikseli ekranda X'ten büyük" yerine "kullanıcı sığdırılmış ölçeğin üstüne yakınlaştırdı" koşuluna bağla; kare değişince bekleyen `img.src = ''` ile iptal et.

### B03 — ORTA — DOĞRULANDI — Kutusuz kare D / "Onayla · sonraki" ile kaydedilmiyor

`load()` önceki kareyi yalnız `S.dirty` ya da (onay ve `S.pre`) iken kaydediyor. Etiketsiz ve nesnesiz bir karede ikisi de false: D kareyi kaydetmeden geçer, kare ETİKETSİZ kalır.

`frontend/index.html:1485-1487`
```js
if (S.idx >= 0 && (S.dirty || (onay && S.pre))) {
  try { await save(); } catch (e) { toast('Kaydedilemedi: ' + e.message); return; }
}
```
Sunucu boş kaydı bilerek destekliyor — `backend/api/etiketleme.py:194`: `etiket_yaz(p, lines)   # boş liste de yazılır: "bu görüntüde nesne yok"`.
**Nasıl doğrulandı** (TEST7): `TEST7 etiketsiz+kutusuz karede D -> POST sayisi = 0 | images[0].labeled = false | S.idx = 1`
**Etki:** Düğme adı "✓ Onayla · sonraki", kılavuz "Sonraki görüntü (kaydet + onayla)" diyor (index.html:376, 895). Nesnesiz bir **test** karesi D ile tamamlanamaz; `test_eksik` true kalır ve otomatik eğitim "test seti tamamlanınca başlar" koşulunda bekler (index.html:2955). Tek yol Ctrl+S; bu hiçbir yerde yazmıyor.
**Belirsizlik:** "dokunmadan geçilen kare etiketli sayılmasın" diye bilinçli bir karar olabilir. Öyleyse eksik olan, "bu karede nesne yok" demenin görünür bir yolu.

### B04 — ORTA — DOĞRULANDI — Açılamayan görüntüde D takılı kalıyor

Görüntü çözülemezse `load()` toast gösterip dönüyor; `S.idx` ilerlemiyor. `siradaki(+1)` hep aynı kareyi döndürdüğü için D ile o kare aşılamıyor. Atlama (`S.atla`) yalnız etiketçinin 409/403 dalında var.

`frontend/index.html:1497-1505`
```js
if (etiketciMi() && (e.status === 409 || e.status === 403)) {
  ...
  S.atla.add(name); listeKur();
  ...
}
toast('Görüntü açılamadı: ' + e.message); return;
```
**Nasıl doğrulandı** (TEST5, `k1.jpg` decode hatası veriyor, D ×3): `S.idx = 0 | toastlar: Görüntü açılamadı ... / ... / ...`
**Çıkış yolu:** listeden sonraki kareye fareyle tıklamak. Bozuk dosya ya da geçici ağ hatasında kullanıcı aynı toast'u tekrar tekrar görür.

### B05 — ORTA — DOĞRULANDI — Hızlı D,D aynı kareyi iki kez kaydediyor

`git()`/`load()` için yeniden giriş kilidi yok; `e.repeat` yalnız tuşu basılı tutmayı engelliyor (2284). İlk kayıt dönmeden ikinci D gelirse `S.dirty` hâlâ true olduğundan aynı kare ikinci kez POST edilir.
**Nasıl doğrulandı** (TEST2, 5 ms arayla iki `git(+1)`):
```
POST /api/labels/k0.jpg kutu=1
POST /api/labels/k0.jpg kutu=1
GET /api/labels/k1.jpg
GET /api/labels/k1.jpg
```
**Etki:** Kare atlanmıyor, etiket dosyası aynı içerikle iki kez yazılıyor. Asıl zarar ölçümde: sunucu her POST'ta `emek.jsonl`'a satır ekliyor (`etiketleme.py:198-206`) ve `davranis_kaydet` çağırıyor; aynı kare iki kez sayılır, "kare başına süre" ortalaması bozulur. İnceleme yetkili etiketçide ikinci POST, ilk POST kareyi bıraktıktan (`depo.birak`) sonra gelir; sunucunun buna ne döndüğünü **doğrulamadım** (409 dönerse başarılı kayda rağmen "Kaydedilemedi" toast'u çıkar).

### B06 — ORTA — DOĞRULANDI — Q kısayolu çakışıyor

`frontend/index.html:2287-2292`
```js
if (k === 'q') { panelToggle(e.shiftKey ? 'sag' : 'sol'); return; }   // düğmelerin ipucunda yazan kısayol (önceden yoktu)
...
if (k === 'q' || k === 'e') {
  const n = S.classes.length; if (!n) return;
  setClass((S.cls + (k === 'e' ? 1 : n - 1)) % n); ...
```
İlk satır döndüğü için alttaki `k === 'q'` dalına hiç ulaşılmıyor. Kılavuz hâlâ `Q / E — Önceki / sonraki sınıf` diyor (index.html:899).
**Nasıl doğrulandı** (TEST1, gerçek dinleyici): `q, e, Shift+Q -> panelToggle:sol | setClass:2 | panelToggle:sag`
**Etki:** Q'ya basan kullanıcının sol paneli kapanır, sınıf değişmez. Kılavuzdaki listede ayrıca Tab, X, Esc, Ctrl+Y, Alt+tık, Shift+sürükle, ok tuşları yok.

### B07 — ORTA — DOĞRULANDI — Etiketçide durum yoklaması kalıcı duruyor

Sekme gizlenince döngü durur; geri gelince yeniden başlaması `S.durum` dolu olmasına bağlı. Etiketçi dalı `S.durum` atanmadan dönüyor.

`frontend/index.html:2571-2579` ve `2630`
```js
if (d.etiketci) {   // etiketçi: yalnızca yeni model geldi mi diye bakılır
  ...
  return d;
}
S.durum = d;
```
```js
document.addEventListener('visibilitychange', () => { if (!document.hidden && !_durumZaman && S.durum) durumDongu(); });
```
**Nasıl doğrulandı:** `grep "S.durum = "` tek sonuç veriyor (2579), o da etiketçi dalının `return`'ünden sonra. Başlangıç değeri `durum: null` (1143).
**Etki:** Etiketçi başka sekmeye bir kez geçip dönerse "Model güncellendi: öneriler yenilendi" yenilemesi (2575) ve erişim kapatılınca sayfayı yenileyen 403 denetimi (2570) sayfa yeniden yüklenene kadar çalışmaz. Aynı koşul, ilk `durumAl()` çağrısı başarısız olan yöneticide de geçerli.

### B08 — ORTA — KOD OKUMA — Etiketçi modunda yönetici uçlarına sürekli boşuna istek

Yorum etiketçi için "yalnızca yeni model geldi mi lazım, 15 sn yeter" diyor (index.html:2621). Ama `experience-v58.js` rol ayırmadan 4 sn'de bir çalışıyor:

`frontend/experience-v58.js:38-40, 50`
```js
async function refresh(){if(document.hidden||telemetryBusy)return;telemetryBusy=true;
  try{
    const [d,sys]=await Promise.all([api('/api/durum'),api('/api/sistem')]);
...
refresh();setInterval(refresh,4000);
```
Etiketçinin izinli uçları (`backend/cekirdek/yetki.py:13-18`): `info, image, get_labels, save_labels, kuyruk, durum, acikla, kirpinti, etiketci_ben, etiketci_birak, etiketci_zip`. `/api/sistem` listede yok → her 4 sn'de bir 403.
Sayfa açılışında etiketçinin ayrıca 403 alacağı çağrılar (hepsi rol bakmadan çalışıyor): `/api/veri_seti/durum` (1416), `/api/gpu_oneri` (3575), `/api/sahi/durum` (3822), `/api/model/aktif` ×3 (model-secici.js:178, index.html:4116, 4341), `/api/desteklenen_modeller` (4361), `/api/egitimler` (egitim-sonuclari.js:228 — `etiketci-modu` sınıfı o an henüz eklenmemiş), `/api/video/kare_secim/bilgi` (kare-secim.js:126).
**Etki:** Tünel üzerinden dakikada ~30 gereksiz istek. İşlev bozulmuyor; hatalar gizli öğelere yazılıyor. **Çalıştırılarak sayılmadı** (T08).

### B09 — ORTA — BİLİNEN (AKTIF_SORUNLAR ORTA-1) + kök neden — `#dlgDuzen` açılışta arka planı kilitliyor

Kök neden tek bir hata değil, üç şeyin birleşimi:

1. **Pencere sayfa açılışında kendiliğinden, modal olarak açılıyor.** `init()` → `veriYoluGuncelle(ds)` → `duzenKontrol()` → `duzenPenceresi()` → `showModal()`. `showModal()` tasarım gereği sayfanın geri kalanını etkisiz (inert) yapar.

   `frontend/index.html:2467`, `2487-2490`, `2509`
   ```js
   if (ds && ds.configured) duzenKontrol();
   ...
   if (p.durum !== 'eski_duz') return;
   let ertelendi = false;
   try { ertelendi = localStorage.getItem('duzenErtele:' + p.kok) === '1'; } catch (e) { }
   if (!ertelendi) duzenPenceresi();
   ```
2. **"Bir daha sorma" yalnız bir düğmede ve yalnız `localStorage`'da.** Erteleme yalnız `#duzenErtele` tıklanınca yazılıyor (2511-2514). Pencerede `cancel`/`close` dinleyicisi yok (`grep "cancel"` sonuç vermiyor): Esc ile kapatılırsa hiçbir şey yazılmaz, her açılışta yeniden çıkar. Anahtar tarayıcı profiline ve kökene bağlı: `localhost` ↔ `127.0.0.1`, gizli pencere, temiz profil → yine çıkar.
3. **Açıkken klavye kısayolları da kapalı** (2250: `if (document.querySelector('dialog[open]') ...) return;`), yani kullanıcı için ekran "donmuş" görünür. Pencere hangi sekme açıksa onun üstünde çıkıyor (`?tab=egitim` dâhil).

**ŞÜPHE — AKTIF_SORUNLAR ORTA-2 ile bağlantı:** Headless test her seferinde temiz profille başlar ve test veri klasörleri düzdür (resim + etiket aynı klasörde = `eski_duz`). Bu durumda pencere her testte açılır ve arkasındaki düğmelere tıklama zaman aşımına düşer. "Klasör seç, Resimleri Yükle, Analiz Et, Link oluştur 1,5 sn'de bitmiyor" belirtisi bununla uyumlu; **kanıtlamadım.** Aynı düğmeler için koddan görülen başka olası nedenler: "Klasör seç" sunucuda yerel Windows klasör penceresi açıyor (`/api/klasor_sec`, 2383); "Link oluştur" pano erişimi reddedilince `prompt()` açıyor (2709-2710), headless'ta bu ayrı bir engelleyici pencere.
**Öneri (yalnız öneri):** pencereyi kendiliğinden açmak yerine Ayarlar'daki mevcut `#duzenAc` düğmesi + kapatılabilir bir şerit; ya da en azından `close` olayında ertelemeyi yaz ve tercihi sunucu tarafında tut.

### B10 — ORTA — DOĞRULANDI — "Ayarları Aç" formu kurmadan pencere açıyor

`frontend/index.html:2334-2336`
```js
const ayarAc = () => $('#dlg').showModal();
if ($('#ayarAyarlarAc')) $('#ayarAyarlarAc').onclick = ayarAc;
if ($('#ayarAyarlarAc2')) $('#ayarAyarlarAc2').onclick = ayarAc;
```
Formu dolduran asıl işlev `ayarlariAc()` (3333-3339: `/api/oncelik` oku → `ayarFormuKur()` → `showModal()`), yalnız `#bAyar`'a bağlı (3406). `#ayarGovde` HTML'de boş (1034).
**Nasıl doğrulandı:** `idkontrol.js` + grep: `#ayarAyarlarAc2` yalnız 960 (düğme) ve 2336'da geçiyor; `#ayarAyarlarAc` HTML'de hiç yok.
**Etki:** Sayfa açıldıktan sonra ilk iş Ayarlar › "Ayarları Aç"a basılırsa pencere ayar alanları olmadan (yalnız komut satırı kutusu) açılır. Daha önce Model › "Eğitim ayarları" açıldıysa o andaki eski değerlerle açılır ve "Kaydet" bayat değerleri geri yazar. Ekranda görülmedi (T10).

### B11 — ORTA — KOD OKUMA — Model paneli 2 sn'de bir baştan yazılıyor; `/api/durum` iki döngüden çekiliyor

`durumAl()` her turda `renderModel(d)` çağırıyor (2583); o da hangi sekme açık olursa olsun `#mdUyari`, `#mdDurum`, `#mdKisaca`, `#mdSayi`, `#mdAdim`, `#mdTurlar`'ı `innerHTML` ile yeniden kuruyor. `ekipCiz` ve `bolumCiz` imza karşılaştırıp atlıyor (2637-2639, 2724-2726); diğerleri atlamıyor.

`frontend/index.html:2959-2961`
```js
$('#mdUyari').innerHTML = u.map(([c, t]) => `<div class="uyari ${c}">${t}</div>`).join('');
$('#mdUyari').querySelectorAll('[data-test-sec]').forEach(b => { b.onclick = () => testSor(false); });
$('#mdUyari').querySelectorAll('[data-m-yenile]').forEach(b => dugmeIsle(b, async () => {
```
**Beklenen etkiler (ekranda görülmedi, T11):** eğitim hatasındaki `<details><summary>Ayrıntı (log)</summary>` (2910) açıldıktan en geç 2 sn sonra kapanır; uyarı düğmelerinde klavye odağı 2 sn'de bir kaybolur; "M etiketlerini yenile" düğmesinin "çalışıyor" durumu yeni düğmeyle silinir; fare basılıyken düğme yenilenirse tıklama kaçabilir.
**Yoklama yükü:** yönetici için `/api/durum` 2 sn'de bir (2628) + `experience-v58.js` 4 sn'de bir aynı ucu ve `/api/sistem` ile `/api/egitim_pipeline/durum`'u çekiyor → boşta dakikada ~90 istek. `/api/durum` sunucuda `st.KILIT` altında etiket taraması ve sayım yapıyor (`etiketleme.py:247-278`); `/api/sistem` her çağrıda 100 ms bloklanıyor (`egitim.py:157`, `cpu_percent(interval=0.1)`).
**İlgili:** `renderList()` her kayıt ve kare geçişinde bütün listeyi yeniden kuruyor (1911-1944); binlerce karede her D basışında N düğüm. Sanallaştırma yok.

### B12 — ORTA — KOD OKUMA — İnce ayar 640 px önizleme pikselinde

Kutular önizleme koordinatında tutuluyor (`W() = S.img.naturalWidth`, 1217). Ok tuşu 1 birim kaydırıyor:

`frontend/index.html:2212-2216`
```js
if (dx) b.x2 = clamp(b.x2 + dx * adim, b.x1 + 1, W());
...
const nx = clamp(b.x1 + dx * adim, 0, W() - bw), ny = clamp(b.y1 + dy * adim, 0, H() - bh);
```
4K kaynakta 1 önizleme pikseli = 3840/640 = **6 özgün piksel**, Shift ile 60 (TEST6). `experience-v58.js:7` aynı uygulamada "12 px genişliğindeki bir taşıt yaklaşık 2 px kalabilir" diyor: ok tuşuyla ince ayar o nesnenin yarısı kadar adım atar. Fareyle çizim kesirli olduğu için etkilenmez.
Aynı kökten: yeniden boyutlandırmada "çok küçüldü" sınırı 1 önizleme pikseli (2170), yani 4K'da ~6 px altına fareyle küçültülemez — ama çizerken sınır ekran pikseli (2149: `(x2 - x1) * S.view.s < 4`), yakınlaştırınca 0,1 önizleme pikseli kutu çizilebilir; iki sınır tutarsız. Kutu listesindeki boyut da önizleme pikseli (1827), başlıktaki çözünürlük ise özgün (1532): "3840×2160" karede kutu "2×3" görünür.
**Önizlemenin her zaman 640 px olduğu varsayımına dayanıyor** (B02'deki aynı çekince).

### B13 — ORTA — DOĞRULANDI — Klavye erişimi

- **Tab yutuluyor.** `frontend/index.html:2262-2265`
  ```js
  if (e.key === 'Tab' && !e.ctrlKey && !e.metaKey && !e.altKey && [document.body, cv].includes(document.activeElement)) {
    e.preventDefault();
    if (!S.op) kutuGez(e.shiftKey ? -1 : 1);
    return;
  }
  ```
  TEST1b: odak `body`'de, kutu yokken de `preventDefault` çağrılıyor. Tuvale her tıklama odağı `body`'ye bırakıyor (2078). Sonuç: Etiketleme sekmesinde yalnız klavye kullanan kişi Tab ile başlık düğmelerine, listeye, sınıf düğmelerine giremez.
- **Space düğmede yutuluyor.** 2250'deki dışlama listesi yalnız `INPUT/SELECT/TEXTAREA`. TEST1c: odak `BUTTON`'dayken Space → `preventDefault`, `S.space = true`. Odaklı düğme ve `<summary>` (Kısayollar, index.html:420) Space ile etkinleşmez.
- **Liste öğeleri odaklanıyor ama açılmıyor.** `d.tabIndex = 0` (1923) + yalnız `d.onclick` (1940); Enter/Space işleyicisi ve `role` yok. Kutu satırları (`.box`, 1829) ve Z rozeti (1322-1328) de yalnız fareyle.
- Fare olayları yalnız `mousedown/mousemove/mouseup` (2074, 2109, 2142); pointer/touch olayı yok → dokunmatik ekran ve kalemle çizim çalışmaz (KNOWN_ISSUES'taki mobil yerleşim sorunundan ayrı).

### B14 — DÜŞÜK — KOD OKUMA — Bitmeyen / gizli sekmede süren yoklamalar

| Yer | Davranış |
|---|---|
| index.html:3579-3587 `modelIndirIzle` | `for(;;)`; hata olursa `continue` → sunucu kapanırsa 1,5 sn'de bir sonsuza dek |
| index.html:3776-3778 `sahiIzle` | aynı desen |
| video_araclari-inline.js:84, 100 (ve video_araclari.html:160, 176) | `setInterval(tik, 800)`; hata olursa `return`, aralık temizlenmez (iş kimliği kaybolursa 0,8 sn'de bir 404) |
| index.html:4326 `ydOlustur` | `do…while(r.calisiyor)` 700 ms; hata fırlarsa durur (iyi), ama gizli sekmede sürer |
| index.html:4043-4045 `vmEtiketIzle`, 4073-4075 `vmAracIzle` | tersine: **tek** geçici hatada izleme tamamen durur, ilerleme çubuğu donar; ikisi aynı `VM.zaman`'ı ve `#vmSonuc`'u paylaşıyor |
| kare-secim.js:125 | `setInterval(…, 4000)` `document.hidden` bakmıyor |
| kare-secim.js:96-100 `izle` | 404 dışındaki hatada 1 sn'de bir sonsuz |

`document.hidden` denetimi yalnız `durumDongu`, `experience-v58.js` ve `egitim-sonuclari.js`'te var.

### B15 — DÜŞÜK — DOĞRULANDI — Ölü kod (KNOWN_ISSUES "Ölü kod taraması"nda olmayanlar)

`idkontrol.js` çıktısı: index.html'in 11 JS dosyasıyla birlikte eriştiği id'lerden HTML'de/şablonlarda **olmayanlar**:
```
index.html:1968  #nedenKutu, #neden
index.html:1991  #aciklaKutu      index.html:2014  #aciklaBaslik      index.html:2018  #acikla
index.html:2335  #ayarAyarlarAc
```
- **`nedenGuncelle` (1967-1980), `aciklaIste` (1989-2009), `aciklaCiz` (2010-2023), `ACIKLA_ONB`:** öğeler yok, işlevler ilk satırda dönüyor. `/api/acikla/...` ve `/api/kirpinti/...` uçları frontend'den fiilen hiç çağrılmıyor. `nedenGuncelle`'yi silerken dikkat: `neden-panel.js:96-99` onu sarmalayıp kendi `guncelle()`'sini çağırıyor.
- **Eski gösterge paneli yedekleri:** `dbYukle` gövdesi (4123-4154), `esYukle` gövdesi (4246-4270), `cizCizgi` (4272-4305), `epMetriklerGoster`'in tablo dalı (3509-3523) yalnız `window.EGITIM` yokken çalışır; `egitim-sonuclari.js` her zaman yüklendiği için çalışmaz. `$('#dbKarsilastir').onclick` (4156-4173) `egitim-sonuclari.js:171`'deki `dugmeIsle` tarafından eziliyor.
- **`#kurulum` katmanı** (HTML 1106-1122, işleyiciler 4372-4389): `hidden` özniteliğini kaldıran kod yok (`grep "#kurulum\b"` boş).
- **Bağlı bulgu:** `esYukle` → `window.EGITIM.yukle(true)` (4245) sayfa her açıldığında `/api/egitimler?yenile=1` (zorla yeniden tarama) istiyor; `egitim-sonuclari.js:228` ve `dbYukle` de aynı anda normal yükleme yapıyor.

Bu satırlar görünür bir hata üretmiyor.

### B16 — DÜŞÜK — DOĞRULANDI — Tema katmanları

- **Sunucu enjeksiyonu ölü.** `backend/api/sayfalar.py:31-36` `</head>` öncesine `window.__TEMA__` ve `<html data-theme=…>` yazıyor. `grep "__TEMA__|data-theme|dataset.theme"`: bunları okuyan yüklü dosya yok (yalnız `al-lab-atlas/js/site.js`, kendi `makale-tema` anahtarıyla). `[data-theme]` seçicileri yalnız `frontend/themes/*.css`'te (cyber 37, glass 43, material 41, neo 36, default 1).
- **`frontend/themes/` kullanılmıyor.** Hiçbir HTML/JS/CSS/PY bu klasörü bağlamıyor. Geçerli sistem `tema.js` + `temalar.css` (`data-gorunum`: studio/klasik/uzay/kontrol). İki ayrı tema adı kümesi var (eski: default/glass/neo/cyber/material); `/health`, `/api/info`, `/api/durum` hâlâ eski `theme` alanını döndürüyor.
- **`rapor.html` sayfa olarak sunulmuyor.** `/rapor` → `redirect("/?tab=egitim#egitim-sonuclari")` (sayfalar.py:63-65). Dosyaya yalnız `/static/rapor.html` ile ulaşılır; onu yalnız `testler/test_a3_dugme_geri_bildirim.py:16` listeliyor. `kilavuz.html:114` ve `index.html:870` hâlâ `/rapor`'a bağlantı veriyor (yönlendirmeyle çalışır).
- **Üç renk mekanizması üst üste** (`csskontrol.js`): `prefers-color-scheme` (index satır içi stil, ortak.css, tasarim.css, kare-cikarma.css, al-lab*.css), `[data-mod]` (tasarim.css, sayfalar/*.css), `[data-gorunum]` (temalar.css, 129 seçici). `tema.js` her sayfada ikisini de ayarladığı ve `temalar.css` en son yüklendiği için `prefers-color-scheme` blokları yalnız `tema.js` çalışmazsa devreye girer. Çakışma bulmadım; bakım yükü.
- **Aynı seçici çok dosyada:** `select` 6, `body` 5, `.btn.ana` / `button.ana` / `.ana-sekmeler` / `input[type=number]` 4'er dosyada tanımlı. `!important`: tasarim.css 31, temalar.css 17, glass-v58.css 8.
- **Aday ölü CSS (BİLİNEN olanlar hariç):** index satır içi `.model-kartlar .model-kart .model-listesi`; tasarim.css `.model-kartlar .model-kart`; ortak.css `.kotu`; kare-cikarma.css `.kc-karar .kc-sira`. (`.kume-0…7` JS'te `kume-${n % 8}` ile üretiliyor — **ölü değil**, betiğin yanlış pozitifi.)
- **BİLİNEN:** `#hint`, `.tabs`, `.gitler`, `.git-ust`, `.sayfa-govde`, `#videoTaramaIcerik`, `#serit`, `MOD_UYGULA`, `gomuluKur`, `GOMULU/anaSayfa/YOL_SEKME`, `islem.js`.

### B17 — DÜŞÜK — DOĞRULANDI — Video Araçları kodu iki kopya

Node karşılaştırması: `video_araclari-inline.js` satır 5-102'deki 98 dolu satırın **95'i** `video_araclari.html` içinde birebir var. Biri `/video-araclari` sayfasında, diğeri Video sekmesinde gölge DOM içinde çalışıyor. Bir kopyada yapılan düzeltme diğerine geçmez (B14'teki `setInterval` sorunu ikisinde de var).

### B18 — DÜŞÜK — KOD OKUMA — Temadan bağımsız sabit renkler (kontrast adayı)

- Tuvalde etiket yazısı her zaman `#14181C`, zemini sınıf rengi (1708-1709). Kullanıcı Sınıf › Yönet'ten koyu bir renk seçerse (1795, `input type=color`) yazı okunmaz.
- Rozetler sabit: `.rozet.t #4FA3E0`, `.d #E0587A`, `.m #A67BE0`, `.z #3DB5A6` (index.html:171-176) — açık temada (uzay) zeminle kontrastı ölçmedim.
- İnceleme önizlemesi `stroke="#29f1bb"` + beyaz yazı (2673); `BOLUM_RENK` (2718); `seriesColors` (egitim-sonuclari.js:18); tutamak dolgusu `#fff` (1716).
- `csskontrol.js`: sabit renk sayısı — temalar.css 121 (çoğu tema belirteci tanımı, beklenen), tasarim.css 58, index satır içi 54, ortak.css 31.
Gerçek kontrast oranı ancak tarayıcıda ölçülür (T16).

### B19 — DÜŞÜK — DOĞRULANDI — Statik erişilebilirlik taraması (`a11ykontrol.js`)

- **Etiketsiz denetimler (index.html):** `#ydImages` 527, `#ydLabels` 528, `#ydModelAra` 626 (yalnız placeholder), `#dbTur1` 724, `#dbTur2` 725, `#epImages` 737, `#epLabels` 738, `#resimYukleInput` 952, `#ayarKomut` 1037, `#kurulumYol` 1115. Diğer üç sayfada bulgu yok.
- **Adsız dialoglar:** `#dlg` 1030, `#dlgTest` 1049, `#dlgSinif` 1076, `#klavuzModal` 1100 (`aria-label`/`aria-labelledby` yok; yalnız `#dlgDuzen`'de var).
- **Sekme rolleri eksik:** index.html'de `role="tab"` 12, `role="tabpanel"` 0, `aria-controls` 0. Ana sekmeler `aria-selected` yerine `aria-current` kullanıyor (2317); `role="tablist"` içinde bir `<a>` (395) ve sonradan eklenen tema düğmesi (tasarim.js:45) var; ok tuşuyla gezinme yok. `al-lab.html` doğru yapılmış (6/6/6).
- **Küçük hedefler:** `.box .del` — 15 px yazı, `padding: 0 4px` (122); `.soru` 16×16 px ve `outline: none` (204-206, odak yalnız renkle belli); `.rozet.z` 16 px satır yüksekliği, tıklanabilir (155, 176); `.ekip .satirbtn` `padding: 1px 6px` (193).
- `#cv` tuvalinin `role`/`aria-label`/`tabindex`'i yok (431).
- İyi olanlar: toast `role="status" aria-live` (436), simge düğmelerinde `aria-label` (377-382), adsız `<button>` yok.

### B20 — DÜŞÜK — KOD OKUMA — `|| varsayılan` 0'ı yutuyor

`frontend/index.html:3801-3803`
```js
tile: +$('#sahiTile').value || 1024,
overlap: +$('#sahiOverlap').value || 0.2,
conf: +$('#sahiConf').value || 0.25,
```
`#sahiOverlap` `min="0"` (663) ve sunucu 0–0,5 kabul ediyor (`sahi.py`), ama kullanıcı 0 yazarsa 0,2 gider; ekranda 0 yazmaya devam eder. Aynı desen: `seed: +… || 42` (3462, 4317), `lr0 || 0.01` (3472), `batch || -1` (3467).

### B21 — DÜŞÜK — KOD OKUMA — Kayıt geri bildirimi

- Kare açık değilken Ctrl+S: `save()` sessizce döner (1459), çağıran yine `toast('Kaydedildi')` der (2269).
- Sunucu geçersiz/tekrarlı kutuyu atınca toast çıkıyor (1473) ama atılan kutular `S.boxes`'ta kalıyor, liste sayacı `boxes.length` ile güncelleniyor (1474); kare yeniden açılana kadar ekran ≠ dosya.
- **İyi olan:** kayıt hatası yutulmuyor. `load()` ve `git()` hata olunca toast gösterip **geçişi iptal ediyor** (1486, 1618), kare "Kaydedilmedi" kalıyor; bağlantı hatası anlaşılır metne çevriliyor (1282-1288). Tek zayıflık: toast 2,4 sn'de kayboluyor (1192).

### B22 — DÜŞÜK — KOD OKUMA — Diğer tuval davranışları

- `load()` yeni kareyi beklerken (`await Promise.all`, 1494) `S.idx` eski karede kalıyor; o arada yapılan düzenleme, yükleme bitince `S.boxes` atamasıyla (1517-1527) ve `setDirty(false)` (1531) ile ezilir. Pencere = etiket + görüntü indirme süresi.
- Etiketleme sekmesine her dönüşte `fit()` çağrılıyor (2322): yakınlaştırma ve kaydırma konumu sıfırlanır.
- `klasorDegistiMi` (2597-2620): yönetici kaydı sunucuya yazılmış ama yanıt henüz işlenmemişken yoklama gelirse yerel/sunucu sayısı bir an farklı görünür → gereksiz `/api/info` + "Klasördeki etiketler değişti" toast'u. Dar pencere, doğrulamadım.
- **BİLİNEN:** veri kaynağı değişince `kategori()` `TypeError`'u (KNOWN_ISSUES "Refactor sonrası").
- **Sorun bulmadıklarım:** ekran↔görüntü dönüşümü (`toImg`/`toScr`, 1211-1216) tutarlı; yüksek DPI'da üç tuval `getBoundingClientRect × devicePixelRatio` ile boyutlanıp `setTransform(dpr…)` ile çiziliyor (1633-1634, 1669, 1681); panel animasyonu `ResizeObserver` ile izleniyor (1176-1188); taşıma/boyutlandırma görüntü sınırına kırpılıyor (2119, 2128-2129); ters çevrilen kutu `min/max` ile düzeliyor (2137); hızlı kare geçişinde eski yanıtın yeni kareye yazılması `loadToken` ile engelleniyor (1488, 1507); sunucu da kutuları [0,1]'e kırpıp alansız olanı atıyor (`utils/ortak.py:178-182`); geri al/yinele tek yığında (1203-1210).

### B23 — DÜŞÜK — ŞÜPHE — `/rapor` çapası

`sayfaSec()` her çağrıda `history.replaceState(null, '', '?tab=' + ad)` yapıyor (2320) → adresteki `#egitim-sonuclari` silinir; ardından `tasarim.js:154` `kaydirici.scrollTop = 0` yapıyor. `/rapor` ya da `/?tab=egitim#egitim-sonuclari` ile doğrudan gelen kullanıcı büyük olasılıkla sayfanın başında kalır. Sayfa içi tıklamada sorun yok (`egitim-sonuclari.js:226` kendisi kaydırıyor). Tarayıcıda bakılmalı (T15).

### B24 — BİLGİ — XSS taraması: kaçışsız kullanıcı verisi bulunamadı

Bütün `innerHTML` / `insertAdjacentHTML` kullanımları tarandı (index.html, 11 JS, kilavuz.html, rapor.html, al-lab.js, kare-cikarma.js). Dışarıdan gelen her metin `esc()` (ya da dosyanın kendi eşdeğeri) ile ya da `textContent`/DOM özelliğiyle basılıyor:
- **Etiketçi adı:** `esc(S.kim.ad)` 1390; `esc(x.ad)` 2651; `esc(im.z)` 1932; banner `textContent` 1763.
- **Dosya adı:** liste `children[1].textContent` 1937, `d.title` özelliği 1939; `esc(ad)` 2674; `sahiEsc(v.ad)` 3726; `vmEsc(meta.ad)` 3928.
- **Sınıf adı:** `children[1].textContent` 1773; `ad.value` 1799; `esc(k)` 1849; `esc(S.classes[k])` 2861; `modelEsc(x.ad)` 3853; kilavuz.html `ad = k => esc(…)` 269; rapor.html `esc(c)` 138.
- **Sunucu mesajları, yollar, loglar:** `esc(...)` 2847, 2909-2910, 3528, 2443.

Kaçışsız basılan değerler yalnız sunucunun ürettiği sayılar (ör. `x.kare`, `s.model_etiketli`, `t.tur`, `d.i/d.n`). İstisna: ölü `dbYukle` yedeğindeki `sonTarih` ve `kullanilanModel` (4137, 4139) — çalışmayan kod (B15).
Dört ayrı `esc` kopyası var (`esc`, `sahiEsc` 3610, `modelEsc` 3839, `vmEsc` 3920 + her JS dosyasında bir tane); hepsi aynı beş karakteri kaçırıyor.
**Kapsam dışı ama not:** `yetki.py:49-50` CSRF denetimi `"127.0.0.1" not in origin and "localhost" not in origin` alt dizgi araması yapıyor; backend denetçisine bırakıyorum.

### B25 — BİLGİ — ObjectURL / bellek / localStorage

- `createObjectURL` / `revokeObjectURL` hiç kullanılmıyor (grep boş). Görüntüler `new Image()` + URL; SAHI önizlemesi sunucudan gelen `o.resim`.
- Tutulan görüntüler sınırlı: `S.img`, `S.hiRes` (kare değişince bırakılıyor, 1509), `S.onYukleme` iki önizleme (1537-1542). `ACIKLA_ONB` 200 ile sınırlı (2004, zaten ölü). `kare-cikarma.js:142` `onbellek` haritası sınırsız ama yalnız demo yanıtları.
- Olay dinleyicisi sızıntısı bulmadım: yeniden çizilen bölümlerde işleyiciler yeni öğelere bağlanıyor, eskiler öğeyle birlikte gidiyor; belge düzeyindekiler bir kez ekleniyor.
- **localStorage anahtarları (hepsi `try/catch` içinde):** `panel_sol`, `panel_sag`, `etiketleyici_liste`, `etiketleyici_arti`, `etiketleyici_ok_ipucu`, `duzenErtele:<klasör yolu>`, `sahiGelismis.v1`, `egitimDosyasizGoster`, `etiketleyici_tema`, `etiketleyici_mod`, `etiketleyici_menu`, `makale-tema`. Ad öneki tutarsız (5'i öneksiz). `duzenErtele:` anahtarı tam klasör yolunu içeriyor ve `sahiGelismis.v1` etiket klasörü yolunu saklıyor — yerel uygulama için sorun değil. IndexedDB `etiketleyici/kv` etiketçinin klasör tanıtıcısını tutuyor (1334-1348).

### AKTIF_SORUNLAR DÜŞÜK-2 için kök neden notu (BİLİNEN)

"Model sekmesinde dosya seçmeden 'Modeli kütüphaneye ekle' konsola hata yazıyor": doğrulama hatası bilerek `throw` ediliyor (index.html:2776: `throw new Error('Bir .pt dosyası seç ya da yolunu yaz.')`) ve `dugmeIsle` her hatayı `console.error` ile de yazıyor (`ortak-dugme.js:76`). Kullanıcıya toast ve kırmızı düğme gösteriliyor; konsol satırı tasarımın yan etkisi, işlev hatası değil.

---

## API uyum tablosu

`apikontrol.js`: backend'de 129 rota, frontend'de 141 `/api/...` başvurusu. Betik `'…/durum?id=' + x` biçimindeki sorgu dizgilerini yanlışlıkla "yol devamı" saydı; o 5 satırı elle düzelttim (aşağıda "sorgu" notuyla).

### Frontend çağırıyor, backend'de YOK

**Bulunamadı.** Betiğin "YOK" dediği 12 satırın hepsi açıklandı:

| Çağrı | Yer | Açıklama |
|---|---|---|
| POST `/api/egitim_pipeline`, POST `…/iptal`, GET `…/durum` | index.html:3542, 3554; experience-v58.js:28 | Var: `backend/servisler/egitim/web_egitim.py:81-84` `add_url_rule` ile (dekoratör değil; `backend/api/` içinde görünmez) |
| POST `/api/yolo_dataset_olustur`, GET `…/durum` | index.html:4324, 4326 | Var: aynı yer |
| GET `/api/model_indir/durum?id=` | index.html:3582 | Var: modeller.py:178 (sorgu) |
| GET `/api/video_etiket/durum?id=` | index.html:4041 | Var: video_etiket.py:221 (sorgu) |
| GET `/api/arac/durum?id=` | index.html:4073; video_araclari-inline.js:84; video_araclari.html:160 | Var: arac.py:107 (sorgu) |
| GET `/api/kare_demo/celiski?…` | kare-cikarma.js:472 | Var: kare_demo.py:139 (sorgu) |
| GET `/api/egitimler?yenile=1` | egitim-sonuclari.js:111 | Var: egitim.py:27 (betik POST `/api/egitimler/kaynak` ile karıştırdı) |

### Yöntem (GET/POST) uyumu

Betiğin doğrudan eşleştirdiği 92 ayrı (yöntem, yol) çiftinde ve yukarıda elle eşleştirilen 10 çağrıda uyumsuzluk yok. `sendBeacon('/api/etiketci_birak')` POST gönderir, backend POST bekliyor (ekip.py:107) ✓.

### Alan adı uyumu (örneklenen uçlar — hepsi değil)

| Uç | Frontend gönderiyor | Backend okuyor | Sonuç |
|---|---|---|---|
| POST `/api/labels/<ad>` | `boxes[{cls,cx,cy,w,h}]`, `emek{sure_sn,eklenen,silinen,duzeltilen,sinif_degisen,kaynak,ilk_kutu}`, `davranis` (1466-1472) | aynı adlar (etiketleme.py:169-204) | ✓ |
| GET `/api/labels/<ad>` | okur: `boxes, labeled, model, rol, denetim, tahmin_var, tahmin_tur, oneri, aday, ikili, esik, gizli_alt, gw, gh, sahip, acik` | aynılarını döndürür (153-156) | ✓ |
| POST `/api/test_seti` | `kaynak, yerlesim, sayi, tampon, sifirla` (3184) | aynı (aktif_ogrenme.py:241-254) | ✓ |
| POST `/api/arac/baslat` | `islem, video, cikti, aralik, bicim, kalite, onek` (4085) + inline: `baslangic, bitis, uzerine_yaz, hassas` | aynı (arac.py:39-84) | ✓ |
| POST `/api/video_etiket/baslat` | `vid, mod, ayar{guven}` (4056) | `vid`, `ayar` okunuyor; `mod` okunmuyor | ✓ (fazla alan zararsız) |
| POST `/api/modeller/ekle` | form: `dosya, tam_kare, imgsz, genislik` / JSON: `yol, tam_kare, imgsz, genislik` (2780-2784) | aynı (modeller.py:113-134) | ✓ |
| POST `/api/sahi_tahmin` | `model, aktif_model, goruntu, tile, overlap, conf, imgsz, secenek, dogruluk, iou_esik, etiket_klasoru, onizleme, detayli` | ilk 8'i doğrulandı (sahi.py:68-91); kalanları okumadım | ✓ / kısmen |
| GET `/api/sahi/onizleme` | `i, katman, genislik` (3762) | aynı (sahi.py:153-160) | ✓ |
| POST `/api/etiketci_ekle` / `_incele` / `_erisim` | `ad,yetki` / `ad,karar` / `anahtar,aktif` | aynı (ekip.py:25, 38, 89) | ✓ |

Diğer uçların alan adlarını tek tek karşılaştırmadım.

### Backend'de var, frontend hiç çağırmıyor

Her biri `grep -rnE` ile `frontend/` içinde arandı (al-lab-atlas hariç), sonuç boş.

| Uç | Yer | Durum |
|---|---|---|
| GET `/api/davranis_ozet` | davranis.py:23 | BİLİNEN |
| GET `/api/etiketci_ben` | ekip.py:95 | BİLİNEN |
| POST `/api/modeller/sil` | modeller.py:145 | BİLİNEN |
| GET `/api/sahi_oneri` | sahi.py:135 | BİLİNEN |
| POST `/api/video/iptal` | video.py:174 | BİLİNEN |
| GET `/api/video_etiket/bilgi` | video_etiket.py:34 | BİLİNEN |
| POST `/api/video_etiket/geri_al` | video_etiket.py:176 | BİLİNEN |
| POST `/api/dis_model` | modeller.py:23 | **yeni** |
| GET `/api/modeller` | modeller.py:73 | **yeni** |
| GET `/api/video/<vid>/kare/<no>` | video.py:103 | **yeni** |
| POST `/api/video/<vid>/baslat` | video.py:121 | **yeni** |
| GET `/api/video/<vid>/durum` | video.py:183 | **yeni** |
| GET `/api/video/<vid>/tespit` | video.py:192 | **yeni** |
| POST `/api/deney/baslat` | deney.py:21 | **yeni** (yalnız durum/sonuç okunuyor, al-lab.js:552-555) |
| POST `/api/deney/<jid>/iptal` | deney.py:63 | **yeni** |
| GET `/api/acikla/<ad>`, GET `/api/kirpinti/<ad>` | etiketleme.py:281, 329 | **yeni** — metinde çağrı var ama ölü işlevlerde (B15) |

KNOWN_ISSUES listesindeki `/api/modeller/ekle` ve `/api/video/bilgi` artık çağrılıyor (index.html:2781; kare-cikarma.js:109) — liste güncel değil.
Betikler, testler ya da komut satırı bu uçları kullanıyor olabilir; yalnız `frontend/` arandı.

---

## TARAYICIDA DOĞRULANMASI GEREKENLER (Playwright ajanı için)

Genel uyarı: test veri klasörü düz (resim + etiket aynı klasörde) ve profil temizse sayfa açılır açılmaz `#dlgDuzen` modal olarak çıkar ve arkasındaki her tıklama zaman aşımına düşer (B09). Diğer testlerden önce ya `#duzenErtele`'ye bas ya da `localStorage['duzenErtele:<kök yol>'] = '1'` yaz.

| No | Bulgu | Sayfa | Adımlar | Beklenen / şüphelenilen | Seçiciler |
|---|---|---|---|---|---|
| T01 | B01 | `/` Etiketleme | `POST /api/labels/*` isteğini `page.route` ile 1,5 sn geciktir. Kutu çiz → Ctrl+S → gecikme sürerken ikinci kutu çiz → yanıtı bekle → D → A ile geri dön | Şüphe: `#saveState` "Kaydedildi" olur, D'de ikinci POST gitmez, geri dönünce ikinci kutu yoktur | `#cv`, `#saveState`, `#boxes .box` |
| T02 | B02 | `/` Etiketleme, 1440×900, 4K (ya da >640 px) görüntülü veri | Sayfayı aç, **yakınlaştırma yapma**; ağ isteklerini dinle; D ile 5 kare hızlı geç | Şüphe: her karede `/api/image/<ad>?orijinal=1` isteği; hızlı geçişte iptal edilmemiş çoklu özgün indirme. Ayrıca önizlemenin `naturalWidth`'i 640 mı ölç | istek URL'si `orijinal=1`; `#cvImg` |
| T03 | B03 | `/` ETİKETSİZ listesi | Etiketi ve model önerisi olmayan kareyi aç, kutu çizme, `#bOnay`'a (ya da D) bas | Şüphe: POST gitmez, `#say-etiketsiz` azalmaz, kare listede kalır. Ctrl+S ile boş kayıt gidiyor mu karşılaştır | `#bOnay`, `#say-etiketsiz`, `#say-onay`, `[data-liste="etiketsiz"]` |
| T04 | B04 | `/` | `GET /api/image/<2. kare>` isteğini 500 ile kes. İlk karede D ×3 | Şüphe: üç kez "Görüntü açılamadı" toast'u, `#fname` hiç değişmez | `#toast`, `#fname`, `#list .item.cur` |
| T05 | B05 | `/` | `POST /api/labels/*`'ı 800 ms geciktir. Kutu çiz, D'ye 100 ms arayla iki kez bas | Şüphe: aynı kareye 2 POST; `<çalışma>/emek.jsonl`'da aynı `ad` iki satır | ağ günlüğü |
| T06 | B06 | `/` Etiketleme, ≥3 sınıf | 2. sınıfı seç (`2` tuşu). `q` bas; sonra `e` bas | Şüphe: `q` sol paneli kapatır (`body.sol-kapali`), sınıf değişmez; `e` sınıfı ilerletir | `#classes .cls.on`, `body.sol-kapali`, `#toggleSol[aria-expanded]` |
| T07 | B07 | `/?anahtar=<etiketçi>` | Etiketçi olarak aç; `/api/durum` isteklerini say (15 sn'de bir). Sekmeyi gizle (yeni sekme öne al, 20 sn), geri gel, 40 sn bekle | Şüphe: geri gelince `/api/durum` yoklaması (index.html kaynaklı, 15 sn'lik) bir daha başlamaz. Not: `experience-v58.js` 4 sn'lik `/api/durum` sürer; ikisini aralıkla ayırt et | ağ günlüğü; `#kimlik` |
| T08 | B08 | `/?anahtar=<etiketçi>` | Sayfayı aç, 30 sn bekle, 4xx yanıtları say | Şüphe: açılışta ~10 adet 403; sonra her 4 sn'de `/api/sistem` 403 | ağ günlüğü (durum 403) |
| T09 | B09 | `/` (düz veri klasörü, temiz profil) | Sayfayı aç. (a) pencere kendiliğinden açık mı; (b) arkadaki `#bOnay` tıklanabiliyor mu; (c) Esc ile kapat, yenile → yine açılıyor mu; (d) "Şimdilik böyle kalsın" → yenile → açılmıyor mu; (e) `localhost` ↔ `127.0.0.1` değiştir → yine açılıyor mu | Beklenen: (a) evet (b) hayır (c) evet (d) açılmaz (e) evet | `#dlgDuzen[open]`, `#duzenErtele`, `#duzenTasi` |
| T10 | B10 | `/?tab=ayarlar` | Sayfayı yeni aç, hiçbir şeye basmadan "Ayarları Aç"a bas | Şüphe: `#dlg` açılır ama `#ayarGovde` boştur (ayar alanı yok). Karşılaştırma: Model › "Eğitim ayarları" dolu açar | `#ayarAyarlarAc2`, `#dlg[open]`, `#ayarGovde`, `#bAyar` |
| T11 | B11 | `/?tab=model` | (a) `#mdUyari` içindeki bir düğmeye Tab ile odaklan, 3 sn bekle; (b) eğitim hatası varsa "Ayrıntı (log)"u aç, 3 sn bekle; (c) `MutationObserver` ile `#mdUyari` değişimlerini say | Şüphe: odak `body`'ye düşer; `<details>` kapanır; ~2 sn'de bir yeniden yazım | `#mdUyari`, `#mdUyari details`, `#mdTurlar` |
| T12 | B12 | `/` Etiketleme, 4K veri | Kutu seç, `→` bas, kaydet, `.txt`'deki `cx` farkını ölç. Kutuyu tutamakla çok küçült | Şüphe: `cx` farkı ≈ 1/640 (özgünde 6 px); "Kutu çok küçüldü, geri alındı" ~6 px altında; listede boyut önizleme pikseli | `#boxes .box`, `#toast`, `#fname` |
| T13 | B13 | `/` Etiketleme | (a) Sayfa açılınca Tab ×5 → `document.activeElement` değişiyor mu; (b) bir `.item`'a odaklan, Enter → kare açılıyor mu; (c) `#mDraw`'a odaklan, Space → mod değişiyor mu; (d) `#simgeler summary` Space ile açılıyor mu | Şüphe: (a) hayır (b) hayır (c) hayır (d) hayır | `#list .item`, `#mDraw`, `#simgeler` |
| T14 | B14 | `/?tab=video` → Diğer araçlar | Bir kare çıkarma işi başlat, sürerken sunucuyu durdur | Şüphe: `/api/arac/durum` 0,8 sn'de bir süresiz denenir; ekranda hata yazmaz | gölge DOM `#videoAracIcerik` içinde `#asama`, `#hata` |
| T15 | B23 | `/rapor` | Doğrudan `/rapor` adresine git | Şüphe: Eğitim sekmesi açılır ama `#egitim-sonuclari` görünür alanda değildir; adreste `#…` yoktur | `#egitim-sonuclari`, `#sayfaGovde > aside` (scrollTop) |
| T16 | B18 | `/` Etiketleme, dört tema | Sınıf › Yönet'ten bir sınıfa koyu renk (#202020) ver, kutu çiz. Ayarlar › Tema'dan dört temayı gez | Şüphe: tuvaldeki etiket yazısı okunmaz. Rozetlerin (T/D/M/Z) açık temadaki kontrastını ölç | `#sinifYonet`, `#sinifTablo input[type=color]`, `#temaSecici`, `.rozet` |
| T17 | B22 | `/` | Yakınlaştır (tekerlek), Video sekmesine geç, Etiketleme'ye dön | Şüphe: görünüm sığdırılmış ölçeğe sıfırlanır | `[data-sekme="video"]`, `[data-sekme="etiketleme"]`, `#cv` |
| T18 | B20 | `/?tab=sahi` | Örtüşme alanına 0 yaz, analizi başlat, giden gövdeyi oku | Şüphe: `overlap: 0.2` gider | `#sahiOverlap`, `#sahiCalistir` |
| T19 | B21 | `/` (veri klasörü boş) | Kare yokken Ctrl+S | Şüphe: "Kaydedildi" toast'u, istek yok | `#toast`, `#empty` |
| T20 | B19 | `/` | axe-core ya da benzeri ile Etiketleme, Model, Ayarlar sekmelerini tara; `#dlg`, `#dlgTest`, `#dlgSinif` açıkken tekrar | Beklenen: etiketsiz 10 denetim, adsız 4 dialog, `tablist` içinde rol dışı çocuklar | B19'daki id'ler |
| T21 | B09 (ŞÜPHE) | `/` | AKTIF_SORUNLAR ORTA-2'deki dört düğmeyi, önce `#dlgDuzen` kapatılmış hâlde, sonra açık hâlde dene | Zaman aşımı yalnız pencere açıkken oluyorsa kök neden B09'dur. Ayrı ayrı: "Klasör seç" sunucuda yerel pencere açar (yanıt gelmez); "Link oluştur" pano reddinde `prompt()` açar (`page.on('dialog')` ile yakala) | `#avkKokSec`, `#resimYukleBtn`, `#dsSaglikBtn`, `#ekipEkle` |

---

## Gereksiz karmaşıklık — yalnız ÖNERİ

1. **`index.html` tek dosyada 4406 satır** (353 satır CSS + 760 satır HTML + 3270 satır JS). Betik zaten bölümlere ayrılmış (tuval, liste, model paneli, ayarlar, SAHI, Video Merkezi, eğitim); `sayfalar/` klasöründeki dosyalar aynı küresel adlarla (`S`, `api`, `esc`, `load`) çalışıyor. Aynı desenle `etiketleme-tuval.js`, `model-panel.js`, `sahi.js`, `video-merkez.js` olarak ayrılabilir; derleme adımı gerekmez. Sıra bağımlılığı var (`sayfaSec(BASLANGIC)` 2331'de, tanımlar sonra geliyor).
2. **Sarmalama ile genişletme kırılgan.** `neden-panel.js:96-99` ve `isi-haritasi.js:100-107` küresel `nedenGuncelle` / `ustCiz` işlevlerini `window.x = …` ile değiştiriyor. Bugün çalışıyor (klasik betikte işlev bildirimi yazılabilir küresel özellik); ana betik modüle çevrilirse ya da işlevler `const` olursa sessizce bozulur. `document.dispatchEvent('kare-degisti')` gibi bir olay daha sağlam olur.
3. **Sürüm adlı katmanlar:** `glass-v58.css` (31 kural, 8 `!important`), `experience-v58.js`. İkincisi adının aksine kalıcı işlev taşıyor (`window.egitimIzle`, GPU telemetrisi, çözünürlük rehberi); `egitim-canli.js` gibi bir ad ve `tasarim.css`'e taşınmış kurallar izlenebilirliği artırır.
4. **Aynı yardımcıdan çok kopya:** `esc` 4 adla index.html'de + 5 JS dosyasında; `api`/`apiIstek`/`apiJson` üçlüsü index.html, video_araclari-inline.js ve video_araclari.html'de; `istek()` model-secici.js ve kare-secim.js'te ayrı ayrı. `ortak.js`'e tek kopya konabilir.
5. **Yoklama tek yerden yönetilebilir.** Şu an 6 bağımsız zamanlayıcı var (B11, B14); üçü `/api/durum`'u ayrı ayrı çekiyor. Tek bir "durum otobüsü" (bir kez çek, `durum-geldi` olayı yayınla, `document.hidden`'da dur) hem B07'yi hem B08'i hem B11'in yük kısmını çözer.
6. **Ölü katmanların silinmesi** (B15, B16, B17): `frontend/themes/`, sunucudaki `data-theme` enjeksiyonu, `rapor.html`, `#kurulum`, eski gösterge paneli yedekleri, açıkla/neden işlevleri, `video_araclari.html`'deki kopya betik. `rapor.html` ve `#serit` testle korunuyor; test de güncellenmeli.

## Yapılmayanlar / sınırlar

- Uygulama çalıştırılmadı; hiçbir bulgu ekranda görülmedi.
- `sayfalar/kare-cikarma.js` (582 satır) ve `sayfalar/al-lab.js` (579 satır) baştan sona okunmadı; yalnız `innerHTML`, zamanlayıcı, dinleyici ve `/api` kullanımları desenle tarandı. `al-lab-atlas/` hiç incelenmedi.
- Alan adı uyumu 9 uçta örneklendi; kalan uçlar yalnız yol + yöntem düzeyinde karşılaştırıldı.
- Kontrast oranları ölçülmedi (yalnız sabit renklerin yeri verildi).
- Önizlemenin 640 px genişlikte olduğu backend yorumundan alındı (B02, B12 buna dayanıyor).
- Proje dosyalarına yazılmadı. Yazılan dosyalar: bu rapor ve `gece_2026-11-25/gecici/denetci_frontend/` altındaki 5 betik + `not.txt`.
