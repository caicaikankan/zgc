from datetime import datetime, timedelta
from pomodoro_manager import PomodoroManager

def test_history_order_and_phase_filter():
    pm = PomodoroManager(db_path=":memory:")
    base = datetime(2026, 1, 2, 9, 0, 0)
    # create three sessions with different phases
    pm.record_session(user_id=1, task_id=None, phase="work", start_time=base, end_time=base + timedelta(minutes=25))
    pm.record_session(user_id=1, task_id=None, phase="short_break", start_time=base + timedelta(minutes=26), end_time=base + timedelta(minutes=31))
    pm.record_session(user_id=1, task_id=None, phase="work", start_time=base + timedelta(minutes=40), end_time=base + timedelta(minutes=65))
    all_hist = pm.list_history(user_id=1, limit=10)
    assert len(all_hist) == 3
    # newest first
    assert all_hist[0].start_time > all_hist[1].start_time
    # filter by phase
    work_hist = pm.list_history(user_id=1, limit=10, phase="work")
    assert len(work_hist) == 2
