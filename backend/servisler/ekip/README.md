# ekip

## Bu klasör ne için?
Etiketçi (arkadaş) modunun iş mantığı: davet anahtarları, rol ve yetki, kare ayırma, inceleme kuyruğu ve kör
ikinci etiketle tutarlılık ölçümü. **Model tahminiyle ilgisi yoktur**; "etiketçi" burada etiketleyen kişidir.
Servis katmanındadır. Refactor Adım 3'te kökteki `etiketci.py` buraya taşındı; plan Adım 4'te `app.py`'den
`panel.py` (etiketçi istatistikleri, etiket linki, etiketçi paneli) gelecek.

## İçindeki dosyalar
- `etiketci.py` — `Depo` sınıfı (etiketci.json): `ekle`, `yetki`, `rezerve`/`birak` (kare ayırma), `sahip`/`sahip_yaz`,
  inceleme kuyruğu (`inceleme_yaz`, `inceleme_sil`), kör ikinci etiket (`ikinci_yaz`, `ikinci_bekliyor`, `tutarlilik`).
  Yardımcılar: `uyum` (iki etiket kümesinin örtüşmesi), `yerel_mi` (isteği yönetici yapan koşul), `https_mi`.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: kimin hangi kareyi etiketleyebileceği, etiketçi kayıtları ve tutarlılık hesapları. Girmez: istek başına
kimlik kapısı (`cekirdek/yetki.py`, Adım 5), HTTP uçları (`api/ekip.py`, Adım 6), tünel (`servisler/tunel.py`).

## Bağımlılıklar
Yalnızca standart kütüphane (json, hashlib, re, secrets, threading, time, zlib, pathlib); proje modülü import etmez.
Kullananlar: `app.py` (`etiketci as E`), `testler/test_etiketci.py`, `testler/test_etiketci_yetki.py`.

## Dikkat
- Yönetici yalnızca yerel ve vekil başlığı olmayan istektir (`yerel_mi`); tünelden gelen istek hiçbir zaman yönetici
  olamaz (Cloudflare `Cf-Connecting-Ip` ekler). Bu kural değiştirilmemeli.
- `etiketci.py` içindeki `_iou` bu modüle özeldir; plan Adım 4'te `app.py`'den `utils/bbox.py`'ye gidecek `_iou`
  ayrı bir fonksiyondur, birleştirilmeden önce iki tanım karşılaştırılmalı.

## İleride yapılabilecekler
- `Depo` kendi JSON okuma/yazmasını yapar; ileride `depolama/`'ya ayrılabilir.
