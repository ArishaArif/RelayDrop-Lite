
import socket
import json
import os
import math
import time

from transport.congestion import RttEstimator, CongestionController
from transport.protocol import (
    pack_packet,
    unpack_packet,
    META,
    DATA,
    ACK,
    FIN,
    HEADER_SIZE,
    MAX_PAYLOAD
)

META_SEQ = 0xFFFFFFFF

INITIAL_CWND = 1
INITIAL_SSTHRESH = 64
INITIAL_RWND = 32

PACKET_TIMEOUT = 1.0
MAX_CONSECUTIVE_TIMEOUTS = 8
SOCKET_POLL_INTERVAL = 0.05


def _emit_event(emit_callback, event_type, start_time, **fields):
    """Send an event through Role B's callback."""
    if emit_callback is None:
        return

    event = {
        "type": event_type,
        "t": time.monotonic() - start_time,
        **fields
    }

    emit_callback(event)


def emit_cwnd_event(
    callback,
    start_time,
    controller,
    rwnd,
    rtt_estimator
):
    """Emit the current congestion and RTT state."""
    _emit_event(
        callback,
        "cwnd",
        start_time,
        cwnd=controller.cwnd,
        ssthresh=controller.ssthresh,
        rwnd=rwnd,
        est_rtt_ms=(
            rtt_estimator.est_rtt * 1000
            if rtt_estimator.est_rtt is not None
            else None
        ),
        dev_rtt_ms=(
            rtt_estimator.dev_rtt * 1000
            if rtt_estimator.dev_rtt is not None
            else None
        ),
        timeout_ms=rtt_estimator.get_timeout() * 1000
    )


def send_and_wait_ack(
    sock,
    packet,
    peer_address,
    expected_seq,
    faults=None,
    callback=None,
    start_time=None,
    consecutive_timeouts=None,
    retransmission_stats=None
):
    """
    Send META or FIN and wait for its matching ACK.

    Incoming ACK faults are applied to control ACKs too.
    The eight-timeout failure rule is shared with DATA sending.
    """
    sock.settimeout(PACKET_TIMEOUT)

    while True:
        sock.sendto(packet, peer_address)

        try:
            while True:
                response, sender_address = sock.recvfrom(
                    HEADER_SIZE + MAX_PAYLOAD
                )

                if sender_address != peer_address:
                    continue

                try:
                    decoded = unpack_packet(response)
                except ValueError:
                    continue

                if decoded["type"] != ACK:
                    continue

                # Apply incoming ACK faults.
                dropped = (
                    faults.apply("ack")
                    if faults is not None
                    else False
                )

                if dropped:
                    _emit_event(
                        callback,
                        "drop",
                        start_time,
                        seq=decoded["seq"],
                        kind="ack"
                    )
                    continue

                if decoded["seq"] == expected_seq:
                    if consecutive_timeouts is not None:
                        consecutive_timeouts[0] = 0

                    return decoded

        except socket.timeout:
            if consecutive_timeouts is None:
                return None

            consecutive_timeouts[0] += 1

            timeout_ms = PACKET_TIMEOUT * 1000

            _emit_event(
                callback,
                "timeout",
                start_time,
                seq=expected_seq,
                timeout_ms=timeout_ms
            )

            if consecutive_timeouts[0] >= MAX_CONSECUTIVE_TIMEOUTS:
                return None

            if retransmission_stats is not None:
                retransmission_stats[0] += 1

            _emit_event(
                callback,
                "retransmit",
                start_time,
                seq=expected_seq,
                reason="timeout"
            )


