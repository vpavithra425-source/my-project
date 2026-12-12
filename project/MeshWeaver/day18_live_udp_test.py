import asyncio
import time

from gossip import GossipNode


async def main():
    host = "127.0.0.1"
    port_a = 19001
    port_b = 19002

    node_a = GossipNode(host, port_a, [])
    node_b = GossipNode(host, port_b, [])

    transport_a = None
    transport_b = None

    try:
        loop = asyncio.get_running_loop()

        transport_a, _ = await loop.create_datagram_endpoint(
            lambda: node_a,
            local_addr=(host, port_a)
        )

        transport_b, _ = await loop.create_datagram_endpoint(
            lambda: node_b,
            local_addr=(host, port_b)
        )

        peer_a = {
            "peer_id": node_a.peer_id,
            "host": host,
            "port": port_a,
            "cpu_percent": 0.0,
            "used_ram_percent": 0.0,
            "timestamp": time.time(),
        }

        peer_b = {
            "peer_id": node_b.peer_id,
            "host": host,
            "port": port_b,
            "cpu_percent": 0.0,
            "used_ram_percent": 0.0,
            "timestamp": time.time(),
        }

        node_a.add_peer(peer_b)
        node_b.add_peer(peer_a)

        print("Both UDP nodes started.")
        print("Sending task: 12 + 8")

        node_a.task_network.send_task(
            node_a.known_peers[node_b.peer_id],
            "day18-live-udp-add",
            "add",
            [12, 8],
        )

        for _ in range(30):
            if "day18-live-udp-add" in node_a.task_results:
                break
            await asyncio.sleep(0.1)

        result = node_a.task_results.get("day18-live-udp-add")

        if result is None:
            raise RuntimeError("No task result received over UDP.")

        print("Received result:", result)

        assert result["status"] == "success", result
        assert result["result"] == 20, result

        print("LIVE UDP TEST PASSED")

    finally:
        if transport_a is not None:
            transport_a.close()
        if transport_b is not None:
            transport_b.close()


asyncio.run(main())
