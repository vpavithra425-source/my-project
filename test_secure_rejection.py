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

        arguments = [10, 20]

    message = {
        "task_id": str(uuid.uuid4()),
        "sender_id": "meshweaver-client-1",
        "task_name": "add_numbers",
        "arguments": arguments,
        "arguments_digest": calculate_payload_digest(arguments),
        "timestamp": time.time(),
        "nonce": str(uuid.uuid4())
    }
    # Sign the original request.
    message["signature"] = sign_message(message, private_key)

    # Modify the arguments after signing.
    message["arguments"] = [100, 200]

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

    print("Sending deliberately modified task request...")

    await send_message(writer, message)
    response = await receive_message(reader)

    print("Server response:", response)

    if (
        response.get("status") == "error"
        and response.get("error") == "Invalid task signature."
    ):
        print("PASS: Server rejected the modified request.")
    else:
        print("FAIL: Unexpected server response.")

    writer.close()
    await writer.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
