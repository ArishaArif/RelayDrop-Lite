# AI Prompt History

Log every AI prompt used, starting from Day 1.

---

## Project Setup & Planning

### 1. Project Idea Selection Prompt
* **Model:** Claude Sonnet 5.5 (Low)
* **Attachments:** `CCN ideas.docx`
* **Prompt:**
  > "These are mine and my team mates' ideas we need to choose one idea which is a mix of atleast one idea from each person's proposed ideas. It must follow all the requirements of the ccn project details pdf i gave you . 1. Reliable FTP system using UDP , 2. LAN based chat Application"

### 2. Proposal Generation Prompt
* **Model:** Claude Sonnet 5.5 (Low)
* **Prompt:**
  > "create a project proposal document docx create a portion for us to fill the information (names, roll no) of all three members teacher is faisal masud and section is F2. make it so its acc to the guidelines of ccn project pdf"

### 3. Project Team Brief & Role Division Doc Generation Prompt
* **Model:** Claude Sonnet 5.5 (Low)
* **Prompt:**
  > "could you divide the project into 3 roles each, devise a day to day goal plan for each role so we may complete this project in 7 days. Mention the daily deliverables in depth for each role"

---

## Development Logs

### Day 1 — Role A
* **Model:** ChatGPT
* **Attachments:** `RelayDrop_Team_Brief.docx`, `Pasted text(5).txt`
* **Prompts:**
  > "I have taken on the role A Starting at Day1 (task by task so i understand what is happening) the contract shared here."
  >
  > "Help me Understand what is happening line by line of each file as we cover them."

### Role C — Archive Review
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** documentation
* **Purpose:** Review the files supplied in `files.zip` and inspect the current project state.
* **Prompt:**
  > "[files.zip](file:///c%3A/Users/bakht/Downloads/files.zip) go through these files"
* **Outcome:** Reviewed `AGENTS.md` and `prompt-history.md`, confirmed their project guidance and template content, and identified that the guidance assigns Role C to the frontend in `web/` while excluding transport and server files.

### Role C — Contract Gap Report Review
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** documentation
* **Purpose:** Review the contract-gap report and summarize the proposed amendments for Roles A, B and C.
* **Prompt:**
  > "[RelayDrop_Contract_Gap_Report.docx](file:///c%3A/Users/bakht/Downloads/RelayDrop_Contract_Gap_Report.docx) go through this too"
* **Outcome:** Reviewed the attached DOCX and recorded 13 contract gaps, including six high-priority gaps affecting the end-to-end transfer, event counters, or congestion graph.

### Day 1 — Role C Initial Frontend Setup
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding
* **Purpose:** Build the initial retro pixel-computer frontend structure for the Day 1 deliverable.
* **Prompt:**
  > "Let's build the Day 1 frontend from the team brief. Please create the static layout in `web/index.html` and `web/style.css` with the seven required areas: Peers, Chat, Transfer, Packet View, Congestion Graph, Controls, and Diagnosis. Include the file picker, progress bar, both canvases, and connection status.
  >
  > Give it the pastel pixel-computer style from the reference and make sure the page fits cleanly at 1280 × 720. Keep this pass to HTML and CSS; we'll add behavior and backend integration later."
* **Outcome:** Replaced the placeholder page with a static retro pixel-computer dashboard containing all seven required areas, both canvases, transfer controls, and a connection indicator; no JavaScript or backend integration was added.

### Day 1 — Role C Mock Event Generator
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding
* **Purpose:** Create and load schema-valid mock transfer events for standalone frontend testing.
* **Prompt:**
  > "Could you add the Day 1 mock event generator in `web/js/mock_events.js`? It should produce a realistic transfer timeline using the agreed schema, including `type`, `t`, `transfer_id`, and the required fields for `sent`, `ack`, `drop`, `timeout`, `retransmit`, `cwnd`, and `transfer_done`.
  >
  > Load it once from the page so we can open the frontend without a backend and see the events in the browser console. Keep the events consistent with the contract, and leave the real Socket.IO connection and packet animation for later days."
