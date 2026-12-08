import unittest

from task_tracker import TaskTracker


class TestTaskTrackerExecution(unittest.TestCase):

    def setUp(self):
        self.tracker = TaskTracker()
        self.tracker.register_task("task-1", "peer-1")
        self.tracker.claim_task("task-1", "peer-1")

    def test_running_task_can_be_marked_failed(self):
        self.assertTrue(
            self.tracker.mark_failed("task-1", "Execution error")
        )

        task = self.tracker.get_task("task-1")
        self.assertEqual(task["status"], TaskTracker.FAILED)

    def test_failure_reason_is_saved(self):
        self.tracker.mark_failed("task-1", "Division by zero")

        task = self.tracker.get_task("task-1")
        self.assertEqual(
            task["failure_reason"],
            "Division by zero"
        )

    def test_completed_task_cannot_be_marked_failed(self):
        self.tracker.mark_completed("task-1")

        self.assertFalse(
            self.tracker.mark_failed("task-1", "Late failure")
        )

        self.assertEqual(
            self.tracker.get_task("task-1")["status"],
            TaskTracker.COMPLETED
        )

    def test_invalid_failure_reason_is_rejected(self):
        with self.assertRaises(ValueError):
            self.tracker.mark_failed("task-1", "")


if __name__ == "__main__":
    unittest.main()
