
import csv
import hashlib
import json
import os
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr

from transport.faults import FaultInjector
from transport.receiver import start_receiver
from transport.sender import send_file


ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "docs" / "results" / "failed_run_results.csv"
LOG_DIR = ROOT / "docs" / "results" / "experiment_logs"

FILE_SIZE = 2 * 1024 * 1024
HOST = "127.0.0.1"
MAX_SECONDS_PER_RUN = 300

# Only rerun the two failed experiments.
EXPERIMENTS = [
    (10, 2),
    (20, 1),
]


def sha256_file(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def create_test_file(path):
    rng = random.Random(42)

    with open(path, "wb") as file:
        remaining = FILE_SIZE

        while remaining:
            chunk = rng.randbytes(min(65536, remaining))
            file.write(chunk)
            remaining -= len(chunk)


def run_worker(source_file, loss_percent, run_number, expected_hash):
    events = []
    event_lock = threading.Lock()

    def collect_event(event):
        with event_lock:
            events.append(event)

    port = get_free_port()

    received_dir = (
        source_file.parent / f"received_{loss_percent}_{run_number}"
    )
    received_dir.mkdir(parents=True, exist_ok=True)

    receiver = None
    start_time = time.monotonic()
    success = False
    error = ""

    try:
        receiver = start_receiver(
            save_dir=str(received_dir),
            port=port
        )

        faults = FaultInjector(loss_percent=loss_percent)

        with open(os.devnull, "w") as devnull:
            with redirect_stdout(devnull), redirect_stderr(devnull):
                success = send_file(
                    file_path=str(source_file),
                    peer_ip=HOST,
                    peer_port=port,
                    emit_event=collect_event,
                    faults=faults
                )

    except Exception as exc:
        error = repr(exc)

    finally:
        if receiver is not None:
            receiver.stop()

    elapsed = time.monotonic() - start_time

    with event_lock:
        event_snapshot = list(events)

    received_files = [
        path for path in received_dir.iterdir()
        if path.is_file()
    ]

    received_file = received_files[0] if received_files else None

    hash_ok = (
        success
        and received_file is not None
        and sha256_file(received_file) == expected_hash
    )

    sent_count = sum(
        event["type"] == "sent" for event in event_snapshot
    )

    retransmissions = sum(
        event["type"] == "retransmit" for event in event_snapshot
    )

    rtt_samples = [
        event["rtt_ms"]
        for event in event_snapshot
        if event["type"] == "ack"
        and event.get("rtt_ms") is not None
    ]

    avg_rtt = (
        sum(rtt_samples) / len(rtt_samples)
        if rtt_samples else 0.0
    )

    retransmission_pct = (
        retransmissions / sent_count * 100
        if sent_count else 0.0
    )

    done_event = next(
        (
            event for event in event_snapshot
            if event["type"] == "transfer_done"
        ),
        None
    )

    failure_event = next(
        (
            event for event in reversed(event_snapshot)
            if event["type"] == "transfer_failed"
        ),
        None
    )

    transfer_time = (
        done_event["duration_s"]
        if done_event else elapsed
    )

    return {
        "loss_percent": loss_percent,
        "run": run_number,
        "transfer_time_s": round(transfer_time, 4),
        "packets_sent": sent_count,
        "retransmissions": retransmissions,
        "retransmission_pct": round(retransmission_pct, 2),
        "avg_rtt_ms": round(avg_rtt, 3),
        "hash_ok": hash_ok,
        "success": success,
        "error": error,
        "failure_reason": (
            failure_event.get("reason", "")
            if failure_event else ""
        ),
        "last_events": (
            event_snapshot[-20:] if not success else []
        )
    }


def worker_mode():
    source_file = Path(sys.argv[2])
    loss_percent = int(sys.argv[3])
    run_number = int(sys.argv[4])
    expected_hash = sys.argv[5]
    result_path = Path(sys.argv[6])

    result = run_worker(
        source_file,
        loss_percent,
        run_number,
        expected_hash
    )

    result_path.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )


