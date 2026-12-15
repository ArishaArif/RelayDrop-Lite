
class RttEstimator:
    """Calculate adaptive retransmission timeouts using RTT samples."""

    ALPHA = 0.125
    BETA = 0.25
    MIN_TIMEOUT = 0.2
    MAX_TIMEOUT = 3.0

    def __init__(self, initial_timeout=1.0):
        self.est_rtt = None
        self.dev_rtt = None
        self.timeout = initial_timeout

    def update(self, sample_rtt):
        """Update RTT estimates using a valid RTT sample in seconds."""
        if sample_rtt <= 0:
            return self.timeout

        if self.est_rtt is None:
            self.est_rtt = sample_rtt
            self.dev_rtt = sample_rtt / 2
        else:
            # Calculate deviation using the OLD EstimatedRTT.
            deviation = abs(self.est_rtt - sample_rtt)

            self.dev_rtt = (
                (1 - self.BETA) * self.dev_rtt
                + self.BETA * deviation
            )

            # Update EstimatedRTT after DevRTT.
            self.est_rtt = (
                (1 - self.ALPHA) * self.est_rtt
                + self.ALPHA * sample_rtt
            )

        calculated_timeout = self.est_rtt + 4 * self.dev_rtt

        self.timeout = max(
            self.MIN_TIMEOUT,
            min(calculated_timeout, self.MAX_TIMEOUT)
        )

        return self.timeout

    def get_timeout(self):
        return self.timeout


class CongestionController:
    """Implement slow start, congestion avoidance and Tahoe timeout reaction."""

    def __init__(self, cwnd=1, ssthresh=64):
        if cwnd <= 0 or ssthresh <= 0:
            raise ValueError("cwnd and ssthresh must be positive")

        self.cwnd = float(cwnd)
        self.ssthresh = float(ssthresh)
        self.loss_episode = False

    def on_ack(self):
        """
        Process one NEW valid DATA ACK.

        Slow start:
            cwnd += 1

        Congestion avoidance:
            cwnd += 1 / cwnd

        A valid ACK also ends the current loss episode.
        """
        self.loss_episode = False

        if self.cwnd < self.ssthresh:
            self.cwnd += 1
        else:
            self.cwnd += 1 / self.cwnd

        return self.cwnd

    def on_timeout(self):
        """
        Apply Tahoe congestion reduction once per loss episode.

        Returns True if congestion state was reduced.
        """
        if self.loss_episode:
            return False

        self.ssthresh = max(self.cwnd / 2, 2)
        self.cwnd = 1
        self.loss_episode = True

        return True

    def get_window(self, rwnd):
        """Return the effective sending window in whole packets."""
        if rwnd < 0:
            raise ValueError("rwnd cannot be negative")

        return int(min(self.cwnd, rwnd))
