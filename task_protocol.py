import asyncio
import json
import struct


MAX_MESSAGE_SIZE = 1024 * 1024  # 1 MB


async def send_message(writer, message):
    """Send a JSON message with a 4-byte length header."""
    if not isinstance(message, dict):
        raise ValueError("Message must be a dictionary.")

    payload = json.dumps(
        message,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    ).encode("utf-8")

    if len(payload) > MAX_MESSAGE_SIZE:
        raise ValueError("Message is too large.")

    header = struct.pack("!I", len(payload))

    writer.write(header + payload)
    await writer.drain()


async def receive_message(reader):
    """Receive and validate one length-prefixed JSON message."""
    header = await reader.readexactly(4)
    message_length = struct.unpack("!I", header)[0]

    if message_length == 0 or message_length > MAX_MESSAGE_SIZE:
        raise ValueError("Invalid message size.")

    payload = await reader.readexactly(message_length)

    try:
        message = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid JSON message.") from error

    if not isinstance(message, dict):
        raise ValueError("Message must be a JSON object.")

    return message
