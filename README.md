# MeshWeaver – Zero-Dependency P2P Async Task Broker

## Overview

MeshWeaver is a decentralized Peer-to-Peer (P2P) asynchronous task broker developed using Python. The project aims to enable multiple nodes to communicate directly, discover peers, distribute computational tasks, and execute them asynchronously without depending on centralized message brokers such as RabbitMQ or Kafka.

The system explores distributed computing and edge computing concepts by allowing participating nodes to share resources and coordinate task execution.

## Objectives

- Develop a decentralized Peer-to-Peer communication network.
- Implement asynchronous communication between nodes.
- Enable automatic peer discovery using Kademlia Distributed Hash Table (DHT).
- Share node resource information through the Gossip Protocol.
- Distribute computational tasks among available peers.
- Implement fault detection and task recovery mechanisms.

## Architecture

MeshWeaver follows a decentralized peer-to-peer architecture in which participating nodes communicate and exchange information directly.

### System Workflow

1. A peer starts and joins the network.
2. Nodes communicate using UDP/TCP networking.
3. Kademlia DHT helps discover and identify other peers.
4. Gossip Protocol distributes CPU and RAM utilization information.
5. Tasks are submitted and assigned to suitable peers.
6. Workers execute tasks asynchronously.
7. Results are returned to the requesting peer.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| asyncio | Asynchronous communication |
| UDP | Lightweight peer communication and discovery |
| TCP | Reliable data transmission |
| Kademlia DHT | Decentralized peer discovery |
| Gossip Protocol | Resource information sharing |
| cloudpickle | Python object serialization |
| Git & GitHub | Version control and collaboration |

## Project Development Plan

### Week 1 – UDP Server/Client and Asyncio Communication

- Developed the foundation for communication between peer nodes.
- Implemented UDP server and client functionality.
- Explored asynchronous communication using Python's asyncio library.
- Tested message exchange between separate Python processes.

### Week 2 – Kademlia DHT and Peer Discovery

- Working on Kademlia Distributed Hash Table implementation.
- Exploring unique Node IDs and XOR distance calculation.
- Implementing peer discovery mechanisms.
- Working on routing tables and bootstrap peer functionality.

### Upcoming Development

- Gossip Protocol for sharing CPU and RAM utilization.
- Resource-aware task scheduling.
- Remote task execution and result handling.
- Fault detection and task reassignment.
- Multi-node network testing.

## Team Responsibilities

This is a collaborative team project with different members responsible for different development modules.

### Member 2 – Networking and Peer Discovery

**Assigned Responsibilities:**

**Week 1:**
- UDP server and client implementation.
- Asynchronous communication using asyncio.
- Peer-to-peer message exchange.

**Week 2:**
- Kademlia DHT implementation.
- Node ID and XOR distance concepts.
- Peer discovery and routing table management.

## Key Concepts

- **Peer-to-Peer Networking:** Direct communication between participating nodes.
- **Asynchronous Programming:** Handling multiple operations without blocking execution.
- **Distributed Hash Table:** Distributing lookup information across multiple network nodes.
- **Kademlia:** A decentralized protocol that uses XOR distance for peer discovery and routing.
- **Gossip Protocol:** Sharing information between nodes through periodic communication.
- **Fault Tolerance:** Maintaining system operation when individual nodes become unavailable.

## Expected Outcome

The expected outcome is a decentralized task-brokering system that enables multiple peers to discover one another, exchange information, distribute computational workloads, and execute tasks asynchronously without requiring an external centralized message broker.

## Project Status

**Currently in Development**

Week 1 networking foundation and Week 2 Kademlia peer discovery are the current development focus areas. Additional modules will be integrated as the project progresses.

## Learning Outcomes

- Practical experience with Python network programming.
- Understanding UDP/TCP socket communication.
- Hands-on experience with asynchronous programming.
- Understanding distributed systems and P2P architecture.
- Learning Kademlia DHT and decentralized peer discovery.
- Collaborative development using Git and GitHub.

---

**Project:** MeshWeaver – Zero-Dependency P2P Async Task Broker

**Domain:** Distributed Systems / Edge Computing

**Language:** Python

**Development:** Team Project


---

## Week 4 - Security Implementation (Member 3)

### Overview

Implemented a security layer for MeshWeaver task communication to protect requests from unauthorized access, tampering, and replay attacks.

### Security Features

1. **TLS Encryption**
   - Configured TLS-secured TCP communication between client and server.
   - Enforced TLS 1.2 or higher.
   - Configured server certificate verification on the client.

2. **Ed25519 Digital Signatures**
   - Generated public and private key pairs.
   - Signed outgoing task requests.
   - Verified signatures on the server before accepting requests.

3. **Payload Integrity Verification**
   - Implemented SHA-256 payload digest calculation.
   - Included the arguments digest in the signed request.
   - Recalculated and verified the digest on the server.

4. **Sender Identity Validation**
   - Added sender identification to task requests.
   - Configured a trusted sender identity on the server.
   - Rejected requests from untrusted sender identities.

5. **Replay Attack Prevention**
   - Added unique nonces and timestamps to task requests.
   - Rejected expired requests.
   - Tracked previously used nonces to prevent duplicate requests.

### Security Modules

| File | Responsibility |
|---|---|
| security.py | Ed25519 signatures and SHA-256 digest |
| generate_keys.py | Client key-pair generation |
| generate_cert.py | Development TLS certificate generation |
| client.py | TLS connection and signed task requests |
| server.py | TLS server, signature and request validation |
| task_protocol.py | Length-prefixed JSON communication |
| test_security.py | Digital signature unit tests |
| test_replay.py | Replay attack testing |
| test_secure_rejection.py | Modified request rejection |
| test_request_validation.py | Sender and digest validation |

### Security Testing

The following tests have been successfully executed:

- Valid signed task request accepted.
- Invalid and modified signatures rejected.
- Incorrect payload digest rejected.
- Untrusted sender identity rejected.
- Replayed task request rejected.
- TLS-secured task execution successfully returned the expected result.

### Running the Security Demo

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Generate development certificates and client keys:

```powershell
python generate_cert.py
python generate_keys.py
```

Configure the trusted client public key:

```powershell
Copy-Item .\keys\client_public.hex .\trusted_client_public.hex
```

Start the server:

```powershell
python server.py
```

In another terminal, run the client:

```powershell
python client.py
```

### Security Notes

- Private keys must never be committed to GitHub.
- The current implementation uses a locally trusted client public key.
- The development TLS certificate is self-signed.
- TLS protection currently applies to the TCP task communication path, not Kademlia UDP discovery or gossip.
- Nonce tracking is currently maintained in server memory.

**Member:** 3

**Module:** TLS Security and Cryptographic Signature Verification

---

### 6. Task Argument Validation

Implemented additional server-side validation to prevent invalid and excessively large task arguments.

**Validation Rules:**

- Exactly two arguments are required for approved arithmetic tasks.
- Only integer and floating-point values are accepted.
- Boolean and string arguments are rejected.
- Numeric values must not exceed 1 trillion in absolute value.
- NaN, positive infinity, and negative infinity are rejected during secure JSON serialization and payload digest calculation.

**Additional Security Tests:**

| Test File | Purpose |
|---|---|
| test_argument_validation.py | Tests invalid argument count and types |
| test_large_arguments.py | Tests oversized numeric arguments |
| test_argument_boundaries.py | Tests maximum positive and negative values |
| test_non_finite_numbers.py | Tests NaN and infinity rejection |

All four argument validation tests, the oversized argument test, both boundary tests, and all three non-finite number tests passed.

These checks help prevent malformed task requests from reaching task execution.
