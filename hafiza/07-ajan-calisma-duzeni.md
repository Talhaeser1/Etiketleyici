# 07 — Ajan çalışma düzeni

Son güncelleme: 2026-11-25. Bu dosya var olan kural dosyalarını KOPYALAMAZ; onlara atıf yapar ve yalnız kullanıcı tercihi
niteliğindeki özü ile 2026-11-25'in yeni kurallarını tutar.
Etiketler: KESİN / BELGEDE / ÇIKARIM. `YAP` = `yapılıcak.md`; `OTURUM-1125` = 2026-11-25 Claude Code oturumu, kullanıcı mesajı.

## 1. Kural dosyaları ve öncelik sırası

| Dosya | İçerik | Kim okur |
|---|---|---|
| `AGENTS.md` (kök) | Ortak giriş noktası (2026-11-25 düzenlemesi): oturum başı okuma listesi, kesin sınırların özeti, ajan rol tablosu, token tasarrufu, proje komutları, rapor iskeleti | Hepsi (önce bu) |
| `claude.md` (kök) | Proje kod kuralları: belge güncelleme, mimari, arayüz, hata ayıklama, güvenlik, test ilkesi, yanıt biçimi | Hepsi (kod/belge değiştirmeden önce) |
| `.claude/CLAUDE.md` | Kısa proje özeti ve iş bölümü; `AGENTS.md` ile `hafiza/README.md` + `02`'yi `@` satırlarıyla yükletir | Claude Code |
| `opencode.json` | `instructions`: `hafiza/README.md` + `02` her OpenCode oturumuna yüklenir | OpenCode |
| `.opencode/ORKESTRA_REHBER.md`, `.opencode/agents/`, `.opencode/skills/` | OpenCode orkestra sözleşmesi, uzman ajanlar, skill'ler | OpenCode |
| `hafiza/` | Tercihler, kararlar, sorunlar, deneyler | Hepsi |

**Öncelik (ÇIKARIM; kullanıcı kuralı "en güncel açık karar geçerli"den türetildi):**
1. Kullanıcının o oturumdaki açık isteği → 2. `hafiza/02` içindeki KESİN maddeler (tarihe göre en yenisi) →
3. `claude.md` → 4. `AGENTS.md` / `.opencode` rehberi → 5. BELGEDE ve ÇIKARIM maddeleri.

## 2. Kullanıcının ajanlardan beklediği (öz)

1. **KESİN** — İşler uygun (uzman) ajanlara bölünür. (YAP 1)
2. **KESİN** — Kod yazmada öncelik Codex. (YAP 3)
3. **KESİN** — Her çıktıdan sonra anlaşılır, numaralı özet `.md`. (YAP 5) Örnek kalıp: `docs/gece-raporu/00…15-*.md`
   (her rapor: ne yapıldı / hangi dosyalar / nasıl denendi ve sonuç / kararlar ve emin olunmayanlar — **BELGEDE**).
4. **KESİN** — Araştırma zinciri: literatür bulan ajan → makale başına okuyan ajanlar → kodlama lideri → onun alt ajanları. (YAP 34–35)
5. **KESİN** — OpenCode ile sayfa defalarca denenir (düğmeler, veri setleri, SAHI); sonunda rapor. (YAP 38)
6. **KESİN** — Ana ajan orkestratördür; alt ajanlar uzmanlıklarına göre adlandırılır; aynı dosyayı iki ajan aynı anda
   düzenlemez. (OTURUM-1125)
7. **KESİN** — Bulgular dosya/satır kanıtıyla verilir ve bağımsız bir ajana doğrulatılır; doğrulanan sonuç ile tahmin
   ayrı yazılır. (OTURUM-1125)
8. **KESİN** — Önemli mimari değişiklik uygulanmaz; öneri olarak raporlanır. (OTURUM-1125)
9. **KESİN** — İlerleme düzenli olarak dosyaya yazılır (oturum kesilirse kaldığı yerden devam için). (OTURUM-1125)

## 3. İş bölümü (Claude / Codex / OpenCode)

- **BELGEDE** — "Kodu Codex (`--profile kod` / `hizli`) ve OpenCode ücretsiz modelleri yazar; Claude yalnız yönetir ve
  doğrular." Kaynak: `.claude/CLAUDE.md` son madde; `mdler/AL_TURNUVA_PLANI.md` §5 ("Kod Codex ile, araştırma/denetim
  OpenCode ücretsiz modelleriyle").
