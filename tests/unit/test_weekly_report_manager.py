from datetime import date, datetime, timedelta

from pomodoro_manager import PomodoroManager
from task_manager import TaskManager
from weekly_report_manager import WeeklyReportManager


def test_weekly_report_upsert_get_list(tmp_path):
    db = tmp_path / "weekly.db"
    mgr = WeeklyReportManager(db_path=str(db))
    ws = date(2026, 1, 4)
    r1 = mgr.upsert_report(user_id=1, week_start=ws, title="t1", content="c1", stats={"a": 1})
    got = mgr.get_report(user_id=1, week_start=ws)
    assert got is not None
    assert got.id == r1.id
    assert got.title == "t1"
    assert got.content == "c1"
    assert got.stats.get("a") == 1

    r2 = mgr.upsert_report(user_id=1, week_start=ws, title="t2", content="c2", stats={"b": 2})
    got2 = mgr.get_report(user_id=1, week_start=ws)
    assert got2 is not None
    assert got2.id == r1.id
    assert got2.title == "t2"
    assert got2.content == "c2"
    assert got2.stats.get("b") == 2
    assert got2.updated_at >= got2.created_at

    items = mgr.list_reports(user_id=1, limit=10)
    assert len(items) == 1
    assert items[0].week_start == ws


def test_weekly_report_stats_scoped(tmp_path):
    db = tmp_path / "stats.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    pm = PomodoroManager(db_path=str(db))
    wr = WeeklyReportManager(db_path=str(db))

    u1 = tm.create_user("u1", "123456").id
    u2 = tm.create_user("u2", "123456").id

    ws = date(2026, 1, 4)
    start = datetime(2026, 1, 4, 0, 0, 0)
    in_week = start + timedelta(days=1, hours=10)
    out_week = start + timedelta(days=14, hours=10)

    tm.set_user(u1)
    t1 = tm.add_task("u1-t1", category="工作", quadrant=1)
    t2 = tm.add_task("u1-t2", category="学习", quadrant=2)

    tm.set_user(u2)
    t3 = tm.add_task("u2-t3", category="工作", quadrant=1)

    with tm._get_conn() as conn:
        conn.execute("UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?", (in_week.isoformat(timespec="seconds"), in_week.isoformat(timespec="seconds"), t1.id))
        conn.execute("UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?", (out_week.isoformat(timespec="seconds"), out_week.isoformat(timespec="seconds"), t2.id))
        conn.execute("UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?", (in_week.isoformat(timespec="seconds"), in_week.isoformat(timespec="seconds"), t3.id))
        conn.commit()

    tm.set_user(u1)
    tm.update_task(t1.id, completed=True)
    with tm._get_conn() as conn:
        conn.execute(
            "UPDATE completion_history SET timestamp = ? WHERE task_id = ? AND action = 'complete'",
            (in_week.isoformat(timespec="seconds"), t1.id),
        )
        conn.commit()

    pm.record_session(
        user_id=u1,
        task_id=t1.id,
        phase="work",
        start_time=in_week,
        end_time=in_week + timedelta(minutes=25),
        completed=True,
    )
    pm.record_session(
        user_id=u2,
        task_id=t3.id,
        phase="work",
        start_time=in_week,
        end_time=in_week + timedelta(minutes=30),
        completed=True,
    )

    stats_u1 = wr.compute_week_stats(u1, ws)
    assert int(stats_u1["tasks_created"]) == 1
    assert int(stats_u1["tasks_completed"]) == 1
    assert int(stats_u1["pomodoro_work_count"]) == 1
    assert int(stats_u1["pomodoro_work_minutes"]) == 25

    md = wr.render_markdown(stats_u1)
    assert ws.isoformat() in md
    assert "新增任务：1" in md
    assert "完成任务：1" in md


