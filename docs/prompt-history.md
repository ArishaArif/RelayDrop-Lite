# AI Prompt History

This section records prompts used with AI for project ideation, design, development, coding, debugging, testing, and documentation. Categories are limited to idea generation, design, coding, debugging, testing, and documentation. Entries are numbered continuously and ordered by role: Role A, Role B, then Role C; entries within each role follow project-day chronology. Project setup prompts whose user is not recorded appear separately at the end. Prompt text is preserved as recorded. Fields marked “(to verify)” require confirmation.

The Role A entries below were recovered from earlier revisions of this file in the documentation history. The latest revision had retained only two of those entries. No Role B prompt log or prompt entries were found; Role B's prompts must be supplied by that role.

## Role A

### 1. Role A Day 1: learning the role
- **Date:** (to verify)
- **Project day:** 1
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Request a step-by-step introduction to Role A's work and the shared contract. (to verify)
- **Prompt:**
  ```text
  "I have taken on the role A Starting at Day1 (task by task so i understand what is happening) the contract shared here."
  ```

### 2. Role A Day 1: understanding files
- **Date:** (to verify)
- **Project day:** 1
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Request a line-by-line explanation of project files. (to verify)
- **Prompt:**
  ```text
  "Help me Understand what is happening line by line of each file as we cover them."
  ```

### 3. Role A Day 1: UDP sockets and packet structure
- **Date:** (to verify)
- **Project day:** 1
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Learn UDP sockets and implement a basic reliable-transfer packet structure. (to verify)
- **Prompt:**
  ```text
  "Explain how UDP sockets work in Python and guide me through implementing the basic packet structure for our reliable file transfer system."
  ```

### 4. Role A Day 1: CRC32 checksums
- **Date:** (to verify)
- **Project day:** 1
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Implement CRC32 validation and understand its sender and receiver use. (to verify)
- **Prompt:**
  ```text
  "Help me implement CRC32 checksum validation and explain how the sender and receiver will use it to detect corrupted packets."
  ```

### 5. Role A Day 2: Selective Repeat upgrade
- **Date:** (to verify)
- **Project day:** 2
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Plan a stepwise upgrade from Stop-and-Wait to Selective Repeat ARQ. (to verify)
- **Prompt:**
  ```text
  "I need to upgrade my Stop-and-Wait implementation to Selective Repeat ARQ. Explain the changes required step by step without giving me the entire implementation at once."
  ```

### 6. Role A Day 2: sliding window and acknowledgements
- **Date:** (to verify)
- **Project day:** 2
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Understand sliding windows and per-packet acknowledgements. (to verify)
- **Prompt:**
  ```text
  "Help me understand how a sliding window works and how to implement individual acknowledgements for each packet."
  ```

### 7. Role A Day 2: receiver reorder buffer
- **Date:** (to verify)
- **Project day:** 2
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Determine how to handle out-of-order and duplicate packets. (to verify)
- **Prompt:**
  ```text
  "How should the receiver handle out-of-order and duplicate packets using a reorder buffer?"
  ```

### 8. Role A Day 2: Selective Repeat debugging
- **Date:** (to verify)
- **Project day:** 2
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** debugging (to verify)
- **Purpose:** Review the Selective Repeat implementation and diagnose unexpected behavior. (to verify)
- **Prompt:**
  ```text
  "Review my implementation and help me identify why the selective repeat transfer is not behaving as expected."
  ```

### 9. Role A Day 3: RTT and retransmission timeout
- **Date:** (to verify)
- **Project day:** 3
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Implement adaptive retransmission timeout calculation from the contract parameters. (to verify)
- **Prompt:**
  ```text
  "Explain RTT estimation and retransmission timeout calculation. Help me implement an adaptive RTO using the alpha and beta values specified in our contract."
  ```

