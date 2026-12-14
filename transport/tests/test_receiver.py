
import socket
import threading
import json
import time

from transport.receiver import receive_file
from transport.protocol import pack_packet, META, DATA, FIN


def test_receiver_reorders_packets(tmp_path):
    port = 50102
    stop_event = threading.Event()
    ready_event = threading.Event()

    receiver_thread = threading.Thread(
        target=receive_file,
        kwargs={
            "port": port,
            "save_dir": str(tmp_path),
            "host": "127.0.0.1",
            "stop_event": stop_event,
            "ready_event": ready_event
        },
        daemon=True
    )

    receiver_thread.start()
    assert ready_event.wait(timeout=3)

    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.settimeout(2)

    try:
        chunk0 = b"A" * 1000
        chunk1 = b"B" * 1000
        chunk2 = b"C" * 500

        expected_data = chunk0 + chunk1 + chunk2

        metadata = {
            "file_name": "reorder_test.bin",
            "file_size": len(expected_data),
            "total_chunks": 3
        }

        sender.sendto(
            pack_packet(
                META,
                0xFFFFFFFF,
                payload=json.dumps(metadata).encode()
            ),
            ("127.0.0.1", port)
        )

        # Wait for META ACK.
        response, _ = sender.recvfrom(1024)

        # Send chunks deliberately out of order.
        chunks = {
            0: chunk0,
            1: chunk1,
            2: chunk2
        }

        for seq in [0, 2, 1]:
            sender.sendto(
                pack_packet(DATA, seq, payload=chunks[seq]),
                ("127.0.0.1", port)
            )

            response, _ = sender.recvfrom(1024)

        # Send FIN after all chunks have been acknowledged.
        sender.sendto(
            pack_packet(FIN, 3),
            ("127.0.0.1", port)
        )

        response, _ = sender.recvfrom(1024)

        time.sleep(0.2)

        received_file = tmp_path / "reorder_test.bin"

        assert received_file.exists()
        assert received_file.read_bytes() == expected_data

    finally:
        stop_event.set()
        sender.close()
        receiver_thread.join(timeout=2)

def test_receiver_discards_duplicate_packets(tmp_path):
    port = 50103
    stop_event = threading.Event()
    ready_event = threading.Event()

    receiver_thread = threading.Thread(
        target=receive_file,
        kwargs={
            "port": port,
            "save_dir": str(tmp_path),
            "host": "127.0.0.1",
            "stop_event": stop_event,
            "ready_event": ready_event
        },
        daemon=True
    )

    receiver_thread.start()
    assert ready_event.wait(timeout=3)

    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.settimeout(2)

    try:
        data = b"A" * 1000 + b"B" * 500

        metadata = {
            "file_name": "duplicate_test.bin",
            "file_size": len(data),
            "total_chunks": 2
        }

        sender.sendto(
            pack_packet(
                META,
                0xFFFFFFFF,
                payload=json.dumps(metadata).encode()
            ),
            ("127.0.0.1", port)
        )
        sender.recvfrom(1024)

        # Send chunk 0.
        packet0 = pack_packet(DATA, 0, payload=b"A" * 1000)
        sender.sendto(packet0, ("127.0.0.1", port))
        sender.recvfrom(1024)

        # Send the exact same chunk again.
        sender.sendto(packet0, ("127.0.0.1", port))
        sender.recvfrom(1024)

        # Send the final chunk.
        sender.sendto(
            pack_packet(DATA, 1, payload=b"B" * 500),
            ("127.0.0.1", port)
        )
        sender.recvfrom(1024)

        # Finish transfer.
        sender.sendto(
            pack_packet(FIN, 2),
            ("127.0.0.1", port)
        )
        sender.recvfrom(1024)

        time.sleep(0.2)

        received_file = tmp_path / "duplicate_test.bin"

        assert received_file.exists()
        assert received_file.read_bytes() == data
        assert received_file.stat().st_size == 1500

    finally:
        stop_event.set()
        sender.close()
        receiver_thread.join(timeout=2)

def test_receiver_accepts_empty_file(tmp_path):
    port = 50104
    stop_event = threading.Event()
    ready_event = threading.Event()

    receiver_thread = threading.Thread(
        target=receive_file,
        kwargs={
            "port": port,
            "save_dir": str(tmp_path),
            "host": "127.0.0.1",
            "stop_event": stop_event,
            "ready_event": ready_event
        },
        daemon=True
    )

    receiver_thread.start()
    assert ready_event.wait(timeout=3)

    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.settimeout(2)

    try:
        metadata = {
            "file_name": "empty_test.txt",
            "file_size": 0,
            "total_chunks": 0
        }

        # Send META.
        sender.sendto(
            pack_packet(
                META,
                0xFFFFFFFF,
                payload=json.dumps(metadata).encode()
            ),
            ("127.0.0.1", port)
        )

        response, _ = sender.recvfrom(1024)

        # Send FIN directly: there are no DATA chunks.
        sender.sendto(
            pack_packet(FIN, 0),
            ("127.0.0.1", port)
        )

        response, _ = sender.recvfrom(1024)

        time.sleep(0.2)

        received_file = tmp_path / "empty_test.txt"

        assert received_file.exists()
        assert received_file.stat().st_size == 0

    finally:
        stop_event.set()
        sender.close()
        receiver_thread.join(timeout=2)
