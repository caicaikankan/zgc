from fastapi.testclient import TestClient
from datetime import datetime, timedelta
import fastapi_server as api
from task_manager import TaskManager


def _client_with_memory_tm():
    api.tm = TaskManager(db_path=":memory:", seed_tasks=False)
    return TestClient(api.app)


def test_categories_and_create_list_update_delete_and_stats():
    c = _client_with_memory_tm()
    r = c.get("/api/categories")
    assert r.status_code == 200
    cats = r.json()
    assert "工作" in cats and "学习" in cats
    due = datetime.now() + timedelta(days=2)
    until = due + timedelta(days=14)
    r = c.post(
        "/api/tasks",
        json={
            "title": "A",
            "description": "d",
            "category": "学习",
            "quadrant": 2,
            "due_at": due.isoformat(timespec="seconds"),
            "priority": "高",
            "is_recurring": True,
            "recurrence_rule": "weekly",
            "recurrence_until": until.isoformat(timespec="seconds"),
        },
    )
    assert r.status_code == 200
    t = r.json()
    tid = t["id"]
    assert t["title"] == "A" and t["category"] == "学习" and t["quadrant"] == 2
    assert t["priority"] == "高"
    assert t["is_recurring"] is True
    assert t["recurrence_rule"] == "weekly"
    assert t["due_at"].startswith(due.strftime("%Y-%m-%dT%H:%M:%S"))
    r = c.get("/api/tasks")
    assert r.status_code == 200
    lst = r.json()
    assert any(x["id"] == tid for x in lst)
    r = c.get(f"/api/tasks/{tid}")
    assert r.status_code == 200
    single = r.json()
    assert single["id"] == tid
    r = c.put(
        f"/api/tasks/{tid}",
        json={
            "title": "A2",
            "description": "dd",
            "category": "工作",
            "quadrant": 1,
            "due_at": due.isoformat(timespec="seconds"),
            "completed": True,
            "priority": "低",
            "is_recurring": True,
            "recurrence_rule": "monthly",
            "recurrence_until": until.isoformat(timespec="seconds"),
        },
    )
    assert r.status_code == 200
    t2 = r.json()
    assert t2["title"] == "A2" and t2["category"] == "工作" and t2["quadrant"] == 1
    assert t2["completed"] is True
    assert t2["priority"] == "低"
    assert t2["recurrence_rule"] == "monthly"
    r = c.get("/api/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["total"] >= 1
    assert isinstance(stats["categories"], dict) and isinstance(stats["quadrants"], dict)
    assert stats["completed"] == 1
    assert stats["pending"] == 0
    assert stats["recurring"] == 1
    assert stats["priorities"]["低"] == 1
    r = c.delete(f"/api/tasks/{tid}")
    assert r.status_code == 200 and r.json()["ok"] is True
    r = c.delete(f"/api/tasks/{tid}")
    assert r.status_code == 404
