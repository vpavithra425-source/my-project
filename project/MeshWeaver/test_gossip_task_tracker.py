
import unittest
from unittest.mock import patch

import gossip


class TestGossipTaskTrackerIntegration(unittest.TestCase):

    def setUp(self):
        self.cpu_patcher = patch("gossip.CPUMonitor")
        self.cpu_patcher.start()
        self.addCleanup(self.cpu_patcher.stop)

        self.node = gossip.GossipNode(
            "127.0.0.1",
            10000,
            []
        )

        self.peer_id = "127.0.0.1:10001"

        self.node.heartbeat_manager.add_peer(
            self.peer_id,
            "127.0.0.1",
            10001
        )

        self.node.heartbeat_manager.health_monitor.record_success(
            self.peer_id,
            timestamp=100
        )

    def test_offline_peer_retries_idempotent_task_without_replacement(self):
        self.node.task_tracker.register_task(
            "task-1",
            self.peer_id,
            idempotent=True
        )

        self.node.task_tracker.claim_task("task-1", self.peer_id)

        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.node.heartbeat_manager.check_peer_states()

        task = self.node.task_tracker.get_task("task-1")

        self.assertEqual(task["status"], "PENDING")
        self.assertIsNone(task["peer_id"])
        self.assertEqual(task["retry_count"], 1)

        self.assertEqual(
            self.node.offline_task_events[0]["status"],
            "FAILED"
        )
        self.assertTrue(
            self.node.offline_task_events[0]["retry_eligible"]
        )

    def test_offline_callback_marks_idempotent_task_retry_eligible(self):
        self.node.task_tracker.register_task(
            "task-2",
            self.peer_id,
            idempotent=True,
            max_retries=2
        )

        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.node.heartbeat_manager.check_peer_states()

        self.assertEqual(
            self.node.offline_task_events,
            [{
                "task_id": "task-2",
                "peer_id": self.peer_id,
                "status": "FAILED",
                "retry_eligible": True,
            }]
        )

    def test_non_idempotent_task_is_not_retry_eligible(self):
        self.node.task_tracker.register_task(
            "task-3",
            self.peer_id,
            idempotent=False
        )

        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.node.heartbeat_manager.check_peer_states()

        task = self.node.task_tracker.get_task("task-3")

        self.assertEqual(task["status"], "FAILED")
        self.assertFalse(
            self.node.offline_task_events[0]["retry_eligible"]
        )

    def test_repeated_offline_notification_does_not_duplicate_events(self):
        self.node.task_tracker.register_task(
            "task-4",
            self.peer_id,
            idempotent=True
        )

        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.node.heartbeat_manager.check_peer_states()
            self.node.heartbeat_manager.check_peer_states()

        self.assertEqual(len(self.node.offline_task_events), 1)

    def test_offline_peer_without_tasks_returns_empty_event_list(self):
        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.node.heartbeat_manager.check_peer_states()

        self.assertEqual(self.node.offline_task_events, [])


if __name__ == "__main__":
    unittest.main()
