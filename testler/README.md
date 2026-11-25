# testler

## Video kare seçimi testleri

`test_kare_secim.py`: saf seçim, gerçek sklearn k-means (paket varsa), tekrar/blur, D², IoU, sınıf dengesi,
yakınlık/test sınırları ve SAHI kararı. `test_kare_secim_is.py`: sentetik video, cache, OOM, CPU hook,
Hızlı/Tam ve kayıt. `test_kare_secim_api.py`: Flask, iki yönlü GPU engeli, güncel sayım, modelsiz/M aktarımı,
gerçek ayrı işçiyle uçtan uca kayıt, izinler. Kullanıcı verisi ve GPU gerektirmez.
`python -m pytest -q testler -p no:cacheprovider`; sklearn yoksa yalnız gerçek k-means testi atlanır.

`test_kare_cikarma_sayfasi.py`: Kare Çıkarma demo uçları (salt okunur), eşit pencere sırası, sekme/panel ve
kaynakça statik denetimi.

## Bu klasör ne için?
Uygulamanın otomatik testleri ve elle çalıştırılan doğrulama betikleri. Testler geçici klasörlerde sentetik veri
kullanır; gerçek GPU eğitimi gerektirmez (Ultralytics çoğunda sahte modüllerle değiştirilir). Refactor Adım 1'de
kökteki `duman_testi.py` ve `test_pipeline.py` de buraya taşındı.

## İçindeki dosyalar
- `conftest.py` — pytest ayarı: `test_pipeline.py`'nin toplanmasını engeller; `yama` fixture'ı (aşağıda);
  gerçek çalışma klasörü koruması (`pytest_sessionstart`, `gercek_calisma_korumasi`, `gercek_calisma_her_testte`):
  testlerde varsayılan çalışma klasörü ve `calisma()` yedeği geçici klasördür, izleyici iş parçacığı başlatılmaz;
  gerçek `<proje>/calisma` bir test sırasında değişirse o test, oturum sonunda değişmişse takım hata verir. Yeni bir
  test `st.CFG["calisma"]` değerine gerçek proje yolunu yazmamalıdır.
- `test_kare_adi_harf_korumasi.py` — kare adının farklı harfle / Windows kısa adıyla yazılarak sahiplik ve test seti
  korumasının atlanamaması. `test_gercek_calisma_korumasi.py` — yukarıdaki korumanın kendisi.
