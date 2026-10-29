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
    Aynı adı taşıyan birden çok nesne varsa kaynak verilir: yama("gpu_mesgul", f, kaynak="backend.api.egitim_pipeline").
    """
    def uygula(ad, yeni, kaynak=None):
        moduller = [m for adi, m in list(sys.modules.items())
                    if m is not None and (adi in ("app", "run") or adi.startswith("backend."))]
        if kaynak:
            eski = getattr(sys.modules[kaynak], ad)
        else:
            adaylar = {id(getattr(m, ad)): getattr(m, ad) for m in moduller if hasattr(m, ad)}
            if len(adaylar) != 1:   # aynı adla farklı nesneler (ör. utils.gpu.gpu_mesgul ve api'deki bağlama)
                raise LookupError(f"yama({ad!r}): {len(adaylar)} farklı nesne var; kaynak=<modül adı> ver")
            eski = next(iter(adaylar.values()))
        for modul in moduller:
            if getattr(modul, ad, None) is eski:
                monkeypatch.setattr(modul, ad, yeni)
    return uygula
