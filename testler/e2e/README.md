# Tarayıcı testleri

`conftest.py` izole veri kopyasında Flask sunucusu başlatır ve test sonunda kapatır.
`test_e2e_dugmeler.py` sayfa düğmelerini tarar; gerçek veri klasörünü kullanmaz.
`test_e2e_akislar.py` veri ve video akışlarını, `test_e2e_sahi_dayaniklilik.py` SAHI, iptal, yeniden yükleme ve mobil görünümü sınar.

Çalıştırma: `python -m pytest testler/e2e -m e2e -q`.
