# 09 — Aktif Öğrenme Laboratuvarı (G5)

## 1. Ne yapıldı
- Yeni sayfa **`/al-lab`**, üst menüde **"AL Laboratuvarı"**. Hedef kitle meslek yüksekokulu öğrencisi; terimler ilk
  geçtikleri yerde bir cümleyle açıklanır.
- **5 dakikada aktif öğrenme:** 5 kısa paragraf (aktif öğrenme nedir, belirsizlik, çeşitlilik/tipiklik, soğuk başlangıç,
  neden ölçüyoruz), döngü şeması (satır içi SVG) ve 4 terimlik sözlük.
- **Yöntem tezgâhı** (sayfanın tek "akılda kalan" öğesi): 400 noktalık tohumlu sentetik bulut ("örnek veri" diye yazıyor),
  20'si etiketli; 100 → 100 durumunun küçültülmüş taklidi. Altı sekme, aynı veri:
  - Rastgele (taban), Belirsizlik (güven kaydırıcısı + güven çubuğu + entropi eğrisi; bulutta kararsızlık renk koyuluğu;
    seçilenlerin tek bölgeye yığıldığı görülür), Core-Set ("Bir sonraki kareyi seç", "Bütçeyi doldur", "Baştan başla";
    son seçilenden en yakın merkeze çizgi ve kesik daire; "etiketlileri başlangıç say" anahtarı kapalıyken uygulamadaki
    `k_merkez_sec` gibi rastgele kareden başlar), TypiClust (k kaydırıcısı; grup zarfları; etiketli gruplar kesikli ve atlanır;
    nokta boyu = tipiklik), ProbCover (δ kaydırıcısı; şemsiye daireleri; örtme % ve saflık %), PPAL-DCUS (havuz oranı
    kaydırıcısı; aday havuzu mavi; havuzdan tohumlu kura).
  - Ortak bütçe kaydırıcısı ve "Tohumu değiştir". Oyuncak kurallar uygulamadakileri taklit eder (ör. TypiClust'ın grup sırası
    `_tipik_sec` ile aynı: küçük grup sonda, etiketlisi az olan önce, büyük önce).
  - Her kartta: uygulamadaki dosya/fonksiyon, ayar adı (`secim: tipik`, `kapsama_derece: 20`, `ppal_havuz: 4` …), kaynak çapası.
- **100 → 100 deneyi:** önce `frontend/sayfalar/al-lab-sonuc.json` (varsa), yoksa `GET /api/deney/durum` → `GET /api/deney/<id>/sonuc`.
  Kol başına tekrar noktaları, ortalama ± std, rastgele ortalaması çizgisi (SVG, dış kütüphane yok); tabloda eşli fark ve
  `ozetle()`'nin yorumu aynen ("ayırt edilemedi"). Dürüstlük cümlesi: hiçbir yöntem rastgeleyi açıkça geçemediyse bunu yazar;
  deney bitmediyse ya da tekrar < 3 ise uyarır. Sonuç yoksa `.bos-durum` + `scripts/al_deney_calistir.py` komutu.
- **Kaynaklar:** 7 kaynak, hepsi `docs/literatur/00-liste.md`'deki doğrulanmış bağlantılar.
- Yan düzeltme: index.html sekme çubuğundaki bir bağlantı, sayfanın sekme işleyicisi yüzünden önce Etiketleme'ye geçip adresi
  `?tab=etiketleme` yapıyordu (geri tuşu yanlış sekmeye döner). `tasarim.js` artık `a.sekme[href]`'ten bu işleyiciyi kaldırıyor.

## 2. Hangi dosyalar değişti
- Yeni: `frontend/sayfalar/al-lab.html`, `al-lab.js`, `al-lab.css`, `frontend/sayfalar/README.md`, `testler/test_g5_al_lab.py`,
  bu rapor, `docs/gece-raporu/ekran/g5-*.png`.
