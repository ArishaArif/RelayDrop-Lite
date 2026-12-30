# Implementation: Network Application and Server (Role B)

## 1. Overview

The network application connects the browser, the other computers on the network and the transport layer. It is written in Python and located in the `app/` folder, with `run.py` as the entry point and `tools/` for testing. It provides peer discovery, chat, handling of file uploads, forwarding of transport events to the browser, fault settings and error handling.

At start-up, `run.py` reads the instance number and creates the services in a fixed order: the chat server first, so the application never advertises a port it failed to open, then peer discovery, then the file receiver. Finally it starts the Flask-SocketIO web server. When the program stops, all services are shut down and their ports are released.

## 2. Configuration

Ports and timings are defined in `app/config.py`.

| Setting | Value |
|---|---|
| Discovery port | UDP 50000, shared by every instance |
| Chat port | TCP 50001 + 10 x instance |
| File data port | UDP 50002 + 10 x instance |
| Web port | 8000 + instance |
| Announcement interval | 2 seconds |
| Peer timeout | 6 seconds |

The `--instance N` option shifts the ports so that several copies can run on one computer. The `--no-discovery` option turns broadcasting off, which is used to test the manual peer fallback.

## 3. Peer Discovery

Discovery is implemented in `app/discovery.py` and uses three background threads.

- **Announcer:** every 2 seconds it broadcasts a JSON message `{app, id, name, chat_port, data_port}` to `255.255.255.255` on the discovery port. The socket uses `SO_BROADCAST` and `SO_REUSEADDR` (and `SO_REUSEPORT` where the system provides it), so many instances can share the port.
- **Listener:** it receives announcements, ignores messages that are not from RelayDrop Lite and messages carrying its own identifier, and records the sender's IP address and last-seen time in the peer table.
- **Expirer:** every second it removes peers that have been silent for more than 6 seconds.

Each instance generates a UUID, because several instances on one computer share an IP address and need another way to be told apart. The peer table is protected by a lock, and the browser is notified with a `peers` event only when the list actually changes.

**Manual peers.** When broadcast is blocked, the user enters an IP address and an instance number. The server checks that the address is a valid IPv4 address and that the instance is between 0 and 99, calculates the chat and data ports from the instance number, and adds the peer with the identifier `manual-<ip>-<instance>`. Manual peers are not removed by the expiry rule. If discovery later announces an instance with the same IP address and chat port, the discovered entry replaces the manual one.

## 4. Chat

Chat is implemented in `app/chat.py` over TCP.

- Each instance runs a TCP server on its chat port. An accept loop hands every connection to its own thread.
- A message is one line of JSON `{from, text, ts}`. To send a message, the sender looks up the peer's IP address and chat port, connects (3-second timeout), sends the line and closes the connection.
- Text is limited to 2000 characters. The last 500 messages are kept in memory, each with its direction and peer identifier. This history is sent to the browser when it connects or refreshes.
- An incoming message is matched to a known peer by name. If the sender is not yet known, a fallback identifier is used so the message still reaches the browser.
- A message to a peer that is no longer listed raises `peer_not_found`, and one that cannot be reached raises `peer_unreachable`. Both are reported to the browser and never stop the application.

On Windows the chat server deliberately does not set `SO_REUSEADDR`. Otherwise a second copy with the same instance number would silently share the port, and starting it fails with a clear message instead.

## 5. File Transfer Integration

File transfer is handled by the `TransferManager` class in `app/transfer.py`.

**Sending.** The browser posts the file and the peer identifier to `/upload`. The server then:

1. checks that the peer exists, that a file name is present and that no other transfer is running;
2. creates a unique transfer identifier and saves the file in `uploads/<transfer_id>/`;
3. starts a background thread that calls the transport function `send_file(path, peer_ip, data_port, emit_event, faults)`;
4. replies at once with `{ok: true, transfer_id}`, so the page does not wait for the transfer.

Uploads are limited to 200 MB. Only one transfer runs at a time.