* **Outcome:** Added a deterministic, schema-valid mock timeline, loaded it once from `index.html`, and confirmed its console output without starting a backend or real Socket.IO connection.

### Day 1 — Role C Local Socket.IO Client Setup
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding
* **Purpose:** Store a compatible local Socket.IO browser client so the frontend can run without internet access.
* **Prompt:**
  > "Please add a compatible Socket.IO browser client to `web/vendor/`, using the backend requirements to choose the version. Keep the file local so the frontend doesn't need an internet connection to load it. For Day 1, just verify that the client is present and loads; don't connect the UI yet."
* **Outcome:** Added the Socket.IO 4.7.5 browser client as a local vendor file, compatible with Flask-SocketIO and the project's threading server setup.

### Day 1 — Role C Frontend Review and Verification
* **Date:** 2026-12-10
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** testing
* **Purpose:** Check the Day 1 frontend against the brief's layout, mock-event, and local-client acceptance criteria.
* **Prompt:**
  > "Before we wrap up Day 1, please check the frontend against the brief: the seven areas should render at 1280 × 720, mock events should follow the schema and print in the console, and the local Socket.IO client should load from `web/vendor/`. Fix only issues in Role C's frontend scope and confirm there are no browser errors."
* **Outcome:** Verified the 1280×720 layout, seven sections, 72 schema-valid mock events, required event coverage, local Socket.IO bundle, script loading, and absence of browser console errors; no implementation changes or out-of-role modifications were needed.

### Day 2 — Role C Live Packet Animation
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding
* **Purpose:** Add the canvas-based packet animation and legend described in the Role C Day 2 plan.
* **Prompt origin:** Reconstructed from the Role C day-by-day plan in `RelayDrop_Team_Brief.docx`; the original prompt was not recorded.
* **Prompt:**
  > "The Day 1 layout and mock events are ready. Can we build the live Packet View animation for Day 2 in `web/js/viz.js`?
  >
  > Please draw a sender on the left and a receiver on the right. Show DATA moving left to right and smaller ACK packets returning right to left. Use the agreed colors: DATA blue, ACK green, dropped packets red that fade away, and retransmissions orange. Track packets by sequence number and add a visible legend.
  >
  > Use `requestAnimationFrame` and keep the animation speed adjustable. Please test the different mock event states and make sure a burst of 20 packets in flight still looks smooth. Keep this as frontend visualization work; don't add the real Socket.IO connection yet.
  >
  > When it is working, summarize what you verified and keep the change within Role C's files."
* **Outcome:** Implemented the sender/receiver canvas animation, packet state colors, sequence tracking, adjustable speed, and `requestAnimationFrame` rendering for the frontend event stream.

### Day 3 — Role C Congestion Graph and Statistics
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding and testing
* **Purpose:** Add the rolling congestion graph and transfer statistics required for the Role C Day 3 deliverable.
* **Prompt origin:** Reconstructed from the Role C day-by-day plan in `RelayDrop_Team_Brief.docx`; the original prompt was not recorded.
* **Prompt:**
  > "Let's complete the Day 3 graph and statistics work using the existing mock events. In `web/js/graph.js`, plot the congestion window over the latest 30 seconds, include `ssthresh` as a dashed line, and label the axes in packets and seconds.
  >
  > Add the statistics from the brief: sent and acknowledged packets, drops, retransmissions, retransmission rate over the last 50 transmissions, current RTT, current timeout, and progress. Please use unique acknowledged sequence numbers for progress and the agreed formulas for retransmission rate and baseline RTT.
  >
  > Check the graph with the mock timelines so it rises and falls as expected, and manually verify at least one displayed counter. Keep this in the frontend; don't change the transport or server implementation."
