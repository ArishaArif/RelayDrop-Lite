
import socket
import json
import os

from transport.protocol import (
    unpack_packet,
    pack_packet,
    META,
    DATA,
    ACK,
    FIN,
    HEADER_SIZE,
    MAX_PAYLOAD
)


def get_available_filename(save_dir, filename):
    name, extension = os.path.splitext(filename)
    path = os.path.join(save_dir, filename)

    counter = 1

    while os.path.exists(path):
        new_filename = f"{name}_{counter}{extension}"
        path = os.path.join(save_dir, new_filename)
        counter += 1

    return path


def receive_file(port, save_dir, host="0.0.0.0", stop_event=None, ready_event=None):
    os.makedirs(save_dir, exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((host, port))
    sock.settimeout(0.2)
    if ready_event is not None:
       ready_event.set()
    output_file = None
    expected_size = 0
    received_size = 0
    expected_seq = 0
    metadata_received = False
    finished = False

    print(f"Receiver listening on {host}:{port}")

    try:
        while stop_event is None or not stop_event.is_set():

            try:
                packet, sender_address = sock.recvfrom(
                    HEADER_SIZE + MAX_PAYLOAD
                )
            except socket.timeout:
                continue

            try:
                decoded = unpack_packet(packet)
            except ValueError:
                print("Corrupted packet discarded")
                continue

            packet_type = decoded["type"]
            seq = decoded["seq"]
            payload = decoded["payload"]

            if packet_type == META:

                if finished:
                    continue

                try:
                    metadata = json.loads(payload.decode("utf-8"))
                    filename = os.path.basename(metadata["filename"])
                    filesize = metadata["filesize"]

                    if (
                        not filename
                        or not isinstance(filesize, int)
                        or isinstance(filesize, bool)
                        or filesize < 0
                    ):
                        continue

                except (ValueError, KeyError, TypeError):
                    print("Invalid metadata discarded")
                    continue

                if not metadata_received:
                    expected_size = filesize

                    output_path = get_available_filename(
                        save_dir, filename
                    )

                    output_file = open(output_path, "wb")
                    metadata_received = True

                    print(f"Receiving: {os.path.basename(output_path)}")

                ack = pack_packet(ACK, seq)
                sock.sendto(ack, sender_address)

            elif packet_type == DATA:

                if not metadata_received or finished:
                    continue

                if seq == expected_seq:
                    if received_size + len(payload) > expected_size:
                        continue

                    output_file.write(payload)
                    received_size += len(payload)
                    expected_seq += 1

                    print(f"Received chunk {seq}")

                    ack = pack_packet(ACK, seq)
                    sock.sendto(ack, sender_address)

                elif seq == expected_seq - 1:
                    # Duplicate packet: acknowledge, but do not write again.
                    ack = pack_packet(ACK, seq)
                    sock.sendto(ack, sender_address)

            elif packet_type == FIN:

                if (
                    metadata_received
                    and received_size == expected_size
                    and seq == expected_seq
                ):
                    if not finished:
                        output_file.close()
                        output_file = None
                        finished = True

                        print("File received successfully")

                    # Also acknowledge retransmitted FIN packets.
                    ack = pack_packet(ACK, seq)
                    sock.sendto(ack, sender_address)

    finally:
        if output_file is not None:
            output_file.close()

        sock.close()