**Event forwarding.** The transport layer reports every packet-level event through the `emit_event` callback. The server adds the transfer identifier (and the elapsed time if it is missing) and sends the event to the browser as an `event` message. If a transfer fails and the transport did not report it, the server sends `transfer_failed` itself and also sends an `error` message.

**Fault settings.** The browser's `set_faults` message carries a loss percentage (0 to 100) and a delay (0 to 10000 ms). After validation, the values are applied to the transport's fault injector, which can be changed while a transfer is running.

**Compatibility.** The manager detects whether the transport layer provides the final interface (with `emit_event`). If only an earlier interface is present, it reports the start and the end of the transfer itself, so the application worked during development before the final transport code was available.

## 6. Receiving Files

The receiver listens on the data port and saves files in `received/`, never overwriting an existing file (a suffix `_1`, `_2` is added).

The transport receiver serves one file per start and does not report completion through events. The application therefore uses a small wrapper that watches the two status messages the receiver prints ("Receiving" and "File received successfully"). When a file is complete, the wrapper sends a `received_file` message `{file_name, size, from}` to the browser and restarts the receiver for the next file.

Testing found a defect in the first version of the wrapper. It restarted the receiver immediately, so when the final acknowledgement (FIN ACK) was lost, the sender's repeated FIN received no reply and the transfer was reported as failed although the receiver already had the complete file. The wrapper now keeps the old receiver running for 4 seconds before restarting it. After this change, 30 of 30 test transfers at 15% simulated loss completed with matching SHA-256 hashes.

## 7. Browser Interface

`app/server.py` serves the dashboard, the upload endpoint and a favicon route, and defines the Socket.IO messages.

| Direction | Message | Purpose |
|---|---|---|
| Server to browser | `init` | Own identity, peers, fault settings and chat history, sent when the browser connects |
| Server to browser | `peers`, `chat_message`, `event`, `received_file`, `error` | Live updates |
| Browser to server | `send_chat`, `set_faults`, `add_peer` | User commands |
| Browser to server | `POST /upload` | File and peer identifier |

## 8. Error Handling and Shutdown

- Invalid input is rejected with an `error` message containing a code and a readable text (`invalid_chat`, `invalid_faults`, `invalid_peer`, `invalid_upload`, `invalid_file`, `peer_not_found`, `peer_unreachable`, `transfer_in_progress`, `file_too_large`, `upload_failed`, `transfer_failed`).
- If the chat, data or web port is already in use, the program stops at start-up with a message that names the port.
- If a peer disappears during a transfer, the sender ends the transfer after the transport layer's consecutive-timeout limit, and the browser shows the failure.
- Pressing Ctrl+C stops all threads and releases every port. In testing, both instances closed cleanly in under one second.

## 9. Testing Tools and Results

Two tools allow testing without the browser: `tools/chat_cli.py` (command-line chat) and `tools/event_logger.py` (prints every event sent to the browser). Single-computer tests with several instances showed:

- peers found each other within about 2 seconds, and chat messages arrived in about 0.05 seconds;
- a 5 MiB file transferred in about 1.1 seconds with a matching SHA-256 hash, in both directions;
- manual peer entry worked with discovery switched off, on both `127.0.0.1` and the computer's Wi-Fi address;
- three instances discovered each other and exchanged files.

These tests ran on one computer, so they do not cover real Wi-Fi behaviour such as client isolation. The two-device test remains to be done.

## 10. Main Modules

| Module | Responsibility |
|---|---|
| `run.py` | Entry point, command-line options, start-up and shutdown |
| `app/config.py` | Ports and timings |
| `app/discovery.py` | Broadcast announcements, peer table, manual peers |
| `app/chat.py` | TCP chat server and client, message history |
| `app/transfer.py` | Upload handling, background sending, event forwarding, receiver wrapper, fault settings |
| `app/server.py` | Web server and Socket.IO messages |
| `tools/chat_cli.py` | Command-line chat client |
| `tools/event_logger.py` | Event printer for testing |
