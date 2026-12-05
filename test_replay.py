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

    message["signature"] = sign_message(message, private_key)

    context = ssl.create_default_context(
        ssl.Purpose.SERVER_AUTH,
        cafile="certificates/server.crt"
    )

    print("Sending the original signed request...")
    first_response = await send_request(message, context)
    print("First response:", first_response)

    print("\nSending the exact same request again...")
    second_response = await send_request(message, context)
    print("Second response:", second_response)

    if (
        first_response.get("status") == "success"
        and second_response.get("status") == "error"
        and second_response.get("error", "").startswith("Replay attack detected")
    ):
        print("\nPASS: Replayed request was rejected.")
    else:
        print("\nFAIL: Replay protection did not behave as expected.")


if __name__ == "__main__":
    asyncio.run(main())
