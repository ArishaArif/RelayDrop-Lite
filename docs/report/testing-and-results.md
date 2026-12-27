# Testing and Experimental Results

## 1. Introduction

The transport layer was evaluated through unit testing, file-transfer experiments, simulated packet loss, and packet-level network analysis.

The experiments focused on:

- Verifying reliable file delivery.
- Evaluating retransmission behavior under packet loss.
- Measuring transfer time and retransmission overhead.
- Comparing UDP file transfer with a TCP baseline.
- Inspecting network traffic using Wireshark.

## 2. UDP Packet-Loss Experiments

A 2 MB test file was transferred using the custom reliable UDP protocol.

Four simulated packet-loss levels were evaluated: 0%, 5%, 10%, and 20%. Three original runs were conducted at each level.

### 2.1 Original Experiment Results

| Packet Loss | Run | Transfer Time (s) | Packets Sent | Retransmissions | Retransmission Rate | Average RTT (ms) | Hash |
|---|---:|---:|---:|---:|---:|---:|---|
| 0% | 1 | 0.4802 | 2098 | 0 | 0.00% | 6.835 | Pass |
| 0% | 2 | 0.4359 | 2098 | 0 | 0.00% | 6.331 | Pass |
| 0% | 3 | 0.4510 | 2098 | 0 | 0.00% | 6.549 | Pass |
| 5% | 1 | 44.5161 | 1971 | 237 | 12.02% | 0.786 | Pass |
| 5% | 2 | 39.2713 | 2000 | 215 | 10.75% | 0.904 | Pass |
| 5% | 3 | 37.8255 | 2008 | 222 | 11.06% | 0.918 | Pass |
| 10% | 1 | 88.6445 | 1891 | 498 | 26.34% | 0.597 | Pass |
| 10% | 2 | 0.2726 | 28 | 7 | 25.00% | 0.948 | Fail |
| 10% | 3 | 87.7784 | 1889 | 505 | 26.73% | 0.582 | Pass |
| 20% | 1 | 175.5890 | 1439 | 1015 | 70.54% | 0.520 | Fail |
| 20% | 2 | 209.7996 | 1690 | 1176 | 69.59% | 0.645 | Pass |
| 20% | 3 | 187.7545 | 1684 | 1087 | 64.55% | 0.614 | Pass |

### 2.2 Analysis

**0% Packet Loss**

All three transfers completed successfully without retransmissions. Transfer times remained between approximately 0.44 and 0.48 seconds.

**5% Packet Loss**

All three transfers completed successfully. The protocol recovered from packet loss through retransmissions, with retransmission rates between 10.75% and 12.02%.

**10% Packet Loss**

Two of the three original runs completed successfully. The second run failed early, sending only 28 packets. The successful runs required approximately 88 seconds and had retransmission rates above 26%.

**20% Packet Loss**

Two of the three original runs completed successfully, but transfer times increased substantially. Retransmission rates ranged from 64.55% to 70.54%. One run failed despite retransmission attempts.

The results demonstrate increasing recovery overhead as simulated packet loss increases.

## 3. Failed Run Investigation and Reruns

Two unsuccessful original runs were investigated further.

| Packet Loss | Run | Transfer Time (s) | Packets Sent | Retransmissions | Hash |
|---|---:|---:|---:|---:|---|
| 10% | 2 | 85.5306 | 1883 | 486 | Pass |
| 20% | 1 | 31.2235 | 283 | 183 | Fail |

The 10% loss rerun completed successfully and passed SHA-256 verification.

The 20% loss rerun failed again after reaching the consecutive-timeout limit.

These results were retained separately in `failed_run_results.csv`. They were not used to overwrite the original experiment results.

## 4. TCP Baseline

A TCP file-transfer baseline was executed on localhost using a 2 MB file.

| Parameter | Result |
|---|---|
| Protocol | TCP |
| File size | 2,097,152 bytes |
| Simulated loss | 0% |
| Transfer time | 0.0135 seconds |
| Throughput | 148.5807 MB/s |
| SHA-256 verification | Passed |

The received file matched the original file.

This baseline provides a reference for TCP transfer performance under the tested localhost conditions. It should not be treated as a direct performance comparison with the UDP experiments because the test conditions and implementations were not identical.

## 5. Wireshark Packet Analysis

Wireshark was used to inspect the UDP file-transfer traffic.

The analysis involved:

- Identifying UDP traffic.
- Inspecting DATA packets.
- Examining packet payloads.
- Observing transmitted file content.
- Reviewing the captured transfer traffic.

Evidence is available in the integrated project repository:

- `docs/screenshots/wireshark_udp_transfer.png`
- `docs/screenshots/udp_transfer_capture.pcapng`

The screenshot provides a visual record of packet inspection, while the PCAPNG file preserves the captured traffic for further analysis.

## 6. Day 6 Edge-Case Testing

Additional integration tests were conducted to validate unusual transfer conditions.

| Test | Expected behavior | Result |
|---|---|---|
| Empty file | Transfer without DATA packets | Passed |
| 1,033-byte file | Correct handling of a partial final chunk | Passed |
| 50 MiB file | Correct transfer and SHA-256 match | Passed |
| Unresponsive receiver | Failure after eight consecutive timeouts | Passed |
| FIN ACK loss | Retransmission and duplicate FIN acknowledgement | Passed |

The complete transport test suite reported:

**14 tests passed.**

## 7. Overall Findings

The experiments demonstrated that the reliable UDP implementation can successfully transfer files under different simulated packet-loss conditions.

Key findings:

1. With no simulated packet loss, transfers completed without retransmissions.
2. At 5% packet loss, all original runs completed successfully.
3. At 10% and 20% packet loss, retransmission overhead increased significantly.
4. The protocol recovered successfully from the investigated 10% loss failure during its rerun.
5. The 20% loss rerun demonstrated that the protocol can still reach its consecutive-timeout failure condition under severe loss.
6. SHA-256 verification was used to check file integrity.
7. Day 6 testing confirmed handling of empty files, partial chunks, large files, unresponsive receivers, and FIN acknowledgement loss.

Overall, the experiments validated the reliability mechanisms while also revealing performance and recovery limitations under high packet-loss conditions.