import os
import socket

from flask import Flask, send_from_directory
from flask_socketio import SocketIO, emit

from app import config
from app.chat import Chat, ChatError
from app.discovery import Discovery

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, "web")

app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*")

state = {"discovery": None, "chat": None, "self": {},
         "faults": {"loss_percent": 0, "delay_ms": 0}}


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


def get_peers():
    discovery = state["discovery"]
    return discovery.get_peers() if discovery else []


def emit_peers(peers):
    print("Peers:", [p["name"] for p in peers] or "none")
    socketio.emit("peers", peers)


def emit_chat_message(msg):
    print(f"[chat] {msg['from']}: {msg['text']}")
    socketio.emit("chat_message", msg)


def start_services(instance):
    ports = config.get_ports(instance)
    name = socket.gethostname()
    if instance:
        name = f"{name}#{instance}"
    discovery = Discovery(name, ports["chat"], ports["data"], on_change=emit_peers)
    chat = Chat(name, ports["chat"], discovery, on_message=emit_chat_message)
    chat.start()                    # first, so we never advertise a port we failed to bind
    try:
        discovery.start()
    except RuntimeError:
        chat.stop()
        raise
    state["discovery"] = discovery
    state["chat"] = chat
    state["self"] = {"id": discovery.id, "name": name, "instance": instance,
                     "chat_port": ports["chat"], "data_port": ports["data"],
                     "web_port": ports["web"]}
    return discovery


def stop_services():
    for key in ("chat", "discovery"):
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