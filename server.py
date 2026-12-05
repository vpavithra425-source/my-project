import asyncio
import json
import ssl
import time
import uuid
import hmac

from security import verify_signature, calculate_payload_digest
from task_protocol import receive_message, send_message


HOST = "127.0.0.1"
PORT = 9999
MESSAGE_VALIDITY_SECONDS = 300
TRUSTED_SENDER_ID = "meshweaver-client-1"

# Store nonces to prevent replay attacks.
seen_nonces = {}
nonce_lock = asyncio.Lock()


def load_trusted_public_key():
    with open("trusted_client_public.hex", "r", encoding="utf-8") as file:
        return file.read().strip()


def add_numbers(a, b):
    return a + b


def multiply_numbers(a, b):
    return a * b


TASK_HANDLERS = {
    "add_numbers": add_numbers,
    "multiply_numbers": multiply_numbers
}


async def handle_client(reader, writer):
    address = writer.get_extra_info("peername")
    print(f"\nSecure client connected: {address}")

    try:
        message = await receive_message(reader)

        # Verify the signature before trusting task data.
        trusted_public_key = load_trusted_public_key()

        if not verify_signature(message, trusted_public_key):
            raise ValueError("Invalid task signature.")

        # Validate task identity and required fields.
        task_id = message.get("task_id")
        sender_id = message.get("sender_id")
        task_name = message.get("task_name")
        arguments = message.get("arguments")
        arguments_digest = message.get("arguments_digest")
        timestamp = message.get("timestamp")
        nonce = message.get("nonce")

        if not isinstance(task_id, str) or not task_id:
            raise ValueError("Invalid task ID.")
        if sender_id != TRUSTED_SENDER_ID:
            raise ValueError("Untrusted sender identity.")

        if not isinstance(task_name, str):
            raise ValueError("Invalid task name.")

        if not isinstance(arguments, list):
            raise ValueError("Arguments must be a list.")
        expected_digest = calculate_payload_digest(arguments)

        if (
            not isinstance(arguments_digest, str)
            or not hmac.compare_digest(arguments_digest, expected_digest)
        ):
            raise ValueError("Task arguments digest mismatch.")
        if (
            isinstance(timestamp, bool)
            or not isinstance(timestamp, (int, float))
            or abs(time.time() - timestamp) > MESSAGE_VALIDITY_SECONDS
        ):
            raise ValueError("Task request has expired.")

        if not isinstance(nonce, str) or not nonce or len(nonce) > 128:
            raise ValueError("Invalid nonce.")

        # Check and record nonces atomically to prevent concurrent replay.
        async with nonce_lock:
            current_time = time.time()

            # Remove expired nonce entries.
            expired = [
                key for key, expiry in seen_nonces.items()
                if expiry < current_time
            ]

            for key in expired:
                del seen_nonces[key]

            if nonce in seen_nonces:
                raise ValueError(
                    "Replay attack detected: nonce already used."
                )

            # Record the nonce after validation.
            seen_nonces[nonce] = (
                current_time + MESSAGE_VALIDITY_SECONDS
            )
            # Execute only approved functions.
            handler = TASK_HANDLERS.get(task_name)

        if handler is None:
            raise ValueError("Task is not allowed.")

        # Validate the number and types of task arguments.
        if (
            len(arguments) != 2
            or any(
                isinstance(argument, bool)
                or not isinstance(argument, (int, float))
                or abs(argument) > 1_000_000_000_000
                for argument in arguments
            )
        ):
            raise ValueError("Invalid task arguments.")

        result = handler(*arguments)
        response = {
            "status": "success",
            "task_id": task_id,
            "result": result
        }

        print(f"Task executed: {task_name}")
        print(f"Result: {result}")

    except Exception as error:
        print(f"Task rejected or failed: {error}")

        response = {
            "status": "error",
            "error": str(error)
        }

    try:
        await send_message(writer, response)
    except (ConnectionError, OSError, ValueError):
        print("Could not send the response.")

    finally:
        writer.close()

        try:
            await writer.wait_closed()
        except (ConnectionError, OSError):
            pass


async def main():
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.minimum_version = ssl.TLSVersion.TLSv1_2

    server_context.load_cert_chain(
        certfile="certificates/server.crt",
        keyfile="certificates/server.key"
    )

    server = await asyncio.start_server(
        handle_client,
        HOST,
        PORT,
        ssl=server_context
    )

    print(f"MeshWeaver secure task server running on {HOST}:{PORT}")
    print("TLS encryption and Ed25519 signature verification enabled.")

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
