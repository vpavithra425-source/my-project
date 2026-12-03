import json
import uuid


MAX_MESSAGE_SIZE = 4096


def create_heartbeat(sender_id, request_id=None):
    """Create a heartbeat request with a unique request ID."""

    if not isinstance(sender_id, str) or not sender_id.strip():
        raise ValueError("sender_id must be a non-empty string.")

    if request_id is None:
        request_id = uuid.uuid4().hex

    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id must be a non-empty string.")

    return {
        "type": "heartbeat",
        "sender_id": sender_id,
        "request_id": request_id
    }


def create_heartbeat_ack(sender_id, request_id):
    """Create an acknowledgement for a heartbeat request."""

    if not isinstance(sender_id, str) or not sender_id.strip():
        raise ValueError("sender_id must be a non-empty string.")

    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id must be a non-empty string.")

    return {
        "type": "heartbeat_ack",
        "sender_id": sender_id,
        "request_id": request_id
    }


def validate_heartbeat_message(message):
    """Validate a heartbeat request or acknowledgement."""

    if not isinstance(message, dict):
        return False

    if message.get("type") not in ("heartbeat", "heartbeat_ack"):
        return False

    sender_id = message.get("sender_id")
    request_id = message.get("request_id")

    if not isinstance(sender_id, str) or not sender_id.strip():
        return False

    if not isinstance(request_id, str) or not request_id.strip():
        return False

    return True


def encode_heartbeat_message(message):
    """Validate and encode a heartbeat message as JSON bytes."""

    if not validate_heartbeat_message(message):
        raise ValueError("Invalid heartbeat message.")

    encoded = json.dumps(message).encode("utf-8")

    if len(encoded) > MAX_MESSAGE_SIZE:
        raise ValueError("Heartbeat message is too large.")

    return encoded


def decode_heartbeat_message(data):
    """Decode and validate an incoming heartbeat message."""

    if not isinstance(data, bytes):
        raise ValueError("Heartbeat data must be bytes.")

    if len(data) > MAX_MESSAGE_SIZE:
        raise ValueError("Heartbeat message is too large.")

    try:
        message = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid heartbeat data.") from error

    if not validate_heartbeat_message(message):
        raise ValueError("Invalid heartbeat message.")

    return message
