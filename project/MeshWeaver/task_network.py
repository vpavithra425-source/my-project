
"""UDP task networking for MeshWeaver.

Handles task request dispatch, worker execution and result reception.
Task messages use the safe JSON protocol, never cloudpickle.
"""

from json_task_protocol import (
    decode_message,
    decode_task_request,
    decode_task_result,
    encode_task_request,
)
from task_worker import TaskWorker


class TaskNetwork:
    """Handle validated task messages over an existing UDP transport."""

    def __init__(
        self,
        local_peer_id,
        peer_validator=None,
        on_task_result=None,
        worker=None,
    ):
        if not isinstance(local_peer_id, str) or not local_peer_id.strip():
            raise ValueError("local_peer_id must be a non-empty string.")

        if peer_validator is not None and not callable(peer_validator):
            raise ValueError("peer_validator must be callable.")

        if on_task_result is not None and not callable(on_task_result):
            raise ValueError("on_task_result must be callable.")

        self.local_peer_id = local_peer_id
        self.peer_validator = peer_validator
        self.on_task_result = on_task_result
        self.worker = worker or TaskWorker(local_peer_id)
        self.transport = None
        self.received_results = {}
        self.pending_tasks = {}

    def set_transport(self, transport):
        """Attach the existing Gossip UDP transport."""
        if transport is None or not callable(getattr(transport, "sendto", None)):
            raise ValueError("A valid UDP transport is required.")

        self.transport = transport

    def _is_registered_peer(self, sender_id, addr):
        """Validate sender identity against its registered UDP address."""
        if (
            not isinstance(addr, tuple)
            or len(addr) < 2
            or not isinstance(addr[0], str)
            or not isinstance(addr[1], int)
            or isinstance(addr[1], bool)
        ):
            return False

        if self.peer_validator is not None:
            try:
                return self.peer_validator(sender_id, addr)
            except (ValueError, TypeError):
                return False

        return sender_id == f"{addr[0]}:{addr[1]}"

    def send_task(self, peer, task_id, operation, arguments):
        """Send a task request to a selected peer."""
        if self.transport is None:
            raise RuntimeError("UDP transport is not configured.")

        if not isinstance(peer, dict):
            raise ValueError("peer must be a dictionary.")

        host = peer.get("host")
        port = peer.get("port")
        peer_id = peer.get("peer_id")

        if (
            not isinstance(host, str)
            or not host.strip()
            or not isinstance(port, int)
            or isinstance(port, bool)
            or not 1 <= port <= 65535
            or peer_id != f"{host}:{port}"
        ):
            raise ValueError("Invalid destination peer.")

        payload = encode_task_request(
            task_id,
            self.local_peer_id,
            operation,
            arguments,
        )

        self.transport.sendto(payload, (host, port))
        self.pending_tasks[task_id] = peer_id
        return payload

    def handle_datagram(self, data, addr):
        """Process an incoming task request or task result."""
        try:
            message = decode_message(data)
            message_type = message.get("type")

            if message_type == "TASK_REQUEST":
                return self._handle_task_request(data, addr)

            if message_type == "TASK_RESULT":
                return self._handle_task_result(data, addr)

            return False

        except (ValueError, TypeError, UnicodeDecodeError, RecursionError):
            return False

    def _handle_task_request(self, data, addr):
        """Execute a validated request and return its result."""
        if self.transport is None:
            return False

        request = decode_task_request(data)
        sender_id = request["sender_id"]

        if not self._is_registered_peer(sender_id, addr):
            return False

        response = self.worker.handle_request(data)
        self.transport.sendto(response, addr)
        return True

    def _handle_task_result(self, data, addr):
        """Accept a result only from a validated peer."""
        result = decode_task_result(data)
        sender_id = result["sender_id"]

        if not self._is_registered_peer(sender_id, addr):
            return False

        task_id = result["task_id"]

        # Accept results only for tasks sent to this peer.
        expected_peer = self.pending_tasks.get(task_id)
        if expected_peer != sender_id:
            return False

        # Do not process the same result more than once.
        if task_id in self.received_results:
            return False

        self.received_results[task_id] = result
        self.pending_tasks.pop(task_id, None)

        if self.on_task_result is not None:
            self.on_task_result(result)

        return True




