"""Kullanıcıya sunulan arayüz metinleri veri kaynağından bağımsızdır."""

from pathlib import Path


def test_frontend_drone_ornegi_icermiyor():
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    for dosya in frontend.rglob("*"):
        if dosya.suffix in {".html", ".js", ".css"}:
            assert "drone" not in dosya.read_text(encoding="utf-8").casefold(), dosya