def send_data_selective_repeat(
    sock,
    file_path,
    peer_address,
    total_chunks,
    faults=None,
    callback=None,
    start_time=None,
    rwnd=INITIAL_RWND,
    consecutive_timeouts=None,
    retransmission_stats=None
):
    """
    Send DATA using Selective Repeat with dynamic congestion control.

    Effective window = min(cwnd, rwnd).
    Each outstanding packet has its own retransmission timer.
    """
    base = 0
    next_seq = 0
    outstanding = {}

    rtt_estimator = RttEstimator(initial_timeout=PACKET_TIMEOUT)

    controller = CongestionController(
        cwnd=INITIAL_CWND,
        ssthresh=INITIAL_SSTHRESH
    )

    sock.settimeout(SOCKET_POLL_INTERVAL)

    def emit_current_window():
        emit_cwnd_event(
            callback,
            start_time,
            controller,
            rwnd,
            rtt_estimator
        )

    # Report initial congestion state.
    emit_current_window()

    with open(file_path, "rb") as file:
        chunks = [
            file.read(MAX_PAYLOAD)
            for _ in range(total_chunks)
        ]

        while base < total_chunks:

            # Calculate the current effective sending window.
            effective_window = controller.get_window(rwnd)

            # Fill available sending-window slots.
            while (
                next_seq < total_chunks
                and next_seq < base + effective_window
            ):
                packet = pack_packet(
                    DATA,
                    next_seq,
                    payload=chunks[next_seq]
                )

                dropped = (
                    faults.apply("data")
                    if faults is not None
                    else False
                )

                sent_time = time.monotonic()

                outstanding[next_seq] = {
                    "packet": packet,
                    "sent_at": sent_time,
                    "first_sent_at": sent_time,
                    "retransmitted": False
                }

                if dropped:
                    _emit_event(
                        callback,
                        "drop",
                        start_time,
                        seq=next_seq,
                        kind="data"
                    )
                else:
                    sock.sendto(packet, peer_address)

                    _emit_event(
                        callback,
                        "sent",
                        start_time,
                        seq=next_seq
                    )

                next_seq += 1

            # Check every individual packet timer.
            now = time.monotonic()

            for seq in list(outstanding):

                packet_info = outstanding[seq]

                if (
                    now - packet_info["sent_at"]
                    >= rtt_estimator.get_timeout()
                ):

                    # Every expired packet counts as an individual timeout.
                    consecutive_timeouts[0] += 1

                    _emit_event(
                        callback,
                        "timeout",
                        start_time,
                        seq=seq,
                        timeout_ms=rtt_estimator.get_timeout() * 1000
                    )

                    # Reduce congestion only once per loss episode.
                    congestion_changed = controller.on_timeout()

                    if congestion_changed:
                        emit_current_window()

                    if consecutive_timeouts[0] >= MAX_CONSECUTIVE_TIMEOUTS:
                        return False, rwnd

                    # Every expired packet gets retransmitted.
                    dropped = (
                        faults.apply("data")
                        if faults is not None
                        else False
                    )

                    packet_info["sent_at"] = time.monotonic()
                    packet_info["retransmitted"] = True

                    retransmission_stats[0] += 1

                    _emit_event(
                        callback,
                        "retransmit",
                        start_time,
                        seq=seq,
                        reason="timeout"
                    )

                    if dropped:
                        _emit_event(
                            callback,
                            "drop",
                            start_time,
                            seq=seq,
                            kind="data"
                        )
                    else:
                        sock.sendto(
                            packet_info["packet"],
                            peer_address
                        )

            # Receive and process ACKs.
            try:
                response, sender_address = sock.recvfrom(
                    HEADER_SIZE + MAX_PAYLOAD
                )

                if sender_address != peer_address:
                    continue

                try:
                    decoded = unpack_packet(response)
                except ValueError:
                    continue

                if decoded["type"] != ACK:
                    continue

                # Apply incoming ACK faults.
                dropped = (
                    faults.apply("ack")
                    if faults is not None
                    else False
                )

                if dropped:
                    _emit_event(
                        callback,
                        "drop",
                        start_time,
                        seq=decoded["seq"],
                        kind="ack"
                    )
                    continue

                ack_seq = decoded["seq"]

                # Update receiver-advertised window.
                new_rwnd = decoded["window"]

                if new_rwnd < 0:
                    continue

                rwnd_changed = new_rwnd != rwnd
                rwnd = new_rwnd

                # Only a new ACK for an outstanding packet
                # increases cwnd and advances the sender.
                if ack_seq in outstanding:

                    packet_info = outstanding[ack_seq]

                    rtt_ms = None

                    # Karn's algorithm: no RTT sample after retransmission.
                    if not packet_info["retransmitted"]:

                        sample_rtt = (
                            time.monotonic()
                            - packet_info["first_sent_at"]
                        )

                        rtt_estimator.update(sample_rtt)
                        rtt_ms = sample_rtt * 1000

                    # A valid new ACK ends the loss episode.
                    consecutive_timeouts[0] = 0

                    # Slow start or congestion avoidance.
                    controller.on_ack()

                    _emit_event(
                        callback,
                        "ack",
                        start_time,
                        seq=ack_seq,
                        rtt_ms=rtt_ms
                    )

                    del outstanding[ack_seq]

                    # Advance base over consecutively ACKed packets.
                    while (
                        base < next_seq
                        and base not in outstanding
                    ):
                        base += 1

                    # Emit the new congestion/RTT state.
                    emit_current_window()

                elif rwnd_changed:
                    # A changed receiver window is also a window change.
                    emit_current_window()

            except socket.timeout:
                # The next iteration checks individual timers.
                continue

    return True, rwnd


