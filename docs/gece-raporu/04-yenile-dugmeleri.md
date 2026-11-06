# A3 — "Yenile" ve diğer düğmeler geri bildirim versin

# 1. Ne yapıldı

Düğmeler artık basıldığını gösteriyor. Basınca düğmenin rengi değişiyor, yanında dönen küçük bir simge ve
"Yenileniyor…" yazıyor, iş bitene kadar düğmeye ikinci kez basmak işi yeniden başlatmıyor. İş bitince:

- başarılıysa yeşil **"Güncellendi · 14:32"**,
- hiçbir şey değişmediyse **"Zaten güncel"**,
- hata olduysa kırmızı **"Olmadı"** ve anlaşılır Türkçe mesaj (sayfanın bildirim kutusunda; ayrıca düğmenin üstüne
  gelince de okunur).

Üç buçuk saniye sonra düğme eski yazısına dönüyor. Bunu bütün sayfalar için tek bir yardımcı yapıyor:
`frontend/ortak-dugme.js` (`dugmeIsle`). Renkler tasarım sisteminin kendi renkleri (vurgu, olumlu, olumsuz); yeni renk
yok. Hareket azaltma ayarı açık olan bilgisayarda simge dönmüyor. Klavyeyle basınca odak düğmede kalıyor ve odak çerçevesi
görünüyor (düğme `disabled` yerine `aria-disabled` ile kilitleniyor; `disabled` odağı düğmeden atıyordu).

## "Yenile" neden çalışmıyor görünüyordu?

Kanıtlar kodda ve tarayıcıda:

1. **Model sekmesindeki "Yenile" model listesine hiç dokunmuyordu.** `#istYenile` ve `#miaVeri` yalnızca
   `modelPanelYukle`'ye bağlıydı. O fonksiyon etiket sayılarını ve analizi sunucudan yeniden alıp aynı yere aynı sayılarla
   yeniden çiziyordu. Model seçicileri (`AktifModel`) ve "Hazır YOLO modelleri" listesi hiç tazelenmiyordu; yeni eklenen ya
   da yeni eğitilen model Yenile'yle görünmüyordu.
2. **.pt dosyasını seçmek modeli eklemiyor.** "Model dosyası (.pt)" kutusunda dosya seçmek yalnız seçimdir; kütüphaneye
   ekleme "Modeli kütüphaneye ekle" düğmesiyle olur. Yenile seçilen dosyayı sessizce yok sayıyordu. Artık Yenile
   "Seçtiğin .pt dosyası henüz eklenmedi. Eklemek için ‘Modeli kütüphaneye ekle’ye bas." der.
3. **Düğme basıldığını hiç göstermiyordu.** Ne renk ne yazı değişiyordu; sayılar aynı gelince ekranda hiçbir şey
   kıpırdamıyordu. Kullanıcı haklı olarak "çalışmadı" sandı.
4. **`AktifModel.yukle()` yoldaki eski isteği döndürüyordu.** Aynı anda gelen çağrılar tek isteğe iniyordu (`bekleyen`).
   Model eklendikten hemen sonra çağrılınca, eklemeden *önce* başlamış bir okumanın listesi gelebiliyordu; yeni model yine
   yoktu. Artık `yukle({ zorla: true })` yeni istek açar; Yenile, model ekleme, başka sekmeden gelen haber, yeni tur ve
   ağırlık silme bunu kullanır. Sıra numarası sayesinde yalnız en yeni yanıt ekrana yazılır (eski davranış korunur).
5. **Eğitim geçmişi "Yenile" yoklamaya takılıyordu.** Sayfa 6 saniyede bir kendini yokluyor; yoklama sürerken basılan
   Yenile `store.busy` yüzünden sessizce hiçbir şey yapmıyordu. Artık süren yüklemenin bitmesini bekleyip yeniden yükler,
   model listesini de tazeler. Ayrıca bu düğme iki yerde bağlanıyordu (index.html ve egitim-sonuclari.js; ikincisi
   birincinin üstüne yazıyordu); ölü bağlama kaldırıldı.

