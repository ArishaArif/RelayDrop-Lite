# RelayDrop Lite — Transport Layer

**Role:** A — Transport Core  
**Course:** Computer Networks  
**Protocol:** Reliable File Transfer over UDP  
**Branch:** `dev-transport`

---

## 1. Overview

The transport layer implements reliable file transfer over UDP for RelayDrop Lite.

UDP provides connectionless communication with low overhead, but it does not guarantee packet delivery, ordering, or retransmission. This module adds reliability mechanisms on top of UDP to support dependable file transfers, even when packets are lost or arrive out of order.

The transport layer was developed incrementally across six development days, progressing from basic packet communication to a Selective Repeat protocol with adaptive retransmission, congestion control, receiver flow control, fault injection, and edge-case testing.

### Main Features

- Custom UDP packet format with CRC32 validation.
- File metadata exchange and chunk-based transfer.
- Selective Repeat sliding-window protocol.
- Out-of-order packet buffering.
- Individual packet retransmission after timeout.
- Adaptive Retransmission Timeout (RTO).
- Karn's algorithm for RTT estimation.
- Simulated packet loss and delay.
- TCP-style congestion control.
- Receiver flow control.
- SHA-256 file integrity verification.
- Failure handling after consecutive timeouts.

---

## 2. Transport Protocol

### 2.1 Packet Format

The transport layer uses a custom binary packet format.

| Field | Description |
|---|---|
| Type | Identifies the packet type |
| Sequence Number | Identifies the packet sequence |
| Length | Payload length |
| Checksum | CRC32 checksum |
| Payload | Optional packet data |

The packet header uses the Python struct format:

```python
!BIII
```

Header size: **13 bytes**

Maximum payload size: **1000 bytes**

Maximum UDP datagram size: **1013 bytes**

### 2.2 Packet Types

The protocol uses the following packet types:

- `META` — Sends file metadata to the receiver.
- `DATA` — Carries a file chunk.
- `ACK` — Acknowledges a received packet.
- `FIN` — Signals completion of file transmission.

### 2.3 Sequence Number Rules

| Packet | Sequence Number |
|---|---|
| META | `0xFFFFFFFF` |
| DATA | `0` to `n-1` |
| FIN | `n` |

The receiver acknowledges packets using the corresponding sequence number.

### 2.4 File Metadata

The sender transmits metadata as JSON containing:

```json
{
    "file_name": "example.txt",
    "file_size": 5000,
    "total_chunks": 5
}
```

The receiver uses this information to reconstruct the original file.

Empty files are supported. An empty file is transferred using META followed by FIN, without any DATA packets.

---

## 3. Development Progress

### Day 1 — Basic UDP Communication

The first development stage established the basic transport protocol.

Implemented:

- Custom packet structure.
- Packet serialization and deserialization.
- CRC32 checksum generation and validation.
- Basic UDP sender and receiver.
- File metadata transmission.
- File chunking and reconstruction.
- Initial protocol unit tests.

The purpose of this stage was to establish a working foundation for reliable file transfer.

### Day 2 — Selective Repeat Sliding Window

The second stage introduced Selective Repeat instead of relying only on Stop-and-Wait transmission.

Implemented:

- Sliding-window transmission.
- Individual packet acknowledgements.
- Out-of-order packet buffering.
- Duplicate packet handling.
- Retransmission of unacknowledged packets.
- Receiver window management.
- Empty-file handling.

The sender can transmit multiple packets without waiting for every individual acknowledgement, improving throughput compared with Stop-and-Wait.

### Day 3 — Adaptive Timeout and Fault Injection

The third stage focused on handling unreliable network conditions.

Implemented:

- RTT measurement.
- Adaptive Retransmission Timeout (RTO).
- Exponential weighted moving average for RTT estimation.
- RTT variation estimation.
- Karn's algorithm to avoid using retransmitted packets for RTT samples.
- Configurable packet loss simulation.
- Configurable packet delay simulation.
- Timeout and retransmission event reporting.

The RTO estimator uses:

| Parameter | Value |
|---|---:|
| Alpha | 0.125 |
| Beta | 0.25 |
| Initial RTO | 1 second |
| Minimum RTO | 0.2 seconds |
| Maximum RTO | 3 seconds |

