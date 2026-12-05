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

    print("Sending two identical requests concurrently...")

    first, second = await asyncio.gather(
        send_request(message, context),
        send_request(message, context)
    )

    print("Response 1:", first)
    print("Response 2:", second)

    responses = [first, second]

    successes = sum(
        response.get("status") == "success"
        for response in responses
    )

    replay_rejections = sum(
        response.get("error", "").startswith("Replay attack detected")
        for response in responses
    )

    if successes == 1 and replay_rejections == 1:
        print("\nPASS: Only one concurrent request was accepted.")
    else:
        print("\nFAIL: Concurrent replay protection failed.")


if __name__ == "__main__":
    asyncio.run(main())