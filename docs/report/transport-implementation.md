# Transport Layer Implementation

## 1. Overview

The transport layer implements reliable file transfer over UDP. Since UDP does not guarantee delivery, ordering, or duplicate protection, the implementation adds mechanisms to detect packet corruption, acknowledge received packets, retransmit lost packets, and manage the sending rate.

The implementation is organized into separate modules for packet handling, sending, receiving, congestion control, and fault injection.

## 2. Packet Structure

Each packet uses a fixed 13-byte header with the format `!BIII`, followed by an optional payload.

| Field | Description |
|---|---|
| Type | Identifies the packet type |
| Sequence number | Identifies the packet or chunk |
| Checksum | CRC32 checksum |
| Payload length | Length of the payload |
| Payload | Optional packet data |

The maximum payload size is 1000 bytes, making the maximum UDP application datagram size 1013 bytes.

CRC32 is used to detect packet corruption. The checksum is calculated over the packet contents, excluding the checksum field itself.

## 3. Transfer Process

The transfer follows three main stages:

1. **META:** The sender transmits file metadata, including the file name, file size, and total number of chunks.
2. **DATA:** The sender divides the file into chunks and transmits them using sequence numbers.
3. **FIN:** After all chunks have been acknowledged, the sender sends a FIN packet to indicate completion.

The receiver sends acknowledgements corresponding to the received sequence numbers. The sender uses these acknowledgements to track progress and determine which packets need retransmission.

For an empty file, the sender transfers metadata followed by FIN without sending DATA packets.

## 4. Reliable Delivery

The implementation uses Selective Repeat ARQ with a sliding window.

Unlike Stop-and-Wait, which sends one packet and waits for its acknowledgement before proceeding, Selective Repeat allows multiple packets to remain in transit.

The receiver maintains a reorder buffer with a capacity of 32 packets. It can temporarily store out-of-order packets and handle duplicate packets without writing duplicate data into the output file.

Individual acknowledgements allow the sender to retransmit missing packets rather than retransmitting the entire window.

## 5. RTT Estimation and Retransmission Timeout

The sender estimates the round-trip time (RTT) using received acknowledgements.

The implementation uses exponentially weighted moving averages to estimate RTT and RTT variation. These estimates are used to calculate the retransmission timeout (RTO).

The configured parameters are:

- Initial RTO: 1 second
- Minimum RTO: 0.2 seconds
- Maximum RTO: 3 seconds
- RTT smoothing factor (α): 0.125
- RTT variation factor (β): 0.25

Karn's algorithm is applied by excluding acknowledgements for retransmitted packets from RTT estimation, avoiding ambiguous RTT measurements.

If an acknowledgement is not received before the timeout expires, the corresponding packet is retransmitted.

## 6. Congestion Control

The sender implements congestion control using a congestion window (`cwnd`) and slow-start threshold (`ssthresh`).

The initial values are:

- `cwnd = 1`
- `ssthresh = 64`

The effective sending window is limited by both the congestion window and the receiver's advertised window:

`effective_window = min(cwnd, rwnd)`

The sender uses slow start and congestion avoidance to adjust its sending rate according to network feedback.

When packet loss is detected, congestion control responds by reducing the sending window. Multiple timeouts within the same loss episode do not independently trigger repeated congestion reductions.

The sender terminates a transfer after eight consecutive timeouts.

## 7. Fault Injection

A fault-injection mechanism is included to test transport reliability under simulated network conditions.

It supports configurable packet loss and delay. These mechanisms allow experiments to evaluate retransmissions, timeout behavior, and transfer reliability under different network conditions.

## 8. Main Modules

| Module | Responsibility |
|---|---|
| `protocol.py` | Packet encoding, decoding, and checksum validation |
| `sender.py` | File transmission, sliding window, acknowledgements, and retransmissions |
| `receiver.py` | Packet reception, reordering, acknowledgements, and file reconstruction |
| `congestion.py` | Congestion window and congestion-control logic |
| `faults.py` | Simulated packet loss and delay |
| `sender_stop_wait.py` | Earlier Stop-and-Wait sender implementation |

## 9. Public Interfaces

The transport layer exposes two main interfaces:

- `send_file(path, peer_ip, peer_port, emit_event, faults)` — initiates a file transfer and returns a Boolean result.
- `start_receiver(save_dir, port, emit_event)` — starts the receiver and returns a handle that supports stopping the receiver.

These interfaces allow the application layer to use the transport implementation without directly managing packet-level operations.