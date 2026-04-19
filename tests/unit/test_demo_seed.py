from task_manager import TaskManager


def test_ensure_demo_user_and_tasks_creates_demo_and_tasks():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    uid = tm.ensure_demo_user_and_tasks()
    assert isinstance(uid, int)
    demo = tm.get_user_by_username("demo")
    assert demo is not None and demo.id == uid
    tm.set_user(uid)
    tasks = tm.get_all_tasks()
    assert len(tasks) > 0
    assert any(t.quadrant == 1 for t in tasks)
    assert any(t.quadrant == 2 for t in tasks)
    assert any(t.quadrant == 3 for t in tasks)
    assert any(t.quadrant == 4 for t in tasks)
    assert any(t.due_at is not None for t in tasks)
