# api

## AL Laboratuvarı Atlas sayfaları

`sayfalar.py`: `GET /al-lab/ders/<ad>`, `/al-lab/makale/<int:no>`, `/al-lab/makaleler`, `/al-lab/ozgun`.
Yalnız yöneticiye açıktır; `depolama/atlas.py` yalnız var olan üretilmiş HTML dosyalarını seçer, bulunmayan sayfa 404 döner.

## Video kare seçimi

`kare_secim.py`: GET `/api/video/kare_secim/bilgi`, POST `/api/video/<vid>/kare_secim/baslat`,
GET `/api/video/kare_secim/<jid>/durum`, POST `/api/video/kare_secim/<jid>/iptal`. Yönetici uçlarıdır.
Başlatma KILIT + SAHI_KILIT altında mevcut VE yuvasını kullanır; SAHI analizi seçimle karşılıklı dışlanır.
Eski video etiketleme ve dışa aktarma uçları korunur. Yöntemler ve kaynaklar: [video README](../servisler/video/README.md).

## Kare Çıkarma demoları

`kare_demo.py` (yalnız GET, yönetici, SALT OKUNUR): `/api/kare_demo/veri`, `/kucuk/<ad>` (≤320 px JPEG),
`/keskinlik/<ad>`, `/dhash?a=&b=`, `/pencere`, `/vektor`, `/celiski?gizli=kare-kutu,...`, `/sahi?ad=&parca=`.
Veri seti yoksa 404 + `bos: true`; SAHI aktif model ister (400), GPU işi sürerken 409. Hesap
`servisler/video/kare_demo.py`'de.

## Bu klasör ne için?
HTTP katmanı: Flask blueprint'leri. Her dosya bir konunun route'larını tutar, isteği ayrıştırır, servisi çağırır ve
yanıtı kurar. Refactor Adım 6'da `app.py`'deki 106 route ve WebIsler'in 6 ucu buraya taşındı. **url_prefix yok**:
`frontend/` içindeki HTML/JS'nin çağırdığı adresler aynı kaldı (112 kural).

## İçindeki dosyalar
| Dosya (blueprint) | Karşıladığı adresler (yöntem belirtilmeyen GET) |
|---|---|
| `sayfalar.py` | `/`, `/video`, `/video-etiketle`, `/takip-onizleme`, `/modeller`, `/video-araclari`, `/rapor`, `/kilavuz`, `/al-lab` (+ `/al-lab/ders/<ad>`, `/makale/<no>`, `/makaleler`, `/ozgun`), `/model`, `/sahi`, `/rehber`, `/modela`, `/health`, `/api/surum` |
| `etiketleme.py` | `/api/info`, `/api/image/<ad>`, `/api/labels/<ad>` (GET+POST), `/api/kuyruk`, `/api/durum`, `/api/acikla/<ad>`, `/api/acikla_isi/<ad>`, `/api/kirpinti/<ad>`, `/api/resim/yukle` (POST) |
| `davranis.py` | `/api/davranis.csv`, `/api/davranis_ozet`, `/api/emek.csv` |
| `ekip.py` | `/api/etiketci_ekle`, `/api/etiketci_incele`, `/api/etiketci_erisim`, `/api/etiketci_birak` (POST); `/api/etiketci_incele/<ad>`, `/api/etiketci_ben`, `/api/etiketci_zip` |
| `siniflar.py` | `/api/siniflar`; `/api/siniflar/ekle`, `/yeniden_adlandir`, `/sil`, `/renk` (POST) |
| `aktif_ogrenme.py` | `/api/oncelik` (GET+POST), `/api/model_etiketle`, `/api/oto_kabul`, `/api/oto_kabul_geri`, `/api/test_seti`, `/api/oto_devam`, `/api/analiz_hazirla` (POST); `/api/analiz`, `/api/egri.csv`, `/api/oneri_neden/<ad>` |
| `egitim.py` | `/api/egit`, `/api/iptal`, `/api/mevcut_model_oneri`, `/api/ayarlar`, `/api/egitimler/kaynak`, `/api/bolum` (POST); `/api/egitimler`, `/api/egitim/<id>`, `/api/egitim/<id>/gorsel/<dosya>`, `/api/egitim/<id>/epoch.csv`, `/api/egitim/<id>/agirlik/sil` (POST), `/api/egitim/<id>/ad` (POST), `/api/egitim/karsilastir`, `/api/sistem`, `/api/gpu_oneri` |
| `egitim_pipeline.py` | `/api/yolo_dataset_olustur`, `/api/egitim_pipeline` (POST) ve ikisinin `/durum` (GET), `/iptal` (POST) — WebIsler |
| `modeller.py` | `/api/modeller`, `/api/model/aktif`, `/api/desteklenen_modeller`, `/api/model_indir/durum`; `/api/model/aktif`, `/api/modeller/ekle`, `/api/modeller/sil`, `/api/dis_model`, `/api/model_indir` (POST) |
| `video.py` | `/api/video/bilgi`, `/<vid>/kaynak`, `/<vid>/kare/<no>`, `/<vid>/durum`, `/<vid>/tespit`; `/api/video/yukle`, `/yol`, `/<vid>/baslat`, `/iptal` (POST) |
| `video_etiket.py` | `/api/video_etiket/bilgi`, `/durum`, `/<jid>/dosya/<ad>`; `/baslat`, `/iptal`, `/geri_al` (POST) |
| `arac.py` | `/api/arac/durum`; `/api/arac/video_bilgi`, `/baslat`, `/iptal` (POST) |
| `sahi.py` | `/api/sahi/durum`, `/api/sahi_oneri`, `/api/sahi/onizleme`, `/api/sahi/csv`; `/api/sahi/girdi_sec`, `/api/sahi_tahmin`, `/api/sahi/iptal` (POST) |
| `veri_seti.py` | `/api/veri_seti/durum`, `/api/yollar`, `/api/dataset/saglik`, `/api/rapor`; `/api/veri_seti/sec`, `/api/klasor_sec` (POST), `/api/veri_seti/duzen` (GET, plan), `/api/veri_seti/duzen/tasi` (POST) |