def test_weekly_report_dedupe_titles_and_focus(tmp_path):
    db = tmp_path / "dedupe.db"
    tm = TaskManager(db_path=str(db), seed_tasks=False)
    pm = PomodoroManager(db_path=str(db))
    wr = WeeklyReportManager(db_path=str(db))

    uid = tm.create_user("u1", "123456").id
    tm.set_user(uid)

    ws = date(2026, 1, 4)
    in_week = datetime(2026, 1, 6, 10, 0, 0)

    t1 = tm.add_task("同名任务-重点推进", category="工作", quadrant=2)
    t2 = tm.add_task("同名任务-重点推进", category="工作", quadrant=2)
    with tm._get_conn() as conn:
        for tid in (t1.id, t2.id):
            conn.execute(
                "UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?",
                (in_week.isoformat(timespec="seconds"), in_week.isoformat(timespec="seconds"), tid),
            )
        conn.commit()

    tm.update_task(t1.id, completed=True)
    tm.update_task(t2.id, completed=True)
    with tm._get_conn() as conn:
        conn.execute(
            "UPDATE completion_history SET timestamp = ? WHERE action = 'complete'",
            (in_week.isoformat(timespec="seconds"),),
        )
        conn.commit()

    pm.record_session(uid, t1.id, "work", in_week, in_week + timedelta(minutes=25), True)
    pm.record_session(uid, t2.id, "work", in_week, in_week + timedelta(minutes=25), True)

    stats = wr.compute_week_stats(uid, ws)
    completed = stats["completed_titles"]
    created = stats["created_titles"]
    assert sum("同名任务-重点推进" in x for x in completed) == 1
    assert not any("×2" in x for x in completed)
    assert sum("同名任务-重点推进" in x for x in created) == 1
    assert not any("×2" in x for x in created)
    focus = stats["top_focus_tasks"]
    assert len(focus) == 1
    assert int(focus[0]["minutes"]) == 50


def test_weekly_report_normalize_legacy_markup_and_duplicates(tmp_path):
    db = tmp_path / "legacy.db"
    wr = WeeklyReportManager(db_path=str(db))
    raw = """# 个人周报（2026-04-12 ~ 2026-04-18）

## <span class='wk-sec wk-sec-2'>2</span> 本周完成事项 <span class='wk-badge wk-badge-top'>TOP</span>
- <span class='wk-item wk-item-done'>周报示例-2026-04-12 <span class='wk-tag wk-tag-focus'>重点推进</span></span>
- <span class='wk-item wk-item-done'>周报示例-2026-04-12 <span class='wk-tag wk-tag-focus'>重点推进</span></span>

## <span class='wk-sec wk-sec-4'>4</span> 本周专注任务 <span class='wk-badge wk-badge-top'>TOP</span>
- <span class='wk-item wk-item-focus'>周报示例-2026-04-12 <span class='wk-tag wk-tag-focus'>重点推进</span>：25 分钟</span>
- <span class='wk-item wk-item-focus'>周报示例-2026-04-12 <span class='wk-tag wk-tag-focus'>重点推进</span>：25 分钟</span>
"""
    normalized = wr.normalize_content(raw)
    assert "<span" not in normalized
    assert "## 2. 本周完成事项（Top）" in normalized
    assert normalized.count("周报示例-2026-04-12 重点推进") == 2
    assert normalized.count("：25 分钟") == 1


def test_weekly_report_upsert_and_get_normalize_content(tmp_path):
    db = tmp_path / "sanitize.db"
    wr = WeeklyReportManager(db_path=str(db))
    ws = date(2026, 4, 12)
    raw = """## <span class='wk-sec wk-sec-3'>3</span> 本周新增事项 <span class='wk-badge wk-badge-top'>TOP</span>
- <span class='wk-item wk-item-new'>周报示例-2026-04-12 <span class='wk-tag wk-tag-learn'>本周学习</span></span>
- <span class='wk-item wk-item-new'>周报示例-2026-04-12 <span class='wk-tag wk-tag-learn'>本周学习</span></span>
"""
    wr.upsert_report(user_id=1, week_start=ws, title="t", content=raw, stats={})
    got = wr.get_report(user_id=1, week_start=ws)
    assert got is not None
    assert "<span" not in got.content
    assert got.content.count("周报示例-2026-04-12 本周学习") == 1
