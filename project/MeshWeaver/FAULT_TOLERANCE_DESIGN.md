# MeshWeaver Fault Tolerance Design

## 1. Objective

This document describes the proposed design for Member 2's
Week 3 and Week 4 Fault Tolerance assignment.

The objective is to detect peers that stop responding, maintain
their health states, identify unfinished tasks assigned to failed
peers, and request task rerouting through the router.

## 2. Existing Architecture

The current MeshWeaver project contains:

- `client.py`: Sends tasks to the task server using UDP and cloudpickle.
- `server.py`: Receives and executes tasks over UDP.
- `gossip.py`: Exchanges peer information using UDP and JSON.
- `test_gossip.py`: Contains automated Gossip Protocol tests.

The Gossip node currently uses a five-second communication interval
and removes peers after fifteen seconds without valid updates.

The Gossip protocol and task execution server currently operate
independently.

## 3. Proposed Heartbeat Monitoring

The heartbeat monitor will use the existing UDP-based peer
communication architecture.

It will define two message types:

- HEARTBEAT: A request sent to check whether a peer is responding.
- HEARTBEAT_ACK: A response sent by a peer after receiving a valid
  heartbeat request.

Example heartbeat request:

{
    "type": "heartbeat",
    "sender_id": "127.0.0.1:10000",
    "request_id": "unique-request-id"
}

Example heartbeat response:

{
    "type": "heartbeat_ack",
    "sender_id": "127.0.0.1:10001",
    "request_id": "unique-request-id"
}

These are proposed message examples. The final message format and
transport integration must be agreed with the team.

## 4. Peer Health States

The monitor will maintain three peer states:

- ALIVE: The peer is responding to heartbeat requests.
- SUSPECT: Expected heartbeat responses have been missed, but the
  peer has not yet been confirmed offline.
- OFFLINE: The configured failure timeout has been reached without
  a successful heartbeat response.

A single missed heartbeat must not immediately mark a peer offline.

A successful heartbeat response will update the peer's last
successful response time and support recovery to ALIVE.

## 5. Failure Detection Workflow

1. Send heartbeat requests to known peers at the agreed interval.
2. Match responses with their corresponding heartbeat requests.
3. Record the last successful response time for each peer.
4. Move an unresponsive peer to SUSPECT after the agreed missed
   response condition.
5. Mark the peer OFFLINE only after the configured timeout or
   confirmation policy.
6. Notify the router so the offline peer is excluded from eligible
   peers.

## 6. Failed Tasks and Rerouting

When a peer is confirmed offline:

1. Identify unfinished tasks assigned to that peer.
2. Mark those tasks as failed.
3. Notify the router and request rerouting according to the agreed
   retry policy.
4. Preserve task execution status and report failures accurately.
5. Prevent accidental duplicate execution, especially for
   non-idempotent tasks.

The current repository does not yet contain an integrated router
or task-assignment tracking interface. These interfaces and retry
rules must be coordinated with Member 1 before implementation.

## 7. Peer Recovery

When a previously offline peer starts responding again:

1. Receive and validate its heartbeat response.
2. Update its last successful response time.
3. Restore its health state to ALIVE according to the agreed
   recovery policy.
4. Make the recovered peer available to the router only after
   confirming that it is eligible.

## 8. Testing Plan

The planned tests include:

- Valid heartbeat request and response.
- Matching heartbeat responses using request IDs.
- Updating the last successful response timestamp.
- Transitioning between ALIVE, SUSPECT, and OFFLINE.
- Avoiding offline detection after one missed packet.
- Detecting a stopped peer.
- Notifying the router about an offline peer.
- Marking unfinished tasks as failed.
- Requesting rerouting under the agreed retry policy.
- Testing recovery after restarting a peer.
- Preventing accidental duplicate task execution.

## 9. Team Coordination and Pending Decisions

The following details must be confirmed with the team leader and
relevant members before final implementation:

- Heartbeat interval.
- Heartbeat timeout and missed-response policy.
- Heartbeat transport and shared message format.
- Router notification function or interface.
- Task tracking and failed-task update interface.
- Retry policy and maximum retry count.
- Peer recovery and re-entry policy.

Member 1 is responsible for task routing and integration.
Member 2 is responsible for fault detection and failure
notifications.
The heartbeat and router interfaces must be agreed before
integration.

## 10. Scope

This document records the initial architecture review and proposed
fault tolerance design. It does not claim that heartbeat monitoring,
offline detection, task rerouting, or recovery has already been
implemented or tested.
