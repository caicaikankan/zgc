import unittest
from task_manager import TaskManager


class TestTaskManager(unittest.TestCase):
    def test_add_and_delete(self):
        tm = TaskManager(db_path=":memory:", seed_tasks=False)
        t = tm.add_task(title="U")
        self.assertIsNotNone(tm.get_task(t.id))
        self.assertTrue(tm.delete_task(t.id))
        self.assertIsNone(tm.get_task(t.id))

    def test_filters(self):
        tm = TaskManager(db_path=":memory:", seed_tasks=False)
        tm.add_task(title="A", category="学习", quadrant=1)
        tm.add_task(title="B", category="工作", quadrant=2)
        self.assertEqual([x.category for x in tm.get_tasks_by_category("学习")], ["学习"])
        self.assertEqual([x.quadrant for x in tm.get_tasks_by_quadrant(2)], [2])


if __name__ == "__main__":
    unittest.main()
