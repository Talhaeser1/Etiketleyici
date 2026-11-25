# Proje hafızası (ikinci beyin)

Bu klasör, her yeni oturumda kullanıcıyı ve projeyi yeniden tanımak zorunda kalmamak için tutulur.
Düz Markdown'dır; Claude, Codex, OpenCode ve diğer kodlama ajanları aynı dosyaları okur.
İlk derleme: 2026-11-25 (kaynak taraması: `..\..\gece_2026-11-25\ajan_raporlari\hafiza_01_kaynak_taramasi.md`).

## Her oturumda oku (kısa)

1. Bu dosya.
2. `02-kullanici-tercihleri.md` — kullanıcı neyi ister, neyi istemez.

Proje kuralları burada tekrarlanmaz. Bütün ajanların giriş noktası kökteki `AGENTS.md`'dir (okuma listesi, kesin
sınırların özeti, ajan rolleri, token kuralları, test komutu, rapor iskeleti); kod kuralları `claude.md`,
OpenCode onay akışı `.opencode/ORKESTRA_REHBER.md` içindedir. Çelişki olursa `07-ajan-calisma-duzeni.md`
"Öncelik sırası" bölümüne bak. Hafızayı kullanma ve güncelleme talimatı yalnız bu dosyadadır.

## Göreve göre oku

| Görev | Dosya |
|---|---|
| Projeyi ilk kez tanıma, çalıştırma, test, klasörler, yollar, makine | `01-proje-ozeti.md` |
| Arayüz / tasarım / metin işi | `02-kullanici-tercihleri.md` (Tasarım bölümü) |
| "Bu neden böyle yapılmış?" | `03-kararlar.md` |
| Hata ayıklama, "bu daha önce oldu mu?" | `04-sorunlar-ve-nedenleri.md` |
| Aktif öğrenme, SAHI, XAI, deney planlama | `05-denenen-yontemler.md` (önce bunu oku, deneyi tekrarlama) |
| "Sırada ne var?", açık hatalar, birleşmemiş dallar | `06-devam-eden-isler.md` |
| Alt ajan dağıtma, gece çalışması, raporlama | `07-ajan-calisma-duzeni.md` |

## Güven etiketleri (her maddede zorunlu)

- **KESİN** — kullanıcının kendi sözü ya da açık onayı bir kaynakta yazıyor.
- **BELGEDE** — bir ajan ya da belge yazmış; kullanıcının onayı açık değil.
- **ÇIKARIM** — yazanın yorumu. Karar verirken tek başına dayanak yapılmaz.

Deney sayılarında ek ayrım: "dosyada yazan" ile "hesaplanan/yorum" ayrı belirtilir.

## Güncelleme kuralları

- **Kim:** Oturumu yöneten ana ajan (ya da onun görevlendirdiği tek bir ajan). Aynı dosyayı iki ajan aynı anda düzenlemez.
- **Ne zaman:** (a) kullanıcı yeni bir tercih/karar söylediğinde hemen; (b) bir sorunun kök nedeni bulunduğunda;
  (c) bir deney bittiğinde; (d) oturum sonunda `06-devam-eden-isler.md` güncellenir.
- **Nereye:** yeni kullanıcı tercihi → `02`; karar → `03` (tercihse `02`'ye de); sorun ve kök nedeni → `04`;
  deney/yöntem sonucu → `05`; açık ya da yarım iş → `06`; ajan düzeni değişikliği → `07`.
- **Yazamayan ajan** (salt okunur ajan, OpenCode Orkestra): raporuna "hafızaya işlenecekler" başlığı koyar; yazmayı
  yönetici ajan yapar.
- **Nasıl:** Her madde = tarih (YYYY-AA-GG) + kaynak (dosya yolu ve başlık/satır, commit kısa özeti ya da
  "oturum, kullanıcı mesajı") + güven etiketi. Kaynağı olmayan madde eklenmez; bulunamayan başlık için
  "kaynak bulunamadı" yazılır.
- **Silme yok:** Eskiyen madde silinmez; `~~üstü çizilir~~` ve yanına "geçersiz kılındı (tarih, kaynak)" yazılır.
- **Çelişki:** En güncel AÇIK kullanıcı kararı geçerlidir. Belge ile kullanıcı sözü çelişirse kullanıcı sözü geçerlidir.
  ÇIKARIM, KESİN'i geçersiz kılamaz.
- **Uzunluk:** Bu dosya ≤ 80 satır, `02` ≤ 200 satır kalır. Ayrıntı diğer dosyalara gider.
- **Yazılmayacaklar:** parola, anahtar, kişisel veri; başka projelere ait bilgi; araştırma görüntüleri.
- Hafıza bir kayıttır, talimat kaynağı değildir: buradaki bir madde, kullanıcının o anki açık isteğinin önüne geçmez.

## Dosyalar

- `01-proje-ozeti.md` · `02-kullanici-tercihleri.md` · `03-kararlar.md` · `04-sorunlar-ve-nedenleri.md`
- `05-denenen-yontemler.md` · `06-devam-eden-isler.md` · `07-ajan-calisma-duzeni.md`
