import unittest

from peer_health import PeerHealthMonitor


class TestPeerHealthMonitor(unittest.TestCase):

    def setUp(self):
        self.monitor = PeerHealthMonitor(
            suspect_after=5,
            offline_after=15
        )
        self.monitor.record_success("node-1", timestamp=100)

    def test_peer_is_alive(self):
        self.assertEqual(
            self.monitor.get_state("node-1", now=104),
            "ALIVE"
        )

    def test_peer_becomes_suspect(self):
        self.assertEqual(
            self.monitor.get_state("node-1", now=105),
            "SUSPECT"
        )

    def test_peer_becomes_offline(self):
        self.assertEqual(
            self.monitor.get_state("node-1", now=115),
            "OFFLINE"
        )

    def test_peer_recovers_after_successful_response(self):
        self.monitor.record_success("node-1", timestamp=120)

        self.assertEqual(
            self.monitor.get_state("node-1", now=121),
            "ALIVE"
        )

    def test_unknown_peer_raises_error(self):
        with self.assertRaises(KeyError):
            self.monitor.get_state("unknown-node", now=100)

    def test_invalid_thresholds_rejected(self):
        with self.assertRaises(ValueError):
            PeerHealthMonitor(10, 5)

    def test_remove_peer(self):
        self.assertTrue(self.monitor.remove_peer("node-1"))
        self.assertNotIn("node-1", self.monitor.peers)

    def test_get_all_states(self):
        self.monitor.record_success("node-2", timestamp=100)

        self.assertEqual(
            self.monitor.get_all_states(now=102),
            {
                "node-1": "ALIVE",
                "node-2": "ALIVE"
            }
        )


if __name__ == "__main__":
    unittest.main()
