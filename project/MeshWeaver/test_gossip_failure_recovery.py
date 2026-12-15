
import time
import unittest
from unittest.mock import Mock, patch

import gossip
from task_tracker import TaskTracker


class TestGossipFailureRecovery(unittest.TestCase):

    def setUp(self):
        self.cpu_patcher = patch("gossip.CPUMonitor")
        self.cpu_patcher.start()
        self.addCleanup(self.cpu_patcher.stop)

        self.node = gossip.GossipNode("127.0.0.1", 10000, [])
        self.node.transport = Mock()
        self.node.task_network.send_task = Mock()

        self.old_peer = {
            "peer_id": "127.0.0.1:10001",
            "host": "127.0.0.1",
            "port": 10001,
            "cpu_percent": 20.0,
            "total_ram_mb": 8192.0,
            "available_ram_mb": 4096.0,
            "used_ram_percent": 50.0,
            "timestamp": time.time(),
        }

        self.new_peer = {
            "peer_id": "127.0.0.1:10002",
            "host": "127.0.0.1",
            "port": 10002,
            "cpu_percent": 10.0,
            "total_ram_mb": 8192.0,
            "available_ram_mb": 4096.0,
            "used_ram_percent": 50.0,
            "timestamp": time.time(),
        }

        for peer in (self.old_peer, self.new_peer):
            peer_id = peer["peer_id"]

            self.node.known_peers[peer_id] = peer

            self.node.heartbeat_manager.add_peer(
                peer_id, peer["host"], peer["port"]
            )

        # Old peer has exceeded the OFFLINE timeout.
        self.node.heartbeat_manager.health_monitor.record_success(
            self.old_peer["peer_id"],
            timestamp=time.monotonic() - 21
        )

        # Replacement peer is healthy.
        self.node.heartbeat_manager.health_monitor.record_success(
            self.new_peer["peer_id"],
            timestamp=time.monotonic()
        )

        # Prepare a running, idempotent task on the old peer.
        self.task_id = "automatic-failure-recovery"

        self.node.task_tracker.register_task(
            self.task_id,
            self.old_peer["peer_id"],
            idempotent=True,
            max_retries=1
        )

        self.node.task_tracker.claim_task(
            self.task_id,
            self.old_peer["peer_id"]
        )

        self.node.task_payloads[self.task_id] = {
            "operation": "multiply",
            "arguments": [6, 7],
        }

    def test_offline_detection_automatically_reassigns_and_dispatches(self):
        old_peer_id = self.old_peer["peer_id"]
        new_peer_id = self.new_peer["peer_id"]

        # Trigger the real heartbeat state check and callback.
        self.node.heartbeat_manager.check_peer_states()

        task = self.node.task_tracker.get_task(self.task_id)

        self.assertEqual(
            self.node.heartbeat_manager.health_monitor.get_state(
                old_peer_id
            ),
            "OFFLINE"
        )

        self.assertEqual(
            self.node.heartbeat_manager.health_monitor.get_state(
                new_peer_id
            ),
            "ALIVE"
        )

        self.assertEqual(task["status"], TaskTracker.RUNNING)
        self.assertEqual(task["peer_id"], new_peer_id)
        self.assertEqual(task["retry_count"], 1)

        self.node.task_network.send_task.assert_called_once_with(
            self.new_peer,
            self.task_id,
            "multiply",
            [6, 7]
        )

        self.assertEqual(
            self.node.offline_task_events[0]["task_id"],
            self.task_id
        )


if __name__ == "__main__":
    unittest.main()
