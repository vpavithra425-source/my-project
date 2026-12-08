"""Task message encoding and decoding for MeshWeaver UDP dispatch.

Only use Cloudpickle messages between trusted MeshWeaver peers.
Cloudpickle must never be used to deserialize data from untrusted senders.
"""

import base64
import json

import cloudpickle


MAX_TASK_MESSAGE_SIZE = 65507


def _validate_identity(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")


def _decode_json_message(data):
    if not isinstance(data, bytes):
        raise ValueError("Message must be bytes.")

    if len(data) > MAX_TASK_MESSAGE_SIZE:
        raise ValueError("Task message exceeds the UDP size limit.")

    try:
        message = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid task message encoding.") from error

    if not isinstance(message, dict):
        raise ValueError("Task message must be a JSON object.")

    return message


def encode_task_request(task_id, sender_id, function, arguments):
    """Encode a task request for a remote worker."""

    _validate_identity(task_id, "task_id")
    _validate_identity(sender_id, "sender_id")

    if not callable(function):
        raise ValueError("function must be callable.")

    if not isinstance(arguments, tuple):
        raise ValueError("arguments must be a tuple.")

    serialized_task = cloudpickle.dumps((function, arguments))

    message = {
        "type": "TASK_REQUEST",
        "task_id": task_id,
        "sender_id": sender_id,
        "payload": base64.b64encode(serialized_task).decode("ascii"),
    }

    encoded = json.dumps(message).encode("utf-8")

    if len(encoded) > MAX_TASK_MESSAGE_SIZE:
        raise ValueError("Encoded task request exceeds the UDP size limit.")

    return encoded


def decode_task_request(data):
    """Decode and validate a task request."""

    message = _decode_json_message(data)

    if message.get("type") != "TASK_REQUEST":
        raise ValueError("Unsupported task message type.")

    task_id = message.get("task_id")
    sender_id = message.get("sender_id")
    payload = message.get("payload")

    _validate_identity(task_id, "task_id")
    _validate_identity(sender_id, "sender_id")

    if not isinstance(payload, str):
        raise ValueError("Task payload must be a string.")

    try:
        serialized_task = base64.b64decode(payload, validate=True)
        function, arguments = cloudpickle.loads(serialized_task)
    except Exception as error:
        raise ValueError("Invalid serialized task payload.") from error

    if not callable(function):
        raise ValueError("Decoded task function is not callable.")

    if not isinstance(arguments, tuple):
        raise ValueError("Decoded task arguments must be a tuple.")

    return {
        "task_id": task_id,
        "sender_id": sender_id,
        "function": function,
        "arguments": arguments,
    }


def encode_task_result(task_id, sender_id, status, result):
    """Encode a worker execution result."""

    _validate_identity(task_id, "task_id")
    _validate_identity(sender_id, "sender_id")

    if status not in ("success", "error"):
        raise ValueError("status must be success or error.")

    message = {
        "type": "TASK_RESULT",
        "task_id": task_id,
        "sender_id": sender_id,
        "status": status,
    }

    if status == "success":
        serialized_result = cloudpickle.dumps(result)
        message["payload"] = base64.b64encode(
            serialized_result
        ).decode("ascii")
    else:
        message["error"] = str(result)

    encoded = json.dumps(message).encode("utf-8")

    if len(encoded) > MAX_TASK_MESSAGE_SIZE:
        raise ValueError("Encoded task result exceeds the UDP size limit.")

    return encoded


def decode_task_result(data):
    """Decode and validate a worker execution result."""

    message = _decode_json_message(data)

    if message.get("type") != "TASK_RESULT":
        raise ValueError("Unsupported task message type.")

    task_id = message.get("task_id")
    sender_id = message.get("sender_id")
    status = message.get("status")

    _validate_identity(task_id, "task_id")
    _validate_identity(sender_id, "sender_id")

    if status == "success":
        payload = message.get("payload")

        if not isinstance(payload, str):
            raise ValueError("Result payload must be a string.")

        try:
            serialized_result = base64.b64decode(
                payload,
                validate=True
            )
            result = cloudpickle.loads(serialized_result)
        except Exception as error:
            raise ValueError("Invalid serialized result.") from error

    elif status == "error":
        result = message.get("error")

        if not isinstance(result, str):
            raise ValueError("Error result must be a string.")

    else:
        raise ValueError("Invalid task result status.")

    return {
        "task_id": task_id,
        "sender_id": sender_id,
        "status": status,
        "result": result,
    }
