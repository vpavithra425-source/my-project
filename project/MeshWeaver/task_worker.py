
"""Safe task execution and duplicate-request protection."""

from json_task_protocol import (
    decode_task_request,
    encode_task_result,
    execute_operation,
)


class TaskWorker:
    """Execute validated tasks and cache results for duplicate requests."""

    def __init__(self, worker_id):
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be a non-empty string.")

        self.worker_id = worker_id
        self.result_cache = {}

    def handle_request(self, data):
        """Validate, execute and return a task result."""

        request = decode_task_request(data)

        task_id = request["task_id"]
        sender_id = request["sender_id"]

        # A task ID belongs to its sender.
        cache_key = (sender_id, task_id)

        # Return the previous result without executing again.
        if cache_key in self.result_cache:
            return self.result_cache[cache_key]

        try:
            result = execute_operation(
                request["operation"],
                request["arguments"],
            )

            response = encode_task_result(
                task_id,
                self.worker_id,
                "success",
                result,
            )

        except (ValueError, ZeroDivisionError) as error:
            response = encode_task_result(
                task_id,
                self.worker_id,
                "error",
                str(error),
            )

        self.result_cache[cache_key] = response
        return response
