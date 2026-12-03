# MeshWeaver – Zero-Dependency P2P Async Task Broker

## 1. Project Overview

MeshWeaver is a Python-based distributed task execution system designed to enable communication between multiple nodes, exchange system resource information, and support reliable task execution.

The project explores asynchronous programming, UDP communication, peer discovery, resource monitoring, and fault tolerance.

## 2. Key Features

- **Task Execution:** Executes Python tasks through client-server communication.
- **Asynchronous Processing:** Uses asyncio.Queue and multiple workers for task processing.
- **UDP Communication:** Enables communication between clients and servers using UDP.
- **Task Serialization:** Uses Cloudpickle to serialize and transfer Python tasks.
- **Gossip Protocol:** Exchanges CPU and RAM information between peers every five seconds.
- **Fault Tolerance:** Initial design for heartbeat monitoring and peer failure detection.

## 3. Project Structure

```text
MeshWeaver/
├── client.py
├── server.py
├── main.py
├── gossip.py
├── test_gossip.py
└── FAULT_TOLERANCE_DESIGN.md
```

## 4. Technologies Used

- Python
- Asyncio
- UDP Networking
- Cloudpickle
- JSON
- Windows API (ctypes) for CPU Monitoring
- Git and GitHub
- Unittest

## 5. How to Run

Run commands from the repository root directory.

### Start the Task Server

```bash
python project/MeshWeaver/server.py
```

### Run the Gossip Protocol

```bash
python project/MeshWeaver/gossip.py --help
```

Use the available command-line arguments to configure the peer port and peer addresses.

## 6. Testing

The project includes automated tests for the Gossip Protocol.

Testing covers:
- Peer communication.
- CPU and RAM information exchange.
- Task execution and response handling.
- Error handling.
- Gossip Protocol unit tests.

Run Gossip tests using:

```bash
python -m unittest project.MeshWeaver.test_gossip
```

## 7. Development Status

| Module | Status |
|---|---|
| Python Task Broker | Implemented |
| Asynchronous Task Processing | Implemented |
| UDP Client-Server Communication | Implemented |
| Gossip Protocol | Implemented and tested |
| CPU/RAM Information Sharing | Implemented |
| Fault Tolerance Design | Completed |
| Heartbeat Implementation | Pending |
| Task Failure and Rerouting Integration | Pending |

## 8. Team Responsibilities

- **Member 1:** Task Routing
- **Member 2:** Fault Tolerance
- **Member 3:** Security
- **Member 4:** CLI Dashboard

## 9. Future Improvements

- Implement heartbeat-based peer monitoring.
- Detect offline nodes reliably.
- Integrate failed-task handling and rerouting.
- Implement secure task communication.
- Develop a CLI dashboard for monitoring mesh topology and task execution.

## 10. Repository

Source code and project documentation are maintained using Git and GitHub.
