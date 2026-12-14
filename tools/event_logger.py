"""Prints every Socket.IO message the server sends to the browser.

Usage (the server must be running):
    python tools/event_logger.py                 # instance 0
    python tools/event_logger.py --instance 1
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import socketio          # noqa: E402  (python-socketio client)

from app import config   # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance", type=int, default=0)
    args = parser.parse_args()
    url = f"http://localhost:{config.get_ports(args.instance)['web']}"

    sio = socketio.Client(reconnection=True)

    @sio.event
    def connect():
        print(f"connected to {url}")

    @sio.event
    def disconnect():
        print("disconnected")

    @sio.on("*")
    def catch_all(event, *data):
        payload = data[0] if len(data) == 1 else list(data)
        if event == "event" and isinstance(payload, dict):
            extra = {k: v for k, v in payload.items() if k not in ("type", "t", "transfer_id")}
            print(f"{(payload.get('t') or 0):8.3f}s  {str(payload.get('type')):<16} {json.dumps(extra)}")
        else:
            print(f"[{event}] {json.dumps(payload)}")

    try:
        sio.connect(url)
        sio.wait()
    except socketio.exceptions.ConnectionError:
        print(f"Could not connect to {url}. Is run.py running?")
    except KeyboardInterrupt:
        pass
    finally:
        if sio.connected:
            sio.disconnect()


if __name__ == "__main__":
    main()