def send_file(
    file_path,
    peer_ip,
    peer_port,
    emit_event=None,
    faults=None
):
    """
    Public Role A API.

    send_file(path, peer_ip, peer_port, emit_event, faults) -> bool
    """
    start_time = time.monotonic()

    if not os.path.isfile(file_path):
        print("File does not exist.")

        _emit_event(
            emit_event,
            "transfer_failed",
            start_time,
            reason="File does not exist."
        )

        return False

    peer_address = (socket.gethostbyname(peer_ip), peer_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    consecutive_timeouts = [0]
    retransmission_stats = [0]

    try:
        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)

        total_chunks = math.ceil(filesize / MAX_PAYLOAD)

        metadata = {
            "file_name": filename,
            "file_size": filesize,
            "total_chunks": total_chunks
        }

        metadata_payload = json.dumps(metadata).encode("utf-8")

        meta_packet = pack_packet(
            META,
            META_SEQ,
            payload=metadata_payload
        )

        _emit_event(
            emit_event,
            "transfer_start",
            start_time,
            file_name=filename,
            file_size=filesize,
            total_chunks=total_chunks
        )

        print("Sending file information...")

        meta_ack = send_and_wait_ack(
            sock,
            meta_packet,
            peer_address,
            META_SEQ,
            faults=faults,
            callback=emit_event,
            start_time=start_time,
            consecutive_timeouts=consecutive_timeouts,
            retransmission_stats=retransmission_stats
        )

        if meta_ack is None:
            _emit_event(
                emit_event,
                "transfer_failed",
                start_time,
                reason="Eight consecutive timeouts while waiting for META ACK."
            )
            return False

        print("Metadata acknowledged.")

        # The receiver advertises its actual free buffer slots.
        rwnd = meta_ack["window"]

        # Empty files contain no DATA packets.
        if total_chunks > 0:

            success, rwnd = send_data_selective_repeat(
                sock,
                file_path,
                peer_address,
                total_chunks,
                faults=faults,
                callback=emit_event,
                start_time=start_time,
                rwnd=rwnd,
                consecutive_timeouts=consecutive_timeouts,
                retransmission_stats=retransmission_stats
            )

            if not success:
                _emit_event(
                    emit_event,
                    "transfer_failed",
                    start_time,
                    reason="Eight consecutive timeouts."
                )
                return False

        # FIN sequence is exactly total_chunks.
        fin_packet = pack_packet(FIN, total_chunks)

        print("Sending FIN...")

        fin_ack = send_and_wait_ack(
            sock,
            fin_packet,
            peer_address,
            total_chunks,
            faults=faults,
            callback=emit_event,
            start_time=start_time,
            consecutive_timeouts=consecutive_timeouts,
            retransmission_stats=retransmission_stats
        )

        if fin_ack is None:
            _emit_event(
                emit_event,
                "transfer_failed",
                start_time,
                reason="Eight consecutive timeouts while waiting for FIN ACK."
            )
            return False

        duration = time.monotonic() - start_time

        _emit_event(
            emit_event,
            "transfer_done",
            start_time,
            duration_s=duration,
            retransmissions=retransmission_stats[0]
        )

        print("File transferred successfully.")
        return True

    except OSError as error:
        _emit_event(
            emit_event,
            "transfer_failed",
            start_time,
            reason=str(error)
        )
        return False

    finally:
        sock.close()
