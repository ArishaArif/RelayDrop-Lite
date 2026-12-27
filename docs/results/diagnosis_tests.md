# Diagnosis Scenario Test Record

**Recorded:** 2026-12-27
**Status:** Day 5 diagnosis logic and screenshots complete

## Test method

The five scenarios use named timelines in `web/js/mock_events.js` and run through
the real `stats.js`, `graph.js`, `viz.js`, and `diagnosis.js` browser modules.
Each URL uses `?mock=1&diagnosis=<scenario>`, so the backend is not involved.
These tests verify the frontend rule order and measured-value display. They are
not substitutes for real-link validation.

## Scenario results

| Scenario | Synthetic measured values | Threshold | Expected | Observed | Screenshot | Result |
|---|---|---|---|---|---|---|
| 0% loss | retransmission rate 0.0%; RTT 50/50 ms; cwnd 4 | >5%, >100 ms, 3 x RTT | Healthy | Healthy | `docs/screenshots/diagnosis-0-percent-loss.png` | PASS |
| 5% loss boundary | retransmission rate 5.0%; RTT 50/50 ms; cwnd 4 | strict >5% | Healthy | Healthy | `docs/screenshots/diagnosis-5-percent-loss.png` | PASS |
| 15% loss | retransmission rate 14.3%; 12 sent, 2 retransmitted | >5% | High packet loss | High packet loss | `docs/screenshots/diagnosis-15-percent-loss.png` | PASS |
| 300 ms delay | current RTT 101 ms; baseline 50 ms | >100 ms | Delay or congestion | Delay or congestion | `docs/screenshots/diagnosis-300-ms-delay.png` | PASS |
| Receiver unplugged | cwnd 1; Estimated RTT 50 ms | 150 ms | Persistent loss, link likely unusable | Persistent loss, link likely unusable | `docs/screenshots/diagnosis-receiver-unplugged.png` | PASS |

## Rule and boundary checks

- Persistent-loss priority was verified before packet-loss and RTT rules.
- A repeated `cwnd = 1` event does not restart the timer.
- A raised congestion window resets the timer.
- Exactly 5.0% retransmission rate remains Healthy because the rule is strict
  greater than 5%.
- Exactly 100 ms current RTT against a 50 ms baseline remains a Healthy RTT
  comparison because the rule is strict greater than 2 x baseline.
- A null RTT is ignored and is not treated as zero.
- Retransmission statistics use the latest 50 transmission events.
- The diagnosis evaluator runs once per second and reset state is associated
  with the current `transfer_id`.

## Validation

- 19 Python tests passed.
- All `web/js/*.js` files passed `node --check`.
- The five named mock timelines loaded successfully.
- No browser console errors were observed while capturing the screenshots.
- Re-verification after the terminal-progress fix: all 4 frontend tests passed;
  healthy mock timelines without `transfer_done` remained below 100%.
- A live 32 KiB transfer at 15% loss and 20 ms delay completed, but the
  uncalibrated 3 x Estimated RTT rule reported persistent loss during that
  successful transfer. See `day1-5-verification-report.md` for the observation.
