"""TCP chat between peers (contract section 7)."""
import json
import os
import socket
import threading
from datetime import datetime

HISTORY_LIMIT = 500
MAX_TEXT = 2000


class ChatError(Exception):
    """An error the browser should see: machine-readable code plus a human message."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def _now():
    return datetime.now().isoformat(timespec="seconds")


class Chat:
    def __init__(self, name, port, discovery, on_message=None):
        self.name = name
        self.port = port
        self.discovery = discovery
        self.on_message = on_message    # called with {peer_id, from, text, ts}
        self._history = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._server = None

    # ---------- public API ----------
    def start(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":
            # On Windows, SO_REUSEADDR would let two programs share the port silently
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("", self.port))
        except OSError as e:
            srv.close()
            raise RuntimeError(
                f"Cannot start the chat server on TCP port {self.port}: {e}. "
                "Is another copy using the same instance number?")
        srv.listen(5)
        srv.settimeout(1.0)
        self._server = srv
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self):
        self._stop.set()
        if self._server:
            try:
                self._server.close()
            except OSError:
                pass

    def get_history(self):
        with self._lock:
            return list(self._history)

    def send_chat(self, peer_id, text):
        """Send one chat line to a peer. Raises ChatError on any failure."""
        text = text.strip()[:MAX_TEXT]
        peer = self.discovery.get_peer(peer_id)
        if peer is None:
            raise ChatError("peer_not_found", "That peer is no longer available.")
        msg = {"from": self.name, "text": text, "ts": _now()}
        try:
            with socket.create_connection((peer["ip"], peer["chat_port"]), timeout=3) as s:
                s.sendall((json.dumps(msg) + "\n").encode("utf-8"))
        except OSError as e:
            raise ChatError("peer_unreachable",
                            f"Could not reach {peer['name']} ({peer['ip']}:{peer['chat_port']}): {e}")
        self._remember({"peer_id": peer_id, "direction": "out", **msg})
        return msg

    # ---------- internals ----------
    def _remember(self, record):
        with self._lock:
            self._history.append(record)
            del self._history[:-HISTORY_LIMIT]

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                conn, addr = self._server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._serve, args=(conn, addr[0]), daemon=True).start()

    def _serve(self, conn, sender_ip):
        conn.settimeout(10)
        try:
            with conn, conn.makefile("r", encoding="utf-8", newline="\n") as f:
                for line in f:
                    self._handle_line(line, sender_ip)
        except (OSError, ValueError):
            pass

    def _handle_line(self, line, sender_ip):
        line = line.strip()
        if not line:
            return
        try:
            msg = json.loads(line)
            sender = str(msg["from"])
            text = str(msg["text"])[:MAX_TEXT]
            ts = str(msg.get("ts") or _now())
        except (ValueError, KeyError, TypeError, AttributeError):
            return                                    # malformed line, ignore
        peer = self.discovery.find_by_name(sender)
        if peer is None:
            peer = self.discovery.find_by_ip(sender_ip)
        # The browser ignores messages whose peer_id is not a string, so use a fallback
        record = {"peer_id": peer["id"] if peer else f"unknown:{sender}",
                  "from": sender, "text": text, "ts": ts}
        self._remember({**record, "direction": "in"})
        if self.on_message:
            try:
                self.on_message(record)
            except Exception as e:
                print(f"[chat] on_message error: {e}")