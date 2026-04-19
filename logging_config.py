import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional


def init_logging(app_name: str = "zgc_app", level: str = "INFO", log_dir: Optional[str] = None, rotate_by_size_mb: int = 10, backup_count: int = 1) -> None:
    lvl = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(lvl)
    ld = log_dir or os.path.join(os.getcwd(), "logs")
    try:
        os.makedirs(ld, exist_ok=True)
    except Exception:
        ld = os.getcwd()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    ch = logging.StreamHandler()
    ch.setLevel(lvl)
    ch.setFormatter(fmt)
    root.addHandler(ch)
    max_bytes = max(1, int(rotate_by_size_mb)) * 1024 * 1024
    fh = RotatingFileHandler(os.path.join(ld, f"{app_name}.log"), maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
    fh.setLevel(lvl)
    fh.setFormatter(fmt)
    root.addHandler(fh)

