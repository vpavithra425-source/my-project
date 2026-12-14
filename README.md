# MeshWeaver – Zero-Dependency P2P Async Task Broker

## 1. Project Overview

MeshWeaver is a Python-based Peer-to-Peer (P2P) distributed task execution system designed to distribute computational tasks among multiple nodes.

The system allows peers to communicate using UDP, exchange CPU and RAM information, monitor peer health, and execute tasks on available nodes.

MeshWeaver uses a Gossip Protocol for resource information sharing and a heartbeat mechanism for peer health monitoring. It also includes task tracking, peer selection, task dispatching, worker-side execution, and task result handling.

The primary objective is to build a lightweight distributed task broker that supports resource-aware task distribution and fault-tolerance mechanisms.

## 2. Project Objectives

- Enable communication between multiple peer nodes.
- Exchange CPU and RAM utilization information.
- Monitor peer availability using heartbeat messages.
- Detect potentially unavailable and offline peers.
- Select suitable peers for task execution.
- Distribute tasks using UDP communication.
- Track task status and execution results.
- Support reassignment of eligible idempotent tasks after peer failure.

## 3. Key Features

### 3.1 Peer-to-Peer Communication

- Uses UDP for communication between peers.
- Supports communication between coordinator and worker nodes.
- Uses structured messages for task requests and responses.

### 3.2 Gossip Protocol

- Exchanges peer information across the network.
- Shares CPU and RAM utilization information every 5 seconds.
- Validates incoming peer information.
- Maintains a maximum peer limit of 50.
- Applies message-size validation.

### 3.3 CPU and RAM Monitoring

- Collects system resource information.
- Shares resource utilization with other peers.
- Uses Windows API through Python `ctypes` for system monitoring where applicable.
- Helps identify peers with lower CPU utilization for task selection.

### 3.4 Heartbeat Mechanism

- Sends periodic heartbeat messages between peers.
- Uses UDP-based HEARTBEAT and ACK messages.
- Uses a heartbeat interval of 5 seconds.
- Validates sender IDs and request IDs.
- Helps identify peers that stop responding.

### 3.5 Peer Health Monitoring

The system maintains three peer health states:

| State | Description |
|---|---|
| ALIVE | Peer is responding normally. |
| SUSPECT | Peer has not responded within the configured suspect timeout. |
| OFFLINE | Peer has not responded within the configured offline timeout. |

Configured health monitoring thresholds:

- Heartbeat interval: 5 seconds
- Suspect timeout: 10 seconds
- Offline timeout: 20 seconds

### 3.6 Task Tracking

The TaskTracker module manages task lifecycle information.

It supports:

- Tracking task status.
- Recording assigned peer information.
- Maintaining retry counts and retry limits.
- Recording task failure reasons.
- Checking whether a task is eligible for retry.
- Preventing invalid task state transitions.

### 3.7 Task Routing

The TaskRouter module selects a suitable peer for task execution.

- Selects an eligible ALIVE peer.
- Prefers the peer with the lowest valid CPU utilization.
- Excludes SUSPECT and OFFLINE peers.
- Ignores invalid CPU values.
- Supports reassignment of eligible idempotent tasks.

### 3.8 JSON Task Communication Protocol

- Uses JSON-based task request and result messages.
- Validates incoming task information.
- Supports an allowlist of arithmetic operations.
- Validates task arguments.
- Checks sender identity and network address.
- Rejects invalid or unsolicited task results.

### 3.9 Task Dispatch and Worker Execution

- Provides task submission through `GossipNode.submit_task()`.
- Registers and claims tasks before dispatch.
- Sends task requests to selected worker peers through UDP.
- Executes supported operations on worker nodes.
- Returns task results to the coordinator.
- Tracks successful and failed task results.
- Caches duplicate request results on the worker side.

### 3.10 Failure Detection and Task Reassignment

- Detects peer health changes through heartbeat monitoring.
- Handles offline peer notifications.
- Identifies tasks eligible for reassignment.
- Supports dispatching reassigned task payloads to replacement peers.
- Uses task idempotency and retry eligibility to control reassignment.

**Note:** The reassignment mechanism is implemented and covered by tests. Complete automatic failure recovery during a real separate-process peer failure still requires further end-to-end validation.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Asyncio | Asynchronous task processing |
| UDP Sockets | Peer and task communication |
| JSON | Task request and response protocol |
| Cloudpickle | Serialization support in the existing task broker/dispatcher components |
| ctypes | Windows system resource monitoring |
| Unittest | Automated testing |
| Git | Version control |
| GitHub | Source code hosting |

**Security note:** Cloudpickle must only be used with trusted peers because deserializing untrusted data can execute malicious code. The JSON-based task protocol is used for the current task-network communication.

## 5. Architecture and Workflow

The overall task execution workflow is:

1. Peers exchange CPU and RAM information through the Gossip Protocol.
2. Heartbeat messages monitor peer availability.
3. PeerHealthMonitor maintains ALIVE, SUSPECT, and OFFLINE states.
4. A task is submitted to the coordinator.
5. TaskRouter selects an eligible peer based on CPU utilization and health.
6. TaskTracker records the task and its assigned peer.
7. TaskNetwork sends the task request using UDP.
8. The worker validates and executes the task.
9. The worker sends the result back to the coordinator.
10. The coordinator updates the task status and stores the result.
11. If a peer goes offline, eligible tasks can be reassigned through the implemented recovery mechanism.

## 6. Project Structure

