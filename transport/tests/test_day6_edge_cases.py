import hashlib
import socket
import time

from transport.sender import send_file
from transport.receiver import start_receiver


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_empty_file_transfer(tmp_path):
    source_dir = tmp_path / "source"
    received_dir = tmp_path / "received"

    source_dir.mkdir()
    received_dir.mkdir()

    source_file = source_dir / "empty.txt"
    source_file.write_bytes(b"")

    port = get_free_port()
    events = []

    receiver = start_receiver(str(received_dir), port)

    try:
        time.sleep(0.2)

        success = send_file(
            str(source_file),
            "127.0.0.1",
            port,
            emit_event=lambda event: events.append(event)
        )

        assert success is True

        received_file = received_dir / "empty.txt"
        assert received_file.exists()
        assert received_file.stat().st_size == 0

        assert any(
            isinstance(event, dict)
            and event.get("type") == "transfer_done"
            for event in events
        )

    finally:
        receiver.stop()


def test_non_multiple_payload_file_transfer(tmp_path):
    source_dir = tmp_path / "source"
    received_dir = tmp_path / "received"

    source_dir.mkdir()
    received_dir.mkdir()

    source_file = source_dir / "partial.bin"
    original_data = bytes(range(256)) * 4 + b"123456789"
    source_file.write_bytes(original_data)

    port = get_free_port()
    receiver = start_receiver(str(received_dir), port)

    try:
        time.sleep(0.2)

        success = send_file(
            str(source_file),
            "127.0.0.1",
            port
        )

        assert success is True

        received_file = received_dir / "partial.bin"
        assert received_file.exists()

        received_data = received_file.read_bytes()

        assert len(received_data) == 1033
        assert hashlib.sha256(received_data).hexdigest() == (
            hashlib.sha256(original_data).hexdigest()
        )

    finally:
        receiver.stop()


def test_50mb_file_transfer(tmp_path):
    source_dir = tmp_path / "source"
    received_dir = tmp_path / "received"

    source_dir.mkdir()
    received_dir.mkdir()

    source_file = source_dir / "large.bin"

    # Generate a deterministic 50 MB test file.
    block = bytes(range(256)) * 4096  # 1 MB
    with open(source_file, "wb") as f:
        for _ in range(50):
            f.write(block)

    port = get_free_port()
    receiver = start_receiver(str(received_dir), port)

    try:
        time.sleep(0.2)

        success = send_file(
            str(source_file),
            "127.0.0.1",
            port
        )

        assert success is True

        received_file = received_dir / "large.bin"
        assert received_file.exists()
        assert received_file.stat().st_size == 50 * 1024 * 1024

        def sha256(path):
            digest = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(chunk)
            return digest.hexdigest()

        assert sha256(source_file) == sha256(received_file)

    finally:
        receiver.stop()


def test_receiver_never_responds(tmp_path):
    source_file = tmp_path / "no_response.bin"
    source_file.write_bytes(b"Test timeout handling")

    events = []

    # Bind a UDP socket that stays silent.
    silent_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    silent_socket.bind(("127.0.0.1", 0))
    port = silent_socket.getsockname()[1]

    try:
        start = time.monotonic()

        success = send_file(
            str(source_file),
            "127.0.0.1",
            port,
            emit_event=lambda event: events.append(event)
        )

        elapsed = time.monotonic() - start

        assert success is False

        timeout_events = [
            event for event in events
            if event.get("type") == "timeout"
        ]

        assert len(timeout_events) == 8

        failure_events = [
            event for event in events
            if event.get("type") == "transfer_failed"
        ]

        assert len(failure_events) == 1
        assert "Eight consecutive timeouts" in failure_events[0]["reason"]

        assert elapsed < 15

    finally:
        silent_socket.close()


def test_fin_ack_loss_and_retransmission(tmp_path):
    source_file = tmp_path / "fin_loss.txt"
    source_file.write_bytes(b"")

    received_dir = tmp_path / "received"
    received_dir.mkdir()

    events = []
    port = get_free_port()

    class DropFirstFinAck:
        def __init__(self):
            self.ack_count = 0

        def apply(self, packet_kind):
            if packet_kind == "ack":
                self.ack_count += 1

                # First ACK is META; second is FIN.
                if self.ack_count == 2:
                    return True

            return False

    faults = DropFirstFinAck()
    receiver = start_receiver(str(received_dir), port)

    try:
        time.sleep(0.2)

        success = send_file(
            str(source_file),
            "127.0.0.1",
            port,
            emit_event=lambda event: events.append(event),
            faults=faults
        )

        assert success is True

        received_file = received_dir / "fin_loss.txt"
        assert received_file.exists()
        assert received_file.stat().st_size == 0

        assert faults.ack_count >= 3

        assert any(
            event.get("type") == "drop"
            and event.get("kind") == "ack"
            for event in events
        )

        assert any(
            event.get("type") == "retransmit"
            and event.get("seq") == 0
            for event in events
        )

        assert any(
            event.get("type") == "transfer_done"
            for event in events
        )

    finally:
        receiver.stop()
