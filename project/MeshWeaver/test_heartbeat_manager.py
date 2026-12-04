
import unittest
from unittest.mock import Mock, patch

import heartbeat
from heartbeat_manager import (
    HeartbeatManager,
    OFFLINE_TIMEOUT,
)


class TestHeartbeatManager(unittest.TestCase):

    def setUp(self):
        self.transport = Mock()

        self.manager = HeartbeatManager(
            sender_id="127.0.0.1:10000",
            transport=self.transport
        )

        self.manager.add_peer(
            "127.0.0.1:10001",
            "127.0.0.1",
            10001
        )

    def test_send_heartbeat(self):
        self.manager.send_heartbeats()

        self.transport.sendto.assert_called_once()

        data, address = self.transport.sendto.call_args[0]
        message = heartbeat.decode_heartbeat_message(data)

        self.assertEqual(message["type"], "HEARTBEAT")
        self.assertEqual(message["sender_id"], "127.0.0.1:10000")
        self.assertEqual(address, ("127.0.0.1", 10001))

    def test_heartbeat_request_receives_ack(self):
        request = heartbeat.create_heartbeat(
            "127.0.0.1:10001"
        )

        data = heartbeat.encode_heartbeat_message(request)

        self.manager.handle_message(
            data,
            ("127.0.0.1", 10001)
        )

        self.transport.sendto.assert_called_once()

        ack_data, address = self.transport.sendto.call_args[0]
        ack = heartbeat.decode_heartbeat_message(ack_data)

        self.assertEqual(ack["type"], "HEARTBEAT_ACK")
        self.assertEqual(ack["request_id"], request["request_id"])
        self.assertEqual(address, ("127.0.0.1", 10001))

    def test_matching_ack_marks_peer_alive(self):
        self.manager.send_heartbeats()

        data, address = self.transport.sendto.call_args[0]
        request = heartbeat.decode_heartbeat_message(data)

        ack = heartbeat.create_heartbeat_ack(
            "127.0.0.1:10001",
            request["request_id"]
        )

        self.manager.handle_message(
            heartbeat.encode_heartbeat_message(ack),
            address
        )

        self.assertEqual(
            self.manager.health_monitor.get_state(
                "127.0.0.1:10001"
            ),
            "ALIVE"
        )

        self.assertNotIn(
            request["request_id"],
            self.manager.pending_requests
        )

    def test_unmatched_ack_does_not_update_health(self):
        self.manager.health_monitor.record_success(
            "127.0.0.1:10001",
            timestamp=100
        )

        ack = heartbeat.create_heartbeat_ack(
            "127.0.0.1:10001",
            "unknown-request"
        )

        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.manager.handle_message(
                heartbeat.encode_heartbeat_message(ack),
                ("127.0.0.1", 10001)
            )

        self.assertEqual(
            self.manager.health_monitor.get_state(
                "127.0.0.1:10001",
                now=120
            ),
            "OFFLINE"
        )

    def test_unmatched_ack_does_not_register_unknown_peer(self):
        unknown_peer = "127.0.0.1:10002"

        ack = heartbeat.create_heartbeat_ack(
            unknown_peer,
            "unknown-request"
        )

        self.manager.handle_message(
            heartbeat.encode_heartbeat_message(ack),
            ("127.0.0.1", 10002)
        )

        self.assertNotIn(unknown_peer, self.manager.peers)
        self.assertNotIn(
            unknown_peer,
            self.manager.health_monitor.peers
        )

    def test_expired_pending_requests_are_removed(self):
        self.manager.send_heartbeats()

        request_id = next(iter(self.manager.pending_requests))
        _, sent_at = self.manager.pending_requests[request_id]

        with patch(
            "heartbeat_manager.time.monotonic",
            return_value=sent_at + OFFLINE_TIMEOUT
        ):
            self.manager._prune_pending_requests()

        self.assertNotIn(request_id, self.manager.pending_requests)

    def test_expired_request_ack_is_ignored(self):
        with patch("heartbeat_manager.time.monotonic", return_value=100):
            self.manager.send_heartbeats()

        request_data, address = self.transport.sendto.call_args[0]
        request = heartbeat.decode_heartbeat_message(request_data)

        ack = heartbeat.create_heartbeat_ack(
            "127.0.0.1:10001",
            request["request_id"]
        )

        with patch(
            "heartbeat_manager.time.monotonic",
            return_value=100 + OFFLINE_TIMEOUT
        ):
            self.manager.handle_message(
                heartbeat.encode_heartbeat_message(ack),
                address
            )

        self.assertEqual(
            self.manager.health_monitor.get_state(
                "127.0.0.1:10001",
                now=100 + OFFLINE_TIMEOUT
            ),
            "OFFLINE"
        )

    def test_mismatched_sender_address_rejected(self):
        request = heartbeat.create_heartbeat(
            "127.0.0.1:10001"
        )

        with self.assertRaises(ValueError):
            self.manager.handle_message(
                heartbeat.encode_heartbeat_message(request),
                ("127.0.0.1", 10002)
            )

    def test_self_heartbeat_ignored(self):
        request = heartbeat.create_heartbeat(
            "127.0.0.1:10000"
        )

        self.manager.handle_message(
            heartbeat.encode_heartbeat_message(request),
            ("127.0.0.1", 10000)
        )

        self.transport.sendto.assert_not_called()


if __name__ == "__main__":
    unittest.main()