Tabloda olmayan üç blueprint sonradan eklendi ve kendi bölümlerinde anlatılır: `kare_secim.py`, `kare_demo.py` (yukarıda),
`deney.py` (aşağıda "C4 deney uçları"). Güncel sayım (2026-11-25, `create_app().url_map`): 17 blueprint, 135 kural
(+ Flask'ın `static` kuralı). Yukarıdaki "112 kural" Refactor Adım 6 günündeki sayıdır.

`__init__.py` boştur; blueprint'leri `backend.create_app()` kaydeder.

## Buraya ne girer, ne girmez?
Girer: route fonksiyonları, istek ayrıştırma, HTTP yanıtı, yalnızca route'ların kullandığı küçük sabitler
(`VIDEO_MIME`, `VE_DOSYA`, `TAKIP_DOSYA`) ve HTTP yardımcıları (`sinif_liste_yaniti`, `sinif_hazir_mi`). Girmez: uzun
hesaplar (`servisler/`), dosya okuma/yazma (`depolama/`), yetki kuralı (`cekirdek/yetki.py`).

## Bağımlılıklar
`servisler/`, `depolama/`, `cekirdek/`, `utils/` ve `isciler/`'deki sabitleri (`VET`, `TP`, `VA`) import eder.
`egitim_pipeline.py`'deki `gpu_mesgul` ve `WEB_ISLER`'i diğer blueprint'ler kullanır. `api`'yi yalnızca
`backend/__init__.py` (create_app), `run.py` ve testler import eder.

## Dikkat
- Endpoint adları `<blueprint>.<fonksiyon>` biçimindedir (`etiketleme.get_labels`). Etiketçiye açık uçlar
  `cekirdek/yetki.py`'deki `ETIKETCI_UCLARI`'nda bu tam adlarla yazılı; yeni etiketçi ucu eklenirse oraya da yaz,
  yoksa etiketçi 403 alır. Yeni blueprint'e `url_prefix` verme: adresler değişir, arayüz bozulur.
- Route içinde `app` yok: `current_app.static_folder`, `current_app.logger` kullanılır. Arka plan iş parçacığına
  `current_app.logger` (gerçek logger nesnesi) verilir, proxy değil.
- `egitim_pipeline.py`: WebIsler uçları bu blueprint'e kaydolur (yönetici uçları, `ETIKETCI_UCLARI`'nda yok).
  `WebIslerBaglami` yalnızca `CFG`, `KILIT`, `read_classes`, `gpu_mesgul`'u verir; `web_egitim.py` başka ad isterse
  oraya eklenmeli. `read_classes` importu kullanılmıyor görünür ama bağlam `globals()` ile okur.
