# Technologies and Tools

| Technology | Used for | Why it was chosen |
|---|---|---|
| Python 3.10+ (3.13 used) | All backend code | Readable, cross-platform, and its standard library covers sockets, threads, binary packing and checksums |
| `socket` module (UDP and TCP) | Discovery, chat and file transfer | Direct control of the protocols, which is the aim of the course |
| `threading` | Concurrent discovery, chat and transfers | Simple model that works with blocking sockets |
| `struct`, `zlib` | Packet header packing and CRC32 checksum | Standard library, no extra dependency |
| Flask 3.1 | Serving the dashboard and `POST /upload` | Small and easy to explain |
| Flask-SocketIO 5.7 (threading mode) | Real-time events to the browser | Works with plain threads, no async framework needed |
| python-socketio, python-engineio, simple-websocket | Socket.IO and WebSocket support | Required by Flask-SocketIO |
| Socket.IO client 4.7.5 (stored locally) | Browser side of the real-time connection | Works without internet |
| HTML, CSS, JavaScript, Canvas | Dashboard, animation and graph | No build step, runs in any browser |
| requests, websocket-client | `tools/event_logger.py` | Client libraries for the event logger |
| pytest | Automated tests | Simple test runner (21 tests pass) |
| Git and GitHub | Version control, branches `dev-transport`, `dev-app`, `dev-web`, and pull requests into `main` | Separate branches kept each role's work isolated |
| Wireshark | Capturing a transfer to show our header inside UDP packets | Standard packet analyser |
| VS Code and PowerShell | Development environment | Used by the whole team |
| AI assistants (Claude, ChatGPT, OpenCode) | Code and documentation assistance | Every prompt is logged in `docs/prompt-history.md` |

## Tested with

Windows 11, Python 3.13.9, Flask 3.1.3, Flask-SocketIO 5.7.2, python-socketio 5.19.0, python-engineio 4.15.2, simple-websocket 1.1.0, requests 2.34.2.