import unittest
from unittest.mock import Mock, patch

from heartbeat_manager import HeartbeatManager


class TestHeartbeatOfflineCallback(unittest.TestCase):

    def setUp(self):
        self.callback = Mock()

        self.manager = HeartbeatManager(
            sender_id="127.0.0.1:10000",
            on_peer_offline=self.callback
        )

        self.peer_id = "127.0.0.1:10001"

        self.manager.add_peer(
            self.peer_id,
            "127.0.0.1",
            10001
        )

        self.manager.health_monitor.record_success(
            self.peer_id,
            timestamp=100
        )

    def test_callback_called_when_peer_becomes_offline(self):
        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.manager.check_peer_states()

        self.callback.assert_called_once_with(self.peer_id)

    def test_callback_not_called_when_peer_is_suspect(self):
        with patch("heartbeat_manager.time.monotonic", return_value=110):
            self.manager.check_peer_states()

        self.callback.assert_not_called()

    def test_callback_not_repeated_for_same_offline_state(self):
        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.manager.check_peer_states()
            self.manager.check_peer_states()

        self.callback.assert_called_once_with(self.peer_id)

    def test_callback_called_again_after_peer_recovers_and_fails(self):
        with patch("heartbeat_manager.time.monotonic", return_value=120):
            self.manager.check_peer_states()

        self.manager.health_monitor.record_success(
            self.peer_id,
            timestamp=121
        )

        with patch("heartbeat_manager.time.monotonic", return_value=121):
            self.manager.check_peer_states()

        with patch("heartbeat_manager.time.monotonic", return_value=141):
            self.manager.check_peer_states()

        self.assertEqual(self.callback.call_count, 2)
        self.callback.assert_called_with(self.peer_id)


if __name__ == "__main__":
    unittest.main()
