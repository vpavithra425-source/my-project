
import unittest
from unittest.mock import patch

from json_task_protocol import (
    decode_task_result,
    encode_task_request,
)
from task_worker import TaskWorker


class TestTaskWorker(unittest.TestCase):

    def setUp(self):
        self.worker = TaskWorker("127.0.0.1:10001")

    def make_request(self, task_id, sender_id, operation, arguments):
        return encode_task_request(
            task_id,
            sender_id,
            operation,
            arguments,
        )

    def test_addition(self):
        request = self.make_request(
            "task-1", "127.0.0.1:10000", "add", [10, 5]
        )

        response = decode_task_result(
            self.worker.handle_request(request)
        )

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["result"], 15)
        self.assertEqual(response["sender_id"], "127.0.0.1:10001")

    def test_subtraction(self):
        request = self.make_request(
            "task-2", "127.0.0.1:10000", "subtract", [10, 5]
        )

        response = decode_task_result(
            self.worker.handle_request(request)
        )

        self.assertEqual(response["result"], 5)

    def test_multiplication(self):
        request = self.make_request(
            "task-3", "127.0.0.1:10000", "multiply", [10, 5]
        )

        response = decode_task_result(
            self.worker.handle_request(request)
        )

        self.assertEqual(response["result"], 50)

    def test_division(self):
        request = self.make_request(
            "task-4", "127.0.0.1:10000", "divide", [10, 2]
        )

        response = decode_task_result(
            self.worker.handle_request(request)
        )

        self.assertEqual(response["result"], 5)

    def test_division_by_zero_returns_error(self):
        request = self.make_request(
            "task-5", "127.0.0.1:10000", "divide", [10, 0]
        )

        response = decode_task_result(
            self.worker.handle_request(request)
        )

        self.assertEqual(response["status"], "error")
        self.assertIn("Division by zero", response["result"])

    def test_duplicate_request_returns_cached_result(self):
        request = self.make_request(
            "task-6", "127.0.0.1:10000", "add", [10, 5]
        )

        with patch(
            "task_worker.execute_operation",
            wraps=__import__("task_worker").execute_operation,
        ) as execute:
            first = self.worker.handle_request(request)
            second = self.worker.handle_request(request)

        self.assertEqual(first, second)
        execute.assert_called_once()

    def test_same_task_id_from_different_senders(self):
        first_request = self.make_request(
            "shared-task", "127.0.0.1:10000", "add", [2, 3]
        )
        second_request = self.make_request(
            "shared-task", "127.0.0.1:10002", "multiply", [2, 3]
        )

        first = decode_task_result(
            self.worker.handle_request(first_request)
        )
        second = decode_task_result(
            self.worker.handle_request(second_request)
        )

        self.assertEqual(first["result"], 5)
        self.assertEqual(second["result"], 6)

    def test_invalid_request_is_rejected(self):
        with self.assertRaises(ValueError):
            self.worker.handle_request(b'{"type":"INVALID"}')

    def test_invalid_worker_id_is_rejected(self):
        with self.assertRaises(ValueError):
            TaskWorker("")


if __name__ == "__main__":
    unittest.main()
