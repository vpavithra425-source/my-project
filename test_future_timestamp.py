import asyncio
import ssl
import time
import uuid

from cryptography.hazmat.primitives import serialization
from security import sign_message, calculate_payload_digest
from task_protocol import receive_message, send_message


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

    reader, writer = await asyncio.open_connection(
        "127.0.0.1",
        9999,
        ssl=context,
        server_hostname="localhost"
    )

    message = {
        "task_id": str(uuid.uuid4()),
        "sender_id": "meshweaver-client-1",
        "task_name": "add_numbers",
        "arguments": [10, 20],
        "arguments_digest": calculate_payload_digest([10, 20]),
        "timestamp": time.time() + 600,
        "nonce": str(uuid.uuid4())
    }

    message["signature"] = sign_message(message, private_key)

    try:
        print("Sending a future-dated signed task request...")

        await send_message(writer, message)
        response = await receive_message(reader)

        print("Server response:", response)

        if (
            response.get("status") == "error"
            and response.get("error") == "Task request has expired."
        ):
            print("\nPASS: Future-dated request was rejected.")
        else:
            print("\nFAIL: Unexpected server response.")

    finally:
        writer.close()
        await writer.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())