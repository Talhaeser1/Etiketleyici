# scripts

## Bu klasör ne için?
Uygulamanın parçası olmayan, elle ve tek seferlik çalıştırılan bakım betikleri. Sunucu bu klasördeki hiçbir
dosyayı import etmez ya da başlatmaz. Ayrı klasör olması, kökün yalnızca uygulamanın kendisini içermesini sağlar.

## İçindeki dosyalar
- `sinif_sirasi_duzelt.py` — etiketlerdeki sınıf sırasını Teknofest sırasına çevirir (tasit=0, insan=1): tüm `.txt`
  etiket dosyalarında 0 ile 1'i yer değiştirir ve `classes.txt`'yi düzeltir. Varsayılan olarak yalnızca rapor verir;
  `--uygula` verilirse önce etiket klasörünün tam yedeğini alır. `classes.txt` zaten "tasit" ile başlıyorsa durur.

Çalıştırma (proje kökünden):
  `python scripts\sinif_sirasi_duzelt.py --labels "C:\...\veriseti"` (deneme)
  `python scripts\sinif_sirasi_duzelt.py --labels "C:\...\veriseti" --uygula` (uygula)

## Buraya ne girer, ne girmez?
Girer: veri ya da etiket üzerinde elle bir kez çalıştırılan bakım betikleri. Girmez: sunucunun kullandığı kod
(kökteki modüller, ileride `backend/`), arka plan işçileri ve testler (`testler/`).

## Bağımlılıklar
`sinif_sirasi_duzelt.py` yalnızca standart kütüphaneyi kullanır (argparse, shutil, datetime, pathlib); proje
modüllerini import etmez. Hiçbir proje dosyası bu klasörü kullanmaz.

## Dikkat
- Bu betik etiket dosyalarını değiştirir. Önce `--uygula` olmadan çalıştırıp raporu oku.
- Betiğin kendi açıklamasındaki örnek komut eski konumu (`python sinif_sirasi_duzelt.py`) gösterir; içerik
  bilerek değiştirilmedi, yukarıdaki komutları kullan.
