from datetime import datetime, timedelta

import app as app_module
from pomodoro_manager import PomodoroManager
from task_manager import TaskManager


def test_cleanup_legacy_pomodoro_demo_tasks_removes_only_demo_records(tmp_path):
    db = tmp_path / "pomodoro_demo.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    pm = PomodoroManager(db_path=str(db))
    uid = tm.create_user("u1", "123456").id
    tm.set_user(uid)

    demo_work = tm.add_task(title="演示-工作", description="演示用工作番茄", category="工作", quadrant=1)
    demo_break = tm.add_task(title="演示-短休息", description="演示用短休息", category="健康", quadrant=4)
    normal = tm.add_task(title="真实用户任务", description="用户自己创建", category="学习", quadrant=2)

    now = datetime(2026, 4, 18, 10, 0, 0)
    pm.record_session(uid, demo_work.id, "work", now, now + timedelta(minutes=25), True)
    pm.record_session(uid, demo_break.id, "short_break", now, now + timedelta(minutes=5), True)
    pm.record_session(uid, normal.id, "work", now, now + timedelta(minutes=15), True)
    pm.record_session(uid, None, "long_break", now, now + timedelta(minutes=10), True)

    removed = app_module.cleanup_legacy_pomodoro_demo_tasks(tm, pm, uid)

    assert removed == 2
    remain = tm.get_all_tasks(order_by="created_at", ascending=True)
    assert [t.title for t in remain] == ["真实用户任务"]
    with pm._get_conn() as conn:
        rows = conn.execute("SELECT task_id, phase FROM pomodoro_sessions ORDER BY id ASC").fetchall()
    assert [(r["task_id"], r["phase"]) for r in rows] == [(normal.id, "work"), (None, "long_break")]


def test_get_display_tasks_excludes_pomodoro_demo_tasks(tmp_path):
    db = tmp_path / "pomodoro_demo_filter.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    uid = tm.create_user("u1", "123456").id
    tm.set_user(uid)
    tm.add_task(title="演示-长休息", description="演示用长休息", category="生活", quadrant=4)
    tm.add_task(title="真实任务A", description="用户任务", category="工作", quadrant=1)

    tasks = app_module.get_display_tasks(tm, status_filter="全部")

    assert len(tasks) == 1
    assert tasks[0].title == "真实任务A"
