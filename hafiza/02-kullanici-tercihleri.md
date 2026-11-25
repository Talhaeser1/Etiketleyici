# 02 — Kullanıcı tercihleri

Son güncelleme: 2026-11-25. Her oturumda okunur; kısa tutulur (≤ 200 satır).
Etiketler: **KESİN** (kullanıcının sözü/açık onayı) · **BELGEDE** (ajan/belge yazmış) · **ÇIKARIM** (yorum).
"KESİN (belge)" = kullanıcının onayını/kararını bir belge açıkça bildiriyor, kendi cümlesi elimizde yok.
Kısaltmalar: `YAP` = `yapılıcak.md` (kullanıcının kendi yazdığı istek listesi, 2026-11-06 öncesi; commit `02be5a1`),
`OTURUM-1125` = 2026-11-25 Claude Code oturumu, kullanıcı mesajı.

## A. Onaylananlar / açıkça istenenler

1. **KESİN** — Ana hedef: 100 etiketten sonra alınacak 100 etiket "en verimli olanlar" olsun. (YAP satır 26, 34)
2. **KESİN** — Seçilen model her işte kullanılsın (kare tahmini, video etiketleme vb.). (YAP 16;
   `docs/BUG_HISTORY.md` "Seçilen model her yerde geçerli değildi" başlığındaki alıntı)
3. **KESİN** — Her düğme basılınca geri bildirim versin, "en azından renk değiştirsin"; çalışmayan düğme istenmiyor. (YAP 15)
4. **KESİN** — Her yöntem sitede örneklerle ve **etkileşimli** anlatılsın ("ben ne olduğunu ve nasıl çalıştığını bilmiyorum"). (YAP 20, 26, 30)
5. **KESİN** — Yeni özellik için üst menüye yeni sayfa eklemekten çekinme; ilk örnek "Kare Çıkarma" sayfası:
   kare çıkarmada kullanılan bütün algoritmalar etkileşimli gösterilsin. (YAP 20, 22)
6. **KESİN** — Geliştirme literatür üzerinden ilerlesin; nereden ne kullanıldıysa orada **kaynakça** verilsin. (YAP 30)
7. **KESİN** — XAI kullanılsın: model kare önerirken nereye ve hangi önceki etiketli karelere bakarak önerdiğini göstersin. (YAP 26)
8. **KESİN** — "mns kesinlikle olsun" yazılmış. (YAP 26) — **ÇIKARIM:** NMS kastediliyor; hangi ekranda/nasıl istendiği belirsiz, kaynak bulunamadı.
9. **KESİN** — "Çok profesyonel çalışalım ve eşi benzeri olmayan bir program olsun." (YAP 34)
10. **KESİN (belge)** — v5.7 tasarım sistemi (`frontend/tasarim.css` + `tasarim.js`) kullanıcı tarafından onaylandı. (`claude.md` "UI Rules")
11. **KESİN (belge)** — Refactor'da plandan sapmalar kullanıcı kararıdır: ayarlar `servisler/ayarlar.py`'de; döngüsüz import
    için bazı yardımcılar `config`/`test_seti`/`kuyruk`'ta. (kök `CHANGELOG.md` satır 22–24; `docs/ARCHITECTURE.md` satır 70, 74)
12. **KESİN** — Arkadaşlarla internet üzerinden ortak kullanım isteniyor. (OTURUM-1125)
13. **KESİN** — Ana klasör adı `etiketleyicianasürüm`; gereksizler `gereksiz` klasörüne. (OTURUM-1125)
14. **BELGEDE** — "Kullanıcının seçimi her yerde geçerli olsun istendi": sınıf listesi uymayan model engellenmez, uyarı gösterilir.
    (`docs/KNOWN_ISSUES.md` "Paket 3 sırasında kalanlar")
15. **BELGEDE** — Gece 2026-11-06 çıktıları (Kare Çıkarma, AL Laboratuvarı, "Bu kareyi neden önerdim?", ısı haritası,
    kuyruk yöntem düğmeleri) master'a alındı. Kullanıcının bunları beğendiğine dair açık ifade: kaynak bulunamadı.

## B. Reddedilenler / istenmeyenler

