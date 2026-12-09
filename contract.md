# RelayDrop Lite — Shared Technical Contract

**Course:** Computer Networks — Section F2  
**Project:** RelayDrop Lite  
**Version:** 1.0  
**Status:** Draft — Pending approval from Roles A, B, and C

---

## 1. Project Overview

RelayDrop Lite is a peer-to-peer file transfer and chat application built using Python networking technologies.

The application allows users to:

- Discover other instances running on the same network.
- Exchange messages using TCP.
- Transfer files reliably using UDP.
- Simulate network packet loss and delay.
- Visualize packet transmission and congestion control.
- Monitor network activity through a browser interface.

### 1.1 Role Responsibilities

| Role | Component | Responsibility |
|---|---|---|
| A | Transport Core | Reliable UDP protocol, packet handling, retransmissions, congestion control and fault injection. |
| B | Network Application | Peer discovery, TCP chat, file transfer integration and Flask server. |
| C | Visualization and Diagnosis | Browser interface, packet animation, congestion graph and network diagnosis. |

### 1.2 Application Architecture

The application consists of three main components:

1. **Frontend (Role C):** Communicates with the backend through HTTP and Socket.IO.
2. **Application Backend (Role B):** Handles peer discovery, chat, file transfer requests and server-side communication.
3. **Transport Engine (Role A):** Provides reliable file transfer over UDP and generates packet-level events.

### 1.3 Communication Flow

- Browser communicates with Role B through HTTP and Socket.IO.
- Role B communicates with other peers through UDP and TCP.
- Role B invokes Role A's transport functions for file transfers.
- Role A sends transport events to Role B through an `emit_event` callback.
- Role B forwards these events to Role C.
- Role C displays the events visually.

---

## 2. Network Configuration

All three roles must use the following port configuration.

| Purpose | Protocol | Port |
|---|---|---|
| Peer Discovery | UDP | 50000 |
| Chat | TCP | 50001 + (10 × instance number) |
| File Transfer | UDP | 50002 + (10 × instance number) |
| Web Interface | HTTP / WebSocket | 5000 + instance number |

**Important rules:**

- The discovery port remains shared between instances.
- Chat and file transfer ports change according to the instance number.
- The web interface uses a separate port for each instance.
- All port values must be configured in `app/config.py`.

---

## 3. UDP Packet Format

Role A is responsible for implementing the transport packet format.

All UDP packets must follow this structure:

| Field | Size | Description |
|---|---:|---|
| Type | 1 byte | Packet type |
| Sequence Number | 4 bytes | Chunk sequence number |
| Window | 4 bytes | Receiver-advertised free buffer slots |
| Checksum | 4 bytes | CRC32 checksum |
| Payload | 0–1000 bytes | File data or metadata |

### 3.1 Packet Types

| Value | Type | Description |
|---|---|---|
| 0 | META | File name and size |
| 1 | DATA | File chunk |
| 2 | ACK | Acknowledgment |
| 3 | FIN | Transfer completion |

### 3.2 Header Configuration

Python struct format:

`!BIII`

- Network byte order (big-endian).
- Header size: 13 bytes.
- Maximum payload: 1000 bytes.
- Maximum packet size: 1013 bytes.

The checksum is calculated over the type, sequence number, window and payload, excluding the checksum field itself.

---

## 4. Transport Event Schema

Role A generates transport events. Role B forwards them to the browser, and Role C visualizes them.

Every event must contain:

- `type`: Event name.
- `t`: Time in seconds since transfer started.
- `transfer_id`: Unique transfer identifier.

### 4.1 Event Definitions

| Event | Additional Fields | Description |
|---|---|---|
| `transfer_start` | `file_name`, `file_size`, `total_chunks` | Transfer begins. |
| `sent` | `seq` | A chunk is sent for the first time. |
| `retransmit` | `seq`, `reason` | A chunk is retransmitted. |
| `ack` | `seq`, `rtt_ms` | An acknowledgment arrives. |
| `drop` | `seq`, `kind` | A packet is dropped. |
| `timeout` | `seq`, `timeout_ms` | Retransmission timer expires. |
| `cwnd` | `cwnd`, `ssthresh`, `rwnd`, `est_rtt_ms`, `dev_rtt_ms`, `timeout_ms` | Congestion or RTT values change. |
| `transfer_done` | `duration_s`, `retransmissions` | Transfer completes successfully. |
| `transfer_failed` | `reason` | Transfer fails. |

### 4.2 Event Forwarding

1. Role A calls the `emit_event` callback.
2. Role B receives the event.
3. Role B forwards it through the Socket.IO event named `event`.
4. Role C receives and processes the event.

Role B must not change the event names or field names defined above.

---