- Değişen: `backend/api/sayfalar.py` (`GET /al-lab`), `frontend/ortak.js` (menü öğesi, yol tabanlı bağlantı),
  `frontend/index.html` (yalnız `#anaSekmeler`'e tek `<a>`), `frontend/tasarim.js` (a[href] sekme işleyicisi),
  `frontend/temalar.css` (sol menü simgesi), `frontend/README.md`, `backend/api/README.md`, `docs/CHANGELOG.md`,
  `docs/FEATURES.md`, `docs/TESTING.md`, `docs/KNOWN_ISSUES.md`, `docs/TODO.md`, `docs/gece-raporu/README.md`.

## 3. Nasıl denendi ve sonuç
- `python -m pytest testler/test_g5_al_lab.py -q` → 11 geçti. Tam takım (kökte yolov8n.pt ile): **377 geçti, 1 atlandı** (sklearn yok).
- Playwright, `python run.py --images .../abdul_test_veri --port 5175`:
  - 1440 px ve 390 px: `scrollWidth` pencereye eşit (yatay kaydırma yok), sayfa hatası yok. Konsolda yalnız beklenen
    `al-lab-sonuc.json` 404'ü.
  - Deney yokken boş durum görünüyor (`g5-*-deney.png`). Geçici örnek `sonuc.json` (gerçek `ozetle()` ile üretildi, sonra
    silindi) ile grafik ve tablo (`g5-*-deney-ornek.png`): 5 kol × 3 tekrar, hepsi "ayırt edilemedi", sayfa "hiçbir yöntem
    rastgele seçimi açıkça geçemedi" yazıyor. **Bu sayılar örnek; gerçek deney sonucu değil.**
  - Ana sayfa Eğitim sekmesi → "AL Laboratuvarı" → `/al-lab`; geri → `?tab=egitim`. Bağımsız sayfa menüsünde bağlantı var
    ve `/al-lab`'da etkin görünüyor. Sekmelerde sağ ok tuşu sonraki yönteme geçiyor.
  - İlk bakışta bulunup düzeltilenler: `tasarim.css`'in genel `header {height:60px}` kuralı sayfa başlığını eziyordu
    (başlık `div` yapıldı); sözlük `dl` ızgarası dt/dd'yi ayrı hücrelere bölüyordu; `[hidden]` lejant öğesi `display:flex`
    yüzünden görünüyordu; dar ekranda grafik noktaları komşu kola taşıyor ve kol adları çakışıyordu (noktalar bant içine,
    adlar iki sıraya).
- Ekran görüntüleri: `docs/gece-raporu/ekran/g5-masaustu-{tam,typiclust,coreset,probcover,belirsizlik,ppal,deney,deney-ornek}.png`
  ve aynıları `g5-mobil-…`.

## 4. Verdiğim kararlar ve emin olmadığım yerler
- **Tek tuval, sekmeli kartlar:** Altı ayrı tuval yerine aynı veride sekmeyle geçiş seçildi; yöntemler doğrudan
  karşılaştırılabiliyor ve sayfa kısa kalıyor. Bütün kartlar HTML'de duruyor (gizli), test dosya adlarını oradan okuyor.
- **Ölçek:** 400 nokta / 20 etiketli / bütçe 20 (5–40). Gerçek 100 → 100'ün oranları değil, okunaklı bir küçültme.
- **Oyuncak belirsizlik modeli:** kutu güveni etiketli karelerden uzaklaştıkça 0,5'e yaklaşıyor. Bu bir varsayım; sayfada
  "varsaydık" diye yazıyor.
- **Belirsizlik kartının kaynağı:** 00-liste.md'de belirsizlik örneklemesinin klasik makalesi yok (oncelik.py'deki Lewis ve Gale
  atfı listede yok, bağlantısı doğrulanmadı). Kaynak uydurmamak için "Klasik fikir; listemizde ayrı makalesi yok" yazıldı, az bütçe riski için
  TypiClust makalesine bağlandı.
- **"aktif" kolu** deneyde mevcut öncelik puanıdır (yalnız belirsizlik değil); tabloda "Mevcut öncelik (aktif)" diye adlandırıldı.
- **Deney kaynağı:** `/api/deney/durum` yalnız bu sunucu oturumunda başlatılan son deneyi biliyor; sunucu yeniden başlarsa
  ya da deney sunucusuz çalıştırıldıysa sayfa boş durum gösterir. `backend/api/deney.py` G4'e ait olduğu için değiştirmedim;
  KNOWN_ISSUES ve TODO'ya yazıldı. Kalıcı yol: `al-lab-sonuc.json`.
- **Yetki:** Sayfa yalnız yöneticiye açık (Kılavuz gibi); deney uçları zaten yöneticiye özel. index.html bağlantısı
  `yalniz-yonetici` sınıfıyla etiketçiden gizlenir.
- **index.html'de tek satır** değişti; davranış düzeltmesi bilerek `tasarim.js`'e kondu (birleştirme kolay olsun diye).
- 99-karar.md'deki "Açıklama araçları" kartı (benzerlik ≠ etki, D-RISE animasyonu) bu görev metninde istenmediği ve G2/G3
  henüz birleşmediği için eklenmedi; TODO'da.

## Gerçek kısa deney sonucu eklendi (C, 2026-11-06)
Önceki bölümde anlatılan örnek sonucun yerine gerçek deney kaydı eklendi. `frontend/sayfalar/al-lab-sonuc.json`, geçici `abdul_deney_cikti/kisa/sonuc.json` ile byte düzeyinde aynıdır. Kaynak gerçek veri yalnız okunmuştur.

100 etiketli kareyle başlanıp 100 kare eklenmiştir. Üç tekrarın her birinde rastgele, mevcut öncelik, tipik, kapsama ve PPAL kolları 15 epoch çalışmıştır. Kaydın toplam süresi **12200,26 sn** (yaklaşık 3 saat 23 dakika). Bu, ısı haritasının süresi değildir.

| Kol | mAP50–95 ortalaması | Standart sapma |
| --- | ---: | ---: |
| Rastgele | 0,5738 | 0,0127 |
| Mevcut öncelik | 0,5773 | 0,0060 |
| Tipik | 0,5592 | 0,0056 |
| Kapsama | 0,5524 | 0,0232 |
| PPAL | 0,5667 | 0,0116 |

Hiçbir kol rastgele seçimi açıkça geçmedi; bütün kollar için sonuç ‘ayırt edilemedi’. 15 epoch ve üç tekrar, genel bir üstünlük sonucu çıkarmak için yeterli değildir. Ekran görüntüleri [`deney-kisa.png`](ekran/deney-kisa.png) ve [`g5-deney-gercek.png`](ekran/g5-deney-gercek.png). Sonuç dosyası SHA-256: `89c94aa7ff5ecb53bdb5b26c122ddd9dcdc623d65c8b94a0c184444523022742`.