### 10. Role A Day 3: Karn's algorithm
- **Date:** (to verify)
- **Project day:** 3
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Understand why retransmitted packets are excluded from RTT estimation. (to verify)
- **Prompt:**
  ```text
  "Explain Karn's algorithm and why acknowledgements for retransmitted packets should not be used for RTT estimation."
  ```

### 11. Role A Day 3: fault injection
- **Date:** (to verify)
- **Project day:** 3
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Simulate packet loss and delay without changing the approved contract. (to verify)
- **Prompt:**
  ```text
  "Help me implement packet loss and delay simulation through a fault injector without changing the approved protocol contract."
  ```

### 12. Role A Day 3: timeout and ACK debugging
- **Date:** (to verify)
- **Project day:** 3
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** debugging (to verify)
- **Purpose:** Debug retransmission timeout and acknowledgement processing. (to verify)
- **Prompt:**
  ```text
  "Review my retransmission logic and help me debug timeout handling and acknowledgement processing."
  ```

### 13. Role A Day 4: congestion-control concepts
- **Date:** (to verify)
- **Project day:** 4
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Understand slow start and congestion avoidance for the UDP transfer. (to verify)
- **Prompt:**
  ```text
  "Explain slow start and congestion avoidance in the context of our UDP reliable file transfer implementation."
  ```

### 14. Role A Day 4: congestion window implementation
- **Date:** (to verify)
- **Project day:** 4
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Implement cwnd and ssthresh according to the project contract. (to verify)
- **Prompt:**
  ```text
  "Help me implement congestion control using cwnd and ssthresh according to the project contract."
  ```

### 15. Role A Day 4: effective sending window
- **Date:** (to verify)
- **Project day:** 4
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Account for both congestion and receiver-advertised windows. (to verify)
- **Prompt:**
  ```text
  "How should the effective sending window account for both the congestion window and the receiver-advertised window?"
  ```

### 16. Role A Day 4: timeout reduction debugging
- **Date:** (to verify)
- **Project day:** 4
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** debugging (to verify)
- **Purpose:** Ensure congestion control is reduced only once during a loss episode. (to verify)
- **Prompt:**
  ```text
  "Review my timeout handling and explain how to ensure congestion control is reduced only once during a single loss episode."
  ```

### 17. Role A Day 4: consecutive timeout failure
- **Date:** (to verify)
- **Project day:** 4
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Implement and verify failure after eight consecutive timeouts. (to verify)
- **Prompt:**
  ```text
  "Help me implement the maximum consecutive timeout limit and verify that a transfer fails correctly after eight consecutive timeouts."
  ```

### 18. Role A Day 5: loss experiment design
- **Date:** (to verify)
- **Project day:** 5
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Design repeated 2 MB transfer experiments at specified packet-loss levels. (to verify)
- **Prompt:**
  ```text
  "Help me design experiments to evaluate our UDP transport implementation under 0%, 5%, 10%, and 20% simulated packet loss, using a 2 MB test file and three runs per loss level."
  ```

### 19. Role A Day 5: experiment-runner import error
- **Date:** (to verify)
- **Project day:** 5
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** debugging (to verify)
- **Purpose:** Debug a ModuleNotFoundError when running the experiment module. (to verify)
- **Prompt:**
  ```text
  "Help me debug the experiment runner when running the Python test module results in a ModuleNotFoundError."
  ```

### 20. Role A Day 5: interpreting experiment metrics
- **Date:** (to verify)
- **Project day:** 5
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Interpret transfer, retransmission, RTT, timing, and hash metrics. (to verify)
- **Prompt:**
  ```text
  "Explain the meaning of retransmissions, retransmission percentage, average RTT, transfer time, and SHA-256 verification in my experiment results."
  ```

### 21. Role A Day 5: TCP baseline
- **Date:** (to verify)
- **Project day:** 5
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** coding (to verify)
- **Purpose:** Implement a TCP baseline experiment and record timing and throughput. (to verify)
- **Prompt:**
  ```text
  "Help me implement a TCP baseline experiment so we can record its transfer time and throughput."
  ```

