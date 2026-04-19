import pytest
from task_manager import TaskManager

@pytest.fixture
def tm():
    return TaskManager(db_path=":memory:", seed_tasks=False)
