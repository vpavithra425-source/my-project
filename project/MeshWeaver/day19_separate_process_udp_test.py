"""Verify task execution between two separate MeshWeaver processes."""

import asyncio
import multiprocessing
import time

from gossip import GossipNode
from task_tracker import TaskTracker

HOST = "127.0.0.1"
COORDINATOR_PORT = 19101
WORKER_PORT = 19102
TASK_ID = "day19-separate-process-add"


def make_peer(peer_id, host, port, cpu_percent):
    return {
        "peer_id": peer_id,
        "host": host,
        "port": port,
        "cpu_percent": cpu_percent,
        "total_ram_mb": 8192.0,
        "available_ram_mb": 4096.0,
        "used_ram_percent": 50.0,
        "timestamp": time.time(),
    }


async def worker_main(ready_queue):
    node = GossipNode(HOST, WORKER_PORT, [])
    coordinator = make_peer(
        f"{HOST}:{COORDINATOR_PORT}", HOST, COORDINATOR_PORT, 5.0
    )
    node.add_peer(coordinator)

    loop = asyncio.get_running_loop()
    transport = None

    try:
        transport, _ = await loop.create_datagram_endpoint(
            lambda: node,
            local_addr=(HOST, WORKER_PORT),
        )
        ready_queue.put(("ready", node.peer_id))
        print("WORKER_READY", node.peer_id, flush=True)
        await asyncio.sleep(15)
    except Exception as error:
        ready_queue.put(("error", repr(error)))
        raise
    finally:
        if transport is not None:
            transport.close()


def worker_process_entry(ready_queue):
    asyncio.run(worker_main(ready_queue))


async def coordinator_main():
    context = multiprocessing.get_context("spawn")
    ready_queue = context.Queue()

    worker = context.Process(
        target=worker_process_entry,
        args=(ready_queue,),
        name="MeshWeaver-UDP-Worker",
    )
    worker.start()

    node = GossipNode(HOST, COORDINATOR_PORT, [])
    worker_peer = make_peer(
        f"{HOST}:{WORKER_PORT}", HOST, WORKER_PORT, 10.0
    )
    node.add_peer(worker_peer)
    node.heartbeat_manager.health_monitor.record_success(
        worker_peer["peer_id"]
    )

    loop = asyncio.get_running_loop()
    transport = None

    try:
        status, detail = await asyncio.to_thread(
            ready_queue.get, True, 10
        )
        if status != "ready":
            raise RuntimeError(f"Worker startup failed: {detail}")

        transport, _ = await loop.create_datagram_endpoint(
            lambda: node,
            local_addr=(HOST, COORDINATOR_PORT),
        )

        print("Coordinator and worker are separate OS processes.")
        print("Submitting task: 12 + 8")

        assignment = node.submit_task(
            TASK_ID, "add", [12, 8], idempotent=True
        )
        if assignment is None:
            raise RuntimeError("Task router did not assign the task.")

        deadline = loop.time() + 8
        result = None

        while loop.time() < deadline:
            result = node.task_results.get(TASK_ID)
            if result is not None:
                break
            await asyncio.sleep(0.05)

        if result is None:
            raise RuntimeError("No task result received.")

        print("Received result:", result)

        assert result["status"] == "success", result
        assert result["result"] == 20, result
        assert (
            node.task_tracker.get_task(TASK_ID)["status"]
            == TaskTracker.COMPLETED
        )

        print("SEPARATE-PROCESS UDP TEST PASSED")

    finally:
        if transport is not None:
            transport.close()

        worker.join(timeout=2)
        if worker.is_alive():
            worker.terminate()
            worker.join(timeout=2)

        ready_queue.close()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    asyncio.run(coordinator_main())