### 22. Role A Day 5: Wireshark inspection
- **Date:** (to verify)
- **Project day:** 5
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Inspect UDP traffic and verify the packet structure and payload in Wireshark. (to verify)
- **Prompt:**
  ```text
  "Explain how to use Wireshark to inspect UDP packets and verify that our application is transmitting the expected packet structure and payload."
  ```

### 23. Role A Day 6: transport edge cases
- **Date:** (to verify)
- **Project day:** 6
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Identify important transport edge cases missing from existing tests. (to verify)
- **Prompt:**
  ```text
  "Help me identify important edge cases for our reliable UDP file transfer implementation that are not covered by the existing tests."
  ```

### 24. Role A Day 6: edge-case tests
- **Date:** (to verify)
- **Project day:** 6
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Write tests for empty, partial-chunk, and large file transfers. (to verify)
- **Prompt:**
  ```text
  "Help me write tests for empty files, files whose sizes are not multiples of the maximum payload size, and large file transfers."
  ```

### 25. Role A Day 6: no-response timeout test
- **Date:** (to verify)
- **Project day:** 6
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Test sender failure after eight timeouts when no receiver responds. (to verify)
- **Prompt:**
  ```text
  "How can I test whether the sender correctly fails after eight consecutive timeouts when the receiver does not respond?"
  ```

### 26. Role A Day 6: FIN acknowledgement loss
- **Date:** (to verify)
- **Project day:** 6
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Test FIN retransmission and successful completion after FIN ACK loss. (to verify)
- **Prompt:**
  ```text
  "Help me test FIN acknowledgement loss and verify that the sender can retransmit FIN and complete the transfer correctly."
  ```

### 27. Role A Day 6: transport test review
- **Date:** (to verify)
- **Project day:** 6
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** testing (to verify)
- **Purpose:** Review and interpret the transport test suite before integration. (to verify)
- **Prompt:**
  ```text
  "Review the complete transport test suite and help me interpret the test results before final integration."
  ```

### 28. Role A Day 7: report organization
- **Date:** (to verify)
- **Project day:** 7
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Organize transport documentation into concepts, implementation, and results sections. (to verify)
- **Prompt:**
  ```text
  "Help me organize the Role A transport-layer documentation into separate sections covering networking concepts, implementation details, and testing results."
  ```

### 29. Role A Day 7: transport explanation
- **Date:** (to verify)
- **Project day:** 7
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Explain the implemented packet, ARQ, RTT, retransmission, and congestion mechanisms. (to verify)
- **Prompt:**
  ```text
  "Prepare a technical explanation of our transport implementation, including packet structure, Selective Repeat ARQ, RTT estimation, retransmission, and congestion control."
  ```

### 30. Role A Day 7: accurate loss results
- **Date:** (to verify)
- **Project day:** 7
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Present loss experiment results including failed runs and reruns. (to verify)
- **Prompt:**
  ```text
  "Help me present the UDP loss experiment results accurately, including failed runs and reruns, without hiding unsuccessful results."
  ```

### 31. Role A Day 7: networking concepts review
- **Date:** (to verify)
- **Project day:** 7
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Check networking concept explanations against implemented mechanisms. (to verify)
- **Prompt:**
  ```text
  "Review the networking concepts section and ensure the explanations are consistent with the mechanisms implemented in our project."
  ```

### 32. Role A Day 7: prompt history
- **Date:** (to verify)
- **Project day:** 7
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Prepare a record of AI assistance used during the project. (to verify)
- **Prompt:**
  ```text
  "Help me prepare an AI prompt history documenting the assistance used throughout the project."
  ```

### 33. Role A general assistance: explain before changing code
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Request conceptual explanations before code suggestions. (to verify)
- **Prompt:**
  ```text
  "Explain technical concepts before suggesting code changes so I can understand the implementation rather than blindly copying code."
  ```