## 5. Browser and Server Communication

Role B and Role C must follow these exact message definitions.

### 5.1 Browser to Server

| Event / Request | Data | Purpose |
|---|---|---|
| `send_chat` | `{peer_id, text}` | Send a chat message. |
| `set_faults` | `{loss_percent, delay_ms}` | Configure network faults. |
| `add_peer` | `{ip}` | Manually add a peer. |
| `POST /upload` | `file`, `peer_id` | Upload a file for transfer. |

### 5.2 Server to Browser

| Event | Data | Purpose |
|---|---|---|
| `peers` | List of `{id, name, ip}` | Updated peer list. |
| `chat_message` | `{from, text, ts}` | Incoming chat message. |
| `event` | Transport event object | Packet-level activity. |
| `received_file` | `{file_name, size, from}` | Notification of received file. |

### 5.3 Socket.IO Communication

- Flask-SocketIO will use threading mode.
- The browser establishes a Socket.IO connection with the server.
- Role B receives browser commands through the agreed event names.
- Role B emits server-side updates to connected browsers.
- The event names and payload structures must remain consistent.

---

## 6. Peer Discovery Protocol

Role B implements peer discovery using UDP broadcast.

### 6.1 Discovery Configuration

- Protocol: UDP.
- Port: 50000.
- Broadcast address: `255.255.255.255`.
- Announcement interval: Every 2 seconds.
- Peer expiration: Remove peers after more than 6 seconds without an announcement.

### 6.2 Discovery Message Format

Each instance broadcasts a JSON message containing:

```json
{
  "app": "RelayDrop Lite",
  "id": "unique-instance-uuid",
  "name": "Laptop A",
  "chat_port": 50011,
  "data_port": 50012
}
```

### 6.3 Discovery Rules

- Every instance must have a unique UUID.
- An instance must ignore its own broadcast.
- The listener maintains a peer table containing the latest peer information.
- Inactive peers must be removed after the expiration period.
- The server emits the `peers` event whenever the peer list changes.
- Manual IP entry must be supported when UDP broadcast is blocked.

---

## 7. TCP Chat Protocol

Role B implements chat using TCP sockets.

### 7.1 Configuration

- Protocol: TCP.
- Port: `50001 + (10 × instance number)`.

### 7.2 Message Format

Each chat message is transmitted as one line of JSON:

```json
{
  "from": "Laptop A",
  "text": "Hello!",
  "ts": "2026-12-09T18:00:00"
}
```

A newline character terminates each message.

### 7.3 Chat Rules

- Each instance runs a TCP chat server.
- A peer's advertised `chat_port` is used to establish connections.
- Messages are sent using the peer's IP address and chat port.
- Incoming messages are received and stored in in-memory chat history.
- The server emits incoming messages through `chat_message`.
- Messages sent to disconnected peers must produce a clear error instead of crashing the application.

---

## 8. File Transfer Integration

Role B integrates the application with Role A's reliable UDP transport engine.

### 8.1 Functions Provided by Role A

**Send File:**

```python
send_file(
    path,
    peer_ip,
    peer_port,
    emit_event,
    faults
) -> bool
```

Expected behavior:

- Sends a file to the specified peer.
- Uses the provided event callback.
- Applies the supplied fault injector.
- Blocks until the transfer finishes.
- Returns `True` on success and `False` on failure.

**Start Receiver:**

```python
start_receiver(
    save_dir,
    port,
    emit_event
) -> handle
```

Expected behavior:

- Starts a receiver in a background thread.
- Listens on the specified UDP port.
- Saves received files in the specified directory.
- Returns a handle with a `stop()` method.

### 8.2 Fault Injector

Role A provides a thread-safe `FaultInjector` with:

```python
set_loss(percent)
set_delay(ms)
```

Role B updates these settings when it receives the browser's `set_faults` event.

### 8.3 File Transfer Workflow

**Sending:**

1. User selects a file in the browser.
2. Browser sends `POST /upload` with the file and `peer_id`.
3. Role B saves the uploaded file in `uploads/`.
4. Role B identifies the destination peer's IP and data port.
5. Role B starts `send_file()` in a background thread.
6. Role A handles reliable UDP transmission.
7. Role A emits packet events.
8. Role B forwards events to the browser.

**Receiving:**

1. Role B starts `start_receiver()` on the configured data port.
2. Role A receives and processes incoming packets.
3. The completed file is saved in `received/`.
4. Role B notifies the browser through `received_file`.

### 8.4 File Naming

- Received files must never overwrite existing files.
- If a filename already exists, append `_1`, `_2`, and so on.
- Uploaded files are stored in `uploads/`.
- Received files are stored in `received/`.

---

## 9. Application Server

