
import unittest
from unittest.mock import Mock

from json_task_protocol import (
    encode_task_request,
    encode_task_result,
)
from task_network import TaskNetwork


class TestTaskNetwork(unittest.TestCase):

    def setUp(self):
        self.network = TaskNetwork("127.0.0.1:10000")
        self.transport = Mock()
        self.network.set_transport(self.transport)

    def test_send_task_dispatches_request(self):
        peer = {
            "peer_id": "127.0.0.1:10001",
            "host": "127.0.0.1",
            "port": 10001,
        }

        self.network.send_task(
            peer, "task-1", "add", [10, 20]
        )

        self.transport.sendto.assert_called_once()
        payload, address = self.transport.sendto.call_args.args

        self.assertEqual(address, ("127.0.0.1", 10001))
        self.assertIn(b"TASK_REQUEST", payload)

    def test_send_task_rejects_invalid_peer(self):
        peer = {
            "peer_id": "wrong-id",
            "host": "127.0.0.1",
            "port": 10001,
        }

        with self.assertRaises(ValueError):
            self.network.send_task(
                peer, "task-1", "add", [1, 2]
            )

        self.transport.sendto.assert_not_called()

    def test_worker_executes_request_and_returns_result(self):
        request = encode_task_request(
            "task-2",
            "127.0.0.1:10001",
            "add",
            [10, 20],
        )

        handled = self.network.handle_datagram(
            request, ("127.0.0.1", 10001)
        )

        self.assertTrue(handled)
        self.transport.sendto.assert_called_once()

        response, address = self.transport.sendto.call_args.args

        self.assertEqual(address, ("127.0.0.1", 10001))
        self.assertIn(b'"result": 30', response)

    def test_worker_rejects_unregistered_sender(self):
        network = TaskNetwork(
            "127.0.0.1:10000",
            peer_validator=lambda sender, addr: False,
        )
        network.set_transport(self.transport)

        request = encode_task_request(
            "task-3",
            "127.0.0.1:10001",
            "add",
            [1, 2],
        )

        handled = network.handle_datagram(
            request, ("127.0.0.1", 10001)
        )

        self.assertFalse(handled)
        self.transport.sendto.assert_not_called()

    def test_worker_rejects_sender_address_mismatch(self):
        request = encode_task_request(
            "127.0.0.1:10002",
            "127.0.0.1:10001",
            "add",
            [1, 2],
        )

        handled = self.network.handle_datagram(
            request, ("127.0.0.1", 10002)
        )

        self.assertFalse(handled)
        self.transport.sendto.assert_not_called()

    def test_client_receives_task_result(self):
        received = []
        network = TaskNetwork(
            "127.0.0.1:10000",
            on_task_result=received.append,
        )
        network.set_transport(Mock())
        network.send_task(
            {
                "peer_id": "127.0.0.1:10001",
                "host": "127.0.0.1",
                "port": 10001,
            },
            "task-4",
            "add",
            [10, 20],
        )

        result = encode_task_result(
            "task-4",
            "127.0.0.1:10001",
            "success",
            42,
        )

        handled = network.handle_datagram(
            result, ("127.0.0.1", 10001)
        )

        self.assertTrue(handled)
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["result"], 42)
        self.assertNotIn("task-4", network.pending_tasks)

    def test_duplicate_result_is_ignored(self):
        received = []
        network = TaskNetwork(
            "127.0.0.1:10000",
            on_task_result=received.append,
        )
        network.set_transport(Mock())
        network.send_task(
            {
                "peer_id": "127.0.0.1:10001",
                "host": "127.0.0.1",
                "port": 10001,
            },
            "task-5",
            "add",
            [10, 20],
        )

        result = encode_task_result(
            "task-5",
            "127.0.0.1:10001",
            "success",
            99,
        )

        address = ("127.0.0.1", 10001)

        self.assertTrue(network.handle_datagram(result, address))
        self.assertFalse(network.handle_datagram(result, address))
        self.assertEqual(len(received), 1)
    def test_result_from_unregistered_sender_is_rejected(self):
        network = TaskNetwork(
            "127.0.0.1:10000",
            peer_validator=lambda sender, addr: False,
        )

        result = encode_task_result(
            "task-6",
            "127.0.0.1:10001",
            "success",
            15,
        )

        handled = network.handle_datagram(
            result, ("127.0.0.1", 10001)
        )

        self.assertFalse(handled)

    def test_invalid_message_is_rejected(self):
        self.assertFalse(
            self.network.handle_datagram(
                b"not valid JSON",
                ("127.0.0.1", 10001),
            )
        )

    def test_unknown_message_type_is_ignored(self):
        self.assertFalse(
            self.network.handle_datagram(
                b'{"type":"UNKNOWN"}',
                ("127.0.0.1", 10001),
            )
        )


if __name__ == "__main__":
    unittest.main()




