# 07 — Yeni seçim yöntemleri ve "100 → 100" deneyi

## 1. Ne yapıldı
- Veri seti kuyruğuna ve video kare seçimine üç yeni seçim yöntemi eklendi
  (kaynaklar ve gerekçe: `docs/literatur/99-karar.md`):
  - **tipik (TypiClust):** Kareleri gruplara ayırır, etiketlenmemiş her gruptan en "tipik" kareyi seçer.
    Tipik kare, komşularına en yakın olan karedir.
  - **kapsama (ProbCover):** Etiketli karelerin "kapsamadığı", yani hiçbir etiketli kareye benzemeyen bölgelerden
    kare seçer.
  - **ppal (PPAL-DCUS):** Modelin en kararsız kaldığı kareleri seçer. Kararsızlığı tek tek kutuların belirsizlik
    toplamıyla ölçer.
- Var olan "aktif" ve "rastgele" seçimler hiç değişmedi. Bunu bir anlık görüntü testi doğruluyor.
- Eğitim işçisi artık tahmin aşamasında her karenin YOLO iç vektörünü (SPPF) kaydediyor. Yeni yöntemler bu vektörü
  kullanıyor.
- "100 → 100" deneyi eklendi:
  - Tek komut çalıştırır: `python scripts/al_deney_calistir.py --veri <klasör> --on-ayar duman|kisa|tam --cikti <yeni klasör>`.
  - Sunucu üzerinden de çalışır: `/api/deney/...`.
  - Deney veri klasörünün kopyasında çalışır. Kullanıcının etiketleri "kâhin" olarak kullanılır, yani model hangi
    kareyi seçerse onun gerçek etiketi kopyadan alınır.
- **Yönetici düzeltmesi (önemli hata):** YOLO iç vektörünü alan kanca, Ultralytics 8.4'te gerçek modelde hiç
  tetiklenmiyordu. Ultralytics ilk tahminden sonra ağı ayrı bir nesneye taşıyor; kanca ise eski nesneye bağlıydı.
  Bu yüzden mevcut "Akıllı seç" de gerçek modelde "YOLO omurga vektörü alınamadı" hatası verecekti. Testler sahte
  model kullandığı için hata görünmüyordu. Kanca artık tahminin gerçekten geçtiği ağa bağlanıyor.

## 2. Hangi dosyalar değişti
- Yeni dosyalar:
  - `backend/servisler/aktif_ogrenme/toplu_secim.py`, `deney.py`
  - `backend/isciler/al_deney.py`, `backend/api/deney.py`, `backend/depolama/deney.py`
  - `scripts/al_deney_calistir.py`
- Değişen kod:
  - `backend/isciler/egitim.py`: tohum, `save_period`, `vektorler.npz` ve U alanı
  - `backend/isciler/kare_secim.py`
  - `backend/servisler/aktif_ogrenme/kuyruk.py`, `oncelik.py` (`zorluk_entropi` bileşeni, ağırlığı 0)
  - `backend/servisler/video/kare_secim.py`, `kare_secim_is.py`, `kare_vektor.py` (kanca düzeltmesi)
  - `backend/servisler/ayarlar.py`, `backend/__init__.py`, `frontend/kare-secim.js`
- Yeni testler: `test_al_secim_yontemleri.py`, `test_al_deney.py`, `test_egitim_kancalari.py`.
  `test_tek_cikarim.py` dosyasına gerçek modelle kanca testi eklendi.
- Belgeler: CHANGELOG, FEATURES, ARCHITECTURE, TESTING, KNOWN_ISSUES, TODO ve klasör README'leri.

## 3. Nasıl denendi ve sonuç
- pytest: **328 geçti, 1 atlandı**.
- Gerçek duman deneyi:
  - Ayar: 1 tekrar, 3 epoch, 2 kol, 100 tohum + 100 seçim.
  - Test seti: ayrı video `test1`, 152 kare.
  - Toplam süre: 1105 sn (yaklaşık 18 dk).

| Kol | mAP50 | mAP50-95 | Süre |
|---|---:|---:|---:|
| rastgele | 0,817 | 0,502 | 237 sn |
| aktif | 0,728 | 0,472 | 466 sn |

- Yorum: Tek tekrar ve 3 epoch ile bu fark kanıt sayılmaz. Deney de bunu kendisi "ayırt edilemedi" diye yazdı.
  Duman deneyinin amacı yalnız hattın uçtan uca çalıştığını görmekti.
- Grafik: `%TEMP%/abdul_deney_cikti/duman/grafik.png`.
- İlk duman denemesi kanca hatasıyla düştü. Kanca düzeltilip yeniden çalıştırılınca deney tamamlandı.

## 4. Verdiğim kararlar ve emin olmadığım yerler
- Kodu Codex yazdı. Codex belge adımında kullanım sınırına takıldı; bu raporu ve kanca düzeltmesini yönetici yaptı.
- Test seti ayrı video (`test1_`) olarak seçildi. Böylece eğitim ile test arasında sızıntı olmaz.
- Deney tam kare 640 ile çalışıyor. 4K karede küçük insanlar çok küçülür; mutlak mAP bu yüzden sınırlı kalır.
- "aktif" kolu, deneyin ilk turunda öğretmen modeli olmadığı için bazı öncelik bileşenleri boşken çalışıyor.
  Gerçek kullanımdaki "aktif" seçimden biraz farklı olabilir.
- "kisa" sürüm (3 tekrar, 5 kol, 15 epoch) için tahmin: yaklaşık 3–4 saat.
## D6 — Tam deney öncesi seçenekler

`--on-ayar gece`, `tam` ile aynı kolları üç tekrar, 25 epoch, bir tur ve açık tekil havuzla çalıştırır. `duman`, `kisa` ve `tam` varsayılanları değişmedi. CLI'de `--kollar rastgele,aktif`, `--tekrar 3`, `--epoch 25`, `--tur 2`, `--tekil` ön ayarı geçersiz kılar; gece ön ayarında tekil filtreyi kapatmak için `--no-tekil` kullanılabilir. Her ek tur 100 kare seçip yeniden eğitir ve süreyi artırır.

Tekil filtre kaynak kopyasındaki havuz karelerini mevcut dHash yordamıyla tarar; Hamming uzaklığı 6 bitten küçük olanlar için ilk kareyi tutar. `sonuc.json` içindeki `havuz_kare_sayisi` önce/sonra sayılarıdır. `satirlar[].tur` her tur sonu sınav puanını verir; `grafik.png` bu puanların öğrenme eğrisidir. `ozet` son tamamlanan turun rastgele koluyla aynı tekrarları eşler. `esli_fark.kazandi/tekrar`, kazanılan tekrar oranını; `guven_araligi_95`, eşli farkların tekrarlar üzerinden 10.000 bootstrap yeniden örneklemesini gösterir. İki eşten azsa aralık hesaplanmaz ve sonuç “ayırt edilemedi” olur. Bu aralık sınav karelerini yeniden örneklemez.
