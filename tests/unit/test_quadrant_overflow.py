from datetime import datetime, timedelta

import app as app_module
from task_manager import Task


def _mk(id_, title, *, due=None, completed=False, category="学习"):
    base = datetime(2026, 4, 18, 10, 0, 0)
    return Task(
        id=id_,
        title=title,
        description="desc",
        category=category,
        quadrant=2,
        created_at=base - timedelta(hours=1),
        updated_at=base,
        due_at=due if due is not None else (base + timedelta(days=1)),
        completed=completed,
    )


def test_split_visible_overflow_uses_first_five():
    visible, overflow = app_module.split_visible_overflow(list(range(8)), visible_limit=5)
    assert visible == [0, 1, 2, 3, 4]
    assert overflow == [5, 6, 7]


def test_build_quadrant_panel_html_adds_expandable_more_card():
    tasks = [_mk(i, f"任务{i}") for i in range(1, 8)]
    html = app_module.build_quadrant_panel_html(tasks, "panel-b", "B象限", "重要但不紧急", visible_limit=5)
    assert "展开剩余 2 个任务" in html
    assert html.count("class='card task-card") == 7
    assert "<details class='more-card'>" in html
    assert "task-study" in html
    assert "btn btn-icon" in html
    assert "panel-pin" in html
    assert "card-tape" in html


def test_build_quadrant_panel_html_without_overflow_has_no_more_card():
    tasks = [_mk(i, f"任务{i}") for i in range(1, 5)]
    html = app_module.build_quadrant_panel_html(tasks, "panel-a", "A象限", "重要且紧急", visible_limit=5)
    assert "展开剩余" not in html
    assert "<details class='more-card'>" not in html


def test_build_quadrant_panel_html_marks_overdue_and_completed_cards():
    base = datetime(2026, 4, 18, 10, 0, 0)
    tasks = [
        _mk(1, "过期任务", due=base - timedelta(hours=2), completed=False, category="工作"),
        _mk(2, "完成任务", due=base - timedelta(hours=1), completed=True, category="健康"),
    ]
    html = app_module.build_quadrant_panel_html(tasks, "panel-a", "A象限", "重要且紧急", visible_limit=5)
    assert "task-overdue" in html
    assert "⚠ 逾期" in html
    assert "task-completed" in html
    assert "done-mark" in html
