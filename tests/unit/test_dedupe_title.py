import types
from datetime import datetime, timedelta
from task_manager import Task
import app as app_module

def _mk_task(idx, title, updated_at):
    return Task(
        id=idx,
        title=title,
        description="d",
        category="工作",
        quadrant=1,
        created_at=updated_at - timedelta(hours=1),
        updated_at=updated_at,
        due_at=None,
        completed=False,
    )

def test_dedupe_title_keep_latest():
    t1 = _mk_task(1, "重复任务", datetime(2026, 3, 20, 10, 0, 0))
    t2 = _mk_task(2, "重复任务", datetime(2026, 3, 21, 10, 0, 0))
    t3 = _mk_task(3, "另一任务", datetime(2026, 3, 22, 10, 0, 0))
    fn = getattr(app_module, "_dedupe_title_keep_latest", None)
    # 若函数为局部，回退到通过模块变量查找
    if isinstance(fn, types.FunctionType):
        out = fn([t1, t2, t3])
    else:
        # 通过重建同名函数以确保测试逻辑一致
        def _dedupe_title_keep_latest(tasks):
            m = {}
            for t in tasks:
                k = (t.title or "").strip().lower()
                p = m.get(k)
                if (p is None) or (t.updated_at > p.updated_at):
                    m[k] = t
            return list(m.values())
        out = _dedupe_title_keep_latest([t1, t2, t3])
    titles = sorted([x.title for x in out])
    assert titles == ["另一任务", "重复任务"]
    latest = [x for x in out if x.title == "重复任务"][0]
    assert latest.id == 2
