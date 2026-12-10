# RelayDrop Lite — Shared Technical Contract

**Course:** Computer Networks — Section F2  
**Project:** RelayDrop Lite  
**Version:** 1.1  
**Status:** Draft — Pending approval from Roles A, B, and C  
**Revision:** Incorporates the five agreed contract fixes.

---

## 1. Project Overview

RelayDrop Lite is a peer-to-peer file transfer and chat application built using Python networking technologies.

The application allows users to discover other instances on the same network, exchange messages using TCP, transfer files reliably using UDP, simulate packet loss and delay, visualize packet transmission and congestion control, and monitor network activity through a browser.

### 1.1 Role Responsibilities

| Role | Component | Responsibility |
|---|---|---|
| A | Transport Core | Reliable UDP protocol, packet handling, retransmissions, congestion control and sender-side fault injection. |
| B | Network Application | Peer discovery, TCP chat, file transfer integration and Flask server. |
| C | Visualization and Diagnosis | Browser interface, packet animation, congestion graph and network diagnosis. |

### 1.2 Application Architecture and Communication Flow

1. The browser communicates with Role B through HTTP and Socket.IO.
2. Role B communicates with other peers through UDP and TCP.
3. Role B invokes Role A's transport functions for file transfers.
4. Role A sends transport events to Role B through an `emit_event` callback.
5. Role B forwards these events to the browser.
6. Role C displays the events visually.
7. Fault injection is applied by the sending instance. Therefore, the sender's browser displays that outgoing transfer's packet animation and fault-related events.

---

## 2. Network Configuration

| Purpose | Protocol | Port |
|---|---|---:|
| Peer Discovery | UDP | 50000 |
| Chat | TCP | `50001 + (10 × instance number)` |
| File Transfer | UDP | `50002 + (10 × instance number)` |
| Web Interface | HTTP / WebSocket | `8000 + instance number` |

**Rules:**

- The discovery port remains shared between instances.
- Chat and file transfer ports change according to the instance number.
- The web interface uses a separate port for each instance, starting at 8000.
- All port values must be configured in `app/config.py`.

---

## 3. UDP Packet Format

Role A implements the transport packet format. All UDP packets use this structure:

| Field | Size | Description |
|---|---:|---|
| Type | 1 byte | Packet type |
| Sequence Number | 4 bytes | Packet/chunk sequence number |
| Window | 4 bytes | Receiver-advertised free buffer slots |
| Checksum | 4 bytes | CRC32 checksum |
| Payload | 0–1000 bytes | File data or metadata |

### 3.1 Packet Types

| Value | Type | Description |
|---:|---|---|
| 0 | META | File metadata |
| 1 | DATA | File chunk |
| 2 | ACK | Acknowledgment |
| 3 | FIN | Transfer completion |

### 3.2 Header Configuration

Python struct format: `!BIII`

- Network byte order (big-endian).
- Header size: 13 bytes.
- Maximum payload: 1000 bytes.
- Maximum packet size: 1013 bytes.
- The checksum is calculated over the type, sequence number, window and payload, excluding the checksum field itself.

### 3.3 Sequence Number Rules

The sequence number is assigned according to the packet's purpose:

| Packet | Sequence number |
|---|---:|
| META | `0xFFFFFFFF` |
| DATA | `0` through `total_chunks - 1` |
| FIN | `total_chunks` |
| ACK | Echoes the sequence number of the packet being acknowledged |

The first DATA chunk uses sequence number `0`. META must use the reserved value `0xFFFFFFFF`, not `0`. An ACK uses packet type `2`; its sequence number identifies the exact packet being acknowledged. For example, an ACK for META carries `0xFFFFFFFF`, while an ACK for the first DATA chunk carries `0`.

### 3.4 META Payload

The META packet payload must be JSON containing:

```json
{
  "file_name": "example.pdf",
  "file_size": 12345,
  "total_chunks": 13
}
```

The values are illustrative; `total_chunks` must match the number of DATA chunks for the file.

---

## 4. Transport Event Schema

Role A generates transport events. Role B forwards them to the browser, and Role C visualizes them.

Every event must contain:

- `type`: Event name.
- `t`: Time in seconds since the transfer started.
- `transfer_id`: Unique identifier for the transfer.

### 4.1 Event Definitions

