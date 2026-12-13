import argparse
import asyncio
import ctypes
import json
import math
import time
from ctypes import wintypes

from heartbeat_manager import HeartbeatManager
from task_tracker import TaskTracker
from task_router import TaskRouter
from task_network import TaskNetwork


GOSSIP_INTERVAL = 5
PEER_TIMEOUT = 15
MAX_PEERS = 50
MAX_MESSAGE_SIZE = 65507


# ==========================================
# CPU MONITORING USING WINDOWS API
# ==========================================

class FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD),
    ]


class CPUMonitor:

    def __init__(self):
        self.kernel32 = ctypes.WinDLL("kernel32")

        self.get_system_times = self.kernel32.GetSystemTimes
        self.get_system_times.argtypes = [
            ctypes.POINTER(FILETIME),
            ctypes.POINTER(FILETIME),
            ctypes.POINTER(FILETIME),
        ]
        self.get_system_times.restype = wintypes.BOOL

        self.previous_times = None

    def get_times(self):
        idle = FILETIME()
        kernel = FILETIME()
        user = FILETIME()

        success = self.get_system_times(
            ctypes.byref(idle),
            ctypes.byref(kernel),
            ctypes.byref(user)
        )

        if not success:
            raise ctypes.WinError(ctypes.get_last_error())

        def convert(value):
            return (
                (value.dwHighDateTime << 32)
                | value.dwLowDateTime
            )

        return (
            convert(idle),
            convert(kernel),
            convert(user)
        )

    def get_cpu_usage(self):
        current = self.get_times()

        if self.previous_times is None:
            self.previous_times = current
            return None

        old_idle, old_kernel, old_user = self.previous_times
        new_idle, new_kernel, new_user = current

        self.previous_times = current

        idle_delta = new_idle - old_idle

        total_delta = (
            (new_kernel - old_kernel)
            + (new_user - old_user)
        )

        if total_delta <= 0:
            return None

        usage = (
            (total_delta - idle_delta) / total_delta
        ) * 100

        return round(max(0, min(100, usage)), 2)


# ==========================================
# RAM MONITORING USING WINDOWS API
# ==========================================

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_ram_information():
    memory = MEMORYSTATUSEX()
    memory.dwLength = ctypes.sizeof(memory)

    kernel32 = ctypes.WinDLL("kernel32")

    get_memory_status = kernel32.GlobalMemoryStatusEx
    get_memory_status.argtypes = [
        ctypes.POINTER(MEMORYSTATUSEX)
    ]
    get_memory_status.restype = wintypes.BOOL

    success = get_memory_status(ctypes.byref(memory))

    if not success:
        raise ctypes.WinError(ctypes.get_last_error())

    mb = 1024 * 1024

    return {
        "total_ram_mb": round(memory.ullTotalPhys / mb, 2),
        "available_ram_mb": round(memory.ullAvailPhys / mb, 2),
        "used_ram_percent": memory.dwMemoryLoad
    }


# ==========================================
# PEER INFORMATION VALIDATION
# ==========================================

def is_valid_number(value, minimum, maximum):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and minimum <= value <= maximum
    )


def validate_peer(peer):
    if not isinstance(peer, dict):
        return False

    peer_id = peer.get("peer_id")
    host = peer.get("host")
    port = peer.get("port")

    if not isinstance(peer_id, str) or not peer_id:
        return False

    if len(peer_id) > 255:
        return False

    if not isinstance(host, str) or not host:
        return False

    if len(host) > 253:
        return False

    if not isinstance(port, int) or isinstance(port, bool):
        return False

    if not 1 <= port <= 65535:
        return False

    if peer_id != f"{host}:{port}":
        return False

    cpu = peer.get("cpu_percent")

    if cpu is not None and not is_valid_number(cpu, 0, 100):
        return False

    total_ram = peer.get("total_ram_mb")
    available_ram = peer.get("available_ram_mb")
    used_ram = peer.get("used_ram_percent")

    if not is_valid_number(total_ram, 0, float("inf")):
        return False

    if not is_valid_number(available_ram, 0, float("inf")):
        return False

    if available_ram > total_ram:
        return False

    if not is_valid_number(used_ram, 0, 100):
        return False

    timestamp = peer.get("timestamp")

    if not is_valid_number(timestamp, 0, float("inf")):
        return False

    return True


