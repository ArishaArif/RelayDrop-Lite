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

### Day 1 — Role A (Continued)
* **Model:** ChatGPT
* **Attachments:** `RelayDrop_Team_Brief.docx`, `Pasted text(5).txt`
* **Prompts:**
  > "I have taken on the role A Starting at Day1 (task by task so i understand what is happening) the contract shared here."
  >
  > "Help me Understand what is happening line by line of each file as we cover them."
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
