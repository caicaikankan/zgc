from datetime import datetime
from task_manager import TaskManager


def test_get_tasks_by_due_date_range_basic_and_scoped():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    u1 = tm.create_user("u1", "secret12")
    u2 = tm.create_user("u2", "secret12")
    # create tasks for both users
    tm.set_user(u1.id)
    a = tm.add_task("A", due_at=datetime(2026, 3, 24, 10, 0, 0))
    b = tm.add_task("B", due_at=datetime(2026, 3, 25, 9, 0, 0))
    tm.set_user(u2.id)
    c = tm.add_task("C", due_at=datetime(2026, 3, 24, 18, 0, 0))

    start = datetime(2026, 3, 24, 0, 0, 0)
    end = datetime(2026, 3, 24, 23, 59, 59)

    # scoped = u2 -> only "C"
    tm.set_user(u2.id)
    res_u2 = tm.get_tasks_by_due_date_range(start, end)
    assert [t.title for t in res_u2] == ["C"]

    # scoped = u1 -> only "A"
    tm.set_user(u1.id)
    res_u1 = tm.get_tasks_by_due_date_range(start, end)
    assert [t.title for t in res_u1] == ["A"]

    # unscoped -> "A", "C" (order by due_at asc)
    tm.set_user(None)
    res_all = tm.get_tasks_by_due_date_range(start, end)
    assert [t.title for t in res_all] == ["A", "C"]
