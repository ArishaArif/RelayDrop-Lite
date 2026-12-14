import os
import time
import socket
import hashlib
import tempfile
import threading
import contextlib
import io

from transport.receiver import receive_file
from transport.sender_stop_wait import send_file as send_stop_wait
import transport.sender as selective_repeat


RECEIVER_IP = "127.0.0.1"
STOP_WAIT_PORT = 50110
SELECTIVE_REPEAT_PORT = 50111

TEST_FILENAME = "benchmark_test_1mb.bin"


def create_test_file(path):
    data = bytes(range(256)) * 3906 + bytes(range(64))

    with open(path, "wb") as file:
        file.write(data)


def calculate_sha256(path):
    sha256 = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def run_benchmark(sender_function, port, source_path):
    with tempfile.TemporaryDirectory() as output_dir:
        stop_event = threading.Event()
        ready_event = threading.Event()

        receiver_thread = threading.Thread(
            target=receive_file,
            kwargs={
                "port": port,
                "save_dir": output_dir,
                "host": "127.0.0.1",
                "stop_event": stop_event,
                "ready_event": ready_event
            },
            daemon=True
        )

        receiver_thread.start()

        if not ready_event.wait(timeout=5):
            stop_event.set()
            receiver_thread.join(timeout=2)
            raise RuntimeError("Receiver failed to start.")

        try:
            # Capture verbose packet logs so the benchmark output
            # stays readable.
            logs = io.StringIO()

            start_time = time.perf_counter()

            with contextlib.redirect_stdout(logs):
                success = sender_function(
                    source_path,
                    RECEIVER_IP,
                    port
                )

            duration = time.perf_counter() - start_time

            if not success:
                print(logs.getvalue())
                raise RuntimeError("File transfer failed.")

        finally:
            stop_event.set()
            receiver_thread.join(timeout=2)

        received_files = os.listdir(output_dir)

        if len(received_files) != 1:
            raise RuntimeError(
                f"Expected one received file, found {len(received_files)}."
            )

        received_path = os.path.join(
            output_dir,
            received_files[0]
        )

        original_hash = calculate_sha256(source_path)
        received_hash = calculate_sha256(received_path)

        return duration, original_hash == received_hash


def main():
    with tempfile.TemporaryDirectory() as input_dir:
        source_path = os.path.join(input_dir, TEST_FILENAME)

        create_test_file(source_path)

        print("Created 1 MB benchmark file.")
        print("Temporary DATA loss disabled for fair comparison.\n")

        # Disable temporary loss only in this benchmark process.
        original_loss_rate = selective_repeat.TEMPORARY_DATA_LOSS_RATE
        selective_repeat.TEMPORARY_DATA_LOSS_RATE = 0.0

        try:
            print("Running Day 1: Stop-and-Wait...")
            stop_wait_time, stop_wait_match = run_benchmark(
                send_stop_wait,
                STOP_WAIT_PORT,
                source_path
            )

            print("Running Day 2: Selective Repeat...")
            selective_time, selective_match = run_benchmark(
                selective_repeat.send_file,
                SELECTIVE_REPEAT_PORT,
                source_path
            )

        finally:
            selective_repeat.TEMPORARY_DATA_LOSS_RATE = original_loss_rate

        print("\n========== BENCHMARK RESULTS ==========")

        print(f"Stop-and-Wait:     {stop_wait_time:.3f} seconds")
        print(f"Selective Repeat:  {selective_time:.3f} seconds")

        print(f"\nStop-and-Wait SHA-256 match:    {stop_wait_match}")
        print(f"Selective Repeat SHA-256 match: {selective_match}")

        if not stop_wait_match or not selective_match:
            print("\nERROR: At least one file verification failed.")
            return

        if selective_time < stop_wait_time:
            improvement = (
                (stop_wait_time - selective_time) / stop_wait_time
            ) * 100

            print(f"\nSelective Repeat was {improvement:.2f}% faster.")
        elif selective_time > stop_wait_time:
            print("\nSelective Repeat was slower in this run.")
        else:
            print("\nBoth methods took approximately the same time.")


if __name__ == "__main__":
    main()