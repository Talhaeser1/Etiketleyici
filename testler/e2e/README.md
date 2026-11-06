# Tarayıcı testleri

`conftest.py` izole veri kopyasında Flask sunucusu başlatır ve test sonunda kapatır.
`test_e2e_dugmeler.py` sayfa düğmelerini tarar; gerçek veri klasörünü kullanmaz.

Çalıştırma: `python -m pytest testler/e2e -m e2e -q`.
