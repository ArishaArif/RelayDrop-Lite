# Day 5 Wi-Fi / Discovery Test Results (Role B, Network Application)

## 1. Header

- **Date:** 2026-12-25
- **Branch:** `dev-app`
- **Commit:** `a23617caa41a89d024852138826bbf899a19d382` plus the uncommitted changes described in section 2
  (read directly from `.git/HEAD` and `.git/refs/heads/dev-app`; no git command was run)
- **OS:** Microsoft Windows 11 Pro, Version 10.0.26300, Build 26300
- **Python:** Python 3.13.9 (`venv\Scripts\python.exe`)
- **Key packages in venv:** Flask 3.1.3, Flask-SocketIO 5.7.2, python-socketio 5.19.0, python-engineio 4.15.2, requests 2.34.2, simple-websocket 1.1.0
- **Wi-Fi IPv4 address of this machine (from `ipconfig`):** `192.168.1.12` (Wi-Fi adapter; Ethernet adapter also present at `192.168.56.1`)

## 2. Environment and scope

**This was a SINGLE-MACHINE simulation.** Every "peer" was a separate `run.py` process on this one Windows 11 laptop. There were no second computer and no traffic over a real Wi-Fi link. These tests validate the application logic, port assignments, same-host discovery, chat, file transfer/hash integrity, and the manual `add_peer` fallback. They do **not** validate real Wi-Fi behaviour such as client/AP isolation, another computer's firewall, or real network latency and loss.

**Two-device Wi-Fi test: NOT PERFORMED, pending**

Code changes tested:

- `run.py`: added the `--no-discovery` flag (`action="store_true"`, help text "do not broadcast or listen; peers must be added manually (for testing add_peer)") and called `start_services(args.instance, discovery_enabled=not args.no_discovery)`.
- `app/server.py`: changed `start_services(instance)` to `start_services(instance, discovery_enabled=True)`. The existing `try: discovery.start() except RuntimeError: chat.stop(); raise` block is now inside `if discovery_enabled:`; the `else` branch prints `[discovery] disabled: add peers manually in the page`.
- `app/transfer.py` (uncommitted FIN-ACK fix, re-tested in section 5): added `RECEIVER_LINGER = 4.0` and delayed the `_LegacyReceiver` restart with a 4.0 s timer after `File received successfully`, so the receiver stays alive long enough to re-ACK a repeated FIN before restarting.
- `python -m py_compile run.py app\server.py` completed successfully.

