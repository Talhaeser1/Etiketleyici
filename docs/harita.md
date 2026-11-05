# Arayüz Haritası (Paket 0 — keşif)

`etiketleyici iş akışı.md` Paket 0 çıktısı. Kod değiştirilmedi; yalnızca neyin nerede olduğu çıkarıldı.
Paket 1–10 bu haritaya dayanır.

---

## 1. Sayfalar ve route'lar

Uygulama **tek sayfa (SPA)**: `frontend/index.html` içinde 8 panel var, üstteki sekme çubuğu
(`#anaSekmeler`) panelleri değiştirir. `?tab=<ad>` ile belirli sekme açılır. Ayrıca birkaç bağımsız HTML
sayfası ve eski adresler için yönlendirmeler var. Tümü `backend/api/sayfalar.py` (Blueprint: `sayfalar`).

| Sekme / sayfa | Adres | Sunulan dosya | Panel id |
|---|---|---|---|
| Etiketleme | `/` veya `/?tab=etiketleme` | `frontend/index.html` (tema enjekte edilir) | `#panel-etiketleme` |
| Video | `/?tab=video` | aynı dosya | `#panel-video` |
| Model | `/?tab=model` · `/model` · `/modeller` · `/modela` (yönlendirme) | aynı dosya | `#panel-model` |
| SAHI | `/?tab=sahi` · `/sahi` (yönlendirme) | aynı dosya | `#panel-sahi` |
| Eğitim | `/?tab=egitim` | aynı dosya | `#panel-egitim` |
| Raporlar | `/?tab=rapor` · `/rapor` (yönlendirme) | aynı dosya | `#panel-rapor` |
| Kılavuz | `/?tab=kilavuz` · `/rehber` (yönlendirme) | aynı dosya | `#panel-kilavuz` |
| Ayarlar | `/?tab=ayarlar` | aynı dosya | `#panel-ayarlar` |
| (gizli panel) Video Araçları | — sekmede yok, yalnızca `#panel-videoarac` | aynı dosya | `#panel-videoarac` |
| Videoyu etiketle (bağımsız) | `/video-etiketle` | `frontend/video_etiket.html` | — |
| Etiketli video önizleme (bağımsız) | `/takip-onizleme` | `frontend/takip_onizleme.html` | — |
| Video araçları (bağımsız) | `/video-araclari` | `frontend/video_araclari.html` | — |
| Video (eski, bağımsız) | `/video` | `frontend/video.html` | — |
| Kılavuz (bağımsız) | `/kilavuz` | `frontend/kilavuz.html` | — |
| Sağlık | `/health` | JSON | — |

### "Modelle video tarama" nerede?
Ayrı bir sayfa **değil**; Model panelinde `data-ray="Video tarama"` bölümü var (`index.html:528`).
İçeriği `frontend/video_etiket-inline.js` bir **shadow DOM**'a basar (`#videoTaramaIcerik`).
Bu dosya, `frontend/video_etiket.html` + içindeki script'in **elle kopyalanmış ikinci kopyasıdır**;
aynı ekran `/video-etiketle` adresinde de bağımsız olarak duruyor. Paket 4'te iki kopya tek yere inmeli.

Aynı durum video araçlarında da var: Video panelindeki `#vmAraclar` bölümü `video_araclari-inline.js`
ile `video_araclari.html`'in kopyasını gömüyor.

---

## 2. Model seçimi yapılan her yer

Şu anda **dört bağımsız model seçimi** var; hiçbiri diğerini bilmiyor.

