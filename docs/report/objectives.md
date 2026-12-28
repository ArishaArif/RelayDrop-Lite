# Objectives

## 1. Main objective

Design and implement RelayDrop Lite, a peer-to-peer application for a local network that lets users discover each other, chat, and transfer files reliably over UDP, while making the behaviour of the transport protocol visible in a browser dashboard.

## 2. Specific objectives

1. **Peer discovery:** find other instances automatically using UDP broadcast, and remove peers that stop announcing themselves.
2. **Chat:** deliver text messages between peers over TCP, with history kept in memory.
3. **Reliable file transfer over UDP:** add acknowledgements, retransmission, a sliding window, an adaptive timeout, flow control and congestion control on top of an unreliable service.
4. **Fault injection:** let the user add packet loss and delay while a transfer is running, so the protocol's reaction can be observed.
5. **Visualization and diagnosis:** show packets, the congestion window and statistics live, and name the likely cause of poor performance.
6. **Easy deployment:** start with one command on any computer, run several copies on one laptop for testing, and allow manual peer entry when broadcast is blocked.
7. **Teamwork and quality:** split the work into three roles around a shared contract, use Git branches and pull requests, test the system, and document the results honestly.

## 3. Learning objectives

| Course chapter | What the project demonstrates |
|---|---|
| Chapter 1: delay, loss, throughput | Loss and delay sliders, live round-trip time, retransmission rate and transfer-time measurements |
| Chapter 2: application layer and sockets | Socket programming with UDP and TCP, broadcast discovery, peer-to-peer design, and a web interface served by the application |
| Chapter 3: transport layer | Reliable data transfer, checksums, Selective Repeat, adaptive timeout, flow control, congestion control, and multiplexing by port number |

## 4. Scope

The application works on a local network. Encryption, user accounts, connections across the internet (NAT traversal), persistent chat history and multi-file queues are outside the scope of this project.