**Ek bulgu (A2'den kalma):** `model-secici.js` rozet yazıcısında `sahi` değişkeni SAHI dışındaki rozetlerde `false`
oluyordu ve `false?.dataset.aktif` hata atıyordu. Her model okumasında konsolda hata çıkıyor, ilk rozette döngü durduğu için
"Aktif model: …" rozetleri boş kalıyordu. Düzeltildi (`null`); Playwright'ta sayfa hatası kalmadı, rozet
"Aktif model: yolo11n.pt" yazıyor.

## Düğme listesi

| Sayfa | Düğme id | Önce | Sonra |
|---|---|---|---|
| Model | `istYenile` (Yenile) | Yalnız sayıları aynı veriyle yeniden çiziyordu, iz yok | `dugmeIsle`; sayılar + model listesi + Hazır YOLO modelleri tazelenir; değişiklik yoksa "Zaten güncel"; seçili ama eklenmemiş .pt uyarısı |
| Model | `miaVeri` (Analizi yenile) | Aynı (`modelPanelYukle`) | `istYenile` ile aynı iş ve geri bildirim |
| Model | `disEkle` (Modeli kütüphaneye ekle) | Yalnız devre dışı kalıyordu | "Ekleniyor…" → "Eklendi · saat"; liste `zorla` ile tazelenir |
| Etiketleme | `oneriModelYenile` (Yeni modelle yenile) | "Başlatılıyor…" yazısı, renk yok | "Başlatılıyor…" → "Başlatıldı · saat"; iş sürerken "Öneriler hazırlanıyor…" ve kilit `dugmeIsle.durum` ile korunur |
| Eğitim › Aktif öğrenme | `[data-m-yenile]` (M etiketlerini yenile) | Yalnız toast | `dugmeIsle` |
| Eğitim › Aktif öğrenme | `bMevcutOneri` (Eğitmeden etiket öner) | Yalnız devre dışı | "Başlatılıyor…" → "Başlatıldı · saat"; kilit `dugmeIsle.durum` |
| Eğitim geçmişi | `esYenile` (Yenile) | Yoklama sürerken sessizce hiçbir şey; iz yok | `dugmeIsle`; süren yüklemeyi bekler; model listesi de tazelenir; "Zaten güncel" |
| Eğitim geçmişi | `historyImport` (Kayıtları bul) | Durum yazısı vardı, düğmede iz yok | "Aranıyor…" → "Bulundu"; hata durum yazısında + kırmızı |
| Eğitim geçmişi | `dbKarsilastir` (Karşılaştır) | Yalnız sonuç tablosu / toast | "Karşılaştırılıyor…" → "Karşılaştırıldı" |
| SAHI | `sahiAktifModel` (Aktif modeli kullan) | Önbellekteki modeli yazıyordu, iz yok | Aktif modeli sunucudan yeniden okur; "Yazıldı" ya da "Zaten bu model" |
| Video | `vmVeriUygula` (Bu klasörleri kullan) | Hata kutusu dışında iz yok | "Uygulanıyor…" → "Uygulandı"; hata kutusu korunur |
| Video | `vmVideoYolAc` (Yolu aç; Enter da) | Yalnız bilgi yazısı | "Açılıyor…" → "Açıldı"; Enter aynı düğmeden geçer, ikinci istek açılmaz |
| Video (veri seti) | `ydOlustur` (YOLO Dataset Oluştur) | Devre dışı + durum yazısı | "Oluşturuluyor…" → "Oluşturuldu"; boş klasör artık "başarılı" görünmez |
| Kılavuz | `bHazirla` (Test tahminlerini hazırla) | Devre dışı | "Başlatılıyor…" → "Başlatıldı" |
| Video araçları | `ac` (Aç) | Yalnız bilgi yazısı | "Açılıyor…" → "Açıldı" |
| Tur raporu | — | Düğme yok | Yardımcı yüklü (ileride kullanılabilir) |

Aktif öğrenme "kuyruğu" için ayrı bir yenile düğmesi yok (kuyruk etiketleme listesidir, kendiliğinden tazelenir); o
bölümde iş yapan düğmeler `bMevcutOneri` ve "M etiketlerini yenile"dir. "Yeni tur eğit" ve iptal düğmelerine dokunulmadı:
kendi ilerleme çubukları ve durum yazıları var.

# 2. Hangi dosyalar değişti

- `frontend/ortak-dugme.js` (yeni) — `dugmeIsle`, `dugmeIsle.calistir`, `dugmeIsle.durum`.
- `frontend/tasarim.css` — `.dugme-isliyor`, `.dugme-basarili`, `.dugme-hata`, `.dugme-simge`, reduced-motion kuralı.
- `frontend/index.html` — betik yüklemesi; yukarıdaki düğmeler; `modelSayfasiYenile`; `modelPanelYukle(firlat)`,
  `ydModellerYukle(firlat)`; `vmVeriUygula`/`vmVideoYolAc`/`ydOlustur` hatayı geri atar; ölü `#esYenile` bağlaması kaldırıldı.
- `frontend/egitim-sonuclari.js` — `yukle` / `yukleIc` (zorla yükleme bekler, `{degismedi}`/`{hata}` döner); `esYenile`,
  `historyImport`, `dbKarsilastir`.
- `frontend/model-secici.js` — `yukle({ zorla })`; rozet hatası (`sahi` → `null`).
- `frontend/kilavuz.html`, `frontend/video_araclari.html`, `frontend/rapor.html` — betik yüklemesi (+ `bHazirla`, `ac`).
- `testler/test_a3_dugme_geri_bildirim.py` (yeni), `testler/test_a2_aktif_model.py` (sözleşme `yukle({ zorla: true })`),
  `testler/README.md`.
- `docs/CHANGELOG.md`, `FEATURES.md`, `BUG_HISTORY.md`, `TESTING.md`, `frontend/README.md`, `docs/gece-raporu/README.md`,
  bu rapor ve `docs/gece-raporu/ekran/a3-*.png`.

Backend'e dokunulmadı; URL'ler ve element id'leri aynı.

# 3. Nasıl denendi ve sonuç

- `python -m pytest testler -q`: **346 geçti, 1 atlandı** (önce 327 + 1 atlandı; A3'ün 19 testi eklendi).
- `test_a3_dugme_geri_bildirim.py`: yazısında "yenile" geçen her düğme ve listedeki diğer düğmeler `dugmeIsle` ile bağlı,
  eski düz `.onclick =` kalmadı, betik dört sayfada satır içi koddan önce yükleniyor, CSS sınıfları ve hareket azaltma
  kuralı var, yeni hex renk yok. Bir test `ortak-dugme.js`'i Node ile sahte bir düğmede çalıştırıyor: "Yenileniyor…",
  `aria-busy`, ikinci tıklamanın işi yeniden başlatmaması, "Güncellendi · ss:dd", eski yazıya dönüş, "Zaten güncel",
  kırmızı "Olmadı" + mesaj, `dugmeIsle.durum`.
- Gerçek tarayıcı (Playwright/Chromium, `python run.py --images …/abdul_test_veri --port 5077`; yanıtı görebilmek için
  `/api/model/aktif` 1,2 sn geciktirildi):
  - Model › Yenile: basınca `Yenileniyor…`, sınıf `dugme-isliyor`, `aria-busy=true` → `ekran/a3-yenile-isliyor.png`.
  - İş sürerken ikinci tıklama: yeni `/api/model/aktif` isteği **0**.
  - Bitince `Güncellendi · 11:40` (yeşil) → `ekran/a3-yenile-bitti.png`; 3,5 sn sonra yine `Yenile`.
  - Tekrar basınca `Zaten güncel` → `ekran/a3-yenile-zaten-guncel.png`.
  - Eğitim geçmişi › Yenile: `Zaten güncel` (yoklama aynı kayıtları az önce yüklemişti) → `ekran/a3-egitim-yenile.png`.
  - Sayfa hatası: rozet düzeltmesinden sonra **yok** (öncesinde her model okumasında `reading 'aktif'` TypeError).
- Deneme sonrası sunucu durduruldu, `veri_klasoru.json` git'teki hâline döndürüldü (`git checkout -- veri_klasoru.json`).
  Gerçek veri klasörüne dokunulmadı; açılışta çıkan "Veri setini tek klasörde topla" penceresi "Şimdilik böyle kalsın" ile
  kapatıldı (yalnız tarayıcı belleğine not düşer, dosya taşımaz).

# 4. Verdiğim kararlar ve emin olmadığım yerler

- **`disabled` yerine `aria-disabled`:** İş sürerken düğme `aria-busy` + `aria-disabled` ile kilitleniyor, ikinci
  tıklamayı yardımcı kendisi yok sayıyor. Gerçek `disabled` klavye odağını düğmeden atıyordu. Ekran okuyucu "meşgul,
  devre dışı" duyar.
- **Hata mesajı nerede:** Sayfada zaten bir hata kutusu olan düğmelerde (`vmVeriUygula`, `vmVideoYolAc`, `ydOlustur`,
  `historyImport`, kılavuz, video araçları) ikinci bir bildirim açılmıyor (`mesaj: false`); düğme kırmızı olur, mesaj
  kutuda ve düğmenin ipucunda. Diğerlerinde sayfanın bildirim kutusu (toast) kullanılıyor.
- **"Zaten güncel" ölçütü (Model Yenile):** model anahtarları + mAP, aktif model, etiket sayaçları, sınıf sayıları ve tur
  sayısı aynıysa. Analiz metnindeki küçük ayrıntılar bu imzaya girmiyor; nadiren analiz değişip "Zaten güncel" yazabilir.
  İlk basış her zaman "Güncellendi" der.
- **Durum yazısını değiştiren kod:** `oneriModelYenile` ve `bMevcutOneri`'nin yazısı/kilidi başka yerde de (durum
  yoklaması) değişiyor. Geri bildirimin üstüne yazılmasın diye `dugmeIsle.durum` eklendi; kilit hemen uygulanır, yazı
  geri bildirim bitince gelir. Bu iki düğme iş sürerken "Başlatıldı · saat" yazısını soluk (devre dışı) gösterebilir.
- **Kapsam:** "Yeni tur eğit", iptal düğmeleri, kare seçim yöntemleri, video yükleme gibi uzun işlerin kendi ilerleme
  göstergeleri var; onlara dokunmadım. `#dbKarsilastir`'ın index.html'deki eski bağlaması (egitim-sonuclari.js'in ezdiği)
  yerinde duruyor; ölü kod ama ayrı bir temizlik işi.
- **Playwright ve `aria-disabled`:** Playwright `aria-disabled` düğmeye tıklamayı bekletiyor; ikinci tıklama denemesi
  bu yüzden doğrudan `element.click()` ile yapıldı.
- `.gitignore`'daki `.claude/worktrees/` satırı bu işten değil (başka ajanın worktree'si); dokunmadım.
