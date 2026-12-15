# RelayDrop Lite — Transport Layer

**Role:** A — Transport Core  
**Course:** Computer Networks  
**Protocol:** Reliable File Transfer over UDP

## 1. Overview

The transport module implements reliable file transfer over UDP using a custom packet protocol.

UDP does not guarantee packet delivery, ordering, or duplicate protection. RelayDrop Lite implements these features at the application layer.

The transport layer currently includes:

- Custom packet formatting and CRC32 checksum validation.
- Stop-and-Wait ARQ (Day 1).
- Selective Repeat ARQ with a sliding window (Day 2).
- Out-of-order packet buffering at the receiver.
- Individual packet retransmission timers.
- Adaptive retransmission timeout using RTT estimation (Day 3).
- Karn's algorithm to avoid ambiguous RTT measurements.
- Thread-safe FaultInjector for configurable packet loss and delay (Day 3).
- Congestion control using Slow Start and Congestion Avoidance (Day 4).
- Receiver-advertised flow control using `rwnd` (Day 4).
- Dynamic sender window based on congestion and receiver capacity (Day 4).
- Transfer lifecycle events for monitoring transmission progress (Day 4).

## 2. Packet Protocol

### Header Format

Every packet contains a 13-byte header followed by an optional payload.

| Field | Size |
|---|---:|
| Packet type | 1 byte |
| Sequence number | 4 bytes |
| Window | 4 bytes |
| CRC32 checksum | 4 bytes |

**Header format:** `!BIII` (network byte order).

Maximum payload size: 1000 bytes.  
Maximum UDP datagram size: 1013 bytes.

### Packet Types

| Type | Value | Purpose |
|---|---:|---|
| META | 0 | Transfers file metadata |
| DATA | 1 | Carries file data |
| ACK | 2 | Acknowledges a packet |
| FIN | 3 | Signals transfer completion |

### Sequence Number Rules

- META uses sequence number `0xFFFFFFFF`.
- DATA starts at sequence number 0.
- FIN uses sequence number equal to `total_chunks`.
- ACK echoes the sequence number of the acknowledged packet.

### Checksum

CRC32 is calculated over the packet type, sequence number, window field, and payload. The checksum field itself is excluded.

The receiver validates the checksum before processing a packet.

## 3. File Metadata

META contains a JSON payload with exactly these fields:

- `file_name`
- `file_size`
- `total_chunks`

The number of chunks is calculated as:

`ceil(file_size / 1000)`

Empty files use zero DATA packets and a FIN sequence number of 0.

## 4. Day 1 — Stop-and-Wait ARQ

The initial implementation uses Stop-and-Wait.

The sender:

1. Sends one DATA packet.
2. Waits for its matching ACK.
3. Retransmits if the ACK is not received before timeout.
4. Sends the next packet only after acknowledgement.

This provides reliable delivery but limits throughput because only one DATA packet can be outstanding at a time.

## 5. Day 2 — Selective Repeat ARQ

The sender was upgraded to Selective Repeat with a fixed window size of 8.

### Sender

- Maintains a sliding window of up to 8 outstanding DATA packets.
- Sends multiple packets without waiting for each individual ACK.
- Maintains a separate retransmission timer for every outstanding packet.
- Processes ACKs independently.
- Retransmits only packets whose timers expire.

### Receiver

- Maintains a reorder buffer with capacity for 32 packets.
- Accepts valid packets arriving out of order.
- Acknowledges each valid DATA packet.
- Buffers packets until missing earlier packets arrive.
- Writes buffered data to the output file in sequence.
- Acknowledges duplicate packets without writing their contents again.
- Validates the expected payload length for each DATA sequence number.

### Packet Loss Recovery

The original Day 2 implementation used temporary random 10% outgoing DATA packet loss for testing.

When a packet was dropped, its individual timer eventually expired, and the sender retransmitted it.

This temporary mechanism was removed in Day 3 and replaced with the configurable FaultInjector.

## 6. Day 3 — Adaptive Timeout and Fault Injection

Day 3 improves retransmission behavior by introducing adaptive timeout estimation and configurable network fault simulation.

### 6.1 RTT Estimation

The sender measures the Round-Trip Time (RTT) of DATA packets using their transmission and acknowledgement times.

Instead of using a permanently fixed timeout, it dynamically estimates network conditions.

The implementation uses the following formulas:

**Estimated RTT:**

`EstimatedRTT = (1 - α) × EstimatedRTT + α × SampleRTT`

**RTT Deviation:**

`DevRTT = (1 - β) × DevRTT + β × |SampleRTT - EstimatedRTT|`

**Retransmission Timeout:**

`Timeout = EstimatedRTT + 4 × DevRTT`

Parameters:

- α (alpha) = 0.125
- β (beta) = 0.25

