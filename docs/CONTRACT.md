# RelayDrop Lite — Shared Technical Contract

**Course:** Computer Networks — Section F2  
**Project:** RelayDrop Lite  
**Version:** 1.2  
**Status:** Draft — Pending approval from Roles A, B, and C  
**Revision:** Incorporates the five agreed fixes from v1.1 and resolves the four gaps raised in the Role C contract review (initial browser state, manual peer ports, congestion reaction to concurrent timeouts, empty-file progress). Items marked *Proposed* need confirmation from the named roles before this version is approved.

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

**Empty files (0 bytes):** `file_size` is `0` and `total_chunks` is `0`. No DATA packets are sent. The sender sends META (sequence `0xFFFFFFFF`) and then FIN, whose sequence number is `total_chunks`, which is `0`. The FIN's value matches the first-DATA value only numerically; the two are always distinguished by packet type, so there is no ambiguity. The receiver creates an empty file, and the transfer completes normally with `transfer_done`. *Proposed:* Role A confirms.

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

### 4.4 Congestion Reaction to Concurrent Timeouts

Several packet timers can expire before a new ACK arrives (for example, when a whole window is lost). The rule is:

- **Every** expired packet is retransmitted, and each one produces its own `timeout` and `retransmit` event.
- Congestion control reacts **once per loss episode**. A loss episode starts at the first timeout and ends when the next valid ACK arrives from the receiver. Timeouts that occur inside the same episode do not reduce `cwnd` or `ssthresh` again.
- At the start of an episode, the sender sets `ssthresh = max(cwnd / 2, 2)` and `cwnd = 1`, and emits **one** `cwnd` event that reflects the change.
- The "eight consecutive timeouts" failure rule in section 10 still counts every individual timeout, with no valid ACK in between.

Role C therefore sees one `cwnd` drop per loss episode, together with a `timeout` and `retransmit` pair for each lost packet. Graphs and diagnosis must not assume one `cwnd` drop per `timeout` event. *Proposed:* Role A confirms the transport rule; Role C confirms the graph and diagnosis behavior.

### 4.5 Progress Display Rule

Progress is calculated from the `ack` events received for DATA packets:

```text
progress = acked_chunks / total_chunks      (when total_chunks > 0)
```

- The UI must never divide by zero. When `total_chunks` is `0` (an empty file), it shows `0 / 0 chunks` and does not calculate a ratio.
- Progress is shown as 100% only when `transfer_done` arrives. This applies to empty files too: they do not show 100% when the transfer starts, only when `transfer_done` arrives.
- If `transfer_failed` arrives, the UI keeps the last progress value and shows the failure state.

*Proposed:* Role A confirms `total_chunks = 0` for empty files; Role C implements the display.

---

## 5. Browser and Server Communication

### 5.1 Browser to Server

| Event / Request | Data | Purpose |
|---|---|---|
| `send_chat` | `{peer_id, text}` | Send a chat message. |
| `set_faults` | `{loss_percent, delay_ms}` | Configure sender-side network faults for transfers sent by this instance. |
| `add_peer` | `{ip, instance}` (`instance` optional, default `0`) | Manually add a peer when broadcast is blocked. See section 6.4. |
| `POST /upload` | Multipart fields `file` and `peer_id` | Upload a file for transfer. |

### 5.2 Server to Browser

| Event | Data | Purpose |
|---|---|---|
| `init` | See section 5.5 | Full current state, sent to a browser when it connects or reconnects. |
| `peers` | List of `{id, name, ip}` | Updated peer list. |
| `chat_message` | `{peer_id, from, text, ts}` | Incoming chat message. `peer_id` is the id of the sending peer. |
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
- On every new Socket.IO connection (first load, page refresh, or reconnect), the server sends the `init` event described in section 5.5 before any other event.
- Role B receives browser commands through the agreed event names.
- Role B emits server-side updates to connected browsers.
- Event names and payload structures must remain consistent.
- Role C displays received `error` messages and handles Socket.IO disconnection states.

### 5.5 Initial Browser State (`init`)

A page opened or refreshed after the last `peers` update must still show the current state. When a browser connects, the server emits one `init` event to that browser containing:

```json
{
  "self": {
    "id": "unique-instance-uuid",
    "name": "Laptop A",
    "instance": 0,
    "chat_port": 50001,
    "data_port": 50002,
    "web_port": 8000
  },
  "peers": [
    { "id": "peer-uuid", "name": "Laptop B", "ip": "192.168.1.20" }
  ],
  "faults": { "loss_percent": 0, "delay_ms": 0 },
  "chat_history": [
    {
      "peer_id": "peer-uuid",
      "direction": "in",
      "from": "Laptop B",
      "text": "Hello!",
      "ts": "2026-12-09T18:00:00"
    }
  ]
}
```

Rules:

- `self` is this instance's own identity. It uses the same `id` and `name` that discovery broadcasts.
- `peers` uses the same shape as the `peers` event and holds the current peer table. It is an empty list when there are no peers.
- `faults` holds the current sender-side settings. Defaults are `0` and `0` until the browser sends `set_faults`.
- `chat_history` holds the in-memory history in time order. `direction` is `"in"` for messages received from the peer and `"out"` for messages sent by this instance. For `"out"` entries, `from` is this instance's name. History is kept in memory only, is lost when the server restarts, and keeps at most the most recent 500 messages.
- Transfers that are in progress are not restored after a refresh. Later transport events for such a transfer still arrive with their `transfer_id`, and Role C must safely ignore events for a `transfer_id` it has no record of.
- Live `chat_message` events carry incoming messages only. A browser shows messages it sends itself locally; it learns about them from `init` only after a refresh.

*Proposed:* Role B implements the message; Role C confirms the fields the UI needs.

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
- Manual peer entry must be supported when UDP broadcast is blocked (see section 6.4).

### 6.4 Manual Peer Entry

An IP address alone does not say which ports an instance uses, so manual entry includes an instance number:

- `add_peer` carries `{ip, instance}`. `instance` is optional and defaults to `0`.
- The server calculates the peer's ports from the instance number using the rules in section 2: chat port `50001 + (10 × instance)` and data port `50002 + (10 × instance)`.
- Validation: `ip` must be a valid IPv4 address, and `instance` must be an integer from `0` to `99`. If either check fails, the server emits an `error` event with code `invalid_peer` and does not add the peer.
- A manual peer appears in the `peers` list in the usual `{id, name, ip}` shape. Its `id` is `manual-<ip>-<instance>` and its `name` is the IP address, followed by `#<instance>` when the instance is not `0`.
- Manual peers are not removed by the 6-second expiration rule. They stay until the application restarts.
- If discovery later announces an instance with the same IP and chat port, the discovered entry replaces the manual entry.
- If a manual peer is unreachable, chat and file transfer fail with the normal `error` events. They do not crash the application.
- For testing on one laptop, `{ip: "127.0.0.1", instance: 1}` addresses the second instance.

*Proposed:* Role B implements; Role A confirms the port rule; Role C adds the IP and instance fields to the UI.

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
- Incoming messages are received and stored in in-memory chat history. Messages sent by this instance are stored in the same history with `direction: "out"`. The history is delivered to a connecting browser in the `init` event (section 5.5).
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
| Several packet timers expire before an ACK | Retransmit every expired packet; reduce `cwnd` and `ssthresh` once per loss episode (section 4.4). | A |
| Empty file (`total_chunks` is `0`) | Send META and FIN with no DATA; show `0 / 0 chunks` and 100% only on `transfer_done` (section 4.5). | A / C |
| Invalid manual peer (`add_peer`) | Reject it and emit `error` with code `invalid_peer` (section 6.4). | B / C |
| Browser connects or refreshes | Send `init` with current state (section 5.5). | B / C |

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
| Initial state | A browser opened or refreshed after the last update receives `init` with `self`, `peers`, `faults` and `chat_history`. |
| Manual peer ports | `add_peer` with `{ip, instance}` reaches the instance on the calculated chat and data ports; invalid input produces `invalid_peer`. |
| Concurrent timeouts | When several timers expire before an ACK, every packet is retransmitted but `cwnd` is reduced once per loss episode. |
| Empty file | A 0-byte file transfers, produces `transfer_done`, and the UI shows 100% without dividing by zero. |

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

**Document Status:** Draft v1.2 — Awaiting team approval.

### Revision History

| Version | Change |
|---|---|
| 1.1 | Incorporated the five agreed contract fixes. |
| 1.2 | Added the `init` event (5.5), manual peer entry with `instance` (6.4), the congestion rule for concurrent timeouts (4.4), the empty-file rule (3.4) and the progress display rule (4.5). Added the `peer_id` field to `chat_message`. |

**End of Contract**