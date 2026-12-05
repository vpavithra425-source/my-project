import unittest

from task_tracker import TaskTracker


class TestTaskTracker(unittest.TestCase):

    def setUp(self):
        self.tracker = TaskTracker()

    def register_running_task(self, task_id, idempotent=True, max_retries=1):
        self.tracker.register_task(
            task_id,
            "peer-1",
            idempotent=idempotent,
            max_retries=max_retries
        )
        self.assertTrue(self.tracker.claim_task(task_id, "peer-1"))

    def test_register_task(self):
        self.tracker.register_task("task-1", "peer-1")

        task = self.tracker.get_task("task-1")

        self.assertEqual(task["status"], TaskTracker.PENDING)
        self.assertEqual(task["peer_id"], "peer-1")

    def test_duplicate_task_registration_rejected(self):
        self.tracker.register_task("task-1", "peer-1")

        with self.assertRaises(ValueError):
            self.tracker.register_task("task-1", "peer-2")

    def test_duplicate_task_claim_prevented(self):
        self.register_running_task("task-1")

        self.assertFalse(
            self.tracker.claim_task("task-1", "peer-1")
        )

    def test_wrong_peer_cannot_claim_task(self):
        self.tracker.register_task("task-1", "peer-1")

        self.assertFalse(
            self.tracker.claim_task("task-1", "peer-2")
        )

    def test_task_completed(self):
        self.register_running_task("task-1")

        self.assertTrue(self.tracker.mark_completed("task-1"))
        self.assertEqual(
            self.tracker.get_task("task-1")["status"],
            TaskTracker.COMPLETED
        )

    def test_completed_task_cannot_be_completed_twice(self):
        self.register_running_task("task-1")
        self.tracker.mark_completed("task-1")

        self.assertFalse(self.tracker.mark_completed("task-1"))

    def test_offline_peer_tasks_are_identified(self):
        self.register_running_task("task-1")
        self.tracker.register_task("task-2", "peer-2")

        affected = self.tracker.handle_peer_offline("peer-1")

        self.assertEqual(len(affected), 1)
        self.assertEqual(affected[0]["task_id"], "task-1")
        self.assertEqual(affected[0]["status"], TaskTracker.FAILED)

    def test_idempotent_task_is_retry_eligible(self):
        self.register_running_task("task-1", idempotent=True)

        affected = self.tracker.handle_peer_offline("peer-1")

        self.assertTrue(affected[0]["retry_eligible"])

    def test_non_idempotent_task_is_not_retry_eligible(self):
        self.register_running_task("task-1", idempotent=False)

        affected = self.tracker.handle_peer_offline("peer-1")

        self.assertFalse(affected[0]["retry_eligible"])
        self.assertFalse(self.tracker.request_retry("task-1"))

    def test_retry_returns_task_to_pending(self):
        self.register_running_task("task-1", idempotent=True)

        self.tracker.handle_peer_offline("peer-1")

        self.assertTrue(self.tracker.request_retry("task-1"))

        task = self.tracker.get_task("task-1")
        self.assertEqual(task["status"], TaskTracker.PENDING)
        self.assertIsNone(task["peer_id"])
        self.assertEqual(task["retry_count"], 1)

    def test_retry_limit_is_enforced(self):
        self.register_running_task(
            "task-1",
            idempotent=True,
            max_retries=1
        )

        self.tracker.handle_peer_offline("peer-1")
        self.assertTrue(self.tracker.request_retry("task-1"))

        self.assertTrue(self.tracker.assign_task("task-1", "peer-2"))
        self.assertTrue(self.tracker.claim_task("task-1", "peer-2"))

        affected = self.tracker.handle_peer_offline("peer-2")

        self.assertFalse(affected[0]["retry_eligible"])
        self.assertFalse(self.tracker.request_retry("task-1"))

    def test_retried_task_can_be_assigned_to_another_peer(self):
        self.register_running_task("task-1", idempotent=True)

        self.tracker.handle_peer_offline("peer-1")
        self.tracker.request_retry("task-1")

        self.assertTrue(self.tracker.assign_task("task-1", "peer-2"))
        self.assertEqual(
            self.tracker.get_task("task-1")["peer_id"],
            "peer-2"
        )

    def test_unknown_task_rejected(self):
        with self.assertRaises(KeyError):
            self.tracker.get_task("unknown")

    def test_invalid_retry_limit_rejected(self):
        with self.assertRaises(ValueError):
            self.tracker.register_task(
                "task-1",
                "peer-1",
                max_retries=-1
            )


if __name__ == "__main__":
    unittest.main()
