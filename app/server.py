import os
import socket

from flask import Flask, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit

from app import config
from app.chat import Chat, ChatError
from app.discovery import Discovery
from app.transfer import TransferError, TransferManager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, "web")

app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*")

state = {"discovery": None, "chat": None, "transfer": None, "self": {},
         "faults": {"loss_percent": 0, "delay_ms": 0}}


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/favicon.ico")
def favicon():
    return "", 204


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    peer_id = request.form.get("peer_id", "")
    if file is None or not peer_id:
        return jsonify(ok=False, error={"code": "invalid_upload",
                                        "message": "Upload needs a file and a peer_id."}), 400
    try:
        transfer_id = state["transfer"].start_send(file, peer_id)
    except TransferError as e:
        return jsonify(ok=False, error={"code": e.code, "message": e.message}), e.status
    return jsonify(ok=True, transfer_id=transfer_id)


@app.errorhandler(413)
def too_large(_error):
    return jsonify(ok=False, error={"code": "file_too_large",
                                    "message": "The file is larger than 200 MB."}), 413


def get_peers():
    discovery = state["discovery"]
    return discovery.get_peers() if discovery else []


def emit_peers(peers):
    print("Peers:", [p["name"] for p in peers] or "none")
    socketio.emit("peers", peers)


def emit_chat_message(msg):
    print(f"[chat] {msg['from']}: {msg['text']}")
    socketio.emit("chat_message", msg)


def start_services(instance, discovery_enabled=True):
    ports = config.get_ports(instance)
    name = socket.gethostname()
    if instance:
        name = f"{name}#{instance}"
    discovery = Discovery(name, ports["chat"], ports["data"], on_change=emit_peers)
    chat = Chat(name, ports["chat"], discovery, on_message=emit_chat_message)
    chat.start()                    # first, so we never advertise a port we failed to bind
    if discovery_enabled:
        try:
            discovery.start()
        except RuntimeError:
            chat.stop()
            raise
    else:
        print("[discovery] disabled: add peers manually in the page")
    transfer = TransferManager(BASE_DIR, ports["data"], discovery, socketio.emit)
    try:
        transfer.start_receiver()
    except OSError as e:
        chat.stop()
        discovery.stop()
        raise RuntimeError(f"Cannot start the file receiver on UDP port {ports['data']}: {e}. "
                           "Is another copy using the same instance number?")
    state["discovery"] = discovery
    state["chat"] = chat
    state["transfer"] = transfer
    state["self"] = {"id": discovery.id, "name": name, "instance": instance,
                     "chat_port": ports["chat"], "data_port": ports["data"],
                     "web_port": ports["web"]}
    return discovery


def stop_services():
    for key in ("transfer", "chat", "discovery"):
        if state[key]:
            state[key].stop()


@socketio.on("connect")
def on_connect():
    print("Browser connected")
    chat = state["chat"]
    history = chat.get_history() if chat else []
    emit("init", {
        "self": state["self"],
        "peers": get_peers(),
        "faults": state["faults"],
        "chat_history": [
            {"peer_id": m["peer_id"], "direction": m["direction"], "from": m["from"],
             "text": m["text"], "ts": m["ts"]}
            for m in history
        ],
    })


@socketio.on("disconnect")
def on_disconnect():
    print("Browser disconnected")


@socketio.on("send_chat")
def on_send_chat(data):
    try:
        peer_id = data["peer_id"]
        text = str(data["text"]).strip()
    except (KeyError, TypeError):
        emit("error", {"code": "invalid_chat", "message": "send_chat needs peer_id and text."})
        return
    if not text:
        return
    try:
        state["chat"].send_chat(peer_id, text)
    except ChatError as e:
        emit("error", {"code": e.code, "message": e.message})


@socketio.on("set_faults")
def on_set_faults(data):
    try:
        loss = float(data["loss_percent"])
        delay = float(data["delay_ms"])
        if not (0 <= loss <= 100) or not (0 <= delay <= 10000):
            raise ValueError("out of range")
    except (KeyError, TypeError, ValueError):
        emit("error", {"code": "invalid_faults",
                       "message": "Loss must be 0-100 % and delay 0-10000 ms."})
        return
    state["faults"] = {"loss_percent": loss, "delay_ms": delay}
    state["transfer"].set_faults(loss, delay)
    print(f"[faults] loss={loss}% delay={delay}ms")


@socketio.on("add_peer")
def on_add_peer(data):
    if not isinstance(data, dict):
        emit("error", {"code": "invalid_peer",
                       "message": "add_peer needs ip and optional instance."})
        return
    try:
        ip = data["ip"]
        instance = data.get("instance", 0)
        state["discovery"].add_peer(ip, instance)
    except (KeyError, AttributeError, ValueError, TypeError):
        emit("error", {"code": "invalid_peer",
                       "message": "Peer IP must be valid IPv4 and instance must be 0-99."})