from task_manager import TaskManager


def create_task_manager() -> TaskManager:
    return TaskManager()


def add_task(manager: TaskManager, title: str, description: str = "", category: str = "工作", quadrant: int = 1):
    return manager.add_task(title=title, description=description, category=category, quadrant=quadrant)


def list_categories(manager: TaskManager):
    return manager.get_all_categories()


def list_quadrants(manager: TaskManager):
    return manager.get_all_quadrants()
