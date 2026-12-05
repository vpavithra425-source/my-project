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

    try:
        await send_message(writer, message)
        return await receive_message(reader)
    finally:
        writer.close()
        await writer.wait_closed()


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

    test_cases = [
        ("Missing task name", None, "Invalid task name."),
        ("Numeric task name", 123, "Invalid task name."),
        ("Unsupported task name", "delete_files", "Task is not allowed.")
    ]

    passed = 0

    for test_name, task_name, expected_error in test_cases:
        message = {
            "task_id": str(uuid.uuid4()),
            "sender_id": "meshweaver-client-1",
            "arguments": [10, 20],
            "arguments_digest": calculate_payload_digest([10, 20]),
            "timestamp": time.time(),
            "nonce": str(uuid.uuid4())
        }

        if task_name is not None:
            message["task_name"] = task_name

        message["signature"] = sign_message(message, private_key)

        print(f"\nTesting {test_name}...")

        response = await send_request(message, context)
        print("Server response:", response)

        if (
            response.get("status") == "error"
            and response.get("error") == expected_error
        ):
            print("PASS")
            passed += 1
        else:
            print("FAIL")

    print(f"\nResult: {passed}/{len(test_cases)} tests passed.")


if __name__ == "__main__":
    asyncio.run(main())