# Codex görevi: AL turnuva koşucusu (ev bilgisayarı, RTX 5070)

Yeni klasör: `al_turnuva/` (proje kökünde). Uygulamanın `backend/` koduna DOKUNMA, import ETME (bağımsız betik).
Yalnız `ultralytics`, `torch`, `numpy`, `scikit-learn`, `pyyaml`, `pandas`, `scipy` kullanılabilir.

## Dosyalar
- `al_turnuva/kos.py` — tek giriş noktası (argparse).
- `al_turnuva/veri.py` — VOC2007 / COCO / yerel YOLO klasörü hazırlama.
- `al_turnuva/yontemler.py` — yöntem kaydı (`YONTEMLER = {ad: fonksiyon}`) + her yöntemin `durum` alanı ("hazir" / "plan").
- `al_turnuva/analiz.py` — sonuç tablosu, eşli fark, bootstrap %95 GA, Holm düzeltmesi, sıralama.
- `al_turnuva/README.md` — kurulum ve tek komutluk kullanım (Türkçe).
- `al_turnuva/testler/test_yontemler.py` — her "hazir" yöntem için davranış testi (sahte tahminlerle; GPU gerektirmez).

## Komutlar
```
python al_turnuva/kos.py hazirla --veri voc            # VOC07 indir (ultralytics VOC.yaml), havuz/sınav ayır
python al_turnuva/kos.py liste                         # yöntemleri ve durumlarını yaz
python al_turnuva/kos.py calis --veri voc --asama 0    # ön eleme
python al_turnuva/kos.py calis --veri voc --yontem entropi_ort,coreset --tekrar 3
python al_turnuva/kos.py analiz --veri voc             # sonuclar/voc/ozet.md
```

## Deney düzeni (adil, her yöntem için aynı)
1. Havuz = eğitim seti; sınav = ayrı resmi doğrulama/test seti (VOC: 2007 test, COCO: val2017). Sınav hiç seçilmez.
2. Her `tekrar` (seed) için başlangıç = havuzdan rastgele `--tohum 100` foto (seed'e bağlı, tüm yöntemlerde AYNI).
3. Başlangıç modeli: `--model yolo11n.pt` (COCO önceden eğitilmiş) → tohum ile eğitilir. Bu model seed başına
   BİR KEZ eğitilir ve önbelleğe alınır (`onbellek/<veri>/seed<k>/tur0/best.pt`); tüm yöntemler bunu paylaşır.
   Not: VOC'ta COCO ağırlığı sızıntı yaratmaz ama COCO deneyinde `--model yolo11n.yaml` (sıfırdan) veya
   ImageNet omurgası seçeneği olsun; varsayılan COCO için `yolo11n.yaml` + uyarı.
4. Her tur: yöntem havuzun kalanından `--butce 100` foto seçer → etiketler setten gelir → model (tur0 ağırlığından
   ince ayar VEYA `--yeniden` ile sıfırdan) tüm etiketlilerle eğitilir → sınavda mAP50-95, mAP50 ölçülür.
5. `--tur` (varsayılan 2) kadar tekrar. Kayıt: `sonuclar/<veri>/<yontem>/seed<k>/tur<n>.json`
   (mAP, seçilen dosyalar, seçim süresi sn, eğitim süresi, GPU bellek, sınıf dağılımı, kutu sayısı).
6. **Kaldığı yerden devam:** var olan tur json'u atlanır. Ctrl+C / elektrik kesintisi sonrası aynı komut devam eder.
7. Aşama ön ayarları: `0`: 1000 foto alt havuz, 1 seed, 1 tur, 5 epoch · `1`: tam VOC, 3 seed, 2 tur, 30 epoch ·
   `2`: COCO 20k alt havuz, 3 seed, 3 tur, 50 epoch · `3`: tam COCO. Bunlar `--epoch` vb. ile ezilebilir.
8. RTX 5070 (12 GB): `batch=-1` (otomatik), `workers=4`, `amp=True`, `cache='ram'` yalnız alt havuzda.

## Yöntem arayüzü
`def sec(baglam, k) -> list[str]` ; `baglam` şunları sağlar (tembel, gerekince hesaplanır, tur içinde önbellekli):
- `baglam.etiketsiz`, `baglam.etiketli` (dosya listeleri), `baglam.model` (YOLO), `baglam.rng`
- `baglam.tahminler()` → her foto için kutular: xyxy, conf, sınıf, **tam sınıf olasılık vektörü**
  (ultralytics NMS öncesi ham çıktıdan; NMS'den kalan kutuların sınıf olasılıklarını sakla), `conf_aday=0.05`
- `baglam.ozellik("yolo")` → omurga SPPF çıktısının global ortalaması (L2 normlu)
- `baglam.ozellik("dinov2")` → `facebook/dinov2-small` (torch.hub) CLS vektörü; yoksa hata mesajıyla "atlandı"
- `baglam.tahmin_tta(donusum)` → yatay çevirme / ölçek 0.83 / bulanıklık / parlaklık ile tahmin
- `baglam.agirliklar_gecmis` → önceki turların checkpoint'leri (komite için)

Görüntü puanı toplama: `--topla ort|max|toplam` (kutu puanlarını görüntüye çevirme); tespiti olmayan foto
puanı = en yüksek belirsizlik DEĞİL, 0 + ayrı "boş" bayrağı (yöntem kendi karar verir).

## İlk partide "hazir" olacak yöntemler (davranış testleriyle)
rastgele, en_az_guven, marj, entropi_ort, entropi_toplam, entropi_max, coreset_yolo, coreset_dino,
kmeans_merkez, typiclust_dino, probcover_dino, badge_yaklasik (son katman yerine sınıf olasılığı × özellik),
cluster_margin, bilgi_yogunlugu, sinif_dengeli_belirsizlik, kucuk_nesne, cevirme_tutarliligi (CALD benzeri),
olcek_tutarliligi, komite_checkpoint (önceki tur + şimdiki model anlaşmazlığı), tta_bald (5 artırma, BALD formülü),
kutu_sayisi_maliyet (belirsizlik / tahmini kutu sayısı), sahne_degisimi (özellik farkı büyük kareler — video),
dcus_ppal (PPAL'in DCUS puanı: sınıf zorluğu ağırlıklı belirsizlik + DINO çeşitlilik).
Diğer yöntemler kayıtta `durum="plan"` ve `kaynak` alanıyla durur; `liste` komutunda görünür, `calis`ta atlanır.

## Kabul ölçütü
- `python -m pytest al_turnuva/testler -q` geçmeli (GPU'suz, sahte tahminlerle).
- `python al_turnuva/kos.py liste` çalışmalı.
- Her yöntem testi ayrı bir davranışı doğrular (ör. entropi en kararsız fotoyu ilk seçer; coreset uzaktaki kümeyi seçer;
  rastgele seed'e göre tekrarlanabilir; hiçbir yöntem etiketli/sınav fotosu seçmez; k adet benzersiz döner).
- Ana projenin testleri etkilenmez. Commit atma.
