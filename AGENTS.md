# Ajan kuralları — ortak giriş noktası (Codex, OpenCode, Claude ve diğer ajanlar)

Her ajan her yeni oturumda önce bu dosyayı okur. Her kural TEK yerde yazar; bu dosya o yeri gösterir.
Burada yazanlar: okuma listesi, kesin sınırların özeti, ajan rolleri, token tasarrufu, proje komutları, rapor iskeleti.

## 1. Oturum başında oku

1. `hafiza/README.md` — proje hafızasının dizini, güven etiketleri, hafızayı güncelleme kuralları.
2. `hafiza/02-kullanici-tercihleri.md` — kullanıcı neyi ister, neyi istemez.
3. Göreve göre diğer hafıza dosyaları (`hafiza/README.md` "Göreve göre oku" tablosu).
4. Kod ya da belge değiştireceksen `claude.md` — proje kod kuralları.
5. Kendi aracının dosyası: OpenCode → `.opencode/ORKESTRA_REHBER.md` ve kendi `.opencode/agents/<ad>.md` dosyan;
   Claude Code → `.claude/CLAUDE.md` (kendiliğinden yüklenir).

Oturum sonunda hafızaya ne yazılacağı: `hafiza/README.md` "Güncelleme kuralları".

## 2. Hangi kural nerede (tek kaynak)

| Konu | Tek kaynak |
|---|---|
| Kullanıcı tercihleri, kararlar, sorunlar, deneyler, açık işler | `hafiza/` (dizin: `hafiza/README.md`) |
| Proje kod kuralları: belge güncelleme, mimari, arayüz, hata ayıklama, güvenlik, test ilkesi, yanıt biçimi | `claude.md` |
| Kesin sınırların tam metni ve kaynağı; çalışma kipleri (kullanıcı başında / gece); kural önceliği | `hafiza/07-ajan-calisma-duzeni.md` §1, §4, §5 |
| Ajan rolleri, token tasarrufu, proje komutları, rapor iskeleti | bu dosya |
| OpenCode onay akışı, uzman seçimi, uzmanların yazma alanı | `.opencode/ORKESTRA_REHBER.md`, `.opencode/agents/*.md`, `.opencode/skills/*/SKILL.md` |
| Güncel durum, sıradaki işler | `hafiza/06-devam-eden-isler.md` (`PROGRESS.md` yalnız 2026-11-06 gecesinin kaydıdır) |
| Klasörlerin ne içerdiği | her klasörün `README.md` dosyası; proje geneli `OKUBENI.md` |

`claude.md` (kök) ile `.claude/CLAUDE.md` ayrı dosyalardır: ilki herkesin okuduğu proje kuralları, ikincisi yalnız
Claude Code'un yüklediği kısa özettir. Çelişki olursa öncelik sırası: `hafiza/07-ajan-calisma-duzeni.md` §1.

## 3. Kesin sınırlar (özet — tam metin ve kaynak: `hafiza/07-ajan-calisma-duzeni.md` §4)

