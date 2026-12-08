"""Safe JSON task protocol for MeshWeaver.

Only allowlisted arithmetic operations are supported.
No arbitrary Python code or pickle deserialization is used.
"""

import json
import math


MAX_MESSAGE_SIZE = 65507

ALLOWED_OPERATIONS = {
    "add",
    "subtract",
    "multiply",
    "divide",
}


def validate_identity(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")

    if len(value) > 255:
        raise ValueError(f"{field_name} is too long.")


def validate_arguments(arguments):
    if not isinstance(arguments, list):
        raise ValueError("arguments must be a list.")

    if len(arguments) != 2:
        raise ValueError("Exactly two arguments are required.")

    for value in arguments:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
            raise ValueError("Arguments must be numbers.")

        if not math.isfinite(value):
            raise ValueError("Arguments must be finite numbers.")


def encode_message(message):
    try:
        encoded = json.dumps(
            message,
            allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise ValueError("Message contains invalid JSON data.") from error

    if len(encoded) > MAX_MESSAGE_SIZE:
        raise ValueError("Message exceeds the UDP size limit.")

    return encoded


def decode_message(data):
    if not isinstance(data, bytes):
        raise ValueError("Message must be bytes.")

    if len(data) > MAX_MESSAGE_SIZE:
        raise ValueError("Message exceeds the UDP size limit.")

    try:
        message = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid JSON message.") from error

    if not isinstance(message, dict):
        raise ValueError("Message must be a JSON object.")

    return message


def encode_task_request(task_id, sender_id, operation, arguments):
    """Create a JSON task request."""

    validate_identity(task_id, "task_id")
    validate_identity(sender_id, "sender_id")

    if operation not in ALLOWED_OPERATIONS:
        raise ValueError("Unsupported operation.")

    validate_arguments(arguments)

    return encode_message({
        "type": "TASK_REQUEST",
        "task_id": task_id,
        "sender_id": sender_id,
        "operation": operation,
        "arguments": arguments,
    })


def decode_task_request(data):
    """Decode and validate a JSON task request."""

    message = decode_message(data)

    if message.get("type") != "TASK_REQUEST":
        raise ValueError("Unsupported task message type.")

    task_id = message.get("task_id")
    sender_id = message.get("sender_id")
    operation = message.get("operation")
    arguments = message.get("arguments")

    validate_identity(task_id, "task_id")
    validate_identity(sender_id, "sender_id")

    if operation not in ALLOWED_OPERATIONS:
        raise ValueError("Unsupported operation.")

    validate_arguments(arguments)

    return {
        "task_id": task_id,
        "sender_id": sender_id,
        "operation": operation,
        "arguments": arguments,
    }


def execute_operation(operation, arguments):
    """Execute one allowlisted arithmetic operation."""

    if operation not in ALLOWED_OPERATIONS:
        raise ValueError("Unsupported operation.")

    validate_arguments(arguments)

    first, second = arguments

    if operation == "add":
        result = first + second
    elif operation == "subtract":
        result = first - second
    elif operation == "multiply":
        result = first * second
    else:
        if second == 0:
            raise ZeroDivisionError("Division by zero.")
        result = first / second

    if (
        isinstance(result, float)
        and not math.isfinite(result)
    ):
        raise ValueError("Operation produced a non-finite result.")

    return result


def encode_task_result(task_id, sender_id, status, result):
    """Create a JSON task result."""

    validate_identity(task_id, "task_id")
    validate_identity(sender_id, "sender_id")

    if status not in ("success", "error"):
        raise ValueError("status must be success or error.")

    message = {
        "type": "TASK_RESULT",
        "task_id": task_id,
        "sender_id": sender_id,
        "status": status,
    }

    if status == "success":
        if (
            isinstance(result, bool)
            or not isinstance(result, (int, float))
            or not math.isfinite(result)
        ):
            raise ValueError("Successful result must be a finite number.")

        message["result"] = result
    else:
        if not isinstance(result, str) or not result.strip():
            raise ValueError("Error result must be a non-empty string.")

        message["error"] = result

    return encode_message(message)


def decode_task_result(data):
    """Decode and validate a JSON task result."""

    message = decode_message(data)

    if message.get("type") != "TASK_RESULT":
        raise ValueError("Unsupported task message type.")

    task_id = message.get("task_id")
    sender_id = message.get("sender_id")
    status = message.get("status")

    validate_identity(task_id, "task_id")
    validate_identity(sender_id, "sender_id")

    if status == "success":
        result = message.get("result")

        if (
            isinstance(result, bool)
            or not isinstance(result, (int, float))
            or not math.isfinite(result)
        ):
            raise ValueError("Invalid task result.")

    elif status == "error":
        result = message.get("error")

        if not isinstance(result, str) or not result.strip():
            raise ValueError("Invalid task error.")

    else:
        raise ValueError("Invalid task result status.")

    return {
        "task_id": task_id,
        "sender_id": sender_id,
        "status": status,
        "result": result,
    }
