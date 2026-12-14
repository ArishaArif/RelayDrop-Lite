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
- Simulated DATA packet loss for reliability testing.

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
- Uses temporary random 10% DATA packet loss for testing.

### Receiver

- Maintains a reorder buffer with capacity for 32 packets.
- Accepts valid packets arriving out of order.
- Acknowledges each valid DATA packet.
- Buffers packets until missing earlier packets arrive.
- Writes buffered data to the output file in sequence.
- Acknowledges duplicate packets without writing their contents again.
- Validates the expected payload length for each DATA sequence number.

### Packet Loss Recovery

For testing, the sender randomly drops approximately 10% of outgoing DATA packets.

When a packet is dropped, its ACK is not received. Its individual timer eventually expires, and the sender retransmits that packet.

The receiver can then continue processing buffered packets in the correct order.

This temporary random-loss mechanism will be replaced by the shared FaultInjector in Day 3.

## 6. Testing

Run the protocol tests:

`python -m pytest transport/tests/test_protocol.py -v`

Run the receiver tests:

`python -m pytest transport/tests/test_receiver.py -v`

Run the local transfer demonstration:

`python -m transport.demo_local`

Run the Day 2 benchmark:

`python -m transport.benchmark_day2`

The tests cover:

- Packet packing and unpacking.
- Checksum corruption detection.
- Out-of-order packet handling.
- Duplicate packet handling.
- Empty-file transfers.
- File integrity verification.

## 7. Day 2 Benchmark Results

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

### Packet Loss Demonstration

The 10% DATA-loss demonstration completed successfully.

The sender retransmitted dropped chunks, the receiver reconstructed the file in order, and the original and received SHA-256 hashes matched.

**Note:** Benchmark results are specific to the local test environment and should not be interpreted as a universal performance guarantee.

## 8. Module Structure

```text
transport/
│
├── protocol.py
├── sender.py
├── sender_stop_wait.py
├── receiver.py
├── demo_local.py
├── benchmark_day2.py
│
└── tests/
    ├── test_protocol.py
    └── test_receiver.py
```

## 9. Upcoming Work

- Day 3: Adaptive retransmission timeout and Karn's algorithm.
- Day 3: Shared FaultInjector for simulated packet loss and delay.
- Day 4: Congestion control and receiver-advertised flow control.
- Day 4: Integration with the application layer event interface.