- `duman_testi.py` — duman testi: geçici 4K resimle sunucuyu ayrı süreçte başlatır; 640 px önizleme, ETag/304, gw/gh ve ziyaretçi kısıtını yoklar.
- `test_pipeline.py` — **manuel entegrasyon testi** (test fonksiyonu yok): gerçek bir veri setinde 2 epoch'luk CPU eğitimi yapar. Refactor adımlarında çalıştırılmaz.
- `test_davranis.py` — `davranis.py`: kullanıcı davranış kaydı.
- `test_etiketci.py`, `test_etiketci_yetki.py` — etiketçi (arkadaş) modu, davet yetkileri, inceleme onayı.
- `test_etiket_temizle.py` — `ortak.etiket_temizle` / `etiket_oku`: bozuk etiket satırı yazılmaması.
- `test_kalibrasyon.py`, `test_oncelik.py` — kalibrasyon ve öncelik puanı / pseudo label kalitesi.
- `test_sinif_yonetimi.py` — sınıf ekle / yeniden adlandır / sil.
- `test_takip_onizleme.py`, `test_video_etiket.py` — takip önizleme ve videoda gösterme işçileri (sentetik kareler).
- `test_v47.py` — video araçları ve model kütüphanesi.
- `test_v57_arka_plan.py` — SAHI ve model indirmenin arka planda çalışması.
- `test_v58_web_egitim.py` — web dataset/eğitim uçları ve özgün çözünürlükte dışa aktarma.
- `test_v510_egitim_gecmisi.py`, `test_v511_model_devam.py` — eğitim geçmişi ve aktif öğrenmede modelden devam.
- `test_g2_neden_panel.py` — G2 "Bu kareyi neden önerdim?" paneli (7 test): bileşen katkılarının toplamı 1, komşuların
  yalnız kullanıcı etiketli karelerden ve en fazla 6 olması, kuyruk gerekçesi, vektör/kare yokken dürüst boş durum,
  "bakarak karar" yasağı + başlığın birebir olması, yetki (403, `ETIKETCI_UCLARI`'nda olmama) ve index yüklemesi.
- `test_g3_drise.py` — G3 D-RISE benzeri ısı haritası (14 test): 200 maske varsayılanı, yüksek değer seçimi, maske şekli/aralığı/ortalaması/seed, IoU×güven ve
  sınıf, örtme, sahte dedektörle tepe kutunun içinde + tekrarlanabilirlik, düşük taban, `utils` import kuralı, uç
  şeması + etiket değişmezliği, düşük taban yanıtı, GPU meşgul/eşzamanlı hesap 409, kutu yok 400 + yetki, arayüz
  bağlama ve yolov8n.pt ile `n=50` CPU dumanı (model yoksa atlanır).

## Buraya ne girer, ne girmez?
Girer: `test_*.py` adlı pytest testleri ve doğrulama betikleri. Girmez: uygulama kodu ve bakım betikleri
(`scripts/`). pytest testi olmayan bir `test_*.py` eklenirse `conftest.py`'deki `collect_ignore` listesine yaz.

## Bağımlılıklar
Testler proje kökünü `sys.path`'e ekleyip `app`'i ve `backend` paketlerini (`from backend.servisler.ekip import
etiketci as E` gibi, eski kısaltmalarla) import eder; ortak durumu `backend.cekirdek.durum as st` üzerinden yamalar.
`duman_testi.py` kökteki `app.py`'yi (→ `run.py`) ayrı süreçte başlatır. Bu klasörü hiçbir uygulama kodu kullanmaz.

## Dikkat
- Çalıştırma (proje kökünden): `python -m pytest -q testler` ve `python testler\duman_testi.py`.
  Bu makinede test bağımlılıkları üst klasördeki `.venv-test` ortamındadır; komut ve güncel sayı `AGENTS.md` §6'da.
- `duman_testi.py` bu klasörde durmalı: proje kökünü `Path(__file__).parent.parent` ile bulur. Kökten
  çalıştırılırsa yanlış klasördeki `app.py`'yi arar ve "sunucu acilmadi" der.
- `duman_testi.py` sunucuyu `--images` ile başlattığı için kökteki `veri_klasoru.json`'un üzerine geçici klasör
  yolunu yazar. Çalıştırmadan önce dosyayı yedekle, sonra geri koy.
- `test_pipeline.py` gerçek veri setine (`C:\Users\Talha Eser\Downloads\testt3`) ve `testt3_yolo_train` çıktısına bağlı:
  (betikte sabit yazılı eski makine yolu; bu makinede yok, gerçek veri `D:\testt3`'te ve salt okunur — betik çalıştırılmamalı);
  refactor'da çalıştırılmadı (kullanıcı kararı); yerine 165 pytest, duman testi, HTTP ve sahte eğitimli pipeline testi.
- `test_v58_web_egitim.py::test_pipeline_failure_is_reported_not_404` işçiyi 10 sn bekler; Windows'ta yavaş
  olabilir, ayrıca da çalıştırılır.
- Yardımcıları `monkeypatch.setattr(A, ...)` ile değil `yama(ad, yeni[, kaynak=])` ile yamala: ad, onu import eden her
  modülde değişir; aynı adlı farklı nesnede kaynak ver (`gpu_mesgul` → `backend.api.egitim_pipeline`). `A` yalnızca `A.app`.
- `veri_seti_yukle(..., mesgul=gpu_mesgul)`: `mesgul` zorunlu (izleyicinin ekran kartı kontrolü).
- Modül adına bakan denetimler tam adı kullanmalı: `sys.modules["backend.servisler.model.sahi_engine"]`, yasak modül
  listeleri (`backend.isciler.egitim` ...). Kısa ad (`egitim`) artık hiç yüklenmediği için denetim boşa geçer.
  İşçiler testte de `-m backend.isciler.<ad>` ve `cwd` = proje kökü ile başlatılır.

## A1 — 2026-11-06

test_tek_cikarim.py: gerçek küçük YOLO + bus.jpg ile dört çıkarım adaptörü, meta kararları, ad eşlemesi, HTTP 400 ve yama ile hafifletilmiş pipeline kütüphane kaydı. SAHI sahte modeli ortak iou/max_det argümanlarını kabul eder; kare seçimi testi çıkarıma özgün kare verildiğini denetler.


## A2 — Aktif model her yerde
`test_a2_aktif_model.py`: 19 regresyon; JSON/multipart meta, üç model kaynağıyla eğitim/öneri, SHA eşleşmesi ve kalıcı kayıt, video/kare seçimi iş dosyaları, SAHI aktif seçimi, arayüz sözleşmesi, iş sırasında yeni seçimin korunması. İşçi süreçleri taklit edilir; veriler `tmp_path` içindedir.
Windows genel geçici klasörüne erişilemiyorsa `PYTEST_DEBUG_TEMPROOT` yazılabilir bir test klasörüne yönlendirilebilir. `test_pipeline.py` gerçek veri kullanan elle çalıştırma betiğidir; pytest dışında tutulmaya devam eder.
`test_a3_dugme_geri_bildirim.py`: 19 statik/davranış testi; "Yenile" yazılı her düğmenin ve geri bildirimsiz iş düğmelerinin `dugmeIsle` ile bağlı olduğu, ortak-dugme.js'in her sayfada yüklü olduğu, tasarim.css durum sınıfları; ortak-dugme.js Node ile sahte düğmede çalıştırılır (Node yoksa o test atlanır).

## C4 testleri

`test_al_secim_yontemleri.py`: sentetik tipiklik/ön-örtme/δ/DCUS ve eski aktif/rastgele kuyruk anlık görüntüleri.
`test_al_deney.py`: yama ile sahte eğitim, kopya değişmezliği, ortak tohum, sonuç/iptal/test tamponu ve yönetici yetkisi.
`test_egitim_kancalari.py`: sahte YOLO train parametreleri ve sahte hook ile npz şeması.
`test_kare_secim_is.py`: yeni yöntemlerin sentetik video akışı. Hiçbiri gerçek GPU eğitimi başlatmaz.
- `e2e/` — Chromium ile çalışan izole D1 düğme testleri; `python -m pytest testler/e2e -m e2e -q`.
SAHI demo testleri özgün koordinatların parça→kare→küçük resim dönüşümünü ve etiket eşleşme sayılarını denetler.
