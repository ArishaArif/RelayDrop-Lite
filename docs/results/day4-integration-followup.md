# Day 4 Role C Integration and Validation

**Recorded:** 2026-12-15
**Status:** Role C frontend integration and validation complete. Bakhtawar Fatima approved draft v1.2 as Role C.

## Frontend change

- Transfer progress now represents transport progress: HTTP upload progress no longer advances the transfer bar. The UI shows “Uploading file to server” while the upload is in progress, ACK progress remains below 100%, and only `transfer_done` sets the bar to 100% and the status to “Complete.”
- Empty-file completion displays `0 / 0 chunks` and reaches 100% only after `transfer_done`.

## End-to-end validation

- **Live chat:** Sent messages in both directions between instances 4 and 5 and confirmed they remained in chat history after reload.
- **Successful transfer:** A 24 KB file completed with 24 packets sent and acknowledged and no drops. The uploaded and received file hashes matched.
- **Faulted transfer:** A 32 KB file completed with 15% configured loss and 20 ms delay; the UI showed drops and retransmissions, and the uploaded and received file hashes matched.
- **Socket.IO event path:** Captured 50 live events for one transfer ID, including `transfer_start`, `sent`, `ack`, `drop`, `timeout`, `retransmit`, `cwnd`, and `transfer_done`. The transfer completed with three drops and three retransmissions.
- **Receiver notification:** The receiving browser displayed `received_file` notices after both an 8.2 KB and a 12 KB transfer.
- **Peer handling:** Invalid manual peer input was rejected; `127.0.0.1#4` was accepted and appeared in the peer list.
- **Progress rules:** Verified that upload progress does not move the transfer bar, ACK progress does not reach 100%, and `transfer_done` completes the bar. Empty transfers remain at 0% until completion and show `0 / 0 chunks`.
- **Mock UI:** Verified the seven dashboard sections, mock statistics, graph and diagnosis updates, with no browser console errors.

## Follow-up outside Role C

- The receiver displayed the sender as “Unknown peer” because other peers were also discovered. In `app/transfer.py`, `_announce_received` identifies the sender only when exactly one peer is present. This is a Role B issue; it was not changed here.
- `app/transfer.py` still enables `USE_PRINT_WRAPPER`, using the legacy receiver wrapper instead of the available `start_receiver(..., emit_event)` callback API. This is also Role B integration debt.
- Bakhtawar Fatima approved draft v1.2 as Role C.

## Screenshots and checks

Screenshots are saved under `docs/screenshots/`: `day4-chat-ui.png`, `day4-empty-progress-ui.png`, `day4-fault-transfer-ui.png`, `day4-live-transfer-ui.png`, `day4-mock-ui.png`, `day4-progress-ui.png`, and `day4-received-file-ui.png`. The previous captures included large blank desktop margins, so they were cropped to the actual app viewport (680 × 383 px) to make the UI fill each image.

Validation completed with `node --check web/js/socket.js` and `python -m pytest -q` (**16 passed**).