| # | Yer | Arayüz öğesi | Okuduğu uç | Yazdığı yer | Kullandığı model kaynağı |
|---|---|---|---|---|---|
| 1 | **Ayarlar → Ayarları Aç** penceresi (`ayarPane`, "Temel") | `model` ayarı (açılır liste) | `GET /api/durum` → `ayarlar.model` | `POST /api/ayarlar` → `ayarlar.json` | yalnızca `.pt` **dosya adı**: `config.MODELLER` + `weights/*.pt` + kök `*.pt` (`ayarlar.model_secenekleri()`) |
| 2 | **Model → Hazır YOLO modelleri** listesindeki **Kullan** butonu | `#ydModeller` satır butonu (`index.html:3367`) | `GET /api/desteklenen_modeller`, `GET /api/durum` | `POST /api/ayarlar` ile `ayarlar.model` (yani 1 ile aynı kayıt) | `DESTEKLENEN_MODELLER` (6 hazır model) |
| 3 | **Eğitim → Gelişmiş ayarlar → Model** | `<select id="epModel">` (`index.html:661`) | `GET /api/desteklenen_modeller` | hiçbir yere kalıcı yazılmaz; `POST /api/egitim_pipeline` gövdesinde `model` alanı olarak gider (`localStorage`'da `epModel` olarak hatırlanır, `index.html:3239`) | yalnızca 6 hazır model; kendi modelleri/turları **listelemez** |
| 4 | **Videoyu etiketle / Modelle video tarama** | `<select id="model">` (`video_etiket.html:40` ve `video_etiket-inline.js` kopyası) | `GET /api/video_etiket/bilgi` → `modeller` (eğitim turları) + `kutuphane` (kendi best.pt'leri) | hiçbir yere yazmaz; `POST /api/video_etiket/baslat` gövdesinde `{tur}` ya da `{kutuphane}` olarak gider | `model_listesi()` (tur ağırlıkları) + `MK.listele()` (model kütüphanesi) |
| 5 | **SAHI → Model (.pt)** | `<input id="sahiModel">` serbest metin, varsayılan `yolo11n.pt` | — | — | kullanıcının yazdığı/`/api/sahi/girdi_sec` ile seçtiği serbest yol |

**Aktif model benzeri tek kayıt**: `ayarlar.model` (`backend/servisler/ayarlar.py:19`,
`AYAR_TANIM["model"] = ("secim", "yolo11n.pt", None)`). Aktif öğrenme turu başlangıç ağırlığını buradan
alıyor (`backend/servisler/egitim/tur.py:71` → `ayar['model']`). Ama:
- `"secim"` doğrulaması (`ayarlar.py:124`) değerin `model_secenekleri()` içinde olmasını şart koşuyor →
  **model kütüphanesindeki `<çalışma>/modeller/<kimlik>/best.pt` ve tur ağırlıkları aktif model yapılamıyor.**
- Diskten silinen modeller listelerden düşmüyor: `model_secenekleri()` glob'la tarıyor (silinmiş dosya
  görünmez, bu iyi) ama `ayarlar.model` silinmiş bir ada işaret etmeye devam edebiliyor ve uyarı yok.

**Paket 1 için sonuç:** yeni "aktif model" kaydı sıfırdan yazılabilir ama `ayarlar.model` ile ilişkisi
kurulmalı — aktif öğrenme ve "Kullan" butonu bu alanı okuyor; kırmadan köprülenmesi gerekir.

### Model kütüphanesi (kendi best.pt'leri)
- Depolama: `<çalışma>/modeller/<kimlik>/best.pt` + `meta.json` (`backend/servisler/model/model_kutuphane.py`).
- Uçlar: `GET /api/modeller`, `POST /api/modeller/ekle`, `POST /api/modeller/sil`.
- **Bu üç uç arayüzde hiç kullanılmıyor.** `grep` ile `frontend/` içinde tek çağrı yok. Yani
  "Modellerim (ekle / çıkar)" listesi (Paket 6/1) backend'de hazır, arayüzü yok.
- Model panelindeki "Kendi modelini ekle" formu bunun yerine `POST /api/dis_model` çağırıyor
  (`index.html:2592`) — o uç modeli kütüphaneye eklemez, **yeni bir eğitim turu başlatır**
  (`tur_baslat(manuel=True, dis=...)`): test setinde ölçer ve etiketsiz kareleri tahmin eder.

---

## 3. "Kareleri çıkar" ile "saniye bölme"

Aynı backend işçisine gidiyorlar, **ama farklı işler**:

| Arayüz | Çağrı | `islem` | İşçi fonksiyonu | Çıktı |
|---|---|---|---|---|
| Video paneli → "Kareleri çıkar" (`#vmEtiketCikar`, `index.html:3666`) | `POST /api/arac/baslat` | `kare` | `isciler/video_araclari.kareye_bol()` | klasöre JPEG/PNG kareler |
| Video Araçları → "Karelere ayır" sekmesi (`#tKare`) | `POST /api/arac/baslat` | `kare` | aynı | aynı |
| Video Araçları → "Videoyu böl" sekmesi (`#tBol`) | `POST /api/arac/baslat` | `bol` | `isciler/video_araclari.video_bol()` (ffmpeg) | **tek bir video dosyası** (`parca.mp4`) |

Yani **"saniye bölme" kare üretmiyor**, videodan zaman aralığı kesiyor. Aynı işi yapan iki şey değil:
- `kare`: `baslangic`, `bitis`, `aralik` (her N. kare), `bicim`, `kalite`, `onek` destekliyor.
- `bol`: `baslangic`, `bitis`, `hassas` (kare doğruluğunda kesme) destekliyor.

**Paket 5a için sonuç:** "Her N. kareyi al" ve "Belirli aralık (başlangıç–bitiş)" bugün `kare` işleminde
**zaten var**, tek formda birleştirilmesi yeterli. **"Saniyede X kare al" seçeneği backend'de yok** —
`kareye_bol()`'e fps tabanlı adım eklenmesi gerekir (video fps'i `video_bilgisi()`'nden geliyor).
Çıktı klasörü otomatikleştirme de yeni iş (şu an kullanıcı yazıyor; `index.html:3674` bir varsayılan
üretiyor).

---

## 4. "Veri setine ekle (eski davranış)" akışı

Arayüz: `video_etiket.html` / `video_etiket-inline.js` içindeki **"Ne yapsın?"** bölümü, iki radyo düğmesi
(`#modVideo` = `video`, `#modVeri` = `veri_seti`) + `#modUyari`.

Çağrı: `POST /api/video_etiket/baslat` gövdesi `{mod: "veri_seti", veri_setine_ekle_onay: true, tur, ayar}`.

Backend yolu (`backend/api/video_etiket.py:50`):
1. `gpu_mesgul()` kontrolü (`api/egitim_pipeline.py`).
2. `ve_ayar_temizle()` — `backend/servisler/video/etiketle_is.py`.
3. `mod == "veri_seti"` ise ek şartlar: `veri_setine_ekle_onay is True` **ve** model bir eğitim turu olmalı
   (kütüphane modeliyle veri setine yazılamıyor).
4. `test_kare_numaralari(onek)` — `etiketle_is.py`; aynı videonun test karelerine yakın kareler yasaklanır.
5. İş dosyasına `images` (veri seti yolu) **yazılır** ve işçi `backend/isciler/video_etiket.py` oraya kare +
   `.txt` etiket yazar. `mod == "video"` dalında iş dosyasında `images` **hiç yok** — işçi yazamaz bile.
6. Geri alma: `POST /api/video_etiket/geri_al` + `video_kareleri_onaysiz()` (`etiketle_is.py`),
   `st.DURUM["video_kareleri"]`.

Paket 4 bu akışı arayüzden kaldırıyor. Kaldırıldığında **arayüzden erişilemez hale gelecek** backend
parçaları (silinmeyecek, Paket 10'da listelenecek): `mod="veri_seti"` dalı, `test_kare_numaralari`,
`video_kareleri_onaysiz`, `/api/video_etiket/geri_al`, `st.DURUM["video_kareleri"]`.

---

## 5. Veri klasörü nerede seçiliyor, nerelerde gösteriliyor?

**Kalıcı kayıt:** proje kökünde `veri_klasoru.json` (`backend/depolama/veri_klasoru.py`,
`cekirdek/config.VERI_KLASORU_DOSYASI`). Açılışta `run.py:68` okuyup yüklüyor.

| Yer | Ne yapar | Kod |
|---|---|---|
| Komut satırı `--images/--labels` | seçer + kaydeder | `run.py:63-66` |
| **Etiketleme paneli → "Veri klasörü" bölümü** (`#veriKlasoruKutu`) | seçilmemişse **form**, seçilmişse salt okunur + "Ayarlar'dan değiştir" | `index.html:426`, `vkBilgiYaz()` `index.html:2292` |
| **Ayarlar → "Veri Klasörü" kartı** (`#avkBilgi`, `#avkFormAlan`) | her zaman **düzenlenebilir form** | `index.html:834`, `veriYoluGuncelle()` `index.html:2321` |
| Eğitim → "YOLO Dataset Oluştur" (`#ydVeriYolu`) | salt okunur satır + "Ayarlar'dan değiştir" bağlantısı | `index.html:593`, `index.html:2320` |
| Eğitim → "Eğitim Pipeline" (`#epVeriYolu`) | aynı | `index.html:633` |
| Model → Etiket istatistikleri (`#istVeriYolu`) | aynı | `index.html:500` |
| Model → İyileştirme analizi (`#miaVeriYolu`) | aynı | `index.html:504` |
| Video paneli → "1. Veri kaynağı" bölümü | **ayrı bir seçim**: `#vmImages` / `#vmLabels`, yalnızca etiketli video önizlemesinde kullanılır, global veri klasörünü değiştirmez | `index.html:444` |

Uçlar: `POST /api/veri_seti/sec` (dört düzen: `yolo` / `ayni` / `ayri` / otomatik),
`POST /api/klasor_sec` (klasör penceresi), `GET /api/veri_seti/durum`.

> **Paket 3 için önemli:** Projede **ayrı bir "başlangıç ekranı" yok.** Veri klasörü ya komut satırından
> ya Etiketleme panelindeki bölümden ya da Ayarlar kartından seçiliyor; `veri_klasoru.json` varsa
> açılışta sessizce yükleniyor. Paket 3 "Ayarlar'daki alanı kaldır, başlangıç ekranına dön" diyor —
> önce başlangıç ekranının ne olacağına karar verilmeli (öneri: Etiketleme panelindeki mevcut
> `#veriKlasoruKutu` bölümü "başlangıç ekranı" sayılsın, üst çubuktaki "Klasörü değiştir" oraya gitsin).

---

## 6. "Analizi yenile" butonu backend'de ne yapıyor?

**Hiçbir şey hesaplamıyor.** `#miaVeri` → `modelPanelYukle()` (`index.html:3515`), o da `modelVerisiAl()`
ile dört **GET** atıp sonucu istemci tarafında yeniden çiziyor:

- `GET /api/veri_seti/durum` → `api/veri_seti.py:43`
- `GET /api/durum` → `api/etiketleme.py:225`
- `GET /api/oncelik` → `api/aktif_ogrenme.py:106`
- `GET /api/rapor` → `api/veri_seti.py:36`

Sonra `etiketIstatistikGoster()` + `analizGoster()` DOM'u yazıyor. Metrikler son tamamlanan turun
kayıtlarından okunuyor; **yeni ölçüm/eğitim yapılmıyor.** `#istYenile` ("Yenile") de aynı fonksiyonu
çağırıyor — iki buton birebir aynı işi yapıyor.

Bu yüzden butonda hiç geri bildirim yok: istek genelde hızlı biter, hata olursa yalnızca kutunun içine
metin yazılır (`modelHata()`), butonun kendisi devre dışı kalmaz. **Paket 2'nin tam hedefi bu.**

İsmine benzeyen ama gerçekten iş yapan uçlar (karıştırılmasın):
- `POST /api/analiz_hazirla` + `GET /api/analiz` → test seti tahmini (ayrı süreç), Kılavuz sayfası kullanıyor.
- `GET /api/dataset/saglik` → Ayarlar → "Dataset Sağlık → Analiz Et" (`#dsSaglikBtn`), `servisler/kalite/saglik.py`.
- `POST /api/sahi_tahmin` → SAHI analizi (ayrı süreç).

---

## 7. Uzun süren işler ve durum uçları (Paket 2 kapsamı)

| Buton | Başlat | Durum | İptal | Süreç |
|---|---|---|---|---|
| Videoda göster (`#vmGoster`) | `POST /api/takip/baslat` | `GET /api/takip/durum` | `POST /api/takip/iptal` | `isciler/takip_onizleme.py` |
| Kareleri çıkar (`#vmEtiketCikar`) | `POST /api/arac/baslat` | `GET /api/arac/durum?id=` | `POST /api/arac/iptal` | `isciler/video_araclari.py` |
| Videoyu etiketle BAŞLAT | `POST /api/video_etiket/baslat` | `GET /api/video_etiket/durum` | `POST /api/video_etiket/iptal` | `isciler/video_etiket.py` |
| YOLO Dataset Oluştur (`#ydOlustur`) | `POST /api/yolo_dataset_olustur` | `/api/yolo_dataset_olustur/durum` | `/api/yolo_dataset_olustur/iptal` | `servisler/egitim/web_egitim.py` |
| Eğitimi başlat (`#epBaslat`) | `POST /api/egitim_pipeline` | `/api/egitim_pipeline/durum` | `/api/egitim_pipeline/iptal` | aynı |
| Şimdi eğit (`#bEgit`) | `POST /api/egit` | `GET /api/durum` | `POST /api/iptal` | `servisler/egitim/tur.py` |
| Model İndir (`#ydModeller`) | `POST /api/model_indir` | `GET /api/model_indir/durum?id=` | — | `servisler/model/indirme.py` (thread) |
| SAHI Başlat (`#sahiCalistir`) | `POST /api/sahi_tahmin` | `GET /api/sahi/durum` | `POST /api/sahi/iptal` | `servisler/model/sahi_is.py` |
| SAHI önizleme / CSV (v5.15) | — | `GET /api/sahi/onizleme`, `GET /api/sahi/csv` | — | `servisler/model/sahi_is.py` |
| Analizi yenile (`#miaVeri`) / Yenile (`#istYenile`) | 4× GET (bkz. 6) | — | — | yok (istek içinde) |
| Dataset Sağlık (`#dsSaglikBtn`) | `GET /api/dataset/saglik` | — | — | yok (istek içinde) |

Hepsi aynı anda GPU kullanamaz: `api/egitim_pipeline.gpu_mesgul()` (→ `utils/gpu.gpu_mesgul`)
`st.IS`, `st.ANALIZ`, `st.VIDEO`, `st.VE` ve `WebIsler.active` üzerinden kilit kuruyor; çakışmada 409 döner.

**Mevcut geri bildirim altyapısı:** `toast(msg, ms)` (`index.html:1067`, tek `#toast` öğesi, üst üste
binebilir), `api(url, body)` (`index.html:1168`, hata mesajını `Error.message`'a koyar), ilerleme çubuğu
kalıpları (`.bar > i`: `#vmProgressKutu`, `#epBarKutu`, `#mdBarKutu`). Ortak bir "buton + dönen simge +
kilit" bileşeni **yok**; her buton kendi `disabled` yönetimini elle yapıyor (ya da hiç yapmıyor).

---

## 8. Sekme → bileşen → backend özet tablosu

### Video (`#panel-video`)
| Bölüm | Öğe | Backend |
|---|---|---|
| 1. Veri kaynağı | `#vmImages`, `#vmLabels`, `#vmVeriUygula` | yalnızca istemci tarafı; yollar önizlemeye gider |
| 2. Video | `#vmVideoDosya`, `#vmVideoYol` | `POST /api/video/yukle`, `POST /api/video/yol`, `GET /api/video/bilgi` |
| 3. İşlem | `#vmGoster` | `POST /api/takip/baslat` (mevcut etiketleri çizer, **model çalıştırmaz**) |
| 3. İşlem | `#vmAralik`, `#vmEtiketCikar` | `POST /api/arac/baslat` `islem=kare` |
| 4. Sonuç | `#vmSonuc`, `#vmProgressBar`, `#vmOynatici` | `GET /api/takip/durum`, `GET /api/arac/durum`, `GET /api/takip/<jid>/dosya/<ad>` |
| Diğer araçlar | `#videoAracIcerik` | `video_araclari-inline.js` → `/api/arac/*` |

### Model (`#panel-model`)
| Bölüm | Öğe | Backend |
|---|---|---|
| Etiket istatistikleri | `#istYenile`, `#istSonuc` | 4× GET (bkz. 6) |
| İyileştirme analizi | `#miaVeri`, `#miaSonuc` | aynı 4× GET |
| Hazır YOLO modelleri | `#ydModelAra`, `#ydModeller` | `GET /api/desteklenen_modeller`, `POST /api/model_indir`, `POST /api/ayarlar` |
| Kendi modelini ekle | `#disDosya`, `#disYol`, `#disMod`, `#disGenislik`, `#disImgsz`, `#disEkle`, `#disGpuOner` | `POST /api/dis_model` (**tur başlatır**), `GET /api/gpu_oneri` |
| Video tarama | `#videoTaramaIcerik` | `video_etiket-inline.js` → `/api/video_etiket/*` |
| Kısaca | `#mdKisaca` | aynı 4× GET |

### Eğitim (`#panel-egitim`)
| Bölüm | Öğe | Backend |
|---|---|---|
| Eğitim sonuçları | `#egitim-sonuclari` | `egitim-sonuclari.js` → `GET /api/egitimler`, `/api/egitim/<id>`, `/api/egitim/karsilastir`, `/api/sistem` |
| YOLO Dataset Oluştur | `#ydCikti`, `#ydOran`, `#ydSeed`, `#ydMod`, `#ydResize`, `#ydOlustur` | `POST /api/yolo_dataset_olustur` |
| Eğitim Pipeline | `#epCikti`, `#epOranlar`, `#epSiniflar` + gelişmiş (`#epSeed`, `#epModel`, `#epEpochs`, `#epImgsz`, `#epBatch`, `#epPatience`, `#epWorkers`, `#epCihaz`, `#epOptimizer`, `#epLr0`, `#epFreeze`, `#epFlipud`, `#epMosaic`) | `POST /api/egitim_pipeline` |
| Aktif öğrenme durumu | `#bEgit`, `#bMevcutOneri`, `#bIptal`, `#bAyar` | `POST /api/egit`, `POST /api/mevcut_model_oneri`, `POST /api/iptal`, `POST /api/ayarlar` |
| Sayılar / emek / eğri / turlar | `#mdSayi`, `#mdEmek`, `#mdEgri`, `#mdTurlar` | `GET /api/durum`, `/api/davranis_ozet`, `/api/egri.csv`, `/api/rapor` |
| (JS ile eklenen) Görüntülerine göre eğitim ayarı | `experience-v58.js:15` → `#kaynakCoz`, `#egitimHedef`, `#cozUygula` + "4K kaynak…" metni (`experience-v58.js:6`) | yok, tamamen istemci tarafı |

### Ayarlar (`#panel-ayarlar`)
| Bölüm | Öğe | Backend |
|---|---|---|
| Veri Klasörü | `#avkBilgi`, `#avkFormAlan`, `#resimYukleBtn` | `POST /api/veri_seti/sec`, `POST /api/klasor_sec`, `POST /api/resim/yukle` |
| Uygulama | `#ayarAyarlarAc2` → ayar penceresi (`ayarPane`, `index.html:3021`) | `GET /api/durum`, `POST /api/ayarlar` |
| Dataset Sağlık | `#dsSaglikBtn` | `GET /api/dataset/saglik` |
| Tema | `#temaSecici` | `tema.js` (yerel) + `/health` teması |
| Ekip | `.ekip` bölümü | `/api/etiketci_*` |

---

## 9. Paket planıyla çelişen noktalar (kararlar alındı)

> **Kullanıcı kararları (Paket 0 onayı):** (1) Paket 4 `video_etiket` akışına uygulanacak, adı "Videoyu etiketle";
> mevcut `/api/takip/baslat` önizlemesi silinmeyecek, adı "Etiketleri videoda göster" olacak ve Video sayfasında
> kalacak. (2) Başlangıç ekranı = Etiketleme sekmesindeki "Veri klasörü" bölümü; Ayarlar'daki kart kalkacak, üst
> çubukta "Klasör: <ad> · Klasörü değiştir" olacak. (3) İki kopya arayüz Paket 4'ten önce tek kaynağa inecek.
> (4) AI asistanı OpenAI uyumlu genel bağlantı olacak (adres, model adı, API anahtarı Ayarlar'dan) — Paket 8.
>
> **Paket 1 ile çözülen:** 4. madde. Yeni `aktif_model.json` kaydı eklendi, `ayarlar.model` köprüyle korundu
> (ayrıntı: `backend/servisler/model/README.md`, `docs/CHANGELOG.md`).


1. **Paket 4 / "Videoda göster" adı iki ayrı özelliğe denk geliyor.**
   - Video panelindeki **"Videoda göster"** = `/api/takip/baslat`, *mevcut `.txt` etiketleri* videonun
     üstüne çizer, **model çalıştırmaz**. `claude.md` bunu koruma altına almış ("Video Preview must NEVER
     run YOLO inference").
   - Paket 4'ün tarif ettiği ekran (model seçici, güven eşiği, sınıf filtresi, `etiketli_video.mp4`) ise
     **"Modelle video tarama"** = `/api/video_etiket/baslat`.
   - Öneri: Paket 4'ü `video_etiket` akışına uygula ve adını **"Videoyu etiketle"** yap; mevcut takip
     önizlemesi Video sayfasında **"Etiketleri videoda göster"** adıyla kalsın. (Onay bekliyorum.)
2. **Paket 3 / başlangıç ekranı yok** (bkz. bölüm 5). Üst çubuktaki "Klasörü değiştir" nereye gitsin?
3. **Paket 5a / "saniyede X kare"** backend'de yok; `kareye_bol()`'e eklenecek yeni iş (bkz. bölüm 3).
4. **Paket 1 / aktif model** `ayarlar.model` ile çakışıyor: o alan yalnızca düz `.pt` dosya adı kabul
   ediyor, kütüphane modelini/tur ağırlığını alamıyor (bkz. bölüm 2). Yeni kayıt eklenirken aktif öğrenme
   (`tur.py:71`) kırılmamalı.
5. **Paket 6 / "Modellerim" listesi**: `/api/modeller*` uçları hazır, arayüzü yok; "Kendi modelini ekle"
   formu bunun yerine tur başlatan `/api/dis_model`'e gidiyor. Paket 6'da ikisinin ayrışması gerek
   (ekleme = kütüphane, ölçme = Paket 7).
6. **İki kopya arayüz**: `video_etiket.html` ↔ `video_etiket-inline.js` ve
   `video_araclari.html` ↔ `video_araclari-inline.js`. Paket 4/5'te tek kaynağa indirilmeli, aksi halde
   her değişiklik iki yere yazılacak.

---

## 10. Katman kuralları (değişiklik yaparken)

`claude.md` ve `backend/README.md` gereği: `backend/api` (yalnızca HTTP) → `backend/servisler` (mantık) →
`backend/depolama` (disk) → `backend/utils` (saf yardımcı). `backend/cekirdek` her katmandan import
edilebilir. Blueprint'lere `url_prefix` **verilmez**; adresler sabit. Etiketçinin çağırabileceği uçlar
`backend/cekirdek/yetki.py` → `ETIKETCI_UCLARI` içinde tam adıyla listelidir — **yeni uç eklenince oraya
da eklenmeli**, yoksa 403 döner. İşçiler (`backend/isciler`) `durum`, `api` ve Flask import etmez.
