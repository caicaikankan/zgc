import logging
import os
import tempfile
from logging.handlers import RotatingFileHandler


def test_rotating_file_handler_rollover():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "app.log")
    lg = logging.getLogger("rotation.test")
    lg.propagate = False
    lg.setLevel(logging.INFO)
    handler = RotatingFileHandler(path, maxBytes=1024, backupCount=1, encoding="utf-8")
    fmt = logging.Formatter("%(message)s")
    handler.setFormatter(fmt)
    lg.addHandler(handler)
    msg = "x" * 200
    for _ in range(20):
        lg.info(msg)
    lg.removeHandler(handler)
    handler.close()
    assert os.path.exists(path)
    # 当超过阈值时应产生 .1 备份
    rolled = path + ".1"
    assert os.path.exists(rolled)