### 34. Role A general assistance: stepwise debugging
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** debugging (to verify)
- **Purpose:** Request root-cause identification and a stepwise debugging approach. (to verify)
- **Prompt:**
  ```text
  "When debugging, identify the cause of the issue first and guide me through fixing it step by step."
  ```

### 35. Role A general assistance: contract and ownership
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role A — Arisha Arif (to verify)
- **Category:** design (to verify)
- **Purpose:** Keep proposed changes consistent with the contract and file ownership. (to verify)
- **Prompt:**
  ```text
  "Check proposed changes against the approved project contract and avoid modifying files owned by other team members."
  ```

## Role B

No Role B prompt entries were found in the prompt-log files or the documentation history reviewed. Role B should supply its original prompts, with dates/project days and outcomes where available.

## Role C

### 36. Role C archive review
- **Date:** 2026-12-10
- **Project day:** (to verify)
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** documentation
- **Purpose:** Review the supplied files and inspect the current project state.
- **Prompt:**
  ```text
  "[files.zip](file:///c%3A/Users/bakht/Downloads/files.zip) go through these files"
  ```
- **Outcome:** Reviewed `AGENTS.md` and `prompt-history.md`, confirmed their project guidance and template content, and identified that the guidance assigns Role C to the frontend in `web/` while excluding transport and server files.

### 37. Role C contract-gap report review
- **Date:** 2026-12-10
- **Project day:** (to verify)
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** documentation
- **Purpose:** Review the contract-gap report and summarize the proposed amendments for Roles A, B and C.
- **Prompt:**
  ```text
  "[RelayDrop_Contract_Gap_Report.docx](file:///c%3A/Users/bakht/Downloads/RelayDrop_Contract_Gap_Report.docx) go through this too"
  ```
- **Outcome:** Reviewed the attached DOCX and recorded 13 contract gaps, including six high-priority gaps affecting the end-to-end transfer, event counters, or congestion graph.

### 38. Role C Day 1: frontend layout
- **Date:** 2026-12-10
- **Project day:** 1
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding
- **Purpose:** Build the initial retro pixel-computer frontend structure for the Day 1 deliverable.
- **Prompt:**
  ```text
  "Let's build the Day 1 frontend from the team brief. Please create the static layout in `web/index.html` and `web/style.css` with the seven required areas: Peers, Chat, Transfer, Packet View, Congestion Graph, Controls, and Diagnosis. Include the file picker, progress bar, both canvases, and connection status.

  Give it the pastel pixel-computer style from the reference and make sure the page fits cleanly at 1280 × 720. Keep this pass to HTML and CSS; we'll add behavior and backend integration later."
  ```
- **Outcome:** Replaced the placeholder page with a static retro pixel-computer dashboard containing all seven required areas, both canvases, transfer controls, and a connection indicator; no JavaScript or backend integration was added.

### 39. Role C Day 1: mock event generator
- **Date:** 2026-12-10
- **Project day:** 1
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding
- **Purpose:** Create and load schema-valid mock transfer events for standalone frontend testing.
- **Prompt:**
  ```text
  "Could you add the Day 1 mock event generator in `web/js/mock_events.js`? It should produce a realistic transfer timeline using the agreed schema, including `type`, `t`, `transfer_id`, and the required fields for `sent`, `ack`, `drop`, `timeout`, `retransmit`, `cwnd`, and `transfer_done`.

  Load it once from the page so we can open the frontend without a backend and see the events in the browser console. Keep the events consistent with the contract, and leave the real Socket.IO connection and packet animation for later days."
  ```
- **Outcome:** Added a deterministic, schema-valid mock timeline, loaded it once from `index.html`, and confirmed its console output without starting a backend or real Socket.IO connection.

