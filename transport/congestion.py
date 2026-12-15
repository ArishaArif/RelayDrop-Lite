class RttEstimator:
    """Calculate adaptive retransmission timeouts using RTT samples."""

    ALPHA = 0.125
    BETA = 0.25

    def __init__(self, initial_timeout=0.5):
        self.est_rtt = None
        self.dev_rtt = None
        self.timeout = initial_timeout

    def update(self, sample_rtt):
        """
        Update RTT estimates using a valid RTT sample.

        sample_rtt is measured in seconds.
        """
        if sample_rtt <= 0:
            return self.timeout

        if self.est_rtt is None:
            # Initialize estimates using the first RTT sample.
            self.est_rtt = sample_rtt
            self.dev_rtt = sample_rtt / 2

        else:
            # Calculate deviation using the previous EstimatedRTT.
            deviation = abs(self.est_rtt - sample_rtt)

            self.dev_rtt = (
                (1 - self.BETA) * self.dev_rtt
                + self.BETA * deviation
            )

            self.est_rtt = (
                (1 - self.ALPHA) * self.est_rtt
                + self.ALPHA * sample_rtt
            )

        self.timeout = self.est_rtt + 4 * self.dev_rtt

        return self.timeout

    def get_timeout(self):
        """Return the current retransmission timeout in seconds."""
        return self.timeout