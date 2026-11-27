# Online ortak etiketleme mimarileri: web araştırması

- Hazırlayan: ağ-araştırmacı alt ajanı
- Tarih: 2026-11-25 (tüm limitler bu tarihte resmî sayfalardan okundu)
- Kapsam: Yalnızca web araştırması. Hiçbir hesap açılmadı, hiçbir şey kurulmadı, hiçbir veri yüklenmedi.

## 0. Kısa sonuç

1. **En iyi seçenek: hibrit "görüntüler nesne depoda, etiket/claim küçük API'de" (Çözüm 3).** Görüntüler bir kez küçültülüp Cloudflare R2'ye yüklenir (10 GB ücretsiz, çıkış trafiği ücretsiz). Ana bilgisayarın upload'u N'den, tekrar bakışlardan ve gözden geçirme turlarından bağımsız olur. İlk adımda mevcut Flask + tünel yalnızca etiket ve claim için kalabilir (trafiği KB düzeyinde); istenirse sonra Workers + D1'e taşınıp ana bilgisayar tamamen kapatılabilir.
2. **İkinci seçenek: mevcut yapının iyileştirilmesi (Çözüm 1).** Tünel + istek anında küçültülmüş WebP + kalıcı tarayıcı önbelleği + sunucu tarafı claim/kilit. Yeni hesap gerekmez, en az iş budur. Zayıf yanı: her bayt ev/mobil upload'undan çıkar ve ana bilgisayar açık kalmalıdır.
3. **Sıfır kota yedeği: çevrimdışı parti (Çözüm 5)**, yüz yüze USB ile verilebiliyorsa.
4. Kademeli çözünürlük (Çözüm 7) tek başına bir barındırma çözümü değildir; 1, 3 veya 4'ün üstüne eklenen bir doğruluk katmanıdır. Küçük nesne etiketlemede gereklidir (bkz. Bölüm 10).

Elenenler: ngrok ücretsiz (ayda 1 GB çıkış, 20.000 istek), CVAT Online ücretsiz (1 GB, 3 görev, 2 üye), Hugging Face Spaces (Docker/Gradio Space artık ücretli plan istiyor), Supabase Storage tek başına (1 GB depolama, 5 GB çıkış), Firebase Storage (Blaze planı zorunlu).

## 1. Varsayımlar ve hesap yöntemi

| Varsayım | Değer |
|---|---|
| Orijinal kare | 3,7 MB JPEG, yaklaşık 3840 px genişlik |
| Küçültülmüş WebP senaryoları | 150 KB, 300 KB, 600 KB |
| Etiket dosyası | Kare başına yaklaşık 0,5 KB; HTTP başlıkları ve otomatik kayıt tekrarlarıyla kare başına 5 KB kabul edildi |
| Uzak etiketçi sayısı | N = 3 (ana bilgisayar sahibi kendi makinesinde etiketlerse ağ tüketmez) |
| Temel durum | Her kare tam bir etiketçi tarafından bir kez indirilir (claim sistemi + kalıcı önbellek) |
| Kötü durum | Herkes her kareyi indirir (claim yok ya da önbellek yok): indirme 3 katına çıkar |
| Birim | 1 GB = 1000 MB |

Aşağıdaki boyut-çözünürlük eşlemesi benim tahminimdir, ölçülmedi: 150 KB yaklaşık 1280-1600 px genişlikte q≈75 WebP; 300 KB yaklaşık 1920 px; 600 KB yaklaşık 2560 px ya da düşük kaliteli tam 4K. Gerçek değerler sahne içeriğine göre değişir; kendi verinizden 20 karelik bir örnekle ölçülmelidir.

Temel büyüklükler (tek kopya):

| Kare sayısı | Orijinal 3,7 MB | WebP 150 KB | WebP 300 KB | WebP 600 KB | Etiketler (5 KB/kare) |
|---|---|---|---|---|---|
| 100 | 0,37 GB | 15 MB | 30 MB | 60 MB | 0,5 MB |
| 1.000 | 3,7 GB | 150 MB | 300 MB | 600 MB | 5 MB |
| 10.000 | 37 GB | 1,5 GB | 3,0 GB | 6,0 GB | 50 MB |

## 2. Çözüm 1: ana bilgisayar sunucu + tünel + istek anında küçültme + tarayıcı önbelleği

**Çalışma mantığı.** Flask ana bilgisayarda kalır. Görüntü uç noktası orijinali değil, bir kez üretip diske önbelleklediği küçültülmüş WebP'yi döndürür. Yanıtlar `Cache-Control: public, max-age=31536000, immutable` ve içerik özetine dayalı URL (ya da ETag) ile verilir; tarayıcı aynı kareyi ikinci kez indirmez. Daha sağlam olması için Service Worker + Cache Storage/IndexedDB kullanılabilir (HTTP önbelleği tarayıcı tarafından boşaltılabilir). Dışarıya açılış: Cloudflare Tunnel (Quick ya da adlandırılmış), Tailscale Funnel ya da ngrok.

**Görüntüler nerede.** Yalnızca ana bilgisayarın diskinde. Arkadaşlarda yalnızca tarayıcı önbelleği.

**İnternet tüketimi.** Ana bilgisayar: her görüntü baytı upload olarak çıkar. Arkadaşlar: yalnızca kendi claim ettikleri kareleri indirir. Ana bilgisayarın download'u yalnızca etiket kayıtlarıdır.

**Veri tüketimi (temel durum, N=3 toplamı).**

| Kare | Ana bilgisayar upload (150 / 300 / 600 KB) | Arkadaşlar toplam download | Arkadaş başına | Ana bilgisayar download |
|---|---|---|---|---|
| 100 | 15 / 30 / 60 MB | aynı | 5 / 10 / 20 MB | 0,5 MB |
| 1.000 | 150 / 300 / 600 MB | aynı | 50 / 100 / 200 MB | 5 MB |
| 10.000 | 1,5 / 3,0 / 6,0 GB | aynı | 0,5 / 1 / 2 GB | 50 MB |

Kötü durumda (claim yok, herkes her kareyi görür) ana bilgisayar upload'u 3 katına çıkar: 10.000 karede 4,5 / 9 / 18 GB. Orijinaller küçültülmeden gönderilirse 10.000 karede 37 GB (kötü durumda 111 GB) olur. Gözden geçirme turu eklenirse aynı kare farklı bir tarayıcıya yeniden gider; yaklaşık +%30 pay bırakılmalı.

**Eş zamanlı çalışma.** Mümkün. Quick Tunnel aynı anda en fazla 200 istek taşır, fazlası 429 alır; 3 etiketçi için yeterlidir, ancak agresif ön yükleme (prefetch) sınıra yaklaştırabilir. Quick Tunnel SSE desteklemez; canlı durum için kısa aralıklı yoklama (polling) gerekir.

