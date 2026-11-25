# scripts

## Bu klasör ne için?
Uygulamanın parçası olmayan, elle ve tek seferlik çalıştırılan bakım betikleri. Sunucu bu klasördeki hiçbir
dosyayı import etmez ya da başlatmaz. Ayrı klasör olması, kökün yalnızca uygulamanın kendisini içermesini sağlar.

## İçindeki dosyalar
- `sinif_sirasi_duzelt.py` — etiketlerdeki sınıf sırasını Teknofest sırasına çevirir (tasit=0, insan=1): tüm `.txt`
  etiket dosyalarında 0 ile 1'i yer değiştirir ve `classes.txt`'yi düzeltir. Varsayılan olarak yalnızca rapor verir;
  `--uygula` verilirse önce etiket klasörünün tam yedeğini alır. `classes.txt` zaten "tasit" ile başlıyorsa durur.
- `aktif_model_sec.py` — eğitilmiş bir `.pt` dosyasını model kütüphanesine kaydedip aktif seçer
  (`python scripts/aktif_model_sec.py MODEL.pt CALISMA_KLASORU`); eğitim ya da tahmin başlatmaz.
- `cikarim_karsilastir.py`, `al_deney_calistir.py`, `sahi_dogruluk_olc.py` — aşağıdaki "A1" ve "C4" bölümlerinde.

Çalıştırma (proje kökünden):
  `python scripts\sinif_sirasi_duzelt.py --labels "C:\...\veriseti"` (deneme)
  `python scripts\sinif_sirasi_duzelt.py --labels "C:\...\veriseti" --uygula` (uygula)

## Buraya ne girer, ne girmez?
Girer: veri ya da etiket üzerinde elle bir kez çalıştırılan bakım betikleri. Girmez: sunucunun kullandığı kod
(`backend/`), arka plan işçileri ve testler (`testler/`).

## Bağımlılıklar
`sinif_sirasi_duzelt.py` yalnızca standart kütüphaneyi kullanır (argparse, shutil, datetime, pathlib); proje
modüllerini import etmez. Hiçbir proje dosyası bu klasörü kullanmaz.

## Dikkat
- Bu betik etiket dosyalarını değiştirir. Önce `--uygula` olmadan çalıştırıp raporu oku.
- Betiğin kendi açıklamasındaki örnek komut eski konumu (`python sinif_sirasi_duzelt.py`) gösterir; içerik
  bilerek değiştirilmedi, yukarıdaki komutları kullan.

## A1 — 2026-11-06

cikarim_karsilastir.py: TEMP deneme klasöründen beş görüntüyü üç gerçek adaptörde çalıştırır; sayıları Markdown tabloyla verir ve kutuların eşitliğini doğrular. --veri/--model isteğe bağlıdır. Kaynak görüntü veya etikete yazmaz.


## C4 deney komutu

`python scripts/al_deney_calistir.py --veri <etiketli-klasör> --on-ayar duman --cikti <yeni-klasör>`.
`--sure-siniri 1500` 25 dakika sınırıdır. Klasör yeni olmalı ve kaynak dışında bulunmalı; kaynak yalnız okunur.
Ön ayarlar duman/kisa/tam. Gerçek eğitim yapar; pytest içinde çağrılmaz.
`sahi_dogruluk_olc.py` test kopyasında 20 kareyi yalnız okuyarak normal ve 480/640/960 SAHI doğruluğunu ölçer.
