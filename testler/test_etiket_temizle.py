"""ortak.etiket_temizle / etiket_oku testleri (v5.6: bozuk etiket satırı yazılmamalı).

Çalıştırma:
    python -m pytest testler/test_etiket_temizle.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.utils import ortak as O  # noqa: E402


def _k(cls=0, cx=0.5, cy=0.5, w=0.2, h=0.2):
    return {"cls": cls, "cx": cx, "cy": cy, "w": w, "h": h}


def test_gecerli_kutu_aynen_kalir():
    temiz, atilan = O.etiket_temizle([_k()], nc=2)
    assert atilan == 0
    assert temiz == [{"cls": 0, "cx": 0.5, "cy": 0.5, "w": 0.2, "h": 0.2}]


def test_nan_sonsuz_ve_eksik_alan_atilir():
    kutular = [_k(cx=float("nan")), _k(w=float("inf")), {"cls": 0, "cx": 0.5}, _k(cx="abc"), None]
    temiz, atilan = O.etiket_temizle(kutular, nc=2)
    assert temiz == [] and atilan == 5


def test_gecersiz_sinif_atilir():
    temiz, atilan = O.etiket_temizle([_k(cls=-1), _k(cls=2), _k(cls=1)], nc=2)
    assert [b["cls"] for b in temiz] == [1] and atilan == 2


def test_kenardan_tasan_kutu_kirpilir_kaymaz():
    # x: 0.9..1.1 → 0.9..1.0 (eski kod cx'i ve w'yi ayrı kırptığı için kutu 0.8..1.0'a kayardı)
    temiz, _ = O.etiket_temizle([_k(cx=1.0, w=0.2)], nc=1)
    b = temiz[0]
    assert abs((b["cx"] - b["w"] / 2) - 0.9) < 1e-6 and abs((b["cx"] + b["w"] / 2) - 1.0) < 1e-6


def test_tamamen_disarida_ve_sifir_boyut_atilir():
    temiz, atilan = O.etiket_temizle([_k(cx=1.5), _k(w=0)], nc=1)
    assert temiz == [] and atilan == 2


def test_tekrarlanan_kutu_bir_kez_yazilir():
    temiz, atilan = O.etiket_temizle([_k(), _k(), _k(cls=1)], nc=2)
    assert len(temiz) == 2 and atilan == 1


def test_etiket_oku_bos_ve_bozuk_satirlari_atlar():
    yol = Path(tempfile.mkdtemp()) / "a.txt"
    yol.write_text("\n0 0.5 0.5 0.1 0.1\n\n1 nan 0.5 0.1 0.1\nbozuk\n2 0.5 0.5 0.1\n1 0.2 0.2 0.1 0.1\n", encoding="utf-8")
    assert O.etiket_oku(yol) == [(0, 0.5, 0.5, 0.1, 0.1), (1, 0.2, 0.2, 0.1, 0.1)]