* **Outcome:** Added a rolling 30-second congestion graph and statistics based on the agreed event formulas, including unique ACK sequence tracking and a 50-transmission retransmission window.

### Day 4 — Role C End-to-End Integration Review and Completion
* **Date:** 2026-12-15
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** testing
* **Purpose:** Complete the remaining Role C Day 4 frontend integration and validation work after Roles A and B finished their implementations.
* **Original prompt:**
  > "do everything still left on role c side"
* **Plan-aligned prompt (expanded from the original request):**
  > "Let's finish the Role C Day 4 integration now that the backend pieces are ready. Please read the shared contract and inspect the existing frontend before changing anything.
  >
  > Connect the browser to the local Socket.IO server in `web/js/socket.js`, while keeping the mock mode available with `?mock=1`. Populate the peer list from peer events, wire chat messages and sending to the agreed events, upload a chosen file to `/upload` for the selected peer, and send loss and delay changes with a 200 ms pause after the slider stops moving.
  >
  > Feed the real events into the existing packet animation, graph, statistics, and diagnosis views without changing their design. Keep the work in Role C's frontend files; don't edit the transport or server code.
  >
  > Verify the end-to-end flow with two instances: peer discovery, chat in both directions, a file transfer, and visible packet/fault behavior. Report any issue that belongs to another role instead of changing their code."
* **Outcome:** Corrected upload-versus-transfer progress handling and verified live chat, file transfers, transport events, fault controls, receiver notifications, manual peers, mock visualizations, and empty-file completion. Documented remaining Role B integration issues and recorded Bakhtawar Fatima's approval of draft v1.2 as Role C.

### Day 5 — Role C Diagnosis and Threshold Testing
* **Date:** 2026-12-27
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding and testing
* **Purpose:** Complete Role C Day 5 by adding reproducible diagnosis mock scenarios, recording the five threshold scenarios, and improving the visible transfer-failure diagnosis state.
* **Original prompt:**
  > "now complte day 5 work"
* **Plan-aligned prompt (expanded from the original request):**
  > "Can we complete the Role C Day 5 diagnosis work from the team brief? Please implement the rule-based diagnosis in `web/js/diagnosis.js`, evaluating once per second and checking the rules in the specified priority order: persistent loss (`cwnd` stays at 1 for at least three Estimated RTTs), retransmission rate above 5%, then current RTT above twice the baseline. Show the measured value and its threshold in the diagnosis message.
  >
  > Add or update `docs/diagnosis-thresholds.md` to explain the initial thresholds and record the test results; don't present them as calibrated final values without Role A's measurements. Cover at least five scenarios: 0% loss, 5% loss, 15% loss, 300 ms delay, and a receiver unplugged. Capture a screenshot and record the message for each scenario.
  >
  > Keep the implementation and evidence within Role C's frontend and documentation responsibilities, and verify that every displayed diagnosis is supported by the event measurements."
* **Outcome:** Added five named diagnosis timelines for 0% loss, 5% loss, 15% loss, 300 ms delay, and receiver unplugged behavior; captured browser screenshots; updated the threshold and scenario records; and retained the final measurement state for transfer failures.

### Day 6 — Role C Polish and Demo Preparation
* **Date:** 2026-12-27
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** coding and documentation
* **Purpose:** Complete Role C Day 6 with visible disconnect and peer-left states, responsive presentation polish, and a repeatable five-minute demo script.
* **Original prompt:**
  > "complte day 6"
* **Plan-aligned prompt (expanded from the original request):**
  > "Let's do the Role C Day 6 polish without adding new features. Make sure the existing interface is clear at both 1280 × 720 and 1920 × 1080, and that disconnected, peer-left, and transfer-failed states are easy to understand. Keep the established colors and fonts consistent, and check that the packet and graph canvases still render at the right size.
  >
  > Please prepare `docs/demo-script.md` as a practical five-minute walkthrough: start the app, discover a peer, chat, send a file at 0% loss, repeat with 15% loss, then point out the graph and diagnosis. Ensure `docs/screenshots/` contains at least eight clearly named screenshots supporting the demo.
  >
  > Run through the demo twice if possible and note any issue that would surprise a presenter. Limit changes to Role C's frontend and demo evidence."
