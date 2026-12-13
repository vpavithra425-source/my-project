import time

HEARTBEAT_TIMEOUT = 10


class HeartbeatManager:

    def __init__(self):
        self.last_seen = {}

    def update_heartbeat(self, node_id):
        self.last_seen[node_id] = time.monotonic()

    def is_alive(self, node_id):
        last_seen = self.last_seen.get(node_id)

        if last_seen is None:
            return False

        return time.monotonic() - last_seen <= HEARTBEAT_TIMEOUT

    def remove_peer(self, node_id):
        self.last_seen.pop(node_id, None)