# ==========================================
# GOSSIP NODE WITH TASK DISPATCH INTEGRATION
# ==========================================

class GossipNode(asyncio.DatagramProtocol):

    def __init__(self, host, port, seed_peers):
        self.host = host
        self.port = port
        self.peer_id = f"{host}:{port}"

        self.seed_peers = seed_peers
        self.known_peers = {}

        self.transport = None
        self.cpu_monitor = CPUMonitor()

        self.cpu_percent = None
        self.ram_information = {}

        # Track task ownership, execution and offline notifications.
        self.task_tracker = TaskTracker()
        self.offline_task_events = []

        # Keep the original request so an eligible task can be retried.
        self.task_payloads = {}
        self.task_results = {}

        # Task messages share the existing Gossip UDP endpoint.
        self.task_network = TaskNetwork(
            self.peer_id,
            peer_validator=self._validate_task_sender,
            on_task_result=self._handle_task_result
        )

        # Heartbeats reuse this node's existing UDP transport.
        self.heartbeat_manager = HeartbeatManager(
            self.peer_id,
            on_peer_offline=self.handle_peer_offline
        )

        # Route tasks to healthy peers using their reported CPU usage.
        self.task_router = TaskRouter(
            task_tracker=self.task_tracker,
            peer_provider=lambda: self.known_peers,
            health_provider=self.heartbeat_manager.health_monitor.get_all_states
        )

        # Register seed peers for heartbeat monitoring.
        for peer in self.seed_peers:
            peer_id = f"{peer['host']}:{peer['port']}"

            self.heartbeat_manager.add_peer(
                peer_id,
                peer["host"],
                peer["port"]
            )

    def _validate_task_sender(self, sender_id, addr):
        """Accept task messages only from a registered peer address."""

        if (
            not isinstance(addr, tuple)
            or len(addr) < 2
            or not isinstance(addr[0], str)
            or not isinstance(addr[1], int)
            or isinstance(addr[1], bool)
        ):
            return False

        peer = self.known_peers.get(sender_id)

        if not isinstance(peer, dict):
            return False

        return (
            peer.get("peer_id") == sender_id
            and peer.get("host") == addr[0]
            and peer.get("port") == addr[1]
            and sender_id == f"{addr[0]}:{addr[1]}"
        )

    def submit_task(
        self,
        task_id,
        operation,
        arguments,
        idempotent=False,
        max_retries=1
    ):
        """Register and dispatch a task to the healthiest available peer."""

        if self.transport is None:
            raise RuntimeError("UDP transport is not configured.")

        assignment = self.task_router.route_task(
            task_id,
            idempotent=idempotent,
            max_retries=max_retries
        )

        if assignment is None:
            return None

        peer_id = assignment["peer_id"]
        peer = self.known_peers.get(peer_id)

        if peer is None:
            task = self.task_tracker.get_task(task_id)
            if task["status"] == TaskTracker.PENDING:
                self.task_tracker.mark_failed(
                    task_id,
                    "Selected peer is no longer known."
                )
            return None

        self.task_payloads[task_id] = {
            "operation": operation,
            "arguments": list(arguments) if isinstance(arguments, list) else arguments,
        }

        if not self.task_tracker.claim_task(task_id, peer_id):
            self.task_payloads.pop(task_id, None)
            raise RuntimeError("Task could not be claimed for execution.")

        try:
            self.task_network.send_task(
                peer,
                task_id,
                operation,
                arguments
            )
        except (OSError, ValueError, RuntimeError) as error:
            self.task_tracker.mark_failed(
                task_id,
                f"Task dispatch failed: {error}"
            )
            self.task_network.pending_tasks.pop(task_id, None)
            raise

        return assignment

    def _handle_task_result(self, result):
        """Store worker results and update the tracked task state."""

        task_id = result["task_id"]
        self.task_results[task_id] = result

        if task_id not in self.task_tracker.tasks:
            return

        task = self.task_tracker.get_task(task_id)

        # Ignore results for tasks that are no longer running.
        if task["status"] != TaskTracker.RUNNING:
            return

        if result["status"] == "success":
            self.task_tracker.mark_completed(task_id)
        else:
            self.task_tracker.mark_failed(
                task_id,
                str(result["result"])
            )

    def _redispatch_reassigned_task(self, routing_result):
        """Send an idempotent reassigned task to its replacement peer."""

        task_id = routing_result["task_id"]
        new_peer_id = routing_result["new_peer"]
        payload = self.task_payloads.get(task_id)
        peer = self.known_peers.get(new_peer_id)

        if payload is None or peer is None:
            print(
                f"Task {task_id} was reassigned in tracking, but "
                "its saved request or replacement peer is unavailable."
            )
            return False

        if not self.task_tracker.claim_task(task_id, new_peer_id):
            print(f"Task {task_id} could not be claimed by {new_peer_id}.")
            return False

        try:
            self.task_network.send_task(
                peer,
                task_id,
                payload["operation"],
                payload["arguments"]
            )
        except (OSError, ValueError, RuntimeError) as error:
            self.task_network.pending_tasks.pop(task_id, None)
            self.task_tracker.mark_failed(
                task_id,
                f"Retry dispatch failed: {error}"
            )
            print(f"Task {task_id} retry dispatch failed: {error}")
            return False

        print(
            f"Task {task_id} retry dispatched to {new_peer_id}."
        )
        return True

    def handle_peer_offline(self, peer_id):
        """Handle failed tasks and dispatch safe retries after reassignment."""

        routing_results = self.task_router.handle_peer_offline(peer_id)
        affected_tasks = self.task_router.last_offline_events

        self.offline_task_events.extend(affected_tasks)

        for result in routing_results:
            if result["status"] == "REASSIGNED":
                self._redispatch_reassigned_task(result)
                print(
                    f"Task {result['task_id']} reassigned "
                    f"from {peer_id} to {result['new_peer']}."
                )
            elif result["retry_eligible"]:
                print(
                    f"Task {result['task_id']} failed on {peer_id}; "
                    "retry is pending because no healthy replacement "
                    "peer is available."
                )
            else:
                print(
                    f"Task {result['task_id']} failed on {peer_id}; "
                    "automatic retry is not permitted."
                )

        return affected_tasks

    def connection_made(self, transport):
        self.transport = transport

        # Give the existing UDP transport to the heartbeat manager.
        self.heartbeat_manager.set_transport(transport)
        self.task_network.set_transport(transport)

        print("\nMeshWeaver Gossip Node Started")
        print(f"Node ID: {self.peer_id}")
        print(f"Listening on: {self.host}:{self.port}")
        print(f"Gossip interval: {GOSSIP_INTERVAL} seconds")
        print("Heartbeat interval: 5 seconds")
        print("SUSPECT timeout: 10 seconds")
        print("OFFLINE timeout: 20 seconds")
        print(f"Maximum known peers: {MAX_PEERS}")

        asyncio.create_task(self.gossip_loop())

    def get_local_information(self):
        return {
            "peer_id": self.peer_id,
            "host": self.host,
            "port": self.port,
            "cpu_percent": self.cpu_percent,
            **self.ram_information,
            "timestamp": time.time()
        }

    def add_peer(self, peer):
        peer_id = peer["peer_id"]

        if peer_id == self.peer_id:
            return

        if peer_id not in self.known_peers:
            if len(self.known_peers) >= MAX_PEERS:
                print("Peer limit reached. Ignoring new peer.")
                return

        self.known_peers[peer_id] = {
            **peer,
            "last_seen": time.time()
        }

        # Register discovered peer with heartbeat manager.
        self.heartbeat_manager.add_peer(
            peer_id,
            peer["host"],
            peer["port"]
        )

    def datagram_received(self, data, addr):

        if len(data) > MAX_MESSAGE_SIZE:
            print("Rejected oversized UDP message.")
            return

        try:
            message = json.loads(data.decode("utf-8"))

            if not isinstance(message, dict):
                return

            message_type = message.get("type")

            # Handle heartbeat messages on the same Gossip endpoint.
            if message_type in ("HEARTBEAT", "HEARTBEAT_ACK"):
                self.heartbeat_manager.handle_message(data, addr)

            # Handle task requests and results on the same UDP endpoint.
            if message_type in ("TASK_REQUEST", "TASK_RESULT"):
                self.task_network.handle_datagram(data, addr)
                return

            # Existing Gossip protocol continues using JSON.
            if message_type != "gossip":
                return

            sender = message.get("sender")

            if not validate_peer(sender):
                print("Rejected invalid sender information.")
                return

            # Verify that the sender's port matches the actual UDP source port.
            if sender["port"] != addr[1]:
                print("Rejected sender with mismatched port.")
                return

            if sender["peer_id"] == self.peer_id:
                return

            self.add_peer(sender)

            print(f"\nGossip received from: {sender['peer_id']}")

            peer_list = message.get("peers", [])

            if not isinstance(peer_list, list):
                return

            if len(peer_list) > MAX_PEERS:
                print("Rejected oversized peer list.")
                return

            for peer in peer_list:

                if not validate_peer(peer):
                    print("Ignored invalid peer information.")
                    continue

                if peer["peer_id"] == self.peer_id:
                    continue

                self.add_peer(peer)

                print(
                    f"Peer: {peer['peer_id']} | "
                    f"CPU: {peer['cpu_percent']}% | "
                    f"RAM: {peer['used_ram_percent']}%"
                )

        except (
            ValueError,
            UnicodeDecodeError,
            TypeError,
            RecursionError
        ) as error:
            print(f"Invalid UDP message: {error}")

    def remove_stale_peers(self):
        current_time = time.time()

        stale_peers = [
            peer_id
            for peer_id, peer in self.known_peers.items()
            if current_time - peer["last_seen"] > PEER_TIMEOUT
        ]

        for peer_id in stale_peers:
            del self.known_peers[peer_id]

            # Keep heartbeat tracking active to detect OFFLINE state
            # and allow the peer to recover later.
            print(f"Removed stale Gossip information: {peer_id}")

    async def gossip_loop(self):

        while True:

            try:
                self.remove_stale_peers()

                self.cpu_percent = (
                    self.cpu_monitor.get_cpu_usage()
                )

                self.ram_information = get_ram_information()

                local_information = self.get_local_information()

                peer_list = [
                    local_information,
                    *self.known_peers.values()
                ]

                message = {
                    "type": "gossip",
                    "sender": local_information,
                    "peers": peer_list
                }

                encoded_message = json.dumps(message).encode("utf-8")

                destinations = {
                    (peer["host"], peer["port"])
                    for peer in self.seed_peers
                }

                for peer in self.known_peers.values():
                    destinations.add(
                        (peer["host"], peer["port"])
                    )

                destinations.discard((self.host, self.port))

                for destination in destinations:
                    self.transport.sendto(
                        encoded_message,
                        destination
                    )

                    print(
                        f"Gossip sent to "
                        f"{destination[0]}:{destination[1]}"
                    )

                # Send heartbeat requests using the same UDP endpoint.
                self.heartbeat_manager.send_heartbeats()

                # Check ALIVE, SUSPECT and OFFLINE transitions.
                self.heartbeat_manager.check_peer_states()

                print(
                    f"\n[{self.peer_id}] "
                    f"CPU: {self.cpu_percent}% | "
                    f"RAM Used: "
                    f"{self.ram_information['used_ram_percent']}%"
                )

                print(
                    f"Known peers: {len(self.known_peers)}"
                )

            except (OSError, ValueError, RuntimeError) as error:
                print(f"Gossip or heartbeat error: {error}")

            await asyncio.sleep(GOSSIP_INTERVAL)


# ==========================================
# START GOSSIP NODE
# ==========================================

async def main():

    parser = argparse.ArgumentParser(
        description="MeshWeaver Gossip Protocol"
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1"
    )

    parser.add_argument(
        "--port",
        type=int,
        required=True
    )

    parser.add_argument(
        "--peers",
        nargs="*",
        default=[]
    )

    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535.")

    seed_peers = []

    for peer in args.peers:

        try:
            peer_host, peer_port = peer.rsplit(":", 1)
            peer_port = int(peer_port)

            if (
                not peer_host
                or not 1 <= peer_port <= 65535
            ):
                raise ValueError

            seed_peers.append({
                "host": peer_host,
                "port": peer_port
            })

        except ValueError:
            parser.error(
                f"Invalid peer format: {peer}. "
                "Expected HOST:PORT."
            )

    loop = asyncio.get_running_loop()

    transport, protocol = await loop.create_datagram_endpoint(
        lambda: GossipNode(
            args.host,
            args.port,
            seed_peers
        ),
        local_addr=(args.host, args.port)
    )

    try:
        await asyncio.Future()

    finally:
        transport.close()


if __name__ == "__main__":
    asyncio.run(main())