- `veri_seti_yukle(..., mesgul=gpu_mesgul)`: izleyicinin ekran kartı kontrolü.

## İleride yapılabilecekler
- Bazı route'lar hâlâ orta uzunlukta hesap içeriyor (ör. `etiketleme.info`, `etiketleme.durum`, `video_etiket_baslat`,
  `arac_baslat`); yalnızca plandaki uzun hesaplar (`dataset/saglik`, `acikla`, `kirpinti`, etiket yazma) servise alındı.

## A1 — 2026-11-06

Video başlatma, iş dizini/süreç oluşturmadan sınıf adlarını denetler; uyumsuz modelde açıklayıcı 400 döner. Aktif model metası ortak çıkarım kararına aktarılır; ön genişlik sıfıra zorlanmaz. URL ve yetki listesi değişmedi.


## A2 — Aktif model ve öneriler
`/api/durum` yönetici yanıtında `oneri_model: {model: {kimlik, ad, sha}, eski}` bulunur.
`/api/mevcut_model_oneri`, açıkça seçilmiş hazır ağırlığı da mevcut ölçüm turuyla çalıştırır.
`/api/modeller/ekle` JSON yolunun yanında multipart `dosya` kabul eder; `tam_kare`, `imgsz`, `genislik` metaya gider. Yükleme geçicisi işlem sonunda temizlenir.
SAHI isteğindeki `aktif_model: true`, model yolunu sunucuda iş başlarken aktif kayıttan çözer. Açık dosya yolu seçimi korunur.
URL ve etiketçi izin listesi değişmedi; yenileme işi yönetici yetkisi ister.

## C4 deney uçları

`deney.py`: /api/deney/baslat, /durum, /<jid>/sonuc, /<jid>/iptal. Yalnız yönetici; url_prefix yok.
`egitim_pipeline.gpu_mesgul` st.DENEY süreçlerini de kontrol eder; devam eden eğitimde deney başlatma 409 döner.

## G5 — AL Laboratuvarı sayfası
`sayfalar.py` → `GET /al-lab` (`al_lab_sayfasi`): `frontend/sayfalar/al-lab.html`'i `send_from_directory` ile döndürür.
Yalnız yönetici (ETIKETCI_UCLARI'nda yok). Sayfa yalnız okur: `deney.durum` ve `deney.sonuc` uçlarını çağırır, hiçbir şey yazmaz.

## G2/G3 — Açıklama (XAI) uçları

`aktif_ogrenme.py` → `GET /api/oneri_neden/<path:name>?k=6` (`oneri_neden`): "Bu kareyi neden önerdim?" paneli.
`servisler/aktif_ogrenme/neden.py` tahmin dizinindeki `ozet.json` ve `vektorler.npz`'yi salt okur; hiçbir dosya yazmaz.
Yalnız yönetici (`ETIKETCI_UCLARI`'nda yok).

`etiketleme.py` → `GET /api/acikla_isi/<path:name>` (`acikla_isi`): D-RISE benzeri ısı haritası. Kutu ya `kutu=<sıra>`
(karenin kayıtlı kutuları) ya da `x1,y1,x2,y2` + `cls` (+ `norm=1`) ile verilir; `n` maske sayısıdır (10-2000,
varsayılan 200). Ekran kartını kullanan bir iş sürerken 409, aynı anda başka bir harita hesaplanıyorsa 409,
model/kutu yoksa 400 döner. Yalnız yönetici (`ETIKETCI_UCLARI`'nda yok); dosya yazmaz. Hesap
`servisler/kalite/aciklama.py:isi_haritasi_hesapla`.
`GET /api/kare_demo/sahi` aynı karedeki etiketlere göre normal ve SAHI doğru/yanlış/kaçırılan sayılarını, model adını ve kutu durumlarını döndürür.
`/api/kare_demo/celiski` yanıtı örnek canlandırma işaretini taşır; en büyük etiket kutusu gösterimde öne alınır.
