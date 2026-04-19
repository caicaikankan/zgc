from datetime import datetime, timedelta
import app as app_module
from task_manager import Task

def _mk(id_, title, due, completed=False, category="工作", quad=1):
    base = datetime(2026, 3, 27, 9, 0, 0)
    return Task(
        id=id_,
        title=title,
        description="",
        category=category,
        quadrant=quad,
        created_at=base - timedelta(hours=1),
        updated_at=base,
        due_at=due,
        completed=completed,
    )

def test_is_urgent_thresholds():
    now = datetime(2026, 3, 27, 10, 0, 0)
    assert app_module.is_urgent(now + timedelta(minutes=10), now=now) is True
    assert app_module.is_urgent(now + timedelta(minutes=40), now=now) is True
    assert app_module.is_urgent(now + timedelta(days=1), now=now) is True
    assert app_module.is_urgent(now + timedelta(days=2), now=now) is False

def test_day_and_week_range():
    dt = datetime(2026, 3, 27, 10, 0, 0)  # Friday
    ds, de = app_module.day_range(dt)
    assert ds.date() == dt.date() and de.date() == dt.date()
    ws, we = app_module.week_range(dt, sunday_first=True)
    assert (we - ws).days == 6
    # Build tasks and filter like app would
    today_tasks = [
        _mk(1, "A", ds + timedelta(hours=12)),
        _mk(2, "B", ds + timedelta(hours=8), completed=True),
    ]
    # remaining_time_str should include "还剩"
    s = app_module.remaining_time_str(today_tasks[0].due_at, now=dt)
    assert "还剩" in s


def test_dedupe_due_tasks_keep_latest_removes_same_day_duplicates():
    due = datetime(2026, 4, 22, 13, 0, 0)
    older = _mk(1, "看电影", due)
    newer = Task(
        id=2,
        title="看电影",
        description="更新后的实例",
        category="工作",
        quadrant=1,
        created_at=older.created_at,
        updated_at=older.updated_at + timedelta(minutes=5),
        due_at=due,
        completed=False,
    )
    other = _mk(3, "开会", due + timedelta(days=1))

    deduped = app_module.dedupe_due_tasks_keep_latest([older, newer, other])

    assert len(deduped) == 2
    assert any(t.id == 2 for t in deduped)
    assert any(t.id == 3 for t in deduped)