| Event | Additional Fields | Description |
|---|---|---|
| `transfer_start` | `file_name`, `file_size`, `total_chunks` | Transfer begins. |
| `sent` | `seq` | A DATA chunk is sent for the first time. |
| `retransmit` | `seq`, `reason` (`"timeout"`) | A DATA chunk is retransmitted. |
| `ack` | `seq`, `rtt_ms` | An acknowledgment arrives at the sender. |
| `drop` | `seq`, `kind` (`"data"` or `"ack"`) | Sender-side fault injector drops outgoing DATA or incoming ACK. |
| `timeout` | `seq`, `timeout_ms` | Retransmission timer expires. |
| `cwnd` | `cwnd`, `ssthresh`, `rwnd`, `est_rtt_ms`, `dev_rtt_ms`, `timeout_ms` | Congestion or RTT values change. |
| `transfer_done` | `duration_s`, `retransmissions` | Transfer completes successfully. |
| `transfer_failed` | `reason` | Transfer fails. |

### 4.2 RTT and Retransmission Rule

The `ack` event's `rtt_ms` must be:

- A measured RTT value when the acknowledged DATA packet was not retransmitted.
- `null` when the acknowledged packet had been retransmitted, following Karn's rule.

Role C must accept `rtt_ms: null`. Graphs, averages and statistics must ignore null RTT samples rather than treating null as zero or attempting numeric calculations with it.

### 4.3 Event Forwarding

1. Role A calls the `emit_event` callback.
2. Role B receives the event.
3. Role B forwards it through the Socket.IO event named `event`.
4. Role C receives and processes the event.
5. Role C uses `transfer_id` to associate each event with the correct transfer.

Role B must not change the transport event names or field names defined above.

---

## 5. Browser and Server Communication

### 5.1 Browser to Server

| Event / Request | Data | Purpose |
|---|---|---|
| `send_chat` | `{peer_id, text}` | Send a chat message. |
| `set_faults` | `{loss_percent, delay_ms}` | Configure sender-side network faults for transfers sent by this instance. |
| `add_peer` | `{ip}` | Manually add a peer. |
| `POST /upload` | Multipart fields `file` and `peer_id` | Upload a file for transfer. |

### 5.2 Server to Browser

| Event | Data | Purpose |
|---|---|---|
| `peers` | List of `{id, name, ip}` | Updated peer list. |
| `chat_message` | `{from, text, ts}` | Incoming chat message. |
| `event` | Transport event object | Packet-level activity. |
| `received_file` | `{file_name, size, from}` | Notification of received file. |
| `error` | `{code, message}` | Report an application, chat or transfer error. |

The `error` event is emitted by Role B. `code` is a machine-readable error identifier; `message` is a human-readable explanation.

### 5.3 POST /upload Response

The upload endpoint must return JSON.

**Success:**

```json
{
  "ok": true,
  "transfer_id": "unique-transfer-id"
}
```

**Failure:**

```json
{
  "ok": false,
  "error": {
    "code": "upload_failed",
    "message": "A human-readable explanation of the failure."
  }
}
```

The examples show the response shape; actual identifiers and error messages depend on the request and failure.

Role B must create or assign the `transfer_id` before starting the background transfer. Every transport event for that transfer must carry the same `transfer_id`. Role C uses the returned ID to match subsequent events to the upload/transfer initiated by the user.

If a transfer fails after the upload endpoint has returned success, Role B must notify the browser using the Socket.IO `error` event. The upload response reports whether the upload request was accepted and the transfer was started; it does not guarantee that the later network transfer will complete.

### 5.4 Socket.IO Communication

- Flask-SocketIO uses threading mode.
- The browser establishes a Socket.IO connection with the server.
- Role B receives browser commands through the agreed event names.
- Role B emits server-side updates to connected browsers.
- Event names and payload structures must remain consistent.
- Role C displays received `error` messages and handles Socket.IO disconnection states.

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
- Messages sent to disconnected peers must produce a clear error instead of crashing the application. Role B should notify the browser through the `error` event.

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
- Applies the supplied sender-side fault injector.
- Blocks until the transfer ends.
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
- Does not take a fault injector argument; fault injection is sender-side only.

### 8.2 Sender-Side Fault Injector

Role A provides a thread-safe `FaultInjector` with:

```python
set_loss(percent)
set_delay(ms)
```

**Fault injection applies only on the sending side:**

- Outgoing DATA packets may be dropped or delayed by the sender's fault injector.
- Incoming ACK packets may be dropped or delayed by the sender's fault injector.
- The receiver does not apply fault injection to its outgoing ACKs or incoming DATA packets.
- Role B updates the sender instance's fault settings when it receives the browser's `set_faults` event.
- `set_faults` affects only transfers sent by the instance whose settings were changed.