* **Outcome:** Added explicit browser-disconnection and peer-disconnection diagnosis states, reduced-motion styling, and a five-minute demo script covering discovery, chat, successful transfer, faulted transfer, diagnosis, and shutdown evidence.

### Day 7 — Role C Report and Final Documentation
* **Date:** 2026-12-27
* **Used by:** Role C
* **Agent used:** GitHub Copilot
* **Category:** documentation
* **Purpose:** Complete the Role C Day 7 report deliverables and compile the prompt history for the final project package.
* **Original prompt:**
  > "complete day 7"
* **Plan-aligned prompt (expanded from the original request):**
  > "Let's wrap up the Role C Day 7 documentation. Please compile the team's AI prompts in chronological order, including idea generation, design, coding, debugging, testing, and documentation prompts. Give each entry a one-line purpose and identify who used it; keep original wording where it is available and label any reconstructed wording clearly.
  >
  > Draft the Role C report sections in `docs/report/`: Introduction and Problem Statement, Screenshots and Output, and Conclusion. Link only to screenshots that exist in `docs/screenshots/`, and check that every referenced image is present.
  >
  > This is a documentation day, so don't add features. Preserve the existing report and prompt-history material while making the final files consistent and ready to combine into the project report."
* **Outcome:** Added report drafts for Introduction and Problem Statement, Screenshots and Output, and Conclusion; linked the existing Day 4 and Day 6 evidence; and retained this prompt in the shared AI prompt history.
  > "Explain how UDP sockets work in Python and guide me through implementing the basic packet structure for our reliable file transfer system."
  >
  > "Help me implement CRC32 checksum validation and explain how the sender and receiver will use it to detect corrupted packets."

### Day 2 — Role A: Selective Repeat ARQ
* **Model:** ChatGPT
* **Attachments:** Transport source files, project contract
* **Prompts:**
  > "I need to upgrade my Stop-and-Wait implementation to Selective Repeat ARQ. Explain the changes required step by step without giving me the entire implementation at once."
  >
  > "Help me understand how a sliding window works and how to implement individual acknowledgements for each packet."
  >
  > "How should the receiver handle out-of-order and duplicate packets using a reorder buffer?"
  >
  > "Review my implementation and help me identify why the selective repeat transfer is not behaving as expected."

### Day 3 — Role A: RTT, Retransmission and Fault Injection
* **Model:** ChatGPT
* **Attachments:** Updated transport source files, project contract
* **Prompts:**
  > "Explain RTT estimation and retransmission timeout calculation. Help me implement an adaptive RTO using the alpha and beta values specified in our contract."
  >
  > "Explain Karn's algorithm and why acknowledgements for retransmitted packets should not be used for RTT estimation."
  >
  > "Help me implement packet loss and delay simulation through a fault injector without changing the approved protocol contract."
  >
  > "Review my retransmission logic and help me debug timeout handling and acknowledgement processing."

### Day 4 — Role A: Congestion Control
* **Model:** ChatGPT
* **Attachments:** Congestion-control requirements, transport source files
* **Prompts:**
  > "Explain slow start and congestion avoidance in the context of our UDP reliable file transfer implementation."
  >
  > "Help me implement congestion control using cwnd and ssthresh according to the project contract."
  >
  > "How should the effective sending window account for both the congestion window and the receiver-advertised window?"
  >
  > "Review my timeout handling and explain how to ensure congestion control is reduced only once during a single loss episode."
  >
  > "Help me implement the maximum consecutive timeout limit and verify that a transfer fails correctly after eight consecutive timeouts."

