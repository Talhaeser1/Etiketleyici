# Gece planlanan işler (2026-11-07 akşamı başlatılacak)

Durum: 12:20'de kullanıcı isteğiyle her şey durduruldu. Tam deney 27 eğitimin 5'indeydi; deney kaldığı yerden devam edemiyor, akşam **baştan** başlayacak.

## Hazır olanlar (kopyada, master'a dokunulmadı)
Kopya klasör: `Surumler/etiketleyici_v5_15/etiketleyici_deney_20261107` — dal `deney-2026-11-07`

| Commit | İş | Test |
|---|---|---|
| f47e18d | 3 özgün yöntem: DKS, ÖTS, OSS (yalnız deneyde, arayüzde yok) | 424 geçti |
| aa282cc | DINOv2 kuruldu (`transformers`), "Çeşitli seç" açıldı, `tipik_dino` deney kolu | 427 geçti |
| a09c42b | TracIn etki tahmini (varsayılan KAPALI) | 436 geçti |

Deney donmuş kopyadan çalışır: `Surumler/etiketleyici_v5_15/etiketleyici_deney_calistir` (aa282cc).

## Akşam yapılacak (sırayla, otomatik)
0. **D6 — deneyi güvenilir yap (~30 dk, Codex)**: "rastgeleden iyi diyemiyoruz" sorununun 3 olası nedeni için:
   - Benzer kareler → `--tekil`: havuzdaki neredeyse aynı kareleri (dHash) teke indirir.
   - Zayıf model → `--tur`: 100+100+100… çok turlu seçim, öğrenme eğrisi.
   - Küçük sınav seti/gürültü → her yöntem için rastgeleye **eşli fark**, kaç tekrarda kazandı (ör. 3/3), %95 güven aralığı.
   - Yeni ön ayar `gece` (9 yöntem, 3 tekrar, 25 epoch, tekil açık).
1. **Gece deneyi** (~9 saat, ekran kartı): 9 yöntem × 3 tekrar = 27 eğitim, her biri 25 tur.
   - Yöntemler: rastgele, aktif, tipik, kapsama, ppal, dks, ots, oss, tipik_dino.
   - Düzen: 968 etiketli kare kopyalanır → 152 kare (ayrı video `test1`) sınav → havuz (tekil) →
     100 rastgele kare etiketiyle başla → yöntem 100 kare seçer → etiketleri kopyadan gelir → 200 kareyle eğit → sınavda puanla.
   - Veri: `%TEMP%/abdul_deney_veri` (yalnız okunur), çıktı: `%TEMP%/abdul_deney_cikti/gece`.
2. **Rapor (D5)**: Codex `docs/gece-raporu/16-tam-deney-ve-yeni-yontemler.md` yazar — her yöntemin puanı, eşli fark, güven aralığı, öneri.
3. **Analist ajanı (D7), hepsi bittikten sonra**: sonuçlara bakıp "neden rastgeleyi geçemedi / geçti" sorusuna kanıtlı cevap arar
   (`%TEMP%/gece2/analiz/tur_N.md`). Gerekirse kendi bir takip deneyi tasarlar ve **eğitime yeniden sokar** (ör. çok turlu, daha çok tekrar).
   En fazla 4 tur; ertesi gün 12:00'de durur. Kod değiştiremez, yalnız deney çalıştırır.
4. **Sabah (Claude)**: testleri çalıştır, rapordaki sayıları `sonuc.json` ile karşılaştır, TracIn'i kendim incele (denetçi raporu internet kesintisinde yazılamadı), master'a birleştirme kararını kullanıcıya sor.

## Başlatma
Claude'a "gece planını başlat" demen yeterli. Elle başlatmak için (Git Bash):
```bash
cd "C:/Users/TALHAE~1/AppData/Local/Temp/gece2" && nohup bash kuyruk5.sh > kuyruk5.out 2>&1 &
```
Durum: `%TEMP%/gece2/durum.txt`. Bilgisayar ve uyku modu kapalı kalmalı (ekran kapanabilir).

## İnternet bekçisi
`%TEMP%/gece2/internet_bekci.ps1` — her 20 sn bağlantıyı dener; kesikse kayıtlı ağlara sırayla bağlanır: 534 → 426 → KAT-4. Şifre içermez. Log: `%TEMP%/gece2/internet.log`. Bilgisayar yeniden başlarsa tekrar başlatılmalı.
Not: Deneyin kendisi internetsiz çalışır; internet yalnız Codex/OpenCode ajanları (rapor) için gerekli.
