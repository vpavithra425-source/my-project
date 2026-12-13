import time
import unittest
from unittest.mock import Mock, patch

import gossip
from task_tracker import TaskTracker


class TestGossipTaskDispatch(unittest.TestCase):

    def setUp(self):
        self.cpu_patcher = patch("gossip.CPUMonitor")
        self.cpu_patcher.start()
        self.addCleanup(self.cpu_patcher.stop)

        self.node = gossip.GossipNode("127.0.0.1", 10000, [])
        self.node.transport = Mock()

        self.old_peer = {
            "peer_id": "127.0.0.1:10001",
            "host": "127.0.0.1",
            "port": 10001,
            "cpu_percent": 20.0,
            "total_ram_mb": 8192.0,
            "available_ram_mb": 4096.0,
            "used_ram_percent": 50.0,
            "timestamp": 100.0,
        }
        self.new_peer = {
            "peer_id": "127.0.0.1:10002",
            "host": "127.0.0.1",
            "port": 10002,
            "cpu_percent": 20.0,
            "total_ram_mb": 8192.0,
            "available_ram_mb": 4096.0,
            "used_ram_percent": 50.0,
            "timestamp": 100.0,
        }

        for peer in (self.old_peer, self.new_peer):
            peer_id = peer["peer_id"]
            self.node.known_peers[peer_id] = peer
            self.node.heartbeat_manager.add_peer(
                peer_id, peer["host"], peer["port"]
            )
            self.node.heartbeat_manager.health_monitor.record_success(
                peer_id, timestamp=time.monotonic()
            )

        self.send_task_patcher = patch.object(
            self.node.task_network, "send_task"
        )
        self.mock_send_task = self.send_task_patcher.start()
        self.addCleanup(self.send_task_patcher.stop)

    def test_submit_task_registers_claims_and_dispatches(self):
        assignment = self.node.submit_task(
            "dispatch-1", "add", (12, 8), idempotent=True
        )

        self.assertIsNotNone(assignment)
        self.assertEqual(assignment["task_id"], "dispatch-1")
        self.assertEqual(
            self.node.task_tracker.get_task("dispatch-1")["status"],
            TaskTracker.RUNNING
        )
        self.mock_send_task.assert_called_once_with(
            self.old_peer, "dispatch-1", "add", (12, 8)
        )
        self.assertEqual(
            self.node.task_payloads["dispatch-1"],
            {"operation": "add", "arguments": (12, 8)}
        )

    def test_submit_task_requires_udp_transport(self):
        self.node.transport = None

        with self.assertRaises(RuntimeError):
            self.node.submit_task("dispatch-2", "add", (1, 2))

    def test_success_result_marks_task_completed(self):
        self.node.task_tracker.register_task(
            "result-success", self.old_peer["peer_id"]
        )
        self.node.task_tracker.claim_task(
            "result-success", self.old_peer["peer_id"]
        )

        result = {
            "task_id": "result-success",
            "sender_id": self.old_peer["peer_id"],
            "status": "success",
            "result": 20,
        }
        self.node._handle_task_result(result)

        self.assertEqual(
            self.node.task_tracker.get_task("result-success")["status"],
            TaskTracker.COMPLETED
        )
        self.assertEqual(
            self.node.task_results["result-success"], result
        )

    def test_error_result_marks_task_failed(self):
        self.node.task_tracker.register_task(
            "result-error", self.old_peer["peer_id"]
        )
        self.node.task_tracker.claim_task(
            "result-error", self.old_peer["peer_id"]
        )

        result = {
            "task_id": "result-error",
            "sender_id": self.old_peer["peer_id"],
            "status": "error",
            "result": "division by zero",
        }
        self.node._handle_task_result(result)

        task = self.node.task_tracker.get_task("result-error")
        self.assertEqual(task["status"], TaskTracker.FAILED)
        self.assertEqual(task["failure_reason"], "division by zero")

    def test_offline_reassignment_dispatches_saved_task_to_replacement(self):
        task_id = "retry-dispatch"
        old_peer_id = self.old_peer["peer_id"]
        new_peer_id = self.new_peer["peer_id"]

        self.node.task_tracker.register_task(
            task_id, old_peer_id, idempotent=True, max_retries=1
        )
        self.node.task_tracker.claim_task(task_id, old_peer_id)
        self.node.task_tracker.mark_failed(task_id, "old peer offline")
        self.assertTrue(self.node.task_tracker.request_retry(task_id))
        self.assertTrue(self.node.task_tracker.assign_task(task_id, new_peer_id))

        self.node.task_payloads[task_id] = {
            "operation": "multiply",
            "arguments": [6, 7],
        }

        with patch.object(
            self.node.task_router,
            "handle_peer_offline",
            return_value=[{
                "task_id": task_id,
                "status": "REASSIGNED",
                "retry_eligible": True,
                "new_peer": new_peer_id,
            }]
        ), patch.object(
            self.node.task_router,
            "last_offline_events",
            [{"task_id": task_id, "peer_id": old_peer_id,
              "status": "FAILED", "retry_eligible": True}],
            create=True
        ):
            self.node.handle_peer_offline(old_peer_id)

        self.mock_send_task.assert_called_once_with(
            self.new_peer, task_id, "multiply", [6, 7]
        )
        self.assertEqual(
            self.node.task_tracker.get_task(task_id)["status"],
            TaskTracker.RUNNING
        )
        self.assertEqual(
            self.node.task_tracker.get_task(task_id)["peer_id"],
            new_peer_id
        )


if __name__ == "__main__":
    unittest.main()
