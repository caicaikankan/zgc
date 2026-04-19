import pytest
from datetime import datetime
import time
from task_manager import TaskManager, Task


def test_add_task_defaults():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    task = tm.add_task(title="测试任务")
    assert isinstance(task, Task)
    assert task.title == "测试任务"
    assert task.description == ""
    assert task.category == "工作"
    assert task.quadrant == 1
    assert isinstance(task.created_at, datetime)
    assert isinstance(task.updated_at, datetime)
    assert task.completed is False
    assert isinstance(task.id, int)
    assert tm.get_task(task.id) is not None


def test_update_task_fields():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    task = tm.add_task(title="原始标题", description="原始描述", category="工作", quadrant=2)
    updated = tm.update_task(
        task.id,
        title="新标题",
        description="新描述",
        category="学习",
        quadrant=1,
        completed=True,
    )
    assert updated is not None
    assert updated.title == "新标题"
    assert updated.description == "新描述"
    assert updated.category == "学习"
    assert updated.quadrant == 1
    assert updated.completed is True


def test_delete_task():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    task = tm.add_task(title="待删除")
    assert tm.delete_task(task.id) is True
    assert tm.get_task(task.id) is None
    assert tm.delete_task(task.id) is False


def test_get_tasks_by_category_and_quadrant():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    t1 = tm.add_task(title="A", category="学习", quadrant=1)
    t2 = tm.add_task(title="B", category="工作", quadrant=2)
    t3 = tm.add_task(title="C", category="学习", quadrant=3)
    by_cat = tm.get_tasks_by_category("学习")
    assert set(x.id for x in by_cat) == {t1.id, t3.id}
    by_quadrant = tm.get_tasks_by_quadrant(2)
    assert [x.id for x in by_quadrant] == [t2.id]


def test_get_all_categories_and_quadrants():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    tm.add_task(title="A", category="学习", quadrant=1)
    tm.add_task(title="B", category="工作", quadrant=2)
    tm.add_task(title="C", category="生活", quadrant=4)
    cats = tm.get_all_categories()
    quads = tm.get_all_quadrants()
    assert cats == ["工作", "学习", "生活", "健康"]
    assert quads == [1, 2, 3, 4]


def test_search_tasks_title_and_description():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    tm.add_task(title="阅读《Python进阶》", description="每天10页", category="学习", quadrant=2)
    tm.add_task(title="整理周报", description="包含问题与风险", category="工作", quadrant=2)
    tm.add_task(title="健身计划", description="Python肌群训练", category="健康", quadrant=1)
    res1 = tm.search_tasks("阅读")
    assert len(res1) == 1 and "阅读" in res1[0].title
    res2 = tm.search_tasks("Python")
    assert len(res2) == 2


def test_sorting_by_created_and_updated():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    t1 = tm.add_task(title="A", category="学习", quadrant=1)
    time.sleep(1)
    t2 = tm.add_task(title="B", category="工作", quadrant=2)
    tasks_created_asc = tm.get_all_tasks(order_by="created_at", ascending=True)
    assert [t.title for t in tasks_created_asc][:2] == ["A", "B"]
    tm.update_task(t2.id, title="B-更新")
    tasks_updated_desc = tm.get_all_tasks(order_by="updated_at", ascending=False)
    assert tasks_updated_desc[0].id == t2.id


def test_completion_history_recording():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    t = tm.add_task(title="历史测试", category="工作", quadrant=2)
    tm.update_task(t.id, completed=True)
    tm.update_task(t.id, completed=False)
    hist = tm.get_completion_history(t.id)
    assert len(hist) == 2
    assert hist[0].action in ("complete", "reopen")
    assert {e.action for e in hist} == {"complete", "reopen"}
