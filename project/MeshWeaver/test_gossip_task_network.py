import unittest
from unittest.mock import Mock, patch

import gossip
from json_task_protocol import (
    encode_task_request,
    encode_task_result,
    decode_task_result,
)


class TestGossipTaskNetworkIntegration(unittest.TestCase):

    def setUp(self):
        self.cpu_patcher = patch("gossip.CPUMonitor")
        self.cpu_patcher.start()
        self.addCleanup(self.cpu_patcher.stop)

        self.node = gossip.GossipNode(
            "127.0.0.1",
            10000,
            []
        )

        self.transport = Mock()
        self.node.transport = self.transport
        self.node.heartbeat_manager.set_transport(self.transport)
        self.node.task_network.set_transport(self.transport)

        self.worker_peer = {
            "peer_id": "127.0.0.1:10001",
            "host": "127.0.0.1",
            "port": 10001,
            "cpu_percent": 10.0,
            "used_ram_percent": 30.0,
        }

        self.node.add_peer(self.worker_peer)

    def test_task_request_uses_existing_gossip_endpoint(self):
        request = encode_task_request(
            "task-101",
            "127.0.0.1:10001",
            "add",
            [10, 20]
        )

        self.node.datagram_received(
            request,
            ("127.0.0.1", 10001)
        )

        self.transport.sendto.assert_called_once()

        result_data, address = self.transport.sendto.call_args[0]
        result = decode_task_result(result_data)

        self.assertEqual(result["task_id"], "task-101")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["result"], 30)
        self.assertEqual(address, ("127.0.0.1", 10001))

    def test_unknown_peer_task_request_is_rejected(self):
        request = encode_task_request(
            "task-102",
            "127.0.0.1:10002",
            "add",
            [10, 20]
        )

        self.node.datagram_received(
            request,
            ("127.0.0.1", 10002)
        )

        self.transport.sendto.assert_not_called()

    def test_task_result_is_saved_on_existing_node(self):
        self.node.task_network.send_task(
            self.worker_peer,
            "task-103",
            "add",
            [20, 30],
        )

        result = encode_task_result(
            "task-103",
            "127.0.0.1:10001",
            "success",
            50
        )

        self.node.datagram_received(
            result,
            ("127.0.0.1", 10001)
        )

        self.assertIn("task-103", self.node.task_results)
        self.assertEqual(
            self.node.task_results["task-103"]["result"],
            50
        )
    def test_result_from_unknown_peer_is_rejected(self):
        result = encode_task_result(
            "task-104",
            "127.0.0.1:10002",
            "success",
            50
        )

        self.node.datagram_received(
            result,
            ("127.0.0.1", 10002)
        )

        self.assertNotIn("task-104", self.node.task_results)


if __name__ == "__main__":
    unittest.main()

