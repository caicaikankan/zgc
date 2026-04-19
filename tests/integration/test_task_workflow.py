import pytest
from datetime import datetime, timedelta

pytestmark = pytest.mark.integration

def test_complete_task_workflow(tm):
    t = tm.add_task("流程测试", category="工作", quadrant=1, due_at=datetime.now() + timedelta(hours=2))
    tm.update_task(t.id, description="更新描述", priority="高")
    tm.update_task(t.id, completed=True)
    done = tm.get_tasks_by_completed(True)
    assert any(x.id == t.id for x in done)
    tm.update_task(t.id, completed=False)
    undone = tm.get_tasks_by_completed(False)
    assert any(x.id == t.id for x in undone)
    ok = tm.delete_task(t.id)
    assert ok

def test_task_filtering(tm):
    a = tm.add_task("A", category="学习", quadrant=2, due_at=datetime.now() + timedelta(hours=1))
    b = tm.add_task("B", category="工作", quadrant=1, due_at=datetime.now() + timedelta(days=1))
    c = tm.add_task("C", category="生活", quadrant=3)
    res_cat = tm.get_tasks_by_category("工作")
    assert any(x.id == b.id for x in res_cat)
    res_quad = tm.get_tasks_by_quadrant(2)
    assert any(x.id == a.id for x in res_quad)
    res_search = tm.search_tasks("A")
    assert any(x.id == a.id for x in res_search)
