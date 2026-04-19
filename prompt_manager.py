from dataclasses import dataclass
from typing import Optional
from task_manager import TaskManager, Task


@dataclass
class PromptConfig:
    purpose: str
    include_user: bool
    include_tasks: bool
    include_stats: bool
    include_skills: bool
    max_tasks: int
    extra: Optional[str] = None


class PromptManager:
    def __init__(self, task_manager: TaskManager, current_username: Optional[str]):
        self.tm = task_manager
        self.username = current_username

    def _user_context(self) -> str:
        if not self.username:
            return "User: Anonymous"
        u = self.tm.get_user_by_username(self.username)
        email = u.email if u and u.email else ""
        return f"User: {self.username}" + (f" | Email: {email}" if email else "")

    def _tasks_context(self, max_tasks: int) -> str:
        tasks = self.tm.get_all_tasks(order_by="created_at", ascending=False)
        lines = []
        for t in tasks[:max_tasks]:
            status = "Done" if t.completed else "Todo"
            lines.append(f"- [{status}] {t.title} | {t.category} | Q{t.quadrant}")
        return "Tasks:\n" + ("\n".join(lines) if lines else "(none)")

    def _stats_context(self) -> str:
        tasks = self.tm.get_all_tasks()
        total = len(tasks)
        cats = {}
        quads = {1: 0, 2: 0, 3: 0, 4: 0}
        for t in tasks:
            cats[t.category] = cats.get(t.category, 0) + 1
            quads[t.quadrant] = quads.get(t.quadrant, 0) + 1
        cats_str = ", ".join([f"{c}:{cats[c]}" for c in sorted(cats.keys())]) if cats else "(none)"
        quads_str = ", ".join([f"Q{k}:{quads[k]}" for k in [1, 2, 3, 4]])
        return f"Stats: total={total}; categories=({cats_str}); quadrants=({quads_str})"

    def _skills_context(self) -> str:
        return "Skills: code-reviewer; mcp-quickcheck; gitee-branch-auditor"

    def build(self, cfg: PromptConfig) -> str:
        parts = []
        parts.append(f"Goal: {cfg.purpose.strip()}")
        if cfg.include_user:
            parts.append(self._user_context())
        if cfg.include_tasks:
            parts.append(self._tasks_context(cfg.max_tasks))
        if cfg.include_stats:
            parts.append(self._stats_context())
        if cfg.include_skills:
            parts.append(self._skills_context())
        if cfg.extra and cfg.extra.strip():
            parts.append(f"Notes: {cfg.extra.strip()}")
        parts.append("Constraints: Be precise, safe, and action-oriented.")
        return "\n\n".join(parts)
