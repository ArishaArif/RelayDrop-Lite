from transport.protocol import pack_packet, unpack_packet, DATA


def test_pack_unpack():
    payload = b"Hello RelayDrop!"

    packet = pack_packet(
        packet_type=DATA,
        seq=5,
        window=10,
        payload=payload
    )

    result = unpack_packet(packet)

    assert result["type"] == DATA
    assert result["seq"] == 5
    assert result["window"] == 10
    assert result["payload"] == payload

import pytest


def test_corrupted_packet():
    packet = pack_packet(
        packet_type=DATA,
        seq=5,
        window=10,
        payload=b"Hello RelayDrop!"
    )

    # Change one byte in the payload
    corrupted = bytearray(packet)
    corrupted[-1] ^= 1

    with pytest.raises(ValueError, match="Checksum mismatch"):
        unpack_packet(bytes(corrupted))