import argparse

from app import config
from app.server import app, socketio


def main():
    parser = argparse.ArgumentParser(description="RelayDrop Lite")
    parser.add_argument("--instance", type=int, default=0,
                        help="instance number, shifts ports so two copies can run on one laptop")
    args = parser.parse_args()

    ports = config.get_ports(args.instance)
    print(f"RelayDrop Lite running at http://localhost:{ports['web']}")
    socketio.run(app, host="0.0.0.0", port=ports["web"], allow_unsafe_werkzeug=True)


if __name__ == "__main__":
    main()
