import time

from heartbeat import (
    create_heartbeat,
    create_heartbeat_ack,
    encode_heartbeat_message,
    decode_heartbeat_message,
)
from peer_health import PeerHealthMonitor


HEARTBEAT_INTERVAL = 5
SUSPECT_TIMEOUT = 10
OFFLINE_TIMEOUT = 20


class HeartbeatManager:
    """Manage heartbeat requests and peer health over an existing UDP transport."""

    def __init__(self, sender_id, transport=None, on_peer_offline=None):
        self.sender_id = sender_id
        self.transport = transport
        self.on_peer_offline = on_peer_offline

        if on_peer_offline is not None and not callable(on_peer_offline):
            raise ValueError("on_peer_offline must be callable.")

        self.health_monitor = PeerHealthMonitor(
            suspect_after=SUSPECT_TIMEOUT,
            offline_after=OFFLINE_TIMEOUT
        )

        # request_id -> (peer_id, sent_at)
        self.pending_requests = {}

        # peer_id -> (host, port)
        self.peers = {}

        self.reported_states = {}

    def set_transport(self, transport):
        self.transport = transport

    def add_peer(self, peer_id, host, port):
        if peer_id == self.sender_id:
            return

        self.peers[peer_id] = (host, port)

    def _prune_pending_requests(self, now=None):
        """Remove heartbeat requests that have exceeded the offline timeout."""

        if now is None:
            now = time.monotonic()

        expired_requests = [
            request_id
            for request_id, (_, sent_at) in self.pending_requests.items()
            if now - sent_at >= OFFLINE_TIMEOUT
        ]

        for request_id in expired_requests:
            del self.pending_requests[request_id]

    def send_heartbeats(self):
        """Send heartbeat requests to registered peers."""

        if self.transport is None:
            return

        now = time.monotonic()
        self._prune_pending_requests(now)

        for peer_id, address in list(self.peers.items()):

            if peer_id not in self.health_monitor.peers:
                self.health_monitor.record_success(peer_id)

            message = create_heartbeat(self.sender_id)
            request_id = message["request_id"]

            self.pending_requests[request_id] = (peer_id, now)

            try:
                encoded = encode_heartbeat_message(message)
                self.transport.sendto(encoded, address)

                print(f"Heartbeat sent to {peer_id}")

            except (OSError, ValueError) as error:
                self.pending_requests.pop(request_id, None)
                print(f"Heartbeat send error for {peer_id}: {error}")

    def handle_message(self, data, addr):
        """Handle HEARTBEAT and HEARTBEAT_ACK on the existing UDP endpoint."""

        message = decode_heartbeat_message(data)

        peer_id = message["sender_id"]
        expected_peer_id = f"{addr[0]}:{addr[1]}"

        if peer_id != expected_peer_id:
            print("Rejected heartbeat with mismatched sender address.")
            raise ValueError("Heartbeat sender address mismatch.")

        if peer_id == self.sender_id:
            return

        if message["type"] == "HEARTBEAT":

            self.add_peer(peer_id, addr[0], addr[1])
            self.health_monitor.record_success(peer_id)

            ack = create_heartbeat_ack(
                self.sender_id,
                message["request_id"]
            )

            if self.transport is not None:
                self.transport.sendto(
                    encode_heartbeat_message(ack),
                    addr
                )

            print(f"Heartbeat received from {peer_id}; ACK sent.")

        elif message["type"] == "HEARTBEAT_ACK":

            self._prune_pending_requests()

            request_id = message["request_id"]
            pending = self.pending_requests.pop(request_id, None)

            if pending is None or pending[0] != peer_id:
                print(f"Ignored unmatched heartbeat ACK from {peer_id}.")
                return

            self.add_peer(peer_id, addr[0], addr[1])
            self.health_monitor.record_success(peer_id)

            print(f"Heartbeat ACK received from {peer_id}.")

    def check_peer_states(self):
        """Detect state transitions and notify when a peer becomes OFFLINE."""

        states = self.health_monitor.get_all_states()

        for peer_id, state in states.items():

            previous_state = self.reported_states.get(peer_id)

            if previous_state != state:
                print(f"Peer {peer_id}: {state}")
                self.reported_states[peer_id] = state

                if state == "OFFLINE" and self.on_peer_offline is not None:
                    try:
                        self.on_peer_offline(peer_id)
                    except Exception as error:
                        print(
                            f"Offline callback error for {peer_id}: {error}"
                        )

    def remove_peer(self, peer_id):
        self.peers.pop(peer_id, None)
        self.health_monitor.remove_peer(peer_id)
        self.reported_states.pop(peer_id, None)

        for request_id, pending in list(self.pending_requests.items()):
            if pending[0] == peer_id:
                del self.pending_requests[request_id]
