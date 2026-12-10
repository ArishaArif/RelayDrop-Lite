import struct
import zlib

# Packet types
META = 0
DATA = 1
ACK = 2
FIN = 3

# Packet configuration
MAX_PAYLOAD = 1000
HEADER_SIZE = 13

# Header format
HEADER_FORMAT = "!BIII"

def pack_packet(packet_type, seq, window=0, payload=b""):

    if packet_type not in (META, DATA, ACK, FIN):
        raise ValueError("Invalid packet type")

    if not isinstance(payload, bytes):
        raise TypeError("Payload must be bytes")

    if len(payload) > MAX_PAYLOAD:
        raise ValueError("Payload exceeds maximum size")

    # Pack fields that are included in the checksum
    data = struct.pack("!BII", packet_type, seq, window) + payload

    # Calculate CRC32 checksum
    checksum = zlib.crc32(data) & 0xFFFFFFFF

    # Create the complete 13-byte header
    header = struct.pack(
        HEADER_FORMAT,
        packet_type,
        seq,
        window,
        checksum
    )

    return header + payload
def unpack_packet(packet):

    if len(packet) < HEADER_SIZE:
        raise ValueError("Packet is too short")

    # Extract header fields
    packet_type, seq, window, received_checksum = struct.unpack(
        HEADER_FORMAT,
        packet[:HEADER_SIZE]
    )

    # Extract payload
    payload = packet[HEADER_SIZE:]

    if packet_type not in (META, DATA, ACK, FIN):
        raise ValueError("Invalid packet type")

    if len(payload) > MAX_PAYLOAD:
        raise ValueError("Payload exceeds maximum size")

    # Recreate the data used for checksum calculation
    data = struct.pack("!BII", packet_type, seq, window) + payload

    # Calculate checksum again
    calculated_checksum = zlib.crc32(data) & 0xFFFFFFFF

    # Verify packet integrity
    if calculated_checksum != received_checksum:
        raise ValueError("Checksum mismatch: packet corrupted")

    return {
        "type": packet_type,
        "seq": seq,
        "window": window,
        "payload": payload
    }