### Day 5 — Role A: Experiments and Performance Evaluation
* **Model:** ChatGPT
* **Attachments:** Experiment scripts, transport source files, CSV results
* **Prompts:**
  > "Help me design experiments to evaluate our UDP transport implementation under 0%, 5%, 10%, and 20% simulated packet loss, using a 2 MB test file and three runs per loss level."
  >
  > "Help me debug the experiment runner when running the Python test module results in a ModuleNotFoundError."
  >
  > "Explain the meaning of retransmissions, retransmission percentage, average RTT, transfer time, and SHA-256 verification in my experiment results."
  >
  > "Help me implement a TCP baseline experiment so we can record its transfer time and throughput."
  >
  > "Explain how to use Wireshark to inspect UDP packets and verify that our application is transmitting the expected packet structure and payload."

### Day 6 — Role A: Edge Cases and Integration
* **Model:** ChatGPT
* **Attachments:** Transport source files, project contract, test files
* **Prompts:**
  > "Help me identify important edge cases for our reliable UDP file transfer implementation that are not covered by the existing tests."
  >
  > "Help me write tests for empty files, files whose sizes are not multiples of the maximum payload size, and large file transfers."
  >
  > "How can I test whether the sender correctly fails after eight consecutive timeouts when the receiver does not respond?"
  >
  > "Help me test FIN acknowledgement loss and verify that the sender can retransmit FIN and complete the transfer correctly."
  >
  > "Review the complete transport test suite and help me interpret the test results before final integration."

### Day 7 — Role A: Documentation and Submission
* **Model:** ChatGPT
* **Attachments:** Transport README, experiment CSV files, project contract, test results
* **Prompts:**
  > "Help me organize the Role A transport-layer documentation into separate sections covering networking concepts, implementation details, and testing results."
  >
  > "Prepare a technical explanation of our transport implementation, including packet structure, Selective Repeat ARQ, RTT estimation, retransmission, and congestion control."
  >
  > "Help me present the UDP loss experiment results accurately, including failed runs and reruns, without hiding unsuccessful results."
  >
  > "Review the networking concepts section and ensure the explanations are consistent with the mechanisms implemented in our project."
  >
  > "Help me prepare an AI prompt history documenting the assistance used throughout the project."

---

## General Development Assistance

* **Model:** ChatGPT
* **Prompts:**
  > "Explain technical concepts before suggesting code changes so I can understand the implementation rather than blindly copying code."
  >
  > "When debugging, identify the cause of the issue first and guide me through fixing it step by step."
  >
  > "Check proposed changes against the approved project contract and avoid modifying files owned by other team members."

### Role B — Day 1: Role Analysis, Repository Setup and Shared Contract
* **Model:** Claude Sonnet 5.5
* **Attachments:** Team brief (`RelayDrop_Team_Brief.docx`), contract review document from a teammate
* **Prompts (summarized):**
  * Asked for a breakdown of the Role B responsibilities and deliverables for Day 1 based on the team brief.
  * Requested the commands and file contents needed to create the repository structure, `.gitignore` and `requirements.txt` as the first step.
  * Asked what `config.py`, `run.py` and the server should contain on Day 1, before any application features exist.
  * Requested the same commands in a form that works in the VS Code terminal on Windows (PowerShell).
  * Shared a teammate's review of the contract and asked for the gaps to be assessed and a corrected `CONTRACT.md` to be produced.
* **Outcome:** Created the project skeleton, port configuration and a minimal Flask and Socket.IO server, and revised the shared contract to version 1.2 (initial browser state, manual peer ports, congestion reaction to concurrent timeouts, empty-file handling).

### Role B — Days 2 and 3: Peer Discovery and TCP Chat
* **Model:** Claude Sonnet 5.5
* **Prompts (summarized):**
  * Requested an implementation of UDP broadcast peer discovery: announcements, peer table with expiry, change notifications to the browser, and an instance option for running several copies on one laptop.
  * Asked for an explanation of the Day 2 design and the networking concepts behind it, to prepare for questions from the instructor.
  * Requested an implementation of TCP chat between peers, including message history, Socket.IO events, a command-line test client and clear error handling for peers that have left.
  * Asked for a review of the frontend code to check that it was compatible with the server's events.
  * Requested short summary documents for each day's work, and wording for messages to teammates about a layout problem in the dashboard.
