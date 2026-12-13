import asyncio

from broker.queue import TaskQueue
from network.peer import PeerNode
from network.dht import DHTNode
from network.router import TaskRouter
from network.monitoring.resources import get_resource_usage


def add_numbers(a, b):
    return a + b


async def queue_worker(task_queue, peer):

    while True:
        host, port, function, args, kwargs = (
            await task_queue.get_task()
        )

        try:
            result = await peer.send_task(
                host, port, function, *args, **kwargs
            )

            print("Queue task result:", result)

        except Exception as error:
            print("Queue task failed:", error)

        finally:
            task_queue.task_done()


async def main():

    node1 = PeerNode()
    node2 = PeerNode()
    node3 = PeerNode()

    dht1 = DHTNode("127.0.0.1", 5000)
    dht2 = DHTNode("127.0.0.1", 5001)

    worker = None

    try:
        # 1. Start Peer Nodes
        addr1 = await node1.start()
        addr2 = await node2.start()
        addr3 = await node3.start()

        print("\nPeer network started!")

        # 2. PING / PONG
        node1.ping(*addr2)
        node1.ping(*addr3)

        await asyncio.sleep(1)

        # 3. Start DHT Nodes
        await dht1.start()
        await dht2.start()

        # 4. DHT JOIN
        await dht2.join_network("127.0.0.1", 5000)

        await asyncio.sleep(1)

        # 5. Iterative FIND_NODE
        await dht2.find_node(dht1.node_id)

        await asyncio.sleep(1)

        # 6. Resource Monitoring
        usage1 = get_resource_usage()
        usage2 = get_resource_usage()
        usage3 = get_resource_usage()

        print("\nResource Monitoring:")
        print("Node 1 CPU:", usage1["cpu"], "%")
        print("Node 2 CPU:", usage2["cpu"], "%")
        print("Node 3 CPU:", usage3["cpu"], "%")

        # 7. Gossip Protocol
        node2.send_gossip(
            addr1[0],
            addr1[1],
            usage2["cpu"],
            usage2["ram"]
        )

        node3.send_gossip(
            addr1[0],
            addr1[1],
            usage3["cpu"],
            usage3["ram"]
        )

        await asyncio.sleep(1)

        # 8. CPU-Based Task Routing
        router = TaskRouter()

        for address, resources in node1.peer_resources.items():
            router.update_peer(
                address[0],
                address[1],
                resources["cpu"]
            )

        selected_peer = router.select_peer()

        print("\nTask Routing:")
        print("Available peers:", router.peers)
        print("Selected peer:", selected_peer)
        print(
            "Selected peer CPU:",
            router.peers[selected_peer],
            "%"
        )

        # 9. Task Queue and Remote Task Execution
        task_queue = TaskQueue()

        worker = asyncio.create_task(
            queue_worker(task_queue, node1)
        )

        await task_queue.add_task(
            (
                selected_peer[0],
                selected_peer[1],
                add_numbers,
                (10, 20),
                {}
            )
        )

        await task_queue.wait_until_empty()

        print("\nQueue processing completed!")

        worker.cancel()

        await asyncio.gather(
            worker,
            return_exceptions=True
        )

        worker = None

        print("\nMeshWeaver integration test completed!")

    except Exception as error:
        print("\nIntegration error:", error)
        raise

    finally:
        if worker is not None:
            worker.cancel()

            await asyncio.gather(
                worker,
                return_exceptions=True
            )

        node1.close()
        node2.close()
        node3.close()

        if dht1.transport:
            dht1.transport.close()

        if dht2.transport:
            dht2.transport.close()


if __name__ == "__main__":
    asyncio.run(main())