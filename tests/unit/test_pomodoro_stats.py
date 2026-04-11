from datetime import datetime, timedelta
from pomodoro_manager import PomodoroManager

def test_pomodoro_today_and_total_stats(tmp_path):
    pm = PomodoroManager(db_path=":memory:")
    now = datetime(2026, 1, 2, 10, 0, 0)
    # two completed work sessions today: 25m and 20m
    pm.record_session(user_id=1, task_id=None, phase="work", start_time=now - timedelta(minutes=60), end_time=now - timedelta(minutes=35))
    pm.record_session(user_id=1, task_id=None, phase="work", start_time=now - timedelta(minutes=30), end_time=now - timedelta(minutes=10))
    # a short break should not count into work stats
    pm.record_session(user_id=1, task_id=None, phase="short_break", start_time=now - timedelta(minutes=10), end_time=now - timedelta(minutes=5))
    cnt_today, secs_today = pm.get_today_stats(user_id=1, now=now)
    assert cnt_today == 2
    assert secs_today // 60 == 45
    cnt_total, secs_total = pm.get_total_stats(user_id=1)
    assert cnt_total == 2
    assert secs_total // 60 == 45