1. **KESİN** — Tepki vermeyen düğme. (YAP 15)
2. **KESİN** — Kalıcı dosya silme: hiçbir dosya kalıcı silinmez, `gereksiz`'e taşınır. (OTURUM-1125)
3. **KESİN** — İstenmeden: mevcut hatayı kendiliğinden düzeltme, yeni özellik ekleme, çalışma mantığını değiştirme. (OTURUM-1125)
4. **KESİN** — Git geçmişini değiştirme, izinsiz push. (OTURUM-1125)
5. **KESİN** — `D:\testt3` orijinaline yazma; yazma gereken test geçici kopyada yapılır. (OTURUM-1125; `AGENTS.md` son madde)
6. **KESİN** — Uzun/maliyetli eğitim başlatma; geçmiş deneyleri gereksiz tekrarlama. (OTURUM-1125)
7. **KESİN** — Görüntüleri/araştırma verilerini harici hizmetlere yükleme. (OTURUM-1125)
8. **KESİN** — Tüm görüntüleri herkese gönderme (kota sınırlı, araştırma sürüyor). (OTURUM-1125)
9. **KESİN** — CVAT / Label Studio / Roboflow'u **kopyalama** (referans alınabilir). (OTURUM-1125)
10. **BELGEDE** — Arayüz metinlerinde drone'a özgü örnek ("drone hızlı dönerken" vb.). (`claude.md` "UI Rules"; commit `890230b` 2026-11-06)
11. **BELGEDE** — Model çıktısını yalnız ham kutu sayısıyla göstermek; etiketle karşılaştırma (doğru/yanlış/kaçırılan)
    ve hangi modelin ürettiği de gösterilmeli. (`claude.md` "UI Rules"; commit `890230b`)
12. **BELGEDE** — 2026-11-07 12:20'de çalışan her şey kullanıcı isteğiyle durduruldu (tam deney 27 eğitimin 5'indeydi).
    (`mdler/GECE_PLANLANAN.md` satır 3) — **ÇIKARIM:** gündüz bilgisayarı meşgul eden uzun işler istenmiyor.
13. **BELGEDE** — "Tam deney (8 saat) şimdilik hayır" (`AKTIF_SORUNLAR.txt` "KARAR", 2026-11-07). Sonradan gece deneyi
    planlandı (`mdler/GECE_PLANLANAN.md`); **güncel durum:** B6 geçerli (uzun eğitim başlatılmaz).
14. **BELGEDE** — Silinmiş sayfalar geri getirilmez: `modeller.html` (`/modeller` → `/model`), `rehber.html`. (`docs/notlar/README.md` "Dikkat")
15. **BELGEDE** — Sahte güven/sayı/kaynak uydurma. (`claude.md` "Active Learning Rules"; `mdler/al_literatur/GOREV_ORTAK.md` "Kurallar")
16. **BELGEDE** — Kullanıcı `best.pt` silme düğmesini kapalı bölümün içinde bulamadı; düğme görünür yere taşındı.
    (`docs/CHANGELOG.md` "Paket 3") — **ÇIKARIM:** önemli eylemler kapalı `<details>` içine gizlenmemeli.

## C. Tasarım ve arayüz

1. **KESİN (belge)** — Onaylı tasarım sistemi v5.7: yeni arayüz onun belirteç ve bileşenleriyle (`.blok`, `.olcu`, `.ray`,
   `.bos-durum`) kurulur; yeni satır içi stil eklenmez. (`claude.md` "UI Rules")
2. **BELGEDE** — Element `id`'leri sabit kalır (JS ve testler bağlı). Etiketleme ekranı düzeni istenmedikçe değişmez;
   yalnız istenen alan iyileştirilir. (`claude.md` "UI Rules")