```text
my-project/
│
├── README.md
├── WORK_LOG.md
│
└── project/
    └── MeshWeaver/
        ├── client.py
        ├── server.py
        ├── main.py
        ├── gossip.py
        ├── heartbeat.py
        ├── heartbeat_manager.py
        ├── peer_health.py
        ├── task_tracker.py
        ├── task_router.py
        ├── task_network.py
        ├── task_worker.py
        ├── task_dispatcher.py
        ├── json_task_protocol.py
        │
        ├── test_gossip.py
        ├── test_gossip_heartbeat.py
        ├── test_gossip_task_dispatch.py
        ├── test_gossip_task_network.py
        ├── test_gossip_task_tracker.py
        ├── test_heartbeat.py
        ├── test_heartbeat_callback.py
        ├── test_heartbeat_manager.py
        ├── test_json_task_protocol.py
        ├── test_peer_health.py
        ├── test_task_dispatcher.py
        ├── test_task_network.py
        ├── test_task_router.py
        ├── test_task_tracker.py
        ├── test_task_tracker_execution.py
        ├── test_task_worker.py
        │
        ├── day19_separate_process_udp_test.py
        └── FAULT_TOLERANCE_DESIGN.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.10 or later (Python version compatible with project dependencies)
- Git
- Windows or another supported Python environment

### Clone the Repository

```bash
git clone https://github.com/vpavithra425-source/my-project.git
cd my-project
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

### Activate the Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 8. Running the Project

Run commands from the repository root directory.

### Start the Existing Task Server

```bash
python .\project\MeshWeaver\server.py
```

### View Gossip Command Options

```bash
python .\project\MeshWeaver\gossip.py --help
```

Use the available command-line arguments to configure peer ports and peer addresses.

### Run the Separate-Process UDP Test

```bash
python .\project\MeshWeaver\day19_separate_process_udp_test.py
```

This test verifies task execution and UDP communication between separate coordinator and worker processes.

## 9. Testing

The project includes automated unit and integration tests covering:

- Gossip Protocol communication.
- CPU and RAM information exchange.
- Heartbeat and ACK message handling.
- Peer health state transitions.
- Task tracking and status updates.
- Task routing and peer selection.
- JSON task protocol validation.
- Worker-side task execution.
- Task dispatch and result handling.
- Offline peer reassignment logic.

### Run the Complete Test Suite

```powershell
python -m unittest discover -s .\project\MeshWeaver -p "test_*.py" -v
```

### Compile and Validate Python Files

```powershell
python -m compileall -q .\project\MeshWeaver
```

### Test Results

- Total automated tests: 128
- Passed: 128
- Failed: 0
- Python compilation check: Successful
- Separate-process UDP integration test: Passed

### Separate-Process Test Scenario

Two separate operating-system processes were used:

- Coordinator process: `127.0.0.1:19101`
- Worker process: `127.0.0.1:19102`

The coordinator dispatched an addition task to the worker.

**Input:** `12 + 8`

**Expected result:** `20`

**Actual result:** `20`

Heartbeat and ACK communication were also verified during the test.

Result: `SEPARATE-PROCESS UDP TEST PASSED`

## 10. Team Responsibilities

| Team Member | Responsibility |
|---|---|
| Member 1 | Task Routing and Integration |
| Member 2 | Fault Tolerance |
| Member 3 | Security – TLS and Digital Signatures |
| Member 4 | CLI Dashboard |

### Individual Contribution – Member 2 (Fault Tolerance)

My primary responsibility was implementing fault-tolerance and task-management functionality.

My contributions include:

1. Implemented the Gossip Protocol functionality for CPU and RAM information sharing.
2. Developed heartbeat and ACK message handling.
3. Implemented peer health monitoring with ALIVE, SUSPECT, and OFFLINE states.
4. Developed TaskTracker for task status, assigned peer, retry count, and failure reason management.
5. Implemented TaskRouter to select eligible peers based on CPU utilization and health status.
6. Worked on JSON-based task communication and validation.
7. Implemented worker-side task execution and result handling.
8. Integrated task submission and dispatch into GossipNode.
9. Implemented offline peer handling and reassignment dispatch for eligible idempotent tasks.
10. Created unit and integration tests for the implemented modules.
11. Verified UDP task execution between separate coordinator and worker processes.

## 11. Development Status

| Module | Status |
|---|---|
| Base Python Task Broker | Implemented |
| UDP Communication | Implemented |
| Asynchronous Task Processing | Implemented |
| Gossip Protocol | Implemented and tested |
| CPU/RAM Information Sharing | Implemented and tested |
| Heartbeat and ACK | Implemented and tested |
| Peer Health Monitoring | Implemented and tested |
| TaskTracker | Implemented and tested |
| TaskRouter | Implemented and tested |
| JSON Task Protocol | Implemented and tested |
| Worker Task Execution | Implemented and tested |
| Task Dispatch and Result Handling | Implemented and tested |
| Offline Peer Reassignment Logic | Implemented and integration tested |
| Separate-Process UDP Task Execution | Implemented and tested |
| Separate-Process Live Failure Recovery | Further end-to-end validation required |
| TLS and Digital Signatures | Team security integration not verified here |
| CLI Dashboard | Team dashboard integration not verified here |

## 12. Limitations and Future Improvements

- Perform complete separate-process failure and automatic retry testing.
- Improve recovery behavior for network interruptions and lost messages.
- Integrate and validate secure communication using TLS and digital signatures.
- Complete and integrate the CLI monitoring dashboard.
- Improve distributed task scheduling and monitoring.
- Extend support for additional task types and execution environments.

## 13. Repository

GitHub Repository:

https://github.com/vpavithra425-source/my-project

Branch:

`aviral-jain`

## 14. Conclusion

MeshWeaver demonstrates the implementation of a lightweight peer-to-peer distributed task execution system using Python and UDP.

It combines resource sharing, heartbeat-based peer monitoring, task routing, task tracking, worker execution, and task reassignment mechanisms.

The project provided practical experience with distributed systems, network communication, asynchronous programming, fault tolerance, and automated testing.
