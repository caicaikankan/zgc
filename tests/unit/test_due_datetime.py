import pytest
from datetime import datetime
from task_manager import TaskManager


def test_schema_contains_due_at():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    cols = [r["name"] for r in tm._get_conn().execute("PRAGMA table_info(tasks)").fetchall()]
    assert "due_at" in cols


def test_add_task_with_due_at_and_read_back():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    due = datetime(2025, 1, 2, 15, 30, 0)
    t = tm.add_task(title="带截止时间任务", due_at=due)
    got = tm.get_task(t.id)
    assert got is not None
    assert got.due_at is not None
    assert got.due_at == due


def test_update_task_due_at_changes_value():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    t = tm.add_task(title="更新截止时间任务")
    due1 = datetime(2026, 3, 26, 9, 0, 0)
    tm.update_task(t.id, due_at=due1)
    got1 = tm.get_task(t.id)
    assert got1 is not None and got1.due_at == due1
    due2 = datetime(2026, 3, 27, 18, 15, 0)
    tm.update_task(t.id, due_at=due2)
    got2 = tm.get_task(t.id)
    assert got2 is not None and got2.due_at == due2


def test_export_csv_includes_due_at_column():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    due = datetime(2025, 5, 20, 8, 0, 0)
    tm.add_task(title="CSV任务", due_at=due)
    data = tm.export_csv()
    text = data.decode("utf-8-sig")
    header = text.splitlines()[0]
    assert "due_at" in header.split(",")
