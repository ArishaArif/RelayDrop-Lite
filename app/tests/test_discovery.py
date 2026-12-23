import json
import pytest

from app.discovery import Discovery


def test_add_manual_peer_uses_contract_ports():
    discovery = Discovery("Laptop A", 50001, 50002)

    peer = discovery.add_peer("127.0.0.1", 1)

    assert peer["id"] == "manual-127.0.0.1-1"
    assert peer["name"] == "127.0.0.1#1"
    assert peer["chat_port"] == 50011
    assert peer["data_port"] == 50012
    assert discovery.get_peers() == [
        {"id": "manual-127.0.0.1-1", "name": "127.0.0.1#1", "ip": "127.0.0.1"}
    ]


@pytest.mark.parametrize(
    ("ip", "instance"),
    [
        ("not-an-ip", 0),
        ("::1", 1),
        ("127.0.0.1", -1),
        ("127.0.0.1", 100),
        ("127.0.0.1", True),
    ],
)
def test_add_manual_peer_rejects_invalid_values(ip, instance):
    discovery = Discovery("Laptop A", 50001, 50002)

    with pytest.raises(ValueError):
        discovery.add_peer(ip, instance)


def test_discovery_replaces_matching_manual_peer():
    discovery = Discovery("Laptop A", 50001, 50002)
    discovery.add_peer("127.0.0.1", 1)

    discovery._handle(
        json.dumps({
            "app": "RelayDrop Lite",
            "id": "peer-uuid",
            "name": "Laptop B",
            "chat_port": 50011,
            "data_port": 50012,
        }).encode("utf-8"),
        "127.0.0.1",
    )

    peers = discovery.get_peers()
    assert peers == [{"id": "peer-uuid", "name": "Laptop B", "ip": "127.0.0.1"}]
