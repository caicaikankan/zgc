from datetime import datetime, timedelta
from task_manager import TaskManager

def test_generate_recurring_daily_instances():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    base = datetime(2026, 3, 27, 9, 0, 0)
    tm.add_task(
        "每日打卡",
        description="重复任务",
        category="学习",
        quadrant=1,
        due_at=base,
        priority="中",
        is_recurring=True,
        recurrence_rule="daily",
        recurrence_until=base + timedelta(days=2),
    )
    created = tm.generate_recurring_instances(now=base, horizon_days=7)
    # base day and next two days -> 3 instances total including base date; but base is existing recurring master
    # generator should create occurrences at base and after, excluding duplicate same title+due
    assert created >= 2