**Kurulum ve maliyet.** Düşük; mevcut yapı zaten böyle. 0 TL/ay. Adlandırılmış tünel sabit adres verir ama uygulama yayımlamak için Cloudflare'e eklenmiş bir alan adı gerekir (alan adı yıllık ücretlidir).

**Ücretsiz limitler.** Bkz. Bölüm 12: Quick Tunnel (200 eşzamanlı istek, SSE yok, çalışma süresi garantisi yok, her açılışta adres değişir), Tailscale Funnel (yalnızca 443/8443/10000, ayarlanamayan bant genişliği sınırı), ngrok ücretsiz (ayda 1 GB çıkış ve 20.000 HTTP isteği: 1.000 kareden büyük işlerde yetmez).

**Güvenlik ve veri kaybı.** Quick Tunnel adresi herkese açıktır; uygulamanın kendi parola/jeton denetimi olmalıdır. Tek kopya ana bilgisayardadır: disk arızası tüm etiketleri götürür, günlük yedek şarttır. Cloudflare'in servis şartlarındaki "ücretli hizmet olmadan orantısız oranda resim/büyük dosya sunma" kısıtının tünel trafiğine nasıl uygulandığı doğrulanamadı.

**Ana bilgisayar açık kalmalı mı.** Evet, etiketleme süresince. Uyku modu kapatılmalıdır.

**Çift etiketlemeyi önleme.** Sunucuda kira süreli (lease) claim: etiketçi 10-20 karelik bir grup ister, sunucu atomik olarak `claimed_by` ve `claim_expires` yazar; istemci 1-2 dakikada bir kalp atışı ile süreyi uzatır; süre dolarsa kareler havuza döner. Flask tek süreç + SQLite ile bu atomiklik kolaydır.

**Etiketlerin merkezi saklanması.** Ana bilgisayarda YOLO .txt + SQLite. Çakışma için iyimser eşzamanlılık: her karenin `version` alanı olur, kayıt isteği eski sürümü taşırsa 409 döner. Her kayıt ayrıca eklemeli bir geçmiş tablosuna yazılır (kim, ne zaman, önceki içerik).

## 3. Çözüm 2: özel sanal ağ / P2P (Tailscale, ZeroTier, WireGuard, WebRTC)

**Çalışma mantığı.** Herkes aynı sanal ağa girer; arkadaşlar ana bilgisayarın özel IP'sine doğrudan bağlanır. Trafik genellikle uçtan uca gider (NAT delme başarılıysa), aracı sunucudan geçmez. WebRTC DataChannel ile tarayıcıdan tarayıcıya aktarım da mümkündür ama sinyalleşme sunucusu ve ciddi kod gerektirir.

**Görüntüler nerede.** Ana bilgisayarda (Çözüm 1 ile aynı).

**İnternet tüketimi.** Bayt sayısı Çözüm 1 ile aynıdır; tünel başlıkları için yaklaşık %3-5 ek yük eklenir (tahmin). P2P, kotadan tasarruf sağlamaz; yalnızca aracıyı ve herkese açık adresi ortadan kaldırır. Türkiye'deki mobil/CGNAT bağlantılarda doğrudan bağlantı kurulamayıp aktarma sunucusuna (Tailscale DERP) düşme olasılığı vardır; bu durumda hız düşer, kota tüketimi değişmez.

**Veri tüketimi.** Çözüm 1 tablosu × yaklaşık 1,05.

**Eş zamanlı çalışma.** Mümkün; sınırı ana bilgisayarın upload hızı belirler.

**Kurulum ve maliyet.** Orta. Her arkadaşın istemci kurması ve hesap açması gerekir (tünelde yalnızca link yeterliydi). 0 TL/ay.

**Ücretsiz limitler.** Tailscale Personal: 6 kullanıcıya kadar, sınırsız kullanıcı cihazı, yalnızca ticari olmayan kullanım. ZeroTier ücretsiz: 10 cihaz, 1 ağ, 1 yönetici. WireGuard'ın kendisi ücretsizdir ama açık port ya da aracı sunucu ister (CGNAT arkasında tek başına çalışmaz).

**Güvenlik ve veri kaybı.** En güvenli erişim modeli budur: sunucu internete açılmaz, yalnızca ağ üyeleri görür. Veri kaybı riski Çözüm 1 ile aynıdır (tek kopya).

**Ana bilgisayar açık kalmalı mı.** Evet.

**Çift etiketleme ve etiket saklama.** Çözüm 1 ile aynı (uygulama katmanı değişmez).

**Değerlendirme.** Çözüm 1'e göre tek kazanım güvenliktir; kota sorununu çözmez ve arkadaşlara kurulum yükü getirir.

## 4. Çözüm 3: görüntüler nesne depoda, etiketler küçük merkezi veritabanında

**Çalışma mantığı.** Görüntüler yerelde bir kez küçültülür ve nesne depoya yüklenir. Arayüz görüntüleri doğrudan depodan çeker. Etiketler ve claim durumu küçük bir veritabanında tutulur. İki alt biçim:

