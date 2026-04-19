from task_manager import TaskManager


def test_get_tasks_by_completed_and_purge_respects_scope():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    u1 = tm.create_user("a", "secret12")
    u2 = tm.create_user("b", "secret12")
    tm.set_user(u1.id)
    t1 = tm.add_task("U1-A", category="工作", quadrant=1)
    t2 = tm.add_task("U1-B", category="学习", quadrant=2)
    tm.update_task(t2.id, completed=True)
    tm.set_user(u2.id)
    t3 = tm.add_task("U2-A", category="生活", quadrant=3)
    tm.update_task(t3.id, completed=True)
    # user1 completed vs uncompleted
    tm.set_user(u1.id)
    done_u1 = tm.get_tasks_by_completed(True)
    todo_u1 = tm.get_tasks_by_completed(False)
    assert [t.title for t in done_u1] == ["U1-B"]
    assert [t.title for t in todo_u1] == ["U1-A"]
    # purge completed for user1 only removes its own completed
    removed = tm.delete_completed()
    assert removed == 1
    titles_after = [t.title for t in tm.get_all_tasks()]
    assert set(titles_after) == {"U1-A"}
    # user2 still has its completed one
    tm.set_user(u2.id)
    done_u2 = tm.get_tasks_by_completed(True)
    assert [t.title for t in done_u2] == ["U2-A"]
