from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Sequence, Tuple
import os
import hashlib
import hmac
import logging

DEFAULT_CATEGORIES: Sequence[str] = ("工作", "学习", "生活", "健康")
DEFAULT_DB_PATH = "productivity_manager.db"

@dataclass(frozen=True)
class Task:
    id: int
    title: str
    description: str
    category: str
    quadrant: int
    created_at: datetime
    updated_at: datetime
    due_at: Optional[datetime]
    completed: bool
    priority: str = "中"
    is_recurring: bool = False
    recurrence_rule: str = "none"
    recurrence_until: Optional[datetime] = None

@dataclass(frozen=True)
class User:
    id: int
    username: str
    password_hash: str
    email: Optional[str]
    created_at: datetime
    last_login_at: Optional[datetime]

@dataclass(frozen=True)
class CompletionEvent:
    task_id: int
    action: str
    timestamp: datetime

class TaskManager:
    def __init__(self, db_path: str = DEFAULT_DB_PATH, seed_tasks: bool = True):
        self._log = logging.getLogger("zgc.task_manager")
        self._db_path = db_path
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._user_id: Optional[int] = None
        self._ensure_schema()
        if seed_tasks:
            self._ensure_seed_tasks()
        self._log.info("db_open path=%s", self._db_path)

    def _get_conn(self) -> sqlite3.Connection:
        return self._conn

    def _ensure_schema(self) -> None:
        with self._get_conn() as conn:
            # users table
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    email TEXT,
                    created_at TIMESTAMP NOT NULL,
                    last_login_at TIMESTAMP
                )
                """
            )
            ucols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            if "email" not in ucols:
                conn.execute("ALTER TABLE users ADD COLUMN email TEXT")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT NOT NULL,
                    quadrant INTEGER NOT NULL CHECK (quadrant BETWEEN 1 AND 4),
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    due_at TIMESTAMP,
                    completed INTEGER NOT NULL DEFAULT 0,
                    priority TEXT DEFAULT '中',
                    is_recurring INTEGER NOT NULL DEFAULT 0,
                    recurrence_rule TEXT DEFAULT 'none',
                    recurrence_until TIMESTAMP
                )
                """
            )
            # add user_id column if upgrading from old schema
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
            if "user_id" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER")
            if "due_at" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN due_at TIMESTAMP")
            if "priority" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT '中'")
            if "is_recurring" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN is_recurring INTEGER NOT NULL DEFAULT 0")
            if "recurrence_rule" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN recurrence_rule TEXT DEFAULT 'none'")
            if "recurrence_until" not in cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN recurrence_until TIMESTAMP")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_category ON tasks(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_quadrant ON tasks(quadrant)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_updated_at ON tasks(updated_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_recur_rule ON tasks(recurrence_rule)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_recur_until ON tasks(recurrence_until)")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS completion_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_history_task_id ON completion_history(task_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_history_timestamp ON completion_history(timestamp)")
            conn.commit()

    # region auth helpers
    def _hash_password(self, password: str, iterations: int = 120_000) -> str:
        salt = os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"

    def _verify_password(self, password: str, stored: str) -> bool:
        try:
            algo, iters_str, salt_hex, hash_hex = stored.split("$", 3)
            if algo != "pbkdf2_sha256":
                return False
            iterations = int(iters_str)
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
            dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
            return hmac.compare_digest(dk, expected)
        except Exception:
            return False

    def create_user(self, username: str, password: str, email: Optional[str] = None) -> User:
        username = (username or "").strip()
        if not username or len(password) < 6:
            raise ValueError("用户名不能为空且密码至少6位")
        now = self._now_iso()
        pwd = self._hash_password(password)
        with self._get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, email, created_at) VALUES (?, ?, ?, ?)",
                (username, pwd, email, now),
            )
            conn.commit()
            uid = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            user = self._row_to_user(row)
            self._log.info("user_created id=%s username=%s", user.id, user.username)
            return user

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            id=int(row["id"]),
            username=str(row["username"]),
            password_hash=str(row["password_hash"]),
            email=str(row["email"]) if row["email"] is not None else None,
            created_at=datetime.fromisoformat(row["created_at"]),
            last_login_at=datetime.fromisoformat(row["last_login_at"]) if row["last_login_at"] else None,
        )

    def get_user_by_username(self, username: str) -> Optional[User]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            return self._row_to_user(row) if row else None

    def verify_user(self, username: str, password: str) -> Optional[User]:
        user = self.get_user_by_username(username)
        if user and self._verify_password(password, user.password_hash):
            with self._get_conn() as conn:
                now = self._now_iso()
                conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now, user.id))
                conn.commit()
            # reload with updated last_login_at
            self._log.info("login_success username=%s", username)
            return self.get_user_by_username(username)
        self._log.warning("login_failed username=%s", username)
        return None

    def set_user(self, user_id: Optional[int]) -> None:
        self._user_id = user_id

    def current_user_id(self) -> Optional[int]:
        return self._user_id
    # endregion

    def _row_to_task(self, row: sqlite3.Row) -> Task:
        return Task(
            id=int(row["id"]),
            title=str(row["title"]),
            description=str(row["description"] or ""),
            category=str(row["category"]),
            quadrant=int(row["quadrant"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            due_at=(datetime.fromisoformat(row["due_at"]) if ("due_at" in row.keys() and row["due_at"]) else None),
            completed=bool(row["completed"]),
            priority=str(row["priority"]) if "priority" in row.keys() and row["priority"] is not None else "中",
            is_recurring=bool(row["is_recurring"]) if "is_recurring" in row.keys() and row["is_recurring"] is not None else False,
            recurrence_rule=str(row["recurrence_rule"]) if "recurrence_rule" in row.keys() and row["recurrence_rule"] is not None else "none",
            recurrence_until=(datetime.fromisoformat(row["recurrence_until"]) if ("recurrence_until" in row.keys() and row["recurrence_until"]) else None),
        )

    def _now_iso(self) -> str:
        return datetime.now().isoformat(timespec="seconds")

    def _ensure_seed_tasks(self) -> None:
        with self._get_conn() as conn:
            row = conn.execute("SELECT COUNT(1) AS c FROM tasks").fetchone()
            if row and int(row["c"]) > 0:
                return
            now = self._now_iso()
            seed_tasks = [
                ("整理本周工作计划", "拆解里程碑与风险点", "工作", 2),
                ("复习Python基础", "完成1小时练习", "学习", 1),
                ("预约体检", "电话/小程序完成预约", "健康", 1),
                ("家庭收纳", "整理衣柜与抽屉", "生活", 3),
                ("阅读10页书", "放松但持续积累", "学习", 4),
            ]
            for title, description, category, quadrant in seed_tasks:
                conn.execute(
                    """
                    INSERT INTO tasks (user_id, title, description, category, quadrant, created_at, updated_at, completed)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (None, title, description, category, quadrant, now, now),
                )
            conn.commit()
        self._log.info("seed_tasks_inserted")

    def add_task(self, title: str, description: str = "", category: str = "工作", quadrant: int = 1, due_at: Optional[datetime] = None, priority: str = "中", is_recurring: bool = False, recurrence_rule: str = "none", recurrence_until: Optional[datetime] = None) -> Task:
        if category not in DEFAULT_CATEGORIES:
            raise ValueError("category 必须为: 工作/学习/生活/健康")
        if quadrant not in (1, 2, 3, 4):
            raise ValueError("quadrant 必须为 1-4")
        if priority not in ("高", "中", "低"):
            raise ValueError("priority 必须为: 高/中/低")
        if recurrence_rule not in ("none", "daily", "weekly", "monthly"):
            raise ValueError("recurrence_rule 必须为: none/daily/weekly/monthly")
        now = self._now_iso()
        due_iso = due_at.isoformat(timespec="seconds") if due_at else None
        until_iso = recurrence_until.isoformat(timespec="seconds") if recurrence_until else None
        with self._get_conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO tasks (user_id, title, description, category, quadrant, created_at, updated_at, due_at, completed, priority, is_recurring, recurrence_rule, recurrence_until)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (self._user_id, title, description, category, quadrant, now, now, due_iso, priority, int(is_recurring), recurrence_rule, until_iso),
            )
            conn.commit()
            task_id = int(cur.lastrowid)
        task = self.get_task(task_id)
        if task is None:
            raise RuntimeError("新增任务后读取失败")
        self._log.info("task_added id=%s title=%s category=%s quadrant=%s user_id=%s", task.id, title, category, quadrant, self._user_id)
        return task

    def get_task(self, task_id: int) -> Optional[Task]:
        with self._get_conn() as conn:
            if self._user_id is None:
                row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            else:
                row = conn.execute("SELECT * FROM tasks WHERE id = ? AND user_id IS ?", (task_id, self._user_id)).fetchone()
            return self._row_to_task(row) if row else None

    def get_all_tasks(self, order_by: str = "created_at", ascending: bool = False) -> List[Task]:
        order = "ASC" if ascending else "DESC"
        col = "created_at" if order_by not in ("created_at", "updated_at") else order_by
        if self._user_id is None:
            sql = f"SELECT * FROM tasks ORDER BY {col} {order}, id DESC"
            params: Tuple = ()
        else:
            sql = f"SELECT * FROM tasks WHERE user_id IS ? ORDER BY {col} {order}, id DESC"
            params = (self._user_id,)
        with self._get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_task(r) for r in rows]

    def search_tasks(self, keyword: str, order_by: str = "created_at", ascending: bool = False) -> List[Task]:
        kw = (keyword or "").strip()
        if kw == "":
            return self.get_all_tasks(order_by=order_by, ascending=ascending)
        order = "ASC" if ascending else "DESC"
        col = "created_at" if order_by not in ("created_at", "updated_at") else order_by
        if self._user_id is None:
            sql = f"""
                SELECT * FROM tasks
                WHERE title LIKE ? OR description LIKE ?
                ORDER BY {col} {order}, id DESC
            """
            params_prefix: Tuple = ()
        else:
            sql = f"""
                SELECT * FROM tasks
                WHERE (title LIKE ? OR description LIKE ?)
                  AND user_id IS ?
                ORDER BY {col} {order}, id DESC
            """
            params_prefix = ()
        pattern = f"%{kw}%"
        with self._get_conn() as conn:
            if self._user_id is None:
                rows = conn.execute(sql, (pattern, pattern)).fetchall()
            else:
                rows = conn.execute(sql, (pattern, pattern, self._user_id)).fetchall()
            return [self._row_to_task(r) for r in rows]

    def update_task(
        self,
        task_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        quadrant: Optional[int] = None,
        completed: Optional[bool] = None,
        due_at: Optional[datetime] = None,
        priority: Optional[str] = None,
        is_recurring: Optional[bool] = None,
        recurrence_rule: Optional[str] = None,
        recurrence_until: Optional[datetime] = None,
    ) -> Optional[Task]:
        existing = self.get_task(task_id)
        if existing is None:
            self._log.warning("task_update_not_found id=%s", task_id)
            return None
        new_title = existing.title if title is None else title
        new_description = existing.description if description is None else description
        new_category = existing.category if category is None else category
        new_quadrant = existing.quadrant if quadrant is None else quadrant
        new_completed = existing.completed if completed is None else bool(completed)
        new_due_iso = (existing.due_at.isoformat(timespec="seconds") if due_at is None and existing.due_at else (due_at.isoformat(timespec="seconds") if due_at is not None else None))
        new_priority = existing.priority if priority is None else priority
        new_is_recurring = existing.is_recurring if is_recurring is None else bool(is_recurring)
        new_recur_rule = existing.recurrence_rule if recurrence_rule is None else recurrence_rule
        new_recur_until = existing.recurrence_until if recurrence_until is None else recurrence_until
        if new_category not in DEFAULT_CATEGORIES:
            raise ValueError("category 必须为: 工作/学习/生活/健康")
        if new_quadrant not in (1, 2, 3, 4):
            raise ValueError("quadrant 必须为 1-4")
        if new_priority not in ("高", "中", "低"):
            raise ValueError("priority 必须为: 高/中/低")
        if new_recur_rule not in ("none", "daily", "weekly", "monthly"):
            raise ValueError("recurrence_rule 必须为: none/daily/weekly/monthly")
        now = self._now_iso()
        until_iso = new_recur_until.isoformat(timespec="seconds") if new_recur_until else None
        with self._get_conn() as conn:
            if self._user_id is None:
                conn.execute(
                    """
                    UPDATE tasks
                    SET title = ?, description = ?, category = ?, quadrant = ?, updated_at = ?, due_at = ?, completed = ?, priority = ?, is_recurring = ?, recurrence_rule = ?, recurrence_until = ?
                    WHERE id = ?
                    """,
                    (new_title, new_description, new_category, new_quadrant, now, new_due_iso, int(new_completed), new_priority, int(new_is_recurring), new_recur_rule, until_iso, task_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE tasks
                    SET title = ?, description = ?, category = ?, quadrant = ?, updated_at = ?, due_at = ?, completed = ?, priority = ?, is_recurring = ?, recurrence_rule = ?, recurrence_until = ?
                    WHERE id = ? AND user_id IS ?
                    """,
                    (new_title, new_description, new_category, new_quadrant, now, new_due_iso, int(new_completed), new_priority, int(new_is_recurring), new_recur_rule, until_iso, task_id, self._user_id),
                )
            if existing.completed != new_completed:
                conn.execute(
                    """
                    INSERT INTO completion_history (task_id, action, timestamp)
                    VALUES (?, ?, ?)
                    """,
                    (task_id, "complete" if new_completed else "reopen", now),
                )
            conn.commit()
        updated = self.get_task(task_id)
        if updated:
            self._log.info("task_updated id=%s completed=%s quadrant=%s", task_id, int(new_completed), new_quadrant)
        return updated

    def delete_task(self, task_id: int) -> bool:
        with self._get_conn() as conn:
            if self._user_id is None:
                cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            else:
                cur = conn.execute("DELETE FROM tasks WHERE id = ? AND user_id IS ?", (task_id, self._user_id))
            conn.commit()
            ok = cur.rowcount > 0
            self._log.info("task_deleted id=%s ok=%s", task_id, ok)
            return ok

    def get_tasks_by_category(self, category: str, order_by: str = "created_at", ascending: bool = False) -> List[Task]:
        order = "ASC" if ascending else "DESC"
        col = "created_at" if order_by not in ("created_at", "updated_at") else order_by
        if self._user_id is None:
            sql = f"SELECT * FROM tasks WHERE category = ? ORDER BY {col} {order}, id DESC"
            params_suffix: Tuple = ()
        else:
            sql = f"SELECT * FROM tasks WHERE category = ? AND user_id IS ? ORDER BY {col} {order}, id DESC"
            params_suffix = (self._user_id,)
        with self._get_conn() as conn:
            rows = conn.execute(sql, (category, *params_suffix)).fetchall()
            return [self._row_to_task(r) for r in rows]

    def get_tasks_by_quadrant(self, quadrant: int, order_by: str = "created_at", ascending: bool = False) -> List[Task]:
        order = "ASC" if ascending else "DESC"
        col = "created_at" if order_by not in ("created_at", "updated_at") else order_by
        if self._user_id is None:
            sql = f"SELECT * FROM tasks WHERE quadrant = ? ORDER BY {col} {order}, id DESC"
            params_suffix: Tuple = ()
        else:
            sql = f"SELECT * FROM tasks WHERE quadrant = ? AND user_id IS ? ORDER BY {col} {order}, id DESC"
            params_suffix = (self._user_id,)
        with self._get_conn() as conn:
            rows = conn.execute(sql, (quadrant, *params_suffix)).fetchall()
            return [self._row_to_task(r) for r in rows]

    def get_tasks_by_due_date_range(
        self,
        start: datetime,
        end: datetime,
        order_by: str = "due_at",
        ascending: bool = True,
    ) -> List[Task]:
        order = "ASC" if ascending else "DESC"
        col = "due_at" if order_by not in ("due_at", "created_at", "updated_at") else order_by
        if self._user_id is None:
            sql = f"""
                SELECT * FROM tasks
                WHERE due_at IS NOT NULL
                  AND due_at BETWEEN ? AND ?
                ORDER BY {col} {order}, id DESC
            """
            params: Tuple = (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds"))
        else:
            sql = f"""
                SELECT * FROM tasks
                WHERE due_at IS NOT NULL
                  AND due_at BETWEEN ? AND ?
                  AND user_id IS ?
                ORDER BY {col} {order}, id DESC
            """
            params = (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds"), self._user_id)
        with self._get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_task(r) for r in rows]

    def ensure_demo_user_and_tasks(self) -> int:
        user = self.get_user_by_username("demo")
        if user is None:
            user = self.create_user("demo", "demo123")
        prev = self._user_id
        try:
            self.set_user(user.id)
            if self.count_tasks(scoped=True) == 0:
                now = datetime.now()
                base = datetime(now.year, now.month, 1, 10, 0, 0)
                items = [
                    ("开发智能体", "里程碑推进", "工作", 1, base + timedelta(days=2, hours=6)),
                    ("学习Python高级特性", "生成器/协程/类型提示", "学习", 2, base + timedelta(days=6)),
                    ("购买生活用品", "囤积日用品", "生活", 3, base + timedelta(days=10, hours=1)),
                    ("整理电脑文件", "清理下载与文档", "健康", 4, base + timedelta(days=12, hours=2)),
                    ("打羽毛球", "晚间活动", "健康", 2, base + timedelta(days=18, hours=3)),
                    ("阅读10页书", "持续积累", "学习", 4, base + timedelta(days=22, hours=5)),
                ]
                for title, desc, cat, quad, due in items:
                    self.add_task(title=title, description=desc, category=cat, quadrant=quad, due_at=due)
        finally:
            self.set_user(prev)
        return user.id

    def get_all_categories(self) -> List[str]:
        return list(DEFAULT_CATEGORIES)

    def get_all_quadrants(self) -> List[int]:
        return [1, 2, 3, 4]

    def get_completion_history(self, task_id: int) -> List[CompletionEvent]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT task_id, action, timestamp FROM completion_history WHERE task_id = ? ORDER BY timestamp DESC",
                (task_id,),
            ).fetchall()
            events: List[CompletionEvent] = []
            for r in rows:
                events.append(
                    CompletionEvent(
                        task_id=int(r["task_id"]),
                        action=str(r["action"]),
                        timestamp=datetime.fromisoformat(r["timestamp"]),
                    )
                )
            return events

    def export_csv(self, order_by: str = "created_at", ascending: bool = False) -> bytes:
        import csv
        import io
        tasks = self.get_all_tasks(order_by=order_by, ascending=ascending)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            ["id", "title", "description", "category", "quadrant", "created_at", "updated_at", "due_at", "completed", "priority", "is_recurring", "recurrence_rule", "recurrence_until"]
        )
        for t in tasks:
            writer.writerow(
                [
                    t.id,
                    t.title,
                    t.description,
                    t.category,
                    t.quadrant,
                    t.created_at.isoformat(timespec="seconds"),
                    t.updated_at.isoformat(timespec="seconds"),
                    (t.due_at.isoformat(timespec="seconds") if t.due_at else ""),
                    1 if t.completed else 0,
                    t.priority,
                    1 if t.is_recurring else 0,
                    t.recurrence_rule,
                    (t.recurrence_until.isoformat(timespec="seconds") if t.recurrence_until else ""),
                ]
            )
        data = buf.getvalue().encode("utf-8-sig")
        self._log.info("export_csv count=%s", len(tasks))
        return data

    def count_tasks(self, scoped: bool = False) -> int:
        if self._user_id is None or not scoped:
            with self._get_conn() as conn:
                row = conn.execute("SELECT COUNT(1) AS c FROM tasks").fetchone()
                c = int(row["c"]) if row else 0
                self._log.debug("count_tasks scoped=False count=%s", c)
                return c
        else:
            with self._get_conn() as conn:
                row = conn.execute("SELECT COUNT(1) AS c FROM tasks WHERE user_id IS ?", (self._user_id,)).fetchone()
                c = int(row["c"]) if row else 0
                self._log.debug("count_tasks scoped=True user_id=%s count=%s", self._user_id, c)
                return c

    def get_tasks_by_completed(self, completed: bool, order_by: str = "created_at", ascending: bool = False) -> List[Task]:
        order = "ASC" if ascending else "DESC"
        col = "created_at" if order_by not in ("created_at", "updated_at") else order_by
        flag = 1 if completed else 0
        if self._user_id is None:
            sql = f"SELECT * FROM tasks WHERE completed = ? ORDER BY {col} {order}, id DESC"
            params: Tuple = (flag,)
        else:
            sql = f"SELECT * FROM tasks WHERE completed = ? AND user_id IS ? ORDER BY {col} {order}, id DESC"
            params = (flag, self._user_id)
        with self._get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            tasks = [self._row_to_task(r) for r in rows]
            self._log.debug("get_tasks_by_completed completed=%s count=%s", flag, len(tasks))
            return tasks

    def delete_completed(self) -> int:
        with self._get_conn() as conn:
            if self._user_id is None:
                cur = conn.execute("DELETE FROM tasks WHERE completed = 1")
            else:
                cur = conn.execute("DELETE FROM tasks WHERE completed = 1 AND user_id IS ?", (self._user_id,))
            conn.commit()
            cnt = cur.rowcount if hasattr(cur, "rowcount") else 0
            self._log.info("purge_completed deleted=%s", cnt)
            return cnt

    def _exists_task_by_title_and_due(self, title: str, due_dt: datetime) -> bool:
        title = (title or "").strip()
        if title == "":
            return False
        due_iso = due_dt.isoformat(timespec="seconds")
        with self._get_conn() as conn:
            if self._user_id is None:
                row = conn.execute("SELECT id FROM tasks WHERE title = ? AND due_at = ?", (title, due_iso)).fetchone()
            else:
                row = conn.execute("SELECT id FROM tasks WHERE title = ? AND due_at = ? AND user_id IS ?", (title, due_iso, self._user_id)).fetchone()
            return bool(row)

    def generate_recurring_instances(self, now: Optional[datetime] = None, horizon_days: int = 365) -> int:
        if now is None:
            now = datetime.now()
        created = 0
        end_horizon = now + timedelta(days=horizon_days)
        tasks = self.get_all_tasks(order_by="created_at", ascending=False)
        for t in tasks:
            if not t.is_recurring or t.recurrence_rule == "none":
                continue
            until = t.recurrence_until or end_horizon
            if until > end_horizon:
                until = end_horizon
            base = t.due_at or now
            if t.recurrence_rule == "daily":
                step = timedelta(days=1)
            elif t.recurrence_rule == "weekly":
                step = timedelta(days=7)
            elif t.recurrence_rule == "monthly":
                step = None
            else:
                step = None
            next_dt = base
            anchor_day = base.day
            while next_dt <= until:
                if next_dt >= now:
                    if not self._exists_task_by_title_and_due(t.title, next_dt):
                        self.add_task(
                            title=t.title,
                            description=t.description,
                            category=t.category,
                            quadrant=t.quadrant,
                            due_at=next_dt,
                            priority=t.priority,
                            is_recurring=False,
                        )
                        created += 1
                if t.recurrence_rule == "monthly":
                    y = next_dt.year
                    m = next_dt.month + 1
                    if m > 12:
                        y += 1
                        m = 1
                    d = anchor_day
                    h = next_dt.hour
                    mi = next_dt.minute
                    try:
                        next_dt = datetime(y, m, d, h, mi, 0)
                    except Exception:
                        # fallback to last day of month
                        if m == 2:
                            d2 = 28
                        elif m in (4, 6, 9, 11):
                            d2 = 30
                        else:
                            d2 = 31
                        next_dt = datetime(y, m, d2, h, mi, 0)
                else:
                    next_dt = next_dt + step
        return created
