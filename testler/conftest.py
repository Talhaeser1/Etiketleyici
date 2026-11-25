"""pytest ayarı: testler/ altında olup pytest testi OLMAYAN betikler toplanmaz.

test_pipeline.py elle çalıştırılan bir betiktir (içinde test fonksiyonu yok): import edildiği anda gerçek veri
setinde eğitim başlatır. Adı test_*.py olduğu için pytest onu import ederdi; bu liste bunu engeller.
Elle çalıştırma: python testler\\test_pipeline.py
"""
collect_ignore = ["test_pipeline.py"]


import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _klasor_izi(klasor):
    """Klasördeki her dosyanın (göreli yol, boyut, değişme zamanı) kaydı. İçerik okunmaz: büyük tur klasörlerinde hızlıdır
    ve aynı içerikle yeniden yazmayı da yakalar."""
    if not klasor.is_dir():
        return None
    return sorted((str(p.relative_to(klasor)), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in klasor.rglob("*") if p.is_file())


def _hizli_iz(klasor):
    """Her testten sonra bakılan ucuz ölçü: üst düzey adlar + durum.json ve ayarlar.json'un boyutu ve değişme zamanı."""
    if not klasor.is_dir():
        return None
    iz = [sorted(p.name for p in klasor.iterdir())]
    for ad in ("durum.json", "ayarlar.json"):
        p = klasor / ad
        iz.append((p.stat().st_size, p.stat().st_mtime_ns) if p.is_file() else None)
    return iz


_KORUMA = {}


def pytest_sessionstart(session):
    """Testler projenin GERÇEK <proje>/calisma klasörüne yazamaz (2026-11-25).

    Eskiden: bir test veri_seti_yukle() ile arka plan izleyicisini başlatıyor, sonraki testler CFG'yi varsayılana
    (calisma = <proje>/calisma) döndürünce izleyici o testin boş DURUM'unu gerçek durum.json'a yazıyor ve kullanıcının
    tur geçmişini siliyordu. Katmanlar:
    1. Varsayılan çalışma klasörü oturum boyunca geçici bir klasördür. Test modülleri toplanmadan ÖNCE kurulur; böylece
       CFG'yi "eski hâline" döndüren (modül düzeyinde kopyalamış olsa bile) testler de geçici klasöre döner.
    2. CFG'de `calisma` hiç yoksa ya da None ise `calisma()` yedeği de (BASE / "calisma") geçici klasöre gider.
    3. İzleyici iş parçacığı birim testlerinde başlatılmaz (sunucuya aittir; test_client ile gerekmez).
    4. Her testten sonra ve oturum sonunda gerçek klasör değişmişse o test / takım HATA verir (aşağıdaki fixture'lar).
    Kapsamadığı tek durum: bir testin gerçek yolu açıkça yazması (CFG["calisma"] = <proje>/calisma); o da 4'te yakalanır.
    """
    import atexit
    import shutil
    import tempfile

    import backend.depolama.calisma as calisma_modulu
    from backend.cekirdek import durum as st

    gercek = Path(calisma_modulu.BASE) / "calisma"
    kok = Path(tempfile.mkdtemp(prefix="etiketleyici_test_"))
    atexit.register(shutil.rmtree, kok, ignore_errors=True)
    (kok / "calisma").mkdir()
    _KORUMA.update(gercek=gercek, once=_klasor_izi(gercek))
    st.CFG["calisma"] = kok / "calisma"
    calisma_modulu.BASE = kok
    st.IZLEYICI_BASLATILDI["v"] = True


@pytest.fixture(scope="session", autouse=True)
def gercek_calisma_korumasi():
    """Oturum sonu denetimi: gerçek çalışma klasörünün bütün dosya izi baştakiyle aynı olmalı. Gerçek klasörü döndürür."""
    if not _KORUMA:   # conftest geç yüklendiyse (pytest_sessionstart çağrılmadıysa) koruma burada kurulur
        pytest_sessionstart(None)
    gercek = _KORUMA["gercek"]
    yield gercek
    assert _klasor_izi(gercek) == _KORUMA["once"], (
        f"Testler gerçek çalışma klasörüne yazdı: {gercek}. Bir test CFG['calisma'] değerine gerçek yolu yazmış "
        "olmalı. (Testler sürerken uygulama bu klasörle açıksa da bu hata çıkar.)")


@pytest.fixture(autouse=True)
def gercek_calisma_her_testte(gercek_calisma_korumasi):
    """Suçlu testi adıyla gösterir: gerçek durum.json / ayarlar.json bu test sırasında değiştiyse test hata verir."""
    once = _hizli_iz(gercek_calisma_korumasi)
    yield
    assert _hizli_iz(gercek_calisma_korumasi) == once, (
        f"Bu test (ya da başlattığı arka plan işi) gerçek çalışma klasörüne yazdı: {gercek_calisma_korumasi}")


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
