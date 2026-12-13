"""Tiny command-line chat client for testing before the frontend exists.

Usage (from the project root):
    python tools/chat_cli.py --instance 1
Commands: /peers   /to <number>   /quit   (anything else is sent to the selected peer)
"""
import argparse
import os
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config                      # noqa: E402
from app.chat import Chat, ChatError         # noqa: E402
from app.discovery import Discovery          # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance", type=int, default=1)
    args = parser.parse_args()

    ports = config.get_ports(args.instance)
    name = f"{socket.gethostname()}#{args.instance}" if args.instance else socket.gethostname()
    discovery = Discovery(name, ports["chat"], ports["data"])
    chat = Chat(name, ports["chat"], discovery,
                on_message=lambda m: print(f"\n[{m['from']}] {m['text']}\n> ", end="", flush=True))
    try:
        chat.start()
        discovery.start()
    except RuntimeError as e:
        print(f"Startup failed: {e}")
        sys.exit(1)

    print(f"{name} chatting on TCP port {ports['chat']}. Commands: /peers, /to <n>, /quit")
    selected = None
    try:
        while True:
            line = input("> ").strip()
            if not line:
                continue
            peers = discovery.get_peers()
            if line == "/quit":
                break
            if line == "/peers":
                for i, p in enumerate(peers, 1):
                    mark = "*" if p["id"] == selected else " "
                    print(f" {mark}{i}. {p['name']} ({p['ip']})")
                if not peers:
                    print(" no peers yet")
                continue
            if line.startswith("/to "):
                try:
                    selected = peers[int(line[4:]) - 1]["id"]
                    print("selected")
                except (ValueError, IndexError):
                    print("no such peer, use /peers")
                continue
            if selected is None and len(peers) == 1:
                selected = peers[0]["id"]
            if selected is None:
                print("no peer selected, use /peers then /to <n>")
                continue
            try:
                chat.send_chat(selected, line)
            except ChatError as e:
                print(f"ERROR [{e.code}] {e.message}")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        chat.stop()
        discovery.stop()


if __name__ == "__main__":
    main()