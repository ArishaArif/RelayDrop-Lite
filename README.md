# RelayDrop Lite

Peer-to-peer chat and reliable file transfer over UDP, with a live browser dashboard that shows packets, the congestion window and a rule-based diagnosis. Built for Computer Networks (Section F2).

## What it does

- **Peer discovery:** instances on the same network find each other with UDP broadcast.
- **Chat:** messages between peers over TCP, with history kept in memory.
- **Reliable file transfer over UDP:** sliding window (Selective Repeat), adaptive timeout, slow start and congestion avoidance, receiver flow control.
- **Fault injection:** a loss slider and a delay slider make the protocol's reaction visible.
- **Live dashboard:** packet animation, congestion graph, statistics and a diagnosis box.

## Requirements

- Python 3.10 or newer
- A modern browser
- Windows, macOS or Linux

## Install

```bash
git clone https://github.com/ArishaArif/RelayDrop-Lite.git
cd RelayDrop-Lite
python -m venv venv
```

Activate the virtual environment:

| System | Command |
|---|---|
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| macOS / Linux | `source venv/bin/activate` |

Then install the dependencies:

```bash
pip install -r requirements.txt
```

On Windows, if PowerShell refuses to run the activate script, run `Set-ExecutionPolicy -Scope Process Bypass` first.

## Run

```bash
python run.py
```

You should see `RelayDrop Lite running at http://localhost:8000`. Open that address in your browser.

Run the same command on a second computer on the same network. Each dashboard lists the other computer within a few seconds. Click a peer to chat, or choose a file to send it.

## Ports

| Purpose | Protocol | Port |
|---|---|---|
| Peer discovery | UDP (broadcast) | 50000, shared by every instance |
| Chat | TCP | 50001 + 10 x instance |
| File data | UDP | 50002 + 10 x instance |
| Web dashboard | HTTP and WebSocket | 8000 + instance |

Ports are set in `app/config.py`.

## Run two or three copies on one laptop

Give each copy its own instance number. The chat, data and web ports shift automatically, and the discovery port stays shared.

```bash
python run.py                 # http://localhost:8000
python run.py --instance 1    # http://localhost:8001
python run.py --instance 2    # http://localhost:8002
```

Open each address in its own browser tab. The copies discover each other and you can chat and send files between them. Files you receive are saved in the `received/` folder, and the files you upload are kept in `uploads/`. Both folders are shared by all copies on the same machine.

## Add a peer manually

Some Wi-Fi networks block broadcast, so peers never appear automatically. In that case use the manual peer field in the dashboard: enter the other computer's IP address and its instance number (0 unless it was started with `--instance`).

To test this without a second computer, turn discovery off:

```bash
python run.py --no-discovery
python run.py --instance 1 --no-discovery
```

Then add `127.0.0.1` with instance `1` on the first copy and `127.0.0.1` with instance `0` on the second.

## Using the dashboard

1. **Peers:** click a peer to select it.
2. **Chat:** type a message and send it. History is restored if you refresh the page.
3. **Transfer:** choose a file. The progress bar reaches 100% when the transfer is confirmed complete.
4. **Controls:** the **Packet loss** and **Link delay** sliders affect the packets this copy sends.
5. **Packet View, Congestion Graph and Diagnosis:** update live while a file is being sent.

Tip for demos: keep packet loss at or below about 15% and use small files (a few hundred KB) while faults are on. A large file under heavy loss and delay can take several minutes, and at very high loss the sender gives up after 8 consecutive timeouts.

## Helper tools

| Tool | Command | What it does |
|---|---|---|
| Event logger | `python tools/event_logger.py [--instance N]` | Prints every message the server sends to the browser (needs the server running) |
| Chat CLI | `python tools/chat_cli.py --instance N` | Command-line chat client, no browser needed |

## Tests

```bash
pip install pytest
python -m pytest -q
```

## Troubleshooting

| Problem | What to check |
|---|---|
| Peers do not appear | Both computers must be on the same network. Check the firewall (below), and note that campus Wi-Fi often blocks broadcast (client isolation). Try a phone hotspot, or add the peer manually. |
| Windows firewall popup | Allow Python on **Private** networks. Make sure the Wi-Fi network profile is set to Private. |
| Firewall rules by hand | Allow inbound UDP 50000 and 50002, and TCP 50001 (add 10 per instance number for extra copies). |
| "Cannot start the chat server ... port in use" | Another copy with the same `--instance` is already running. Close it or choose a different instance number. |
| "Cannot start the web server ... port in use" | Another program is using port 8000 (or 8000 + instance). Close it or use `--instance`. |
| Wrong IP shown for a peer | Virtual adapters (VirtualBox, VPN) can send the broadcast from the wrong address. Disable them, or add the peer manually with its Wi-Fi IP. |
| A transfer fails with "Eight consecutive timeouts" | Loss is too high, or the peer disappeared. Lower the loss slider and try again. |
| The page looks cut off | Use the browser zoom (Ctrl and minus). |

## Project structure

| Folder | Contents |
|---|---|
| `transport/` | Reliable UDP protocol, congestion control, fault injector and tests (see `transport/README.md`) |
| `app/` | Discovery, chat, transfer integration, Flask and Socket.IO server, configuration |
| `web/` | Dashboard (HTML, CSS, JavaScript) |
| `tools/` | Event logger and chat CLI |
| `docs/` | Contract, report sections, test results and screenshots |

The shared message and event definitions are in `docs/CONTRACT.md`.

## Team

| Role | Area |
|---|---|
| A | Transport core (`transport/`) |
| B | Network application and server (`app/`, `run.py`, `tools/`) |
| C | Visualization and diagnosis (`web/`) |