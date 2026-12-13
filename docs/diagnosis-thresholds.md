# Diagnosis thresholds

The browser evaluates the rules once per second and reports the first matching
rule in this order. The thresholds below are the initial values from the team
brief, not confirmed final values. No Role A experimental results or
recommendations were found in the repository when this document was updated.
No threshold has therefore been changed or claimed as experimentally validated.

## 1. Persistent loss: `cwnd = 1` for at least 3 x Estimated RTT

- **Detects:** A congestion window that remains at its minimum after a loss,
  suggesting the sender has not recovered over several RTTs.
- **Why this starting value:** The team brief specifies three Estimated RTTs.
  This makes the duration relative to the measured path rather than a fixed
  number of milliseconds. The intended heuristic is to distinguish a brief
  window reduction from prolonged failure to recover; the three-RTT value has
  not been calibrated against Role A experiment results.
- **Measurement:** On the first `cwnd` event with `cwnd` equal to 1, the browser
  records a monotonic start time. Repeated `cwnd = 1` events do not restart it;
  an event with `cwnd > 1` resets the running timer. Elapsed milliseconds are
  compared with three times the latest valid `cwnd.est_rtt_ms`, also in
  milliseconds. A duration that crossed the threshold before `cwnd` rose is
  retained until the next one-second evaluation.
- **Test evidence:** A synthetic event test used EstimatedRTT 50 ms and a
  160 ms window-at-one duration; the 150 ms threshold triggered the expected
  diagnosis. In the mock browser, the diagnosis displayed a 496.7 ms duration
  against a 147 ms threshold (EstimatedRTT 49 ms). These tests verify the
  calculation and display path only; they do not establish that three RTTs is
  the right operational threshold.
- **Decision status:** Initial value; pending review against Role A transport
  experiments.

## 2. High packet loss: retransmission rate above 5%

- **Detects:** A share of retransmissions large enough to indicate notable
  packet loss in the measured transmission sample.
- **Why this starting value:** The team brief gives 5% as a starting point. It
  is an initial warning cutoff, not a value derived from documented Role A
  measurements. The brief says it may be adjusted after results are available.
- **Measurement:** The existing statistics module calculates
  `retransmissions / (sent + retransmissions) * 100` over its rolling window of
  up to 50 transmission events. The rule is strict: exactly 5% does not
  trigger it; a rate greater than 5% does. No diagnosis is made from this rule
  before any transmission samples exist.
- **Test evidence:** A synthetic case with 15 first sends and 1 retransmission
  produced 6.25% and triggered “High packet loss.” A separate boundary case
  with 19 first sends and 1 retransmission produced exactly 5% and did not
  trigger this rule. These are logic checks, not real-link loss measurements.
- **Decision status:** Initial value; pending Role A experimental results and
  confirmation before any replacement value is adopted.

## 3. Delay or congestion: current RTT above 2 x baseline RTT

- **Detects:** A measured RTT that has grown to more than twice the transfer's
  baseline, which may indicate increased delay or congestion.
- **Why this starting value:** The team brief gives a 2-times ratio as a
  starting point. Comparing with a per-transfer baseline adapts the cutoff to
  the measured connection, but the ratio has not been calibrated against
  documented Role A experiments.
- **Measurement:** Current RTT is the most recent valid, non-null
  `ack.rtt_ms`; null RTT samples are ignored under Karn's rule. Baseline RTT is
  the lowest valid `cwnd.est_rtt_ms` observed for the transfer. The rule
  compares current RTT in milliseconds with twice that baseline. It is strict:
  a value exactly at twice baseline does not trigger it. If either measurement
  is unavailable, the frontend waits rather than substituting zero.
- **Test evidence:** A synthetic case with current RTT 101 ms and baseline
  50 ms exceeded the 100 ms cutoff and triggered “Delay or congestion.” A
  boundary case at exactly 100 ms did not trigger it. These cases verify
  comparison behavior only; they do not validate the ratio for real network
  conditions.
- **Decision status:** Initial value; pending Role A experimental results and
  confirmation before any replacement value is adopted.

## Final threshold decision

No final values have been confirmed. The 3 x EstimatedRTT, 5%, and 2 x baseline
RTT rules remain initial team-brief values. Review Role A's experimental
results and recommendations with Role A before changing any value, then record
the evidence and agreed final thresholds here.

The diagnosis checks rules in priority order and reports **Healthy** only when
the required measurements are available and none of the thresholds is
exceeded. It reports **Waiting for measurements** when required values are
missing. Diagnosis state resets on `transfer_start`; evaluation stops on
`transfer_done` or `transfer_failed`, retaining the last displayed result.
