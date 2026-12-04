
import unittest

import heartbeat


class TestHeartbeatProtocol(unittest.TestCase):

    def test_create_heartbeat(self):
        message = heartbeat.create_heartbeat("127.0.0.1:10000")

        self.assertEqual(message["type"], "HEARTBEAT")
        self.assertEqual(message["sender_id"], "127.0.0.1:10000")
        self.assertTrue(message["request_id"])
        self.assertIsInstance(message["timestamp"], (int, float))

    def test_unique_request_ids(self):
        first = heartbeat.create_heartbeat("node-1")
        second = heartbeat.create_heartbeat("node-1")

        self.assertNotEqual(first["request_id"], second["request_id"])

    def test_create_heartbeat_ack(self):
        message = heartbeat.create_heartbeat_ack("node-2", "request-123")

        self.assertEqual(message["type"], "HEARTBEAT_ACK")
        self.assertEqual(message["sender_id"], "node-2")
        self.assertEqual(message["request_id"], "request-123")
        self.assertIsInstance(message["timestamp"], (int, float))

    def test_valid_message(self):
        message = heartbeat.create_heartbeat("node-1")

        self.assertTrue(heartbeat.validate_heartbeat_message(message))

    def test_invalid_message_type(self):
        message = {
            "type": "unknown",
            "sender_id": "node-1",
            "request_id": "request-123",
            "timestamp": 1234567890.0
        }

        self.assertFalse(heartbeat.validate_heartbeat_message(message))

    def test_missing_sender_id(self):
        message = {
            "type": "HEARTBEAT",
            "request_id": "request-123",
            "timestamp": 1234567890.0
        }

        self.assertFalse(heartbeat.validate_heartbeat_message(message))

    def test_missing_timestamp(self):
        message = {
            "type": "HEARTBEAT",
            "sender_id": "node-1",
            "request_id": "request-123"
        }

        self.assertFalse(heartbeat.validate_heartbeat_message(message))

    def test_invalid_timestamp(self):
        for timestamp in ("invalid", float("nan"), float("inf"), -1, True):
            message = {
                "type": "HEARTBEAT",
                "sender_id": "node-1",
                "request_id": "request-123",
                "timestamp": timestamp
            }

            with self.subTest(timestamp=timestamp):
                self.assertFalse(
                    heartbeat.validate_heartbeat_message(message)
                )

    def test_encode_decode_round_trip(self):
        original = heartbeat.create_heartbeat("node-1")
        encoded = heartbeat.encode_heartbeat_message(original)
        decoded = heartbeat.decode_heartbeat_message(encoded)

        self.assertEqual(decoded, original)

    def test_invalid_json_rejected(self):
        with self.assertRaises(ValueError):
            heartbeat.decode_heartbeat_message(b"invalid-json")

    def test_non_bytes_rejected(self):
        with self.assertRaises(ValueError):
            heartbeat.decode_heartbeat_message("not-bytes")

    def test_oversized_message_rejected(self):
        oversized_data = b"x" * (heartbeat.MAX_MESSAGE_SIZE + 1)

        with self.assertRaises(ValueError):
            heartbeat.decode_heartbeat_message(oversized_data)


if __name__ == "__main__":
    unittest.main()
