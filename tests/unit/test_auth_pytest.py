import pytest
from task_manager import TaskManager


def test_register_and_login_success():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    user = tm.create_user("alice", "secret123")
    assert user.username == "alice"
    user2 = tm.verify_user("alice", "secret123")
    assert user2 is not None
    assert user2.username == "alice"
    assert user2.last_login_at is not None


def test_login_fail_wrong_password():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    tm.create_user("bob", "mypassword")
    assert tm.verify_user("bob", "wrongpass") is None


def test_task_scoped_by_user_when_set():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    u1 = tm.create_user("u1", "pass1234")
    u2 = tm.create_user("u2", "pass1234")
    # user 1 creates two tasks
    tm.set_user(u1.id)
    t1 = tm.add_task(title="T1", category="学习", quadrant=1)
    t2 = tm.add_task(title="T2", category="工作", quadrant=2)
    # user 2 creates one task
    tm.set_user(u2.id)
    t3 = tm.add_task(title="T3", category="生活", quadrant=3)
    # verify scoping
    tm.set_user(u1.id)
    titles_u1 = [t.title for t in tm.get_all_tasks()]
    assert titles_u1 == ["T2", "T1"]  # default order desc by created_at
    tm.set_user(u2.id)
    titles_u2 = [t.title for t in tm.get_all_tasks()]
    assert titles_u2 == ["T3"]
    # without user scope, see all
    tm.set_user(None)
    all_titles = [t.title for t in tm.get_all_tasks()]
    assert set(all_titles) >= {"T1", "T2", "T3"}