For the first valid RTT sample:

- EstimatedRTT is initialized to SampleRTT.
- DevRTT is initialized to half of SampleRTT.

Subsequent valid samples update the estimates and dynamically adjust the retransmission timeout.

### 6.2 Karn's Algorithm

Retransmitted packets are excluded from RTT estimation.

If a packet is retransmitted, its ACK cannot reliably identify whether it acknowledges the original transmission or a retransmission.

To avoid ambiguous measurements:

- The sender records whether a packet has been retransmitted.
- RTT is updated only for packets acknowledged without retransmission.
- RTT samples for retransmitted packets are ignored.

This prevents inaccurate RTT measurements from affecting the timeout calculation.

### 6.3 FaultInjector

The temporary random DATA-loss mechanism was replaced with a reusable, thread-safe `FaultInjector` in `transport/faults.py`.

It supports two configurable network conditions:

**Packet loss**

`set_loss(percent)`

Sets the probability of dropping a packet, expressed as a percentage from 0 to 100.

**Artificial delay**

`set_delay(ms)`

Adds a configurable delay in milliseconds before a packet continues.

The injector:

- Uses a thread lock to protect configuration values.
- Allows loss and delay settings to be updated safely.
- Applies simulated faults to outgoing DATA packets.
- Applies simulated faults to incoming DATA ACKs.
- Returns whether a packet should be dropped.

When a DATA packet is dropped, it remains in the sender's outstanding window. Its individual retransmission timer can therefore recover it.

When an ACK is dropped, the sender eventually retransmits the corresponding DATA packet if it remains unacknowledged.

### 6.4 Day 3 Integration Test

The local transfer demonstration uses:

| Setting | Value |
|---|---:|
| Test file | 1 MB |
| Simulated packet loss | 5% |
| Artificial delay | 2 ms |

The test demonstrated:

- Incoming ACK packet drops.
- A retransmitted DATA packet being dropped.
- Timeout-based retransmission and recovery.
- RTT estimation updates.
- Karn's algorithm ignoring retransmitted packet samples.
- Successful completion of the file transfer.

**File integrity verification:**

Original SHA-256:

`67870dfc9c64e7aa270a3f7e8051ae65d207f93fc3df04d7572e6365af69cd0d`

Received SHA-256:

`67870dfc9c64e7aa270a3f7e8051ae65d207f93fc3df04d7572e6365af69cd0d`

**Result: SUCCESS — Both files matched despite injected network faults.**

## 7. Day 4 — Congestion Control and Receiver Flow Control

Day 4 upgrades the sender from a fixed-size Selective Repeat window to dynamic congestion-controlled transmission.

The sender now considers both network congestion and receiver buffer capacity before transmitting DATA packets.

### 7.1 Congestion Controller

The congestion controller is implemented in `transport/congestion.py`.

It maintains two main variables:

- `cwnd`: Congestion window, representing the sender's current transmission allowance.
- `ssthresh`: Slow Start Threshold, determining when the sender switches from Slow Start to Congestion Avoidance.

Initial values:

| Variable | Initial value |
|---|---:|
| cwnd | 1 |
| ssthresh | 64 |

### 7.2 Slow Start

Initially, the sender operates in Slow Start while:

`cwnd < ssthresh`

For every newly acknowledged DATA packet:

`cwnd = cwnd + 1`

This increases the congestion window as acknowledgements arrive.

### 7.3 Congestion Avoidance

When:

`cwnd >= ssthresh`

the sender switches to Congestion Avoidance.

For every newly acknowledged DATA packet:

`cwnd = cwnd + (1 / cwnd)`

This provides a more gradual increase in the congestion window.

### 7.4 Timeout-Based Congestion Control

When a packet timeout occurs:

- `ssthresh` is reduced to half the current congestion window, with a minimum value of 2.
- `cwnd` is reset to 1.
- The sender returns to Slow Start.

The controller tracks loss episodes so multiple concurrent timeouts do not repeatedly reduce the congestion window during the same loss episode.

A valid new ACK ends the current loss episode.

### 7.5 Receiver-Advertised Window (rwnd)

The receiver has a reorder buffer with a capacity of 32 packets.

It advertises its available buffer capacity in ACK packets.

The receiver window is calculated as:

`rwnd = 32 - len(reorder_buffer)`

This informs the sender how many additional packets the receiver can currently accommodate.

### 7.6 Dynamic Sending Window

The sender no longer uses the fixed Day 2 window size of 8.

Instead, the effective transmission window is:

`Effective Window = min(cwnd, rwnd)`

This combines congestion control and receiver flow control.

The sender:

- Tracks outstanding DATA packets.
- Uses the current congestion window.
- Updates its receiver window from incoming ACKs.
- Sends new packets only when transmission capacity is available.
- Maintains individual retransmission timers for outstanding packets.

