
import asyncio
import ssl
import time
import uuid

from cryptography.hazmat.primitives import serialization
from security import sign_message, calculate_payload_digest
from task_protocol import receive_message, send_message


async def send_request(message, context):
    reader, writer = await asyncio.open_connection(
        "127.0.0.1",
        9999,
        ssl=context,
        server_hostname="localhost"
    )

    await send_message(writer, message)
    response = await receive_message(reader)

    writer.close()
    await writer.wait_closed()

    return response


async def main():
    with open("keys/client_private.pem", "rb") as file:
        private_key = serialization.load_pem_private_key(
            file.read(),
            password=None
        )

    context = ssl.create_default_context(
        ssl.Purpose.SERVER_AUTH,
        cafile="certificates/server.crt"
    )

    # Test 1: Correct signature but incorrect arguments digest.
    arguments = [10, 20]

    bad_digest_message = {
        "task_id": str(uuid.uuid4()),
        "sender_id": "meshweaver-client-1",
        "task_name": "add_numbers",
        "arguments": arguments,
        "arguments_digest": "incorrect_digest",
        "timestamp": time.time(),
        "nonce": str(uuid.uuid4())
    }

    bad_digest_message["signature"] = sign_message(
        bad_digest_message,
        private_key
    )

    print("Testing incorrect arguments digest...")
    digest_response = await send_request(
        bad_digest_message,
        context
    )
    print("Server response:", digest_response)

    digest_passed = (
        digest_response.get("status") == "error"
        and digest_response.get("error") == "Task arguments digest mismatch."
    )

    # Test 2: Correct signature but untrusted sender ID.
    bad_sender_message = {
        "task_id": str(uuid.uuid4()),
        "sender_id": "untrusted-client",
        "task_name": "add_numbers",
        "arguments": arguments,
        "arguments_digest": calculate_payload_digest(arguments),
        "timestamp": time.time(),
        "nonce": str(uuid.uuid4())
    }

    bad_sender_message["signature"] = sign_message(
        bad_sender_message,
        private_key
    )

    print("\nTesting untrusted sender ID...")
    sender_response = await send_request(
        bad_sender_message,
        context
    )
    print("Server response:", sender_response)

    sender_passed = (
        sender_response.get("status") == "error"
        and sender_response.get("error") == "Untrusted sender identity."
    )

    if digest_passed and sender_passed:
        print("\nPASS: Both request validation tests passed.")
    else:
        print("\nFAIL: One or more request validation tests failed.")


if __name__ == "__main__":
    asyncio.run(main())