Fault injection is applied to outgoing DATA packets and incoming ACK packets.

### Day 4 — Congestion Control and Receiver Flow Control

The fourth stage introduced congestion control and receiver-side flow control.

Implemented:

- Congestion window (`cwnd`).
- Slow Start.
- Congestion Avoidance.
- Slow-start threshold (`ssthresh`).
- Receiver advertised window (`rwnd`).
- Effective sending window based on the minimum of `cwnd` and `rwnd`.
- Congestion response to timeout events.
- Handling of consecutive timeouts.

Initial congestion-control parameters:

| Parameter | Value |
|---|---:|
| Initial cwnd | 1 |
| Initial ssthresh | 64 |
| Receiver buffer size | 32 packets |
| Maximum consecutive timeouts | 8 |

The sender adjusts its transmission rate according to congestion conditions and the receiver's available buffer capacity.

### Day 5 — Performance Experiments and Wireshark Analysis

Day 5 focused on evaluating the transport protocol under different network conditions and comparing UDP performance against a TCP baseline.

#### TCP Baseline

A TCP file-transfer baseline was executed on localhost.

| Parameter | Value |
|---|---|
| Protocol | TCP |
| Host | `127.0.0.1` |
| File size | 2 MB |
| Simulated packet loss | 0% |
| SHA-256 verification | Passed |

The transferred file matched the original file using SHA-256 verification.

Results are stored in:

```text
docs/results/tcp_baseline.csv
```

#### UDP Loss Experiments

The UDP experiment suite tested four packet-loss levels:

- 0% packet loss
- 5% packet loss
- 10% packet loss
- 20% packet loss

Three runs were initially performed at each loss level, resulting in 12 original experiment runs.

The results showed that the protocol handled lower loss levels more reliably, while higher loss introduced more retransmissions and occasional transfer failures.

The original experiment results were not all successful:

- 10 out of 12 original runs completed successfully.
- 10 out of 12 original runs passed hash verification.
- A rerun of the failed 10% loss experiment completed successfully.
- A rerun of a failed 20% loss experiment still failed after reaching the consecutive-timeout limit.

The failed results were retained for analysis rather than being replaced with successful results.

Experiment artifacts:

```text
docs/results/
├── tcp_baseline.csv
└── failed_run_results.csv
```

#### Wireshark Analysis

Wireshark was used to inspect UDP file-transfer traffic.

The analysis included:

- UDP packet identification.
- DATA packet inspection.
- Packet payload inspection.
- Observation of transmitted file content.
- Verification of the transport traffic.

The following artifacts were added to the repository:

```text
docs/screenshots/
├── wireshark_udp_transfer.png
└── udp_transfer_capture.pcapng
```

The screenshot demonstrates the UDP transfer traffic, while the packet capture provides the underlying traffic for further inspection.

### Day 6 — Edge Cases, Failure Handling and Final Verification

Day 6 focused on validating the transport implementation against edge cases and failure scenarios.

A dedicated test file was added:

```text
transport/tests/test_day6_edge_cases.py
```

The following scenarios were tested:

**1. Empty File Transfer**

- Transfers a file containing zero bytes.
- Verifies successful completion.
- Confirms that the received file is also empty.

**2. Non-Multiple Payload Size**

- Transfers a file of 1,033 bytes.
- Verifies correct handling of a final partial chunk.
- Confirms the reconstructed file using SHA-256.

**3. Large File Transfer**

- Transfers a 50 MiB file.
- Checks the received file size.
- Verifies file integrity using SHA-256.

**4. Receiver Not Responding**

- Tests sender behavior when no receiver responds.
- Verifies that the sender stops after eight consecutive timeouts.
- Checks that the transfer failure event is generated.

**5. FIN ACK Loss and Retransmission**

- Simulates the loss of the receiver's FIN acknowledgement.
- Verifies that the sender retransmits FIN.
- Confirms that the receiver acknowledges the duplicate FIN.
- Verifies successful transfer completion.

**Note:** The final scenario tests FIN acknowledgement loss, not loss of the outgoing FIN packet. The production fault injector is restricted to DATA and ACK packets under the protocol contract.

#### Final Test Verification

The complete transport test suite was executed:

```powershell
.\.venv\Scripts\python.exe -m pytest transport\tests -v
```

