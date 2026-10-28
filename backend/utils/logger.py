"""Standart logging yardımcısı."""
import logging
import os
from pathlib import Path

_LOG_DIR = Path(os.environ.get("LOG_DIR", ".")) / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOG_FILE = _LOG_DIR / "etiketleyici.log"

logger = logging.getLogger("etiketleyici")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    fh = logging.FileHandler(_LOG_FILE, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)


def log_event(event, **extra):
    logger.info(event, extra=extra)