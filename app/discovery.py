"""UDP broadcast peer discovery (contract section 6)."""
import json
import socket
import threading
import time
import uuid
import ipaddress

from app import config

APP_NAME = "RelayDrop Lite"


class Discovery:
    def __init__(self, name, chat_port, data_port, on_change=None):
        self.id = str(uuid.uuid4())
        self.name = name
        self.chat_port = chat_port
        self.data_port = data_port
        self.on_change = on_change      # called with the public peer list when it changes
        self._peers = {}                # id -> {id, name, ip, chat_port, data_port, last_seen}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._sock = None
        self._last_public = []

    # ---------- public API ----------
    def start(self):
        self._sock = self._make_socket()
        for target in (self._announce_loop, self._listen_loop, self._expire_loop):
            threading.Thread(target=target, daemon=True).start()

    def stop(self):
        self._stop.set()
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass

    def get_peers(self):
        """Public list in the contract shape: [{id, name, ip}]."""
        with self._lock:
            return self._public_list()

    def find_by_name(self, name):
        with self._lock:
            for peer in self._peers.values():
                if peer["name"] == name:
                    return dict(peer)
        return None

    def get_peer(self, peer_id):
        """Full record (with chat_port and data_port) for chat and transfer."""
        with self._lock:
            peer = self._peers.get(peer_id)
            return dict(peer) if peer else None

    def find_by_ip(self, ip):
        with self._lock:
            for peer in self._peers.values():
                if peer["ip"] == ip:
                    return dict(peer)
        return None

    def add_peer(self, ip, instance=0):
        """Add a persistent peer for a known IPv4 address and instance number."""
        try:
            address = ipaddress.ip_address(str(ip))
            if address.version != 4:
                raise ValueError("IP is not IPv4")
        except (TypeError, ValueError):
            raise ValueError("ip must be a valid IPv4 address")
        if isinstance(instance, bool) or not isinstance(instance, int) or not 0 <= instance <= 99:
            raise ValueError("instance must be an integer from 0 to 99")

        chat_port = config.CHAT_BASE_PORT + config.INSTANCE_STEP * instance
        data_port = config.DATA_BASE_PORT + config.INSTANCE_STEP * instance
        peer_id = f"manual-{address}-{instance}"
        name = str(address) if instance == 0 else f"{address}#{instance}"
        entry = {
            "id": peer_id,
            "name": name,
            "ip": str(address),
            "chat_port": chat_port,
            "data_port": data_port,
            "last_seen": None,
            "manual": True,
        }
        with self._lock:
            for existing_id, existing in list(self._peers.items()):
                if (existing_id == peer_id or
                    (existing.get("manual") and existing["ip"] == str(address) and
                     existing["chat_port"] == chat_port)):
                    del self._peers[existing_id]
            self._peers[peer_id] = entry
        self._notify_if_changed()
        return dict(entry)

    # ---------- internals ----------
    def _public_list(self):
        peers = sorted(self._peers.values(), key=lambda p: (p["name"], p["id"]))
        return [{"id": p["id"], "name": p["name"], "ip": p["ip"]} for p in peers]

    def _make_socket(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):          # not available on Windows
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        try:
            sock.bind(("", config.DISCOVERY_PORT))
        except OSError as e:
            sock.close()
            raise RuntimeError(f"Cannot bind discovery port {config.DISCOVERY_PORT}: {e}")
        sock.settimeout(1.0)
        return sock

    def _announce_loop(self):
        message = json.dumps({
            "app": APP_NAME,
            "id": self.id,
            "name": self.name,
            "chat_port": self.chat_port,
            "data_port": self.data_port,
        }).encode("utf-8")
        warned = False
        while not self._stop.is_set():
            try:
                self._sock.sendto(message, (config.BROADCAST_ADDR, config.DISCOVERY_PORT))
                warned = False
            except OSError as e:
                if not self._stop.is_set() and not warned:
                    print(f"[discovery] broadcast failed: {e}")
                    warned = True
            self._stop.wait(config.ANNOUNCE_INTERVAL)

    def _listen_loop(self):
        while not self._stop.is_set():
            try:
                data, addr = self._sock.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                if self._stop.is_set():
                    break
                time.sleep(0.5)     # Windows can raise connection-reset on UDP; keep listening
                continue
            self._handle(data, addr[0])

    def _handle(self, data, ip):
        try:
            msg = json.loads(data.decode("utf-8"))
            if msg.get("app") != APP_NAME:
                return
            peer_id = str(msg["id"])
            if peer_id == self.id:                    # ignore our own broadcast
                return
            entry = {
                "id": peer_id,
                "name": str(msg["name"]),
                "ip": ip,
                "chat_port": int(msg["chat_port"]),
                "data_port": int(msg["data_port"]),
                "last_seen": time.monotonic(),
                "manual": False,
            }
        except (ValueError, KeyError, TypeError):
            return                                    # not one of ours, ignore
        with self._lock:
            for existing_id, existing in list(self._peers.items()):
                if (existing.get("manual") and
                    existing["ip"] == ip and
                    existing["chat_port"] == entry["chat_port"]):
                    del self._peers[existing_id]
            self._peers[peer_id] = entry
        self._notify_if_changed()

    def _expire_loop(self):
        while not self._stop.wait(1.0):
            now = time.monotonic()
            with self._lock:
                stale = [pid for pid, p in self._peers.items()
                         if not p.get("manual") and
                         p["last_seen"] is not None and
                         now - p["last_seen"] > config.PEER_TIMEOUT]
                for pid in stale:
                    del self._peers[pid]
            if stale:
                self._notify_if_changed()

    def _notify_if_changed(self):
        with self._lock:
            current = self._public_list()
            changed = current != self._last_public
            if changed:
                self._last_public = current
        if changed and self.on_change:
            try:
                self.on_change(current)
            except Exception as e:
                print(f"[discovery] on_change error: {e}")