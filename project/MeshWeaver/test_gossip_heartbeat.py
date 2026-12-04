
import unittest
from unittest.mock import Mock, patch

import gossip
import heartbeat


class TestGossipHeartbeatIntegration(unittest.TestCase):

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

    def test_heartbeat_request_uses_existing_gossip_endpoint(self):
        request = heartbeat.create_heartbeat(
            "127.0.0.1:10001"
        )

        data = heartbeat.encode_heartbeat_message(request)

        self.node.datagram_received(
            data,
            ("127.0.0.1", 10001)
        )

        self.transport.sendto.assert_called_once()

        ack_data, address = self.transport.sendto.call_args[0]
        ack = heartbeat.decode_heartbeat_message(ack_data)

        self.assertEqual(ack["type"], "HEARTBEAT_ACK")
        self.assertEqual(ack["request_id"], request["request_id"])
        self.assertEqual(address, ("127.0.0.1", 10001))

    def test_heartbeat_ack_uses_existing_gossip_endpoint(self):
        self.node.heartbeat_manager.add_peer(
            "127.0.0.1:10001",
            "127.0.0.1",
            10001
        )

        self.node.heartbeat_manager.send_heartbeats()

        request_data, address = self.transport.sendto.call_args[0]
        request = heartbeat.decode_heartbeat_message(request_data)

        ack = heartbeat.create_heartbeat_ack(
            "127.0.0.1:10001",
            request["request_id"]
        )

        self.node.datagram_received(
            heartbeat.encode_heartbeat_message(ack),
            address
        )

        self.assertEqual(
            self.node.heartbeat_manager.health_monitor.get_state(
                "127.0.0.1:10001"
            ),
            "ALIVE"
        )

    def test_invalid_heartbeat_is_rejected(self):
        invalid_message = b'{"type":"HEARTBEAT"}'

        self.node.datagram_received(
            invalid_message,
            ("127.0.0.1", 10001)
        )

        self.transport.sendto.assert_not_called()


if __name__ == "__main__":
    unittest.main()
