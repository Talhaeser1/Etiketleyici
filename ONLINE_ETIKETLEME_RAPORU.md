# İnternet üzerinden ortak etiketleme: çözüm karşılaştırması ve öneri

Tarih: 2026-11-25/26 gecesi. Hazırlayan: online-mimar alt ajanı. Ana projenin hiçbir kaynak dosyası değiştirilmedi;
bu dosya proje köküne eklenen tek yeni dosyadır. Hiçbir görüntü dış hizmete yüklenmedi, hesap ya da tünel açılmadı.

Sayıların etiketi: **[ÖLÇÜLDÜ]** = bu gece bu makinede ölçüldü · **[RESMÎ]** = sağlayıcının resmî sayfasından
2026-11-25'te okundu · **[TAHMİN]** = hesap ya da varsayım · **[DOĞRULANAMADI]** = kaynak bulunamadı.

## 1. Kısa özet ve öneri

1. **Öneri: mevcut yapıyı koru (kendi bilgisayarın + tünel), görüntü yolunu değiştir.** Etiketçiye özgün 4K dosya
   yerine uzun kenarı 1920 olan AVIF/WebP git; yakınlaşınca yalnız bakılan bölgenin 512 px'lik tam çözünürlüklü
   karoları insin; tarayıcı aynı görüntüyü ikinci kez indirmesin; kare sahiplenme kira süreli, kayıt sürüm numaralı olsun.
2. **Neden:** görüntüler hiçbir dış hizmete yüklenmez (senin kesin kuralın), hesap ve kart gerekmez, etiketçi modu
   zaten var; değişen yalnız görüntü ve kayıt yolu. Prototipte çalıştığı ölçüldü.
3. **Bugünkü durum [ÖLÇÜLDÜ]:** etiketçi her karede özgün dosyayı da indiriyor: **kare başına 3,43–3,48 MB**
   (4–6 istek). 1.000 kare ≈ **3,4 GB senin upload'un + 3,4 GB arkadaşlarının download'u**.
4. **Önerilen çözümde [ÖLÇÜLDÜ, prototip]:** kare başına **0,21 MB** (AVIF, karosuz), **0,27 MB** (WebP, karosuz),
   **0,43 MB** (AVIF + ortalama 5,25 karo). Aynı kareye dönüşte **0 bayt görüntü**. Bugüne göre 8–16 kat az.
5. **1.000 kare için beklenen tüketim [TAHMİN, ölçülen boyutlardan]:** senin upload'un 0,28–0,55 GB, arkadaşlarının
   toplam download'u aynı (3 kişiyse kişi başı 0,09–0,18 GB), senin download'un ≈ 5 MB. 10.000 kare: 2,8–5,5 GB.
6. **İlk 3 adım:** (a) B02 hatasını kapat: özgün dosyanın her karede inmesini durdur (tek başına 3,4 MB → ~0,06 MB,
   ama 640 px ile küçük nesne güvenli değil); (b) çok kullanıcılı kullanımdan önce dört ön koşul hatayı düzelt
   (büyük/küçük harfle sahiplik atlatma, sahipsiz etiketin ezilmesi, eşzamanlı kayıtta HTTP 500, kayıt yoldayken
   çizilen kutunun kaybolması); (c) Prototip 1'deki görüntü ucunu (1920 AVIF/WebP + değişmez önbellek + karo) uygulamaya taşı.
7. **İkinci tercih:** arkadaşlarla yüz yüze görüşebiliyorsan görüntüleri USB ile bir kez ver, internetten yalnız
   etiket aksın (Çözüm 5 ya da 7): internet tüketimi 1.000 karede ~5 MB'ye iner.
8. **Senin kararını bekleyenler:** görüntülerin bir buluta (ör. Cloudflare R2) konmasına izin verip vermediğin;
   tarifende upload'un kotadan düşüp düşmediği. Ayrıntı Bölüm 8.

