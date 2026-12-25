import argparse
import sys

from app import config
from app.server import app, socketio, start_services, stop_services


def main():
    parser = argparse.ArgumentParser(description="RelayDrop Lite")
    parser.add_argument("--instance", type=int, default=0,
                        help="instance number, shifts ports so two copies can run on one laptop")
    parser.add_argument("--no-discovery", action="store_true",
                        help="do not broadcast or listen; peers must be added manually (for testing add_peer)")
    args = parser.parse_args()

    ports = config.get_ports(args.instance)
    try:
        discovery = start_services(args.instance, discovery_enabled=not args.no_discovery)
    except RuntimeError as e:
        print(f"Startup failed: {e}")
        sys.exit(1)

    print(f"RelayDrop Lite running at http://localhost:{ports['web']}")
    print(f"Instance {args.instance}: {discovery.name}, chat port {ports['chat']}, data port {ports['data']}")
    try:
        socketio.run(app, host="0.0.0.0", port=ports["web"], allow_unsafe_werkzeug=True)
    finally:
        stop_services()


if __name__ == "__main__":
    main()