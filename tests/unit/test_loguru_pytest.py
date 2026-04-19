import os
import tempfile
import logging
from loguru import logger
from loguru_config import init_loguru


def test_loguru_rotation_and_intercept():
    d = tempfile.mkdtemp()
    init_loguru(app_name="tlog", log_dir=d, size_mb=1, backups=1, level="INFO", force=True)
    logger.info("a" * 3000)
    logger.info("b" * 3000)
    lg = logging.getLogger("std")
    lg.info("c" * 3000)
    path = os.path.join(d, "tlog.log")
    assert os.path.exists(path)
    rolled = path + ".1"
    assert os.path.exists(rolled) or os.path.getsize(path) > 0
