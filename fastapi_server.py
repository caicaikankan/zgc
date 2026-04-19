from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict
from task_manager import TaskManager, Task
import logging
from loguru_config import init_loguru
import time

init_loguru(app_name="fastapi_server")
app = FastAPI()
_log = logging.getLogger("zgc.api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/web", StaticFiles(directory="web", html=True), name="web")

tm = TaskManager()

class TaskIn(BaseModel):
    title: str
    description: Optional[str] = ""
    category: str = "工作"
    quadrant: int = 1
    due_at: Optional[datetime] = None
    completed: bool = False
    priority: str = "中"
    is_recurring: bool = False
    recurrence_rule: str = "none"
    recurrence_until: Optional[datetime] = None

def to_dict(t: Task) -> Dict:
    return {
        "id": t.id,
        "title": t.title,
        "description": t.description,
        "category": t.category,
        "quadrant": t.quadrant,
        "created_at": t.created_at.isoformat(timespec="seconds"),
        "updated_at": t.updated_at.isoformat(timespec="seconds"),
        "due_at": t.due_at.isoformat(timespec="seconds") if t.due_at else None,
        "completed": t.completed,
        "priority": t.priority,
        "is_recurring": t.is_recurring,
        "recurrence_rule": t.recurrence_rule,
        "recurrence_until": t.recurrence_until.isoformat(timespec="seconds") if t.recurrence_until else None,
    }


def _task_kwargs(body: TaskIn) -> Dict:
    return {
        "title": body.title,
        "description": body.description or "",
        "category": body.category,
        "quadrant": body.quadrant,
        "due_at": body.due_at,
        "completed": body.completed,
        "priority": body.priority,
        "is_recurring": body.is_recurring,
        "recurrence_rule": body.recurrence_rule,
        "recurrence_until": body.recurrence_until,
    }


def _run_task_op(fn):
    try:
        return fn()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.middleware("http")
async def _log_http(req: Request, call_next):
    ts = time.time()
    res = await call_next(req)
    cost = int((time.time() - ts) * 1000)
    _log.info("http %s %s %s %sms", req.method, req.url.path, res.status_code, cost)
    return res

@app.get("/")
def root():
    return RedirectResponse(url="/web/index.html")

@app.get("/api/categories")
def categories():
    return tm.get_all_categories()

@app.get("/api/tasks")
def list_tasks() -> List[Dict]:
    return [to_dict(t) for t in tm.get_all_tasks(order_by="created_at", ascending=False)]


@app.get("/api/tasks/{task_id}")
def get_task(task_id: int) -> Dict:
    task = tm.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return to_dict(task)


@app.post("/api/tasks")
def create_task(body: TaskIn) -> Dict:
    t = _run_task_op(lambda: tm.add_task(
        title=body.title,
        description=body.description or "",
        category=body.category,
        quadrant=body.quadrant,
        due_at=body.due_at,
        priority=body.priority,
        is_recurring=body.is_recurring,
        recurrence_rule=body.recurrence_rule,
        recurrence_until=body.recurrence_until,
    ))
    if body.completed:
        t = _run_task_op(lambda: tm.update_task(t.id, completed=True))
    _log.info("task_create id=%s title=%s", t.id, t.title)
    return to_dict(t)

@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, body: TaskIn) -> Dict:
    updated = _run_task_op(lambda: tm.update_task(task_id, **_task_kwargs(body)))
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    _log.info("task_update id=%s", task_id)
    return to_dict(updated)

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int) -> Dict:
    ok = tm.delete_task(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    _log.info("task_delete id=%s", task_id)
    return {"ok": True}

@app.get("/api/stats")
def stats():
    tasks = tm.get_all_tasks()
    total = len(tasks)
    completed = 0
    pending = 0
    overdue = 0
    due_soon = 0
    recurring = 0
    cats: Dict[str, int] = {}
    priorities = {"高": 0, "中": 0, "低": 0}
    quads = {1: 0, 2: 0, 3: 0, 4: 0}
    now = datetime.now()
    soon_limit = now + timedelta(days=3)
    for t in tasks:
        cats[t.category] = cats.get(t.category, 0) + 1
        quads[t.quadrant] = quads.get(t.quadrant, 0) + 1
        priorities[t.priority] = priorities.get(t.priority, 0) + 1
        if t.completed:
            completed += 1
        else:
            pending += 1
            if t.due_at and t.due_at < now:
                overdue += 1
            elif t.due_at and t.due_at <= soon_limit:
                due_soon += 1
        if t.is_recurring:
            recurring += 1
    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "overdue": overdue,
        "due_soon": due_soon,
        "recurring": recurring,
        "categories": cats,
        "quadrants": quads,
        "priorities": priorities,
    }
