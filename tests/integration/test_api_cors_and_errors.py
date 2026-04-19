from fastapi.testclient import TestClient
import fastapi_server as api
from task_manager import TaskManager


def _client():
    api.tm = TaskManager(db_path=":memory:", seed_tasks=False)
    return TestClient(api.app)


def test_static_index_served():
    c = _client()
    r = c.get("/web/index.html")
    assert r.status_code == 200
    assert "<html" in r.text.lower()


def test_update_nonexistent_returns_404():
    c = _client()
    r = c.put("/api/tasks/99999", json={"title": "X", "description": "", "category": "工作", "quadrant": 1})
    assert r.status_code == 404


def test_cors_allows_origin_header():
    c = _client()
    r = c.get("/api/tasks", headers={"Origin": "http://example.com"})
    assert r.status_code == 200
    allow_origin = r.headers.get("access-control-allow-origin")
    assert allow_origin in ("http://example.com", "*")
