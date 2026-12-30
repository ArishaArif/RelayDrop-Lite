# System Design and Architecture

## 1. Overview

RelayDrop Lite is a peer-to-peer application. Every computer runs the same program: a Python server that talks to other computers over the network and to a browser dashboard on the same computer. The system is divided into three layers, each built by one team member against a shared contract (`docs/CONTRACT.md`):

- **Browser dashboard (Role C):** the user interface.
- **Network application (Role B):** peer discovery, chat, upload handling, event forwarding and the web server.
- **Transport core (Role A):** reliable file transfer over UDP, congestion control and the fault injector.

## 2. Architecture diagram

```text
+--------------------------------------------------------------+
|                   Browser dashboard (web/)                   |
| peers | chat | transfer | packet view | graph | diagnosis    |
+------------------------------+-------------------------------+
                               |  Socket.IO events
                               |  HTTP POST /upload
+------------------------------v-------------------------------+
|        Flask + Flask-SocketIO server (app/server.py)         |
+-------+-----------------+------------------+-----------------+
        |                 |                  |
+-------v-------+ +-------v--------+ +-------v---------------+
| discovery.py  | | chat.py        | | transfer.py           |
| UDP broadcast | | TCP server     | | upload, events,       |
| peer table    | | and client     | | faults, receiver      |
+-------+-------+ +-------+--------+ +-------+---------------+
        |                 |                  |
        |                 |          +-------v---------------+
        |                 |          | transport/ (Role A)   |
        |                 |          | reliable UDP, window, |
        |                 |          | congestion control    |
        |                 |          +-------+---------------+
        |                 |                  |
========|=================|==================|=================== network
  UDP 50000 broadcast  TCP 50001+10N     UDP 50002+10N
  (to every peer)      (to one peer)     (to one peer)
```

The same stack runs on every computer. The three channels at the bottom are the only traffic between computers.

## 3. Components

| Component | Files | Responsibility |
|---|---|---|
| Dashboard | `web/` | Peer list, chat, file picker, packet animation, congestion graph, statistics, diagnosis |
| Server | `app/server.py`, `run.py` | Serves the page, receives browser commands, forwards events to the browser |
| Discovery | `app/discovery.py` | Broadcasts announcements, keeps the peer table, supports manual peers |
| Chat | `app/chat.py` | TCP server and client, message history |
| Transfer | `app/transfer.py` | Upload handling, background sending, event forwarding, receiver, fault settings |
| Transport | `transport/` | Packet format, sender, receiver, congestion controller, fault injector |
| Tools | `tools/` | Event logger and command-line chat client for testing without the browser |

## 4. Network channels

| Purpose | Protocol | Port | Why this protocol |
|---|---|---|---|
| Peer discovery | UDP broadcast | 50000 (shared) | Peers' addresses are not known yet, and a lost announcement is repeated 2 seconds later |
| Chat | TCP | 50001 + 10 x instance | Messages must arrive complete and in order |
| File data | UDP | 50002 + 10 x instance | The project implements its own reliability, so the behaviour can be studied |
| Web dashboard | HTTP and WebSocket | 8000 + instance | The browser talks to the local server |

Separate ports for separate functions show multiplexing and demultiplexing. The instance number allows several copies on one computer.

## 5. Message flows

### 5.1 Peer discovery

1. Every 2 seconds each instance broadcasts a JSON message `{app, id, name, chat_port, data_port}` to `255.255.255.255:50000`.
2. A listener thread stores each announcement in a peer table with a last-seen time, and ignores announcements with its own `id`.
3. A peer silent for more than 6 seconds is removed.
4. The server sends the updated list to the browser as a `peers` event whenever it changes.
5. If broadcast is blocked, the user can add a peer by IP address and instance number (`add_peer`). Manual peers are not expired.

### 5.2 Chat

1. The browser sends `send_chat {peer_id, text}`.
2. The server looks up the peer's IP address and chat port and opens a TCP connection.
3. It sends one line of JSON `{from, text, ts}` and closes the connection.
4. The receiving server reads the line, stores it in its history (the last 500 messages) and sends `chat_message` to its browser.
5. If the peer has left or cannot be reached, the server returns an `error` event (`peer_not_found` or `peer_unreachable`) and does not crash.

### 5.3 File transfer

1. The browser posts the file and the peer id to `/upload`.
2. The server saves the file in `uploads/<transfer_id>/` and replies `{ok: true, transfer_id}` immediately.
3. A background thread calls the transport's `send_file(path, peer_ip, data_port, emit_event, faults)`.
4. Every packet-level event (`sent`, `ack`, `drop`, `timeout`, `retransmit`, `cwnd`, `transfer_done`, `transfer_failed`) goes through `emit_event`. The server adds the `transfer_id` and forwards it to the browser, which draws it.
5. The receiving computer listens on its data port and saves the file in `received/` without overwriting (`name_1`, `name_2`, and so on). Its server then sends `received_file {file_name, size, from}` to its browser.
6. If the transfer fails, the browser gets `transfer_failed` and an `error` event.

The transport protocol itself is described in the section *Transport Layer Implementation*.

## 6. Browser and server interface

| Direction | Message | Contents |
|---|---|---|
| Server to browser | `init` | Own identity, peers, fault settings and chat history, sent on every connect or refresh |
| Server to browser | `peers` | List of `{id, name, ip}` |
| Server to browser | `chat_message` | `{peer_id, from, text, ts}` |
| Server to browser | `event` | One transport event with `type`, `t` and `transfer_id` |
| Server to browser | `received_file` | `{file_name, size, from}` |
| Server to browser | `error` | `{code, message}` |
| Browser to server | `send_chat` | `{peer_id, text}` |
| Browser to server | `set_faults` | `{loss_percent, delay_ms}` |
| Browser to server | `add_peer` | `{ip, instance}` |
| Browser to server | `POST /upload` | File and `peer_id` |

## 7. Concurrency model

The server runs Flask-SocketIO in threading mode, so ordinary threads and blocking sockets work as they are. Discovery uses three background threads (announce, listen, expire). Chat uses one accept loop and one thread per connection. Each upload starts its own sending thread, and one thread receives files. Shared data (the peer table and chat history) is protected by locks. Only one file transfer runs at a time.

## 8. Error handling

- Invalid input (a bad IP address, an out-of-range loss value, a missing file) returns an `error` event with a code and a message.
- A peer that vanishes mid-transfer ends in `transfer_failed` after the sender's consecutive-timeout limit.
- A port that is already in use stops the start-up with a readable message.
- Ctrl+C stops all threads and releases the ports.

## 9. Design decisions

- **A shared contract first.** Ports, packet format, event names and function signatures were agreed on Day 1, so the three layers could be built in parallel.
- **Sender-side fault injection.** Loss and delay are applied by the sender, so a single page shows the effect of the sliders.
- **Server-assigned transfer id.** The server creates the id and stamps it on every event, so the browser can match events to the transfer it started.
- **Instance numbers.** Shifting the ports allows several copies on one laptop, which made testing possible with one computer.
- **Local vendor files.** The Socket.IO client is stored in `web/vendor/`, so the demo works without internet.

## 10. Limitations

- There is no encryption or authentication, and chat history is kept in memory only.
- Some Wi-Fi networks block broadcast (client isolation). Manual peer entry is the fallback.
- The receiver integration uses a temporary wrapper that reads the transport receiver's status messages, because the receiver does not yet report completion through events.
- The sender name in the received-file notice is "Unknown peer" when more than one peer is listed.
- All tests ran on one computer with several instances. The two-device Wi-Fi test is pending. [Update this line if it is completed.]