- **BELGEDE** — Uygulanan kalıp: Claude görev dosyası yazar (`mdler/al_literatur/CODEX_GOREV_*.md`: dosyalar, komutlar,
  kabul ölçütü, "DOKUNMA" listesi, "commit atma") → `codex exec` çalıştırır → günlük `*.log`'a düşer → Claude testleri
  yeniden koşup doğrular. Kaynak: `mdler/al_literatur/codex_*.log` ilk satırlar.
- **BELGEDE** — OpenCode rolleri: araştırma (literatür), denetim, tarayıcıda "kullanıcı gibi gezinme" testi (K1 Testçi,
  K2 Arayüz), içerik yazımı (W1 Web Yazarı). Uzman ajanlar: `etiket-frontend`, `etiket-video`, `etiket-model`,
  `etiket-egitim`, `etiket-kontrol`, `etiket-orkestra`. Kaynak: `.opencode/agents/`; `docs/gece-raporu/14-*.md`; `SONUÇ.md`.
- **BELGEDE** — Ücretsiz model raporları güvenilir olmayabilir (bkz. `04` S26); yönetici doğrulamadan aktarmaz.
- **Bu makinedeki durum (BELGEDE, 2026-11-25 taraması):** `C:\Users\talha\.codex\config.toml` içinde `kod`/`hizli`
  profili YOK; Codex ve OpenCode 2026-11-21/22'de yeni kurulmuş, bu projeye ait oturumları yok. Profiller eski makinedeydi.
  → **ÇIKARIM:** Codex önceliği (madde 2.2) geçerli bir tercih, ama bu makinede kullanmadan önce kurulum/oturum durumu
  kontrol edilmeli; yoksa durum rapora yazılır, profil ayarı kullanıcıya bırakılır.

## 4. Yetki sınırları