Ayrıntılı kaynak raporlar: [web araştırması](../gece_2026-11-25/ajan_raporlari/online_01_web_arastirmasi.md) ·
[sıkıştırma ölçümleri](../gece_2026-11-25/ajan_raporlari/online_02_sikistirma_olcumleri.md) ·
[arka uç denetimi](../gece_2026-11-25/ajan_raporlari/denetim_01_backend.md) ·
[ön yüz denetimi](../gece_2026-11-25/ajan_raporlari/denetim_02_frontend.md) ·
prototipler: `..\gece_2026-11-25\prototipler\`.

## 2. Mevcut durum

### 2.1 Etiketçi modu bugün nasıl çalışıyor (koddan)

| Konu | Bugünkü davranış | Kanıt |
|---|---|---|
| Dışarı açılma | `python run.py --tunel`: Cloudflare Quick Tunnel (hesapsız, adres her açılışta değişir). `--public-url`: ayrı kurulmuş kalıcı tünelin adresi | `run.py:49-62`, `backend/servisler/tunel.py` |
| Kimlik | Kişiye özel anahtarlı link (`/?anahtar=...`), 30 günlük çerez. Yalnız 127.0.0.1'den ve vekil başlığı olmadan gelen istek yöneticidir | `backend/cekirdek/yetki.py:24-36`, `ekip/etiketci.py:309-313` |
| Yetki | Etiketçi yalnız `ETIKETCI_UCLARI` listesindeki 13 ucu çağırabilir | `yetki.py:13-18` |
| Kare ayırma | Etiketçi bir kareyi açınca 10 dakika ona ayrılır; bir kişi aynı anda tek kare tutar. Ayırmalar bellekte; kalp atışı yok, süre yalnız kareyi açınca/kaydedince başlar | `ekip/etiketci.py:34, 153-164` |
| Liste | Etiketçiye yalnız etiketleyebileceği kareler gönderilir (test/tampon, başkasında açık, başkasının etiketlediği kareler gizli) | `backend/api/etiketleme.py:36-83` |
| Kayıt | "İnceleme" yetkisinde kayıt yöneticinin onayına düşer; "doğrudan" yetkide ana etikete yazılır. Sürüm denetimi yok: son yazan kazanır | `api/etiketleme.py:159-213` |
| Tutarlılık | Karelerin %5'i ikinci kişiye kör olarak verilir | `ekip/etiketci.py:35, 48-50` |
| Görüntü | `/api/image/<ad>`: uzun kenar 640 px, JPEG q80, diskte önbellekli, `max-age=86400` + ETag. `?orijinal=1`: özgün dosya, `max-age=3600` | `api/etiketleme.py:86-101`, `servisler/etiketleme.py:19-46`, `cekirdek/config.py:10-11` |
| Yakınlaşma | Önizleme pikseli ekranda 1,25 pikselden büyükse özgün dosya arkadan indirilir | `frontend/index.html:1651-1658` |
| Ön yükleme | Sıradaki iki karenin 640 px önizlemesi önceden iner | `frontend/index.html:1535-1542` |
| Kendi kopyası | Etiketçi "klasör seç" derse kaydettiği her karenin ÖZGÜN dosyası ayrıca iner; "Hepsini indir" zip'i özgün dosyaları içerir | `frontend/index.html:1378-1382`, `backend/api/ekip.py:116-148` |

### 2.2 Ölçüm: bir etiketçi 20 kare gezince ne aktarılıyor [ÖLÇÜLDÜ]

Yöntem: uygulamanın kopyası (`gecici\uygulama_B`, dosyaları değişmedi) 5105 portunda, veri `gecici\veri_B` (3840×2160),
Edge headless; bayt = tarayıcının telden aldığı (başlık + gövde, CDP `encodedDataLength`). Tünel yok (yerel); TLS ek
yükü sayılmadı. Ham veri: `..\gece_2026-11-25\prototipler\olcum_mevcut\sonuc\`.

| Kimlik | Pencere | Tuval | Sığdırma ölçeği | Kare başına bayt | Kare başına istek | Özgün dosya indi mi |
|---|---|---|---|---|---|---|
| Yönetici | 1366×768 | 836×658 | 1,27 | **3,43 MB** | 6,3 | Evet, 20 karenin 20'sinde |
| Yönetici | 1920×1080 | 1390×970 | 2,11 | **3,43 MB** | 6,3 | Evet, 20/20 |
| Etiketçi | 1366×768 | 836×658 | 1,27 | **3,48 MB** | 4,5 | Evet, 20/20 |
| Etiketçi (her karede kutu çizip kaydetti) | 1920×1080 | 1390×970 | 2,11 | **3,48 MB** | 5,5 | Evet, 20/20 |
| Yönetici (10 kare) | 1280×720 | 750×610 | 1,14 | 0,07 MB | - | Hayır (ölçek 1,25'in altında) |

Kare başına dağılım (etiketçi, 1366×768): özgün dosya 3,42 MB; 640 px önizleme 0,056 MB (ön yüklemeyle 22 istek);
etiket okuma 0,4 KB; kayıt yanıtı 0,2 KB; diğer uçlar 0,35 KB. İlk açılışta bir kez 0,71–0,80 MB arayüz dosyası iner.

Sonuçlar:

- **Ön yüz denetimindeki B02 doğrulandı.** 640 px önizleme 836 px'lik tuvale sığdırılınca ölçek 1,27 olur, 1,25
  eşiği aşılır ve kullanıcı hiç yakınlaşmadan özgün dosya iner. Yalnız çok küçük pencerede (1280×720) inmez; orada da
  ilk yakınlaşmada iner.
- **Önbellek:** aynı karelere geri dönüşte görüntüler tarayıcı önbelleğinden geldi (özgün dosyalarda 0 bayt). Ancak
  özgün dosyanın önbellek ömrü 1 saattir; sonrasında tarayıcı sunucuya yeniden sorar (dosya değişmediyse 304 beklenir;
  bu ölçülmedi, koddan çıkarım). Başka bir tarayıcı ya da cihazda her şey yeniden iner.
- **"Bugün arkadaşım 1.000 kare etiketlese kotamdan ne gider?"** ≈ 1.000 × 3,4 MB = **3,4 GB upload** [ÖLÇÜLEN kare
  başı bayttan hesap]; arkadaşın kotasından da 3,4 GB download. Tüm setin ortalama dosya boyutuyla (3,14 MB) 3,2 GB.
  Arkadaş "klasör seç" ya da "Hepsini indir" kullanırsa özgün dosyalar ikinci kez iner (koddan; ölçülmedi).

### 2.3 Bilinen açıklar ve bu işe etkisi

Bu gece bulunan hatalardan çok kullanıcılı internet kullanımını doğrudan etkileyenler. Hiçbiri düzeltilmedi.

| Bulgu | Kaynak | Ortak kullanıma etkisi | Ön koşul mu |
|---|---|---|---|
| B02: her karede özgün dosya iniyor | ön yüz denetimi B02; bu rapor 2.2 | Kotanın asıl tüketicisi | **Evet** (Aşama 1) |
| Büyük/küçük harf değiştirerek sahiplik ve test seti korumasını atlatma | arka uç denetimi #1 (KRİTİK) | Bir etiketçi başkasının ve test setinin etiketini silebilir | **Evet** |
| Sahipsiz etiketin ezilmesi (önceden etiketli veri seti, içe aktarma) | arka uç denetimi #3 | Var olan etiketler yedeksiz kaybolabilir | **Evet** |
| Eşzamanlı kayıtta HTTP 500 (geçici dosya adı yalnız PID) | arka uç denetimi #6 | Birkaç kişi aynı anda kaydedince kayıt düşer | **Evet** |
| B01: kayıt isteği yoldayken çizilen kutu kaybolur | ön yüz denetimi B01 | Tünelde gecikme uzun olduğu için sık yaşanır | **Evet** |
| CSRF denetimi alt dize eşleşmesi, Host denetimi yok | arka uç denetimi #2 (KRİTİK) | Yönetici makinesi internete açıkken kötü bir sayfa yönetici uçlarını çağırabilir | Evet (tüneli açmadan önce) |
| Bozuk `etiketci.json` sessizce boş sayılır | arka uç denetimi #8 | Davetler ve sahiplik kaybolur; sahipsiz etiket açığını büyütür | Önerilir |
| Etiketçi, listede görmediği kareyi (test karesi dahil) ad tahminiyle indirebilir; `?orijinal=1` de açık | arka uç denetimi, "image/kirpinti" notu | Gizlilik ve kota: istenen her kare tam boy iner | Önerilir (Aşama 1 ile birlikte) |
| Kayıtta sürüm denetimi yok; yönetici, etiketçinin açık tuttuğu kareyi ezebilir | arka uç denetimi #6 eki | Sessiz veri kaybı | Aşama 2'de çözülür |
| Ayırmalar bellekte, kalp atışı yok | bu rapor 2.1 | 10 dakikadan uzun süren karede ayırma düşer; sunucu yeniden başlarsa hepsi düşer | Aşama 2'de çözülür |

## 3. Yedi çözüm

### 3.0 Ortak varsayımlar ve birim değerler

| Değer | Sayı | Etiket |
|---|---|---|
| Bugün, kare başına | 3,4 MB | [ÖLÇÜLDÜ] Bölüm 2.2 |
| Uzun kenar 1920, AVIF q45 | 0,19 MB (veri_B, prototip); 0,17 MB (40 karelik örneklem) | [ÖLÇÜLDÜ] |
| Uzun kenar 1920, WebP q60 | 0,25 MB (veri_B, prototip); 0,31 MB (40 karelik örneklem) | [ÖLÇÜLDÜ] |
| 512 px tam çözünürlüklü karo, WebP q80 | 0,041 MB (prototipte 105 karo ortalaması; sıkıştırma raporunda 0,041) | [ÖLÇÜLDÜ] |
| Etiket ve sahiplenme istekleri, sunucudan çıkan | 0,6 KB/kare | [ÖLÇÜLDÜ] prototip |
| Etiket ve istek başlıkları, sunucuya gelen | en çok 5 KB/kare | [TAHMİN] (istek başlıkları ölçülmedi) |
| Parti zip'i (1920 WebP q60) | 0,31 MB/kare; geri dönen etiket zip'i 0,24 KB/kare | [ÖLÇÜLDÜ] Prototip 2 |

Tahmin senaryoları (hepsi [TAHMİN], ölçülen birimlerden):

- **Tipik:** tarayıcı AVIF destekliyor, kare başına ortalama 2 karo: 0,19 + 2 × 0,041 = 0,27 MB.
- **Kötümser:** WebP, kare başına 5 karo: 0,31 + 5 × 0,041 = 0,52 MB.
- **Tekrar bakış:** karelerin %5'i ikinci kişiye de gider (mevcut tutarlılık oranı) → × 1,05. Yöneticinin incelemesi
  kendi bilgisayarında olduğu için ağ tüketmez. Aynı kişinin aynı kareye dönüşü 0 bayttır (önbellek).
- Sonuç: tipik **0,28 MB/kare**, kötümser **0,55 MB/kare**. Bugünkü durum × 1,05 = 3,6 MB/kare.
- Uzak etiketçi sayısı 3; kareler eşit paylaşılır; sen kendi bilgisayarında etiketlersen ağ tüketmezsin.
- 1 GB = 1000 MB. "Upload" senin (ana bilgisayarın) gönderdiği, "download" arkadaşların indirdiğidir.

### Çözüm 1 — Kendi bilgisayarın + tünel, iyileştirilmiş görüntü yolu (ÖNERİLEN)

- **Çalışma mantığı:** bugünkü düzen kalır (Flask ana bilgisayarda, Cloudflare tüneli). Görüntü ucu özgün dosya yerine
  uzun kenarı 1920 olan AVIF (tarayıcı desteklemiyorsa WebP) verir; adres içerik özetlidir ve `immutable` başlığı taşır;
  Service Worker görüntüyü kalıcı önbelleğe koyar. Yakınlaşınca yalnız görünen bölgenin 512 px karoları istenir.
  Kare sahiplenme kira sürelidir (kalp atışıyla uzar), kayıt sürüm numaralıdır. Prototip 1 bunun çalışan çekirdeğidir.
- **Görüntüler nerede:** yalnız senin diskinde. Arkadaşlarda yalnız tarayıcı önbelleği. Tünelden geçerken
  Cloudflare'in ağından aktarılır ama orada saklanmaz (Quick Tunnel önbelleklemez) [TAHMİN: önbelleksiz geçiş
  varsayılan davranıştır; resmî sayfada ayrıca doğrulanmadı].
- **İnternet tüketimi:** her görüntü baytı bir kez senin upload'undan ve bir arkadaşın download'undan düşer.
- **Veri tüketimi [TAHMİN]:**

  | Kare | Senin upload'un | Arkadaşların toplam download'u | Arkadaş başına (3 kişi) | Senin download'un |
  |---|---|---|---|---|
  | 100 | 28–55 MB | 28–55 MB | 9–18 MB | 0,5 MB |
  | 1.000 | 0,28–0,55 GB | 0,28–0,55 GB | 0,09–0,18 GB | 5 MB |
  | 10.000 | 2,8–5,5 GB | 2,8–5,5 GB | 0,9–1,8 GB | 50 MB |

- **Eş zamanlı çalışma:** var. Quick Tunnel aynı anda 200 istek taşır, fazlası 429 alır [RESMÎ]; 3–5 etiketçi için yeter.
- **Kurulum ve aylık maliyet:** düşük; `cloudflared` zaten kullanılıyor. 0 TL/ay. Adres her açılışta değişir; sabit
  adres için Cloudflare'e bağlı bir alan adı gerekir (yıllık ücretli) [RESMÎ].
- **Ücretsiz kullanım (2026-11-25):** Quick Tunnel hesapsız; 200 eşzamanlı istek; SSE yok; çalışma süresi garantisi yok
  [RESMÎ: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/].
  Tünelde veri/bant sınırı olup olmadığı [DOĞRULANAMADI]. Cloudflare şartlarındaki "ücretli hizmet olmadan orantısız
  resim sunma" kısıtının tünele uygulanıp uygulanmadığı [DOĞRULANAMADI]
  (https://www.cloudflare.com/service-specific-terms-application-services/).
- **Güvenlik ve veri kaybı:** adres herkese açıktır, koruma yalnız kişisel anahtardır; Bölüm 2.3'teki açıklar
  kapatılmadan açılmamalı. Tek kopya senin diskinde: günlük etiket yedeği şart. Uygulama Flask'ın geliştirme
  sunucusuyla çalışıyor; internete açık kullanım için üretim sunucusu (ör. waitress) önerilir (paket kurulumu gerekir).
- **Entegrasyon:** `backend/api/etiketleme.py` (görüntü ve karo uçları, sürümlü kayıt), `backend/servisler/etiketleme.py`
  (1920 AVIF/WebP ve karo üretimi), `backend/cekirdek/config.py`, `backend/cekirdek/yetki.py` (yeni uçlar listeye),
  `backend/servisler/ekip/etiketci.py` (kalp atışı, kalıcı ayırma), `backend/utils/ortak.py` (atomik yazım),
  `frontend/index.html` (`load`, `hiResIste`, `save`), yeni `frontend/sw.js`, testler ve belgeler.
  Kaba süre: ön koşul düzeltmeler 2–3 + görüntü yolu 2–3 + sahiplenme/sürüm 2 + test/belge 1–2 = **7–10 iş günü** [TAHMİN].
- **Ana bilgisayar açık kalmalı mı:** evet, etiketleme süresince (uyku kapalı).
- **Çift etiketleme nasıl önlenir:** kira süreli sahiplenme: kare tek atomik güncellemeyle bir kişiye yazılır, tarayıcı
  30 saniyede bir kalp atışı yollar, atış kesilirse süre dolar ve kare havuza döner. Prototipte sınandı (Bölüm 6).
- **Etiketler merkezi olarak nerede:** senin diskinde YOLO `.txt`; her karenin sürüm numarası ve kim/ne zaman/önceki
  içerik geçmişi küçük bir SQLite dosyasında. Eski sürümle gelen kayıt 409 alır, dosyaya dokunulmaz.

### Çözüm 2 — Özel sanal ağ (Tailscale / ZeroTier)

- **Çalışma mantığı:** herkes aynı özel ağa girer; arkadaşlar senin bilgisayarının özel adresine bağlanır. Herkese
  açık adres yoktur. Uygulama katmanı Çözüm 1 ile aynıdır.
- **Görüntüler nerede:** senin diskinde.
- **İnternet tüketimi:** Çözüm 1 ile aynı bayt + tünel başlığı için yaklaşık %5 [TAHMİN]. Kota kazandırmaz.
- **Veri tüketimi [TAHMİN]:** upload = download: 100 kare 29–58 MB; 1.000 kare 0,29–0,58 GB; 10.000 kare 2,9–5,8 GB.
  Senin download'un 0,5 / 5 / 50 MB.
- **Eş zamanlı çalışma:** var; sınırı senin upload hızın belirler.
- **Kurulum ve maliyet:** orta: her arkadaş hesap açıp istemci kurar. 0 TL/ay.
- **Ücretsiz kullanım (2026-11-25):** Tailscale Personal 6 kullanıcı, ticari olmayan kullanım
  [RESMÎ: https://tailscale.com/pricing]; ZeroTier 10 cihaz, 1 ağ [RESMÎ: https://www.zerotier.com/pricing/].
  Türkiye'de mobil/CGNAT hatlarda doğrudan bağlantı kurulup kurulamayacağı [DOĞRULANAMADI].
- **Güvenlik ve veri kaybı:** erişim açısından en güvenlisi (sunucu internete açılmaz). Veri kaybı riski Çözüm 1 ile aynı.
- **Entegrasyon:** kodda çok az (sunucunun özel ağ adresini dinlemesi: `run.py`; yönetici ayrımı `yerel_mi` ile zaten
  127.0.0.1'e bağlı). 0,5–1 iş günü + Çözüm 1'in işleri [TAHMİN].
- **Ana bilgisayar açık kalmalı mı:** evet.
- **Çift etiketleme / etiket saklama:** Çözüm 1 ile aynı.

### Çözüm 3 — Görüntüler bulut nesne deposunda, etiketler küçük bir API'de

- **Çalışma mantığı:** görüntüler bir kez küçültülüp nesne depoya (ör. Cloudflare R2) yüklenir; tarayıcı görüntüyü
  doğrudan oradan çeker. Etiket ve sahiplenme ya senin Flask'ında kalır (3a) ya da bulut işlevine taşınır (3b).
- **Görüntüler nerede:** üçüncü tarafın bulutunda (küçültülmüş kopya); özgünler sende. **Bu, "görüntüleri harici
  hizmetlere yükleme" kuralınla çelişir; ancak sen açıkça izin verirsen uygulanabilir.**
- **İnternet tüketimi:** senin upload'un tek seferliktir; kaç kişi kaç kez bakarsa baksın artmaz. Arkadaşların
  download'u Çözüm 1 ile aynıdır.
- **Veri tüketimi [TAHMİN]:** AVIF + WebP birlikte yüklenirse kare başına 0,50 MB; karoların tamamı da yüklenirse
  +1,28 MB (sıkıştırma raporu: 40 karo = 1.275 KB [ÖLÇÜLDÜ]).

  | Kare | Senin upload'un (tek sefer, karosuz / karolu) | Arkadaşların toplam download'u | Senin sürekli trafiğin |
  |---|---|---|---|
  | 100 | 50 MB / 178 MB | 28–55 MB | 3a: 0,5 MB; 3b: 0 |
  | 1.000 | 0,5 GB / 1,8 GB | 0,28–0,55 GB | 3a: 5 MB; 3b: 0 |
  | 10.000 | 5 GB / 17,8 GB | 2,8–5,5 GB | 3a: 50 MB; 3b: 0 |

  Karosuz yüklemede yakınlaşma 1920 ile sınırlı kalır ya da karolar yine senin bilgisayarından istenir.
- **Eş zamanlı çalışma:** çok iyi; depo darboğaz olmaz.
- **Kurulum ve maliyet:** 3a orta (kova, yükleme betiği, CORS, imzalı adres); 3b yüksek (arka ucun yeniden yazımı).
  Ücretsiz sınır içinde 0 TL/ay; 10.000 kare karolu yüklenirse 10 GB aşılır (fazlası 0,015 USD/GB-ay [RESMÎ]).
- **Ücretsiz kullanım (2026-11-25):** R2 10 GB-ay depolama, ayda 1 milyon A / 10 milyon B sınıfı işlem, çıkış ücretsiz
  [RESMÎ: https://developers.cloudflare.com/r2/pricing/]; `r2.dev` adresi hız sınırlı, yalnız geliştirme için
  [RESMÎ: https://developers.cloudflare.com/r2/buckets/public-buckets/]; D1 günde 100.000 satır yazma, 5 GB
  [RESMÎ: https://developers.cloudflare.com/workers/platform/pricing/]. **R2'yi açmak için kart gerekip gerekmediği
  [DOĞRULANAMADI].** Backblaze B2 10 GB [RESMÎ: https://www.backblaze.com/cloud-storage/pricing]; Supabase 1 GB depolama,
  5 GB çıkış [RESMÎ: https://supabase.com/pricing] (yetersiz).
- **Güvenlik ve veri kaybı:** araştırma görüntüleri üçüncü tarafta durur; kova herkese açık bırakılmamalı. Ücretsiz
  kota aşılırsa hizmet durur. Etiketler 3b'de buluttadır; düzenli yerel yedek gerekir.
- **Entegrasyon:** Çözüm 1'in işleri + yükleme betiği + görüntü adresinin depoya çevrilmesi: +3–4 iş günü (3a);
  3b için 15–25 iş günü [TAHMİN].
- **Ana bilgisayar açık kalmalı mı:** 3a evet (trafiği KB düzeyinde); 3b hayır.
- **Çift etiketleme:** 3a'da Çözüm 1 ile aynı; 3b'de veritabanında tek atomik `UPDATE ... WHERE sahip IS NULL OR kira bitti`.
- **Etiketler merkezi olarak nerede:** 3a senin diskinde; 3b bulut veritabanında (kare başına satır + sürüm + geçmiş).

### Çözüm 4 — Ücretsiz bulut sunucuda (VPS) barındırma

- **Çalışma mantığı:** uygulama ve görüntüler bir bulut sunucuya taşınır; herkes oraya bağlanır.
- **Görüntüler nerede:** sunucunun diskinde (üçüncü taraf). Çözüm 3'teki kural çelişkisi burada da geçerli.
- **İnternet tüketimi:** senin upload'un tek seferlik; arkadaşlarınki Çözüm 1 ile aynı.
- **Veri tüketimi [TAHMİN]:** karo üretilebilsin diye özgünler yüklenirse (3,14 MB/kare [ÖLÇÜLDÜ]): 100 kare 0,31 GB;
  1.000 kare 3,1 GB; 10.000 kare 31 GB. Yalnız küçültülmüş kopya yüklenirse 31 MB / 0,31 GB / 3,1 GB.
  Arkadaşların toplam download'u 28–55 MB / 0,28–0,55 GB / 2,8–5,5 GB.
- **Eş zamanlı çalışma:** iyi.
- **Kurulum ve maliyet:** yüksek: Linux yönetimi, HTTPS, güvenlik duvarı, güncelleme. Sınırlar içinde 0 TL/ay.
- **Ücretsiz kullanım (2026-11-25):** Oracle Always Free: 2 AMD mikro VM + A1 (2 OCPU / 12 GB eşdeğeri), 200 GB disk,
  ayda 10 TB çıkış; 7 gün boşta kalan VM geri alınabilir
  [RESMÎ: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm]. Kart
  zorunluluğu, Türkiye'den kayıt ve kapasite [DOĞRULANAMADI]. Hugging Face Spaces'te Docker/Gradio artık ücretli plan
  ister [RESMÎ: https://huggingface.co/docs/hub/spaces-overview]; Render ücretsiz serviste kalıcı disk yok
  [RESMÎ: https://render.com/docs/free].
- **Güvenlik ve veri kaybı:** internete açık sunucunun bakımı sana kalır; ücretsiz VM geri alınabilir, yedek şart.
  Eğitim için GPU yoktur: eğitim yine senin bilgisayarında, etiketler oradan çekilerek yapılır.
- **Entegrasyon:** uygulama "tek yönetici = 127.0.0.1" varsayımıyla yazılmış; sunucuda yönetici kimliği yeniden
  tasarlanmalı. Çözüm 1'in işleri + 5–8 iş günü [TAHMİN].
- **Ana bilgisayar açık kalmalı mı:** hayır.
- **Çift etiketleme / etiket saklama:** Çözüm 1 ile aynı kod, sunucuda; etiketler sunucu diskinde.

### Çözüm 5 — Çevrimdışı parti: görüntü paketi bir kez verilir, yalnız etiketler geri gelir

- **Çalışma mantığı:** veri seti N parçaya bölünür; her arkadaş yalnız kendi parçasının zip'ini alır (USB ya da tek
  indirme), kendi bilgisayarında etiketler, geriye yalnız `.txt` dosyalarının zip'ini yollar. Prototip 2 bunu yapar.
- **Görüntüler nerede:** her arkadaşın diskinde kendi partisi (küçültülmüş WebP). Kopya geri alınamaz.
- **İnternet tüketimi:** USB ile verilirse sıfıra yakın. İnternetten verilirse parti bir kez iner.
- **Veri tüketimi:**

  | Kare | USB ile (upload / download) | İnternetten parti (upload = toplam download) [ÖLÇÜLEN 0,31 MB/kare'den] | Geri dönen etiketler [ÖLÇÜLEN 0,24 KB/kare'den] |
  |---|---|---|---|
  | 100 | 0 / 0 | 31 MB | 24 KB |
  | 1.000 | 0 / 0 | 0,31 GB | 0,24 MB |
  | 10.000 | 0 / 0 | 3,1 GB | 2,4 MB |

  İnternetten vermek için zip'in bir yerden indirilebilmesi gerekir: kendi tünelinden sunmak kurala uyar; bir dosya
  paylaşım hizmetine koymak "harici hizmete yükleme" olur.
- **Eş zamanlı çalışma:** herkes bağımsız; bağlantı gerekmez. Canlı ilerleme görünmez.
- **Kurulum ve maliyet:** arkadaşın bir etiketleme aracı kurması gerekir (bu uygulama: Python + bağımlılıklar). 0 TL/ay.
- **Ücretsiz kullanım:** hizmet gerekmez. Etiket alışverişi için GitHub kullanılırsa 100 MiB üstü dosya engellenir
  [RESMÎ: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github].
- **Güvenlik ve veri kaybı:** görüntüler arkadaş disklerine kalıcı kopyalanır. Arkadaşın diski bozulursa yalnız henüz
  göndermediği etiketler kaybolur. Model önerisi, kör ikinci etiket ve inceleme akışı çalışmaz.
- **Entegrasyon:** ana uygulamaya dokunmadan betikle yapılabilir; arayüze "parti üret / etiket zip'i içe al" düğmesi
  eklenecekse 2–3 iş günü [TAHMİN].
- **Ana bilgisayar açık kalmalı mı:** hayır.
- **Çift etiketleme:** her kare tek partidedir; parti defteri (`partiler.json`) kimin neyi aldığını tutar.
- **Etiketler merkezi olarak nerede:** geri gelen zip'ler senin diskinde birleştirilir; partiye ait olmayan kare
  reddedilir, hedefte farklı içerik varsa üzerine yazılmaz, ayrı klasöre konur.

### Çözüm 6 — Hazır araç (CVAT, Label Studio, Roboflow)

- **Çalışma mantığı:** kendi uygulaman yerine olgun bir platform kullanılır. (Tercihin: bunlar referans alınabilir,
  kopyalanmaz; bu çözüm kendi aracını devre dışı bırakır.)
- **Görüntüler nerede:** bulut sürümlerinde sağlayıcıda (kural çelişkisi); kendi bilgisayarında kurarsan sende.
- **İnternet tüketimi:** bulutta senin upload'un tek seferlik; kendi sunucunda Çözüm 1 gibi her bayt senden çıkar.
- **Veri tüketimi:** buluta özgün yüklenirse 0,31 / 3,1 / 31 GB, önce küçültülürse 31 MB / 0,31 / 3,1 GB [TAHMİN,
  ölçülen dosya boyutlarından]. Arkadaşların indirdiği boyut sağlayıcıya bağlı [DOĞRULANAMADI]; üst sınır özgün boyuttur.
- **Eş zamanlı çalışma:** üçünde de var.
- **Kurulum ve maliyet:** Roboflow çok düşük; Label Studio orta; CVAT yüksek (Docker, WSL2). Sınırlar içinde 0 TL/ay.
- **Ücretsiz kullanım (2026-11-25):** CVAT Online ücretsiz: 1 proje, 3 görev, 1 GB, 2 üye
  [RESMÎ: https://www.cvat.ai/pricing/cvat-online] (1 GB ≈ 320 özgün kare; yetersiz). Label Studio Community'de rol,
  atama ve örtüşme ayarı yok, etiketleme sırasında görev kilidi var [RESMÎ: https://labelstud.io/guide/label_studio_compare].
  Roboflow ücretsiz: ayda 10 kredi, 20 proje; etiketçi/gözden geçiren rolleri ücretli eklentide
  [RESMÎ: https://roboflow.com/pricing]. Roboflow'da görüntü sayısı sınırı ve yeniden boyutlandırma [DOĞRULANAMADI].
- **Güvenlik ve veri kaybı:** bulutta veri üçüncü tarafta, plan koşulları değişebilir.
- **Entegrasyon:** içe/dışa aktarma betikleri 1–2 iş günü [TAHMİN]; aktif öğrenme, model önerisi ve açıklama
  özelliklerin bu araçlarda yoktur.
- **Ana bilgisayar açık kalmalı mı:** bulutta hayır; kendi sunucunda evet.
- **Çift etiketleme:** CVAT iş ataması; Label Studio görev kilidi; Roboflow iş ataması (ücretsiz plandaki ayrıntı [DOĞRULANAMADI]).
- **Etiketler merkezi olarak nerede:** platformun veritabanında; YOLO olarak dışa aktarılır.

### Çözüm 7 — Karma: görüntüler elden, etiketler canlı

- **Çalışma mantığı:** Çözüm 5'teki gibi her arkadaş görüntü paketini bir kez (USB) alır; ama etiketlemeyi senin
  tünelindeki ortak arayüzde yapar. Tarayıcı görüntüyü ağdan değil, arkadaşın seçtiği yerel klasörden okur
  (File System Access API; uygulama bu API'yi "klasör seç" özelliğinde zaten kullanıyor: `frontend/index.html:1333-1359`).
  Sunucuyla yalnız sahiplenme ve etiket alışverişi yapılır. Klasörde bulunmayan kare için ağdan indirme yedeği kalır.
- **Görüntüler nerede:** arkadaşların diskinde (kendi paketleri) ve sende.
- **İnternet tüketimi:** yalnız etiket ve sahiplenme istekleri.
- **Veri tüketimi [TAHMİN]:** kare başına en çok 5 KB, iki yönde: 100 kare 0,5 MB; 1.000 kare 5 MB; 10.000 kare 50 MB.
  Arayüz dosyaları açılış başına 0,7–0,8 MB [ÖLÇÜLDÜ].
- **Eş zamanlı çalışma:** var; canlı ilerleme, model önerisi, inceleme ve kör ikinci etiket çalışmaya devam eder.
- **Kurulum ve maliyet:** arkadaş yalnız Chrome ya da Edge kullanır (Firefox ve Brave bu API'yi desteklemez); kurulum
  yok. 0 TL/ay. Paketin elden verilmesi gerekir.
- **Ücretsiz kullanım:** Çözüm 1'deki tünel sınırları geçerli; trafik çok az olduğu için sorun olmaz.
- **Güvenlik ve veri kaybı:** görüntüler arkadaş disklerine kalıcı kopyalanır; etiketler anında merkezdedir.
- **Entegrasyon:** Çözüm 1'in sahiplenme/sürüm kısmı + görüntü kaynağının yerel klasöre çevrilmesi ve dosya özetiyle
  eşleştirme: 5–7 iş günü [TAHMİN]. Prototipi yapılmadı.
- **Ana bilgisayar açık kalmalı mı:** evet.
- **Çift etiketleme / etiket saklama:** Çözüm 1 ile aynı.

Not: "karo piramidi" tek başına bir barındırma çözümü değildir; Çözüm 1, 3 ve 4'ün üstüne eklenen bir katmandır
(Çözüm 1'e dahil edildi). Ardışık kareleri video olarak kodlama ve adlandırılmış tünelin önüne CDN önbelleği koyma
seçenekleri web araştırması raporunun 9. bölümündedir; ikisi de ölçülmedi.

## 4. Karşılaştırma tabloları

### 4.1 Çözümler × ölçütler

| Ölçüt | 1 Tünel + iyileştirme | 2 Özel ağ | 3 Bulut depo | 4 VPS | 5 Çevrimdışı parti | 6 Hazır araç (bulut) | 7 Görüntü elden, etiket canlı |
|---|---|---|---|---|---|---|---|
| Görüntüler nerede | Sende | Sende | Bulutta | Bulutta | Arkadaş disklerinde | Sağlayıcıda | Arkadaş disklerinde |
| "Harici hizmete yükleme yok" kuralına uyar | Evet | Evet | **Hayır** | **Hayır** | Evet (USB / kendi tünelin) | **Hayır** | Evet |
| Tekrar bakış sana maliyet getirir mi | Aynı tarayıcıda hayır | Aynı | Hayır | Hayır | Hayır | Hayır | Hayır |
| Ana bilgisayar açık kalmalı | Evet | Evet | 3a evet, 3b hayır | Hayır | Hayır | Hayır | Evet |
| Eş zamanlı, canlı ilerleme | Var | Var | Var | Var | Yok | Var | Var |
| Arkadaşta kurulum | Yok (link) | İstemci + hesap | Yok | Yok | Uygulama kurulumu | Hesap | Yok (Chrome/Edge) |
| Senin kurulum zorluğun | Düşük | Orta | Orta / yüksek | Yüksek | Düşük | Düşük–yüksek | Orta |
| Aylık maliyet | 0 | 0 | 0 (10 GB altı) | 0 | 0 | 0 (sınırlı) | 0 |
| Hesap / kart | Yok | Hesap | Hesap; kart [DOĞRULANAMADI] | Hesap; kart [DOĞRULANAMADI] | Yok | Hesap | Yok |
| Çift etiketleme önlemi | Kira süreli sahiplenme | Aynı | Aynı / atomik SQL | Aynı | Statik parti | Platformun ataması | Kira süreli sahiplenme |
| Etiketler nerede | Senin diskin | Senin diskin | Senin diskin / bulut DB | Sunucu | Senin diskin (birleştirme) | Sağlayıcı | Senin diskin |
| Veri kaybı riski | Tek kopya (yedek şart) | Aynı | Bulut + yerel yedek | VM geri alınabilir | Gönderilmemiş etiketler | Sağlayıcıya bağımlılık | Tek kopya (yedek şart) |
| Küçük nesne doğruluğu | Karo ile tam çözünürlük | Aynı | Karo yüklenirse tam | Tam | 1920 ile sınırlı | Platforma bağlı | Pakete bağlı (özgün verilebilir) |
| Mevcut özellikler (öneri, inceleme, kör ikinci etiket) | Korunur | Korunur | 3a korunur | Korunur | Çalışmaz | Yok | Korunur |
| Entegrasyon [TAHMİN] | 7–10 gün | +0,5–1 gün | +3–4 / 15–25 gün | +5–8 gün | 0–3 gün | 1–2 gün | 5–7 gün |

### 4.2 Veri tüketimi (3 uzak etiketçi; tipik–kötümser; [TAHMİN], ölçülen birimlerden)

| Çözüm | Yön | 100 kare | 1.000 kare | 10.000 kare |
|---|---|---|---|---|
| Bugünkü durum [ÖLÇÜLEN 3,4 MB/kare × 1,05] | upload = download | 0,36 GB | 3,6 GB | 36 GB |
| 1 Tünel + iyileştirme | senin upload'un | 28–55 MB | 0,28–0,55 GB | 2,8–5,5 GB |
| | arkadaşların toplam download'u | 28–55 MB | 0,28–0,55 GB | 2,8–5,5 GB |
| 2 Özel ağ | upload = download | 29–58 MB | 0,29–0,58 GB | 2,9–5,8 GB |
| 3 Bulut depo | senin upload'un (tek sefer; karosuz / karolu) | 50 / 178 MB | 0,5 / 1,8 GB | 5 / 17,8 GB |
| | arkadaşların toplam download'u | 28–55 MB | 0,28–0,55 GB | 2,8–5,5 GB |
| 4 VPS | senin upload'un (tek sefer; küçültülmüş / özgün) | 31 MB / 0,31 GB | 0,31 / 3,1 GB | 3,1 / 31 GB |
| | arkadaşların toplam download'u | 28–55 MB | 0,28–0,55 GB | 2,8–5,5 GB |
| 5 Çevrimdışı parti, USB | upload / download | ≈ 0 | ≈ 0,3 MB | ≈ 3 MB |
| 5 Çevrimdışı parti, internetten | upload = download | 31 MB | 0,31 GB | 3,1 GB |
| 6 Hazır araç (bulut) | senin upload'un (küçültülmüş / özgün) | 31 MB / 0,31 GB | 0,31 / 3,1 GB | 3,1 / 31 GB |
| | arkadaşların download'u | [DOĞRULANAMADI] | [DOĞRULANAMADI] | [DOĞRULANAMADI] |
| 7 Görüntü elden, etiket canlı | upload ≈ download | 0,5 MB | 5 MB | 50 MB |

Her satırda senin download'un (gelen etiketler) kare başına en çok 5 KB'dir: 0,5 / 5 / 50 MB [TAHMİN].
Sahiplenme olmazsa (herkes her kareyi görürse) Çözüm 1, 2 ve arkadaş download'ları etiketçi sayısıyla çarpılır.

## 5. Sıkıştırmanın küçük nesne etiketlemesine etkisi

Kaynak: [sıkıştırma ölçümleri](../gece_2026-11-25/ajan_raporlari/online_02_sikistirma_olcumleri.md); ham veriler
`..\gece_2026-11-25\sikistirma_testi\csv\`. Aşağıdakilerin hepsi o raporda [ÖLÇÜLDÜ] (1.141 kare, 3840×2160; 40 karelik
örneklem, 186 kutu).

**Nesne boyutları (özgün piksel):** insan kutusu uzun kenar medyanı 91 px, %10'luk 67 px, en küçük 30 px; taşıt medyanı
453 px. 16 px altı nesne yok; 32–64 px arası kutular tüm setin %5'i.

| Gönderilen görüntü | Ortalama boyut | Özgüne oran | İnsan medyanı / en küçük kutu | Nesne SSIM | Vekil recall (YOLO, imgsz 640) | En küçük %25 insanda recall |
|---|---|---|---|---|---|---|
| Özgün 3840 JPEG | 3.223 KB | %100 | 91 px / 30 px | - | 0,946 | 0,89 |
| 1920 WebP q60 | 313 KB | %9,7 | 46 px / 15 px | 0,90 | 0,946 | 0,86 |
| 1920 AVIF q45 | 173 KB | %5,4 | 46 px / 15 px | 0,86 | 0,946 | 0,89 |
| 1920 AVIF q30 | 76 KB | %2,4 | 46 px / 15 px | 0,78 | 0,919 | 0,74 |
| 1280 WebP q60 | 143 KB | %4,4 | 30 px / 10 px | 0,80 | 0,887 | 0,63 |
| 960 WebP q60 | 78 KB | %2,4 | 23 px / 8 px | 0,72 | 0,855 | 0,57 |
| 640 WebP q60 (bugünkü önizleme boyutu) | 32 KB | %1,0 | 15 px / 5 px | 0,63 | 0,839 | 0,57 |
| 512 px karo, tam çözünürlük, WebP q80 | 41 KB/karo | - | 91 px / 30 px | 0,98 düzeyi | - | - |

Okuma:

- **Tek aşamada güvenli alt sınır uzun kenar 1920'dir.** 1920'de vekil recall değişmiyor; 1280'de 6 puan, en küçük
  insanlarda 26 puan düşüyor. 1280 ve altı yalnız gezinme önizlemesi olabilir.
- Bugünkü 640 px önizleme tek başına etiketleme için güvenli değildir (en küçük nesne 5 px). Yani B02'yi "özgün dosyayı
  hiç indirme" diye kapatmak kotayı kurtarır ama doğruluğu bozar; doğru çözüm 1920 + karodur.
- AVIF'te q45'in altına inilmemeli (q30'da recall düşüyor).
- Küçültülmüş görüntüde çizilen kutu özgüne hatasız ölçeklenir (YOLO koordinatları 0–1 arasıdır); hata yalnız çizim
  hassasiyetinden gelir: 1920'de bir piksel özgünde 2 pikseldir, 91 px'lik kutuda kenar başına yaklaşık %2 [TAHMİN, hesap].
  Daha ince kenar için karo (tam çözünürlük) kullanılır.
- Eğitim her zaman sendeki özgün karelerle yapılır; küçültme yalnız etiketçinin gördüğü görüntüyü etkiler.

**Sınırlar:** recall bir YOLO modeliyle ölçülen vekildir, insan etiketçinin doğruluğu ölçülmedi; model örneklem
karelerinin çoğunu eğitimde görmüş; tek veri seti ve tek kamera. Daha küçük nesneli bir veri setinde sınır yükselir
(kural: nesne gönderilen görüntüde 16 px'in altına düşmemeli, tercihen 32 px üstü).

**Gözle doğrulama sana kaldı.** En küçük 8 nesnenin 8 ayarda yan yana görüntüleri:
`..\gece_2026-11-25\sikistirma_testi\karsilastirma\` (16 dosya). Örnek:
[nesne01, 39×21 px insan](../gece_2026-11-25/sikistirma_testi/karsilastirma/nesne01_test1_005040_k6_nn.png) ·
[nesne02](../gece_2026-11-25/sikistirma_testi/karsilastirma/nesne02_test1_007380_k0_nn.png) ·
[nesne03](../gece_2026-11-25/sikistirma_testi/karsilastirma/nesne03_Ornek-Veri-1-RGB_005207_k5_nn.png).
`*_nn.png` gerçek pikselleri, `*_bikubik.png` tarayıcının yumuşatarak büyütmesine yakın hâli gösterir. Ajanlar yalnız
ilk föye baktı: 1920'de nesne şekil olarak seçiliyor, 1280'de kenarları belirsiz.

## 6. Prototip sonuçları

Hepsi `..\gece_2026-11-25\prototipler\` altında; ana projeden bağımsız; yalnız 127.0.0.1'de çalıştı.

### 6.1 Prototip 1 — önerilen çözümün çekirdeği (`prototip1_claim_karo\`)

İçerik: `sunucu.py` (Flask), `arayuz.html` (tuval), `sw.js` (Service Worker), `sinama.py` (otomatik sınama).
Uçlar: `/g/<özet>.avif|webp` (uzun kenar 1920, ilk istekte üretilir, diskte saklanır, `Cache-Control: immutable`),
`/karo/<özet>/<sütun>_<satır>.webp` (512 px, özgün çözünürlük, q80), `/api/claim`, `/api/kalp`, `/api/birak`,
`/api/etiket/<ad>` (PUT sürümle).

Çalıştırma: `..\..\.venv-test\Scripts\python.exe sinama.py` (sunucuyu kendisi açıp kapatır, yaklaşık 3 dakika);
elle denemek için klasördeki `README.md`.

**Davranış sınamaları [ÖLÇÜLDÜ]: 14/14 geçti** (`sonuc\sinama_sonuc.json`).

| Sınama | Sonuç |
|---|---|
| İki etiketçi sahiplenince ayrı kareler alır | Geçti |
| Başkasının tuttuğu kareyi sahiplenme | 409 |
| Başkasının karesine kayıt | 403 |
| Güncel sürümle kayıt | 200, sürüm 1 oldu |
| Eski sürümle kayıt | 409; güncel içerik geri döndü, dosya değişmedi |
| Geçersiz kutu (0–1 dışı) | 400 |
| Yarış: aynı kareye iki kişiden 30 eşzamanlı sahiplenme | Tek kazanan; diğerinin bütün istekleri 409 |
| Yarış: aynı kareye aynı sürümle 12 eşzamanlı kayıt | 1 × 200 + 11 × 409; HTTP 500 yok; geçici dosya kalmadı |
| Kira sürerken başkası alamaz; süre dolunca alır; eski sahip kaydedemez | 409 → 200 → 403 |
| Tarayıcıda iki etiketçi aynı anda 20'şer kare | 20 + 20 kare, ortak kare 0 |

**Bayt ölçümü [ÖLÇÜLDÜ]** (Edge headless, 1366×768, iki tarayıcı bağlamı aynı anda; bayt = sunucunun o etiketçiye
gönderdiği yanıt başlıkları + gövde; her karede bir kutu çizilip kaydedildi):

| Oturum (20 kare) | Kare başına toplam | Görüntü | Karo | Etiket + sahiplenme | Kare başına istek |
|---|---|---|---|---|---|
| Mevcut uygulama, etiketçi (Bölüm 2.2) | **3,48 MB** | 3,42 MB özgün + 0,06 MB önizleme | - | 0,9 KB | 4,5–5,5 |
| Prototip, AVIF, karosuz | **0,208 MB** | 0,208 MB | 0 | 0,6 KB | 4,2 |
| Prototip, WebP, karosuz | **0,273 MB** | 0,272 MB | 0 | 0,6 KB | 4,2 |
| Prototip, AVIF + yakınlaşma (ortalama 5,25 karo; en az 3, en çok 9) | **0,426 MB** | 0,208 MB | 0,217 MB | 0,6 KB | 9,5 |

| Önbellek sınaması | Görüntü isteği | Görüntü baytı |
|---|---|---|
| Aynı etiketçi kendi 5 karesine geri döndü | 0 | **0** |
| Karolu 3 kareye geri dönüp yeniden yakınlaştı | 0 görüntü, 0 karo | **0** |
| Sayfa yenilendi, sonra önceki kareye dönüldü | 0 | **0** (yalnız 9,5 KB sayfa + 1,7 KB API) |
| Service Worker sayfayı denetliyor / Cache API'deki kayıt | evet / 22 görüntü | - |

Notlar:

- 20 karelik oturumda 22 görüntü indi (sıradaki kare önceden iner); görüntü başına ortalama AVIF 0,189 MB, WebP
  0,247 MB. Uzun oturumda kare başına değer buna yaklaşır.
- Karo ortalaması 41,4 KB. Yakınlaşma ölçeği (özgün piksel başına 1,3 ekran pikseli) ortalama yaklaşık 5 karo versin
  diye seçildi; gerçek etiketçinin kaç kez yakınlaşacağı bilinmiyor.
- Etiketçinin sunucuya gönderdiği etiket gövdesi kare başına yaklaşık 0,1 KB.
- **Kazanç:** bugüne göre 16,7 kat (AVIF), 12,7 kat (WebP), 8,2 kat (AVIF + 5 karo) daha az bayt.

Sınırlar: tünel üzerinden denenmedi (TLS ve Cloudflare ek yükü ölçülmedi); iki ölçüm aynı yöntemle değil (mevcut
uygulamada tarayıcı tarafı, prototipte sunucu tarafı; ikisi de başlık + gövde); arayüz yalnız kutu çizmeye yeter
(düzenleme, geri al, model önerisi, inceleme yok); tek süreçli geliştirme sunucusu; ilk istekte görüntü üretimi kare
başına yaklaşık 0,6 saniye sürer (önceden üretmek gerekir: 1.141 kare ≈ 11 dakika [TAHMİN, sıkıştırma raporundan]);
insan gözüyle kullanılabilirlik denenmedi.

### 6.2 Prototip 2 — çevrimdışı parti (`prototip2_cevrimdisi_parti\`)

`parti.py bol` veri setini ardışık parçalara böler ve her parçayı zip'ler; `parti.py birlestir` geri gelen etiket
zip'lerini işler. Deneme: `dene.py` (120 kare, 2 parti). Sonuç `sonuc\deneme_sonuc.json`.

| Ölçüm [ÖLÇÜLDÜ] | Değer |
|---|---|
| parti_01 (60 kare) | 19,8 MB zip (özgünleri 201,1 MB; %9,8) |
| parti_02 (60 kare) | 17,6 MB zip (özgünleri 186,1 MB; %9,5) |
| Kare başına | 0,31 MB (1920 WebP q60) |
| Bölme süresi | 57 saniye (120 kare) |
| Geri dönen etiket zip'i | 14,5 KB ve 14,3 KB (60'ar kare; kare başına 0,24 KB) |
| Birleştirme | 120 etiket yazıldı; hepsi özgün etiketlerle bayt bayt aynı |
| Bilerek sorunlu üçüncü zip | 1 aynı içerik atlandı; 1 farklı içerik çakışma olarak ayrıldı (üzerine yazılmadı); 1 başka partinin karesi reddedildi; 1 geçersiz kutu reddedildi |

Sınırlar: arkadaşın etiketlemek için bir araca ihtiyacı var; yakınlaşma 1920 ile sınırlı; canlı ilerleme, model önerisi
ve inceleme yok; zip'in arkadaşa ulaştırılması betiğin dışında.

## 7. Önerilen çözüm ve yol haritası

**Öneri: Çözüm 1** (kendi bilgisayarın + tünel + 1920 AVIF/WebP + karo + kalıcı önbellek + kira süreli sahiplenme +
sürümlü kayıt). Gerekçe:

1. Görüntüler dış hizmete yüklenmez; hesap ve kart gerekmez. Çözüm 3, 4 ve 6 (bulut) bu kuralınla çelişir.
2. Kota hedefini karşılar: ölçülen 3,48 MB/kare → 0,21–0,43 MB/kare; aynı kareye dönüş 0 bayt.
3. Küçük nesne doğruluğu korunur: 1920'de vekil recall değişmiyor, yakınlaşınca tam çözünürlük gelir.
4. En az iş: etiketçi modu, davet linki, ayırma, inceleme ve kör ikinci etiket zaten var; arkadaşa kurulum gerekmez.
5. Çalıştığı prototipte ölçüldü; tahmine dayanmıyor.

Zayıf yanları: bilgisayarın açık kalmalı; her görüntü baytı bir kez senin upload'undan çıkar; hız senin upload
hızınla sınırlıdır.

| Aşama | İş | Kaba süre [TAHMİN] |
|---|---|---|
| 0. Ön koşul düzeltmeler | B02 (özgün dosyanın her karede inmesi); büyük/küçük harfle sahiplik atlatma; sahipsiz etiketin ezilmesi; eşzamanlı kayıtta HTTP 500; B01 (kayıt yoldayken çizilen kutu); CSRF alt dize denetimi; günlük etiket yedeği | 2–3 gün |
| 1. Görüntü yolu | 1920 AVIF/WebP ucu, içerik özetli adres, `immutable`, Service Worker; karo ucu ve yakınlaşmada karo isteği; etiketçi yalnız sahiplendiği karenin görüntüsünü isteyebilsin; "klasör seç" ve "Hepsini indir"in özgün dosya indirmesi ayara bağlansın; görüntülerin önceden üretilmesi | 2–3 gün |
| 2. Sahiplenme ve kayıt | Kalp atışı, ayırmaların diske yazılması, sürüm numaralı kayıt (409), kayıt geçmişi | 2 gün |
| 3. Ölçümlü deneme | Bir arkadaş, 100 kare, gerçek tünel: kare başına bayt yeniden ölçülür; arkadaş kontak föylerine ve 1920 görüntüye bakıp "nesneleri seçebiliyorum" der ya da demez | 1 gün |
| 4. İsteğe bağlı | Çözüm 7 (görüntü paketi elden) ya da iznin olursa Çözüm 3a (R2) | 5–7 / 3–4 gün |

Aşama 0 tek başına bile yapılırsa (yalnız B02) kare başına 3,4 MB → 0,06 MB olur, ama 640 px ile küçük nesneler
güvenli değildir; bu yüzden Aşama 1 ile birlikte düşünülmeli.

**İkinci tercih: Çözüm 7 (görüntüler elden, etiketler canlı); arayüz işi yapılana kadar Çözüm 5 (çevrimdışı parti).**
Şu koşullardan biri varsa ona geç:

- 1.000 kare başına 0,3–0,55 GB upload bile kotan için fazlaysa ya da veri seti on binlerce kareye çıkacaksa;
- arkadaşlarınla yüz yüze görüşüp USB verebiliyorsan;
- bilgisayarını etiketleme boyunca açık tutamıyorsan (bu durumda Çözüm 5: bağlantı hiç gerekmez).

**Üçüncü yol: Çözüm 3a (R2).** Yalnız görüntülerin buluta çıkmasına açıkça izin verirsen ve aynı kareye çok kişi çok
kez bakacaksa (gözden geçirme turları) ya da upload hızın etiketçileri bekletiyorsa anlamlıdır.

**Önerilmeyenler:** ngrok ücretsiz (ayda 1 GB çıkış [RESMÎ: https://ngrok.com/docs/pricing-limits/free-plan-limits/]),
CVAT Online ücretsiz (1 GB, 2 üye), Hugging Face Spaces, tek başına Supabase/Firebase depolama, bütün veri setini
herkese eşitleme, yalnız kota için özel ağa geçme (kota kazandırmaz).

## 8. Riskler, doğrulanamayanlar, senin kararların

### 8.1 Riskler

- Ölçümler yerelde yapıldı; gerçek tünelde TLS ve Cloudflare ek yükü eklenir (genelde yüzde birkaç [TAHMİN]). Aşama 3'te
  yeniden ölçülmeli.
- Quick Tunnel "test ve geliştirme içindir", çalışma süresi garantisi yok, adres her açılışta değişir [RESMÎ].
- Tarayıcı önbelleği site verisi silinince ya da başka cihazda sıfırlanır; o zaman görüntüler yeniden iner.
- Kira süresi kısa tutulursa yavaş bağlantıdaki etiketçinin karesi düşebilir; kalp atışı bunu azaltır, tamamen
  önlemez. Düşen karede kayıt 403 alır ve çizilen kutular sunucuya yazılmaz (arayüz bunu açıkça söylemeli).
- İlk istekte AVIF/WebP üretimi işlemci kullanır (kare başına yaklaşık 0,6 sn); eğitim sürerken yavaşlar. Önceden üretim
  ve disk alanı gerekir (kare başına yaklaşık 0,5 MB + istenen karolar).
- Tek kopya senin diskinde: düzenli yedek olmadan disk arızası bütün etiketleri götürür.
- İnsan etiketçinin 1920 görüntüde ne kadar doğru çizdiği ölçülmedi; elimizdeki recall bir model vekilidir.
- Uygulama geliştirme sunucusuyla çalışıyor; internete açık uzun süreli kullanım için üretim sunucusu önerilir.

### 8.2 Doğrulanamayanlar

- Türkiye'deki ev/mobil tarifende upload'un kotadan düşüp düşmediği (kendi tarifenden bakmalısın).
- Cloudflare tünelinde veri/bant sınırı olup olmadığı; "orantısız resim sunma" kısıtının tünel trafiğine uygulanıp
  uygulanmadığı.
- Cloudflare R2'yi ve Oracle Cloud'u açmak için kart gerekip gerekmediği; Oracle'da Türkiye'den kayıt ve kapasite.
- Roboflow ücretsiz planında görüntü sayısı sınırı ve yeniden boyutlandırma; CVAT ve Label Studio'nun görüntüyü hangi
  boyutta sunduğu.
- Özgün dosyanın 1 saatlik önbellek ömrü dolduktan sonra 304 mü döndüğü (koddan çıkarım; ölçülmedi).
- Çözüm 7'nin (yerel klasörden okuma) gerçek kullanımda ne kadar sorunsuz olduğu (prototipi yapılmadı).
- Diğer bütün "[DOĞRULANAMADI]" maddeleri: web araştırması raporu Bölüm 13.

### 8.3 Senin vermen gereken kararlar

1. Görüntülerin bir buluta (R2 vb.) konmasına izin var mı? Yoksa Çözüm 3, 4 ve 6 kapalıdır (bu rapor "yok" varsaydı).
2. Tarifende upload kotadan düşüyor mu, aylık kotan kaç GB? (Çözüm 1 mi, Çözüm 7 mi sorusunu bu belirler.)
3. Arkadaşlara USB ile paket verebilir misin?
4. 1920 görüntü senin gözünle yeterli mi? (Kontak föylerine bak: Bölüm 5.)
5. Etiketçilerin "klasör seç" / "Hepsini indir" ile özgün dosyaları indirmesi açık kalsın mı? (Kota ve "tüm görüntüleri
   herkese gönderme" tercihinle çelişiyor.)
6. Yeni etiketçilerin varsayılan yetkisi "inceleme" mi kalsın (kayıt senin onayına düşer)?
7. Sabit adres için alan adı (yıllık ücretli) alınacak mı, yoksa her açılışta değişen adres yeterli mi?
8. Üretim sunucusu için bir paket (ör. waitress) kurulmasına izin var mı?

### 8.4 Bu gece yapılmayanlar

- Ana uygulamaya hiçbir şey eklenmedi, hiçbir hata düzeltilmedi (istek gereği).
- Gerçek tünel açılmadı; internet üzerinden ölçüm yapılmadı.
- Çözüm 2, 3, 4, 6 ve 7 denenmedi (hesap, kurulum ya da yükleme gerektirir); sayıları hesap ve resmî sınırlardır.
- Kullanıcı gözüyle arayüz denemesi yapılmadı; prototip yalnız otomatik sınandı.

### 8.5 Hafızaya işlenecekler (yönetici ajan için)

- Sorun: etiketçi modunda kare başına 3,43–3,48 MB aktarılıyor; kök neden `frontend/index.html:1652` eşiği (B02) [ÖLÇÜLDÜ, 2026-11-25].
- Deney: Prototip 1 (1920 AVIF/WebP + karo + sahiplenme + sürüm) 14/14 sınama, 0,21–0,43 MB/kare [ÖLÇÜLDÜ].
- Deney: Prototip 2 (çevrimdışı parti) 0,31 MB/kare zip, birleştirme çakışma denetimi çalışıyor [ÖLÇÜLDÜ].
- Açık iş: Bölüm 7'deki Aşama 0–3; karar bekleyenler Bölüm 8.3.

