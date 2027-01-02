"""File transfer integration (contract section 8).

Sending:   POST /upload -> save to uploads/<transfer_id>/ -> send_file() in a background thread
Receiving: receiver on the data port -> files land in received/ -> received_file event
Every transport event is stamped with this transfer's id and forwarded to the browser.

Works with Role A's final API:
    send_file(path, peer_ip, peer_port, emit_event, faults) -> bool
    start_receiver(save_dir, port, emit_event) -> handle with stop()
and, until that arrives, with their current code:
    send_file(path, peer_ip, peer_port), receive_file(port, save_dir, ...)
"""
import builtins
import importlib
import inspect
import math
import os
import re
import socket
import threading
import time
import uuid

try:
    from transport.protocol import MAX_PAYLOAD
except Exception:
    MAX_PAYLOAD = 1000

# Set to False once Role A's start_receiver() handles several files and emits
# transfer_start / transfer_done to its emit_event callback.
USE_PRINT_WRAPPER = True
RECEIVER_LINGER = 4.0   # seconds to keep answering a repeated FIN before restarting
class TransferError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class _PlaceholderFaults:
    """Used until Role A's FaultInjector exists. Stores the values only."""

    def __init__(self):
        self._lock = threading.Lock()
        self.loss_percent = 0
        self.delay_ms = 0

    def set_loss(self, percent):
        with self._lock:
            self.loss_percent = percent

    def set_delay(self, ms):
        with self._lock:
            self.delay_ms = ms


def _find(name, modules=("transport", "transport.sender", "transport.receiver", "transport.faults")):
    """Look for a function or class in Role A's modules."""
    for module_name in modules:
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        found = getattr(module, name, None)
        if found is not None:
            return found
    return None


def _safe_name(filename):
    name = os.path.basename((filename or "").replace("\\", "/"))
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name[:200]


class _LegacyReceiver:
    """TEMPORARY. Wraps Role A's current receive_file(), which serves only ONE file
    per run and does not report completion. It listens to the two messages that
    function prints ("Receiving: <name>" and "File received successfully"), then
    restarts the receiver so the next file can arrive. Delete this class once
    Role A provides start_receiver()."""

    def __init__(self, module, save_dir, port, on_file):
        self._module = module
        self._save_dir = save_dir
        self._port = port
        self._on_file = on_file
        self._name = None
        self._stopped = False
        self._stop_event = None
        self._thread = None

    def start(self):
        self._module.print = self._on_print     # only receiver.py's print() calls come here
        self._spawn(None)

    def stop(self):
        self._stopped = True
        if self._stop_event:
            self._stop_event.set()

    def _spawn(self, previous):
        stop_event = threading.Event()
        thread = threading.Thread(target=self._run, args=(stop_event, previous), daemon=True)
        self._stop_event = stop_event
        self._thread = thread
        thread.start()

    def _run(self, stop_event, previous):
        if previous is not None:
            previous.join(timeout=5)            # wait until the old socket is closed
        try:
            self._module.receive_file(self._port, self._save_dir, stop_event=stop_event)
        except OSError as e:
            print(f"[transfer] receiver stopped: {e}")

    def _on_print(self, *args, **kwargs):
        builtins.print(*args, **kwargs)
        text = " ".join(str(a) for a in args)
        if text.startswith("Receiving: "):
            self._name = text[len("Receiving: "):].strip()
        elif text.startswith("File received successfully") and self._name and not self._stopped:
            name, self._name = self._name, None
            path = os.path.join(self._save_dir, name)
            size = os.path.getsize(path) if os.path.exists(path) else 0
            timer = threading.Timer(RECEIVER_LINGER, self._restart,
                                    args=(self._stop_event, self._thread))
            timer.daemon = True
            timer.start()                       # keep answering a repeated FIN for a few seconds         # a fresh one takes over
            self._on_file(name, size)

    def _restart(self, old_event, old_thread):
            if self._stopped:
                return
            old_event.set()
            self._spawn(old_thread)


