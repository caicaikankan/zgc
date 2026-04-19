from datetime import datetime, timedelta
from task_manager import Task
import app as app_module

def _t(idx, title, completed=False, due=None):
    base = datetime(2026, 3, 27, 10, 0, 0)
    return Task(
        id=idx,
        title=title,
        description="",
        category="工作",
        quadrant=1,
        created_at=base - timedelta(days=1),
        updated_at=base,
        due_at=due,
        completed=completed,
    )

def test_compute_task_stats_breakdown():
    now = datetime(2026, 3, 27, 10, 0, 0)
    past = now - timedelta(days=1)
    future = now + timedelta(days=1)
    tasks = [
        _t(1, "A", completed=False, due=past),   # 未完成（过期）
        _t(2, "B", completed=False, due=past),   # 未完成（过期）
        _t(3, "C", completed=False, due=None),   # 未完成（无截止）
        _t(4, "D", completed=False, due=None),   # 未完成（无截止）
        _t(5, "E", completed=False, due=future), # 待完成（未过期）
        _t(6, "F", completed=False, due=future), # 待完成（未过期）
    ]
    s = app_module.compute_task_stats(tasks, now=now)
    assert s["total"] == 6
    assert s["completed"] == 0
    assert s["overdue"] == 2
    assert s["no_due"] == 2
    assert s["upcoming"] == 2


def test_calculate_statistics_uses_given_task_list():
    tasks = [
        _t(1, "A", due=None),
        _t(2, "B", due=None),
        _t(3, "C", due=None),
    ]
    tasks[0] = tasks[0].__class__(**{**tasks[0].__dict__, "category": "学习", "quadrant": 2})
    tasks[1] = tasks[1].__class__(**{**tasks[1].__dict__, "category": "学习", "quadrant": 2})
    tasks[2] = tasks[2].__class__(**{**tasks[2].__dict__, "category": "工作", "quadrant": 1})
    total, category_stats, quadrant_stats = app_module.calculate_statistics(tasks)
    assert total == 3
    assert category_stats["学习"] == 2
    assert category_stats["工作"] == 1
    assert quadrant_stats[2] == 2
    assert quadrant_stats[1] == 1


def test_get_display_tasks_applies_status_filter_and_dedupe():
    tm = app_module.TaskManager(db_path=":memory:", seed_tasks=False)
    a1 = tm.add_task("重复任务", category="学习", quadrant=2)
    a2 = tm.add_task("重复任务", category="学习", quadrant=2)
    b = tm.add_task("独立任务", category="工作", quadrant=1)
    tm.update_task(a1.id, completed=True)
    tm.update_task(a2.id, completed=False)
    tm.update_task(b.id, completed=False)

    all_tasks = app_module.get_display_tasks(tm, status_filter="全部")
    todo_tasks = app_module.get_display_tasks(tm, status_filter="仅未完成")
    done_tasks = app_module.get_display_tasks(tm, status_filter="仅已完成")

    assert len(all_tasks) == 2
    assert sorted(t.title for t in all_tasks) == ["独立任务", "重复任务"]
    assert len(todo_tasks) == 2
    assert sorted(t.title for t in todo_tasks) == ["独立任务", "重复任务"]
    assert len(done_tasks) == 1
    assert done_tasks[0].title == "重复任务"


def test_build_task_summary_message_prefers_overdue_signal():
    msg = app_module.build_task_summary_message(
        6,
        {1: 2, 2: 1, 3: 1, 4: 2},
        {"completed": 1, "overdue": 2, "upcoming": 2, "no_due": 1},
    )
    assert "6 个任务" in msg
    assert "2 个逾期" in msg or "已有 2 个逾期" in msg


def test_build_stats_strip_html_contains_summary_and_ring_markup():
    html = app_module.build_stats_strip_html(
        4,
        {"工作": 1, "学习": 1, "生活": 1, "健康": 1},
        {1: 1, 2: 1, 3: 1, 4: 1},
        {"completed": 2, "overdue": 0, "upcoming": 1, "no_due": 1},
    )
    assert "今日任务气压表" in html
    assert "mini-ring" in html
    assert "meter-fill quad-a" in html
    assert "meta-pill" in html
    assert "cat-pill-row" in html


def test_build_pomodoro_timer_html_uses_battery_and_bubble_markup():
    html = app_module.build_pomodoro_timer_html(
        "写课程报告",
        {"label": "工作", "ring_class": "work", "icon": "⏱️", "message": "保持专注"},
        12,
        34,
        56,
    )
    assert "pomodoro-battery" in html
    assert "pomodoro-battery-fill work" in html
    assert "pomodoro-bubble" in html
    assert "12:34" in html


def test_weekly_mood_meta_and_export_html_render_title_and_badge():
    mood = app_module.weekly_mood_meta("忙碌周")
    assert mood["emoji"] == "💪"
    assert mood["class"] == "mood-busy"

    export_html = app_module.build_weekly_export_html("测试周报", "忙碌周", "<div class='weekly-md'>内容</div>")
    assert "测试周报" in export_html
    assert "忙碌周" in export_html
    assert "weekly-md" in export_html
    assert "column-count: 2" in export_html
