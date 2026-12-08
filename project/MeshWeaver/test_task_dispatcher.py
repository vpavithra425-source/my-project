import unittest

from task_dispatcher import (
    encode_task_request,
    decode_task_request,
    encode_task_result,
    decode_task_result,
)


def add(a, b):
    return a + b


class TestTaskDispatcher(unittest.TestCase):

    def test_task_request_encode_decode(self):
        encoded = encode_task_request(
            "task-1", "peer-1", add, (10, 20)
        )
        decoded = decode_task_request(encoded)

        self.assertEqual(decoded["task_id"], "task-1")
        self.assertEqual(decoded["sender_id"], "peer-1")
        self.assertEqual(decoded["function"](*decoded["arguments"]), 30)

    def test_task_result_success(self):
        encoded = encode_task_result(
            "task-1", "peer-2", "success", 30
        )
        decoded = decode_task_result(encoded)

        self.assertEqual(decoded["status"], "success")
        self.assertEqual(decoded["result"], 30)

    def test_task_result_error(self):
        encoded = encode_task_result(
            "task-2", "peer-2", "error", "Division by zero"
        )
        decoded = decode_task_result(encoded)

        self.assertEqual(decoded["status"], "error")
        self.assertEqual(decoded["result"], "Division by zero")

    def test_invalid_task_id(self):
        with self.assertRaises(ValueError):
            encode_task_request("", "peer-1", add, (1, 2))

    def test_invalid_sender_id(self):
        with self.assertRaises(ValueError):
            encode_task_request("task-1", "", add, (1, 2))

    def test_non_callable_function(self):
        with self.assertRaises(ValueError):
            encode_task_request("task-1", "peer-1", "add", (1, 2))

    def test_arguments_must_be_tuple(self):
        with self.assertRaises(ValueError):
            encode_task_request("task-1", "peer-1", add, [1, 2])

    def test_invalid_message_type(self):
        with self.assertRaises(ValueError):
            decode_task_request(b'{"type":"UNKNOWN"}')

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            decode_task_request(b"not-json")

    def test_result_invalid_status(self):
        with self.assertRaises(ValueError):
            encode_task_result("task-1", "peer-1", "unknown", 10)

    def test_result_wrong_message_type(self):
        with self.assertRaises(ValueError):
            decode_task_result(b'{"type":"TASK_REQUEST"}')


if __name__ == "__main__":
    unittest.main()
