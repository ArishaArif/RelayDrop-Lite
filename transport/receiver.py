import threading
import socket
import json
import os
import math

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

META_SEQ = 0xFFFFFFFF
RECEIVER_BUFFER_SIZE = 32


def get_available_filename(save_dir, filename):
    name, extension = os.path.splitext(filename)
    path = os.path.join(save_dir, filename)

    counter = 1

    while os.path.exists(path):
        new_filename = f"{name}_{counter}{extension}"
        path = os.path.join(save_dir, new_filename)
        counter += 1

    return path


def get_receiver_window(reorder_buffer):
    """Return the number of free slots in the receiver buffer."""
    return max(0, RECEIVER_BUFFER_SIZE - len(reorder_buffer))


def send_ack(sock, seq, sender_address, reorder_buffer):
    """Send an ACK with the current advertised receive window."""
    ack = pack_packet(
        ACK,
        seq,
        window=get_receiver_window(reorder_buffer)
    )
    sock.sendto(ack, sender_address)


def receive_file(
    port,
    save_dir,
    host="0.0.0.0",
    stop_event=None,
    ready_event=None
):
    os.makedirs(save_dir, exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((host, port))
    sock.settimeout(0.2)

    if ready_event is not None:
        ready_event.set()

    output_file = None
    output_path = None
    original_filename = None

    expected_size = 0
    total_chunks = 0
    received_size = 0
    expected_seq = 0

    metadata_received = False
    finished = False

    # Stores valid DATA packets that arrive ahead of expected_seq.
    reorder_buffer = {}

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

            # ---------------- META ----------------
            if packet_type == META:

                if seq != META_SEQ or finished:
                    continue

                try:
                    metadata = json.loads(payload.decode("utf-8"))

                    filename = os.path.basename(metadata["file_name"])
                    filesize = metadata["file_size"]
                    chunks = metadata["total_chunks"]

                    if (
                        not filename
                        or not isinstance(filesize, int)
                        or isinstance(filesize, bool)
                        or filesize < 0
                        or not isinstance(chunks, int)
                        or isinstance(chunks, bool)
                        or chunks < 0
                    ):
                        raise ValueError("Invalid metadata values")

                    expected_chunks = math.ceil(
                        filesize / MAX_PAYLOAD
                    )

                    if chunks != expected_chunks:
                        raise ValueError("Invalid total_chunks value")

                except (ValueError, KeyError, TypeError):
                    print("Invalid metadata discarded")
                    continue

                if not metadata_received:
                    expected_size = filesize
                    total_chunks = chunks
                    original_filename = filename

                    output_path = get_available_filename(
                        save_dir,
                        filename
                    )

                    output_file = open(output_path, "wb")
                    metadata_received = True

                    print(
                        f"Receiving: {os.path.basename(output_path)}"
                    )

                elif (
                    filesize != expected_size
                    or chunks != total_chunks
                    or filename != original_filename
                ):
                    continue

                # META ACK advertises available receiver capacity.
                send_ack(
                    sock,
                    META_SEQ,
                    sender_address,
                    reorder_buffer
                )

            # ---------------- DATA ----------------
            elif packet_type == DATA:

                if not metadata_received or finished:
                    continue

                if seq >= total_chunks:
                    continue

                # Validate the exact expected payload length.
                expected_payload_size = min(
                    MAX_PAYLOAD,
                    expected_size - (seq * MAX_PAYLOAD)
                )

                if len(payload) != expected_payload_size:
                    continue

                if seq < expected_seq:
                    # Already written: ACK duplicate without rewriting.
                    send_ack(
                        sock,
                        seq,
                        sender_address,
                        reorder_buffer
                    )
                    continue

                if seq >= expected_seq + RECEIVER_BUFFER_SIZE:
                    # Outside the receiver's current buffer window.
                    continue

                # Buffer the packet if it has not arrived before.
                if seq not in reorder_buffer:
                    reorder_buffer[seq] = payload

                # Write all consecutive chunks now available.
                while expected_seq in reorder_buffer:
                    chunk = reorder_buffer.pop(expected_seq)

                    output_file.write(chunk)
                    received_size += len(chunk)

                    print(f"Received chunk {expected_seq}")

                    expected_seq += 1

                # ACK after writing so the advertised window reflects
                # the actual remaining buffer capacity.
                send_ack(
                    sock,
                    seq,
                    sender_address,
                    reorder_buffer
                )

            # ---------------- FIN ----------------
            elif packet_type == FIN:

                if finished:
                    if seq == total_chunks:
                        send_ack(
                            sock,
                            seq,
                            sender_address,
                            reorder_buffer
                        )
                    continue

                if (
                    metadata_received
                    and seq == total_chunks
                    and expected_seq == total_chunks
                    and received_size == expected_size
                ):
                    output_file.close()
                    output_file = None
                    finished = True

                    print("File received successfully")

                    send_ack(
                        sock,
                        seq,
                        sender_address,
                        reorder_buffer
                    )

    finally:
        if output_file is not None:
            output_file.close()

        sock.close()

class ReceiverHandle:
    """Controls a receiver running in a background thread."""

    def __init__(self, thread, stop_event):
        self._thread = thread
        self._stop_event = stop_event

    def stop(self):
        """Stop the receiver and wait for its thread to finish."""
        self._stop_event.set()
        self._thread.join()

    def is_alive(self):
        """Return whether the receiver thread is still running."""
        return self._thread.is_alive()


def start_receiver(save_dir, port, emit_event=None):
    """
    Start a UDP receiver in a background thread.

    Returns a ReceiverHandle that can stop the receiver.
    """
    stop_event = threading.Event()
    ready_event = threading.Event()
    startup_errors = []

    def receiver_worker():
        try:
            receive_file(
                port=port,
                save_dir=save_dir,
                stop_event=stop_event,
                ready_event=ready_event
            )
        except Exception as exc:
            startup_errors.append(exc)
            ready_event.set()

    thread = threading.Thread(
        target=receiver_worker,
        name=f"RelayDrop-Receiver-{port}",
        daemon=True
    )

    thread.start()

    # Wait until the socket is bound or startup fails.
    ready_event.wait()

    if startup_errors:
        thread.join()
        raise RuntimeError(
            f"Could not start receiver on port {port}"
        ) from startup_errors[0]

    return ReceiverHandle(thread, stop_event)