class TransferManager:
    def __init__(self, base_dir, data_port, discovery, emit_to_browser):
        self.upload_dir = os.path.join(base_dir, "uploads")
        self.received_dir = os.path.join(base_dir, "received")
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.received_dir, exist_ok=True)
        self.data_port = data_port
        self.discovery = discovery
        self._browser = emit_to_browser
        self._lock = threading.Lock()
        self._active = None
        self._incoming = None
        self._receiver = None

        self._send_file = _find("send_file")
        self._start_receiver = _find("start_receiver")
        injector = _find("FaultInjector")
        self.faults = injector() if injector else _PlaceholderFaults()
        self._has_events = bool(
            self._send_file and "emit_event" in inspect.signature(self._send_file).parameters)
        mode = "final API (events)" if self._has_events else "current API (no events yet)"
        print(f"[transfer] transport: {mode}")

    # ---------- receiving ----------
    def start_receiver(self):
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.bind(("", self.data_port))     # raises OSError if the UDP port is taken
        finally:
            probe.close()
        try:
            module = importlib.import_module("transport.receiver")
        except Exception:
            module = None
        if USE_PRINT_WRAPPER and module is not None and hasattr(module, "receive_file"):
            self._receiver = _LegacyReceiver(module, self.received_dir, self.data_port,
                                             self._announce_received)
            self._receiver.start()
        elif self._start_receiver:
            self._receiver = self._start_receiver(self.received_dir, self.data_port,
                                                  self._on_receiver_event)
        else:
            print("[transfer] no receiver found in transport/ yet, files cannot be received")

    def stop(self):
        if self._receiver:
            try:
                self._receiver.stop()
            except Exception:
                pass

    def _on_receiver_event(self, event):
        """Receiver-side events are NOT forwarded to the browser (the sender's page shows
        the packets). We only use them to know when a file has been received."""
        kind = event.get("type")
        if kind == "transfer_start":
            self._incoming = {"name": event.get("file_name"), "size": event.get("file_size", 0)}
        elif kind == "transfer_done" and self._incoming:
            incoming, self._incoming = self._incoming, None
            self._announce_received(incoming["name"], incoming["size"])
        elif kind == "transfer_failed":
            self._incoming = None

    def _announce_received(self, name, size):
        peers = self.discovery.get_peers()
        sender = peers[0]["name"] if len(peers) == 1 else "Unknown peer"
        print(f"[transfer] received {name} ({size} bytes)")
        self._browser("received_file", {"file_name": name, "size": size, "from": sender})

    # ---------- sending ----------
    def set_faults(self, loss_percent, delay_ms):
        self.faults.set_loss(loss_percent)
        self.faults.set_delay(delay_ms)

    def start_send(self, file_storage, peer_id):
        """Validate, save the upload, start the transfer thread. Returns the transfer_id."""
        if self._send_file is None:
            raise TransferError("transport_unavailable", "The transport module is not available.", 503)
        peer = self.discovery.get_peer(peer_id)
        if peer is None:
            raise TransferError("peer_not_found", "That peer is no longer available.", 404)
        name = _safe_name(file_storage.filename)
        if not name:
            raise TransferError("invalid_file", "No file was selected.")
        with self._lock:
            if self._active:
                raise TransferError("transfer_in_progress", "Wait for the current transfer to finish.", 409)
            transfer_id = uuid.uuid4().hex
            self._active = transfer_id
        try:
            folder = os.path.join(self.upload_dir, transfer_id)
            os.makedirs(folder)
            path = os.path.join(folder, name)
            file_storage.save(path)
        except OSError as e:
            self._release()
            raise TransferError("upload_failed", f"Could not save the upload: {e}", 500)
        threading.Thread(target=self._run_send, args=(transfer_id, path, peer), daemon=True).start()
        return transfer_id

    def _release(self):
        with self._lock:
            self._active = None

    def _run_send(self, transfer_id, path, peer):
        started = time.monotonic()
        seen = {"terminal": False, "reason": None}

        def emit_event(event):
            ev = dict(event)
            ev["transfer_id"] = transfer_id
            ev.setdefault("t", round(time.monotonic() - started, 3))
            if ev.get("type") in ("transfer_done", "transfer_failed"):
                seen["terminal"] = True
                seen["reason"] = ev.get("reason")
            self._browser("event", ev)

        ok = False
        reason = "The transfer did not complete."
        try:
            ok = self._send(path, peer["ip"], peer["data_port"], emit_event, started)
        except Exception as e:
            reason = f"Transfer error: {e}"
        finally:
            self._release()
        if not ok:
            reason = seen["reason"] or reason
            if not seen["terminal"]:
                emit_event({"type": "transfer_failed", "reason": reason})
            self._browser("error", {"code": "transfer_failed", "message": reason})

    def _send(self, path, ip, port, emit_event, started):
        if self._has_events:
            return bool(self._send_file(path, ip, port, emit_event, self.faults))
        # Current transport has no events: report start and end ourselves.
        size = os.path.getsize(path)
        emit_event({"type": "transfer_start", "file_name": os.path.basename(path),
                    "file_size": size, "total_chunks": math.ceil(size / MAX_PAYLOAD)})
        ok = bool(self._send_file(path, ip, port))
        if ok:
            emit_event({"type": "transfer_done",
                        "duration_s": round(time.monotonic() - started, 3),
                        "retransmissions": 0})
        return ok