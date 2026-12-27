(function () {
  "use strict";

  const params = new URLSearchParams(window.location.search);
  const mockMode = params.get("mock") === "1";
  if (mockMode) {
    const connection = document.querySelector(".connection");
    const connectionLabel = connection ? connection.querySelector("span:last-child") : null;
    if (connection) connection.className = "connection status-mock";
    if (connectionLabel) connectionLabel.textContent = "Mock mode";
    return;
  }

  const connection = document.querySelector(".connection");
  const connectionLabel = connection ? connection.querySelector("span:last-child") : null;
  const peerList = document.querySelector(".peer-list");
  const messages = document.querySelector(".messages");
  const chatForm = document.querySelector(".chat-form");
  const chatInput = document.getElementById("chat-message");
  const fileInput = document.getElementById("file-input");
  const filePickerLabel = document.querySelector(".file-picker");
  const progressName = document.querySelector(".progress-meta strong");
  const progressPercent = document.querySelector(".progress-meta span");
  const progressTrack = document.querySelector(".progress-track");
  const progressFill = document.querySelector(".progress-fill");
  const progressStats = document.querySelector(".progress-stats");
  const lossInput = document.getElementById("loss");
  const delayInput = document.getElementById("delay");
  const manualPeerForm = document.getElementById("manual-peer-form");
  const manualPeerIp = document.getElementById("manual-peer-ip");
  const manualPeerInstance = document.getElementById("manual-peer-instance");
  let selectedPeerId = null;
  let socket = null;
  let chatHasLiveMessages = false;
  let activeTransferId = null;
  let activeFileSize = null;
  let uploadInProgress = false;
  const completedTransferIds = new Set();
  let faultTimer = null;
  let peerCountBeforeUpdate = null;

  function setConnectionStatus(status, label) {
    if (!connection) return;
    connection.className = "connection " + status;
    if (connectionLabel) {
      connectionLabel.textContent = label;
    }
  }

  function dispatchProtocolEvent(event) {
    if (!event || typeof event !== "object" || typeof event.type !== "string" ||
        typeof event.transfer_id !== "string") {
      console.error("Invalid transport event received.", event);
      return;
    }

    if (event.type === "transfer_start") {
      if (activeTransferId !== event.transfer_id && !uploadInProgress) {
        return;
      }
      if (activeTransferId && activeTransferId !== event.transfer_id) {
        return;
      }
      activeTransferId = event.transfer_id;
      activeFileSize = Number.isFinite(event.file_size) ? event.file_size : null;
      setTransferProgress(
        event.file_name || "Transfer",
        0,
        Number.isFinite(event.file_size) ? event.file_size : null
      );
    } else if (activeTransferId !== event.transfer_id) {
      return;
    }

    window.dispatchEvent(new CustomEvent("relay-event", { detail: event }));
    window.dispatchEvent(new CustomEvent("mock-event", { detail: event }));

    if (event.type === "ack" && window.TransferStats) {
      const snapshot = window.TransferStats.getSnapshot();
      if (snapshot && snapshot.progressPercent !== null) {
        setTransferPercent(Math.min(snapshot.progressPercent, 99));
        if (progressStats && activeFileSize !== null) {
          progressStats.firstElementChild.textContent =
            formatBytes(activeFileSize * snapshot.progressPercent / 100) +
            " / " + formatBytes(activeFileSize);
          progressStats.lastElementChild.textContent = "Transferring";
        }
      }
    } else if (event.type === "transfer_done") {
      setTransferPercent(100);
      if (progressStats) {
        progressStats.firstElementChild.textContent = activeFileSize === 0
          ? "0 / 0 chunks"
          : formatBytes(activeFileSize) + " / " + formatBytes(activeFileSize);
        progressStats.lastElementChild.textContent = "Complete";
      }
      completedTransferIds.add(event.transfer_id);
      activeTransferId = null;
      activeFileSize = null;
      uploadInProgress = false;
    } else if (event.type === "transfer_failed") {
      setTransferError(event.reason || "Transfer failed");
      completedTransferIds.add(event.transfer_id);
      activeTransferId = null;
      activeFileSize = null;
      uploadInProgress = false;
    }
  }

  function renderPeers(peers) {
    if (!peerList || !Array.isArray(peers)) return;
    peerList.replaceChildren();

    if (peers.length === 0) {
      const empty = document.createElement("li");
      empty.className = "peer";
      empty.style.justifyContent = "center";
      empty.textContent = "No peers found";
      peerList.appendChild(empty);
      selectedPeerId = null;
      if (chatInput) chatInput.placeholder = "Select a peer...";
      if (peerCountBeforeUpdate !== null && peerCountBeforeUpdate > 0) {
        showApplicationError({
          code: "peer_disconnected",
          message: "Peer left the network. Select a peer again when one reconnects."
        });
      }
      peerCountBeforeUpdate = 0;
      return;
    }

    peerCountBeforeUpdate = peers.length;

    const selectedPeerStillPresent = peers.some(function (peer) {
      return peer && peer.id === selectedPeerId;
    });
    if (!selectedPeerStillPresent) {
      const firstPeer = peers.find(function (peer) {
        return peer && peer.id !== undefined && peer.id !== null;
      });
      selectedPeerId = firstPeer ? firstPeer.id : null;
    }
    if (chatInput) chatInput.placeholder = "Type a message...";

    peers.forEach(function (peer, index) {
      if (!peer || peer.id === undefined || peer.id === null) return;

      const item = document.createElement("li");
      item.className = "peer" + (peer.id === selectedPeerId ? " active" : "");
      item.dataset.peerId = peer.id;
      item.setAttribute("role", "button");
      item.tabIndex = 0;

      const avatar = document.createElement("span");
      avatar.className = "peer-avatar" + (index % 2 === 1 ? " pink" : index % 3 === 2 ? " mint" : "");
      avatar.setAttribute("aria-hidden", "true");
      const monitor = document.createElement("span");
      monitor.className = "peer-pc-monitor";
      const screen = document.createElement("span");
      screen.className = "peer-pc-screen";
      monitor.appendChild(screen);
      const stand = document.createElement("span");
      stand.className = "peer-pc-stand";
      const keyboard = document.createElement("span");
      keyboard.className = "peer-pc-keyboard";
      avatar.appendChild(monitor);
      avatar.appendChild(stand);
      avatar.appendChild(keyboard);

      const info = document.createElement("span");
      info.className = "peer-info";
      const name = document.createElement("strong");
      name.textContent = peer.name || peer.id || "Unknown peer";
      const ip = document.createElement("small");
      ip.textContent = peer.ip || "";
      info.appendChild(name);
      info.appendChild(ip);

      const state = document.createElement("span");
      state.className = "peer-state";
      state.textContent = "ON";

      item.appendChild(avatar);
      item.appendChild(info);
      item.appendChild(state);
      item.addEventListener("click", function () {
        selectedPeerId = peer.id;
        peerList.querySelectorAll(".peer").forEach(function (candidate) {
          candidate.classList.remove("active");
        });
        item.classList.add("active");
      });
      item.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          item.click();
        }
      });
      peerList.appendChild(item);
    });
  }

  function appendChatMessage(from, text, self) {
    if (!messages) return;
    if (typeof text !== "string" || text.trim() === "") return;
    if (!chatHasLiveMessages) {
      messages.replaceChildren();
      chatHasLiveMessages = true;
    }
    const message = document.createElement("div");
    message.className = "message " + (self ? "self" : "other");
    const sender = document.createElement("strong");
    sender.textContent = from || "Peer";
    const body = document.createElement("p");
    body.textContent = text || "";
    message.appendChild(sender);
    message.appendChild(body);
    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;
  }

  function showApplicationError(error) {
    const diagnosisText = document.querySelector(".diagnosis-body p");
    const diagnosisStatus = document.querySelector(".diagnosis-body strong");
    if (!diagnosisText) return;
    const code = error && error.code ? error.code + ": " : "";
    const message = error && error.message ? error.message : "Unknown application error";
    if (diagnosisStatus) {
      diagnosisStatus.textContent =
        error && error.code === "peer_disconnected" ? "Peer disconnected" :
        error && error.code === "transfer_failed" ? "Transfer failed" :
        error && error.code === "socket_disconnected" ? "Disconnected" :
        "Application notice";
    }
    diagnosisText.textContent = code + message;
  }

  function updateFaultControls(faults) {
    if (!faults || typeof faults !== "object") return;
    const loss = Number(faults.loss_percent);
    const delay = Number(faults.delay_ms);
    if (lossInput && Number.isFinite(loss)) {
      lossInput.value = String(Math.max(Number(lossInput.min), Math.min(Number(lossInput.max), loss)));
      const output = lossInput.closest(".control")?.querySelector("output");
      if (output) output.textContent = lossInput.value + "%";
    }
    if (delayInput && Number.isFinite(delay)) {
      delayInput.value = String(Math.max(Number(delayInput.min), Math.min(Number(delayInput.max), delay)));
      const output = delayInput.closest(".control")?.querySelector("output");
      if (output) output.textContent = delayInput.value + " ms";
    }
  }

  function handleInitialState(state) {
    if (!state || typeof state !== "object") {
      console.error("Invalid Socket.IO init state received.", state);
      return;
    }
    if (Array.isArray(state.peers)) {
      renderPeers(state.peers);
    }
    updateFaultControls(state.faults);
    if (messages && Array.isArray(state.chat_history)) {
      messages.replaceChildren();
      chatHasLiveMessages = true;
      state.chat_history.forEach(function (item) {
        if (!item || typeof item !== "object") return;
        appendChatMessage(item.from, item.text, item.direction === "out");
      });
    }
    window.dispatchEvent(new CustomEvent("relay-init", { detail: state }));
  }

  function setTransferPercent(percent) {
    const bounded = Math.max(0, Math.min(100, percent));
    const rounded = bounded === 100 ? "100" : bounded.toFixed(1);
    if (progressPercent) progressPercent.textContent = rounded + "%";
    if (progressTrack) progressTrack.setAttribute("aria-valuenow", String(Math.round(bounded)));
    if (progressFill) progressFill.style.width = rounded + "%";
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes < 0) return "--";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function setTransferProgress(name, percent, totalBytes) {
    if (progressName) progressName.textContent = name;
    setTransferPercent(percent);
    if (progressStats) {
      if (totalBytes === null) {
        progressStats.firstElementChild.textContent = "Waiting for transfer";
      } else {
        progressStats.firstElementChild.textContent =
          formatBytes(totalBytes * percent / 100) + " / " + formatBytes(totalBytes);
      }
      progressStats.lastElementChild.textContent = "Live";
    }
  }

  function setTransferError(message) {
    showApplicationError({ code: "transfer_failed", message: message });
    if (progressName) progressName.textContent = "Transfer failed";
    if (progressStats) {
      progressStats.firstElementChild.textContent = message;
      progressStats.lastElementChild.textContent = "Failed";
    }
  }

  function uploadSelectedFile(file) {
    if (!file) return;
    if (uploadInProgress || activeTransferId !== null) {
      showApplicationError({ code: "transfer_in_progress", message: "Wait for the current transfer to finish" });
      return;
    }
    if (!selectedPeerId) {
      showApplicationError({ code: "no_peer_selected", message: "Select a peer before choosing a file" });
      setTransferProgress("Choose destination peer", 0, null);
      return;
    }
    if (!socket || !socket.connected) {
      showApplicationError({ code: "not_connected", message: "Cannot upload while disconnected" });
      return;
    }

    const form = new FormData();
    form.append("file", file);
    form.append("peer_id", selectedPeerId);

    uploadInProgress = true;
    setTransferProgress(file.name, 0, file.size);
    if (progressStats) progressStats.lastElementChild.textContent = "Uploading";
    if (progressStats) progressStats.firstElementChild.textContent = "Uploading file to server";

    const request = new XMLHttpRequest();
    request.open("POST", "/upload", true);
    request.addEventListener("load", function () {
      let response;
      try {
        response = JSON.parse(request.responseText);
      } catch (error) {
        uploadInProgress = false;
        showApplicationError({ code: "upload_failed", message: "Server returned an invalid upload response" });
        setTransferError("Invalid server response");
        return;
      }

      if (request.status >= 200 && request.status < 300 && response.ok === true &&
          typeof response.transfer_id === "string") {
        uploadInProgress = false;
        if (!completedTransferIds.has(response.transfer_id)) {
          if (activeTransferId === null) {
            activeTransferId = response.transfer_id;
            activeFileSize = file.size;
            setTransferProgress(file.name, 0, file.size);
            if (progressStats) progressStats.lastElementChild.textContent = "Starting";
          } else if (activeTransferId !== response.transfer_id) {
            showApplicationError({
              code: "transfer_id_mismatch",
              message: "Upload response did not match the active transfer"
            });
          }
        }
      } else {
        uploadInProgress = false;
        const failure = response.error || { code: "upload_failed", message: "Upload failed" };
        showApplicationError(failure);
        setTransferError(failure.message || "Upload failed");
      }
    });
    request.addEventListener("error", function () {
      uploadInProgress = false;
      showApplicationError({ code: "upload_failed", message: "Could not reach the upload endpoint" });
      setTransferError("Could not reach the upload endpoint");
    });
    request.addEventListener("abort", function () {
      uploadInProgress = false;
      showApplicationError({ code: "upload_failed", message: "Upload was cancelled" });
      setTransferError("Upload cancelled");
    });
    request.send(form);
  }

  renderPeers([]);
  if (messages) messages.replaceChildren();
  setTransferPercent(0);
  if (progressName) progressName.textContent = "No active transfer";
  if (progressStats) {
    progressStats.firstElementChild.textContent = "Waiting for transfer";
    progressStats.lastElementChild.textContent = "--";
  }
  const diagnosisTitle = document.querySelector(".diagnosis-body strong");
  const diagnosisText = document.querySelector(".diagnosis-body p");
  if (diagnosisTitle) diagnosisTitle.textContent = "Waiting";
  if (diagnosisText) diagnosisText.textContent = "Waiting for live network data";

  if (typeof window.io !== "function") {
    setConnectionStatus("status-disconnected", "Client unavailable");
    console.error("Socket.IO client could not be loaded. Check web/vendor/socket.io.min.js.");
    showApplicationError({ code: "socket_io_unavailable", message: "Socket.IO client could not be loaded" });
    return;
  }

  setConnectionStatus("status-reconnecting", "Connecting...");
  socket = window.io({
    transports: ["websocket", "polling"],
    reconnection: true,
    reconnectionAttempts: Infinity,
    reconnectionDelay: 500,
    reconnectionDelayMax: 5000
  });

  socket.on("connect", function () {
    setConnectionStatus("status-connected", "Connected");
  });

  socket.on("disconnect", function (reason) {
    setConnectionStatus("status-disconnected", "Disconnected");
    showApplicationError({
      code: "socket_disconnected",
      message: "Browser disconnected from the RelayDrop server."
    });
    console.warn("Socket.IO disconnected:", reason);
  });

  socket.io.on("reconnect_attempt", function (attempt) {
    setConnectionStatus("status-reconnecting", "Reconnecting...");
    console.info("Socket.IO reconnect attempt:", attempt);
  });

  socket.io.on("reconnect", function () {
    setConnectionStatus("status-connected", "Connected");
  });

  socket.on("connect_error", function (error) {
    setConnectionStatus("status-reconnecting", "Reconnecting...");
    console.error("Socket.IO connection error:", error);
  });

  socket.on("init", handleInitialState);
  socket.on("peers", renderPeers);

  socket.on("chat_message", function (message) {
    if (!message || typeof message !== "object") return;
    if (typeof message.peer_id !== "string" ||
        typeof message.from !== "string" ||
        typeof message.text !== "string" ||
        typeof message.ts !== "string" ||
        message.text.trim() === "") return;
    appendChatMessage(message.from, message.text, false);
  });

  socket.on("event", dispatchProtocolEvent);

  socket.on("received_file", function (received) {
    if (!received) return;
    const from = received.from || "Peer";
    appendChatMessage("Transfer", "Received " + (received.file_name || "a file") + " from " + from, false);
  });

  socket.on("error", showApplicationError);

  if (chatForm) {
    chatForm.addEventListener("submit", function (event) {
      event.preventDefault();
      const text = chatInput ? chatInput.value.trim() : "";
      if (!text) {
        if (chatInput) chatInput.value = "";
        return;
      }
      if (!selectedPeerId) {
        showApplicationError({ code: "no_peer_selected", message: "Select a peer before sending a message" });
        return;
      }
      if (!socket || !socket.connected) {
        showApplicationError({ code: "not_connected", message: "Cannot send chat while disconnected" });
        return;
      }
      socket.emit("send_chat", { peer_id: selectedPeerId, text: text });
      appendChatMessage("You", text, true);
      chatInput.value = "";
    });
  }

  if (fileInput) {
    fileInput.addEventListener("change", function () {
      const file = fileInput.files && fileInput.files[0] ? fileInput.files[0] : null;
      if (!file) return;
      if (filePickerLabel) {
        const title = filePickerLabel.querySelector("strong");
        const detail = filePickerLabel.querySelector("small");
        if (title) title.textContent = file.name;
        if (detail) detail.textContent = formatBytes(file.size);
      }
      uploadSelectedFile(file);
    });
  }

  function emitFaultSettings() {
    if (!socket || !socket.connected) return;
    socket.emit("set_faults", {
      loss_percent: lossInput ? Number(lossInput.value) : 0,
      delay_ms: delayInput ? Number(delayInput.value) : 0
    });
  }

  function scheduleFaultUpdate(input) {
    if (input) {
      const output = input.closest(".control")?.querySelector("output");
      if (output) {
        output.textContent = input.id === "loss"
          ? input.value + "%"
          : input.value + " ms";
      }
    }
    if (faultTimer !== null) {
      window.clearTimeout(faultTimer);
    }
    faultTimer = window.setTimeout(function () {
      faultTimer = null;
      emitFaultSettings();
    }, 200);
  }

  if (lossInput) {
    lossInput.addEventListener("input", function () {
      scheduleFaultUpdate(lossInput);
    });
  }
  if (delayInput) {
    delayInput.addEventListener("input", function () {
      scheduleFaultUpdate(delayInput);
    });
  }

  if (manualPeerForm) {
    manualPeerForm.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!socket || !socket.connected) {
        showApplicationError({ code: "not_connected", message: "Cannot add a peer while disconnected" });
        return;
      }
      const ip = manualPeerIp ? manualPeerIp.value.trim() : "";
      const instance = manualPeerInstance ? Number(manualPeerInstance.value) : 0;
      if (!ip) return;
      socket.emit("add_peer", { ip: ip, instance: instance });
    });
  }

  window.RelaySocket = {
    getSocket: function () {
      return socket;
    },
    dispatchProtocolEvent: dispatchProtocolEvent,
    isMockMode: function () {
      return false;
    }
  };
}());
