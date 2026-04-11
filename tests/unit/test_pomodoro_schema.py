import sqlite3
from pomodoro_manager import PomodoroManager

def test_pomodoro_schema_created_in_memory_db(tmp_path):
    db_path = ":memory:"
    pm = PomodoroManager(db_path=db_path)
    # 使用同一连接检查 schema，避免 :memory: 隔离导致查不到表
    conn = pm._get_conn()
    cols = [r[1] for r in conn.execute("PRAGMA table_info(pomodoro_sessions)").fetchall()]
    assert {"id","user_id","task_id","phase","start_time","end_time","duration_sec","completed"}.issubset(set(cols))
    idxs = [r[1] for r in conn.execute("PRAGMA index_list('pomodoro_sessions')").fetchall()]
    assert any("idx_pomo_user" in x for x in idxs)
    assert any("idx_pomo_start" in x for x in idxs)
    assert any("idx_pomo_end" in x for x in idxs)
