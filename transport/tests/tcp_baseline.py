
import csv
import hashlib
import os
import random
import socket
import tempfile
import threading
import time


HOST = "127.0.0.1"
FILE_SIZE = 2 * 1024 * 1024
BUFFER_SIZE = 64 * 1024

RESULTS_DIR = os.path.join("docs", "results")
CSV_PATH = os.path.join(RESULTS_DIR, "tcp_baseline.csv")


def create_test_file(path):
    rng = random.Random(42)
    data = rng.randbytes(FILE_SIZE)

    with open(path, "wb") as file:
        file.write(data)


def calculate_sha256(path):
    sha256 = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(BUFFER_SIZE), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def receive_file(server_socket, output_path, ready_event, result):
    try:
        server_socket.bind((HOST, 0))
        server_socket.listen(1)

        result["port"] = server_socket.getsockname()[1]
        ready_event.set()

        connection, _ = server_socket.accept()

        with connection:
            received = 0

            with open(output_path, "wb") as file:
                while received < FILE_SIZE:
                    chunk = connection.recv(
                        min(BUFFER_SIZE, FILE_SIZE - received)
                    )

                    if not chunk:
                        break

                    file.write(chunk)
                    received += len(chunk)

            result["received_bytes"] = received

    except Exception as error:
        result["error"] = str(error)
        ready_event.set()


def run_baseline(source_path, output_path):
    ready_event = threading.Event()
    result = {}

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        receiver_thread = threading.Thread(
            target=receive_file,
            args=(server, output_path, ready_event, result),
            daemon=True
        )

        receiver_thread.start()

        if not ready_event.wait(timeout=5):
            raise RuntimeError("TCP receiver failed to start.")

        if "error" in result:
            raise RuntimeError(result["error"])

        start_time = time.perf_counter()

        try:
            with socket.socket(
                socket.AF_INET, socket.SOCK_STREAM
            ) as client:

                client.connect((HOST, result["port"]))

                with open(source_path, "rb") as file:
                    while True:
                        chunk = file.read(BUFFER_SIZE)

                        if not chunk:
                            break

                        client.sendall(chunk)

                client.shutdown(socket.SHUT_WR)

            receiver_thread.join(timeout=30)

            if receiver_thread.is_alive():
                raise RuntimeError("TCP receiver did not finish.")

        finally:
            if receiver_thread.is_alive():
                receiver_thread.join(timeout=2)

        duration = time.perf_counter() - start_time

    if "error" in result:
        raise RuntimeError(result["error"])

    if result.get("received_bytes") != FILE_SIZE:
        raise RuntimeError(
            f"Incomplete transfer: received "
            f"{result.get('received_bytes', 0)} of {FILE_SIZE} bytes."
        )

    original_hash = calculate_sha256(source_path)
    received_hash = calculate_sha256(output_path)

    hash_ok = original_hash == received_hash

    return duration, hash_ok


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp_dir:
        source_path = os.path.join(temp_dir, "benchmark_2mb.bin")
        output_path = os.path.join(temp_dir, "received_2mb.bin")

        print("Creating deterministic 2 MB test file...")
        create_test_file(source_path)

        print("Running TCP baseline on localhost (0% simulated loss)...")

        duration, hash_ok = run_baseline(
            source_path,
            output_path
        )

        throughput = (FILE_SIZE / (1024 * 1024)) / duration

        print("\n========== TCP BASELINE RESULTS ==========")
        print(f"Protocol: TCP")
        print(f"Host: {HOST}")
        print(f"File size: {FILE_SIZE / (1024 * 1024):.2f} MB")
        print(f"Simulated loss: 0%")
        print(f"Transfer time: {duration:.4f} seconds")
        print(f"Throughput: {throughput:.2f} MB/s")
        print(f"SHA-256 match: {hash_ok}")

        if not hash_ok:
            raise RuntimeError("TCP file verification failed.")

        with open(CSV_PATH, "w", newline="") as csvfile:
            writer = csv.writer(csvfile)

            writer.writerow([
                "protocol",
                "file_size_bytes",
                "loss_percent",
                "transfer_time_s",
                "throughput_mb_s",
                "hash_ok"
            ])

            writer.writerow([
                "TCP",
                FILE_SIZE,
                0,
                round(duration, 4),
                round(throughput, 4),
                hash_ok
            ])

        print(f"\nResults saved to: {CSV_PATH}")


if __name__ == "__main__":
    main()
