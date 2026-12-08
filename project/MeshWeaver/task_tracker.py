class TaskTracker:
    """Track task ownership, execution status and safe retry eligibility."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

    def __init__(self):
        self.tasks = {}

    def register_task(self, task_id, peer_id, idempotent=False, max_retries=1):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be a non-empty string.")

        if not isinstance(peer_id, str) or not peer_id.strip():
            raise ValueError("peer_id must be a non-empty string.")

        if task_id in self.tasks:
            raise ValueError("Task ID already exists.")

        if not isinstance(idempotent, bool):
            raise ValueError("idempotent must be a boolean.")

        if isinstance(max_retries, bool) or not isinstance(max_retries, int):
            raise ValueError("max_retries must be an integer.")

        if max_retries < 0:
            raise ValueError("max_retries cannot be negative.")

        self.tasks[task_id] = {
            "task_id": task_id,
            "peer_id": peer_id,
            "status": self.PENDING,
            "idempotent": idempotent,
            "retry_count": 0,
            "max_retries": max_retries,
            "failure_reason": None,
        }

    def get_task(self, task_id):
        if task_id not in self.tasks:
            raise KeyError(f"Unknown task: {task_id}")

        return self.tasks[task_id].copy()

    def get_unfinished_tasks(self, peer_id):
        return [
            task.copy()
            for task in self.tasks.values()
            if task["peer_id"] == peer_id
            and task["status"] in (self.PENDING, self.RUNNING)
        ]

    def claim_task(self, task_id, peer_id):
        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Unknown task: {task_id}")

        if task["status"] != self.PENDING:
            return False

        if task["peer_id"] != peer_id:
            return False

        task["status"] = self.RUNNING
        return True

    def mark_completed(self, task_id):
        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Unknown task: {task_id}")

        if task["status"] != self.RUNNING:
            return False

        task["status"] = self.COMPLETED
        task["failure_reason"] = None
        return True

    def mark_failed(self, task_id, reason):
        """Mark a running task as failed after an execution error."""

        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Unknown task: {task_id}")

        if task["status"] != self.RUNNING:
            return False

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Failure reason must be a non-empty string.")

        task["status"] = self.FAILED
        task["failure_reason"] = reason
        return True

    def handle_peer_offline(self, peer_id):
        """Mark unfinished tasks on an offline peer as failed."""

        affected_tasks = []

        for task in self.tasks.values():
            if (
                task["peer_id"] == peer_id
                and task["status"] in (self.PENDING, self.RUNNING)
            ):
                task["status"] = self.FAILED
                task["failure_reason"] = "Assigned peer went OFFLINE."

                retry_eligible = (
                    task["idempotent"]
                    and task["retry_count"] < task["max_retries"]
                )

                affected_tasks.append({
                    "task_id": task["task_id"],
                    "peer_id": peer_id,
                    "status": task["status"],
                    "retry_eligible": retry_eligible,
                })

        return affected_tasks

    def request_retry(self, task_id):
        """Prepare an eligible failed task for reassignment."""

        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Unknown task: {task_id}")

        if task["status"] != self.FAILED:
            return False

        if not task["idempotent"]:
            return False

        if task["retry_count"] >= task["max_retries"]:
            return False

        task["retry_count"] += 1
        task["status"] = self.PENDING
        task["peer_id"] = None
        task["failure_reason"] = None

        return True

    def assign_task(self, task_id, peer_id):
        """Assign a pending task to a selected peer."""

        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Unknown task: {task_id}")

        if not isinstance(peer_id, str) or not peer_id.strip():
            raise ValueError("peer_id must be a non-empty string.")

        if task["status"] != self.PENDING or task["peer_id"] is not None:
            return False

        task["peer_id"] = peer_id
        return True