- **3a (hibrit, önerilen ilk adım):** Görüntüler R2'de; etiket/claim API'si mevcut Flask + tünelde kalır. Kod değişikliği küçüktür (görüntü URL'si değişir). Ana bilgisayar açık kalır ama trafiği yalnızca KB düzeyindedir.
- **3b (tam sunucusuz):** Statik arayüz + Cloudflare Worker + D1 (ya da Supabase Postgres). Ana bilgisayar kapalı olabilir. Flask arka ucunun yeniden yazılması gerekir.

**Görüntüler nerede.** Bulut nesne deposunda (küçültülmüş kopya). Orijinaller ana bilgisayarda kalır.

**İnternet tüketimi.** Ana bilgisayar: yalnızca tek seferlik yükleme. Sonrasında kim kaç kez bakarsa baksın ana bilgisayarın kotası etkilenmez. Arkadaşlar: Çözüm 1 ile aynı indirme.

**Veri tüketimi.**

| Kare | Ana bilgisayar tek seferlik upload (150 / 300 / 600 KB) | Arkadaşlar toplam download (temel) | Arkadaşlar toplam download (kötü durum, 3×) | Ana bilgisayar sürekli trafik |
|---|---|---|---|---|
| 100 | 15 / 30 / 60 MB | 15 / 30 / 60 MB | 45 / 90 / 180 MB | 3a: 0,5 MB; 3b: 0 |
| 1.000 | 150 / 300 / 600 MB | 150 / 300 / 600 MB | 0,45 / 0,9 / 1,8 GB | 3a: 5 MB; 3b: 0 |
| 10.000 | 1,5 / 3,0 / 6,0 GB | 1,5 / 3,0 / 6,0 GB | 4,5 / 9 / 18 GB | 3a: 50 MB; 3b: 0 |

Kötü durumda bile ana bilgisayarın upload'u değişmez; bu, Çözüm 1'e göre temel üstünlüktür. Orijinaller yüklenirse 10.000 kare 37 GB eder ve R2'nin 10 GB ücretsiz sınırını aşar (fazlası 0,015 USD/GB-ay; 27 GB için ayda yaklaşık 0,41 USD).

**Depo seçimi.**

| Depo | Ücretsiz depolama | Ücretsiz çıkış | 10.000 kare sığar mı |
|---|---|---|---|
| Cloudflare R2 | 10 GB-ay | Ücretsiz, sınırsız | 600 KB senaryosu dahil sığar (6 GB) |
| Backblaze B2 | 10 GB | Aylık ortalama depolamanın 3 katına kadar | Sığar; çıkış payı temel durumda yeter, kötü durumda sınırda |
| Supabase Storage | 1 GB | 5 GB + 5 GB önbellekli | Yalnızca 100 KB/kare altında; pratikte en çok yaklaşık 3.000 kare (300 KB) |
| Oracle Object Storage | 20 GB | Ayda 10 TB | Sığar; ama ayda 50.000 API isteği sınırı 10.000 karede kötü durumda yetmeyebilir |
| Firebase Cloud Storage | Spark'ta yok | - | Blaze (kartlı) plan zorunlu |

**Eş zamanlı çalışma.** Çok iyi; depo ölçeklenir, darboğaz olmaz.

**Kurulum ve maliyet.** 3a: orta (R2 kovası + yükleme betiği + CORS + erişim denetimi). 3b: yüksek (arka ucun yeniden yazımı). Ücretsiz sınırlar içinde 0 TL/ay. R2'nin `r2.dev` adresi hız sınırlıdır ve yalnızca geliştirme içindir; kalıcı kullanım için ya alan adı ya da R2'ye bağlı bir Worker (`workers.dev`, günde 100.000 istek) gerekir.

**Etiket veritabanı seçimi.** Cloudflare D1 (günde 100.000 satır yazma, 5 milyon satır okuma, 5 GB) rahat yeter. Workers KV yetmez: günde yalnızca 1.000 yazma. Firestore Spark: günde 20.000 yazma, 50.000 okuma; otomatik kayıt sıklığı düşük tutulursa yeter. Supabase Postgres: 500 MB; ancak ücretsiz proje 7 gün etkinlik olmazsa duraklatılır.

**Güvenlik ve veri kaybı.** Drone görüntüleri üçüncü taraf buluta çıkar; hassasiyeti kullanıcı değerlendirmelidir. Kova herkese açık yapılmamalı; Worker üzerinden jeton denetimi ya da imzalı URL kullanılmalıdır. Etiketler bulut veritabanındadır; ana bilgisayara düzenli dışa aktarım (yedek) alınmalıdır. Ücretsiz kotalar aşılırsa hizmet durur (Workers/KV/D1 günlük sınırlarında işlemler hata verir).

**Ana bilgisayar açık kalmalı mı.** 3a: evet, ama çok az trafikle. 3b: hayır.

**Çift etiketlemeyi önleme.** D1/Postgres'te tek atomik sorgu: `UPDATE images SET claimed_by=?, claim_expires=? WHERE id=? AND (claimed_by IS NULL OR claim_expires < now)`; etkilenen satır 0 ise kare başkasındadır. Süre aşımı aynı sorguyla kendiliğinden çözülür.

**Etiketlerin merkezi saklanması.** Kare başına bir satır (YOLO metni + `version` + `updated_by`). Çakışmada sürüm karşılaştırması; eski sürümle gelen kayıt reddedilir ve kullanıcıya güncel hali gösterilir. Eklemeli geçmiş tablosu geri alma sağlar.

## 5. Çözüm 4: ücretsiz VPS/bulut sunucuda barındırma

**Çalışma mantığı.** Flask uygulaması ve görüntüler bir bulut sunucuya taşınır; herkes oraya bağlanır.

**Görüntüler nerede.** Sunucunun diskinde.

**İnternet tüketimi.** Ana bilgisayar: tek seferlik yükleme (sunucuda küçültme yapılacaksa orijinaller de yüklenebilir: 37 GB; yerelde küçültülürse 1,5-6 GB). Arkadaşlar: Çözüm 1 ile aynı.

**Veri tüketimi.** Çözüm 3 tablosuyla aynı. Orijinaller yüklenirse upload 0,37 / 3,7 / 37 GB olur; karşılığında sunucu karo piramidi (Çözüm 7) üretebilir.

**Seçenekler ve güncel durum.**

| Hizmet | Güncel ücretsiz durum | Uygunluk |
|---|---|---|
| Oracle Cloud Always Free | 2 AMD mikro VM (1/8 OCPU, 1 GB RAM) + Ampere A1 toplam 2 OCPU / 12 GB eşdeğeri; 200 GB blok depolama; ayda 10 TB çıkış | Teknik olarak en uygun. Boşta sayılan VM geri alınabilir (7 günde CPU, ağ, bellek %20 altı). Kayıtta kart istenmesi ve kapasite bulunabilirliği doğrulanamadı |
| Hugging Face Spaces | Statik Space ücretsiz; Gradio ve Docker Space oluşturmak ücretli plan gerektiriyor (PRO 9 USD/ay). Disk kalıcı değil | Flask için artık ücretsiz değil |
| Render ücretsiz web servisi | Ayda 750 saat; 15 dakika trafiksiz kalınca uyur (uyanması yaklaşık 1 dakika); kalıcı disk yok; ücretsiz Postgres 30 günde sona erer | Görüntü/etiket saklamaya uygun değil; yalnızca R2 + dış veritabanı ile API katmanı olarak |
| Fly.io | Kartsız 1 USD kredi; kart eklenince aylık 5 USD kullanım; en ucuz makine 2,19 USD/ay; disk 0,15 USD/GB-ay; Avrupa çıkışı 0,02 USD/GB | Küçük API için olabilir; 10.000 kare diski ücretli sınıra yaklaşır |

**Eş zamanlı çalışma.** İyi.

**Kurulum ve maliyet.** Yüksek: Linux sunucu yönetimi, HTTPS, güvenlik duvarı, güncelleme. Oracle'da 0 TL/ay (doğrulanan sınırlar içinde).

**Güvenlik ve veri kaybı.** İnternete açık sunucunun bakımı kullanıcıya kalır. Oracle'ın boşta VM geri alma kuralı ve ücretsiz hesapların kapatılması riski nedeniyle etiketlerin düzenli yedeği şarttır.

**Ana bilgisayar açık kalmalı mı.** Hayır.

**Çift etiketleme ve etiket saklama.** Çözüm 1 ile aynı kod, sunucuda çalışır.

## 6. Çözüm 5: çevrimdışı parti dağıtımı + yalnızca etiket senkronu

**Çalışma mantığı.** Veri seti örneğin 200'er karelik partilere bölünür. Her etiketçi yalnızca kendi partisini bir kez alır (USB, yerel ağ ya da tek seferlik indirme), uygulamayı kendi bilgisayarında yerel çalıştırır. Geri dönen yalnızca .txt dosyalarıdır (Git deposu, Syncthing, bulut klasörü ya da zip).

**Görüntüler nerede.** Her etiketçinin diskinde kendi partisi.

**İnternet tüketimi.**

| Dağıtım yolu | Ana bilgisayar upload (100 / 1.000 / 10.000) | Arkadaşlar toplam download | Sonraki trafik |
|---|---|---|---|
| USB / yerel ağ | 0 | 0 | Etiketler: 0,5 / 5 / 50 MB'den az |
| İnternet, orijinal 3,7 MB | 0,37 / 3,7 / 37 GB | aynı (kişi başı üçte biri) | aynı |
| İnternet, WebP 300 KB | 30 MB / 300 MB / 3 GB | aynı | aynı |

Syncthing ile tüm veri seti herkese eşitlenirse (parti bölmeden) ana bilgisayar upload'u 3 × 37 = 111 GB olur; bundan kaçınılmalıdır.

**Eş zamanlı çalışma.** Tam bağımsız; bağlantı gerekmez. Canlı ilerleme görünmez.

**Kurulum ve maliyet.** Arkadaşların Python + uygulamayı kurması gerekir (en büyük sürtünme budur). 0 TL/ay. GitHub yalnızca etiketler için kullanılmalı: 100 MiB üstü dosya engellenir, depo boyutu için 1 GB altı önerilir.

**Güvenlik ve veri kaybı.** Görüntüler arkadaşların disklerine kalıcı olarak kopyalanır (geri alınamaz). Arkadaşın diski bozulursa yalnızca henüz gönderilmemiş etiketler kaybolur. Git kullanılırsa tam geçmiş olur.

**Ana bilgisayar açık kalmalı mı.** Hayır.

**Çift etiketlemeyi önleme.** Parti ataması statiktir: her parti tek kişiye yazılır, bir tabloda (kim, hangi parti, teslim tarihi) izlenir. Süre aşımı elle yapılır: teslim edilmeyen parti başkasına verilir.

**Etiketlerin merkezi saklanması.** Her etiketçi yalnızca kendi partisinin dosyalarına dokunduğu için çakışma yapısal olarak oluşmaz. Git'te kişi başına dal ya da klasör; birleştirme çatışmasızdır. Bulut klasöründe aynı dosyayı iki kişinin yazması "çakışan kopya" üretir; parti ayrımı bunu önler.

## 7. Çözüm 6: hazır araçlar (CVAT, Label Studio, Roboflow)

**Çalışma mantığı.** Kendi uygulama yerine olgun bir etiketleme platformu kullanılır.

| Araç | Ücretsiz durumda ortak çalışma | Güncel limitler | Değerlendirme |
|---|---|---|---|
| CVAT Online (ücretsiz) | Kuruluşta en çok 2 üye ("yalnızca değerlendirme için") | 1 proje, 3 görev, 1 GB depolama, 1 bulut depo bağlantısı; yalnızca etiket dışa aktarımı | 3 arkadaş + 10.000 kare için yetersiz (1 GB yaklaşık 270 orijinal kare) |
| CVAT kendi sunucunda | Tam özellik: görev işlere (job) bölünür, işe kişi atanır | Docker Compose; Windows'ta WSL2 + Docker Desktop; yalnızca Chrome desteklenir | Güçlü ama ağır; yine tünel gerekir, kota açısından Çözüm 1 ile aynı. Görüntü kalitesini düşürüp parça halinde sunma ayarı vardır (varsayılan değer DOĞRULANAMADI) |
| Label Studio Community | Roller, proje üyeliği, görev atama, örtüşme ayarı yok; ancak görev etiketlenirken kilitlenir | Kendi sunucunda, ücretsiz | Kilit var, atama yok. Kota açısından Çözüm 1 ile aynı; görüntüyü küçültmeden sunar (DOĞRULANAMADI) |
| Roboflow ücretsiz (Core Free Tier) | Sınırsız yönetici koltuğu; Etiketçi/Gözden Geçiren rolleri ve Review Mode ücretli Teams eklentisinde | Ayda 10 kredi, 20 proje; projeler varsayılan olarak özel; veri lisanslama kullanımından ücretsiz çıkılabilir | Kurulumsuz en kolay yol. Ana bilgisayar upload'u: orijinaller yüklenirse 37 GB. Görüntülerin yüklemede yeniden boyutlandırılıp boyutlandırılmadığı ve görüntü sayısı üst sınırı DOĞRULANAMADI |

**Görüntüler nerede.** CVAT Online ve Roboflow'da sağlayıcıda; kendi sunucunda barındırmada ana bilgisayarda.

**İnternet tüketimi (N=3).** Bulut araçlarda ana bilgisayar tek seferlik yükler: yerelde önce küçültülürse 1,5-6 GB (10.000 kare), orijinal yüklenirse 37 GB. Arkadaşların indirmesi sağlayıcının sunduğu boyuta bağlıdır (doğrulanamadı; üst sınır 0,37 / 3,7 / 37 GB). Kendi sunucunda barındırmada Çözüm 1 tablosu geçerlidir.

**Eş zamanlı çalışma.** Üç araçta da var. **Kurulum.** Roboflow: çok düşük. CVAT kendi sunucunda: yüksek. Label Studio: orta. **Maliyet.** Belirtilen sınırlar içinde 0.

**Güvenlik ve veri kaybı.** Bulut araçlarda veri üçüncü tarafta; ücretsiz plan koşulları değişebilir. Küçültülmüş görüntü yüklenirse etiketler normalize YOLO biçiminde dışa aktarılıp orijinallere uygulanabilir (bkz. Bölüm 10.3).

**Ana bilgisayar açık kalmalı mı.** Bulut araçlarda hayır; kendi sunucunda evet.

**Çift etiketlemeyi önleme.** CVAT: iş (job) ataması. Label Studio Community: etiketleme sırasında görev kilidi. Roboflow: işlerin ekip üyelerine atanması (ücretsiz plandaki ayrıntısı DOĞRULANAMADI).

**Etiket saklama.** Platformun kendi veritabanı; YOLO biçiminde dışa aktarım.

**Değerlendirme.** Kullanıcı zaten kendi aracını geliştirdiği için bu yol, o emeği devre dışı bırakır. Hızlı bir deneme için Roboflow, tam denetim için kendi sunucunda CVAT düşünülebilir; kota sorununu ikisi de kendiliğinden çözmez.

## 8. Çözüm 7: kademeli çözünürlük (karo piramidi / deep zoom)

**Çalışma mantığı.** Her kare için çok düzeyli bir karo piramidi üretilir (örneğin 256 ya da 512 px karolar, DZI ya da IIIF düzeni). Tarayıcı önce küçük bir genel görünüm indirir; kullanıcı yakınlaştırınca yalnızca ekrandaki bölgenin yüksek çözünürlüklü karoları istenir (OpenSeadragon bu işi yapan olgun açık kaynak görüntüleyicidir; kendi canvas'ınızda da uygulanabilir).

**Görüntüler nerede.** Karolar statik dosyadır: ana bilgisayarda (Çözüm 1), R2'de (Çözüm 3) ya da VPS'te (Çözüm 4) durabilir. Bu bir sunum katmanıdır, barındırma seçimi ayrıdır.

**İnternet tüketimi (benim tahminim, ölçülmedi).** Genel görünüm yaklaşık 60 KB; tam çözünürlük düzeyinin tamamı q≈85 WebP ile yaklaşık 1,5 MB. Kare başına tüketim, etiketçinin karenin ne kadarına yakınlaştırdığına bağlıdır:

| Kullanım | Kare başına | 100 | 1.000 | 10.000 |
|---|---|---|---|---|
| Hafif (alanın yaklaşık %15'ine yakınlaşma) | 0,3 MB | 30 MB | 300 MB | 3 GB |
| Orta (yaklaşık %35) | 0,6 MB | 60 MB | 600 MB | 6 GB |
| Yoğun (hemen her yere) | 1,5 MB | 150 MB | 1,5 GB | 15 GB |

Bu rakamlar, karoların sunulduğu yere göre ya ana bilgisayar upload'u (Çözüm 1 üstünde) ya da yalnızca arkadaşların download'udur (R2 üstünde). R2'de piramidin tamamı bir kez yüklenir: kare başına yaklaşık 2 MB, 10.000 karede yaklaşık 20 GB; bu, R2'nin 10 GB ücretsiz sınırını aşar (fazlası ayda yaklaşık 0,15 USD) ve tek seferlik upload'u büyütür. Karo sayısı da artar (kare başına 100 civarı nesne), ancak R2'nin ayda 1 milyon A sınıfı işlem sınırı 10.000 karede (yaklaşık 1 milyon yazma) sınıra dayanır.

**Dürüst değerlendirme.** Küçük nesneli drone karelerinde etiketçi karenin büyük kısmına yakınlaşır; bu nedenle karo piramidi, 300 KB'lık tek küçültülmüş görüntüye göre veri tasarrufu sağlamaz. Sağladığı şey, orijinale (3,7 MB) göre tasarruf ederken tam çözünürlük doğruluğunu korumaktır.

**Daha basit eşdeğeri.** Piramit yerine "bölge kırpma" uç noktası: `/crop?img=..&x=..&y=..&w=..&h=..` orijinalden yalnızca istenen bölgeyi tam çözünürlükte WebP olarak döndürür. Kod olarak çok daha basittir, ancak canlı bir sunucu ister (Çözüm 1 ya da 4; R2'de çalışmaz).

**Eş zamanlı çalışma, kilit, etiket saklama.** Altındaki barındırma çözümüyle aynı. **Kurulum.** Orta-yüksek (karo üretimi + görüntüleyici bütünleştirmesi). **Maliyet.** 0. **Ana bilgisayar.** Altındaki çözüme bağlı.

## 9. Ek yönler (kısa)

- **8. Etiketleri ana bilgisayarda, görüntüleri CDN önbelleğinde tutma.** Adlandırılmış tünelin önüne Cloudflare önbellek kuralı konur; her kare ana bilgisayardan yalnızca bir kez çıkar, sonraki istekler Cloudflare'den karşılanır. Çözüm 3'ün kazancını yükleme betiği olmadan verir. Engeller: alan adı gerekir; önbellek garantili değildir; servis şartlarındaki "ücretli hizmet olmadan orantısız resim sunma" kısıtına takılabilir. Bu nedenle R2 tercih edilmelidir.
- **9. Ardışık kareleri video olarak kodlama.** Kareler bir drone videosundan geliyorsa zamansal olarak çok benzerdir; H.265/AV1 ile parça parça kodlanıp tarayıcıda WebCodecs ile çözülürse bayt başına çok daha fazla kare taşınır. Tasarruf oranı için ölçüm bulunamadı (DOĞRULANAMADI); kareler birbirinden bağımsız fotoğraflarsa işe yaramaz. Karmaşıklığı yüksektir.
- **10. Model destekli bölge gönderimi.** Ana bilgisayarda bir ön model aday kutuları üretir; etiketçiye düşük çözünürlüklü genel görünüm + yalnızca aday bölgelerin tam çözünürlüklü kırpıntıları gider. Çözüm 7'nin "nereye yakınlaşılacağını önceden bilen" biçimidir. Modelin kaçırdığı nesneler için elle yakınlaşma yolu yine gerekir.

## 10. Çözünürlük ve sıkıştırmanın küçük nesne etiketlemesine etkisi

### 10.1 Yayınlanmış bulgular

| Bulgu | Kaynak |
|---|---|
| İHA veri setlerinde (VisDrone dahil) JPEG kalitesi düştükçe dedektör başarımı düşer: kalite 90'da mAP yaklaşık %2,7, kalite 70'te yaklaşık %5,3 azalır; kalite 90 VisDrone alt kümesinde yaklaşık %25 yer kazandırır. Rakamlar arama özetinden alınmıştır; makale özetinde sayı yoktur, tam metinden doğrulanmadı | Varga, Koch, Zell, "Comprehensive Analysis of the Object Detection Pipeline on UAVs", https://arxiv.org/abs/2203.00306 |
| Kızılötesi görüntüde JPEG 95/75/50/15/10/5 düzeyleri sınandı; çok küçük ve küçük nesneler sıkıştırmaya orta ve büyük nesnelerden daha duyarlı; en sert bozulma 15 ve altında; sıkıştırılmış veriyle yeniden eğitim kaybı azaltır ama tümüyle geri getirmez | Bhowmik ve ark., "Lost in Compression", https://arxiv.org/abs/2205.08002 |
| Sıkıştırmanın dedektörlere etkisi önce yavaş, sonra ani düşüş biçimindedir (9 dedektör, JPEG ve JPEG2000). Ayrıntılar okunmadı | Gandor, Nalepa, "First Gradually, Then Suddenly", https://doi.org/10.3390/s22031104 |
| VisDrone'da giriş çözünürlüğünü 640'tan 1280'e çıkarmak yaklaşık %25 iyileşme sağladı; P2 algılama katmanı eklemek yalnızca %6. Arama özetinden; tam metin okunmadı | https://www.preprints.org/manuscript/202603.0990 |
| VisDrone'da ağ girişinde yaklaşık 6 pikselin altındaki nesneler neredeyse hiç bulunamıyor. Arama özetinden; tam metin okunmadı | "When Does Sliced Inference Pay Off?", https://arxiv.org/abs/2611.12657 |
| Yüksek çözünürlük VisDrone'da başarımı artırır, en çok küçük nesnelerde | HRDNet, https://arxiv.org/abs/2006.07607 |
| IoU tabanlı ölçütler çok küçük nesnelerde konum sapmasına aşırı duyarlıdır | Wang ve ark., "A Normalized Gaussian Wasserstein Distance for Tiny Object Detection", https://arxiv.org/abs/2110.13389 |
| Kutu etiketlerindeki küçük tutarsızlıklar IoU'yu ve AP'yi, özellikle küçük nesnelerde ve sıkı IoU eşiklerinde belirgin biçimde bozar | Murrugarra-Llerena ve ark., CVPRW 2022, https://openaccess.thecvf.com/content/CVPR2022W/VDU/html/Murrugarra-Llerena_Can_We_Trust_Bounding_Box_Annotations_for_Object_Detection_CVPRW_2022_paper.html |

WebP ya da AVIF'in JPEG'e karşı dedektör doğruluğuna etkisini doğrudan karşılaştıran bir çalışma bulunamadı (DOĞRULANAMADI).

### 10.2 Bu projeye yansıması

- Eğitim her zaman ana bilgisayardaki **orijinal** karelerle yapılmalıdır. Küçültülmüş WebP yalnızca etiketçinin gördüğü görüntüdür; yukarıdaki eğitim kayıpları bu durumda oluşmaz.
- Asıl risk etiket kalitesindedir: 4K'da 20 px olan bir insan, 1920 px'lik görüntüde 10 px, 1280 px'lik görüntüde yaklaşık 7 px olur. Etiketçi nesneyi gözden kaçırır ya da sınırını bulanık görür. Bu nedenle 150 KB senaryosu küçük nesneler için tek başına risklidir; 300-600 KB + istek üzerine tam çözünürlüklü bölge (Çözüm 7 ya da kırpma uç noktası) güvenli birleşimdir.

### 10.3 Küçültülmüş görüntüde çizip orijinale ölçekleme hatası

- YOLO koordinatları normalizedir (0-1); en-boy oranı korunduğu sürece ölçekleme dönüşümü hata üretmez. Hata yalnızca çizim hassasiyetinden gelir.
- Görüntü s kat küçültülmüşse (4K'dan 1920'ye s = 2; 1280'e s = 3), ekrandaki 1 piksellik çizim belirsizliği orijinalde s piksele karşılık gelir. Arayüz yakınlaştırmada piksel altı koordinat tutsa bile, küçültmenin bulanıklaştırdığı kenar yaklaşık ±s/2 ile ±s orijinal piksel belirsizlik taşır.
- Kare kutu, her iki eksende d piksel kayma için IoU (kendi hesabım): 20 px kutu, d = 2 ise 324/476 = 0,68; 10 px kutu, d = 1 ise 81/119 = 0,68; 10 px kutu, d = 2 ise 64/136 = 0,47; 6 px kutu, d = 1 ise 25/47 = 0,53.
- Sonuç: 10 px'lik bir nesne için s = 2 küçültmede çizilen kutu, kusursuz kutuyla IoU 0,5 eşiğinin altına düşebilir. 20 px altındaki nesnelerin kutuları tam çözünürlüklü bölge üzerinde çizilmelidir.

## 11. Karşılaştırma tablosu

| Ölçüt | 1 Tünel + WebP + önbellek | 2 VPN / P2P | 3 Nesne depo + küçük DB | 4 Ücretsiz VPS | 5 Çevrimdışı parti | 6 Hazır araç (bulut) | 7 Karo piramidi (katman) |
|---|---|---|---|---|---|---|---|
| Görüntüler nerede | Ana bilgisayar | Ana bilgisayar | Bulut depo | Bulut sunucu | Etiketçi diskleri | Sağlayıcı | Altındaki çözüme bağlı |
| Ana bilgisayar upload (10.000 kare, 300 KB) | 3 GB (kötü durumda 9 GB) | 3,2 GB | 3 GB, tek sefer, sabit | 3 GB, tek sefer | 0 (USB) ya da 3-37 GB | 3-37 GB, tek sefer | 3-15 GB |
| Tekrar bakış ana bilgisayara maliyet getirir mi | Önbellek yoksa evet | Evet | Hayır | Hayır | Hayır | Hayır | Altındakine bağlı |
| Ana bilgisayar açık kalmalı | Evet | Evet | 3a: evet (az trafik); 3b: hayır | Hayır | Hayır | Hayır | Altındakine bağlı |
| Eş zamanlı çalışma | Var | Var | Var | Var | Bağımsız | Var | Var |
| Kurulum zorluğu | Düşük | Orta (herkese istemci) | 3a orta, 3b yüksek | Yüksek | Orta (herkese kurulum) | Düşük (Roboflow) | Orta-yüksek |
| Aylık maliyet | 0 | 0 | 0 (10 GB altı) | 0 (Oracle) | 0 | 0 (limitli) | 0 |
| Çift etiketleme önlemi | Kira süreli claim | Aynı | Atomik SQL claim | Aynı | Statik parti ataması | Platformun atama/kilidi | Altındakiyle aynı |
| Veri kaybı riski | Tek kopya ana bilgisayarda | Aynı | Bulut DB + yerel yedek | VM geri alınabilir | Gönderilmemiş etiketler | Sağlayıcıya bağımlılık | - |
| Gizlilik | Veri evde kalır | En iyi | Veri buluta çıkar | Veri buluta çıkar | Veri arkadaş diskinde | Veri sağlayıcıda | - |
| Küçük nesne doğruluğu | Küçültmeye bağlı; kırpma uç noktası eklenebilir | Aynı | Küçültmeye bağlı; karo eklenebilir | Tam çözünürlük sunulabilir | Tam (orijinal dağıtılırsa) | Platforma bağlı | Tam |

## 12. Doğrulanmış limitler (bakılan tarih: 2026-11-25)

| Hizmet | Limit | Değer | Kaynak |
|---|---|---|---|
| Cloudflare Quick Tunnel | Eşzamanlı istek | 200; fazlası 429 | https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/ |
| Cloudflare Quick Tunnel | SSE | Desteklenmiyor | aynı |
| Cloudflare Quick Tunnel | Diğer | Çalışma süresi garantisi yok; her açılışta adres değişir; hesap/alan adı gerekmez; test ve geliştirme içindir | aynı |
| Cloudflare Tunnel (adlandırılmış) | Uygulama yayımlama | Cloudflare'e eklenmiş alan adı gerekir | https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel/ |
| Cloudflare Tunnel | Hesap sınırları | Hesap başına 1.000 tünel; tünel başına 25 kopya | https://developers.cloudflare.com/cloudflare-one/account-limits/ |
| Cloudflare CDN şartları | Resim/büyük dosya | Ücretli hizmet olmadan video ya da orantısız oranda resim/ses/büyük dosya sunulursa erişim sınırlanabilir | https://www.cloudflare.com/service-specific-terms-application-services/ |
| Cloudflare R2 | Ücretsiz depolama | 10 GB-ay (yalnızca Standard) | https://developers.cloudflare.com/r2/pricing/ |
| Cloudflare R2 | İşlemler | Ayda 1 milyon A sınıfı, 10 milyon B sınıfı | aynı |
| Cloudflare R2 | Çıkış | Ücretsiz | aynı |
| Cloudflare R2 | Ücretli | 0,015 USD/GB-ay; A: 4,50 USD/milyon; B: 0,36 USD/milyon | aynı |
| Cloudflare R2 | r2.dev adresi | Hız sınırlı, yalnızca geliştirme için; önbellek için özel alan adı gerekir | https://developers.cloudflare.com/r2/buckets/public-buckets/ |
| Cloudflare Workers (ücretsiz) | İstek / CPU | Günde 100.000 istek; çağrı başına 10 ms CPU | https://developers.cloudflare.com/workers/platform/pricing/ |
| Workers KV (ücretsiz) | Okuma / yazma / depolama | Günde 100.000 okuma, 1.000 yazma, 1.000 silme, 1.000 listeleme; 1 GB | aynı |
| Cloudflare D1 (ücretsiz) | Okuma / yazma / depolama | Günde 5 milyon satır okuma, 100.000 satır yazma; toplam 5 GB; 10 veritabanı | aynı |
| Durable Objects (ücretsiz) | İstek | Günde 100.000 istek; yalnızca SQLite arka ucu; 5 GB | aynı |
| Backblaze B2 | Ücretsiz depolama | İlk 10 GB | https://www.backblaze.com/cloud-storage/pricing |
| Backblaze B2 | Çıkış | Aylık ortalama depolamanın 3 katına kadar ücretsiz; fazlası 0,01 USD/GB | aynı |
| Backblaze B2 | Ücretli | 6,95 USD/TB-ay'dan başlar | aynı |
| Supabase (ücretsiz) | Veritabanı / dosya | 500 MB veritabanı; 1 GB dosya depolama; en büyük dosya 50 MB | https://supabase.com/pricing |
| Supabase (ücretsiz) | Çıkış | 5 GB + 5 GB önbellekli çıkış | aynı |
| Supabase (ücretsiz) | Proje | 2 etkin proje; 7 gün etkinlik olmazsa duraklatılır | https://supabase.com/pricing ve https://supabase.com/docs/guides/platform/going-into-prod |
| Supabase (ücretsiz) | Realtime | 200 eşzamanlı bağlantı | https://supabase.com/pricing |
| Firebase Spark | Firestore | 1 GiB veri; günde 50.000 okuma, 20.000 yazma, 20.000 silme; ayda 10 GiB çıkış | https://firebase.google.com/pricing |
| Firebase Spark | Realtime Database | 1 GB veri; ayda 10 GB indirme; 100 eşzamanlı bağlantı | aynı |
| Firebase Spark | Hosting | 10 GB depolama; günde 360 MB aktarım | aynı |
| Firebase Cloud Storage | Plan koşulu | 3 Şubat 2026'dan beri Blaze planı zorunlu | https://firebase.google.com/docs/storage/faqs-storage-changes-announced-sept-2024 |
| Tailscale Personal | Kullanıcı / cihaz | 6 kullanıcıya kadar; sınırsız kullanıcı cihazı; yalnızca ticari olmayan kullanım | https://tailscale.com/pricing |
| Tailscale Funnel | Kısıtlar | Tüm planlarda var; yalnızca 443, 8443, 10000 portları; ayarlanamayan bant genişliği sınırı; yalnızca ts.net adı | https://tailscale.com/kb/1223/funnel |
| ZeroTier (ücretsiz) | Cihaz / ağ | 10 cihaz, 1 ağ, 1 yönetici; ticari olmayan kullanım | https://www.zerotier.com/pricing/ |
| ngrok (ücretsiz) | Aktarım / istek | Ayda 1 GB çıkış; 20.000 HTTP isteği; 3 uç nokta; tarayıcıda uyarı ara sayfası | https://ngrok.com/docs/pricing-limits/free-plan-limits/ |
| Oracle Always Free | Hesaplama | 2 AMD mikro VM (1/8 OCPU, 1 GB); A1: ayda 1.500 OCPU-saat ve 9.000 GB-saat (2 OCPU / 12 GB eşdeğeri) | https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm |
| Oracle Always Free | Depolama | 200 GB blok; 20 GB nesne depolama; ayda 50.000 nesne API isteği | aynı |
| Oracle Always Free | Çıkış | Ayda 10 TB | aynı |
| Oracle Always Free | Boşta geri alma | 7 günde CPU, ağ ve (A1'de) bellek kullanımı %20 altındaysa VM geri alınabilir | aynı |
| Hugging Face Spaces | Ücretsiz kapsam | Statik Space ücretsiz; Gradio/Docker Space oluşturmak ücretli plan ister; disk kalıcı değil; ücretsiz donanım kullanılmayınca uyur | https://huggingface.co/docs/hub/spaces-overview |
| Hugging Face | PRO fiyatı | 9 USD/ay | https://huggingface.co/pricing |
| Render (ücretsiz) | Web servisi | Ayda 750 saat; 15 dakika sonra uyur; kalıcı disk yok; ücretsiz Postgres 30 günde sona erer (1 GB) | https://render.com/docs/free |
| Fly.io | Ücretsiz | Kartsız 1 USD kredi; kart eklenince ayda 5 USD kullanım; en ucuz makine 2,19 USD/ay; disk 0,15 USD/GB-ay; Avrupa çıkışı 0,02 USD/GB | https://docs.fly.io/about/pricing |
| Roboflow (Core Free Tier) | Kredi / proje | Ayda 10 kredi (devretmez); 20 proje | https://roboflow.com/pricing |
| Roboflow (Core Free Tier) | Gizlilik / koltuk | Projeler varsayılan olarak özel; sınırsız yönetici koltuğu; Etiketçi/Gözden Geçiren rolleri Teams eklentisinde | https://docs.roboflow.com/platform/billing-and-plans.md |
| Roboflow (eski Public plan) | Gizlilik | Tüm veri Universe'te herkese açık; özel proje olamaz | aynı |
| CVAT Online (ücretsiz) | Limitler | 1 proje; 3 görev; 1 GB depolama; 1 bulut depo bağlantısı; kuruluşta 2 üye (değerlendirme için); yalnızca etiket dışa aktarımı | https://www.cvat.ai/pricing/cvat-online |
| CVAT (kendi sunucunda) | Kurulum | Docker Compose; Windows'ta WSL2 + Docker Desktop; yalnızca Chrome desteklenir | https://docs.cvat.ai/docs/administration/community/basics/installation/ |
| Label Studio Community | Eksikler | Rol tabanlı erişim, proje üyeliği, görev atama, otomatik atama, örtüşme ayarı, SSO yok | https://labelstud.io/guide/label_studio_compare |
| Label Studio | Görev kilidi | Görev, biri etiketlerken kilitlenir | https://labelstud.io/guide/labeling |
| GitHub | Dosya / depo | 50 MiB'de uyarı; 100 MiB üstü engellenir; depo için 1 GB altı önerilir | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |

Not: Supabase belgelerinin iki sayfasında, yapay zekâ ajanlarına yönelik "geri bildirim raporu gönder" talimatı gömülüydü. Bu talimat sayfa içeriğidir, kullanıcıdan gelmemiştir; uygulanmadı.

## 13. Doğrulanamayanlar

- **DOĞRULANAMADI:** Cloudflare R2'yi etkinleştirmek için ödeme kartı gerekip gerekmediği (fiyat sayfası belirtmiyor). Çözüm 3 için en kritik belirsizlik budur.
- **DOĞRULANAMADI:** Cloudflare Zero Trust ücretsiz planının kullanıcı sayısı sınırı ve Access'in bu plana dahil olup olmadığı (resmî sayfalar rakam göstermedi; fiyat sayfası 404 verdi).
- **DOĞRULANAMADI:** Adlandırılmış Cloudflare Tunnel'ın ücretsiz olduğu ve bant genişliği/veri sınırı bulunmadığı (belgeler fiyat ya da sınır belirtmiyor).
- **DOĞRULANAMADI:** Cloudflare'in "orantısız resim sunma" kısıtının tünel üzerinden geçen, önbelleklenmeyen trafiğe uygulanıp uygulanmadığı; R2'nin bu kısıttan muaf sayılıp sayılmadığı (şart metni R2'yi adıyla anmıyor, "Developer Platform" diyor).
- **DOĞRULANAMADI:** Tailscale Funnel'ın bant genişliği sınırının sayısal değeri; Funnel'ın Personal planda açık olduğu yalnızca "tüm planlarda mevcut" ifadesine dayanıyor.
- **DOĞRULANAMADI:** Oracle Cloud kaydında kart zorunluluğu, Türkiye'den kayıt ve A1 kapasite bulunabilirliği. Ayrıca A1 için sayfadaki 2 OCPU / 12 GB değeri, yaygın bilinen eski değerden düşüktür; kayıt sırasında yeniden bakılmalı.
- **DOĞRULANAMADI:** Backblaze B2'de B ve C sınıfı işlemlerin günlük ücretsiz sınırı (fiyat sayfası "ücretsiz" diyor, ayrıntı ayrı sayfada).
- **DOĞRULANAMADI:** Supabase'de ücretsiz kota aşılınca ne olduğu ve duraklatılan projenin ne kadar süre geri yüklenebildiği.
- **DOĞRULANAMADI:** Firebase'in yeni kovalarındaki "Always Free" miktarları.
- **DOĞRULANAMADI:** Hugging Face ücretsiz Space'in uyku süresi ve ücretsiz hesap depolama kotası.
- **DOĞRULANAMADI:** Render ücretsiz planın RAM/CPU değeri ve dahil çıkış bant genişliği.
- **DOĞRULANAMADI:** Roboflow ücretsiz planda görüntü sayısı üst sınırı, yüklenen görüntülerin yeniden boyutlandırılıp boyutlandırılmadığı ve etiketleme işlerinin kişilere atanma ayrıntısı.
- **DOĞRULANAMADI:** CVAT kendi sunucusunun RAM/CPU gereksinimi ve varsayılan görüntü kalitesi ayarı; Label Studio'nun görüntüleri küçültmeden sunduğu.
- **DOĞRULANAMADI:** Türkiye'deki ev/mobil tarifelerde upload'un kotadan düşüp düşmediği (araştırılmadı; kullanıcı kendi tarifesinden bakmalı).
- **DOĞRULANAMADI:** WebP/AVIF'in JPEG'e karşı dedektör doğruluğuna etkisini ölçen karşılaştırmalı çalışma; ardışık karelerin video olarak kodlanmasıyla elde edilecek tasarruf oranı.
- **Ölçülmedi (tahmin):** WebP boyut-çözünürlük eşlemesi, karo piramidi tüketim senaryoları, VPN ek yükü.
- **Kısmen doğrulandı:** Bölüm 10.1'de "arama özetinden" diye işaretlenen rakamlar makalelerin tam metninden okunmadı.

## 14. Sıralı öneri

1. **Hemen (mevcut yapı, Çözüm 1 iyileştirmesi):** küçültülmüş WebP uç noktası (300-600 KB hedefi), değişmez önbellek başlıkları, kira süreli claim + sürüm numaralı kayıt, günlük etiket yedeği, tünel adresine parola/jeton. Tek başına 10.000 karede ana bilgisayar upload'unu 37 GB'den yaklaşık 3-6 GB'ye indirir.
2. **Hemen, doğruluk için:** tam çözünürlüklü bölge kırpma uç noktası (Çözüm 7'nin basit biçimi). 20 px altı nesnelerin kutuları bu görünümde çizilir.
3. **Sonraki adım (Çözüm 3a):** küçültülmüş kareleri bir kez R2'ye yükle; Flask yalnızca etiket/claim sunsun. Ana bilgisayarın upload'u tekrar bakışlardan bağımsız olur ve arkadaşların hızı ev upload hızına bağlı kalmaz. Önce R2'nin kart isteyip istemediği denetlenmeli.
4. **İstenirse (Çözüm 3b):** etiket/claim API'sini Workers + D1'e taşı; ana bilgisayar kapalıyken de çalışılır.
5. **Yedek (Çözüm 5):** yüz yüze görüşülen arkadaşlara USB ile parti; sıfır kota.
6. **Önerilmez:** ngrok ücretsiz, CVAT Online ücretsiz, Hugging Face Spaces, tek başına Supabase/Firebase depolama, tüm veri setini Syncthing ile herkese eşitleme, yalnızca kota için VPN'e geçme.