Test driver: a temporary Python script outside the repo (in `%LOCALAPPDATA%\Temp\opencode\relaydrop_wifi_test\`) drove the app without a browser using the python-socketio client (`add_peer`, `send_chat`, `set_faults`, and listening to `init`, `peers`, `chat_message`, `event`, `received_file`, `error`) and HTTP `POST /upload` with fields `file` and `peer_id`. `duration_s` was read from the sender's `transfer_done` event. Sent and received files were compared with SHA-256.

Test D methodology note: because the 100 ms delay is applied per DATA packet and per ACK, each faulted 1 MiB transfer takes about 6.5–7.2 minutes on this machine. Run 1 ran alone on instances 0→1 with normal discovery (sequential harness). Runs 2–5 were then run **concurrently** on four independent instance pairs (2→3, 4→5, 6→7, 8→9), each pair started with `--no-discovery` and manual `add_peer` to `127.0.0.1`, with each sender set to `set_faults` 15% loss / 100 ms delay and starts staggered 3 s apart to avoid received-filename collisions. This was a time-saving deviation from running all five sequentially on one pair; all five are real 1 MiB transfers under the requested fault settings.

Test files (random bytes, generated once in the temp folder):

| File | Size (bytes) | SHA-256 |
| --- | --- | --- |
| `wifi_test_5mb.bin` | 5,242,880 (5 MiB) | `4460e9922029124d322693711fa4ea46ed4c51e213af8e3346cdb979c5887248` |
| `wifi_test_1mb.bin` | 1,048,576 (1 MiB) | `9e22c575d38be4901f052469f617285259da4d47c885b9e214bf0fcd37ca37e4` |

Same-host discovery note: on this multi-homed machine, broadcast discovery from both instances reported the peer IP as `192.168.56.1` (the Ethernet/virtual adapter), not the Wi-Fi address `192.168.1.12`. This is a same-host source-interface selection detail and is one reason a real two-laptop test is still required.

## 3. Results table

| Test | Steps | Expected | Observed | PASS/FAIL |
| --- | --- | --- | --- | --- |
| A1 – normal discovery (2 instances) | Start `run.py` (instance 0) and `run.py --instance 1`; connect Socket.IO clients and wait for peer lists | Both instances discover each other | Mutual discovery confirmed. Instance 0 first saw `Firefly-14-G7#1` 1.841 s after its launch (0.787 s after both were launched); instance 1 first saw `Firefly-14-G7` 1.777 s after its launch. Peer IP reported as `192.168.56.1` on both sides. | PASS |
| A2 – chat both ways | Instance 0 emits `send_chat` to instance 1, then instance 1 to instance 0 | `chat_message` arrives on the other instance each way | 0 → 1 delivered in 0.060 s; 1 → 0 delivered in 0.051 s; both texts and sender names correct. | PASS |
| A3 – 5 MiB instance 0 → instance 1 | `POST /upload` on instance 0 (`wifi_test_5mb.bin`, peer = instance 1); read `transfer_done` and `received_file`; compare SHA-256 | Transfer completes; SHA-256 matches | `duration_s` = 1.1580056 s; sender events: `sent` 5243, `ack` 5243, `drop` 0, `retransmit` 0, `timeout` 0, `cwnd` 5244, `transfer_start` 1, `transfer_done` 1; `retransmissions` 0. Received `wifi_test_5mb.bin` (5,242,880 bytes). SHA-256 matched: `4460e9922029124d322693711fa4ea46ed4c51e213af8e3346cdb979c5887248`. | PASS |
| A4 – 5 MiB instance 1 → instance 0 | Same as A3 in the reverse direction from instance 1 | Transfer completes; SHA-256 matches | `duration_s` = 1.0477316 s; sender events: `sent` 5243, `ack` 5243, `drop` 0, `retransmit` 0, `timeout` 0, `cwnd` 5244. Received `wifi_test_5mb_1.bin` (5,242,880 bytes). SHA-256 matched: `4460e9922029124d322693711fa4ea46ed4c51e213af8e3346cdb979c5887248`. | PASS |
| B1 – three-instance discovery | Start `run.py --instance 0`, `--instance 1`, `--instance 2`; check each peer list | Each instance lists the other two | Instance 0 listed `Firefly-14-G7#1`, `Firefly-14-G7#2`; instance 1 listed `Firefly-14-G7`, `Firefly-14-G7#2`; instance 2 listed `Firefly-14-G7`, `Firefly-14-G7#1`. All peer IPs reported as `192.168.56.1`. | PASS |
| B2 – 1 MiB instance 2 → instance 0 | `POST /upload` on instance 2 (`wifi_test_1mb.bin`, peer = instance 0); check `transfer_done`, `received_file`, SHA-256 | Transfer completes; SHA-256 matches | `duration_s` = 0.2986195 s; sender events: `sent` 1049, `ack` 1049, `drop` 0, `retransmit` 0, `timeout` 0, `cwnd` 1050. Received `wifi_test_1mb.bin` (1,048,576 bytes). SHA-256 matched: `9e22c575d38be4901f052469f617285259da4d47c885b9e214bf0fcd37ca37e4`. (`received_file.from` was `"Unknown peer"` — pre-existing sender-label limitation, see section 4.) | PASS |
| C1 – discovery disabled, empty peer lists | Start `run.py --no-discovery` and `run.py --instance 1 --no-discovery`; wait 10 s; read peer lists | Logs show discovery disabled; both peer lists stay empty | Startup logs on both contained `[discovery] disabled: add peers manually in the page`. After 10 s, instance 0 peers `[]` and instance 1 peers `[]`. | PASS |
| C2 – invalid `add_peer` inputs | Emit `add_peer` `{ip: "not-an-ip", instance: 1}` then `{ip: "127.0.0.1", instance: 150}` on instance 0 | `error` event with `invalid_peer`; peer list unchanged | Bad IP returned `{code: "invalid_peer", message: "Peer IP must be valid IPv4 and instance must be 0-99."}` in 0.051 s. Instance 150 returned the same error event in 0.050 s. Peer lists on both instances remained `[]` after both invalid inputs. | PASS |
| C3 – manual loopback (`127.0.0.1`) + chat + 5 MiB | Emit `add_peer` `{ip: "127.0.0.1", instance: 1}` on instance 0 and `{ip: "127.0.0.1", instance: 0}` on instance 1; chat both ways; send 5 MiB from instance 0 to instance 1 | Peers added; chat works both ways; 5 MiB transfer completes with matching hash | Peer lists updated in 0.051 s: instance 0 saw `manual-127.0.0.1-1` (`127.0.0.1#1`), instance 1 saw `manual-127.0.0.1-0` (`127.0.0.1`). Chat 0 → 1 in 0.051 s and 1 → 0 in 0.051 s. Transfer `duration_s` = 2.1502761 s; events: `sent` 5243, `ack` 5243, `drop` 0, `retransmit` 0, `timeout` 0, `cwnd` 5244. Received `wifi_test_5mb_4.bin` (5,242,880 bytes); SHA-256 matched (`4460e992…5887248`). | PASS |
| C4 – manual Wi-Fi IPv4 (`192.168.1.12`) + chat + 5 MiB | Fresh instances with `--no-discovery`; `add_peer` to `192.168.1.12` (instance 1 on instance 0, instance 0 on instance 1); chat both ways; send 5 MiB from instance 0 to instance 1 | Peers added via real Wi-Fi IPv4; chat works both ways; 5 MiB transfer completes with matching hash | Discovery-disabled log present on both. Peer lists updated in 0.051 s: instance 0 saw `manual-192.168.1.12-1` (`192.168.1.12#1`), instance 1 saw `manual-192.168.1.12-0` (`192.168.1.12`). Chat 0 → 1 in 0.050 s and 1 → 0 in 0.051 s. Transfer `duration_s` = 1.1286571 s; events: `sent` 5243, `ack` 5243, `drop` 0, `retransmit` 0, `timeout` 0, `cwnd` 5244. Received `wifi_test_5mb_5.bin` (5,242,880 bytes); SHA-256 matched (`4460e992…5887248`). | PASS |
| D1 – stress, 15% loss + 100 ms delay, 1 MiB × 5 | Run 1: `set_faults` `{loss_percent: 15, delay_ms: 100}` on instance 0, send `wifi_test_1mb.bin` to instance 1. Runs 2–5: same faults on concurrent pairs 2→3, 4→5, 6→7, 8→9 (manual `add_peer` to `127.0.0.1`, starts staggered 3 s), one 1 MiB transfer per pair. Check each `transfer_done`/`transfer_failed`, events, and SHA-256 | Record how many of the 5 attempts succeed and any `transfer_failed` reasons | **4 of 5 succeeded; 1 failed.** Run 1: `duration_s` = 431.4575 s, `sent` 885, `ack` 1049, `drop` 451, `retransmit` 451, `timeout` 451, `retransmissions` 451, received `wifi_test_1mb_1.bin`, hash matched. Run 2 (2→3): `duration_s` = 405.8935 s, `sent` 884, `ack` 1049, `drop` 406, `retransmit` 406, `timeout` 406, `retransmissions` 406, received `wifi_test_1mb_2.bin`, hash matched. Run 3 (4→5): **`transfer_failed`**, reason `Eight consecutive timeouts while waiting for FIN ACK.` at t = 418.8500 s, `sent` 902, `ack` 1049, `drop` 374, `retransmit` 380, `timeout` 381; receiver still finished `wifi_test_1mb_3.bin` (1,048,576 bytes, hash matched). Run 4 (6→7): `duration_s` = 390.0387 s, `sent` 890, `ack` 1049, `drop` 405, `retransmit` 405, `timeout` 405, `retransmissions` 405, received `wifi_test_1mb_4.bin`, hash matched. Run 5 (8→9): `duration_s` = 415.2746 s, `sent` 892, `ack` 1049, `drop` 386, `retransmit` 386, `timeout` 386, `retransmissions` 386, received `wifi_test_1mb_5.bin`, hash matched. All received 1 MiB files had SHA-256 `9e22c575d38be4901f052469f617285259da4d47c885b9e214bf0fcd37ca37e4`. | 4 of 5 succeeded, 1 finding |

## 4. What failed and how it was fixed

- **Application failures in Tests A–C:** None observed. Every expected check in Tests A, B and C passed.
- **Test-harness issue during Test C (not an application bug):** the first Test C run passed the label `"loopback"` while the harness checked for `"127.0.0.1"`, so the 10-second empty-list wait and both invalid `add_peer` checks were silently skipped. The harness condition was corrected and the whole of Test C was re-run from scratch; the results in the table are from the corrected run. No application file was changed for this.
- **Test B observation (pre-existing, not fixed):** receiver's `received_file` event reported `"from": "Unknown peer"` when three instances were present. `app/transfer.py` `_announce_received` only names the sender when exactly one peer exists. This was already noted in the Day 4 follow-up; `app/transfer.py` was outside the files allowed for this task, so it was not edited. It did not affect transfer completion or hash verification.
- **Received-file naming:** because earlier test files already existed in `received/`, the receiver saved later copies with `_N` suffixes (`wifi_test_5mb_4.bin`, `wifi_test_5mb_5.bin`, etc.) through its existing `get_available_filename` logic. This is expected deduplication behaviour, not a failure; hashes were compared against the actual received file reported in `received_file`.
- **Test D failure — 1 of 5 faulted 1 MiB transfers reported `transfer_failed` after the receiver had already completed the file:** Run 3 (instances 4→5, parallel) ended with `transfer_failed`, reason `Eight consecutive timeouts while waiting for FIN ACK.` at t = 418.8500 s. Despite that, instance 5 logged `File received successfully` and `[transfer] received wifi_test_1mb_3.bin (1048576 bytes)`, and `received/wifi_test_1mb_3.bin` is complete (1,048,576 bytes) with the correct SHA-256 (`9e22c575…ca37e4`). Cause: the app/transfer.py receiver wrapper (Role B) restarted the receiver immediately after the file completed, so a repeated FIN got no ACK. The sender then retransmitted FIN to the closed port and failed after 8 consecutive timeouts. This finding was fixed after the original Day 5 run; the fix and its re-test are in section 5. The other 4 attempts in the original run completed with matching hashes (see table).
- **Other than Test D run 3, no application failures occurred in Tests A–C.**

## 5. Fix applied and re-test

**Fix:** in `app/transfer.py`, `RECEIVER_LINGER = 4.0` s was added before the restart. Instead of stopping and restarting the receiver immediately on `File received successfully`, `_LegacyReceiver` now starts a 4.0 s `threading.Timer` and only then sets the old receiver's stop event and spawns the replacement. The receiver therefore stays listening during that 4.0 s window and can re-ACK a repeated FIN if the original FIN ACK was lost. The file is still announced immediately through `received_file`; only the receiver restart is delayed by 4.0 s.

**Re-test setup:** single machine, normal discovery (`python run.py` and `python run.py --instance 1`), python-socketio client + HTTP `POST /upload`. Random file `finack_retest_100kb.bin` of 102,400 bytes, SHA-256 `d212608d2ac3e5cbf37254b821aeb9ca647035f9934dea0852e0545b7d28dbfb`. `set_faults` `{loss_percent: 30, delay_ms: 0}` on instance 0. The file was sent from instance 0 to instance 1 15 times in a row, waiting for `transfer_done` or `transfer_failed` each time and waiting 5 seconds between runs. Faults log confirmed `[faults] loss=30.0% delay=0.0ms`.

| Run | Outcome | duration_s | transfer_failed reason | Received SHA-256 matches original? |
| --- | --- | --- | --- | --- |
| 1 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 2 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 3 | `transfer_done` | 14.3957491 s | — | Yes (`finack_retest_100kb.bin`, 102,400 bytes) |
| 4 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 5 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 6 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 7 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 8 | `transfer_done` | 12.9889674 s | — | Yes (`finack_retest_100kb_1.bin`, 102,400 bytes) |
| 9 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 10 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 11 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 12 | `transfer_done` | 16.7803915 s | — | Yes (`finack_retest_100kb_2.bin`, 102,400 bytes) |
| 13 | `transfer_done` | 22.5325642 s | — | Yes (`finack_retest_100kb_3.bin`, 102,400 bytes) |
| 14 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |
| 15 | `transfer_failed` | — | `Eight consecutive timeouts.` | No (no `received_file` event) |

**Total success count: 4 of 15** (`transfer_done`, all 4 with matching SHA-256). 11 of 15 ended with `transfer_failed` and reason `Eight consecutive timeouts.` All 11 failures happened in the DATA phase before the receiver completed the file (no `received_file` event); none had the previously seen FIN-ACK failure reason `Eight consecutive timeouts while waiting for FIN ACK.` A 56,000-byte partial leftover `received/finack_retest_100kb_4.bin` remained from the failed runs after the last success.

30% loss is outside the tested range. Failures there are the 8-consecutive-timeout rule in the DATA phase, and only 4 runs reached the FIN phase, so that run does not by itself prove the fix

## 6. Re-test 2: 15% loss, 30 runs

Single-machine re-test with normal discovery (`python run.py` and `python run.py --instance 1`), python-socketio client and HTTP `POST /upload`. Random file `finack_retest2_100kb.bin`, 102,400 bytes, SHA-256 `626a7f032bfe6cfba78af21ff3984fab5d2e21d9d25650ef30e230015abd77d6`. `set_faults` `{loss_percent: 15, delay_ms: 0}` on instance 0 (log confirmed `[faults] loss=15.0% delay=0.0ms`). The file was sent from instance 0 to instance 1 30 times in a row, waiting for `transfer_done` or `transfer_failed` each time and waiting 3 seconds between runs. `duration_s` values are from `transfer_done`, rounded to 7 decimal places.

| Run | Outcome | duration_s | transfer_failed reason | Received SHA-256 matches original? |
| --- | --- | --- | --- | --- |
| 1 | `transfer_done` | 5.6535979 s | — | Yes |
| 2 | `transfer_done` | 10.9399889 s | — | Yes |
| 3 | `transfer_done` | 11.6627858 s | — | Yes |
| 4 | `transfer_done` | 6.1374084 s | — | Yes |
| 5 | `transfer_done` | 7.2370691 s | — | Yes |
| 6 | `transfer_done` | 9.9999237 s | — | Yes |
| 7 | `transfer_done` | 8.1450599 s | — | Yes |
| 8 | `transfer_done` | 10.3011259 s | — | Yes |
| 9 | `transfer_done` | 8.9526986 s | — | Yes |
| 10 | `transfer_done` | 12.1089078 s | — | Yes |
| 11 | `transfer_done` | 10.8018946 s | — | Yes |
| 12 | `transfer_done` | 11.0094366 s | — | Yes |
| 13 | `transfer_done` | 7.7933309 s | — | Yes |
| 14 | `transfer_done` | 10.9593697 s | — | Yes |
| 15 | `transfer_done` | 9.2914193 s | — | Yes |
| 16 | `transfer_done` | 5.0882435 s | — | Yes |
| 17 | `transfer_done` | 11.1142968 s | — | Yes |
| 18 | `transfer_done` | 8.5470501 s | — | Yes |
| 19 | `transfer_done` | 8.4663788 s | — | Yes |
| 20 | `transfer_done` | 9.7509095 s | — | Yes |
| 21 | `transfer_done` | 8.8393170 s | — | Yes |
| 22 | `transfer_done` | 8.4084209 s | — | Yes |
| 23 | `transfer_done` | 12.4672734 s | — | Yes |
| 24 | `transfer_done` | 10.2609151 s | — | Yes |
| 25 | `transfer_done` | 8.6198592 s | — | Yes |
| 26 | `transfer_done` | 7.7044526 s | — | Yes |
| 27 | `transfer_done` | 8.2133429 s | — | Yes |
| 28 | `transfer_done` | 5.8698670 s | — | Yes |
| 29 | `transfer_done` | 7.6098487 s | — | Yes |
| 30 | `transfer_done` | 9.6483091 s | — | Yes |

**Totals:** 30 of 30 runs succeeded (`transfer_done`), and all 30 received files matched the original SHA-256. `transfer_failed` count: 0. FIN-ACK failures: 0. DATA-phase failures: 0. Other failures: 0. The 30 received files were `finack_retest2_100kb.bin` and `finack_retest2_100kb_1.bin` through `finack_retest2_100kb_29.bin`, each 102,400 bytes.

## 7. Firewall checklist for the real two-laptop test

Perform on **both** laptops (replace `50002` with `50002 + 10 × instance` if a non-zero instance is used):

- [ ] Windows network profile is **Private** on the Wi-Fi network (Settings → Network & Internet → Wi-Fi → network properties → Private).
- [ ] Allow inbound **UDP 50000** (discovery broadcast) on the Private profile.
- [ ] Allow inbound **UDP 50002** (file data, default instance 0) on the Private profile.
- [ ] Allow inbound **TCP 50001** (chat, default instance 0) on the Private profile.
- [ ] Allow the Python executable running `run.py` (or add the program-specific rules) through Windows Defender Firewall; check any third-party firewall/antivirus as well.
- [ ] Verify rules on both machines, e.g. `Get-NetFirewallRule` / `New-NetFirewallRule -DisplayName "RelayDrop UDP 50000" -Direction Inbound -Protocol UDP -LocalPort 50000 -Profile Private -Action Allow` (repeat for UDP 50002 and TCP 50001).
- [ ] Same subnet and **client/AP isolation OFF** on the Wi-Fi router (disable guest-network isolation; do not use a "guest" SSID that isolates clients).
- [ ] Confirm the laptops can reach each other (`ping <other-laptop-Wi-Fi-IP>`) and that both use Wi-Fi addresses (disable VPN/virtual adapters if discovery reports the wrong interface).
- [ ] **Phone hotspot as fallback** if the router blocks broadcast or has client isolation: connect both laptops to the phone hotspot; note Windows may mark the hotspot as Public, so set it to Private or apply the same firewall rules to that profile.
- [ ] If broadcast is still blocked, test the manual fallback: start both with `--no-discovery` and enter the other laptop's Wi-Fi IP and instance number on the page (or via `add_peer`), then verify chat and the 5 MB transfer hash.

## 8. Limitations and next steps

- All Day 5 results are from one machine. Real Wi-Fi client isolation, a second laptop's firewall, radio latency/loss, and cross-device discovery remain unverified until the two-device test is performed.
- On a multi-homed Windows host, UDP broadcast discovery was received with source IP `192.168.56.1` (non-Wi-Fi adapter) even though the Wi-Fi IPv4 is `192.168.1.12`. On the real test, disable unrelated adapters/VPNs or use the manual `add_peer` fallback with the peer's Wi-Fi IP.
- Preexisting receiver integration debt remains in `app/transfer.py`: `received_file.from` still shows `"Unknown peer"` when more than one peer is known, and `USE_PRINT_WRAPPER = True` still routes through the print-parsing legacy wrapper (now with the 4.0 s `RECEIVER_LINGER` delay before restart) rather than `start_receiver(..., emit_event)`.
- Test D's 100 ms delay is applied per DATA and per ACK in `transport/faults.py`, so each 1 MiB faulted transfer takes 6.5–7.2 minutes; runs 2–5 were therefore run concurrently on separate instance pairs rather than all five sequentially on one pair.
- The FIN-ACK failure from Test D (a repeated FIN got no ACK because the receiver restarted immediately) was fixed with `RECEIVER_LINGER = 4.0` and re-tested with 15 × 100 KB at 30% loss. The re-test produced 4/15 successes and 11 `transfer_failed` outcomes with `Eight consecutive timeouts.` in the DATA phase, not the FIN-ACK reason. Under 30% loss the existing 8-consecutive-timeout sender limit and partial receiver state across failed attempts are separate behaviours not addressed by this fix.
- Next steps: perform the real two-laptop Wi-Fi test using the firewall checklist, record discovery time/peer IP, chat both ways, 5 MiB transfer hash in both directions, and the `--no-discovery` + `add_peer` fallback with the second laptop's real Wi-Fi IP; then investigate the 30%-loss DATA-phase failure (`Eight consecutive timeouts.`) and the `Unknown peer` sender label if those remain in scope.
