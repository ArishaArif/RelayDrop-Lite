# Relevant Networking Concepts

## 1. User Datagram Protocol (UDP)

UDP is a connectionless transport-layer protocol that provides a lightweight way to send data between applications over an IP network.

Unlike TCP, UDP does not provide built-in reliable delivery, packet ordering, retransmission, or congestion control. These characteristics make UDP suitable for applications that require low overhead but also mean that reliability mechanisms must be implemented separately when needed.

RelayDrop Lite uses UDP as its underlying transport protocol and implements additional mechanisms to support reliable file transfer.

## 2. Packet Structure and Checksums

Data transmitted over a network is divided into packets. Each packet contains control information in its header and may contain application data in its payload.

A checksum is used to detect accidental corruption during transmission. RelayDrop Lite uses CRC32 to validate packet integrity before processing received data.

If a packet fails checksum validation, it is rejected rather than treated as valid data.

## 3. Automatic Repeat reQuest (ARQ)

ARQ is a reliability mechanism that uses acknowledgements and retransmissions to recover from packet loss.

The sender transmits data and waits for acknowledgements. If an acknowledgement is not received within the expected time, the sender retransmits the relevant data.

RelayDrop Lite uses Selective Repeat ARQ, allowing individual lost packets to be retransmitted instead of resending all packets in a transmission window.

## 4. Sliding Window Protocol

A sliding window controls how many packets can be sent without waiting for individual acknowledgements.

With a sliding window, the sender can transmit multiple packets before receiving their acknowledgements. As acknowledgements arrive, the sending window advances.

RelayDrop Lite uses a sliding window to improve transmission efficiency compared with Stop-and-Wait.

The receiver also maintains a reorder buffer to temporarily store packets that arrive out of sequence.

## 5. Round-Trip Time (RTT) and Retransmission Timeout (RTO)

Round-trip time is the time taken for a packet to travel from sender to receiver and for the corresponding acknowledgement to return.

The retransmission timeout determines how long the sender waits before considering a packet unacknowledged and retransmitting it.

A timeout that is too short can cause unnecessary retransmissions, while one that is too long can delay recovery from packet loss.

RelayDrop Lite estimates RTT and its variation to calculate an adaptive retransmission timeout. Karn's algorithm prevents ambiguous measurements from retransmitted packets from being included in RTT estimation.

## 6. Flow Control

Flow control prevents a sender from transmitting data faster than the receiver can accept it.

RelayDrop Lite uses a receiver-advertised window (`rwnd`) to communicate available receiving capacity.

The sender considers this value when determining its effective sending window.

## 7. Congestion Control

Congestion occurs when the amount of traffic entering a network exceeds the capacity available to handle it.

Congestion control adjusts the sender's transmission rate to reduce the likelihood of overwhelming the network.

RelayDrop Lite implements slow start and congestion avoidance using a congestion window (`cwnd`) and a slow-start threshold (`ssthresh`).

The effective sending window is limited by both congestion control and receiver flow control.

## 8. TCP and UDP

TCP and UDP are both transport-layer protocols, but they provide different services.

| Feature | TCP | UDP |
|---|---|---|
| Connection | Connection-oriented | Connectionless |
| Reliability | Built-in | Must be implemented by the application if required |
| Ordering | Maintains ordered byte stream | No delivery-order guarantee |
| Retransmission | Built-in | Application-managed |
| Flow control | Built-in | Application-managed if required |
| Congestion control | Built-in | Application-managed if required |
| Header overhead | Generally higher | Lower |

RelayDrop Lite demonstrates how reliability, flow control, and congestion-management mechanisms can be implemented on top of UDP.

## 9. Network Fault Simulation

Real networks can experience packet loss and delay. Testing under simulated network conditions helps evaluate how a protocol responds to these problems.

RelayDrop Lite includes fault injection to simulate loss and delay during experiments. The resulting measurements help evaluate retransmissions, transfer completion, and reliability under different loss levels.