**Result: 14 tests passed.**

This includes the existing protocol, receiver, and congestion-control tests along with the new Day 6 edge-case tests.

---

## 4. Testing

Run commands from the repository root.

### Run the complete transport test suite

```powershell
python -m pytest transport\tests -v
```

### Run Day 6 edge-case tests

```powershell
python -m pytest transport\tests\test_day6_edge_cases.py -v
```

### Run protocol tests

```powershell
python -m pytest transport\tests\test_protocol.py -v
```

### Run receiver tests

```powershell
python -m pytest transport\tests\test_receiver.py -v
```

### Run congestion-control tests

```powershell
python -m pytest transport\tests\test_congestion.py -v
```

### Run local transfer demonstration

```powershell
python -m transport.demo_local
```

### Run TCP baseline

```powershell
python -m transport.tests.tcp_baseline
```

### Run UDP experiments

```powershell
python -m transport.tests.run_experiments
```

---

## 5. Transport API

### Sender

```python
send_file(path, peer_ip, peer_port, emit_event, faults) -> bool
```

Parameters:

- `path`: Path of the file to send.
- `peer_ip`: Receiver IP address.
- `peer_port`: Receiver UDP port.
- `emit_event`: Optional callback for transfer events.
- `faults`: Fault injector configuration.

Returns:

- `True` when the transfer completes successfully.
- `False` when the transfer fails.

### Receiver

```python
start_receiver(save_dir, port, emit_event) -> handle
```

Parameters:

- `save_dir`: Directory where received files are stored.
- `port`: UDP port on which the receiver listens.
- `emit_event`: Optional event callback parameter.

Returns a receiver handle that supports:

```python
handle.stop()
```

This stops the receiver.

---

## 6. Transport Events

The sender reports transfer progress and network activity through event callbacks.

Events include:

- `transfer_start`
- `timeout`
- `retransmit`
- `transfer_done`
- `transfer_failed`

Events contain a type, elapsed time, and relevant event-specific fields.

These events allow the application layer to observe transfer progress and display transport statistics.

---

## 7. Module Structure

The following tree represents the transport module and its supporting test files.

```text
RelayDrop-Lite/
│
├── transport/
│   ├── __init__.py
│   ├── protocol.py
│   ├── sender.py
│   ├── receiver.py
│   ├── sender_stop_wait.py
│   ├── congestion.py
│   ├── faults.py
│   ├── benchmark_day2.py
│   ├── demo_local.py
│   ├── README.md
│   │
│   └── tests/
│       ├── test_protocol.py
│       ├── test_receiver.py
│       ├── test_congestion.py
│       ├── test_day6_edge_cases.py
│       ├── run_experiments.py
│       └── tcp_baseline.py
│
├── app/                  # Role B — Application Layer
├── web/                  # Role C — Web Interface
├── docs/                 # Shared project documentation
│   ├── screenshots/
│   └── results/
│
├── tools/
├── run.py
└── requirements.txt
```

The transport module is maintained by Role A on the `dev-transport` branch. The application and web modules are maintained by the other team members on their respective branches.

The project structure may evolve as the team completes integration.

---

## 8. Development Notes

- The transport protocol follows the shared project contract.
- Packet format and sequence-number conventions must remain consistent across the sender and receiver.
- Fault injection is limited to outgoing DATA and incoming ACK packets.
- File integrity is checked using SHA-256 during experiments.
- Failed experiment results are retained for transparency.
- Application-level integration should preserve the transport API and event structure.
- Changes to shared files or other roles' modules should be coordinated with the responsible team member.

---

## 9. Current Status

| Area | Status |
|---|---|
| UDP packet protocol | Implemented |
| File metadata exchange | Implemented |
| Selective Repeat | Implemented |
| Out-of-order buffering | Implemented |
| Adaptive RTO | Implemented |
| Fault injection | Implemented |
| Congestion control | Implemented |
| Receiver flow control | Implemented |
| Timeout failure handling | Implemented |
| TCP baseline | Tested |
| UDP loss experiments | Executed |
| Wireshark analysis | Completed |
| Day 6 edge-case tests | Passed |
| Complete transport test suite | 14 passed |

**Role A transport development: Day 1–Day 6 completed.**