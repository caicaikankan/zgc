from datetime import datetime, timedelta
from task_manager import TaskManager

def test_completion_history_recorded_on_update():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    t = tm.add_task("测试完成历史", category="工作", quadrant=1, due_at=datetime.now() + timedelta(hours=1))
    # mark complete
    tm.update_task(t.id, completed=True)
    hist = tm.get_completion_history(t.id)
    assert len(hist) == 1
    assert hist[0].action == "complete"
    # reopen
    tm.update_task(t.id, completed=False)
    hist2 = tm.get_completion_history(t.id)
    actions = [e.action for e in hist2]
    assert "reopen" in actions
