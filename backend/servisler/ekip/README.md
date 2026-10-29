# ekip

## Bu klasör ne için?
Etiketçi (arkadaş) modunun iş mantığı: davet anahtarları, rol ve yetki, kare ayırma, inceleme kuyruğu ve kör
ikinci etiketle tutarlılık ölçümü. **Model tahminiyle ilgisi yoktur**; "etiketçi" burada etiketleyen kişidir.
Servis katmanındadır. Refactor Adım 3'te kökteki `etiketci.py` buraya taşındı; Adım 4'te `app.py`'den
`panel.py` (etiketçi istatistikleri, etiket linki, etiketçi paneli) geldi.

## İçindeki dosyalar
- `etiketci.py` — `Depo` sınıfı (etiketci.json): `ekle`, `yetki`, `rezerve`/`birak` (kare ayırma), `sahip`/`sahip_yaz`,
  inceleme kuyruğu (`inceleme_yaz`, `inceleme_sil`), kör ikinci etiket (`ikinci_yaz`, `ikinci_bekliyor`, `tutarlilik`).
  Yardımcılar: `uyum` (iki etiket kümesinin örtüşmesi), `yerel_mi` (isteği yönetici yapan koşul), `https_mi`.
- `panel.py` — yönetici paneli: `etiketci_paneli` (Etiketçiler bölümünün verisi), `etiketci_istatistik` (kişi başına
  kare, ortanca süre, öneri değiştirme oranı), `etiket_linki` (tünel / public_url / yerel adresle davet bağlantısı),
  `_asil_kutular`.
- `__init__.py` — paket işareti.

## Buraya ne girer, ne girmez?
Girer: kimin hangi kareyi etiketleyebileceği, etiketçi kayıtları ve tutarlılık hesapları. Girmez: istek başına
kimlik kapısı (`cekirdek/yetki.py`), HTTP uçları (`api/ekip.py`), tünel (`servisler/tunel.py`).

## Bağımlılıklar
Yalnızca standart kütüphane (json, hashlib, re, secrets, threading, time, zlib, pathlib); proje modülü import etmez.
Kullananlar: `api/`, `create_app` (`etiketci as E`), `veri/veri_seti.py`, `panel.py`, iki etiketçi testi. `panel.py` →
`cekirdek.durum`, `depolama/`, `aktif_ogrenme/emek`, `etiketci`, `servisler/tunel`, `utils.ortak`; kullanan `api/ekip.py`.

## Dikkat
- Yönetici yalnızca yerel ve vekil başlığı olmayan istektir (`yerel_mi`); tünelden gelen istek hiçbir zaman yönetici
  olamaz (Cloudflare `Cf-Connecting-Ip` ekler). Bu kural değiştirilmemeli.
- `etiketci.py` içindeki `_iou` bu modüle özeldir; Adım 4'te `app.py`'den `utils/bbox.py`'ye taşınan `_iou` ayrı bir
  fonksiyondur, birleştirilmeden önce iki tanım karşılaştırılmalı (bu refactor'da birleştirilmedi).

## İleride yapılabilecekler
- `Depo` kendi JSON okuma/yazmasını yapar; ileride `depolama/`'ya ayrılabilir.
