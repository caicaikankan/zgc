from task_manager import TaskManager


def test_export_csv_headers_and_rows():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    tm.add_task("A", category="学习", quadrant=1)
    tm.add_task("B", category="工作", quadrant=2)
    data = tm.export_csv()
    text = data.decode("utf-8-sig")
    lines = [line for line in text.strip().splitlines() if line.strip()]
    assert lines[0].split(",") == ["id", "title", "description", "category", "quadrant", "created_at", "updated_at", "due_at", "completed", "priority", "is_recurring", "recurrence_rule", "recurrence_until"]
    assert len(lines) == 1 + 2


def test_count_tasks_scoped_and_unscoped():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    u1 = tm.create_user("u1", "secret12")
    u2 = tm.create_user("u2", "secret12")
    tm.set_user(u1.id)
    tm.add_task("U1-A", category="学习", quadrant=1)
    tm.add_task("U1-B", category="工作", quadrant=2)
    tm.set_user(u2.id)
    tm.add_task("U2-A", category="生活", quadrant=3)
    # unscoped count = all
    tm.set_user(None)
    assert tm.count_tasks(scoped=False) == 3
    # scoped counts
    tm.set_user(u1.id)
    assert tm.count_tasks(scoped=True) == 2
    tm.set_user(u2.id)
    assert tm.count_tasks(scoped=True) == 1


def test_invalid_category_and_quadrant_raise():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    try:
        tm.add_task("X", category="其它", quadrant=1)
        assert False, "should raise"
    except ValueError:
        pass
    try:
        tm.add_task("Y", category="工作", quadrant=5)
        assert False, "should raise"
    except ValueError:
        pass


def test_update_not_found_returns_none():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    assert tm.update_task(999, title="no") is None
