# Diagnosis scenario test record

**Recorded:** 2026-12-13
**Overall status:** Pending live transfer tests.

## Observed test environment

Two live frontend instances were open at `127.0.0.1:8000` and
`127.0.0.1:8001`. Both showed a Socket.IO connection, but both Peers panels
showed **No peers found**. Neither page had an active transfer. The statistics
showed 0 packets sent, 0 acknowledged, 0 retransmissions, a 0.0% displayed
retransmission rate, and unavailable current and baseline RTT values. The
Diagnosis panel showed **Waiting for live network data**.

Consequently, no transfer was started for any scenario below. The configured
packet-loss and delay values could not be applied as test conditions, and no
live `cwnd`, `est_rtt_ms`, `ack.rtt_ms`, or retransmission measurements were
available. The expected results below describe the rule behavior to check once
a transfer can run; they are not reported as observed outcomes.

## Diagnosis logic verification

These checks use controlled protocol events to test the frontend logic. They
are not substitutes for the five pending live-transfer scenarios and do not
validate Role A's transport behavior or the thresholds against a real link.

**Synthetic event harness:** 13 focused assertions passed against the existing
`stats.js` and `diagnosis.js` modules:

- The persistent-loss rule won when persistent loss, retransmission rate above
  5%, and RTT above twice baseline were all present.
- With EstimatedRTT 50 ms, a repeated `cwnd = 1` event did not restart the
  timer; the rule remained false at 149 ms and triggered at 150 ms.
- Raising `cwnd` above 1 reset the timer; entering 1 again started a new
  interval that triggered only after its own 150 ms threshold.
- A 6.25% sampled retransmission rate triggered “High packet loss.”
- Current RTT 101 ms against the lowest observed EstimatedRTT of 50 ms
  triggered “Delay or congestion” at the 100 ms threshold.
- At exactly 5% retransmission rate and exactly 100 ms RTT against a 50 ms
  baseline, the result was Healthy; the comparisons are strict greater-than.
- A null RTT with no valid RTT sample resulted in “Waiting for measurements.”
- A new transfer reset diagnosis state.
- The retransmission rate used the rolling 50-event window: it changed from
  7.4% to 4.0% as older events left the window, then to 6.0% after a new
  retransmission.
- The harness found one 1000 ms diagnosis interval and one diagnosis event
  listener (in addition to the existing statistics listener).

**Mock-browser observation:** On `?mock=1`, the diagnosis displayed
“Persistent loss, link likely unusable” with a measured `cwnd = 1` duration of
454.8 ms and a threshold of 147 ms, using `est_rtt_ms` 49 ms from the mock
event. The same run showed 10 sent packets, 1 retransmission (9.1%), current
RTT 54 ms, and baseline RTT 48 ms. Rule 1 correctly took priority over the
retransmission rule. No browser console errors were observed. These values
came from the mock generator, not a live backend transfer; no screenshot was
captured for this logic check.

## Scenarios

### 1. 0% packet loss

- **Test conditions:** Intended sender loss setting: 0%. A transfer could not
  be launched because no peer was discovered.
- **Expected diagnosis:** Healthy only if the measured retransmission rate is
  at or below 5%, current RTT is at or below twice baseline RTT, and `cwnd`
  does not remain at 1 for at least 3 x EstimatedRTT. Higher-priority rules
  take precedence if their conditions occur.
- **Actual diagnosis:** Not evaluated during a transfer. The live page showed
  “Waiting for live network data.”
- **Measured values and thresholds:** No transfer measurements. Current RTT,
  baseline RTT, `cwnd`, and EstimatedRTT were unavailable; retransmission
  count was 0 before a transfer. Applicable thresholds are retransmission
  rate >5%, current RTT >2 x baseline RTT, and `cwnd = 1` for at least 3 x
  EstimatedRTT; no comparisons can be made without samples.
- **Screenshot:** Placeholder, not captured:
  `docs/screenshots/diagnosis-0-percent-loss.png`
- **Status:** **Pending** - no peer/transfer was available.

### 2. 5% packet loss

- **Test conditions:** Intended sender loss setting: 5%. A transfer could not
  be launched because no peer was discovered.
