# Codex görevi 2: al_turnuva — protokol güncellemesi + 2. parti yöntemler

Bağlam: `mdler/AL_TURNUVA_50_YONTEM.md` (50 yöntem, Bölüm 3 kurallar, Bölüm 4 sahte etiket kolu). Yalnız `al_turnuva/` ve
gerekirse `docs/FEATURES.md`, `docs/TESTING.md` değişir. `backend/` ve `docs/makale-sitesi/` DOKUNMA. Commit atma.

## A. Varsayılanlar (literatür protokolü)
- Aşama 1–3 varsayılan **5 seed**; aşama 0 tek seed kalır.
- Her tur **aynı başlangıç ağırlığından sıfırdan yeniden eğitim** varsayılan olsun (`--ince-ayar` ile eski davranış).
- Her tur json'una **kutu sayısı bütçesi** (seçilen fotolardaki gerçek kutu toplamı) yazılsın; `analiz` hem foto hem kutu ekseniyle rapor versin.
- `analiz`: eşli fark + bootstrap %95 GA + **Wilcoxon** + Holm (zaten varsa yalnız Wilcoxon ekle); bütçe eğrisi altındaki alan (AUBC) sütunu.
- `--butce` birden çok değer alabilsin (`--butce 50,100,200`).
- `yerel` veri için sınav/doğrulama **sahneye göre** ayrılır: dosya adındaki video/sahne öneki (`<video>_<kare>.jpg` gibi; kural README'de) aynı
  bölüme düşer.
- COCO aşaması varsayılan model: `yolo11n.yaml` + `yolo11n-cls.pt` omurga aktarımı (COCO ağırlığı COCO'da sızıntı); README'de açıkla.

## B. Öncelikli yeni yöntemler (davranış testiyle)
1. `shift` — SHIFT (Avena ve ark. 2026): eğitimsiz. Havuz dosya sırasıyla (video sırası) dizilir; ardışık kareler arası
   1−SSIM (gri, 128 px) birikimli toplamı hesaplanır; bütçe, birikimli değişime göre eşit aralıklı bölümlere paylaştırılır;
   her bölümden öznitelik (DINOv2, yoksa YOLO) uzayında seçilenlere en uzak kare alınır. Video olmayan veride (VOC/COCO) yalnız
   çeşitlilik kısmı çalışır ve `liste`'de not düşülür.
2. `komsu_bastir` — sarmalayıcı (Na & De-Silva 2023): `--sarmala komsu_bastir` ile HER yönteme uygulanabilir; seçilen karenin
   ±w (varsayılan 15) komşu karesinin puanı (1 − e^{−|Δ|/w}) ile çarpılarak bastırılır; açgözlü sırayla seçilir. Video olmayan veride etkisiz.
3. **Sahte etiket kolu** `--sahte-etiket`: tur eğitiminde seçilmeyen havuz fotolarından model güveni ≥ `--sahte-esik` (0.5) kutular
   geçici bir etiket klasörüne yazılır ve eğitime eklenir (havuzun en çok `--sahte-oran` 1.0 × etiketli sayısı kadar foto).
   Sınav setine asla eklenmez; kaynak etiketler değişmez. Sonuç anahtarına `+se` eklenir.
4. `maxherding` — MaxHerding (Bae 2024): RBF çekirdek k(x,y)=exp(−‖x−y‖²/σ²) (σ = medyan mesafe), açgözlü: kapsamayı en çok
   artıran fotoyu ekle; DINOv2 vektörü.
5. `ebal` — ENMS: foto içinde aynı sınıftan, öznitelik benzerliği > 0.5 olan kutuların entropisini tekrar sayma; ardından
   DivProto yerine basit sınıf prototipi çeşitliliği.
6. `pal` — PAL (Sharma 2026) yaklaşık: tahmin çıktısından (güven, kutu alanı, sınıf, kutu sayısı) TP/FP lojistik sınıflayıcı
   etiketli fotolarda eğitilir; etiketsizlerde sınıflayıcı entropisinin toplamı.
7. `compas` — ComPAS yaklaşık: TTA (çevirme, ölçek) komitesinin kutu bazında anlaşmazlığı; anlaşılan güvenli kutular sahte etiket
   koluna aday olarak işaretlenir.
8. `usl`, `activeft`, `uherding`, `dcom`, `bilaf`, `ofds_dino`, `prototip`, `zaman_tutarlilik`, `gurultu_kararlilik`, `dropquery`:
   zaman kalırsa; kalmazsa `plan`.

## C. Kayıt
`yontemler.py` kaydı `mdler/AL_TURNUVA_50_YONTEM.md`'deki **50 yöntemin hepsini** içersin (sıra no, ad, anahtar, durum
hazir/plan/uygun_degil, kaynak makale, bildirilen kazanç metni). `kos.py liste --tablo` Markdown tablo bassın.

## Kabul
`python -m pytest al_turnuva/testler -q` geçer (GPU'suz); yeni her hazır yöntem için en az bir davranış testi (ör. shift: iki sahneli
sahte videoda iki sahneden de kare seçer; komsu_bastir: komşu iki kareyi birlikte seçmez; sahte etiket: sınav dosyası asla etiket
klasörüne yazılmaz). `python al_turnuva/kos.py liste --tablo` 50 satır basar. README güncel.