Because fault injection is sender-side, the sender's browser page displays the resulting packet animation and fault-related events for that outgoing transfer. The receiving peer's page is not expected to display that transfer's sender-side packet animation.

### 8.3 File Transfer Workflow

**Sending:**

1. User selects a file in the browser.
2. Browser sends `POST /upload` with the file and `peer_id`.
3. Role B validates the request and identifies the destination peer's IP and data port.
4. Role B saves the uploaded file in `uploads/`.
5. Role B creates a unique `transfer_id`.
6. Role B starts `send_file()` in a background thread and associates its emitted events with that `transfer_id`.
7. Role A handles reliable UDP transmission and applies the sender-side fault injector.
8. Role A emits packet events.
9. Role B forwards events to the browser.
10. The upload endpoint returns `{ok: true, transfer_id}` once the upload has been accepted and the background transfer has been started. If the request cannot be accepted or started, it returns `{ok: false, error}`.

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

### 8.5 Transfer Failure Reporting

- Role A emits `transfer_failed` with a `reason` when its transport transfer fails.
- Role B forwards the transport event using the `event` Socket.IO message.
- Role B also emits the browser-facing `error` message for a transfer failure, using a suitable `code` and human-readable `message`.
- Role C displays the failure state and message.
- If the peer disappears during a transfer, the failure must be reported to the browser rather than leaving the UI waiting indefinitely.

---

## 9. Application Server

Role B owns the Flask server and application entry point.

### 9.1 Server Responsibilities

- Serve `web/index.html`.
- Establish Socket.IO connections.
- Receive chat and fault configuration commands.
- Handle file uploads and return the defined JSON response.
- Forward transport events.
- Emit peer and chat updates.
- Emit browser-facing errors for relevant failures.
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

The web port is `8000 + instance number`.

The default server must print:

```text
RelayDrop Lite running at http://localhost:8000
```

For another instance, the printed URL must contain that instance's actual web port (for example, instance 1 uses port 8001).

### 9.3 Port Conflict

If the selected web port is already in use, startup must fail with a clear error message identifying the port. The application must not silently switch to a different port.

---

## 10. Error Handling

All roles must handle errors within their respective components.

| Situation | Expected Behavior | Responsible Role |
|---|---|---|
| Peer disappears | Remove peer from list and report an active transfer failure to the browser when applicable. | B |
| TCP connection fails | Emit/display a clear error; do not crash. | B / C |
| UDP broadcast blocked | Allow manual peer entry. | B |
| Port already in use | Display a clear startup error identifying the port. | B |
| Invalid checksum | Discard packet. | A |
| Packet timeout | Retransmit packet. | A |
| Eight consecutive timeouts | Emit `transfer_failed`. | A |
| File transfer fails | Forward the transport failure and notify browser through `error`. | A / B |
| Upload request fails | Return `{ok: false, error}`. | B |
| Browser disconnects | Handle Socket.IO disconnection and show the disconnected state. | B / C |
| RTT sample is unavailable | Send `rtt_ms: null`; graph/statistics must safely ignore null samples. | A / C |
| Transfer fails visually | Display an appropriate failure state and message. | C |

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

| Feature | Acceptance Criteria |
|---|---|
| Peer discovery | Two instances discover each other within approximately 3 seconds. |
| Peer removal | Inactive peers disappear after approximately 6 seconds. |
| TCP chat | Messages successfully travel in both directions. |
| File transfer | Received file matches the original SHA-256 hash. |
| Fault injection | Sender-side packet loss and delay settings affect outgoing DATA and incoming ACK handling for transfers sent by that instance. |
| Event forwarding | Transport events reach the browser with the agreed schema and matching `transfer_id`. |
| Error forwarding | Application and transfer errors reach the browser using the `error` message. |
| Upload response | `/upload` returns the defined success or failure JSON shape. |
| RTT handling | Retransmitted packets produce `rtt_ms: null`; UI statistics handle null values safely. |
| Multiple instances | Two instances run on one laptop using separate application ports. |
| Web startup | Default instance starts at `http://localhost:8000`. |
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

This document defines the shared technical interfaces for RelayDrop Lite. All three roles must review and approve the contract before implementation proceeds.

Any modification to the following requires agreement from all three roles:

- Network ports.
- Packet format and sequence number rules.
- Event schema.
- Socket.IO event names and payloads.
- Upload response format.
- Fault-injection direction and behavior.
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
