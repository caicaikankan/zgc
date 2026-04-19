from datetime import datetime, timedelta
from task_manager import TaskManager

def test_generate_recurring_instances_no_duplicate_on_second_run():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    base = datetime(2026, 3, 27, 9, 0, 0)
    tm.add_task(
        "每日记录",
        description="重复任务",
        category="学习",
        quadrant=1,
        due_at=base,
        priority="中",
        is_recurring=True,
        recurrence_rule="daily",
        recurrence_until=base + timedelta(days=3),
    )
    first = tm.generate_recurring_instances(now=base, horizon_days=7)
    second = tm.generate_recurring_instances(now=base, horizon_days=7)
    assert second == 0
