MeshWeaver – Zero-Dependency P2P Async Task Broker

1. Project Overview

MeshWeaver is a 100% Python-based decentralized Peer-to-Peer (P2P) asynchronous task broker.

It allows multiple Python nodes (computers) to communicate directly, share tasks, and execute Python functions remotely without depending on a centralized message broker such as Redis or RabbitMQ.

The project uses asynchronous networking, Kademlia Distributed Hash Table (DHT), Cloudpickle, CPU/RAM monitoring, and the Gossip Protocol to build a decentralized task-sharing network.

The main goal is to distribute tasks efficiently among available peer nodes and improve reliability without requiring a central server.

2. Project Objectives

- Build a decentralized Peer-to-Peer network.
- Enable asynchronous communication between Python nodes.
- Discover peers dynamically using Kademlia DHT.
- Serialize and transfer Python functions between nodes.
- Execute tasks remotely and return results.
- Monitor CPU and RAM usage of peer nodes.
- Share resource information using the Gossip Protocol.
- Support efficient task distribution and fault tolerance.

3. System Architecture

MeshWeaver consists of four major modules that work together.

Architecture Components

1. Task Manager
   
   - Accepts tasks from users or applications.
   - Coordinates different modules.
   - Manages task submission and returned results.

2. Networking Module
   
   - Uses asyncio and sockets for asynchronous communication.
   - Supports UDP-based peer communication.
   - Implements PING/PONG and peer discovery.

3. Serialization and Resource Monitoring
   
   - Uses Cloudpickle to serialize Python functions and arguments.
   - Deserializes received task data.
   - Uses psutil to monitor CPU and RAM usage.

4. Task Execution and Gossip Module
   
   - Executes received tasks remotely.
   - Handles execution errors.
   - Returns results to the original node.
   - Shares CPU/RAM information with neighboring peers every 5 seconds.

Architecture Flow

             USER / APPLICATION
                     |
                     v
                TASK MANAGER
                     |
                     v
             CLOUDPICKLE
          (Task Serialization)
                     |
                     v
             NETWORKING MODULE
              (Asyncio + UDP)
                     |
                     v
             PEER DISCOVERY
               (Kademlia DHT)
                     |
                     v
               REMOTE PEER
                     |
                     v
              TASK EXECUTION
                     |
                     v
              RESULT / ERROR
                     |
                     v
              ORIGINAL NODE

Resource Monitoring and Gossip:

       PEER NODE 1
            |
       CPU / RAM
            |
       GOSSIP PROTOCOL
            |
       PEER NODE 2
            |
       CPU / RAM
            |
       PEER NODE 3

4. How the System Works

1. Task Submission: A user submits a Python task to a node.
2. Serialization: Cloudpickle packages the Python function and its arguments.
3. Peer Discovery: Kademlia DHT helps identify available peer nodes.
4. Task Transmission: Async networking sends the serialized task to the selected peer.
5. Remote Execution: The receiving node reconstructs and executes the function.
6. Result Transmission: The execution result or error is sent back to the original node.

5. Technologies Used

Technology| Purpose
Python 3.12| Main programming language
asyncio| Asynchronous programming
Sockets / UDP| Communication between peer nodes
Kademlia DHT| Distributed peer discovery
Cloudpickle| Python function serialization
psutil| CPU and RAM monitoring
Gossip Protocol| Sharing resource information

6. Main Project Tasks / Modules

Task 1 – Asynchronous Networking

- Build UDP server and client communication.
- Enable communication between Python instances.
- Implement PING/PONG messages.
- Support peer-to-peer communication.

Task 2 – Distributed Hash Table (DHT)

- Implement Kademlia-based peer discovery.
- Allow nodes to join the network dynamically.
- Maintain peer information.
- Support finding other nodes in the network.

Task 3 – Task Serialization and Resource Monitoring

- Serialize Python functions and arguments using Cloudpickle.
- Deserialize received task information.
- Monitor CPU and RAM usage using psutil.
- Provide resource information to the Gossip module.

Task 4 – Remote Task Execution and Gossip Protocol

- Receive and execute serialized Python tasks.
- Handle task execution errors.
- Return results to the submitting node.
- Exchange CPU/RAM information with neighboring peers every 5 seconds.

7. Team Work Distribution

The project work is divided among four members.

Member 1 – Team Leader / Task Manager

Responsibilities:

- Create the project structure.
- Define task submission flow and message format.
- Coordinate networking, serialization, and execution modules.
- Integrate different modules.
- Coordinate Kademlia DHT integration.
- Integrate resource monitoring and Gossip.
- Test the complete application.

Deliverable: Main program that accepts tasks, coordinates modules, and presents returned results.

Member 2 – Networking Developer

Responsibilities:

Week 1:

- Build UDP server/client using asyncio and sockets.
- Establish communication between two Python instances.
- Implement PING/PONG messages.

Week 2:

- Implement Kademlia peer discovery.
- Allow nodes to join dynamically.
- Maintain and update peer information.

Deliverable: Working peer communication and peer discovery functionality.

Member 3 – Serialization and Resource Monitoring Developer

Responsibilities:

Week 1:

- Implement Cloudpickle serialization.
- Serialize Python functions and arguments.
- Deserialize received task data.
- Test function reconstruction.

Week 2:

- Monitor CPU and RAM usage using psutil.
- Provide resource information to the Gossip module.

Deliverable: Function serialization/deserialization and resource monitoring.

Member 4 – Task Execution and Gossip Developer

Responsibilities:

Week 1:

- Receive serialized task data.
- Execute Python functions remotely.
- Handle execution errors.
- Return results to the submitting node.

Week 2:

- Implement the Gossip Protocol.
- Exchange CPU/RAM information with neighboring peers.
- Refresh resource information every 5 seconds.

Deliverable: Remote task execution and periodic resource-information sharing.

8. Week-wise Development Plan

Week| Networking / DHT| Task Execution / Reliability
Week 1| Async UDP server/client and PING/PONG communication| Cloudpickle serialization and remote execution
Week 2| Kademlia DHT and peer discovery| CPU/RAM monitoring and Gossip Protocol

9. Team Integration Workflow

All four modules work together to complete the task execution process.

1. Team Leader / Task Manager accepts the task.
2. Member 3 serializes the function using Cloudpickle.
3. Member 2 sends the serialized task to a peer.
4. Member 4 executes the task on the receiving node.
5. Member 2 sends the result back to the original node.
6. Team Leader integrates the response and verifies the complete workflow.

During Week 2, peer discovery, CPU/RAM monitoring, and Gossip information are integrated with task management.

10. Expected Outcomes

- Decentralized peer-to-peer task-sharing network.
- Asynchronous communication between Python nodes.
- Dynamic peer discovery using Kademlia DHT.
- Remote execution of Python functions.
- CPU and RAM resource monitoring.
- Periodic resource sharing through Gossip.
- Improved reliability and fault-tolerant task distribution.

11. Future Scope

- Intelligent task scheduling based on CPU load.
- Assign tasks to peers with lower CPU utilization.
- Detect failed nodes through heartbeat monitoring.
- Reassign tasks when an assigned peer becomes unavailable.
- Improve scalability and reliability of the distributed network.

12. Conclusion

MeshWeaver aims to provide a lightweight, decentralized, and zero-dependency peer-to-peer asynchronous task broker using Python.

By combining asynchronous networking, Kademlia DHT, Cloudpickle, resource monitoring, and the Gossip Protocol, the project enables multiple nodes to discover peers, exchange tasks, execute functions remotely, and share resource information without depending on a central message broker.
