from __future__ import annotations
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple
import logging

DEFAULT_DB_PATH = "productivity_manager.db"

@dataclass(frozen=True)
class PomodoroSession:
    id: int
    user_id: Optional[int]
    task_id: Optional[int]
    phase: str
    start_time: datetime
    end_time: datetime
    duration_sec: int
    completed: bool

class PomodoroManager:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self._log = logging.getLogger("zgc.pomodoro")
        self._db_path = db_path
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()
        self._log.info("pomodoro_db_open path=%s", self._db_path)

    def _get_conn(self) -> sqlite3.Connection:
        return self._conn

    def _ensure_schema(self) -> None:
        with self._get_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pomodoro_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    task_id INTEGER,
                    phase TEXT NOT NULL,                -- work | short_break | long_break
                    start_time TIMESTAMP NOT NULL,
                    end_time TIMESTAMP NOT NULL,
                    duration_sec INTEGER NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 1
                )
                """
            )
            # indices for common queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pomo_user ON pomodoro_sessions(user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pomo_start ON pomodoro_sessions(start_time)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pomo_end ON pomodoro_sessions(end_time)")
            conn.commit()

    def _row_to_session(self, r: sqlite3.Row) -> PomodoroSession:
        return PomodoroSession(
            id=int(r["id"]),
            user_id=(int(r["user_id"]) if r["user_id"] is not None else None),
            task_id=(int(r["task_id"]) if r["task_id"] is not None else None),
            phase=str(r["phase"]),
            start_time=datetime.fromisoformat(r["start_time"]),
            end_time=datetime.fromisoformat(r["end_time"]),
            duration_sec=int(r["duration_sec"]),
            completed=bool(r["completed"]),
        )

    def record_session(
        self,
        user_id: Optional[int],
        task_id: Optional[int],
        phase: str,
        start_time: datetime,
        end_time: datetime,
        completed: bool = True,
    ) -> PomodoroSession:
        if phase not in ("work", "short_break", "long_break"):
            raise ValueError("phase 必须为 work/short_break/long_break")
        if end_time < start_time:
            raise ValueError("end_time 不能早于 start_time")
        dur = int((end_time - start_time).total_seconds())
        with self._get_conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO pomodoro_sessions (user_id, task_id, phase, start_time, end_time, duration_sec, completed)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    task_id,
                    phase,
                    start_time.isoformat(timespec="seconds"),
                    end_time.isoformat(timespec="seconds"),
                    dur,
                    1 if completed else 0,
                ),
            )
            conn.commit()
            sid = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM pomodoro_sessions WHERE id = ?", (sid,)).fetchone()
        sess = self._row_to_session(row)
        self._log.info("pomodoro_recorded id=%s user_id=%s task_id=%s phase=%s dur=%s", sid, user_id, task_id, phase, dur)
        return sess

    def get_today_stats(self, user_id: Optional[int], now: Optional[datetime] = None) -> Tuple[int, int]:
        if now is None:
            now = datetime.now()
        start_day = datetime(now.year, now.month, now.day, 0, 0, 0).isoformat(timespec="seconds")
        end_day = datetime(now.year, now.month, now.day, 23, 59, 59).isoformat(timespec="seconds")
        with self._get_conn() as conn:
            if user_id is None:
                rows = conn.execute(
                    """
                    SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                    FROM pomodoro_sessions
                    WHERE completed = 1
                      AND start_time BETWEEN ? AND ?
                      AND phase = 'work'
                    """,
                    (start_day, end_day),
                ).fetchone()
            else:
                rows = conn.execute(
                    """
                    SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                    FROM pomodoro_sessions
                    WHERE completed = 1
                      AND start_time BETWEEN ? AND ?
                      AND phase = 'work'
                      AND user_id IS ?
                    """,
                    (start_day, end_day, user_id),
                ).fetchone()
        return int(rows["c"]), int(rows["s"])

    def get_total_stats(self, user_id: Optional[int]) -> Tuple[int, int]:
        with self._get_conn() as conn:
            if user_id is None:
                rows = conn.execute(
                    """
                    SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                    FROM pomodoro_sessions
                    WHERE completed = 1
                      AND phase = 'work'
                    """
                ).fetchone()
            else:
                rows = conn.execute(
                    """
                    SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                    FROM pomodoro_sessions
                    WHERE completed = 1
                      AND phase = 'work'
                      AND user_id IS ?
                    """,
                    (user_id,),
                ).fetchone()
        return int(rows["c"]), int(rows["s"])

    def list_history(
        self,
        user_id: Optional[int],
        limit: int = 50,
        phase: Optional[str] = None,
    ) -> List[PomodoroSession]:
        sql = "SELECT * FROM pomodoro_sessions WHERE 1=1"
        params: Tuple = ()
        if phase in ("work", "short_break", "long_break"):
            sql += " AND phase = ?"
            params += (phase,)
        if user_id is None:
            sql += " ORDER BY start_time DESC LIMIT ?"
            params += (limit,)
        else:
            sql += " AND user_id IS ? ORDER BY start_time DESC LIMIT ?"
            params += (user_id, limit)
        with self._get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_session(r) for r in rows]

