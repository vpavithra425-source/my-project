
"""Task routing and safe reassignment for MeshWeaver."""

import math


class TaskRouter:
    """Select healthy low-CPU peers and coordinate task tracking."""

    def __init__(self, task_tracker, peer_provider, health_provider):
        if task_tracker is None:
            raise ValueError("task_tracker is required.")

        if not callable(peer_provider):
            raise ValueError("peer_provider must be callable.")

        if not callable(health_provider):
            raise ValueError("health_provider must be callable.")

        self.task_tracker = task_tracker
        self.peer_provider = peer_provider
        self.health_provider = health_provider

        self.routing_events = []
        self.last_offline_events = []

    def get_eligible_peers(self, exclude_peer_ids=None):
        """Return ALIVE peers with valid CPU data, sorted by CPU usage."""

        excluded = set(exclude_peer_ids or [])
        peers = self.peer_provider()
        states = self.health_provider()

        eligible = []

        for peer_id, peer in peers.items():
            if peer_id in excluded:
                continue

            if states.get(peer_id) != "ALIVE":
                continue

            cpu = peer.get("cpu_percent")

            if (
                isinstance(cpu, bool)
                or not isinstance(cpu, (int, float))
                or not math.isfinite(cpu)
                or not 0 <= cpu <= 100
            ):
                continue

            eligible.append((cpu, peer_id))

        eligible.sort(key=lambda item: (item[0], item[1]))

        return [
            {"peer_id": peer_id, "cpu_percent": cpu}
            for cpu, peer_id in eligible
        ]

    def select_peer(self, exclude_peer_ids=None):
        """Select the ALIVE peer with the lowest reported CPU usage."""

        eligible = self.get_eligible_peers(exclude_peer_ids)

        if not eligible:
            return None

        return eligible[0]["peer_id"]

    def route_task(
        self,
        task_id,
        idempotent=False,
        max_retries=1
    ):
        """Register and assign a new task to the best available peer."""

        peer_id = self.select_peer()

        if peer_id is None:
            return None

        self.task_tracker.register_task(
            task_id,
            peer_id,
            idempotent=idempotent,
            max_retries=max_retries
        )

        event = {
            "task_id": task_id,
            "peer_id": peer_id,
            "action": "ASSIGNED"
        }

        self.routing_events.append(event)
        return event.copy()

    def handle_peer_offline(self, peer_id):
        """Fail unfinished tasks and safely reassign eligible tasks."""

        failed_tasks = self.task_tracker.handle_peer_offline(peer_id)
        self.last_offline_events = failed_tasks.copy()

        results = []

        for task in failed_tasks:
            result = {
                "task_id": task["task_id"],
                "failed_peer": peer_id,
                "retry_eligible": task["retry_eligible"],
                "new_peer": None,
                "status": "FAILED"
            }

            if task["retry_eligible"]:
                if self.task_tracker.request_retry(task["task_id"]):
                    new_peer = self.select_peer(
                        exclude_peer_ids={peer_id}
                    )

                    if new_peer is not None:
                        assigned = self.task_tracker.assign_task(
                            task["task_id"],
                            new_peer
                        )

                        if assigned:
                            result["new_peer"] = new_peer
                            result["status"] = "REASSIGNED"

            self.routing_events.append(result.copy())
            results.append(result)

        return results
