"""pytest ayarı: testler/ altında olup pytest testi OLMAYAN betikler toplanmaz.

test_pipeline.py elle çalıştırılan bir betiktir (içinde test fonksiyonu yok): import edildiği anda gerçek veri
setinde eğitim başlatır. Adı test_*.py olduğu için pytest onu import ederdi; bu liste bunu engeller.
Elle çalıştırma: python testler\\test_pipeline.py
"""
collect_ignore = ["test_pipeline.py"]


import sys

import pytest


@pytest.fixture
def yama(monkeypatch):
    """Adıyla import edilen bir yardımcıyı her yerde yamalar: app ve onu adıyla import eden bütün backend modülleri.

    Refactor Adım 4'te app.py'deki yardımcılar backend/ altına taşındı ve her modül onları `from ... import ad` ile
    alıyor. Yalnızca `monkeypatch.setattr(A, ad, ...)` yazmak artık yalnızca app.py'deki çağrıları değiştirir;
    bu fixture eski davranışı (tek global ad) korur. Kullanım: yama("read_classes", lambda: ["insan"]).
    """
    def uygula(ad, yeni):
        eski = getattr(sys.modules["app"], ad)
        for adi, modul in list(sys.modules.items()):
            if (adi == "app" or adi.startswith("backend.")) and getattr(modul, ad, None) is eski:
                monkeypatch.setattr(modul, ad, yeni)
    return uygula
