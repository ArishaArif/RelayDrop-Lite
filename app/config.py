"""Shared port configuration (see section 3.1 of the team brief)."""

DISCOVERY_PORT = 50000      # UDP broadcast, shared by every instance
CHAT_BASE_PORT = 50001      # TCP, + 10 x instance
DATA_BASE_PORT = 50002      # UDP file data, + 10 x instance
WEB_BASE_PORT = 5000        # HTTP + WebSocket, + instance
INSTANCE_STEP = 10          # port shift per instance for chat and data


def get_ports(instance=0):
    """Return all ports for a given instance number (0 = default)."""
    return {
        "discovery": DISCOVERY_PORT,
        "chat": CHAT_BASE_PORT + INSTANCE_STEP * instance,
        "data": DATA_BASE_PORT + INSTANCE_STEP * instance,
        "web": WEB_BASE_PORT + instance,
    }
