import json
import unittest

from json_task_protocol import (
    encode_task_request,
    decode_task_request,
    execute_operation,
    encode_task_result,
    decode_task_result,
)


class TestJsonTaskProtocol(unittest.TestCase):

    def test_encode_decode_task_request(self):
        encoded = encode_task_request(
            "task-1", "peer-1", "add", [10, 20]
        )
        decoded = decode_task_request(encoded)

        self.assertEqual(decoded["task_id"], "task-1")
        self.assertEqual(decoded["sender_id"], "peer-1")
        self.assertEqual(decoded["operation"], "add")
        self.assertEqual(decoded["arguments"], [10, 20])

    def test_all_allowed_operations(self):
        cases = [
            ("add", [10, 5], 15),
            ("subtract", [10, 5], 5),
            ("multiply", [10, 5], 50),
            ("divide", [10, 5], 2),
        ]

        for operation, arguments, expected in cases:
            with self.subTest(operation=operation):
                self.assertEqual(
                    execute_operation(operation, arguments),
                    expected,
                )

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            execute_operation("divide", [10, 0])

    def test_unsupported_operation(self):
        with self.assertRaises(ValueError):
            encode_task_request(
                "task-1", "peer-1", "delete", [1, 2]
            )

    def test_invalid_argument_count(self):
        with self.assertRaises(ValueError):
            execute_operation("add", [1])

    def test_boolean_argument_rejected(self):
        with self.assertRaises(ValueError):
            execute_operation("add", [True, 2])

    def test_string_argument_rejected(self):
        with self.assertRaises(ValueError):
            execute_operation("add", ["10", 2])

    def test_non_finite_argument_rejected(self):
        with self.assertRaises(ValueError):
            execute_operation("add", [float("inf"), 2])

    def test_invalid_json_rejected(self):
        with self.assertRaises(ValueError):
            decode_task_request(b"{invalid json")

    def test_wrong_message_type_rejected(self):
        message = json.dumps({
            "type": "UNKNOWN",
            "task_id": "task-1",
            "sender_id": "peer-1",
        }).encode("utf-8")

        with self.assertRaises(ValueError):
            decode_task_request(message)

    def test_success_result_round_trip(self):
        encoded = encode_task_result(
            "task-1", "peer-2", "success", 42
        )
        decoded = decode_task_result(encoded)

        self.assertEqual(decoded["task_id"], "task-1")
        self.assertEqual(decoded["sender_id"], "peer-2")
        self.assertEqual(decoded["status"], "success")
        self.assertEqual(decoded["result"], 42)

    def test_error_result_round_trip(self):
        encoded = encode_task_result(
            "task-2", "peer-2", "error", "Division by zero"
        )
        decoded = decode_task_result(encoded)

        self.assertEqual(decoded["status"], "error")
        self.assertEqual(decoded["result"], "Division by zero")

    def test_invalid_result_status(self):
        with self.assertRaises(ValueError):
            encode_task_result(
                "task-1", "peer-1", "pending", 10
            )

    def test_empty_task_id_rejected(self):
        with self.assertRaises(ValueError):
            encode_task_request(
                "", "peer-1", "add", [1, 2]
            )

    def test_empty_sender_id_rejected(self):
        with self.assertRaises(ValueError):
            encode_task_request(
                "task-1", "", "add", [1, 2]
            )


if __name__ == "__main__":
    unittest.main()