- **Expected diagnosis:** The slider setting is not the measured
  retransmission rate. “High packet loss” is expected only if the measured
  retransmission rate is greater than 5% and the persistent-loss rule does
  not take priority. Exactly 5% retransmission rate does not trigger that
  rule.
- **Actual diagnosis:** Not evaluated during a transfer. The live page showed
  “Waiting for live network data.”
- **Measured values and thresholds:** No transfer measurements or applied
  loss setting. Retransmission rate, current RTT, baseline RTT, `cwnd`, and
  EstimatedRTT are unavailable. The retransmission threshold is strictly
  greater than 5%; the other rules require their respective live samples.
- **Screenshot:** Placeholder, not captured:
  `docs/screenshots/diagnosis-5-percent-loss.png`
- **Status:** **Pending** - no peer/transfer was available.

### 3. 15% packet loss

- **Test conditions:** Intended sender loss setting: 15%. A transfer could not
  be launched because no peer was discovered.
- **Expected diagnosis:** “High packet loss” if the measured retransmission
  rate is greater than 5%, unless `cwnd = 1` has already lasted at least
  3 x EstimatedRTT, which has higher priority. The configured loss percentage
  alone does not establish the retransmission rate.
- **Actual diagnosis:** Not evaluated during a transfer. The live page showed
  “Waiting for live network data.”
- **Measured values and thresholds:** No transfer measurements or applied
  loss setting. Retransmission rate, current RTT, baseline RTT, `cwnd`, and
  EstimatedRTT are unavailable. The applicable thresholds are >5%
  retransmission rate and, at higher priority, `cwnd = 1` for at least
  3 x EstimatedRTT.
- **Screenshot:** Placeholder, not captured:
  `docs/screenshots/diagnosis-15-percent-loss.png`
- **Status:** **Pending** - no peer/transfer was available.

### 4. 300 ms delay

- **Test conditions:** Intended link-delay setting: 300 ms. A transfer could
  not be launched because no peer was discovered.
- **Expected diagnosis:** “Delay or congestion” if measured current RTT is
  greater than twice measured baseline RTT, unless either higher-priority
  diagnosis triggers first. A 300 ms configured delay is not itself an RTT
  measurement.
- **Actual diagnosis:** Not evaluated during a transfer. The live page showed
  “Waiting for live network data.”
- **Measured values and thresholds:** No transfer measurements or applied
  delay setting. Current RTT and baseline RTT are unavailable, so the
  `current RTT > 2 x baseline RTT` comparison cannot be made. Retransmission
  and congestion-window measurements are also unavailable.
- **Screenshot:** Placeholder, not captured:
  `docs/screenshots/diagnosis-300-ms-delay.png`
- **Status:** **Pending** - no peer/transfer was available.

### 5. Receiver unplugged

- **Test conditions:** Intended action: disconnect the receiver during a
  transfer. No receiver-to-sender transfer could be established because no
  peer was discovered; no receiver was unplugged for this run.
- **Expected diagnosis:** “Persistent loss, link likely unusable” if the
  sender reports `cwnd = 1` continuously for at least 3 x its latest
  EstimatedRTT. The diagnosis cannot be inferred from an unplugged receiver
  alone; the sender must provide the relevant events before the transfer
  terminates.
- **Actual diagnosis:** Not tested. The live page showed “Waiting for live
  network data”; there was no transfer to disconnect.
- **Measured values and thresholds:** No transfer measurements. `cwnd`,
  EstimatedRTT, current RTT, baseline RTT, and retransmission rate are
  unavailable. The persistent-loss threshold is a duration of at least
  3 x EstimatedRTT; other rules retain their stated priority and thresholds.
- **Screenshot:** Placeholder, not captured:
  `docs/screenshots/diagnosis-receiver-unplugged.png`
- **Status:** **Pending** - no receiver transfer was available.

## Blocker and next test

These are pending rather than failed because no transfer-level test was
possible. The live pages connected but discovered no peers and produced no
transport events. The earlier integration record also noted that
`POST /upload` returned HTTP 405 in the tested checkout; see
`docs/results/day4-integration-followup.md`. Re-run all five scenarios after
the discovery, upload, receiver, and transport-event paths are available.
Capture actual browser screenshots in `docs/screenshots/` during those runs,
then replace the placeholders and record measured values and pass/fail status.
