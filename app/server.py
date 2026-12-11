import os
import socket

from flask import Flask, send_from_directory
from flask_socketio import SocketIO, emit

from app import config
from app.discovery import Discovery

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, "web")

app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*")

state = {"discovery": None}


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


def get_peers():
    discovery = state["discovery"]
    return discovery.get_peers() if discovery else []


def emit_peers(peers):
    print("Peers:", [p["name"] for p in peers] or "none")
    socketio.emit("peers", peers)


def start_services(instance):
    ports = config.get_ports(instance)
    name = socket.gethostname()
    if instance:
        name = f"{name}#{instance}"
    discovery = Discovery(name, ports["chat"], ports["data"], on_change=emit_peers)
    discovery.start()
    state["discovery"] = discovery
    return discovery


def stop_services():
    if state["discovery"]:
        state["discovery"].stop()


@socketio.on("connect")
def on_connect():
    print("Browser connected")
    emit("peers", get_peers())      # a refreshed page gets the current list


@socketio.on("disconnect")
def on_disconnect():
    print("Browser disconnected")