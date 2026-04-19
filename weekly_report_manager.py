from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_DB_PATH = "productivity_manager.db"


@dataclass(frozen=True)
class WeeklyReport:
    id: int
    user_id: Optional[int]
    week_start: date
    week_end: date
    title: str
    content: str
    stats: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class WeeklyReportManager:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self._log = logging.getLogger("zgc.weekly_report")
        self._db_path = db_path
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()
        self._log.info("weekly_report_db_open path=%s", self._db_path)

    def _get_conn(self) -> sqlite3.Connection:
        return self._conn

    def _ensure_schema(self) -> None:
        with self._get_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS weekly_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    week_start DATE NOT NULL,
                    week_end DATE NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    stats_json TEXT NOT NULL DEFAULT '{}',
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL
                )
                """
            )
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_weekly_user_week ON weekly_reports(user_id, week_start)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_weekly_user ON weekly_reports(user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_weekly_week_start ON weekly_reports(week_start)")
            conn.commit()

    def _row_to_report(self, r: sqlite3.Row) -> WeeklyReport:
        stats_raw = r["stats_json"] or "{}"
        try:
            stats = json.loads(stats_raw)
        except Exception:
            stats = {}
        return WeeklyReport(
            id=int(r["id"]),
            user_id=(int(r["user_id"]) if r["user_id"] is not None else None),
            week_start=date.fromisoformat(str(r["week_start"])),
            week_end=date.fromisoformat(str(r["week_end"])),
            title=str(r["title"]),
            content=self.normalize_content(str(r["content"])),
            stats=stats if isinstance(stats, dict) else {},
            created_at=datetime.fromisoformat(str(r["created_at"])),
            updated_at=datetime.fromisoformat(str(r["updated_at"])),
        )

    def normalize_content(self, content: str) -> str:
        text = str(content or "").replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"(?i)<br\s*/?>", "\n", text)
        text = re.sub(r"</?(span|div|h\d)\b[^>]*>", "", text, flags=re.IGNORECASE)
        text = re.sub(r"[ \t]+\n", "\n", text)

        lines = text.split("\n")
        out: List[str] = []
        current_section = ""
        seen_by_section: Dict[str, set] = {}

        def clean_spaces(s: str) -> str:
            s = re.sub(r"\s+", " ", str(s or "")).strip()
            s = re.sub(r"\s+([：:])", r"\1", s)
            s = re.sub(r"([：:])\s*", r"\1", s)
            return s

        for raw in lines:
            line = clean_spaces(raw)
            if not line:
                if out and out[-1] != "":
                    out.append("")
                continue
            if line.startswith("# "):
                out.append(f"# {clean_spaces(line[2:])}")
                current_section = ""
                continue
            if line.startswith("## "):
                head = clean_spaces(line[3:])
                m = re.match(r"^(\d+)[\.\、]?\s*(.*)$", head)
                if m:
                    idx = int(m.group(1))
                    rest = clean_spaces(m.group(2))
                    has_top = ("TOP" in rest.upper()) or ("（Top）" in rest) or ("(Top)" in rest)
                    rest = re.sub(r"\s*[（(]?\s*TOP\s*[)）]?\s*$", "", rest, flags=re.IGNORECASE)
                    head = f"{idx}. {rest}" + ("（Top）" if has_top else "")
                line = f"## {head}"
                out.append(line)
                current_section = line
                seen_by_section.setdefault(current_section, set())
                continue
            if line.startswith("-"):
                item = clean_spaces(line[1:])
                seen = seen_by_section.setdefault(current_section, set())
                if item in seen:
                    continue
                seen.add(item)
                out.append(f"- {item}")
                continue
            out.append(line)

        while out and out[-1] == "":
            out.pop()
        return "\n".join(out)

    def upsert_report(
        self,
        user_id: Optional[int],
        week_start: date,
        title: str,
        content: str,
        stats: Optional[Dict[str, Any]] = None,
    ) -> WeeklyReport:
        ws = week_start.isoformat()
        we = (week_start + timedelta(days=6)).isoformat()
        now = datetime.now().isoformat(timespec="seconds")
        content = self.normalize_content(content)
        stats_json = json.dumps(stats or {}, ensure_ascii=False)
        with self._get_conn() as conn:
            if user_id is None:
                row = conn.execute("SELECT id FROM weekly_reports WHERE user_id IS NULL AND week_start = ?", (ws,)).fetchone()
            else:
                row = conn.execute("SELECT id FROM weekly_reports WHERE user_id IS ? AND week_start = ?", (user_id, ws)).fetchone()
            if row:
                rid = int(row["id"])
                conn.execute(
                    """
                    UPDATE weekly_reports
                    SET title = ?, content = ?, stats_json = ?, week_end = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (title, content, stats_json, we, now, rid),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO weekly_reports (user_id, week_start, week_end, title, content, stats_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, ws, we, title, content, stats_json, now, now),
                )
                rid = int(cur.lastrowid)
            conn.commit()
            rr = conn.execute("SELECT * FROM weekly_reports WHERE id = ?", (rid,)).fetchone()
        return self._row_to_report(rr)

    def get_report(self, user_id: Optional[int], week_start: date) -> Optional[WeeklyReport]:
        ws = week_start.isoformat()
        with self._get_conn() as conn:
            if user_id is None:
                row = conn.execute("SELECT * FROM weekly_reports WHERE user_id IS NULL AND week_start = ?", (ws,)).fetchone()
            else:
                row = conn.execute("SELECT * FROM weekly_reports WHERE user_id IS ? AND week_start = ?", (user_id, ws)).fetchone()
        return self._row_to_report(row) if row else None

    def list_reports(self, user_id: Optional[int], limit: int = 20) -> List[WeeklyReport]:
        with self._get_conn() as conn:
            if user_id is None:
                rows = conn.execute(
                    "SELECT * FROM weekly_reports WHERE user_id IS NULL ORDER BY week_start DESC, id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM weekly_reports WHERE user_id IS ? ORDER BY week_start DESC, id DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
        return [self._row_to_report(r) for r in rows]

    def delete_report(self, user_id: Optional[int], report_id: int) -> bool:
        with self._get_conn() as conn:
            if user_id is None:
                cur = conn.execute("DELETE FROM weekly_reports WHERE id = ? AND user_id IS NULL", (report_id,))
            else:
                cur = conn.execute("DELETE FROM weekly_reports WHERE id = ? AND user_id IS ?", (report_id, user_id))
            conn.commit()
            return cur.rowcount > 0

    def compute_week_stats(self, user_id: Optional[int], week_start: date) -> Dict[str, Any]:
        start_dt = datetime(week_start.year, week_start.month, week_start.day, 0, 0, 0)
        end_dt = start_dt + timedelta(days=6, hours=23, minutes=59, seconds=59)
        start_iso = start_dt.isoformat(timespec="seconds")
        end_iso = end_dt.isoformat(timespec="seconds")

        tasks_created = 0
        tasks_completed = 0
        created_by_category: Dict[str, int] = {}
        completed_by_category: Dict[str, int] = {}
        created_titles: List[str] = []
        completed_titles: List[str] = []

        pomo_work_cnt = 0
        pomo_work_sec = 0
        focus_top: List[Dict[str, Any]] = []

        with self._get_conn() as conn:
            try:
                if user_id is None:
                    row = conn.execute(
                        "SELECT COUNT(1) AS c FROM tasks WHERE created_at BETWEEN ? AND ?",
                        (start_iso, end_iso),
                    ).fetchone()
                    tasks_created = int(row["c"])
                    rows = conn.execute(
                        """
                        SELECT title FROM tasks
                        WHERE created_at BETWEEN ? AND ?
                        ORDER BY created_at DESC, id DESC
                        LIMIT 8
                        """,
                        (start_iso, end_iso),
                    ).fetchall()
                    created_titles = [str(r["title"]) for r in rows]
                    rows = conn.execute(
                        """
                        SELECT category, COUNT(1) AS c FROM tasks
                        WHERE created_at BETWEEN ? AND ?
                        GROUP BY category
                        """,
                        (start_iso, end_iso),
                    ).fetchall()
                    created_by_category = {str(r["category"]): int(r["c"]) for r in rows}

                    row = conn.execute(
                        """
                        SELECT COUNT(1) AS c
                        FROM completion_history h
                        WHERE h.action = 'complete'
                          AND h.timestamp BETWEEN ? AND ?
                        """,
                        (start_iso, end_iso),
                    ).fetchone()
                    tasks_completed = int(row["c"])
                    rows = conn.execute(
                        """
                        SELECT t.title AS title
                        FROM tasks t
                        JOIN (
                            SELECT task_id, MAX(timestamp) AS last_ts
                            FROM completion_history
                            WHERE action = 'complete'
                              AND timestamp BETWEEN ? AND ?
                            GROUP BY task_id
                        ) x ON x.task_id = t.id
                        ORDER BY x.last_ts DESC, t.id DESC
                        LIMIT 20
                        """,
                        (start_iso, end_iso),
                    ).fetchall()
                    completed_titles = [str(r["title"]) for r in rows]
                    rows = conn.execute(
                        """
                        SELECT t.category AS category, COUNT(1) AS c
                        FROM completion_history h
                        JOIN tasks t ON t.id = h.task_id
                        WHERE h.action = 'complete'
                          AND h.timestamp BETWEEN ? AND ?
                        GROUP BY t.category
                        """,
                        (start_iso, end_iso),
                    ).fetchall()
                    completed_by_category = {str(r["category"]): int(r["c"]) for r in rows}
                else:
                    row = conn.execute(
                        "SELECT COUNT(1) AS c FROM tasks WHERE user_id IS ? AND created_at BETWEEN ? AND ?",
                        (user_id, start_iso, end_iso),
                    ).fetchone()
                    tasks_created = int(row["c"])
                    rows = conn.execute(
                        """
                        SELECT title FROM tasks
                        WHERE user_id IS ?
                          AND created_at BETWEEN ? AND ?
                        ORDER BY created_at DESC, id DESC
                        LIMIT 8
                        """,
                        (user_id, start_iso, end_iso),
                    ).fetchall()
                    created_titles = [str(r["title"]) for r in rows]
                    rows = conn.execute(
                        """
                        SELECT category, COUNT(1) AS c FROM tasks
                        WHERE user_id IS ?
                          AND created_at BETWEEN ? AND ?
                        GROUP BY category
                        """,
                        (user_id, start_iso, end_iso),
                    ).fetchall()
                    created_by_category = {str(r["category"]): int(r["c"]) for r in rows}

                    row = conn.execute(
                        """
                        SELECT COUNT(1) AS c
                        FROM completion_history h
                        JOIN tasks t ON t.id = h.task_id
                        WHERE h.action = 'complete'
                          AND h.timestamp BETWEEN ? AND ?
                          AND t.user_id IS ?
                        """,
                        (start_iso, end_iso, user_id),
                    ).fetchone()
                    tasks_completed = int(row["c"])
                    rows = conn.execute(
                        """
                        SELECT t.title AS title
                        FROM tasks t
                        JOIN (
                            SELECT h.task_id AS task_id, MAX(h.timestamp) AS last_ts
                            FROM completion_history h
                            JOIN tasks t2 ON t2.id = h.task_id
                            WHERE h.action = 'complete'
                              AND h.timestamp BETWEEN ? AND ?
                              AND t2.user_id IS ?
                            GROUP BY h.task_id
                        ) x ON x.task_id = t.id
                        WHERE t.user_id IS ?
                        ORDER BY x.last_ts DESC, t.id DESC
                        LIMIT 20
                        """,
                        (start_iso, end_iso, user_id, user_id),
                    ).fetchall()
                    completed_titles = [str(r["title"]) for r in rows]
                    rows = conn.execute(
                        """
                        SELECT t.category AS category, COUNT(1) AS c
                        FROM completion_history h
                        JOIN tasks t ON t.id = h.task_id
                        WHERE h.action = 'complete'
                          AND h.timestamp BETWEEN ? AND ?
                          AND t.user_id IS ?
                        GROUP BY t.category
                        """,
                        (start_iso, end_iso, user_id),
                    ).fetchall()
                    completed_by_category = {str(r["category"]): int(r["c"]) for r in rows}
            except sqlite3.OperationalError:
                pass

            try:
                if user_id is None:
                    row = conn.execute(
                        """
                        SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                        FROM pomodoro_sessions
                        WHERE completed = 1
                          AND phase = 'work'
                          AND start_time BETWEEN ? AND ?
                        """,
                        (start_iso, end_iso),
                    ).fetchone()
                    pomo_work_cnt = int(row["c"])
                    pomo_work_sec = int(row["s"])
                    rows = conn.execute(
                        """
                        SELECT task_id, COALESCE(SUM(duration_sec),0) AS s
                        FROM pomodoro_sessions
                        WHERE completed = 1
                          AND phase = 'work'
                          AND start_time BETWEEN ? AND ?
                          AND task_id IS NOT NULL
                        GROUP BY task_id
                        ORDER BY s DESC, task_id DESC
                        LIMIT 5
                        """,
                        (start_iso, end_iso),
                    ).fetchall()
                else:
                    row = conn.execute(
                        """
                        SELECT COUNT(1) AS c, COALESCE(SUM(duration_sec),0) AS s
                        FROM pomodoro_sessions
                        WHERE completed = 1
                          AND phase = 'work'
                          AND start_time BETWEEN ? AND ?
                          AND user_id IS ?
                        """,
                        (start_iso, end_iso, user_id),
                    ).fetchone()
                    pomo_work_cnt = int(row["c"])
                    pomo_work_sec = int(row["s"])
                    rows = conn.execute(
                        """
                        SELECT task_id, COALESCE(SUM(duration_sec),0) AS s
                        FROM pomodoro_sessions
                        WHERE completed = 1
                          AND phase = 'work'
                          AND start_time BETWEEN ? AND ?
                          AND user_id IS ?
                          AND task_id IS NOT NULL
                        GROUP BY task_id
                        ORDER BY s DESC, task_id DESC
                        LIMIT 5
                        """,
                        (start_iso, end_iso, user_id),
                    ).fetchall()

                focus_top = []
                for r in rows:
                    tid = int(r["task_id"])
                    sec = int(r["s"])
                    title_row = conn.execute("SELECT title FROM tasks WHERE id = ?", (tid,)).fetchone()
                    title = str(title_row["title"]) if title_row else f"任务#{tid}"
                    focus_top.append({"task_id": tid, "title": title, "minutes": sec // 60})
            except sqlite3.OperationalError:
                pass

        def _collapse_titles(items: List[str], limit: int = 8) -> List[str]:
            seen = set()
            out: List[str] = []
            for x in items:
                t = str(x)
                if t not in seen:
                    seen.add(t)
                    out.append(t)
                if len(out) >= limit:
                    break
            return out

        def _collapse_focus(items: List[Dict[str, Any]], limit: int = 5) -> List[Dict[str, Any]]:
            order: List[str] = []
            agg: Dict[str, int] = {}
            for x in items:
                title = str(x.get("title", "") or "").strip()
                minutes = int(x.get("minutes", 0) or 0)
                if title == "":
                    continue
                if title not in agg:
                    agg[title] = 0
                    order.append(title)
                agg[title] += minutes
            merged = [{"title": t, "minutes": agg[t]} for t in order]
            merged.sort(key=lambda x: (int(x.get("minutes", 0)), x.get("title", "")), reverse=True)
            return merged[:limit]

        created_titles = _collapse_titles(created_titles, limit=8)
        completed_titles = _collapse_titles(completed_titles, limit=8)
        focus_top = _collapse_focus(focus_top, limit=5)

        return {
            "week_start": week_start.isoformat(),
            "week_end": (week_start + timedelta(days=6)).isoformat(),
            "tasks_created": tasks_created,
            "tasks_completed": tasks_completed,
            "created_by_category": created_by_category,
            "completed_by_category": completed_by_category,
            "created_titles": created_titles,
            "completed_titles": completed_titles,
            "pomodoro_work_count": pomo_work_cnt,
            "pomodoro_work_minutes": pomo_work_sec // 60,
            "top_focus_tasks": focus_top,
        }

    def render_markdown(self, stats: Dict[str, Any]) -> str:
        ws = str(stats.get("week_start", ""))
        we = str(stats.get("week_end", ""))
        tasks_created = int(stats.get("tasks_created", 0) or 0)
        tasks_completed = int(stats.get("tasks_completed", 0) or 0)
        pomo_cnt = int(stats.get("pomodoro_work_count", 0) or 0)
        pomo_min = int(stats.get("pomodoro_work_minutes", 0) or 0)
        created_titles = stats.get("created_titles") or []
        completed_titles = stats.get("completed_titles") or []
        top_focus_tasks = stats.get("top_focus_tasks") or []

        def _lines(items: List[str]) -> str:
            if not items:
                return "-（无）"
            return "\n".join([f"- {str(x)}" for x in items])

        focus_lines: List[str] = []
        for x in top_focus_tasks:
            try:
                t = str(x.get("title", "") or "").strip()
                mins = int(x.get("minutes", 0) or 0)
                focus_lines.append(f"- {t}：{mins} 分钟")
            except Exception:
                continue
        focus_block = "\n".join(focus_lines) if focus_lines else "-（无）"

        return (
            f"# 个人周报（{ws} ~ {we}）\n\n"
            "## 1. 本周数据概览\n"
            f"- 新增任务：{tasks_created}\n"
            f"- 完成任务：{tasks_completed}\n"
            f"- 专注番茄：{pomo_cnt}\n"
            f"- 专注分钟：{pomo_min}\n\n"
            "## 2. 本周完成事项（Top）\n"
            f"{_lines(list(completed_titles)[:8])}\n\n"
            "## 3. 本周新增事项（Top）\n"
            f"{_lines(list(created_titles)[:8])}\n\n"
            "## 4. 本周专注任务（Top）\n"
            f"{focus_block}\n\n"
            "## 5. 下周计划\n"
            "- \n\n"
            "## 6. 风险与需要支持\n"
            "- \n"
        )