### 40. Role C Day 1: local Socket.IO client
- **Date:** 2026-12-10
- **Project day:** 1
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding
- **Purpose:** Store a compatible local Socket.IO browser client so the frontend can run without internet access.
- **Prompt:**
  ```text
  "Please add a compatible Socket.IO browser client to `web/vendor/`, using the backend requirements to choose the version. Keep the file local so the frontend doesn't need an internet connection to load it. For Day 1, just verify that the client is present and loads; don't connect the UI yet."
  ```
- **Outcome:** Added the Socket.IO 4.7.5 browser client as a local vendor file, compatible with Flask-SocketIO and the project's threading server setup.

### 41. Role C Day 1: frontend verification
- **Date:** 2026-12-10
- **Project day:** 1
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** testing
- **Purpose:** Check the Day 1 frontend against the brief's layout, mock-event, and local-client acceptance criteria.
- **Prompt:**
  ```text
  "Before we wrap up Day 1, please check the frontend against the brief: the seven areas should render at 1280×720, mock events should follow the schema and print in the console, and the local Socket.IO client should load from `web/vendor/`. Fix only issues in Role C's frontend scope and confirm there are no browser errors."
  ```
- **Outcome:** Verified the 1280×720 layout, seven sections, 72 schema-valid mock events, required event coverage, local Socket.IO bundle, script loading, and absence of browser console errors; no implementation changes or out-of-role modifications were needed.

### 42. Role C Day 2: packet animation (reconstructed wording)
- **Date:** (to verify)
- **Project day:** 2
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Add the canvas-based packet animation and legend described in the Role C Day 2 plan.
- **Prompt status:** The source says this wording was reconstructed from the team brief; it is not verified as wording actually sent to AI.
- **Prompt:**
  ```text
  "The Day 1 layout and mock events are ready. Can we build the live Packet View animation for Day 2 in `web/js/viz.js`?

  Please draw a sender on the left and a receiver on the right. Show DATA moving left to right and smaller ACK packets returning right to left. Use the agreed colors: DATA blue, ACK green, dropped packets red that fade away, and retransmissions orange. Track packets by sequence number and add a visible legend.

  Use `requestAnimationFrame` and keep the animation speed adjustable. Please test the different mock event states and make sure a burst of 20 packets in flight still looks smooth. Keep this as frontend visualization work; don't add the real Socket.IO connection yet.

  When it is working, summarize what you verified and keep the change within Role C's files."
  ```
- **Outcome:** Implemented the sender/receiver canvas animation, packet state colors, sequence tracking, adjustable speed, and `requestAnimationFrame` rendering for the frontend event stream.

### 43. Role C Day 3: congestion graph and statistics (reconstructed wording)
- **Date:** (to verify)
- **Project day:** 3
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Add the rolling congestion graph and transfer statistics required for the Role C Day 3 deliverable.
- **Prompt status:** The source says this wording was reconstructed from the team brief; the original prompt was not recorded.
- **Prompt:**
  ```text
  "Let's complete the Day 3 graph and statistics work using the existing mock events. In `web/js/graph.js`, plot the congestion window over the latest 30 seconds, include `ssthresh` as a dashed line, and label the axes in packets and seconds.

  Add the statistics from the brief: sent and acknowledged packets, drops, retransmissions, retransmission rate over the last 50 transmissions, current RTT, current timeout, and progress. Please use unique acknowledged sequence numbers for progress and the agreed formulas for retransmission rate and baseline RTT.

  Check the graph with the mock timelines so it rises and falls as expected, and manually verify at least one displayed counter. Keep this in the frontend; don't change the transport or server implementation."
  ```
- **Outcome:** Added a rolling 30-second congestion graph and statistics based on the agreed event formulas, including unique ACK sequence tracking and a 50-transmission retransmission window.

### 44. Role C Day 4: integration request
- **Date:** 2026-12-15
- **Project day:** 4
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** testing
- **Purpose:** Complete the remaining Role C Day 4 frontend integration and validation work after Roles A and B finished their implementations.
- **Prompt:**
  ```text
  "do everything still left on role c side"
  ```
