"""pytest ayarı: testler/ altında olup pytest testi OLMAYAN betikler toplanmaz.

test_pipeline.py elle çalıştırılan bir betiktir (içinde test fonksiyonu yok): import edildiği anda gerçek veri
setinde eğitim başlatır. Adı test_*.py olduğu için pytest onu import ederdi; bu liste bunu engeller.
Elle çalıştırma: python testler\\test_pipeline.py
"""
collect_ignore = ["test_pipeline.py"]