Role B owns the Flask server and application entry point.

### 9.1 Server Responsibilities

- Serve `web/index.html`.
- Establish Socket.IO connections.
- Receive chat and fault configuration commands.
- Handle file uploads.
- Forward transport events.
- Emit peer and chat updates.
- Handle disconnected peers and transfer failures.
- Support clean shutdown using Ctrl+C.

### 9.2 Application Entry Point

The application must start using:

```bash
python run.py
```

For multiple instances:

```bash
python run.py --instance 1
python run.py --instance 2
```

The server must print a startup message containing its local URL.

Example:

```text
RelayDrop Lite running at http://localhost:5000
```

---

## 10. Error Handling

All roles must handle errors within their respective components.

| Situation | Expected Behavior | Responsible Role |
|---|---|---|
| Peer disappears | Remove peer from list | B |
| TCP connection fails | Display clear error | B |
| UDP broadcast blocked | Allow manual peer entry | B |
| Port already in use | Display clear error | B |
| Invalid checksum | Discard packet | A |
| Packet timeout | Retransmit packet | A |
| Eight consecutive timeouts | Emit transfer_failed | A |
| File transfer fails | Notify browser | B |
| Browser disconnects | Handle Socket.IO disconnection | B / C |
| Transfer fails visually | Display appropriate state | C |

---

## 11. Shared Development Rules

### 11.1 Folder Ownership

| Folder / File | Owner |
|---|---|
| `transport/` | Role A |
| `app/` | Role B |
| `tools/` | Role B |
| `web/` | Role C |
| `run.py` | Role B |
| `requirements.txt` | Role B |
| `README.md` | Role B |
| `docs/CONTRACT.md` | Role B (shared approval) |

Only the assigned owner should directly modify their folders. Changes affecting another role's files must be coordinated.

### 11.2 Git Branches

| Branch | Owner |
|---|---|
| `main` | Shared stable branch |
| `dev-transport` | Role A |
| `dev-app` | Role B |
| `dev-web` | Role C |

### 11.3 Commit Rules

- Each member commits and pushes daily.
- Each member works on their assigned branch.
- Commit messages follow the format:

```text
area: description of changes
```

Examples:

```text
app: udp broadcast peer discovery
transport: adaptive timeout and fault injector
web: live packet animation
```

- Pull requests into `main` are required on Day 4 and Day 7.
- Role B merges after the other members confirm.
- No new features after Day 6; only bug fixes and documentation.

### 11.4 Files That Must Not Be Committed

- `received/`
- `uploads/`
- Virtual environments.
- Large generated files.

Results CSV files and screenshots should be committed.

---

## 12. Testing and Integration Requirements

Before final integration, the following requirements must be satisfied.

| Feature | Acceptance Criteria |
|---|---|
| Peer discovery | Two instances discover each other within approximately 3 seconds. |
| Peer removal | Inactive peers disappear after approximately 6 seconds. |
| TCP chat | Messages successfully travel in both directions. |
| File transfer | Received file matches the original SHA-256 hash. |
| Fault injection | Packet loss and delay settings affect transfers. |
| Event forwarding | Transport events reach the browser with the agreed schema. |
| Multiple instances | Two instances run on one laptop using separate application ports. |
| Wi-Fi testing | Chat and file transfer work between two physical laptops. |
| Manual peer entry | Peers can connect when broadcast is blocked. |
| Application startup | Fresh clone can run using the README instructions. |

---

## 13. Report Responsibilities

| Report Section | Lead |
|---|---|
| Introduction and Problem Statement | C |
| Objectives | B |
| Relevant Networking Concepts | A |
| System Design / Architecture | B |
| Technologies and Tools | B |
| Implementation | A, B and C |
| Testing and Results | A |
| Screenshots / Output | C |
| Challenges / Limitations | All |
| Conclusion | C |
| References | B |
| AI Prompt History | C compiles; all provide prompts |

Each member must document their own implementation and contribute their AI prompts to the shared prompt history.

---

## 14. Contract Approval and Changes

This document defines the shared technical interfaces for RelayDrop Lite.

All three roles must review and approve the contract before implementation proceeds.

Any modification to the following requires agreement from all three roles:

- Network ports.
- Packet format.
- Event schema.
- Socket.IO event names and payloads.
- Function signatures.
- File transfer workflow.
- Shared application interfaces.

When an approved change occurs, Role B updates this document and communicates the change to Roles A and C.

### Approval

| Role | Member Name | Approval |
|---|---|---|
| Role A — Transport Core | __________________ | Pending |
| Role B — Network Application | __________________ | Pending |
| Role C — Visualization and Diagnosis | __________________ | Pending |

**Document Status:** Draft — Awaiting team approval.

**End of Contract**