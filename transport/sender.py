
import socket
import json
import os
import math
import time

from transport.congestion import RttEstimator
from transport.protocol import (
    pack_packet,
    unpack_packet,
    META,
    DATA,
    ACK,
    FIN,
    HEADER_SIZE,
    MAX_PAYLOAD
)

META_SEQ = 0xFFFFFFFF
SENDER_WINDOW_SIZE = 8
PACKET_TIMEOUT = 0.5
MAX_RETRIES = 8


def send_and_wait_ack(sock, packet, peer_address, expected_seq):
    """Send one control packet and wait for its matching ACK."""
    sock.settimeout(PACKET_TIMEOUT)

    for attempt in range(MAX_RETRIES):
        sock.sendto(packet, peer_address)

        try:
            while True:
                response, sender_address = sock.recvfrom(
                    HEADER_SIZE + MAX_PAYLOAD
                )

                if sender_address != peer_address:
                    continue

                try:
                    decoded = unpack_packet(response)
                except ValueError:
                    continue

                if (
                    decoded["type"] == ACK
                    and decoded["seq"] == expected_seq
                ):
                    return True

        except socket.timeout:
            print(
                f"Timeout: retransmitting control packet "
                f"{expected_seq} (attempt {attempt + 1})"
            )

    return False


def send_data_selective_repeat(
    sock, file_path, peer_address, total_chunks, faults=None
):
    """Send DATA packets using an 8-packet Selective Repeat window."""
    base = 0
    next_seq = 0
    outstanding = {}

    rtt_estimator = RttEstimator(initial_timeout=PACKET_TIMEOUT)

    sock.settimeout(0.05)

    with open(file_path, "rb") as file:
        chunks = [
            file.read(MAX_PAYLOAD)
            for _ in range(total_chunks)
        ]

        while base < total_chunks:

            # Fill the sender window with new DATA packets.
            while (
                next_seq < total_chunks
                and next_seq < base + SENDER_WINDOW_SIZE
            ):
                packet = pack_packet(
                    DATA,
                    next_seq,
                    payload=chunks[next_seq]
                )

                # Apply faults before starting the packet timer.
                dropped = (
                    faults.apply("data")
                    if faults is not None
                    else False
                )

                sent_time = time.monotonic()

                outstanding[next_seq] = {
                    "packet": packet,
                    "sent_at": sent_time,
                    "first_sent_at": sent_time,
                    "retries": 0,
                    "retransmitted": False
                }

                if dropped:
                    print(
                        f"FaultInjector: dropped outgoing DATA "
                        f"{next_seq}"
                    )
                else:
                    sock.sendto(packet, peer_address)
                    print(f"Sent chunk {next_seq}")

                next_seq += 1

            # Check every outstanding packet's individual timer.
            now = time.monotonic()

            for seq in list(outstanding):
                packet_info = outstanding[seq]

                if (
                    now - packet_info["sent_at"]
                    >= rtt_estimator.get_timeout()
                ):
                    if packet_info["retries"] >= MAX_RETRIES:
                        print(
                            f"Failed: chunk {seq} exceeded retry limit."
                        )
                        return False

                    # Apply faults to retransmitted DATA too.
                    dropped = (
                        faults.apply("data")
                        if faults is not None
                        else False
                    )

                    packet_info["sent_at"] = time.monotonic()
                    packet_info["retries"] += 1
                    packet_info["retransmitted"] = True

                    if dropped:
                        print(
                            f"FaultInjector: dropped retransmitted "
                            f"DATA {seq}"
                        )
                    else:
                        sock.sendto(
                            packet_info["packet"],
                            peer_address
                        )
                        print(
                            f"Timeout: retransmitting chunk {seq}"
                        )

            # Process ACKs. ACKs can arrive in any order.
            try:
                response, sender_address = sock.recvfrom(
                    HEADER_SIZE + MAX_PAYLOAD
                )

                if sender_address != peer_address:
                    continue

                try:
                    decoded = unpack_packet(response)
                except ValueError:
                    continue

                if decoded["type"] != ACK:
                    continue

                # Simulate loss/delay of incoming DATA ACKs.
                dropped = (
                    faults.apply("ack")
                    if faults is not None
                    else False
                )

                if dropped:
                    print(
                        f"FaultInjector: dropped incoming ACK "
                        f"{decoded['seq']}"
                    )
                    continue

                ack_seq = decoded["seq"]

                if ack_seq in outstanding:
                    packet_info = outstanding[ack_seq]

                    # Karn's algorithm:
                    # Ignore RTT samples for retransmitted packets.
                    if not packet_info["retransmitted"]:
                        sample_rtt = (
                            time.monotonic()
                            - packet_info["first_sent_at"]
                        )

                        new_timeout = rtt_estimator.update(sample_rtt)

                        print(
                            f"RTT sample: {sample_rtt * 1000:.2f} ms | "
                            f"Estimated RTT: "
                            f"{rtt_estimator.est_rtt * 1000:.2f} ms | "
                            f"Dev RTT: "
                            f"{rtt_estimator.dev_rtt * 1000:.2f} ms | "
                            f"Timeout: {new_timeout * 1000:.2f} ms"
                        )
                    else:
                        print(
                            f"Chunk {ack_seq}: RTT sample ignored "
                            f"(Karn's algorithm)"
                        )

                    del outstanding[ack_seq]
                    print(f"Chunk {ack_seq} acknowledged")

                    # Move the window forward only when its
                    # earliest unacknowledged packet is ACKed.
                    while (
                        base < next_seq
                        and base not in outstanding
                    ):
                        base += 1

            except socket.timeout:
                # The next loop checks all individual timers.
                continue

    return True


def send_file(file_path, peer_ip, peer_port, faults=None):
    """Send a file, optionally using the Day 3 FaultInjector."""
    if not os.path.isfile(file_path):
        print("File does not exist.")
        return False

    peer_address = (socket.gethostbyname(peer_ip), peer_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)

        total_chunks = math.ceil(filesize / MAX_PAYLOAD)

        metadata = {
            "file_name": filename,
            "file_size": filesize,
            "total_chunks": total_chunks
        }

        metadata_payload = json.dumps(metadata).encode("utf-8")

        meta_packet = pack_packet(
            META,
            META_SEQ,
            payload=metadata_payload
        )

        print("Sending file information...")

        if not send_and_wait_ack(
            sock, meta_packet, peer_address, META_SEQ
        ):
            print("Failed to receive META acknowledgement.")
            return False

        print("Metadata acknowledged.")

        # Empty files have zero DATA chunks.
        if total_chunks > 0:
            success = send_data_selective_repeat(
                sock,
                file_path,
                peer_address,
                total_chunks,
                faults=faults
            )

            if not success:
                return False

        # FIN sequence is exactly total_chunks.
        fin_packet = pack_packet(FIN, total_chunks)

        print("Sending FIN...")

        if not send_and_wait_ack(
            sock, fin_packet, peer_address, total_chunks
        ):
            print("Failed to receive FIN acknowledgement.")
            return False

        print("File transferred successfully.")
        return True

    finally:
        sock.close()
