from datetime import datetime, timedelta
from task_manager import TaskManager

def test_monthly_recurrence_handles_end_of_month():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    base = datetime(2026, 1, 31, 9, 0, 0)  # 2026-02 has 28 days
    tm.add_task(
        "月底任务",
        description="每月最后一天",
        category="工作",
        quadrant=1,
        due_at=base,
        priority="中",
        is_recurring=True,
        recurrence_rule="monthly",
        recurrence_until=datetime(2026, 3, 31, 9, 0, 0),
    )
    created = tm.generate_recurring_instances(now=base, horizon_days=120)
    # Expect at least Feb and Mar instances (fallback Feb 28)
    assert created >= 2
    # Verify specific due dates exist
    conn = tm._get_conn()
    rows = conn.execute("SELECT due_at FROM tasks WHERE title = ? ORDER BY due_at ASC", ("月底任务",)).fetchall()
    dates = [r["due_at"] for r in rows]
    assert any(d.startswith("2026-02-28") for d in dates)
    assert any(d.startswith("2026-03-31") for d in dates)
