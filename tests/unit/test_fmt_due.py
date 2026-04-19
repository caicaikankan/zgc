from datetime import datetime, timedelta
import app as app_module

def test_fmt_due_completed_has_no_delta():
    now = datetime(2026, 3, 27, 10, 0, 0)
    future = now + timedelta(hours=5)
    txt = app_module.fmt_due(future, completed=True, now=now)
    assert "逾期" not in txt and "还有" not in txt

def test_fmt_due_uncompleted_contains_delta_future():
    now = datetime(2026, 3, 27, 10, 0, 0)
    future = now + timedelta(hours=5, minutes=30)
    txt = app_module.fmt_due(future, completed=False, now=now)
    assert "还有" in txt

def test_fmt_due_uncompleted_contains_delta_past():
    now = datetime(2026, 3, 27, 10, 0, 0)
    past = now - timedelta(hours=2, minutes=15)
    txt = app_module.fmt_due(past, completed=False, now=now)
    assert "逾期" in txt
