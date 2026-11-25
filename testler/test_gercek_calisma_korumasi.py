"""Testlerin projenin gerçek <proje>/calisma klasörüne (tur geçmişi: durum.json) yazamaması (2026-11-25).

Koruma testler/conftest.py içindeki `gercek_calisma_korumasi` oturum fixture'ıdır; bu dosya onun üç katmanını sınar.
"""
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A  # noqa: E402,F401
from backend.api.egitim_pipeline import gpu_mesgul  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.cekirdek.config import BASE  # noqa: E402
from backend.depolama.calisma import calisma  # noqa: E402
from backend.servisler.ayarlar import durum_yaz  # noqa: E402
from backend.servisler.veri.veri_seti import veri_seti_yukle  # noqa: E402


def _klasor_izi(klasor):
    """conftest.py'deki ile aynı ölçü: (göreli yol, boyut, değişme zamanı)."""
    if not klasor.is_dir():
        return None
    return sorted((str(p.relative_to(klasor)), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in klasor.rglob("*") if p.is_file())


def test_varsayilan_calisma_klasoru_gercek_proje_klasoru_degil(gercek_calisma_korumasi):
    gercek = gercek_calisma_korumasi.resolve()
    assert gercek == (Path(BASE) / "calisma").resolve()   # config.BASE gerçek proje köküdür (değiştirilmedi)
    simdiki = calisma().resolve()
    assert simdiki != gercek and gercek not in simdiki.parents


def test_durum_yaz_varsayilan_ayarla_gercek_dosyaya_dokunmaz(gercek_calisma_korumasi, monkeypatch):
    """Veri seti seçilmemiş (varsayılan CFG) durumda yazılan durum.json geçici klasöre gider."""
    once = _klasor_izi(gercek_calisma_korumasi)
    monkeypatch.setattr(st, "DURUM", {"turlar": [], "sonraki_tur": 1, "isaret": "test-yazdi"})
    durum_yaz()
    assert _klasor_izi(gercek_calisma_korumasi) == once
    assert "test-yazdi" in calisma("durum.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("bozuk", ["anahtar_yok", "none", "bos_cfg"])
def test_cfg_calisma_silinse_de_gercek_dosyaya_yazilmaz(gercek_calisma_korumasi, monkeypatch, bozuk):
    """Bir test CFG'den `calisma`yı düşürür / None yapar / CFG'yi boşaltırsa `calisma()` yedeği de geçici klasördür."""
    once = _klasor_izi(gercek_calisma_korumasi)
    cfg = dict(st.CFG)
    if bozuk == "anahtar_yok":
        cfg.pop("calisma")
    elif bozuk == "none":
        cfg["calisma"] = None
    else:
        cfg = {}
    monkeypatch.setattr(st, "CFG", cfg)
    monkeypatch.setattr(st, "DURUM", {"turlar": [], "sonraki_tur": 1, "isaret": f"test-{bozuk}"})
    gercek = gercek_calisma_korumasi.resolve()
    assert calisma().resolve() != gercek and gercek not in calisma().resolve().parents
    durum_yaz()
    assert _klasor_izi(gercek_calisma_korumasi) == once
    assert f"test-{bozuk}" in calisma("durum.json").read_text(encoding="utf-8")


def test_veri_seti_yukle_testte_izleyici_baslatmaz_ve_gercek_klasore_yazmaz(gercek_calisma_korumasi, tmp_path):
    """Asıl hata senaryosu: veri_seti_yukle() + CFG'nin eski hâline döndürülmesi + 2 sn'lik izleyici turu."""
    once = _klasor_izi(gercek_calisma_korumasi)
    d = tmp_path / "veri"
    d.mkdir()
    (d / "classes.txt").write_text("insan\n", encoding="utf-8")
    (d / "a.jpg").write_bytes(b"x")
    eski_cfg, eski_durum, eski_rol = dict(st.CFG), dict(st.DURUM), {k: set(v) for k, v in st.ROL.items()}
    try:
        veri_seti_yukle(str(d), str(d), mesgul=gpu_mesgul)
    finally:
        st.CFG.clear()
        st.CFG.update(eski_cfg)          # eski testlerin yaptığı gibi: varsayılana dönüş
    try:
        assert not [t.name for t in threading.enumerate() if "izleyici" in t.name]
        time.sleep(2.5)                  # izleyici çalışsaydı bu sürede bir tur atıp durum.json yazardı
        assert _klasor_izi(gercek_calisma_korumasi) == once
    finally:
        st.DURUM.clear()
        st.DURUM.update(eski_durum)
        st.ROL.update(eski_rol)