- **Outcome:** Corrected upload-versus-transfer progress handling and verified live chat, file transfers, transport events, fault controls, receiver notifications, manual peers, mock visualizations, and empty-file completion. Documented remaining Role B integration issues and recorded Bakhtawar Fatima's approval of draft v1.2 as Role C.

### 45. Role C Day 4: integration request expansion (reconstruction)
- **Date:** 2026-12-15
- **Project day:** 4
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** testing (to verify)
- **Purpose:** Expand the short Day 4 request into a plan-aligned description of the integration work.
- **Prompt status:** The source labels this as a plan-aligned prompt expanded from the original request; it is not verified as wording actually sent to AI.
- **Prompt:**
  ```text
  "Let's finish the Role C Day 4 integration now that the backend pieces are ready. Please read the shared contract and inspect the existing frontend before changing anything.

  Connect the browser to the local Socket.IO server in `web/js/socket.js`, while keeping the mock mode available with `?mock=1`. Populate the peer list from peer events, wire chat messages and sending to the agreed events, upload a chosen file to `/upload` for the selected peer, and send loss and delay changes with a 200 ms pause after the slider stops moving.

  Feed the real events into the existing packet animation, graph, statistics, and diagnosis views without changing their design. Keep the work in Role C's frontend files; don't edit the transport or server code.

  Verify the end-to-end flow with two instances: peer discovery, chat in both directions, a file transfer, and visible packet/fault behavior. Report any issue that belongs to another role instead of changing their code."
  ```

### 46. Role C Day 5: diagnosis and threshold testing
- **Date:** 2026-12-27
- **Project day:** 5
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Complete Role C Day 5 diagnosis work, record five threshold scenarios, and improve transfer-failure diagnosis.
- **Prompt:**
  ```text
  "now complte day 5 work"
  ```
- **Outcome:** Added five named diagnosis timelines for 0% loss, 5% loss, 15% loss, 300 ms delay, and receiver unplugged behavior; captured browser screenshots; updated the threshold and scenario records; and retained the final measurement state for transfer failures.

### 47. Role C Day 5: diagnosis request expansion (reconstruction)
- **Date:** 2026-12-27
- **Project day:** 5
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Expand the short Day 5 request into a plan-aligned description of the diagnosis work.
- **Prompt status:** The source labels this as a plan-aligned prompt expanded from the original request; it is not verified as wording actually sent to AI.
- **Prompt:**
  ```text
  "Can we complete the Role C Day 5 diagnosis work from the team brief? Please implement the rule-based diagnosis in `web/js/diagnosis.js`, evaluating once per second and checking the rules in the specified priority order: persistent loss (`cwnd` stays at 1 for at least three Estimated RTTs), retransmission rate above 5%, then current RTT above twice the baseline. Show the measured value and its threshold in the diagnosis message.

  Add or update `docs/diagnosis-thresholds.md` to explain the initial thresholds and record the test results; don't present them as calibrated final values without Role A's measurements. Cover at least five scenarios: 0% loss, 5% loss, 15% loss, 300 ms delay, and a receiver unplugged. Capture a screenshot and record the message for each scenario.

  Keep the implementation and evidence within Role C's frontend and documentation responsibilities, and verify that every displayed diagnosis is supported by the event measurements."
  ```

### 48. Role C Day 6: polish and demo preparation
- **Date:** 2026-12-27
- **Project day:** 6
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Complete Role C Day 6 with visible connection states, responsive polish, and a repeatable demo script.
- **Prompt:**
  ```text
  "complte day 6"
  ```
- **Outcome:** Added explicit browser-disconnection and peer-disconnection diagnosis states, reduced-motion styling, and a five-minute demo script covering discovery, chat, successful transfer, faulted transfer, diagnosis, and shutdown evidence.

