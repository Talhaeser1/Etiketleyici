# 03 — Karar günlüğü

Son güncelleme: 2026-11-25. En yeni üstte. Etiketler: KESİN / BELGEDE / ÇIKARIM (bkz. `README.md`).
"KESİN (belge)" = kullanıcı kararı olduğu belgede açıkça yazıyor. `OTURUM-1125` = 2026-11-25 Claude Code oturumu, kullanıcı mesajı.

## 2026-11-25 — Düzenleme gecesi

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-1125-1 | Ana klasör adı `etiketleyicianasürüm` (yapıldı; eski ad `etiketleyici_v5_11_claude - Kopya`). | KESİN | OTURUM-1125; `..\gece_2026-11-25\ILERLEME.md` |
| K-1125-2 | Gereksiz dosyalar silinmez, üst klasördeki `gereksiz\` altına taşınır; hiçbir dosya kalıcı silinmez. | KESİN | OTURUM-1125 |
| K-1125-3 | Taşıma/yeniden düzenleme öncesi Git geri dönüş noktası (etiketler `geri-donus-20261125-*`, ayrıca `yedek_git_disi_20261125\`). | KESİN | OTURUM-1125; `ILERLEME.md` |
| K-1125-4 | Emin olunmayan dosyaya dokunulmaz; çalışma mantığı değişmez; mevcut hata kendiliğinden düzeltilmez; istenmedikçe yeni özellik yok. | KESİN | OTURUM-1125 |
| K-1125-5 | Deney dalındaki 4 commit, `al_turnuva/`, model dosyaları korunur. `frontend/themes/` ve `mdler/al_literatur/*.log` ("B grubu") şimdilik yerinde. | KESİN | OTURUM-1125 |
| K-1125-6 | Test bağımlılıkları ayrı sanal ortamda (`..\.venv-test`); işlem öncesi/sonrası test karşılaştırması. | KESİN | OTURUM-1125 |
| K-1125-7 | Git geçmişi değişmez, izinsiz push yok. `D:\testt3` orijinali değişmez. Uzun eğitim başlatılmaz. Veriler harici hizmete yüklenmez. | KESİN | OTURUM-1125 |
| K-1125-8 | Önemli mimari değişiklik uygulanmaz, öneri olarak raporlanır. | KESİN | OTURUM-1125 |
| K-1125-9 | Kalıcı proje hafızası depo içinde düz Markdown (`hafiza/`), araçtan bağımsız. | KESİN | OTURUM-1125 (bu görevin tanımı) |

## 2026-11-09 / 11-10 — Turnuva ve Atlas (kaydedilmemiş çalışma)

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-1109-1 | Seçim yöntemleri uygulamadan bağımsız bir "turnuva"da, önce hazır veri setlerinde (VOC2007, COCO) sınanacak: makalede fark çıkan yerde bizde de çıkarsa kod doğru, bizim veride fark çıkmaması verinin yapısındandır. | BELGEDE (plan "onay bekliyor" diyor; kullanıcı onayı için kaynak bulunamadı) | `mdler/AL_TURNUVA_PLANI.md` §1, başlık |
| K-1109-2 | Plan 35 yöntemden 50 yönteme genişletildi; 2026-11-07 taslağının yerini aldı. | BELGEDE | `mdler/AL_TURNUVA_50_YONTEM.md` başı |
| K-1109-3 | Deney protokolü: 5 eşli tekrar, her tur aynı başlangıç ağırlığından sıfırdan eğitim, mAP50-95 ana ölçü, eşli fark + bootstrap %95 GA + Wilcoxon + Holm, sınav sahneye göre ayrılır, bütçe hem foto hem kutu sayısıyla. | BELGEDE | `mdler/AL_TURNUVA_50_YONTEM.md` §3 |
| K-1109-4 | YOLO'nun yapısını değiştiren yöntemler (MI-AOD, Learning Loss, ALMDN, HUALE, EDL) turnuvaya alınmaz. | BELGEDE | aynı belge §6 madde 4 |
| K-1109-5 | Sahte etiket yalnız deneyde kullanılır; uygulamada kullanıcı onayı olmadan etikete yazılmaz. | BELGEDE | aynı belge §4 |
| K-1109-6 | Öneri: hedefi "100 kareyle %70→%90" yerine "aynı mAP'e yüzde kaç daha az etiketle" diye çerçevele. | BELGEDE (öneri; karar değil) | aynı belge §6 madde 2 |
| K-1110-1 | Makale sitesi tek kaynaktan üretilir; `build.py` hem bağımsız siteyi hem `/al-lab` içindeki Atlas kopyasını yazar. | BELGEDE | `docs/CHANGELOG.md` "2026-11-10" |

## 2026-11-07 — Gece sonu ve deney dalı

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-1107-1 | "Tam deney (8 saat) şimdilik hayır." | BELGEDE | `AKTIF_SORUNLAR.txt` "3) KARAR" |
| K-1107-2 | "DINOv2 kurulmadı." → ~~geçerli~~ geçersiz kılındı aynı gün: deney dalında D2 ile kuruldu (`aa282cc`); master'da hâlâ yok. | BELGEDE | `AKTIF_SORUNLAR.txt`; `mdler/GECE_PLANLANAN.md` tablo |
| K-1107-3 | 3 özgün yöntemden TracIn (G6) denenecek. Deney dalında D3 ile eklendi, varsayılan KAPALI. | BELGEDE | `AKTIF_SORUNLAR.txt`; commit `a09c42b` |
| K-1107-4 | Deney işleri master'a değil kopyada/ayrı dalda (`deney-2026-11-07`) yapılır; master'a birleştirme kullanıcıya sorulur. | BELGEDE | `mdler/GECE_PLANLANAN.md` §"Akşam yapılacak" madde 4; `mdler/AL_TURNUVA_PLANI.md` §8 |
| K-1107-5 | 12:20'de her şey kullanıcı isteğiyle durduruldu; gece deneyi akşam baştan başlayacaktı. Başlatıldığına dair kayıt: kaynak bulunamadı. | BELGEDE | `mdler/GECE_PLANLANAN.md` satır 3 |
| K-1107-6 | Isı haritası varsayılan maske sayısı 500 → 200. | BELGEDE | commit `9047d85`; `AKTIF_SORUNLAR.txt` "BILGI" |
| K-1107-7 | SAHI, tam kareyle (640) eğitilmiş modelde kullanılmamalı; açıklamalar ölçüme göre düzeltildi. | BELGEDE | `docs/gece-raporu/11-sahi-dogruluk.md` §5; commit `4957844` |

## 2026-11-06 — Gece çalışması (dal `gece-2026-11-06`, master'a alındı)

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-1106-1 | Tek çıkarım fonksiyonu: etiket önerisi, video, kare seçimi ve SAHI aynı tahmin yolunu kullanır. | BELGEDE | commit `b9af2b1`; `docs/gece-raporu/00-SABAH-OKU.md` §1 |
| K-1106-2 | Pipeline'da eğitilen model kendiliğinden kütüphaneye girer; sınıflar ADLA eşlenir (indeksle değil); hiç eşleşme yoksa video işi başlamaz. | BELGEDE | `docs/BUG_HISTORY.md` "A1" |
| K-1106-3 | Üç yeni seçim yöntemi (tipik/TypiClust, kapsama/ProbCover, ppal/PPAL-DCUS) eklenir; hangisi iyi diye tahmin edilmez, ölçülür. Mevcut "aktif"/"rastgele" değişmez. | BELGEDE | `docs/literatur/99-karar.md` §1 |
| K-1106-4 | Deney sınav seti ayrı videodan (`test1`, 152 kare) seçilir (sızıntı olmasın). | BELGEDE | `docs/gece-raporu/07-...md` §4 |
| K-1106-5 | "Neden önerdim?" paneli ve ısı haritası yalnız yöneticiye açık; uçlar `ETIKETCI_UCLARI`'na eklenmedi. | BELGEDE | `docs/gece-raporu/08-...md` §4 |
| K-1106-6 | Arayüz metinleri genel olsun (drone örneği yok); demolar etiketle karşılaştırma ve model adını göstersin (`claude.md`'ye kural olarak eklendi). | BELGEDE | commit `890230b` |
| K-1106-7 | Ajan token kuralları `AGENTS.md`'de; OpenCode `compaction.prune` açık. | BELGEDE | commit `dc38a89`; `opencode.json` |
| K-1106-8 | Gerçek veri klasörüne yazılmaz; bütün denemeler geçici kopyada. | BELGEDE (2026-11-25'te KESİN olarak yinelendi) | `docs/gece-raporu/00-SABAH-OKU.md` başı |

## 2026-10-28 … 2026-11-06 — v5.10 – v5.15

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-V515-1 | Tek klasör düzeni: resim + etiket aynı klasörde, çalışma `<ad>_calisma`; eğitim kayıtları kalıcı. | BELGEDE | `docs/CHANGELOG.md` "v5.15 — Tek klasör düzeni" |
| K-P3-1 | "Tek best.pt": kullanıcının seçtiği aktif model koşulsuz kullanılır; uyumluluk araması yalnız hiç seçim yokken. Sınıf uyuşmazlığı engel değil, görünür uyarı. | BELGEDE ("kullanıcının seçimi her yerde geçerli olsun istendi") | `docs/CHANGELOG.md` "Paket 3"; `docs/KNOWN_ISSUES.md` "Paket 3..." |
| K-P1-1 | Tek aktif model kaydı `<çalışma>/aktif_model.json`; tek model seçici; yalnız diskte var olan modeller listelenir. | BELGEDE | `docs/CHANGELOG.md` "Paket 1" |
| K-V513-1 | Ölçüm turları ("Eğitmeden etiket öner") eğitim sayılmaz; her model açık `tam_kare` alanı taşır. | BELGEDE | `docs/BUG_HISTORY.md` "Seçili tam kare model..." |
| K-V514-1 | Video etiketleme tek yerde toplandı; takip önizleme sayfası kaldırıldı. | BELGEDE | `docs/CHANGELOG.md` "v5.14"; `docs/BUG_HISTORY.md` "/api/surum" |
| K-V512-1 | Dört tema; tema ile menü konumu ayrı ayar; backend değişmedi. | BELGEDE | `docs/CHANGELOG.md` "v5.12", "v5.12.1" |

## 2026-10-28 / 10-29 — Katmanlı yapıya geçiş (refactor Adım 0–8)

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-RF-1 | Davranış, URL'ler ve arayüz değişmeden katmanlı yapı: `api → servisler → depolama → utils`, `cekirdek` ortak. | BELGEDE | kök `CHANGELOG.md` "Katmanlı yapıya geçiş" |
| K-RF-2 | Giriş noktası `run.py`; `app.py` geriye uyum için kısa başlatıcı. `static/` → `frontend/` (adres `/static/...` aynı). | BELGEDE | kök `CHANGELOG.md` Adım 1, Adım 6 |
| K-RF-3 | Blueprint'lere `url_prefix` verilmez; endpoint adı `<blueprint>.<ad>`. | BELGEDE | `claude.md` "Project Structure" |
| K-RF-4 | Plandan sapmalar: ayarlar `servisler/ayarlar.py`; `COKME_KODLARI` config'te; `basarili_turlar` test_seti'nde; `model_etiket_kokleri`/`oneri_kutulari` kuyruk'ta. | KESİN (belge) | kök `CHANGELOG.md` satır 22–24 |
| K-RF-5 | Refactor'da bulunan ama önceden var olan hatalara dokunulmadı; `KNOWN_ISSUES`'a yazıldı. | BELGEDE | kök `CHANGELOG.md` satır 26–28 |
| K-RF-6 | Gerçek veride 2 epoch'luk manuel pipeline testi refactor'da çalıştırılmadı. | KESİN (belge) | `testler/README.md` satır 57 |

## 2026-10-27 ve öncesi

| # | Karar | Etiket | Kaynak |
|---|---|---|---|
| K-V57-1 | v5.7 tasarım sistemi; yazı tipleri yerel; 5 tema yerine tek tasarım (sonra v5.12 ile geçersiz kılındı). | KESİN (belge: onay) | `claude.md` "UI Rules"; `docs/CHANGELOG.md` "v5.7" |
| K-V46-1 | Video önizleme / "Videoda göster" etikete ve veri setine yazmaz, YOLO çalıştırmaz (üç ayrı kilit, testle doğrulanır). | BELGEDE | `OKUBENI.md` "v4.6", "v4.6.2"; `claude.md` "Video Preview Rules" |
| K-V40-1 | Etiketçi modu: yalnız 127.0.0.1 yönetici; arkadaşlar Cloudflare tüneliyle, kişiye özel link; inceleme kuyruğu ya da doğrudan kayıt yetkisi; test/tampon kareleri yalnız yöneticide. | BELGEDE | `OKUBENI.md` "v4.0" |
| K-V39-1 | Kararlar ham değil kalibre güvenle verilir (sıcaklık, yetmezse Platt). | BELGEDE | `OKUBENI.md` "v3.9" |
| K-GEN-1 | M (model etiketli) kareler kullanıcı D ile onaylayana kadar eğitime girmez; test/tampon/denetim kareleri model tarafından etiketlenmez. | BELGEDE | `OKUBENI.md` "Etiketleyeyim mi?" |
| K-GEN-2 | Test seti ilk başarılı turdan sonra kilitlenir; her test karesinin ±10 karesi tampondur. | BELGEDE | `OKUBENI.md` "Test seti nasıl seçilir" |

## Çelişen / süresi dolan kararlar

- "Tam deney şimdilik hayır" (K-1107-1) ↔ aynı gün akşamına gece deneyi planı (`mdler/GECE_PLANLANAN.md`) ↔ 2026-11-25
  "uzun eğitim başlatılmaz" (K-1125-7). **Geçerli olan:** K-1125-7 (en güncel açık kullanıcı kararı).
- `.opencode/ORKESTRA_REHBER.md` iki onay ifadesi ve netleştirme sorusu ister ↔ 2026-11-25 gece kuralı "soru sorma, onay isteme".
  **ÇIKARIM:** gece/kullanıcı yokken K-1125 kuralları, kullanıcı başındayken rehberdeki onay akışı uygulanır
  (ayrıntı `07-ajan-calisma-duzeni.md`).
