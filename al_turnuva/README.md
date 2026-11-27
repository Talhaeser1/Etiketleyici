# Aktif öğrenme turnuvası

Uygulamadan bağımsız YOLO seçim deneyi. İndirilen veri `al_turnuva/veri/`, model çıktıları `al_turnuva/onbellek/`, raporlar `al_turnuva/sonuclar/` altında saklanır. Gerçek etiketleme verisine dokunulmaz.

## Kurulum

Python 3.10+ ile `pip install ultralytics torch numpy scikit-learn pyyaml pandas scipy pytest`. GPU ile eğitim için CUDA destekli PyTorch ve yaklaşık 12 GB VRAM önerilir. DINOv2 kullanan yöntemler ilk kullanımda `torch.hub` üzerinden ağ erişimi ister.

## Kullanım

```powershell
python al_turnuva/kos.py hazirla --veri voc
python al_turnuva/kos.py liste
python al_turnuva/kos.py calis --veri voc --asama 0
python al_turnuva/kos.py analiz --veri voc
```

`--asama 0`: 1000 görüntü, 1 seed, 1 tur, 5 epoch. `1`: tam VOC, 5 seed, 2 tur, 30 epoch. `2`: 20 bin COCO, 5 seed, 3 tur, 50 epoch. `3`: tam COCO, 5 seed. `--epoch`, `--tur`, `--tekrar`, `--alt-havuz`, `--butce`, `--tohum` ön ayarları ezer. `--butce 50,100,200` her bütçeyi ayrı sonuç anahtarında koşturur.

```powershell
python al_turnuva/kos.py calis --veri voc --yontem entropi_ort,coreset_yolo --tekrar 3
python al_turnuva/kos.py hazirla --veri yerel --yol C:\veri\yolo
python al_turnuva/kos.py calis --veri yerel --yol C:\veri\yolo --asama 0
```

Yerel YOLO klasöründe `images/train`, `images/val` veya `images/test`, karşılık gelen `labels` klasörleri ve `data.yaml` gerekir. Video kareleri `<video>_<kare>.jpg` veya `<video>-<kare>.jpg` biçiminde adlandırılır; aynı video/sahne öneki eğitim ile sınav arasında bulunursa veri reddedilir. Resmi VOC07 test ve COCO val2017 sınav olarak kullanılır, seçim havuzuna alınmaz. COCO'da varsayılan başlangıç `yolo11n.yaml` olur ve `yolo11n-cls.pt` sınıflandırma omurgasındaki uyumlu katmanlar aktarılır; COCO ile önceden eğitilmiş tespit ağırlığı COCO sınavında veri sızıntısı yaratır.

Tamamlanmış tur JSON dosyaları yeniden çalıştırmada atlanır. Sonuçla birlikte checkpoint de bulunmalıdır. Eksik checkpoint durumunda koşu hata verir. Her tur aynı başlangıç modelinden sıfırdan eğitilir; `--ince-ayar` eski tur0 ağırlığından eğitme davranışını açar (`--yeniden` geriye uyum için korunur). `--topla ort|max|toplam` kutu belirsizliklerinin görüntü puanına dönüşümünü belirler. `--sarmala komsu_bastir --komsu-pencere 15` video komşularının birlikte seçilmesini bastırır. `--sahte-etiket --sahte-esik 0.5 --sahte-oran 1` seçilmeyen havuzdan geçici YOLO etiketleri üretir; sınav ve kaynak etiketler değişmez, sonuç anahtarına `+se` eklenir. `shift` video dışı veride yalnız öznitelik çeşitliliği kullanır. DINOv2 yüklenemezse ilgili yöntem mesajla atlanır. `liste --tablo` literatürdeki 50 yöntemi gösterir.

Analiz raporunda mAP50-95 için eşli fark, bootstrap %95 güven aralığı, Wilcoxon ve Holm düzeltmesi bulunur; foto ve gerçek kutu bütçeleri ile iki eksende normalize edilmiş AUBC ayrı sütunlardır.

Test: `python -m pytest al_turnuva/testler -q`. Gerçek veri indirme ve GPU eğitimi bu hafif testlerin dışında kalır.
