# RelayDrop Lite — Day 1–5 Verification

**Recorded:** 2026-12-27
**Scope:** Python/backend and transport integration, frontend behavior, live transfers, and Day 5 diagnosis scenarios.

## Summary

- Python suite: **19 passed**.
- Frontend: all JavaScript files passed `node --check`; **4 Node tests passed**.
- All five named Day 5 mock diagnosis scenarios displayed their expected diagnoses.
- Live checks used instances on ports 8000 and 8001, with a third discovered peer.

## Verification results

| Area | Evidence | Result |
|---|---|---|
| Discovery and initial state | Multiple live peers appeared online after connecting/reloading the browser. | PASS |
| Bidirectional chat | Unique messages arrived in both directions and appeared in the receiver's chat history. | PASS |
| No-fault transfer | A 4,097-byte file completed with 5 packets acknowledged and no drops. Source and received SHA-256: `0ac18b4cbb6e4ab29b972b18e0588aef53d792d58e8ca9724423d72338828b78`. | PASS |
| Repeated receive | Repeated transfers with the same filename were saved with numbered suffixes. | PASS |
| Empty-file transfer | Completed at 100%; the transfer statistics showed `0 / 0 chunks`. | PASS |
| Loss and delay | A 32 KiB transfer with 15% configured loss and 20 ms delay completed. The UI recorded 17 drops, 17 retransmissions, and 33 acknowledged chunks. Source and received SHA-256 matched: `54d58563edc548caecdabdbeafe2943ce6a13edcffa656228568b157c9af72e9`. | PASS |
| Invalid manual peer | Invalid IPv4 input produced `invalid_peer`; the peer list did not change. | PASS |
| Upload validation | A request without a file or peer returned HTTP 400 and the expected `{ok:false,error:{code,message}}` JSON shape. | PASS |
| Day 5 diagnosis | Healthy (0% and 5%), high packet loss (15%), delay/congestion (300 ms), and persistent loss (receiver unplugged) all matched expected labels. | PASS |
| Terminal progress | Healthy mock timelines without `transfer_done` now remain at 99%; only `transfer_done` displays 100%. | PASS |

## Findings requiring other-role follow-up

### Role B — Receiver notice loses sender identity

The receiver completed live transfers and displayed notices, but with multiple
peers discovered the notice said **“from Unknown peer.”** The code only names a
sender when exactly one peer is present. Associate a received transfer with a
reliable sender identity so multi-peer sessions can show the correct peer.

Screenshot: [day5-receiver-unknown-peer.png](../screenshots/day5-receiver-unknown-peer.png).

### Role A — Receiver helper does not meet its event-aware integration contract

`transport/receiver.py:start_receiver` accepts `emit_event` but does not use it,
and its underlying receive loop stops accepting new metadata after one
completed file. The running application works around this with Role B's legacy
print wrapper, which restarts the receiver. Sequential, repeated-name, empty,
and faulted live transfers passed through that workaround, so this is a
cross-role API gap rather than a reproduced transfer failure.

## Frontend follow-up

The live 15%-loss/20-ms-delay transfer completed successfully, while diagnosis
reported **“Persistent loss, link likely unusable”** after the congestion
window remained at 1 for 276.4 ms (the configured threshold was 118.1 ms).
The current 3 × Estimated RTT threshold is documented as an initial, uncalibrated
heuristic. No threshold change was made because it would change the agreed
diagnosis rule; review and calibrate it against transport experiments.

The terminal-progress regression was fixed in `web/js/stats.js` and covered by
`web/tests/stats.test.js`, including fully acknowledged-but-nonterminal,
successful terminal, failed, and empty-file cases.
