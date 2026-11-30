
import time
import unittest
from unittest.mock import patch

import gossip


class TestGossipValidation(unittest.TestCase):

    def setUp(self):
        self.valid_peer = {
            "peer_id": "127.0.0.1:10001",
            "host": "127.0.0.1",
            "port": 10001,
            "cpu_percent": 25.5,
            "total_ram_mb": 16000,
            "available_ram_mb": 8000,
            "used_ram_percent": 50,
            "timestamp": time.time()
        }

    def test_valid_peer(self):
        self.assertTrue(gossip.validate_peer(self.valid_peer))

    def test_invalid_port(self):
        peer = self.valid_peer.copy()
        peer["port"] = 70000
        self.assertFalse(gossip.validate_peer(peer))

    def test_invalid_cpu(self):
        peer = self.valid_peer.copy()
        peer["cpu_percent"] = 150
        self.assertFalse(gossip.validate_peer(peer))

    def test_invalid_ram(self):
        peer = self.valid_peer.copy()
        peer["available_ram_mb"] = 20000
        self.assertFalse(gossip.validate_peer(peer))

    def test_boolean_cpu_rejected(self):
        peer = self.valid_peer.copy()
        peer["cpu_percent"] = True
        self.assertFalse(gossip.validate_peer(peer))

    def test_invalid_peer_type(self):
        self.assertFalse(gossip.validate_peer("invalid peer"))

    @patch("gossip.CPUMonitor")
    @patch("gossip.time.time", return_value=1000)
    def test_stale_peer_cleanup(self, mock_time, mock_cpu):
        node = gossip.GossipNode("127.0.0.1", 10000, [])

        node.known_peers = {
            "127.0.0.1:10001": {"last_seen": 984},
            "127.0.0.1:10002": {"last_seen": 990}
        }

        node.remove_stale_peers()

        self.assertNotIn("127.0.0.1:10001", node.known_peers)
        self.assertIn("127.0.0.1:10002", node.known_peers)


if __name__ == "__main__":
    unittest.main()