### 49. Role C Day 6: polish request expansion (reconstruction)
- **Date:** 2026-12-27
- **Project day:** 6
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** coding (to verify)
- **Purpose:** Expand the short Day 6 request into a plan-aligned description of polish and demo work.
- **Prompt status:** The source labels this as a plan-aligned prompt expanded from the original request; it is not verified as wording actually sent to AI.
- **Prompt:**
  ```text
  "Let's do the Role C Day 6 polish without adding new features. Make sure the existing interface is clear at both 1280 × 720 and 1920 × 1080, and that disconnected, peer-left, and transfer-failed states are easy to understand. Keep the established colors and fonts consistent, and check that the packet and graph canvases still render at the right size.

  Please prepare `docs/demo-script.md` as a practical five-minute walkthrough: start the app, discover a peer, chat, send a file at 0% loss, repeat with 15% loss, then point out the graph and diagnosis. Ensure `docs/screenshots/` contains at least eight clearly named screenshots supporting the demo.

  Run through the demo twice if possible and note any issue that would surprise a presenter. Limit changes to Role C's frontend and demo evidence."
  ```

### 50. Role C Day 7: report and final documentation
- **Date:** 2026-12-27
- **Project day:** 7
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** documentation
- **Purpose:** Complete Role C Day 7 report deliverables and compile the prompt history.
- **Prompt:**
  ```text
  "complete day 7"
  ```
- **Outcome:** Added report drafts for Introduction and Problem Statement, Screenshots and Output, and Conclusion; linked the existing Day 4 and Day 6 evidence; and retained this prompt in the shared AI prompt history.

### 51. Role C Day 7: documentation request expansion (reconstruction)
- **Date:** 2026-12-27
- **Project day:** 7
- **Used by:** Role C — Bakhtawar Fatima
- **Category:** documentation
- **Purpose:** Expand the short Day 7 request into a plan-aligned description of the documentation work.
- **Prompt status:** The source labels this as a plan-aligned prompt expanded from the original request; it is not verified as wording actually sent to AI.
- **Prompt:**
  ```text
  "Let's wrap up the Role C Day 7 documentation. Please compile the team's AI prompts in chronological order, including idea generation, design, coding, debugging, testing, and documentation prompts. Give each entry a one-line purpose and identify who used it; keep original wording where it is available and label any reconstructed wording clearly.

  Draft the Role C report sections in `docs/report/`: Introduction and Problem Statement, Screenshots and Output, and Conclusion. Link only to screenshots that exist in `docs/screenshots/`, and check that every referenced image is present.

  This is a documentation day, so don't add features. Preserve the existing report and prompt-history material while making the final files consistent and ready to combine into the project report."
  ```

## Project setup prompts (role not recorded)

### 52. Project idea selection
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role (to verify) — name (to verify)
- **Category:** idea generation (to verify)
- **Purpose:** Select a project idea combining team proposals and meeting the course requirements. (to verify)
- **Prompt:**
  ```text
  "These are mine and my team mates' ideas we need to choose one idea which is a mix of atleast one idea from each person's proposed ideas. It must follow all the requirements of the ccn project details pdf i gave you . 1. Reliable FTP system using UDP , 2. LAN based chat Application"
  ```

### 53. Proposal generation
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role (to verify) — name (to verify)
- **Category:** documentation (to verify)
- **Purpose:** Generate a project proposal document with team, instructor, section, and course-guideline details. (to verify)
- **Prompt:**
  ```text
  "create a project proposal document docx create a portion for us to fill the information (names, roll no) of all three members teacher is faisal masud and section is F2. make it so its acc to the guidelines of ccn project pdf"
  ```

### 54. Role division and daily plan
- **Date:** (to verify)
- **Project day:** (to verify)
- **Used by:** Role (to verify) — name (to verify)
- **Category:** design (to verify)
- **Purpose:** Divide the project into three roles and plan daily deliverables for seven days. (to verify)
- **Prompt:**
  ```text
  "could you divide the project into 3 roles each, devise a day to day goal plan for each role so we may complete this project in 7 days. Mention the daily deliverables in depth for each role"
  ```
