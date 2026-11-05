# veri

## Bu klasör ne için?
Veri seti iş mantığı: etiketli görüntüleri YOLO eğitim düzenine (train/val/test + data.yaml) dönüştürme ve veri
analizleri. Servis katmanındadır. Refactor Adım 3'te kökteki `veri_hazirla.py` buraya
taşındı; Adım 4'te `app.py`'den `veri_seti.py` ve `ice_aktar.py` geldi.
v5.15: `duzen.py` — tek klasör düzeni (`<ad>/<ad>_veri`, `<ad>_calisma`, `<ad>_egitim`): `proje_koku`,
`veri_klasoru_coz`, `proje_calisma`, `egitim_cikti_varsayilani`, `plan` (dokunmaz), `uygula` (taşır, eski mutlak yolları
`yollari_duzelt` ile tek geçişte düzeltir, hata olursa geri alır). Yalnızca standart kütüphane; kilit/yeniden yükleme
API katmanında. Tuzak: yolları iki ayrı geçişte değiştirmek yeni çalışma yolunu (…/testt3/testt3_calisma) ikinci
kez bozar; desen yol sınırında biter (…/testt3_calisma, …/testt3 araması için eşleşme değildir).

## İçindeki dosyalar
- `veri_hazirla.py` — YOLO veri hazırlama (v5.1): `veri_analiz_et`, `veri_dogru_mu`, `veri_sizintisi_kontrol`,
  `onerilen_oran`, `bolme_yap`, `veri_hazirla` (özgün çözünürlükte kopyalar, data.yaml yazar). Komut satırından da
  çalışır (`main`, `--images --cikti ...`).
- `veri_seti.py` — `veri_seti_yukle(images, ..., *, mesgul)`: yolları çözer, `st.CFG`/`st.DURUM`'u kurar, test setini
  ve kuyruğu hazırlar, izleyiciyi bir kez başlatır. `_veri_yolu_algila`, `_veri_goruntuleri_kontrol`.
- `ice_aktar.py` — `xml_iceri_aktar` (.txt karşılığı olmayan VOC .xml'den YOLO .txt yazar; .xml'e dokunmaz),
  `etiket_taramasi` (okunmayan etiket dosyaları), `etikete_benziyor`.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: veri setini okuyup dönüştüren, bölen, analiz eden iş mantığı. Girmez: HTTP uçları (`api/`), etiket/görüntü
dosyası yolu hesabı (`depolama/`), eğitim (`servisler/egitim/`).

## Bağımlılıklar
`veri_hazirla.py` → `backend.utils.ortak`, PIL, yaml.
Kullananlar: `web_egitim.py` (doğrulama ve web dataset işçisi) ve `egitim_pipeline.py` (`veri_hazirla`).
`veri_seti` → `cekirdek` (durum, config), `depolama/`, `servisler/ayarlar`, `servisler/aktif_ogrenme/` (kuyruk, test_seti,
davranis), `servisler/ekip/etiketci`, `servisler/egitim/tur`, `ice_aktar`; `ice_aktar` → `cekirdek.durum`, `depolama/`,
`servisler/ayarlar`. Kullananları: `run.py` (`main`), `api/veri_seti.py`, `egitim/tur`.

## Dikkat
- `veri_seti_yukle`'nin `mesgul` argümanı zorunlu (yalnızca adla): izleyicinin ekran kartı kontrolüdür
  (`api/egitim_pipeline.gpu_mesgul`). Testler de bunu verir.
- Web dataset işi ayrı süreçte çalışır (`web_egitim.py` işçisi); buradaki kod sunucunun global durumuna erişmez.
- Komut satırı kullanımı artık modül yoluyla: `python -m backend.servisler.veri.veri_hazirla --images ... --cikti ...`
  (proje kökünden).

## İleride yapılabilecekler
- `veri_hazirla.py` dosya okuma/yazmasını kendi içinde yapar; ileride `depolama/`'ya ayrılabilir (bu refactor'da bilerek ayrılmadı).
- Kullanılmayan `dataset_islemleri.py` 2026-11-06 ölü kod temizliğinde silindi.
