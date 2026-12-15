
import random
import threading
import time


class FaultInjector:
    """Thread-safe network fault simulator for DATA and ACK packets."""

    def __init__(self, loss_percent=0.0, delay_ms=0):
        self._lock = threading.Lock()

        self._loss_percent = 0.0
        self._delay_ms = 0

        self.set_loss(loss_percent)
        self.set_delay(delay_ms)

    def set_loss(self, percent):
        """Set packet loss probability between 0 and 100 percent."""
        if (
            isinstance(percent, bool)
            or not isinstance(percent, (int, float))
            or not 0 <= percent <= 100
        ):
            raise ValueError("Loss percentage must be between 0 and 100.")

        with self._lock:
            self._loss_percent = float(percent)

    def set_delay(self, ms):
        """Set artificial packet delay in milliseconds."""
        if (
            isinstance(ms, bool)
            or not isinstance(ms, (int, float))
            or ms < 0
        ):
            raise ValueError("Delay must be a non-negative number.")

        with self._lock:
            self._delay_ms = float(ms)

    def apply(self, packet_kind):
        """
        Apply configured delay and loss to a packet.

        packet_kind must be 'data' or 'ack'.

        Returns True if the packet should be dropped.
        Returns False if the packet should continue.
        """
        if packet_kind not in ("data", "ack"):
            raise ValueError("Packet kind must be 'data' or 'ack'.")

        # Read settings safely. Sleep outside the lock so that
        # other threads can update fault settings during the delay.
        with self._lock:
            loss_percent = self._loss_percent
            delay_ms = self._delay_ms

        if delay_ms > 0:
            time.sleep(delay_ms / 1000)

        return random.random() * 100 < loss_percent
