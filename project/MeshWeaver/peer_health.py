import math
import time


class PeerHealthMonitor:
    """Track peer health using configurable response-time thresholds."""

    def __init__(self, suspect_after, offline_after):

        if (
            isinstance(suspect_after, bool)
            or not isinstance(suspect_after, (int, float))
            or not math.isfinite(suspect_after)
            or suspect_after <= 0
        ):
            raise ValueError("suspect_after must be a positive number.")

        if (
            isinstance(offline_after, bool)
            or not isinstance(offline_after, (int, float))
            or not math.isfinite(offline_after)
            or offline_after <= suspect_after
        ):
            raise ValueError(
                "offline_after must be greater than suspect_after."
            )

        self.suspect_after = suspect_after
        self.offline_after = offline_after
        self.peers = {}

    def record_success(self, peer_id, timestamp=None):
        """Record a successful heartbeat response."""

        if not isinstance(peer_id, str) or not peer_id.strip():
            raise ValueError("peer_id must be a non-empty string.")

        if timestamp is None:
            timestamp = time.monotonic()

        if (
            isinstance(timestamp, bool)
            or not isinstance(timestamp, (int, float))
            or not math.isfinite(timestamp)
            or timestamp < 0
        ):
            raise ValueError("timestamp must be a valid non-negative number.")

        self.peers[peer_id] = timestamp

    def get_state(self, peer_id, now=None):
        """Return ALIVE, SUSPECT, or OFFLINE for a known peer."""

        if peer_id not in self.peers:
            raise KeyError(f"Unknown peer: {peer_id}")

        if now is None:
            now = time.monotonic()

        if (
            isinstance(now, bool)
            or not isinstance(now, (int, float))
            or not math.isfinite(now)
            or now < 0
        ):
            raise ValueError("now must be a valid non-negative number.")

        elapsed = now - self.peers[peer_id]

        if elapsed < 0:
            raise ValueError("now cannot be earlier than last success.")

        if elapsed >= self.offline_after:
            return "OFFLINE"

        if elapsed >= self.suspect_after:
            return "SUSPECT"

        return "ALIVE"

    def get_all_states(self, now=None):
        """Return the health state of every tracked peer."""

        return {
            peer_id: self.get_state(peer_id, now)
            for peer_id in self.peers
        }

    def remove_peer(self, peer_id):
        """Remove a peer from health tracking."""

        return self.peers.pop(peer_id, None) is not None