### 7.7 Day 4 Timeout and Retransmission Handling

The sender uses individual packet timers with the adaptive timeout estimator from Day 3.

When an outstanding packet expires:

- A timeout event is emitted.
- Congestion control reacts to the loss episode.
- The expired packet is retransmitted.
- Its retransmission status is recorded for Karn's algorithm.
- The retransmission counter is updated.

The sender fails the transfer after eight consecutive individual timeouts. A valid new ACK resets the consecutive-timeout counter.

### 7.8 Transfer Events

The sender exposes an event callback through its public `send_file()` API.

Events include:

| Event | Purpose |
|---|---|
| `transfer_start` | Indicates that a transfer has started. |
| `sent` | Reports the first transmission of a DATA packet. |
| `retransmit` | Reports packet retransmission. |
| `ack` | Reports a newly acknowledged packet and its RTT sample. |
| `drop` | Reports simulated DATA or ACK packet loss. |
| `timeout` | Reports an expired packet timer. |
| `cwnd` | Reports congestion, receiver window, and RTT statistics. |
| `transfer_done` | Reports successful transfer completion. |
| `transfer_failed` | Reports transfer failure and its reason. |

Events contain a `type` and elapsed time `t`, along with event-specific fields.

The application layer is responsible for assigning and attaching the unique `transfer_id` when forwarding events to the browser.

### 7.9 Public Transport APIs

**Send File:**

`send_file(path, peer_ip, peer_port, emit_event, faults) -> bool`

- Sends a file to the specified peer.
- Uses the provided event callback.
- Applies the supplied FaultInjector.
- Blocks until the transfer finishes.
- Returns `True` on success and `False` on failure.

**Start Receiver:**

`start_receiver(save_dir, port, emit_event) -> handle`

- Starts the receiver in a background thread.
- Listens on the specified UDP port.
- Saves received files in the specified directory.
- Returns a handle with a `stop()` method.

### 7.10 Day 4 Verification

The following checks have been completed:

- Congestion controller initialization and RTT estimator tests.
- Adaptive timeout and Karn's algorithm retained.
- Receiver start and stop lifecycle tested.
- Dynamic congestion and receiver-window logic implemented.
- Fault-injected 1 MB transfer completed successfully.
- Original and received SHA-256 hashes matched.
- Missing-file failure event tested successfully.

Current test result:

**9 tests passed.**

The application-layer `transfer_id` wrapper and event forwarding remain part of Role B's integration responsibilities.

## 8. Testing

Run the complete test suite:

`python -m pytest -v`

Run individual test modules:

`python -m pytest transport/tests/test_protocol.py -v`

`python -m pytest transport/tests/test_receiver.py -v`

`python -m pytest transport/tests/test_congestion.py -v`

`python -m pytest transport/tests/test_faults.py -v`

Run the local transfer demonstration with fault injection:

`python -m transport.demo_local`

Run the Day 2 benchmark:

`python -m transport.benchmark_day2`

The tests cover:

- Packet packing and unpacking.
- Checksum corruption detection.
- Out-of-order packet handling.
- Duplicate packet handling.
- Empty-file transfers.
- RTT estimation and adaptive timeout calculations.
- Invalid RTT sample handling.
- Congestion controller initialization.
- FaultInjector loss and delay configuration.
- Invalid fault settings and packet types.

## 9. Day 2 Benchmark Results

A 1 MB file was transferred using both Stop-and-Wait and Selective Repeat over localhost.

Temporary DATA loss was disabled during this performance comparison to ensure a fair baseline.

| Run | Stop-and-Wait | Selective Repeat |
|---|---:|---:|
| 1 | 0.173 s | 0.151 s |
| 2 | 0.206 s | 0.147 s |
| 3 | 0.262 s | 0.153 s |
| 4 | 0.202 s | 0.154 s |
| 5 | 0.186 s | 0.154 s |
| **Average** | **0.206 s** | **0.152 s** |

Selective Repeat was approximately **26.2% faster on average** in these five localhost benchmark runs.

Both implementations produced matching SHA-256 hashes in every run.

**Note:** Benchmark results are specific to the local test environment and should not be interpreted as a universal performance guarantee.

## 10. Module Structure

```text
transport/
│
├── protocol.py
├── sender.py
├── sender_stop_wait.py
├── receiver.py
├── congestion.py
├── faults.py
├── demo_local.py
├── benchmark_day2.py
│
└── tests/
    ├── test_protocol.py
    ├── test_receiver.py
    ├── test_congestion.py
    └── test_faults.py
```

## 11. Upcoming Work

- Complete application-layer integration with Role B.
- Attach unique `transfer_id` values to transport events through the application callback.
- Forward transport events to the browser through the application server.
- Verify end-to-end file transfer through the integrated application.