* **Outcome:** Delivered `app/discovery.py`, `app/chat.py`, `tools/chat_cli.py` and the matching server events. Fixed a compatibility issue so that incoming messages always carry a valid sender identifier.

### Role B — Day 4: File Transfer Integration and Merge Preparation
* **Model:** Claude Sonnet 5.5
* **Attachments:** Contract, teammates' transport and frontend code (read from the repository)
* **Prompts (summarized):**
  * Requested the integration layer between the browser and the transport code: upload endpoint, background sending, forwarding of transport events, fault settings, receiver, and an event logger tool.
  * Asked how to handle a transport API that did not yet match the contract, so that work could continue before the final functions were available.
  * Requested a checklist and an exact step-by-step procedure for testing the system end to end and merging the three branches into `main`.
  * Asked for an explanation of the Git branch structure and the commands used by the team, and for help with push, merge and lock-file errors.
* **Outcome:** Delivered `app/transfer.py`, `POST /upload`, event forwarding, `set_faults` handling and `tools/event_logger.py`. Merged the Day 4 work into `main` after the transport branch was merged.

### Role B — Testing Review
* **Model:** Claude Sonnet 5.5
* **Attachments:** UI and lifecycle integration test report, integration testing summary
* **Prompts (summarized):**
  * Submitted test reports and asked for a review of what was wrong in the reports, which findings were already fixed, which belonged to other roles, and which fixes belonged to Role B.
* **Outcome:** Identified an outdated test commit, findings that were not defects against the brief, an unresolved loss-and-delay issue to hand to Role A, and a small server fix (favicon route).

### Role B — Day 5: Wi-Fi and Fault Testing
* **Model:** Claude Sonnet 5.5 (planning and review)
* **Prompts (summarized):**
  * Asked how to carry out the Day 5 tests when only one laptop was available, and for a plan that simulates the manual-peer fallback honestly.
  * Requested a task description for an AI coding agent that would add a discovery-off option, run the tests and write the results report.
  * Submitted the agent's report for review, then asked for the cause and fix of a failure it found, and for a re-test plan.
* **Outcome:** Added the `--no-discovery` option, reviewed `docs/results/wifi_test.md`, and identified that the receiver wrapper restarted too early when the final acknowledgement was lost.

### Role B — Day 5: Automated Testing with a Coding Agent (OpenCode)
* **Model:** DeepSeek V4.1 Flash, run through OpenCode (task descriptions were drafted with Claude's help)
* **Prompts (summarized):**
  * Add a `--no-discovery` option, then run discovery, chat, three-instance, manual-peer and stress tests on one machine, and write a results report with real measurements, limitations and a firewall checklist. Constraints: no Git commands, edit only the named files, never invent results.
  * Re-run 15 transfers under 30% packet loss to check the receiver fix, and update the report with an honest interpretation.
  * Re-run 30 transfers under 15% packet loss and record every outcome.
* **Outcome:** All 30 transfers at 15% loss completed with matching file hashes and no final-acknowledgement failures.

### Role B — Days 6 and 7: Documentation, Error Handling and Release
* **Model:** Claude Sonnet 5.5
* **Prompts (summarized):**
  * Requested a complete README and the code changes for clear port-in-use messages, clean shutdown and failure handling when a peer disappears during a transfer, given as edits to apply by hand.
  * Requested the Role B report sections (objectives, system design and architecture with a diagram, technologies and tools, references) and a prompt-history entry.
  * Asked for the final procedure for merging all branches, verifying a fresh clone and tagging release `v1.0`.
* **Outcome:** Completed the README, error handling, report sections and release steps.