3. **BELGEDE** — Metinler sade Türkçe, genel (herhangi bir video/veri seti), MYO öğrencisi düzeyinde. (`claude.md` "UI Rules")
4. **KESİN** — Arayüz güzelleştirme işinde UI/UX skill'i kullanılsın. (YAP 20)
5. **BELGEDE** — Temalar (v5.12, 2026-10-28): AI Studio Pro (varsayılan), Classic Dark, Spatial, Mission Control.
   Tema yalnız renk/yüzey/yazıyı değiştirir; menü konumu ayrı seçim: Üstte (varsayılan) / Solda. Tercih tarayıcıda saklanır.
   (`docs/CHANGELOG.md` "v5.12", "v5.12.1"). Kullanıcının hangi temayı tercih ettiği: kaynak bulunamadı.
   - ~~5 tema (default/glass/neo/cyber/material)~~ — geçersiz kılındı (v5.7, 2026-10-27, `docs/CHANGELOG.md`); dosyaları
     `frontend/themes/` altında duruyor ve şimdilik yerinde kalacak (**KESİN**, OTURUM-1125, "B grubu").
   - ~~Tek tasarım + açık/koyu/sistem modu (v5.7)~~ — geçersiz kılındı (v5.12, dört tema).
6. **BELGEDE** — Yazı tipleri yerel paketli: IBM Plex Sans, Space Grotesk; Google Fonts yüklenmez. (`docs/CHANGELOG.md` "v5.7"; `frontend/fonts/`)
   - ~~Barlow (v4.7)~~ — geçersiz kılındı (v5.7).
