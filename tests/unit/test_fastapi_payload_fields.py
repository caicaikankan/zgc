from datetime import datetime, timedelta

from fastapi.testclient import TestClient

import fastapi_server as api
from task_manager import TaskManager


def _client_with_memory_tm():
    api.tm = TaskManager(db_path=":memory:", seed_tasks=False)
    return TestClient(api.app)


def test_fastapi_rejects_invalid_priority():
    client = _client_with_memory_tm()
    res = client.post(
        "/api/tasks",
        json={
            "title": "非法优先级",
            "description": "",
            "category": "工作",
            "quadrant": 1,
            "priority": "超高",
        },
    )
    assert res.status_code == 400
    assert "priority" in res.json()["detail"]


def test_fastapi_stats_include_overdue_due_soon_and_recurring():
    client = _client_with_memory_tm()
    overdue_due = datetime.now() - timedelta(hours=2)
    soon_due = datetime.now() + timedelta(days=1)

    res1 = client.post(
        "/api/tasks",
        json={
            "title": "已逾期任务",
            "category": "工作",
            "quadrant": 1,
            "due_at": overdue_due.isoformat(timespec="seconds"),
            "priority": "高",
        },
    )
    assert res1.status_code == 200

    res2 = client.post(
        "/api/tasks",
        json={
            "title": "每周复盘",
            "category": "学习",
            "quadrant": 2,
            "due_at": soon_due.isoformat(timespec="seconds"),
            "priority": "中",
            "is_recurring": True,
            "recurrence_rule": "weekly",
            "recurrence_until": (soon_due + timedelta(days=21)).isoformat(timespec="seconds"),
        },
    )
    assert res2.status_code == 200

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    payload = stats.json()
    assert payload["total"] == 2
    assert payload["overdue"] == 1
    assert payload["due_soon"] == 1
    assert payload["recurring"] == 1
    assert payload["priorities"]["高"] == 1
    assert payload["priorities"]["中"] == 1