Var olan kurallar (atıf; ayrıntı ilgili dosyada):
- `claude.md` "Safety": kullanıcı dosyası silinmez, etiket/görüntü istenmeden değişmez, veri setinin üzerine yazılmaz.
- `AGENTS.md` §3 (eski "son madde"): gerçek veri klasörüne (`veri_klasoru.json`'daki yol) asla yazılmaz.
- `.opencode/ORKESTRA_REHBER.md` "Koruyucu sınırlar": git reset/clean, commit, push, kurulum/indirme, toplu
  biçimlendirme, bağımlılık güncelleme ve dosya silme ayrı açık onay ister.

2026-11-25'te kullanıcının koyduğu / yinelediği sınırlar (**KESİN**, OTURUM-1125):
- Kalıcı silme yok → `..\gereksiz\` altına taşı; taşımadan önce Git geri dönüş noktası.
- Git geçmişi değiştirilmez; izinsiz push yok. (Commit de açık istek olmadan yapılmaz — `.opencode` rehberiyle aynı yönde.)
- `D:\testt3` ve `D:\etiketleyici_deney_arsivi` salt okunur; yazma gereken test geçici kopyada.
- Uzun/maliyetli eğitim başlatılmaz; geçmiş deney gereksiz tekrarlanmaz.
- Görüntüler/araştırma verileri harici hizmetlere yüklenmez.
- İstenmedikçe: hata düzeltme yok, yeni özellik yok, çalışma mantığı değişikliği yok; emin olunmayan dosyaya dokunulmaz.
- Her alt ajanın yazma alanı açıkça tanımlanır (örnek: hafıza ajanı yalnız `hafiza/` ve kendi rapor dosyası).
- İnternet kotası sınırlı → büyük indirme yapılmaz (**BELGEDE**: `..\gece_2026-11-25\ILERLEME.md` "Başka indirme yapma (kota)").

## 5. İki çalışma kipi

| | Kullanıcı başındayken | Gece / kullanıcı yokken |
|---|---|---|
| Soru | Belirsizse 1–3 kısa soru (**BELGEDE**: `.opencode/ORKESTRA_REHBER.md` madde 2) | Soru sorulmaz, onay istenmez (**KESİN**, OTURUM-1125) |
| Onay | OpenCode akışında `İSTEĞİ ONAYLIYORUM` → `PLANI ONAYLIYORUM` (**BELGEDE**: aynı rehber) | Güvenli ve geri alınabilir iş yapılır; riskli/kapsam dışı iş yapılmaz, rapora yazılır (**KESİN**) |
| Çıktı | Kısa yanıt: değişen dosyalar, neden, test, kalan sorun (**BELGEDE**: `claude.md` "Response Format") | İlerleme dosyası + sabah raporu `GECE_RAPORU.md` (**KESİN**); karar gerektirenler ayrı liste (**BELGEDE**: `docs/gece-raporu/00-SABAH-OKU.md` §6) |
| Dal | — | Gece işi ayrı dalda/kopyada; master'a birleştirme kullanıcıya sorulur (**BELGEDE**: `00-SABAH-OKU.md` başı; `mdler/GECE_PLANLANAN.md`) |

İki kipin çelişmesi (rehberdeki zorunlu onay ↔ gece "soru sorma") bir çelişki olarak kaynak taramasında kayıtlıdır;
buradaki ayrım **ÇIKARIM**'dır, kullanıcı ayrıca teyit etmedi. 2026-11-25'te `.opencode/ORKESTRA_REHBER.md`'ye
"Çalışma kipi" bölümü eklendi ve `AGENTS.md` §3 bu tabloya atıf yapar; eski iki onaylı akış silinmedi, "normal oturum"
koşuluna bağlandı (kaynak: `..\..\gece_2026-11-25\ajan_raporlari\markdown_01_degisiklikler.md`).

## 6. Raporlama

- **KESİN** — Yapılanlar listelenir; işlem öncesi/sonrası test sonuçları karşılaştırılır. (OTURUM-1125)
- **KESİN** — Doğrulanan / tahmin ayrımı; dosya-satır kanıtı. (OTURUM-1125)
- **BELGEDE** — Test çalıştırılmadıysa "çalıştı" denmez; sayı ve kaynak uydurulmaz; fark küçükse "ayırt edilemedi".
  Kaynak: `claude.md` "Testing"; `.opencode/ORKESTRA_REHBER.md` madde 9; `mdler/al_literatur/GOREV_ORTAK.md`.
- **BELGEDE** — Rapor dili sade Türkçe; kullanıcının yapması gereken tek şey açıkça yazılır. Kaynak: `00-SABAH-OKU.md` §2.
- Rapor iskeleti (başlık sırası) tek yerde durur: `AGENTS.md` §7. Uzman ajanların yazma alanları: `AGENTS.md` §4 ve
  `.opencode/agents/<ad>.md` "Yazma alanı" satırı (alanlar klasör yapısından türetildi — **ÇIKARIM**, 2026-11-25).
- **BELGEDE** — Durum özeti dosyası kalıbı: `AKTIF_SORUNLAR.txt` (şu an çalışılan / açık sorunlar önem sırasıyla / karar /
  tamamlananlar) ve `PROGRESS.md` (aşama tablosu).

## 7. Token tasarrufu

Kurallar `AGENTS.md` §5'tedir; `claude.md` "Token Optimization" oraya atıf yapar (önce ara, yalnız ilgili aralığı oku, bütün projeyi
tarama, çıktıyı kısalt, kısa son yanıt). Ek notlar:
- **BELGEDE** — OpenCode'da otomatik sıkıştırma + budama açık (`opencode.json`).
- **BELGEDE** — Kullanım sınırı gerçek bir risk: 2026-11-06 gecesi Codex haftalık sınıra takıldı, ücretsiz OpenCode
  modellerinin çoğu doldu. Kaynak: `docs/gece-raporu/00-SABAH-OKU.md` §6 madde 7.
- **ÇIKARIM** — `mdler/al_literatur/*.log` dosyaları ~0,4–1 MB'tır; tamamı okunmaz, `rg` ile aranır. İçlerinde kullanıcı
  sözü yoktur (yalnız Claude'un Codex'e yazdığı görev cümlesi ve Codex çıktısı).
- **ÇIKARIM** — Her oturumda yalnız `hafiza/README.md` + `02-kullanici-tercihleri.md` okunur; diğerleri göreve göre.

## 8. Hafızayı güncelleme sorumluluğu

`README.md` "Güncelleme kuralları" geçerlidir. Özet: kullanıcı yeni bir tercih/karar söylediğinde orkestratör aynı
oturumda `02` ve `03`'e tarih + kaynak + etiketle ekler; eskiyi silmez, geçersiz kılar.
