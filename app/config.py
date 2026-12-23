"""Shared port and timing configuration (contract sections 2 and 6)."""

DISCOVERY_PORT = 50000      # UDP broadcast, shared by every instance
CHAT_BASE_PORT = 50001      # TCP, + 10 x instance
DATA_BASE_PORT = 50002      # UDP file data, + 10 x instance
WEB_BASE_PORT = 8000        # contract says 8000, brief says 5000: change only this number
INSTANCE_STEP = 10          # port shift per instance for chat and data

BROADCAST_ADDR = "255.255.255.255"
ANNOUNCE_INTERVAL = 2.0     # seconds between announcements
PEER_TIMEOUT = 6.0          # remove a peer silent for more than this


def get_ports(instance=0):
    """Return all ports for a given instance number (0 = default)."""
    return {
        "discovery": DISCOVERY_PORT,
        "chat": CHAT_BASE_PORT + INSTANCE_STEP * instance,
        "data": DATA_BASE_PORT + INSTANCE_STEP * instance,
        "web": WEB_BASE_PORT + instance,
    }