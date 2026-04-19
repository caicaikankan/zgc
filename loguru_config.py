import logging
import os
import sys
from typing import Optional
from loguru import logger


_INIT = False


class InterceptHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).no
        except Exception:
            level = record.levelno
        logger.opt(exception=record.exc_info, depth=6).log(level, record.getMessage())


def init_loguru(app_name: str = "zgc_app", level: str = "INFO", log_dir: Optional[str] = None, size_mb: int = 10, backups: int = 1, force: bool = False) -> None:
    global _INIT
    if _INIT and not force:
        return
    lvl = level.upper()
    ld = log_dir or os.path.join(os.getcwd(), "logs")
    try:
        os.makedirs(ld, exist_ok=True)
    except Exception:
        ld = os.getcwd()
    logger.remove()
    logger.add(sys.stdout, level=lvl, format="{time:YYYY-MM-DD HH:mm:ss} {level} {name} {message}")
    logger.add(
        os.path.join(ld, f"{app_name}.log"),
        level=lvl,
        rotation=f"{max(1, int(size_mb))} MB",
        retention=backups,
        encoding="utf-8",
        backtrace=False,
        diagnose=False,
    )
    root = logging.getLogger()
    root.handlers = [InterceptHandler()]
    root.setLevel(getattr(logging, lvl, logging.INFO))
    _INIT = True
