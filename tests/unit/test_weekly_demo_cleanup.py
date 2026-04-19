from datetime import datetime, timedelta

import app as app_module
from pomodoro_manager import PomodoroManager
from task_manager import TaskManager


def test_cleanup_legacy_weekly_demo_tasks_removes_only_demo_data(tmp_path):
    db = tmp_path / "weekly_demo.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    pm = PomodoroManager(db_path=str(db))
    uid = tm.create_user("u1", "123456").id
    tm.set_user(uid)

    demo = tm.add_task(
        title="周报示例-2026-04-12-重点推进",
        description=app_module.WEEKLY_DEMO_DESC,
        category="工作",
        quadrant=2,
    )
    normal = tm.add_task(
        title="真实用户任务",
        description="用户自己创建",
        category="学习",
        quadrant=2,
    )
    now = datetime(2026, 4, 18, 10, 0, 0)
    pm.record_session(uid, demo.id, "work", now, now + timedelta(minutes=25), True)
    pm.record_session(uid, normal.id, "work", now, now + timedelta(minutes=15), True)

    removed = app_module.cleanup_legacy_weekly_demo_tasks(tm, pm, uid)

    assert removed == 1
    remain = tm.get_all_tasks(order_by="created_at", ascending=True)
    assert [t.title for t in remain] == ["真实用户任务"]
    with pm._get_conn() as conn:
        rows = conn.execute("SELECT task_id FROM pomodoro_sessions ORDER BY id ASC").fetchall()
    assert [r["task_id"] for r in rows] == [normal.id]


def test_get_display_tasks_excludes_weekly_demo_tasks(tmp_path):
    db = tmp_path / "weekly_demo_filter.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    uid = tm.create_user("u1", "123456").id
    tm.set_user(uid)
    tm.add_task(
        title="周报示例-2026-04-12-本周学习",
        description=app_module.WEEKLY_DEMO_DESC,
        category="学习",
        quadrant=2,
    )
    tm.add_task(
        title="真实任务A",
        description="用户任务",
        category="工作",
        quadrant=1,
    )

    tasks = app_module.get_display_tasks(tm, status_filter="全部")

    assert len(tasks) == 1
    assert tasks[0].title == "真实任务A"
