import asyncio
import json
import ssl
import time
import uuid

from cryptography.hazmat.primitives import serialization
from security import sign_message, calculate_payload_digest
from task_protocol import receive_message, send_message


HOST = "127.0.0.1"
PORT = 9999
SENDER_ID = "meshweaver-client-1"


def load_private_key():
    with open("keys/client_private.pem", "rb") as file:
        return serialization.load_pem_private_key(
            file.read(),
            password=None
        )


async def main():
    private_key = load_private_key()

    # Prepare the task request.
    arguments = [10, 20]

    message = {
        "task_id": str(uuid.uuid4()),
        "sender_id": SENDER_ID,
        "task_name": "add_numbers",
        "arguments": arguments,
        "arguments_digest": calculate_payload_digest(arguments),
        "timestamp": time.time(),
        "nonce": str(uuid.uuid4())
    }
    # Sign the complete task request.
    message["signature"] = sign_message(message, private_key)

    # Verify the server using its trusted certificate.
    client_context = ssl.create_default_context(
        ssl.Purpose.SERVER_AUTH,
        cafile="certificates/server.crt"
    )
    client_context.minimum_version = ssl.TLSVersion.TLSv1_2

    print("MeshWeaver secure client started.")
    print("Connecting to server using TLS...")

    try:
        reader, writer = await asyncio.open_connection(
            HOST,
            PORT,
            ssl=client_context,
            server_hostname="localhost"
        )

        print("TLS connection established.")
        print("Sending signed task: add_numbers(10, 20)")

        await send_message(writer, message)

        response = await receive_message(reader)

        if response.get("status") == "success":
            print(f"Remote task result: {response.get('result')}")
        else:
            print(f"Remote task failed: {response.get('error')}")

    except (OSError, ssl.SSLError, asyncio.IncompleteReadError, ValueError) as error:
        print(f"Secure communication failed: {error}")

    finally:
        if "writer" in locals():
            writer.close()
            await writer.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())
