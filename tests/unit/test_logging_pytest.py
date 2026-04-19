import logging
from task_manager import TaskManager


class _ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []
    def emit(self, record):
        self.records.append(record)


def test_task_manager_emits_logs_on_crud():
    lg = logging.getLogger("zgc.task_manager")
    handler = _ListHandler()
    lg.addHandler(handler)
    lg.setLevel(logging.INFO)
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    u = tm.create_user("u", "secret12")
    assert any("user_created" in r.getMessage() for r in handler.records)
    tm.set_user(u.id)
    t = tm.add_task("A", category="工作", quadrant=1)
    assert any("task_added" in r.getMessage() for r in handler.records)
    tm.update_task(t.id, completed=True)
    assert any("task_updated" in r.getMessage() for r in handler.records)
    tm.delete_task(t.id)
    assert any("task_deleted" in r.getMessage() for r in handler.records)
    lg.removeHandler(handler)
