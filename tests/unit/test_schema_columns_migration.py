from task_manager import TaskManager

def test_tasks_table_has_new_columns():
    tm = TaskManager(db_path=":memory:", seed_tasks=False)
    conn = tm._get_conn()
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
    assert "priority" in cols
    assert "is_recurring" in cols
    assert "recurrence_rule" in cols
    assert "recurrence_until" in cols