7. **BELGEDE** — Etiketleme tuvali daraltılmaz: sol menü Etiketleme sekmesinde açılmaz (1440 px'te tuval 890 px).
   (`docs/BUG_HISTORY.md` "v5.12 — AI Studio Pro sol menüsü...")
8. **BELGEDE** — Öneri listesinde sayı yerine 5 kademeli yıldız + "neden gösteriliyor" paneli. (`OKUBENI.md` "v3.8 Faz 2")
9. **BELGEDE** — Düğme geri bildirimi kalıbı: tıklanınca renk + "Yenileniyor…", bitince "Güncellendi · saat" / "Zaten güncel",
   hata kırmızı; ortak yardımcı `dugmeIsle` (`frontend/ortak-dugme.js`). (`docs/gece-raporu/00-SABAH-OKU.md` §2)
10. **BELGEDE** — Makale sitesi dili: 3 yazı ağırlığı (400/500/600), 4/8 px boşluk ızgarası, tek vurgu rengi, en küçük
    yazı 12 px, 44 px dokunma hedefi, açık/koyu aynı belirteçler; çevrimdışı (CDN/fetch yok). (`docs/makale-sitesi/README.md` "Kurallar")
11. **KESİN** — Tasarım değerlendirmesinde CVAT / Label Studio / Roboflow referans alınabilir, kopyalanmaz;
    tasarım taslakları ana uygulamadan ayrı tutulur. (OTURUM-1125)
12. **BELGEDE** — Açıklama panelleri "modelin gerekçesi" diye yanlış okunmasın: başlık "Modelin gözünde en çok benzeyen
    etiketli kareler"; "bakarak karar verdi" ifadesi yasak, testle kilitli. (`docs/gece-raporu/08-...md` §4; `testler/README.md` `test_g2_neden_panel.py`)

## D. Kodlama ve geliştirme

1. **BELGEDE** — Var olanı iyileştir, çalışan özelliği yeniden yazma; küçük değişiklik; var olan kodu yeniden kullan;
   geriye uyum. (`claude.md` "Project Goal", "Development Rules")
2. **BELGEDE** — Belge işin parçasıdır: hata → `docs/BUG_HISTORY.md`, özellik → `FEATURES.md`, davranış → `CHANGELOG.md`,
   bilinen sorun → `KNOWN_ISSUES.md`, gelecek iş → `TODO.md`, mimari → `ARCHITECTURE.md`, test → `TESTING.md`. (`claude.md` "Documentation Rules")
3. **BELGEDE** — Hata ayıklama: kök nedeni bul, hatayı gizleme, geçici yama yapma, nedenini açıkla. (`claude.md` "Debug Rules")
4. **BELGEDE** — Asla bozulmayacaklar: görüntü/etiket yükleme, etiket kaydetme, geri al/yinele, video önizleme, YOLO dışa
   aktarma, veri seti yöneticisi, eğitim, SAHI, aktif öğrenme, XAI. (`claude.md` "Things that must NEVER break")
5. **BELGEDE** — Güvenlik: kullanıcı dosyasını silme; istenmedikçe etiket/görüntü değiştirme; veri setinin üzerine yazma.
   Video önizleme asla etiket yazmaz, YOLO çalıştırmaz. (`claude.md` "Safety", "Video Preview Rules")
6. **KESİN** — Düzenleme/taşıma öncesi Git geri dönüş noktası; emin olunmayan dosyaya dokunma. (OTURUM-1125)
7. **KESİN** — İşlem öncesi ve sonrası testler çalıştırılıp karşılaştırılır; yapılanlar listelenir. (OTURUM-1125)
8. **BELGEDE** — Test etmeden "başarılı" deme; önce ilgili testler, tam takım iş bitince. (`claude.md` "Testing"; `AGENTS.md`)
9. **BELGEDE** — Mevcut "aktif" ve "rastgele" seçim davranışı değişmez; yeni yöntemler ek seçenek olarak gelir (anlık
   görüntü testiyle korunur). (`docs/literatur/99-karar.md` §1 sonu; `docs/gece-raporu/07-...md` §1)
10. **BELGEDE** — Deney/ölçüm dürüstlüğü: fark tekrarlar arası oynamadan küçükse "ayırt edilemedi" yazılır, "kazandı"
    denmez; sayı yalnız doğrulanmış kaynaktan. (`docs/literatur/ozgun-yontemler.md` "Ortak deney notu")
11. **KESİN** — Deney dalındaki 4 commit, `al_turnuva/` ve model dosyaları korunur; `mdler/al_literatur/*.log` şimdilik yerinde. (OTURUM-1125)

## E. Çalışma biçimi ve iletişim

1. **KESİN** — Türkçe yazar, Türkçe yanıt ister. (OTURUM-1125)
2. **KESİN** — "Ne yaparsan yap işlerini uygun ajanlara böl." (YAP 1)
3. **KESİN** — "Önceliğin Codex kullanmak." (YAP 3) — Bu makinede Codex/OpenCode yeni kurulmuş, proje oturumu yok
   (bkz. kaynak taraması); uygulanabilirliği oturum başında kontrol edilmeli (**ÇIKARIM**).
4. **KESİN** — Her çıktıdan sonra anlaşılır, numaralı (1, 2, 3, 4 …) özet `.md` yaz. (YAP 5)
5. **KESİN** — Araştırma düzeni: bir ajan literatürü bulsun; bulunan makale sayısı kadar ajan onları tarasın; sonuç bir
   kodlama ajanına gitsin, onun da alt ajanları olsun. (YAP 34–35)
6. **KESİN** — OpenCode ile sayfa defalarca denensin (tuşlar, veri setleri, SAHI); en sonda rapor verilsin. (YAP 38)
7. **KESİN** — Gece çalışması: soru sorma, onay isteme; güvenli ve geri alınabilir işi yap, riskliyi yapma ve rapora yaz;
   ilerlemeyi düzenli dosyaya yaz; sabah raporu `GECE_RAPORU.md`. (OTURUM-1125)
8. **KESİN** — Doğrulanan sonuç ile tahmin ayrılır; bulgu dosya/satır kanıtıyla verilir ve bağımsız ajana doğrulatılır. (OTURUM-1125)
9. **BELGEDE** — Kullanıcı kısa/dağınık ve yazım hatalı yazabilir; istek varsayımla genişletilmez, belirsizse netleştirilir
   (gündüz). (`.opencode/agents/etiket-orkestra.md` satır 24; `.opencode/ORKESTRA_REHBER.md` madde 2)
10. **BELGEDE** — Yanıt kısa: değişen dosyalar, neden, testler, kalan sorunlar; istenmedikçe uzun rapor yok.
    (`claude.md` "Response Format"; `AGENTS.md`)
11. **ÇIKARIM** — Kullanıcı sonuçları sade dille ve "senin yapacağın tek şey" netliğinde ister; karar gerektiren
    noktalar ayrı listelenmeli (sabah raporu kalıbı: `docs/gece-raporu/00-SABAH-OKU.md` §2, §6).

Ajan iş bölümü ve yetki sınırlarının ayrıntısı: `07-ajan-calisma-duzeni.md`.
