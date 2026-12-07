
import unittest

from task_tracker import TaskTracker
from task_router import TaskRouter


class TestTaskRouter(unittest.TestCase):

    def setUp(self):
        self.tracker = TaskTracker()

        self.peers = {
            "peer-1": {"cpu_percent": 65.0},
            "peer-2": {"cpu_percent": 20.0},
            "peer-3": {"cpu_percent": 40.0},
        }

        self.states = {
            "peer-1": "ALIVE",
            "peer-2": "ALIVE",
            "peer-3": "ALIVE",
        }

        self.router = TaskRouter(
            task_tracker=self.tracker,
            peer_provider=lambda: self.peers,
            health_provider=lambda: self.states
        )

    def test_selects_lowest_cpu_peer(self):
        selected = self.router.select_peer()

        self.assertEqual(selected, "peer-2")

    def test_ignores_suspect_and_offline_peers(self):
        self.states["peer-2"] = "SUSPECT"
        self.states["peer-1"] = "OFFLINE"

        selected = self.router.select_peer()

        self.assertEqual(selected, "peer-3")

    def test_excludes_peer_during_reassignment(self):
        selected = self.router.select_peer(
            exclude_peer_ids={"peer-2"}
        )

        self.assertEqual(selected, "peer-3")

    def test_returns_none_when_no_healthy_peer_exists(self):
        self.states = {
            "peer-1": "OFFLINE",
            "peer-2": "SUSPECT",
            "peer-3": "OFFLINE",
        }

        self.assertIsNone(self.router.select_peer())

    def test_routes_task_to_lowest_cpu_peer(self):
        result = self.router.route_task(
            "task-1",
            idempotent=True,
            max_retries=1
        )

        self.assertEqual(result["peer_id"], "peer-2")

        task = self.tracker.get_task("task-1")

        self.assertEqual(task["peer_id"], "peer-2")
        self.assertEqual(task["status"], TaskTracker.PENDING)

    def test_idempotent_task_is_reassigned_after_peer_failure(self):
        self.tracker.register_task(
            "task-1",
            "peer-2",
            idempotent=True,
            max_retries=1
        )
        self.assertTrue(
            self.tracker.claim_task("task-1", "peer-2")
        )

        results = self.router.handle_peer_offline("peer-2")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "REASSIGNED")
        self.assertEqual(results[0]["new_peer"], "peer-3")

        task = self.tracker.get_task("task-1")

        self.assertEqual(task["peer_id"], "peer-3")
        self.assertEqual(task["status"], TaskTracker.PENDING)
        self.assertEqual(task["retry_count"], 1)

    def test_non_idempotent_task_is_not_reassigned(self):
        self.tracker.register_task(
            "task-2",
            "peer-2",
            idempotent=False
        )
        self.assertTrue(
            self.tracker.claim_task("task-2", "peer-2")
        )

        results = self.router.handle_peer_offline("peer-2")

        self.assertEqual(results[0]["status"], "FAILED")
        self.assertIsNone(results[0]["new_peer"])

        task = self.tracker.get_task("task-2")

        self.assertEqual(task["status"], TaskTracker.FAILED)
        self.assertEqual(task["peer_id"], "peer-2")

    def test_task_waits_when_no_replacement_peer_is_available(self):
        self.tracker.register_task(
            "task-3",
            "peer-2",
            idempotent=True
        )
        self.assertTrue(
            self.tracker.claim_task("task-3", "peer-2")
        )

        self.states["peer-1"] = "OFFLINE"
        self.states["peer-3"] = "SUSPECT"

        results = self.router.handle_peer_offline("peer-2")

        self.assertEqual(results[0]["status"], "FAILED")
        self.assertIsNone(results[0]["new_peer"])

        task = self.tracker.get_task("task-3")

        self.assertEqual(task["status"], TaskTracker.PENDING)
        self.assertIsNone(task["peer_id"])


if __name__ == "__main__":
    unittest.main()
