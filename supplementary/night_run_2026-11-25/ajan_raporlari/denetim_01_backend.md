# Denetim 01 — Backend (Flask, mimari, veri güvenliği, veri kaybı)

Tarih: 2026-11-25 (gece) · Ajan: denetçi-backend · Kapsam: `backend/api`, `cekirdek`, `depolama`, `servisler`, `isciler` (süreç yönetimi), `utils`, `run.py`

**Hiçbir kaynak dosya değiştirilmedi, hiçbir hata düzeltilmedi.** Yeniden üretimler kod kopyası `gece_2026-11-25/gecici/uygulama_P` üzerinde, Flask `test_client` ile ve geçici veriyle yapıldı (sunucu başlatılmadı, kopyanın dosyalarına ve `veri_klasoru.json`'a yazılmadı — betik sonunda özet karşılaştırıldı).

Yeniden üretim betikleri ve ham çıktılar:

- `gece_2026-11-25/gecici/denetci_backend/repro.py` → `repro_sonuc.json` (R1–R5, R7–R9)
- `gece_2026-11-25/gecici/denetci_backend/repro2.py` → `repro2_sonuc.json` (R6, R10)

Çalıştırma (proje üst klasöründen, PowerShell):

```
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
.\.venv-test\Scripts\python.exe .\gece_2026-11-25\gecici\denetci_backend\repro.py
.\.venv-test\Scripts\python.exe .\gece_2026-11-25\gecici\denetci_backend\repro2.py
```

Etiketler: **DOĞRULANDI** = çalıştırıp gördüm · **KOD OKUMA** = koddan açık, çalıştırmadım · **ŞÜPHE** = emin değilim · **BİLİNEN** = `docs/KNOWN_ISSUES.md` / `AKTIF_SORUNLAR.txt`'te zaten var.

## Özet tablo

| No | Önem | Etiket | Başlık | Dosya:satır |
|---|---|---|---|---|
| 1 | KRİTİK | DOĞRULANDI | Etiketçi, dosya adının büyük/küçük harfini değiştirerek sahiplik ve test seti korumasını atlıyor; yöneticinin ve test setinin etiketlerini siliyor | `backend/depolama/goruntuler.py:32-40`, `backend/servisler/etiketleme.py:49-72`, `backend/api/etiketleme.py:159-198` |
| 2 | KRİTİK | DOĞRULANDI (CSRF/Host atlatması) + KOD OKUMA (kod çalıştırma zinciri) | Yönetici CSRF koruması alt dize eşleşmesiyle atlatılıyor, Host başlığı denetlenmiyor (DNS rebinding); kötü bir web sayfası yönetici uçlarını çağırabiliyor | `backend/cekirdek/yetki.py:47-51`, `backend/servisler/ekip/etiketci.py:310-314` |
| 3 | YÜKSEK | DOĞRULANDI | "Doğrudan" yetkili etiketçi, sahip kaydı olmayan mevcut etiketi (içe aktarılmış veri seti, XML, otomatik kabul) tek istekle ezebiliyor | `backend/servisler/etiketleme.py:64-68` |
| 4 | YÜKSEK | DOĞRULANDI | "Otomatik kabulü geri al", sonradan elle düzeltilmiş etiketleri de yedeksiz siliyor | `backend/api/aktif_ogrenme.py:219-233`, `backend/api/etiketleme.py:209-212` |
| 5 | YÜKSEK | DOĞRULANDI (araya girme benzetimiyle) | Veri seti değiştirilirken kilit yok: eski veri setinin `DURUM`'u yeni veri setinin `durum.json`'una yazılabiliyor | `backend/servisler/veri/veri_seti.py:79-93`, `backend/api/veri_seti.py:71-139` |
| 6 | ORTA | DOĞRULANDI | `metin_yaz` geçici dosya adı yalnız PID içeriyor: aynı dosyaya eşzamanlı yazımların bir kısmı 500 ile düşüyor (etiket, `durum.json`) | `backend/utils/ortak.py:69-81` |
| 7 | ORTA | DOĞRULANDI (ezme) + KOD OKUMA (yarış) | Model ön etiketi yazılırken hedefte etiket var mı bakılmıyor; koruma yalnız 2 sn'lik önbellek ve kilitsiz kayıt | `backend/servisler/aktif_ogrenme/model_etiket.py:65-85,106-117` |
| 8 | ORTA | DOĞRULANDI | Bozuk/yarım `etiketci.json` sessizce boş sayılıyor; ilk kayıtta üzerine yazılıp etiketçiler, sahiplik ve inceleme kayıtları kayboluyor | `backend/servisler/ekip/etiketci.py:57-75` |
| 9 | ORTA | KOD OKUMA | "Tek klasörde topla" taşıması: süreç ortada ölürse geri alma yok; yol düzeltme hatası taşımadan sonra geliyor ve yakalanmıyor | `backend/servisler/veri/duzen.py:153-160,184-216`, `backend/api/veri_seti.py:175-183` |
| 10 | ORTA | KOD OKUMA | Kullanıcının verdiği `.pt` güvensiz pickle ile yükleniyor (`weights_only=False`, `YOLO()`) | `backend/servisler/model/model_kutuphane.py:100-108`, `backend/api/modeller.py:23-70,111-142` |
| 11 | ORTA | KOD OKUMA / ŞÜPHE | "Yerel mi" kontrolü hata durumunda açık: başlık eklemeyen bir vekil/tünel arkasında her uzak ziyaretçi yönetici olur | `backend/servisler/ekip/etiketci.py:310-314`, `run.py:53-58` |
| 12 | ORTA | KOD OKUMA | Sunucu kapanınca işçi süreçler öldürülmüyor (yetim eğitim); web pipeline iptali sert sonlandırma, yarım çıktı kalıyor | `backend/servisler/egitim/tur.py:207-213`, `backend/servisler/veri/veri_seti.py:109-112`, `backend/servisler/egitim/web_egitim.py:143-157` |
| 13 | DÜŞÜK | DOĞRULANDI | Etiketçi test karelerinin görüntüsünü ve kırpıntısını alabiliyor (rol denetimi yalnız etiket uçlarında) | `backend/api/etiketleme.py:86-101,329-339` |
| 14 | DÜŞÜK | DOĞRULANDI | İstek gövdesi/yükleme boyut sınırı yok (`MAX_CONTENT_LENGTH = None`) | `backend/__init__.py:20` |
| 15 | DÜŞÜK | KOD OKUMA | XML/LabelMe içe aktarma `classes.txt`'yi yedeksiz ve atomik olmayan biçimde yazıyor | `backend/servisler/veri/ice_aktar.py:62-63` |
| 16 | DÜŞÜK | KOD OKUMA | `etiketci_zip`: aynı sade ada düşen iki etiketçi aynı zip dosyasını paylaşıyor; hatalar çıplak `except` ile yutuluyor | `backend/api/ekip.py:132-147` |
| 17 | DÜŞÜK | KOD OKUMA | `AYAR_ADI` sözlüğünde kopyala-yapıştır kalıntısı; `video_etiket_baslat` içinde erişilemeyen dallar | `backend/servisler/ayarlar.py:62-65`, `backend/api/video_etiket.py:68-125` |
| 18 | DÜŞÜK | KOD OKUMA | Mimari: katman ihlalleri, tekrar eden süreç başlatma ve "atomik yazım" kodları, geniş `except` kullanımı (öneri listesi) | bkz. bölüm 18 |

Sayım: KRİTİK 2 · YÜKSEK 3 · ORTA 7 · DÜŞÜK 6.

Olumlu doğrulamalar (hata bulunmadı): yol geçişi denemeleri (bölüm "Sınanan ve sağlam çıkanlar").

---

## 1. KRİTİK — Etiketçi, dosya adının harf büyüklüğünü değiştirerek korumaları atlıyor · DOĞRULANDI

**Açıklama.** Windows dosya sistemi büyük/küçük harfe duyarsız; uygulamanın bütün yetki tabloları ise kare adını **birebir** dize olarak kullanıyor. `find_image("A.PNG")` diskteki `a.png`'yi buluyor, ama `rol("Test.png")` test kümesinde `test.png` aradığı için "havuz" diyor, `depo.sahip("A.PNG")` kayıt bulamıyor, rezervasyon da ayrı bir anahtar oluyor. Sonuç: "doğrudan" yetkili bir etiketçi, listede hiç görmediği kareler için adı farklı harflerle yazarak yöneticinin etiketini ve **test seti etiketini** ezebiliyor; "inceleme" yetkili etiketçi de test karesinin kutularını okuyabiliyor.

**Kanıt.**

`backend/depolama/goruntuler.py:32-40`
```python
def find_image(name):
    ...
    p = images / name
    if p.parent != images or p.suffix.lower() not in O.IMG_EXTS or not p.exists():
        abort(404)
    return p
```
`backend/servisler/aktif_ogrenme/kuyruk.py:60-65` (birebir küme üyeliği)
```python
def rol(ad):
    if ad in st.ROL["test"]:
        return "test"
```
`backend/servisler/etiketleme.py:58-68`
```python
    if r != "havuz":
        return (jsonify(error="Test ve tampon kareleri yalnızca yönetici tarafından etiketlenir."), 403), None
    ...
    sahip = depo.sahip(name) if lab else None
```

**Yeniden üretim.** `repro2.py` → `R10_buyuk_kucuk_harf_ile_yetki_atlatma`. Yönetici `a.png` ve `test.png`'yi etiketler; tünel başlıklarıyla (`Cf-Connecting-Ip`) gelen "doğrudan" etiketçi:

| İstek | Sonuç |
|---|---|
| `POST /api/labels/a.png` | 403 (beklenen) |
| `POST /api/labels/test.png` | 403 (beklenen) |
| `GET /api/labels/TEST.PNG` | **200**, test karesinin kutuları dönüyor |
| `POST /api/labels/A.PNG` `{"boxes": []}` | **200**, `a.txt` boşaldı |
| `POST /api/labels/Test.png` `{"boxes": []}` | **200**, `test.txt` boşaldı |

Ek gözlem: `os.replace` diskteki dosya adının harflerini de değiştirdi (`a.txt` → `A.txt`), sahiplik tablosuna `A.PNG` ve `Test.png` adlı ikinci kayıtlar eklendi.

**Etki.** Uzak (yarı güvenilen) kullanıcı, yetkisi olmayan etiketleri ve ölçümün dayandığı test setini yedeksiz silebilir/değiştirebilir; test seti bozulursa bütün mAP ölçümleri sessizce yanlış olur. Etiketin yedeği alınmıyor.

**Öneri (uygulanmadı).** `find_image` içinde adı klasör listesindeki gerçek adla eşleştirip **gerçek adı** döndürmek (ör. `goruntu_adlari()` içinde birebir üyelik; yoksa 404) ve tüm uçların bu kanonik adı kullanması. Kısa adlar (8.3) ve sondaki nokta/boşluk da aynı sınıftan; birebir üyelik hepsini kapatır.

---

## 2. KRİTİK — Yönetici CSRF koruması atlatılıyor, Host başlığı denetlenmiyor · DOĞRULANDI (atlatma) / KOD OKUMA (kod çalıştırma zinciri)

**Açıklama.** Yönetici kimliği "istek 127.0.0.1'den geldi ve vekil başlığı yok" demek. Yöneticinin tarayıcısı da 127.0.0.1'den bağlandığı için, yöneticinin gezdiği herhangi bir web sayfasının bu sunucuya gönderdiği istek yönetici isteğidir. Tek savunma şu kontrol:

`backend/cekirdek/yetki.py:47-51`
```python
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and yerel_mi(request):
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if origin and "127.0.0.1" not in origin and "localhost" not in origin:
            return jsonify(error="Geçersiz kaynak (CSRF koruması)."), 403
```
Üç zayıflık:

1. **Alt dize eşleşmesi.** `http://localhost.evil.example` ya da `http://127.0.0.1.evil.example` "localhost" / "127.0.0.1" içerdiği için geçer. `Referer` kullanıldığında sorgu dizesindeki `?localhost` bile yeter.
2. **Host başlığı hiç denetlenmiyor.** DNS rebinding ile `localhost.evil.example:5000` adı 127.0.0.1'e çevrilirse sayfa uygulamayla aynı kaynak olur: GET yanıtlarını okur, POST'ları da (1. madde sayesinde) geçer.
3. **`get_json(force=True)`** kullanan uçlar `text/plain` gövdeyi JSON kabul ediyor; tarayıcı ön kontrol (preflight) yapmadan gönderir.

**Yeniden üretim.** `repro.py` → `R3_csrf_origin_alt_dize_ve_dns_rebinding`:

| İstek (127.0.0.1'den, vekil başlığı yok) | Sonuç |
|---|---|
| `POST /api/labels/a.png`, `Origin: http://evil.example`, `text/plain` | 403 (koruma çalışıyor) |
| aynı istek, `Origin: http://localhost.evil.example` | **200**, etiket dosyası boşaldı |
| `POST /api/siniflar/ekle`, `Origin: http://127.0.0.1.evil.example:5000` | **200**, `classes.txt`'ye sınıf eklendi |
| `POST /api/etiketci_ekle`, `Referer: http://evil.example/x?localhost`, `text/plain` | **200** |
| `GET /api/yollar`, `Host: localhost.evil.example:5000` | **200**, bilgisayardaki klasör yolları |
| `POST /api/etiketci_ekle`, `Host` ve `Origin` = `localhost.evil.example:5000` | **200**, yanıtta etiketçi **anahtarı** var |

**Etki.** Program açıkken yönetici kötü niyetli bir sayfayı açarsa o sayfa: etiket silebilir/değiştirebilir, sınıf ekleyebilir, veri klasörünü değiştirebilir, kendine "doğrudan" yetkili etiketçi anahtarı üretebilir (rebinding ile anahtarı okuyup tünel adresinden kalıcı erişim alır), `/api/video/yol` + `/api/video/<vid>/kaynak` ile video uzantılı dosyaları okuyabilir.
**Kod çalıştırma zinciri (KOD OKUMA, çalıştırılmadı):** `/api/modeller/ekle` çok parçalı (multipart) dosya kabul ediyor; `MK.ekle` → `sinif_adlari` → torch'suz okuyucu ad bulamazsa alt süreçte `YOLO(dosya)` / `torch.load(..., weights_only=False)` (bulgu 10). Kötü sayfanın yüklediği hazırlanmış bir `.pt`, yöneticinin bilgisayarında kod çalıştırabilir. Bu zinciri uçtan uca denemedim; iki halkası ayrı ayrı koddan açık.

**Öneri (uygulanmadı).** (a) `Origin`/`Referer`'ı ayrıştırıp ana bilgisayar adını **tam eşitlikle** karşılaştırmak (`127.0.0.1`, `localhost`, `[::1]` + port); (b) `request.host`'u aynı izinli listeyle (ve açık tünel adresi / `public_url` ile) doğrulamak; (c) yönetici için açılışta üretilen gizli bir belirteç (çerez + başlık) istemek — o zaman "yerel = yönetici" varsayımı da gerekmez (bulgu 11).

---

## 3. YÜKSEK — "Doğrudan" etiketçi, sahip kaydı olmayan mevcut etiketi ezebiliyor · DOĞRULANDI

**Açıklama.** Kare listesi (`/api/info`) ile sunucu denetimi aynı koşulu kullanmıyor. Liste, başkasına ait **ya da sahipsiz** etiketli kareyi etiketçiden gizliyor; sunucu denetimi ise sahipsiz (`None`) etiketi serbest bırakıyor.

`backend/api/etiketleme.py:65` (liste): `if lab and ad not in mset and sahip != k["anahtar"]:` → gizle
`backend/servisler/etiketleme.py:64-68` (denetim):
```python
    sahip = depo.sahip(name) if lab else None
    ikili = lab and name not in mset and sahip not in (None, k["anahtar"]) and (...)
    if lab and name not in mset and sahip not in (None, k["anahtar"]) and not ikili:
        return (jsonify(error=f"Bu kareyi {depo.ad(sahip)} etiketledi."), 403), None
```
Sahip kaydı yalnız arayüzden kaydedilince yazılıyor. Sahipsiz etiketler: önceden etiketli açılan veri seti (en yaygın durum), XML/LabelMe içe aktarma, otomatik kabul (`model_etiketi_yaz` sahip yazmıyor, kare `model_etiket` listesinde de değil), `etiketci.json` kaybolduktan sonraki her şey (bulgu 8).

**Yeniden üretim.** `repro.py` → `R1_etiketci_sahipsiz_etiketi_ezer`: `a.txt` önceden var (iki kutu), sahip kaydı yok. Etiketçinin listesi `["b.png"]` (a.png gizli); yine de `POST /api/labels/a.png {"boxes": []}` → **200**, dosya boşaldı, yedek yok.

**Etki.** Arayüzü kullanan etiketçi bunu göremez; adresi elle çağıran (ya da eski sekmesi açık kalan) "doğrudan" etiketçi bütün içe aktarılmış etiketleri silebilir. "İnceleme" yetkisinde yazım ayrı dosyaya gider ve onayda `temel` özeti uyuşmadığı için 409 döner — orada veri kaybı yok.

**Öneri (uygulanmadı).** Denetimi listeyle aynı kurala çekmek: etiket varsa ve kare `model_etiket`'te değilse yalnız `sahip == kendi anahtarı` (ya da ikili) kabul; ayrıca her üzerine yazmadan önce eski `.txt`'yi çalışma klasöründe yedeklemek.

---

## 4. YÜKSEK — "Otomatik kabulü geri al" elle düzeltilmiş etiketi siliyor · DOĞRULANDI

**Açıklama.** Otomatik kabul edilen kareler `oto_kabul_kareler` listesinde tutuluyor; geri alma bu listedeki her karenin etiket dosyasını siliyor. Kullanıcı bu karelerden birini açıp elle düzeltip kaydettiğinde kare yalnız `model_etiket` listesinden çıkarılıyor, `oto_kabul_kareler`'den çıkarılmıyor.

`backend/api/aktif_ogrenme.py:222-230`
```python
        for ad in st.DURUM.get("oto_kabul_kareler", []):
            try:
                label_path(ad).unlink(missing_ok=True)
```
`backend/api/etiketleme.py:209-212` (kayıt sonrası temizlik yalnız `model_etiket` için)
```python
        if name in st.DURUM.get("model_etiket", []):
            st.DURUM["model_etiket"] = [a for a in st.DURUM["model_etiket"] if a != name]
```

**Yeniden üretim.** `repro.py` → `R2_...`: `oto_kabul_kareler=["a.png"]`; yönetici `POST /api/labels/a.png` ile yeni kutu kaydeder (200, sahip = yönetici); kare hâlâ listede; `POST /api/oto_kabul_geri` → `{"ok": true, "sayi": 1}`, **`a.txt` artık yok**.

**Etki.** İnsan emeği yedeksiz siliniyor (çöp kutusuna gitmiyor). Docstring "kullanıcı sonucu beğenmezse" diyor: tam da bazı kareleri düzelttikten sonra kalanları geri almak isteyen kullanıcıyı vurur. Aynı liste video geri almada temizleniyor (`video_etiket.py:193`), elle kayıtta temizlenmiyor.

**Öneri (uygulanmadı).** `save_labels` içinde kareyi `oto_kabul_kareler`'den de çıkarmak; geri almada silmek yerine `video_etiket/geri_alinan` örneğindeki gibi taşımak; silmeden önce dosyanın hâlâ otomatik yazılan içerikle aynı olduğunu (özet) doğrulamak.

---

## 5. YÜKSEK — Veri seti değişirken eski `DURUM` yeni veri setinin `durum.json`'una yazılabiliyor · DOĞRULANDI (araya girme benzetimiyle)

**Açıklama.** `veri_seti_yukle` paylaşılan `st.CFG` ve `st.DURUM`'u `st.KILIT` tutmadan değiştiriyor; `/api/veri_seti/sec` de kilidi almıyor (yalnız `duzen/tasi` alıyor). Sıra: önce `CFG["calisma"]` yeni klasöre çevriliyor, birkaç satır **sonra** `DURUM` temizlenip yeni klasörün `durum.json`'u okunuyor. Arada `durum_yaz()` çağıran herhangi bir iş parçacığı (2 sn'de bir çalışan izleyici, bir etiket kaydı) eski veri setinin durumunu yeni veri setinin dosyasına yazar; hemen ardından o dosya geri okunur.

`backend/servisler/veri/veri_seti.py:79-93`
```python
    st.CFG.update(images=images, labels=labels, calisma=cal, ...)
    st.CFG["veri_modu"] = _veri_modu_bul(images, labels)
    ...
    st.DURUM.clear()
    st.DURUM.update(O.json_oku(cal / "durum.json", {}) or {})
```

**Yeniden üretim.** `repro2.py` → `R6_...deterministik`. A veri seti yüklü ve `turlar=[{"tur":99,"isaret":"A_VERISI"}]`, `model_etiket=["a.png"]`. B yüklenirken pencere içinde (satır 85'teki `_veri_modu_bul` çağrısı sarılarak) kilit altında bir `durum_yaz()` yapılır — izleyicinin yapacağı şeyin aynısı. Sonuç: B yüklendikten sonra `st.DURUM["turlar"]` A'nın turunu, `model_etiket` A'nın karesini içeriyor ve `B_calisma/durum.json` diskte A'nın verisini taşıyor.
Dürüstlük notu: araya girmeyi ben yerleştirdim; gerçek iş parçacıklarıyla denediğim sürüm (ilk `R6`) bu yarışı göremeden bulgu 6'daki geçici dosya çakışmasına takıldı. Gerçek kullanımda pencere milisaniyeler düzeyinde; olasılık düşük, sonuç ağır.

**Etki.** Yeni veri setinin eğitim geçmişi, test seti listesi, M kare listesi ve kuyruk kaydı eskisiyle değişir (B'nin kendi `durum.json`'u ezilir, yedeği yok). Yanlış `model_etiket` listesi, sonraki turda `m_etiketlerini_yenile` üzerinden yanlış karelerin etiketlerini yeniden yazdırabilir.

**Öneri (uygulanmadı).** `veri_seti_yukle`'nin tamamını `st.KILIT` altında çalıştırmak (izleyici zaten aynı kilidi alıyor) ve yeni `CFG` ile `DURUM`'u yerel değişkende hazırlayıp tek adımda yayımlamak.

---

## 6. ORTA — `metin_yaz` geçici dosyası aynı süreçte çakışıyor · DOĞRULANDI

**Açıklama.** Atomik yazım doğru fikirle yapılmış (geçici dosya + `os.replace`, Windows için yeniden deneme), ama geçici adın tek ayırıcı parçası süreç kimliği. Sunucu `threaded=True` tek süreç olduğundan aynı dosyaya yazan iki iş parçacığı aynı geçici dosyayı kullanıyor.

`backend/utils/ortak.py:72-81`
```python
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(metin, encoding="utf-8")
    for deneme in range(40):
        try:
            os.replace(gecici, yol)
            return
        except PermissionError:
            time.sleep(0.05)
```
`FileNotFoundError` (öteki iş parçacığı geçici dosyayı çoktan taşıdı) ve `write_text` sırasındaki `PermissionError` yakalanmıyor.

**Yeniden üretim.** `repro.py` → `R4`: 8 iş parçacığı × 150 yazım, aynı hedef → 1200 yazımın **58'i istisna** (47 `FileNotFoundError`, 11 `PermissionError`). `R4b`: aynı kareye 6 istemciden 360 `POST /api/labels/a.png` → **46'sı HTTP 500**. Son dosya her seferinde tutarlıydı (yarım/karışık içerik görmedim), geride geçici dosya kalmadı.

**Etki.** Dosya bozulmuyor; ama kayıt isteği reddediliyor. Aynı kareyi iki sekmede açan yönetici ya da aynı anda `durum.json` yazan izleyici + istek için geçerli (`durum_yaz` da `metin_yaz` kullanır). `save_labels`'ta etiket yazıldıktan sonra `durum_yaz` düşerse yanıt 500 olur ama etiket yazılmıştır; bellekteki liste güncel, diskteki `durum.json` eski kalır (sunucu o an kapanırsa kare yeniden "M" görünür — bkz. bulgu 7).
İlgili tasarım eksiği (KOD OKUMA): eşzamanlı kayıtta sürüm/özet denetimi yok, son yazan kazanır; etiketçiler arası çakışmayı rezervasyon önlüyor ama yönetici, etiketçinin açık tuttuğu kareyi kaydedebilir (`etiketci_kare_kontrol` yalnız etiketçi için çalışır).

**Öneri (uygulanmadı).** Geçici ada iş parçacığı kimliği ya da rastgele ek koymak (`onizleme()` zaten `pid.thread_id` kullanıyor: `servisler/etiketleme.py:43`); aynı kusur `Depo._kaydet`, `inceleme_yaz`, `ikinci_yaz`, `web_egitim.atomik_yaz`, `goruntu_yaz`'da sabit `.tmp` adıyla var — tek bir ortak yardımcıya indirmek.

---

## 7. ORTA — Model ön etiketi var olan etiketin üzerine yazabiliyor · DOĞRULANDI (ezme) / KOD OKUMA (yarış)

**Açıklama.** `model_etiketi_yaz` hedef `.txt` var mı diye bakmadan yazıyor; "yalnız etiketsiz kareler" güvencesi çağıranın elindeki listeye (`model_etiketlenebilir`) ve o da 2 sn'lik `etiketli_kume()` önbelleğine dayanıyor.

`backend/servisler/aktif_ogrenme/model_etiket.py:82-84`
```python
    O.metin_yaz(label_path(ad), "\n".join(satir) + ("\n" if satir else ""))
    etiket_degisti()
    return True
```

**Yeniden üretim.** `repro.py` → `R9`: önbellek tazeyken etiket klasörüne dışarıdan `a.txt` konur (başka program, kopyalama, eşitleme aracı); `model_etiketi_yaz("a.png", ...)` → `True`, elle etiketin yerinde modelin tek kutusu var.

**Koddan görülen diğer yollar (çalıştırılmadı).**
- `save_labels` etiketi `st.KILIT` dışında yazıyor (`api/etiketleme.py:196`), `model_etiketle` / `oto_kabul` ise kilit altında liste çıkarıp yazıyor. Liste çıkarıldıktan sonra gelen bir kayıt, hemen ardından modelin etiketiyle ezilebilir ve kare "M" olarak işaretlenir. Dar pencere.
- `save_labels`'ta `etiket_yaz` başarılı olup ardından `depo.sahip_yaz` (`Depo._kaydet`, Windows'ta yeniden denemesiz `replace`) hata verirse istek 500 ile biter ve kare `model_etiket` listesinde **kalır**; sonraki tur bitişinde `m_etiketlerini_yenile()` (`tur.py:279`) kullanıcının düzelttiği etiketi yeni modelin önerisiyle yeniden yazar.

**Öneri (uygulanmadı).** `model_etiketi_yaz` içinde: kare `model_etiket` listesinde değilse ve dosya varsa yazmamak; `save_labels`'ın "etiketi yaz + listeleri güncelle" bölümünü tek kilit altında toplamak ve liste güncellemesini dosya yazımından önce yapmak.

---

## 8. ORTA — Bozuk `etiketci.json` sessizce sıfırlanıyor · DOĞRULANDI

`backend/servisler/ekip/etiketci.py:63-75`
```python
        try:
            v = json.loads(self.yol.read_text(encoding="utf-8"))
            ...
        except (OSError, ValueError):
            pass
    def _kaydet(self):
        gecici = self.yol.with_suffix(".tmp")
        gecici.write_text(json.dumps(self.veri, ensure_ascii=False, indent=1), encoding="utf-8")
        gecici.replace(self.yol)
```
**Yeniden üretim.** `repro.py` → `R7`: dosya yarıya kesilir; yeni `Depo` 0 etiketçi / 0 sahip ile açılır, uyarı yok; ilk `ekle()` bozuk dosyanın üzerine yazar, klasörde yedek yok.

**Etki.** Bütün davet anahtarları geçersizleşir, bekleyen inceleme kayıtları (dosyaları `inceleme/` altında kalsa da) görünmez olur ve sahiplik tablosu boşalır — sahiplik boşalınca bulgu 3 bütün etiketler için geçerli hâle gelir. `OSError` de aynı dala düştüğü için dosyanın o an okunamaması (antivirüs, eşitleme) bile aynı sonucu verir. Aynı kalıp `durum.json` için de var: `O.json_oku(..., {}) or {}` (`veri_seti.py:93`) bozuk dosyayı boş durum sayar ve `durum_yaz()` üzerine yazar (KOD OKUMA).

**Öneri (uygulanmadı).** Dosya var ama okunamıyorsa/bozuksa onu `*.bozuk-<zaman>` adıyla kenara alıp açıkça uyarmak; "dosya yok" ile "dosya bozuk" durumlarını ayırmak.

---

## 9. ORTA — "Tek klasörde topla" taşıması yarıda kalırsa · KOD OKUMA

Olumlu: hedef varsa üzerine yazılmıyor, `OSError`'da ters sırayla geri alınıyor, kayıt dosyası tutuluyor. Açık kalanlar:

1. **Süreç ölürse geri alma yok.** Geri alma yalnız `except OSError` içinde (`duzen.py:197-212`). Kapatma/elektrik kesintisi/başka istisna durumunda dosyaların bir kısmı `<kök>/<kök>_veri`'de, kalanı kökte kalır; kayıt `"durum": "basladi"` olarak durur ve açılışta bunu okuyup tamamlayan/geri alan kod yok. Sonraki açılışta `plan()` bunu "karışık" sayar (`duzen.py:82-90`), kullanılan veri `_veri` klasörüdür, kökte kalan resimler ve etiketleri görünmez (BİLİNEN uyarı metni var, ama yarıda kalma senaryosu belgelenmemiş). Veri silinmiyor; elle toplanması gerekiyor.
2. **Yol düzeltme taşımadan sonra ve korumasız.** `yollari_duzelt` taşıma tamamlandıktan sonra çağrılıyor (`duzen.py:214`); içindeki `p.write_text(...)` (`:158`) `try` dışında. Bir dosya kilitliyse `PermissionError` (bir `OSError`) API'de 409 olarak döner (`api/veri_seti.py:181-182`), fakat taşıma yapılmıştır, `veri_seti_yukle` çağrılmamıştır: bellekteki `CFG` artık boş olan eski klasörü gösterir, kayıt "basladi" kalır.
3. `yollari_duzelt` dosyaları yerinde yazıyor (atomik değil): `durum.json` yazılırken kesinti olursa dosya yarım kalır → bulgu 8'deki sessiz sıfırlama.

**Öneri (uygulanmadı).** Açılışta `duzen_tasima_kaydi.json` "basladi" ise kullanıcıya devam/geri al seçeneği sunmak; `yollari_duzelt`'i `metin_yaz` ile atomik yapmak ve hatasını taşımadan ayrı raporlamak (taşıma başarılı + N dosyada yol düzeltilemedi).

---

## 10. ORTA — Kullanıcının verdiği `.pt` güvensiz pickle ile yükleniyor · KOD OKUMA

`backend/servisler/model/model_kutuphane.py:100-108`
```python
    kod = ("import json,sys\n"
           "try:\n"
           " from ultralytics import YOLO\n n=YOLO(sys.argv[1]).names\n"
           "except Exception:\n"
           " import torch\n c=torch.load(sys.argv[1],map_location='cpu',weights_only=False)\n ..."
```
Önce torch'suz kısıtlı okuyucu deneniyor (`utils/cikarim.pt_sinif_adlari`, iyi), ama o ad bulamazsa dosya tam pickle olarak açılıyor; eğitim/ölçüm/video işçileri de modeli `YOLO()` ile yüklüyor. `.pt` dosyası açılırken içindeki kod çalışır: internetten indirilmiş ya da bir arkadaştan gelen "best.pt" yöneticinin hesabıyla kod çalıştırabilir. Bu Ultralytics kullanan her araçta ortak bir risk; burada önemi, bulgu 2 ile birleşince dosyanın yönetici haberi olmadan yüklenebilmesi. Alt süreçte çalışması sunucuyu korumaz (aynı kullanıcı hesabı).
Komut enjeksiyonu yönünden: bütün `subprocess` çağrıları liste biçiminde, `shell=True` yok; kullanıcı girdisi komut satırına yalnız dosya yolu olarak giriyor — sorun görmedim.

**Öneri (uygulanmadı).** Arayüzde "yalnız güvendiğin modelleri ekle" uyarısı; ad okumada tam yüklemeye düşmek yerine "sınıf adları okunamadı" demek; mümkünse `weights_only=True` + Ultralytics'in izinli sınıf listesi.

---

## 11. ORTA — "Yerel mi" kontrolü hata durumunda açık · KOD OKUMA / ŞÜPHE

`backend/servisler/ekip/etiketci.py:310-314`
```python
def yerel_mi(istek):
    if istek.remote_addr not in ("127.0.0.1", "::1"):
        return False
    return not any(b in istek.headers for b in VEKIL_BASLIKLARI)
```
Doğrulanan: `X-Forwarded-For` ya da `Cf-Connecting-Ip` taşıyan istek anahtarsız 403 alıyor (`repro.py` R5: `XFF_ile_yerel: 403`, `anahtarsiz_uzak: 403`); başlığa güvenilip yönetici **yapılmıyor**, yalnız yöneticilik düşürülüyor — yön doğru. Cloudflare bu başlıkları her isteğe eklediği için hızlı tünelde uzak ziyaretçi yönetici olamaz.

Zayıf nokta varsayımın kendisi: güvenlik, aradaki vekilin beş başlıktan birini eklemesine bağlı. `--public-url` "ayrı çalışan kalıcı tünel" için var (`run.py:53-58`); o tünel Cloudflare değilse ve başlık eklemiyorsa (ör. `ssh -R` ters yönlendirme, başlık ayarı yapılmamış nginx) **her uzak ziyaretçi yönetici** olur. Hangi araçların hangi başlığı eklediğini bu oturumda denemedim (ŞÜPHE). Ayrıca aynı bilgisayardaki başka her kullanıcı/süreç yöneticidir (tek kullanıcılı masaüstünde kabul edilebilir).
Çerez: `HttpOnly`, `SameSite=Lax`, `Secure` yalnız https algılanırsa (`sayfalar.py:24`) — uygun. Anahtar ilk istekte adres çubuğunda (`?anahtar=`) taşınıyor, sonra çereze alınıp adresten siliniyor; anahtarların süresi dolmuyor, deneme sınırı yok (72 bit rastgelelik yeterli).

**Öneri (uygulanmadı).** Tünel ya da `public_url` etkinken yöneticilik için ayrıca gizli belirteç istemek (bulgu 2 ile aynı çözüm).

---

## 12. ORTA — İşçi süreçlerin yaşam döngüsü · KOD OKUMA

- **Yetim süreç.** `atexit` yalnız tünel için kayıtlı (`servisler/tunel.py:50`). Sunucu kapanınca eğitim / video / kare seçimi / web pipeline işçileri çalışmaya devam eder. Yeniden açılışta `veri_seti_yukle` yarım turu `sonuc.json` yoksa "iptal" diye işaretler (`veri_seti.py:109-112`) ve iptal bayrağını **siler** (`:107-108`); yetim süreç GPU'da eğitmeyi sürdürür, sunucu onu görmediği için `gpu_mesgul()` boş döner ve otomatik eğitim ikinci bir süreci aynı GPU'da başlatabilir (6 GB VRAM'de çökme). Yetim süreç sonradan `sonuc.json` yazsa da kimse okumaz. (KNOWN_ISSUES'taki "iş durumu bellekte" maddesi yalnız SAHI / indirme / web pipeline'ın **görünürlüğünü** anlatıyor; yetim sürecin GPU'yu tutması ve "iptal" işaretlenmesi orada yok.)
- **Sert iptal.** Web pipeline iptali `proc.terminate()` (`web_egitim.py:143-157`); Windows'ta bu anında sonlandırmadır: yarım kopyalanmış veri seti çıktı klasöründe kalır ve bir sonraki başlatma "Çıktı boş değil" diye reddeder (`web_egitim.py:46-47`). Kaynak veri kopyalanarak işlendiği için kayıp yok. Aktif öğrenme turunda nazik iptal 30 sn sonra `p.kill()` oluyor (`tur.py:341-343`) — makul.
- **Kaynak sızıntısı.** Log dosyası tutamaçları işçi bitince kapatılıyor; `Popen` başarısız olursa da kapatılıyor. Sorun görmedim. `video_kare` (`api/video.py:109-112`) `cap.release()`'i istisna durumunda atlayabilir (küçük).
- **Video karelerinin veri setine alınması** (`etiketle_is.py:93-99`): hedefte resim ya da etiket varsa kare atlanıyor (üzerine yazma yok, iyi). Etiket → kutu → resim sırasıyla taşınıyor; etiket taşındıktan sonra resim taşınamazsa (kilitli dosya) istisna izleyicide yutulur, `VE["okunan"]` ilerlemez, sonraki denemede `label_path(ad).exists()` yüzünden kare kalıcı olarak atlanır ve resimsiz bir `.txt` geride kalır (`etiket_taramasi` bunu "eşleşmeyen" diye gösterir). Veri kaybı değil, tutarsızlık.

**Öneri (uygulanmadı).** Başlatılan her işçinin PID'ini iş klasörüne yazıp açılışta hâlâ yaşıyor mu diye bakmak; kapanışta (atexit + konsol kapatma işareti) işçilere iptal bayrağı bırakmak.

---

## 13. DÜŞÜK — Etiketçi test karelerinin görüntüsünü alabiliyor · DOĞRULANDI

`etiketleme.image`, `etiketleme.kirpinti` ve `etiketleme.acikla` `ETIKETCI_UCLARI`'nda ve yalnız `find_image` çağırıyor; rol/sahiplik denetimi yalnız `get_labels` / `save_labels`'ta. `repro.py` R5: etiketçi için `GET /api/image/test.png?orijinal=1` → **200**, `GET /api/kirpinti/test.png` → **200**, `GET /api/labels/test.png` → 403. Kare adını bilmek gerekiyor (liste test karelerini vermiyor ama adlar sıralı olduğu için tahmin edilebilir). `?orijinal=1` tam çözünürlüklü dosyayı da veriyor. Gizlilik dışında zararı yok. `ETIKETCI_UCLARI` listesinde yanlış sınıflanmış (yönetici işi yapan) bir uç görmedim; `static` altındaki Atlas sayfaları BİLİNEN.

**Öneri (uygulanmadı).** Bu üç uçta da etiketçi için `rol(name) == "havuz"` koşulu.

## 14. DÜŞÜK — Boyut sınırı yok · DOĞRULANDI

`app.config["MAX_CONTENT_LENGTH"]` `None` (`repro.py` R3 çıktısı). Etiketçinin erişebildiği `POST /api/labels/<ad>` sınırsız JSON gövdesi kabul eder (`get_json(force=True)` tümünü belleğe alır); tünelden bağlanan biri sunucuyu bellekten düşürebilir. Yükleme uçları (`/api/resim/yukle`, `/api/video/yukle`, `/api/dis_model`, `/api/modeller/ekle`) yöneticiye özel; tür denetimi yalnız uzantıya bakıyor (resimde içerik doğrulanmıyor, bozuk dosya sonradan "okunamadı" olur). `debug=False`, oturum/`SECRET_KEY` kullanılmıyor, CORS başlığı eklenmiyor — bunlarda sorun yok.

## 15. DÜŞÜK — İçe aktarma `classes.txt`'yi yedeksiz yazıyor · KOD OKUMA

`backend/servisler/veri/ice_aktar.py:62-63`
```python
    if yeni_sinif:
        st.CFG["classes"].write_text("\n".join(siniflar) + "\n", encoding="utf-8")
```
Sınıf yönetimi uçları `sinif_dosyasi_yaz` ile önce yedek alıp atomik yazıyor; bu yol ikisini de atlıyor. İzleyici 2 sn'de bir çalıştığı için klasöre bırakılan tek bir yabancı `.xml` / LabelMe `.json` sınıf listesine kullanıcıya sormadan yeni sınıf ekler. Ayrıca `read_classes()` dosya yoksa varsayılan "insan/tasit" listesini **yazıyor** (`depolama/siniflar.py:15-16`) — okuma işlevinin yan etkisi; `classes.txt` yanlışlıkla silinmiş bir veri setinde etiketlerdeki sınıf numaraları sessizce bu iki ada bağlanır.
Sınıf silme/yeniden adlandırma tarafı: yalnız son ve kullanılmayan sınıf silinebiliyor, numara kaymıyor, yedek alınıyor — sağlam. Tek açık: kullanım sayımı kilit altında, etiket kaydı kilit dışında; sayım ile silme arasında o sınıfla bir kayıt gelirse sınıfı olmayan satır kalır (çok dar).

## 16. DÜŞÜK — `etiketci_zip` · KOD OKUMA

`backend/api/ekip.py:132` zip yolu `calisma/indir/<_sade(ad)>.zip`. `_sade` harf dışını `-` yapıp 20 karaktere kırpıyor; "Ali Y." ve "Ali Y!" ya da ilk 20 karakteri aynı iki ad aynı dosyayı kullanır: eşzamanlı indirmede biri ötekinin (ya da yarım) zip'ini alır. Ayrıca `except (OSError, Exception): continue` (`:146`) her hatayı yutuyor; etiketi okunamayan kare zip'e etiketsiz girer ve kullanıcı fark etmez. Zip içi adlar `find_image`'dan geçtiği için yol geçişi yok.

## 17. DÜŞÜK — Kalıntı / ölü kod · KOD OKUMA

- `backend/servisler/ayarlar.py:62-65`: `AYAR_ADI` sözlüğünün ilk üç girdisi `AYAR_TANIM`'dan kopyalanmış demetler (`"kapsama_derece": ("int", 20, 1, 1000)`); bu ayarlar için hata iletisi `('int', 20, 1, 1000) 1 ile 1000 arasında olmalı.` biçiminde çıkar.
- `backend/api/video_etiket.py:68-125`: istek `kutuphane`/`tur` verirse 400 dönüldüğü hâlde `kutup = ""`, `istek_tur = None` atanıp ardından bunlara göre dallanılıyor; `mod != "video"` 400 döndükten sonraki iki `mod == "veri_seti"` denetimi ve `else:` iş tanımı (`:135-138`) erişilemez; `dis` değişkeni kullanılmıyor.
- `backend/servisler/aktif_ogrenme/test_seti.py:151` `if True:`; `backend/api/veri_seti.py:79` ve `egitim_pipeline.py:20` `globals().get("WEB_ISLER")` (ad her zaman tanımlı).
- BİLİNEN: `EgitimPipeline.iptal_et` çağrılmıyor, çağıranı olmayan uçlar, IoU'nun dört kopyası.

## 18. DÜŞÜK — Mimari gözlemler (öneri; hiçbiri uygulanmadı)

- **Katman ihlalleri.** `depolama/goruntuler.find_image` → `flask.abort`, servislerde `jsonify` / `flask.g` (BİLİNEN). Ek olarak: `cekirdek/yetki.py` Flask'a bağlı (belgedeki "cekirdek yalnız utils import eder" kuralıyla çelişir); `depolama/*` `cekirdek.durum`'a bağlı (izinli ama depolamayı test edilemez kılıyor); `utils/ortak.py:653` dosya sonunda `backend.utils.cikarim` import ediyor.
- **API doğrudan diske yazıyor.** `api/etiketleme.py:205-206` (`emek.jsonl`'a ekleme, kilitsiz), `:369` (resim kaydı), `api/video_etiket.py:188-214` (geri alma taşımaları), `api/siniflar.py:91,114`, `api/aktif_ogrenme.py:226` (etiket silme), iptal bayrakları. Bunlar servis/depolama işlevlerine taşınırsa bulgu 4 ve 7'deki "liste + dosya" tutarlılığı tek yerde sağlanabilir.
- **API → API bağımlılığı.** En az dokuz modül (`api/etiketleme`, `veri_seti`, `aktif_ogrenme`, `video_etiket`, `modeller`, `egitim`, `kare_demo`, `kare_secim`, `deney` ve `run.py`) `backend.api.egitim_pipeline.gpu_mesgul`'u import ediyor; bu işlev servis katmanına ait.
- **Sunucu, işçi modülünü import ediyor.** `run.py:27`, `api/sayfalar.py:12`, `api/video_etiket.py:20`, `api/kare_secim.py:17`, `api/arac.py:14` yalnız sabitler (`KOD_SURUMU`, `VARSAYILAN`) için `backend.isciler.*` yüklüyor; sabitler ayrı küçük bir modüle alınabilir. Ters yön temiz: `backend/isciler/*` Flask ya da `cekirdek.durum` import etmiyor (tarandı).
- **Tekrar.** İşçi başlatma kalıbı (iş JSON'u + log + `Popen` + durum sözlüğü) altı yerde elle yazılmış (`tur.py`, `api/aktif_ogrenme.py`, `api/video.py`, `api/video_etiket.py`, `api/kare_secim.py`, `api/arac.py`); "bitti mi, sonuç yazamadan öldüyse hata yaz" kalıbı dört kez (`is_kontrol`, `video_kontrol`, `video_etiket_kontrol`, `arac_kontrol`). Atomik yazımın altı ayrı uygulaması var (bulgu 6).
- **Paylaşılan durum.** `st.DURUM` çoğu yerde kilit altında değiştiriliyor ama okuma tarafı tutarsız: `get_labels` (`api/etiketleme.py:140`), `save_labels` (`:189`), `etiketci_incele_oku`, `etiketci_ben`, `etiketci_zip` kilitsiz okuyor; `Depo.gorundu`, `ikinci_yaz`, `ikinciler` önbelleği kilitsiz. CPython'da çoğu zararsız, ama bulgu 5 ve 7 aynı kökten.
- **Geniş istisna yakalama.** `except Exception` 33 dosyada 79 kez. Sonucu etkileyenler: `api/veri_seti.py:134-135` (her hatayı 400 "kullanıcı hatası" yapıyor, iz kaybı), `ekip/panel.py:81-82` (tutarlılık raporu hatası `None`), `api/ekip.py:146`, izleyici döngüsü (`tur.py:408-409`: hata 2 sn'de bir yalnız konsola basılır, arayüz görmez; `metin_yaz` çakışması burada da sessiz kalır).
- **Büyük modüller.** `isciler/takip_onizleme.py` (1042 satır, BİLİNEN: yalnız testten kullanılıyor), `isciler/egitim.py` (761), `isciler/video_etiket.py` (717), `utils/ortak.py` (561: dosya G/Ç + etiket + ölçüm + NMS aynı dosyada).

---

## Sınanan ve sağlam çıkanlar

- **Yol geçişi (DOĞRULANDI, `repro.py` R8).** `..%2F`, `..%5C`, `%2e%2e`, mutlak yol (düz ve kodlanmış), `alt/../a.png`, `a.png::$DATA` denemeleri `/api/image`, `/api/labels` (GET ve POST), `/static`, `/api/video_etiket/<jid>/dosya/...`, `/api/video/<vid>/...`, `/api/deney/<jid>/sonuc`, `/api/egitim/<id>/gorsel/...`, `/al-lab/ders/...` için hep 404; klasör dışındaki dosya değişmedi. Tek geçen biçim harf büyüklüğü (`A.PNG` → 200), o da bulgu 1.
- İş kimlikleri düzenli ifadeyle sınırlı (`[0-9-]{8,20}`, `[0-9a-z_-]{6,40}`, `[0-9a-f]{16}`); `video_etiket_dosya` yalnız üç adlı dosyayı veriyor; Atlas yolu `glob` sonucu üzerinden seçiliyor.
- Yönetici uçlarına etiketçi erişimi: `ETIKETCI_UCLARI` dışındaki her uç 403 (`/api/siniflar` denendi); mevcut `testler/test_etiketci_yetki.py` de bunu kapsıyor.
- Sınıf silme/yeniden adlandırma: numara kaymıyor, yedek alınıyor.
- Video araçları çıktısı veri seti/etiket klasörünün içine yazamıyor (`_yasak_yol_mu`); dataset/pipeline çıktısı boş olmayan klasöre yazmıyor.
- Yönetici tarafındaki "herhangi bir yolu aç" uçları (`/api/video/yol`, `/api/dis_model` `yol`, `/api/egitimler/kaynak`, SAHI girdi yolu, `/api/arac/*`) tasarım gereği yerel dosya sistemine erişir; tek başına açık değil, yalnız bulgu 2 ve 11 üzerinden ulaşılırsa sorun.

## İncelenmeyen / yetişmeyen alanlar

- `backend/isciler/egitim.py`, `video_etiket.py`, `kare_secim.py`, `takip_onizleme.py`, `video_araclari.py`, `al_deney.py`: yalnız import yönü, iptal bayrağı ve sonuç dosyası yazımı tarandı; iç akışları (yarım kalan parça önbelleği, kısmi `tahmin/` klasörü, VideoYazici geçici dosyaları) satır satır okunmadı.
- `servisler/egitim/egitim_gecmisi.py` (yalnız `agirlik_sil`, `kaynak_ekle`), `egitim_pipeline.py`, `servisler/model/aktif.py`, `sahi_is.py`, `sahi_engine.py`, `indirme.py`, `servisler/video/kare_ayikla.py`, `kare_secim*.py`, `kare_demo.py`, `servisler/kalite/*`, `aktif_ogrenme/davranis.py`, `deney.py`, `analiz.py`, `utils/cikarim.py` (kısıtlı unpickler'ın gerçekten güvenli olup olmadığı dahil), `utils/pencere.py`: okunmadı ya da yalnız grep ile bakıldı.
- Geri al / yinele: sunucu tarafında karşılığı yok (yalnız `oto_kabul_geri` ve `video_etiket/geri_al`); etiketleme ekranındaki geri al istemci tarafında — ön yüz kapsamım dışında.
- Bulgu 2'nin kod çalıştırma zinciri ve gerçek tarayıcıda DNS rebinding uçtan uca denenmedi (ağır iş / gerçek sunucu başlatma yasağı). Bulgu 11'deki "hangi vekil hangi başlığı ekler" sorusu denenmedi.
- Bulgu 5 gerçek iş parçacığı zamanlamasıyla değil, yerleştirilmiş araya girme ile gösterildi.
- Gerçek veri klasörü, `D:\` sürücüsü ve GPU işleri hiç kullanılmadı.