- Hiçbir dosya kalıcı silinmez; gereksiz dosya `..\gereksiz\` altına taşınır, önce Git geri dönüş noktası alınır.
- Açık istek olmadan commit, push ve Git geçmişi değişikliği yapılmaz.
- `D:\testt3`, `D:\etiketleyici_deney_arsivi` ve `veri_klasoru.json`'daki gerçek veri klasörü salt okunurdur;
  yazma gereken deneme geçici kopyada yapılır.
- Uzun/maliyetli eğitim başlatılmaz; geçmiş deney gereksiz tekrarlanmaz (önce `hafiza/05-denenen-yontemler.md`).
- Görüntüler ve araştırma verileri harici hizmetlere yüklenmez; büyük indirme yapılmaz.
- İstenmedikçe hata düzeltme, yeni özellik, çalışma mantığı ve mimari değişikliği yapılmaz; öneri olarak raporlanır.
- Kullanıcı yokken (gece / başıboş çalışma talimatı): soru sorulmaz, onay istenmez; güvenli ve geri alınabilir iş
  yapılır, riskli ya da kapsam dışı iş yapılmaz ve rapora yazılır (`hafiza/07-ajan-calisma-duzeni.md` §5).

## 4. Ajan rolleri

| Ajan | Uzmanlık ve görev | Yazabildiği yer | Dokunamadığı |
|---|---|---|---|
| Yönetici (ana oturum; şu an Claude Code) | İşi böler, görev dosyası yazar, sonucu testle doğrular, hafızayı günceller | `hafiza/`, görev ve rapor dosyaları, belgeler; kod değişikliğini kodlama ajanına verir | §3'teki her şey |
| Codex | Kod yazımı (kullanıcının önceliği: `hafiza/02` E3) | Yalnız görev dosyasında adı geçen dosyalar | Görevin "DOKUNMA" listesi; commit atmaz |
| OpenCode `etiket-orkestra` | İsteği netleştirir, görsel plan hazırlar, uzman çağırır | Yalnız `.opencode/plans/` | Proje kodu, kabuk komutu |
| OpenCode uzmanları: `etiket-frontend`, `etiket-video`, `etiket-model`, `etiket-egitim` | Kendi alanında dar kapsamlı düzeltme | Kendi dosyasındaki "Yazma alanı" satırı; her yazma araç iznine (`ask`) bağlı | Veri seti, ağırlık (`.pt`), başka uzmanın alanı |
| OpenCode `etiket-kontrol` | Bağımsız, salt okunur denetim | Hiçbir yer | Her şey (yalnız okur) |
| Araştırma / test ajanları (alt ajanlar, ücretsiz modeller) | Literatür tarama, tarayıcıda deneme, denetim | Yalnız kendi rapor dosyası | Proje kodu; raporları yönetici doğrulamadan aktarılmaz |

Ortak kurallar: aynı dosyayı iki ajan aynı anda düzenlemez; her alt ajanın yazma alanı görevinde açıkça yazılır;
yeni ajan ya da skill dosyası yalnız var olanlar yetmediğinde eklenir.

## 5. Token tasarrufu

- Dosyanın tamamını okumadan önce `rg` ile (yoksa aracın kendi arama aracıyla) ara; yalnız ilgili satır aralığını oku.
- Bütün projeyi tarama; yalnız görevle ilgili klasörlere bak.
- Dosyayı baştan yazma; yalnız gereken satırları değiştir.
- Büyük kod bloklarını ve değişmeyen kodu yanıtta tekrarlama.
- Komut çıktısını kısalt (`| tail -20`, `-q`); uzun günlükleri bağlama yapıştırma.
- Hafızadan her oturumda yalnız madde 1'deki iki dosya okunur; diğerleri göreve göre.

## 6. Proje komutları (proje kökünden)

- Uygulama: `python run.py` (ayrıntı `OKUBENI.md`).
- Testler: `python -m pytest testler -q`. Bu makinede test bağımlılıkları üst klasördeki sanal ortamdadır:
  `..\.venv-test\Scripts\python.exe -m pytest testler -q` (2026-11-25: 437 geçti, 2 atlandı, 32 e2e seçilmedi).
- Tarayıcı testleri: aynı komuta `testler/e2e -m e2e` (varsayılan koşuda seçilmez).
- Önce ilgili testler, tam takım yalnız değişiklik bitince (`claude.md` "Testing").

## 7. Rapor iskeleti (rapor istendiğinde; ilkeler `hafiza/07-ajan-calisma-duzeni.md` §6)

1. Ne yapıldı (kısa). 2. Değişen dosyalar ve nedeni. 3. Testler: komut ve sonuç; çalıştırılmadıysa "çalıştırılmadı".
4. Doğrulanan ile tahmin ayrı; kanıt dosya:satır. 5. Yapılmayanlar ve riskler. 6. Kullanıcının karar vereceği noktalar.
7. Hafızaya işlenecekler (yeni karar, sorun, deney sonucu, açık iş).

Olağan oturumda son yanıt kısadır: `claude.md` "Response Format".
