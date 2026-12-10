
import os
import threading
import hashlib

from transport.sender import send_file
from transport.receiver import receive_file


# Demo configuration
RECEIVER_IP = "127.0.0.1"
RECEIVER_PORT = 50002

UPLOADS_DIR = "uploads"
RECEIVED_DIR = "received"

TEST_FILENAME = "day1_test_1mb.bin"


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

    create_test_file(source_path)

    print("Created 1 MB test file.")

    previous_files = set(os.listdir(RECEIVED_DIR))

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

        print("Receiver is ready.")
        print("Starting file transfer...\n")

        transfer_success = send_file(
            source_path,
            RECEIVER_IP,
            RECEIVER_PORT
        )

        if not transfer_success:
            print("\nFile transfer failed.")
            return

    finally:
        stop_event.set()
        receiver_thread.join(timeout=2)

    current_files = set(os.listdir(RECEIVED_DIR))
    new_files = current_files - previous_files

    if len(new_files) != 1:
        print("Could not identify the received file.")
        return

    received_filename = new_files.pop()
    received_path = os.path.join(RECEIVED_DIR, received_filename)

    original_hash = calculate_sha256(source_path)
    received_hash = calculate_sha256(received_path)

    print("\n========== TRANSFER VERIFICATION ==========")

    print(f"Original SHA-256:  {original_hash}")
    print(f"Received SHA-256:  {received_hash}")

    if original_hash == received_hash:
        print("\nSUCCESS: Files match!")
    else:
        print("\nFAILURE: Files do not match!")


if __name__ == "__main__":
    main()