def run_isolated_experiment(source_file, loss, run_number, expected_hash):
    result_path = (
        source_file.parent / f"result_{loss}_{run_number}.json"
    )

    command = [
        sys.executable,
        "-m",
        "transport.tests.run_experiments",
        "--worker",
        str(source_file),
        str(loss),
        str(run_number),
        expected_hash,
        str(result_path)
    ]

    log_path = LOG_DIR / f"loss_{loss}_run_{run_number}.log"

    try:
        completed = subprocess.run(
            command,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=MAX_SECONDS_PER_RUN
        )

        log_path.write_text(
            completed.stdout + "\n" + completed.stderr,
            encoding="utf-8"
        )

        if completed.returncode != 0:
            raise RuntimeError(
                f"Worker exited with code {completed.returncode}"
            )

        if not result_path.exists():
            raise RuntimeError("Worker did not create its result file")

        result = json.loads(
            result_path.read_text(encoding="utf-8")
        )

        if not result["success"]:
            diagnostic_path = (
                LOG_DIR /
                f"failure_{loss}_run_{run_number}.json"
            )

            diagnostic_path.write_text(
                json.dumps(result, indent=2),
                encoding="utf-8"
            )

        return result

    except subprocess.TimeoutExpired:
        log_path.write_text(
            f"TIMEOUT: exceeded {MAX_SECONDS_PER_RUN} seconds.\n",
            encoding="utf-8"
        )

        return {
            "loss_percent": loss,
            "run": run_number,
            "transfer_time_s": MAX_SECONDS_PER_RUN,
            "packets_sent": 0,
            "retransmissions": 0,
            "retransmission_pct": 0.0,
            "avg_rtt_ms": 0.0,
            "hash_ok": False,
            "success": False,
            "error": "Timed out",
            "failure_reason": "Worker time limit exceeded",
            "last_events": []
        }

    except Exception as exc:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write(f"\nERROR: {exc}\n")

        return {
            "loss_percent": loss,
            "run": run_number,
            "transfer_time_s": 0.0,
            "packets_sent": 0,
            "retransmissions": 0,
            "retransmission_pct": 0.0,
            "avg_rtt_ms": 0.0,
            "hash_ok": False,
            "success": False,
            "error": str(exc),
            "failure_reason": str(exc),
            "last_events": []
        }


def main():
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    with tempfile.TemporaryDirectory(
        prefix="relaydrop_diagnostics_"
    ) as temp:
        temp_dir = Path(temp)
        source_file = temp_dir / "experiment_2mb.bin"

        print("Creating 2 MB test file...", flush=True)
        create_test_file(source_file)

        expected_hash = sha256_file(source_file)

        for index, (loss, run_number) in enumerate(EXPERIMENTS, start=1):
            print(
                f"\n[{index}/{len(EXPERIMENTS)}] "
                f"Rerunning loss={loss}% run={run_number}",
                flush=True
            )

            result = run_isolated_experiment(
                source_file,
                loss,
                run_number,
                expected_hash
            )

            results.append(result)

            print(
                f"Success: {result['success']} | "
                f"Hash OK: {result['hash_ok']} | "
                f"Packets sent: {result['packets_sent']} | "
                f"Retransmissions: {result['retransmissions']} | "
                f"Failure: {result['failure_reason'] or 'None'}",
                flush=True
            )

    fieldnames = [
        "loss_percent",
        "run",
        "transfer_time_s",
        "packets_sent",
        "retransmissions",
        "retransmission_pct",
        "avg_rtt_ms",
        "hash_ok",
        "success",
        "error",
        "failure_reason"
    ]

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()

        for result in results:
            row = {
                key: value
                for key, value in result.items()
                if key in fieldnames
            }
            writer.writerow(row)

    print("\nDiagnostic reruns finished.", flush=True)
    print(f"Results: {CSV_PATH}", flush=True)
    print(f"Logs: {LOG_DIR}", flush=True)

    for result in results:
        print(
            f"Loss {result['loss_percent']}%, "
            f"run {result['run']}: "
            f"{'PASS' if result['success'] and result['hash_ok'] else 'FAIL'}",
            flush=True
        )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker_mode()
    else:
        main()
