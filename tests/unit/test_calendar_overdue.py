from datetime import datetime, timedelta
import app as app_module

def test_is_overdue_true_when_past():
    now = datetime(2026, 3, 27, 10, 0, 0)
    past = now - timedelta(hours=1)
    assert app_module.is_overdue(past, now=now) is True

def test_is_overdue_false_when_future():
    now = datetime(2026, 3, 27, 10, 0, 0)
    future = now + timedelta(hours=1)
    assert app_module.is_overdue(future, now=now) is False

def test_is_overdue_false_when_none():
    now = datetime(2026, 3, 27, 10, 0, 0)
    assert app_module.is_overdue(None, now=now) is False
