
import os
import threading
import hashlib

from transport.sender import send_file
from transport.receiver import receive_file
from transport.faults import FaultInjector


# Demo configuration
RECEIVER_IP = "127.0.0.1"
RECEIVER_PORT = 50002

UPLOADS_DIR = "uploads"
RECEIVED_DIR = "received"

TEST_FILENAME = "day1_test_1mb.bin"

# Day 3 fault-injection configuration
LOSS_PERCENT = 5
DELAY_MS = 2


def calculate_sha256(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        while True:
            chunk = file.read(4096)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


def create_test_file(file_path):
    data = bytes(range(256)) * 3906 + bytes(range(64))

    with open(file_path, "wb") as file:
        file.write(data)


def main():
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    os.makedirs(RECEIVED_DIR, exist_ok=True)

    source_path = os.path.join(UPLOADS_DIR, TEST_FILENAME)
    received_path = os.path.join(RECEIVED_DIR, TEST_FILENAME)

    create_test_file(source_path)

    print("Created 1 MB test file.")

    # Remove an older received file so verification is unambiguous.
    if os.path.exists(received_path):
        os.remove(received_path)

    # Configure Day 3 fault injection.
    faults = FaultInjector(
        loss_percent=LOSS_PERCENT,
        delay_ms=DELAY_MS
    )

    print(f"Fault injection: {LOSS_PERCENT}% packet loss")
    print(f"Artificial delay: {DELAY_MS} ms")
    
    stop_event = threading.Event()
    ready_event = threading.Event()

    receiver_thread = threading.Thread(
        target=receive_file,
        kwargs={
            "port": RECEIVER_PORT,
            "save_dir": RECEIVED_DIR,
            "host": "0.0.0.0",
            "stop_event": stop_event,
            "ready_event": ready_event
        },
        daemon=True
    )

    receiver_thread.start()

    try:
        if not ready_event.wait(timeout=5):
            print("Receiver failed to start.")
            return

        print("\nReceiver is ready.")
        print("Starting file transfer with injected faults...\n")

        transfer_success = send_file(
            source_path,
            RECEIVER_IP,
            RECEIVER_PORT,
            faults=faults
        )

        if not transfer_success:
            print("\nFile transfer failed.")
            return

    finally:
        stop_event.set()
        receiver_thread.join(timeout=2)

    if not os.path.exists(received_path):
        print("Received file was not created.")
        return

    original_hash = calculate_sha256(source_path)
    received_hash = calculate_sha256(received_path)

    print("\n========== TRANSFER VERIFICATION ==========")

    print(f"Original SHA-256:  {original_hash}")
    print(f"Received SHA-256:  {received_hash}")

    if original_hash == received_hash:
        print("\nSUCCESS: Files match despite injected faults!")
    else:
        print("\nFAILURE: Files do not match!")


if __name__ == "__main__":
    main()
