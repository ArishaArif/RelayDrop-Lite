
import socket
import json
import os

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


def send_and_wait_ack(sock, packet, peer_address, expected_seq):
    sock.settimeout(0.5)

    max_retries = 8

    for attempt in range(max_retries):
        sock.sendto(packet, peer_address)

        try:
            while True:
                response, sender_address = sock.recvfrom(HEADER_SIZE + MAX_PAYLOAD)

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
            print(f"Timeout: retransmitting packet {expected_seq}")

    return False


def send_file(file_path, peer_ip, peer_port):
    if not os.path.isfile(file_path):
        print("File does not exist.")
        return False

    peer_address = (socket.gethostbyname(peer_ip), peer_port)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)

        metadata = {
            "filename": filename,
            "filesize": filesize
        }

        metadata_payload = json.dumps(metadata).encode("utf-8")

        meta_packet = pack_packet(META, 0, payload=metadata_payload)

        print("Sending file information...")

        if not send_and_wait_ack(sock, meta_packet, peer_address, 0):
            print("Failed to receive META acknowledgement.")
            return False

        print("Metadata acknowledged.")

        seq = 0

        with open(file_path, "rb") as file:
            while True:
                chunk = file.read(MAX_PAYLOAD)

                if not chunk:
                    break

                data_packet = pack_packet(DATA, seq, payload=chunk)

                if not send_and_wait_ack(sock, data_packet, peer_address, seq):
                    print(f"Failed to send chunk {seq}.")
                    return False

                print(f"Chunk {seq} acknowledged.")
                seq += 1

        fin_packet = pack_packet(FIN, seq)

        print("Sending FIN...")

        if not send_and_wait_ack(sock, fin_packet, peer_address, seq):
            print("Failed to receive FIN acknowledgement.")
            return False

        print("File transferred successfully.")
        return True

    finally:
        sock.close()
