(function () {
  "use strict";

  const recentTransmissionsLimit = 50;
  const values = {
    sent: document.getElementById("stat-packets-sent"),
    acknowledged: document.getElementById("stat-packets-acknowledged"),
    drops: document.getElementById("stat-drops"),
    retransmissions: document.getElementById("stat-retransmissions"),
    retransmissionRate: document.getElementById("stat-retransmission-rate"),
    currentRtt: document.getElementById("stat-current-rtt"),
    baselineRtt: document.getElementById("stat-baseline-rtt"),
    currentTimeout: document.getElementById("stat-current-timeout"),
    progress: document.getElementById("stat-progress")
  };

  function createState(transferId, totalChunks) {
    return {
      transferId: transferId,
      totalChunks: totalChunks,
      packetsSent: 0,
      acknowledgedSequences: new Set(),
      drops: 0,
      retransmissions: 0,
      recentTransmissions: [],
      currentRttMs: null,
      baselineRttMs: null,
      currentTimeoutMs: null,
      completed: false
    };
  }

  let state = createState(null, null);

  function isNonNegativeNumber(value) {
    return Number.isFinite(value) && value >= 0;
  }

  function isValidSequence(seq) {
    return Number.isInteger(seq) &&
      seq >= 0 &&
      (state.totalChunks === null || seq < state.totalChunks);
  }

  function getSnapshot() {
    const retransmissionEvents = state.recentTransmissions.filter(function (type) {
      return type === "retransmit";
    }).length;
    const transmissionCount = state.recentTransmissions.length;
    const progressPercent = Number.isInteger(state.totalChunks) && state.totalChunks > 0
      ? state.completed
        ? 100
        : Math.min(state.acknowledgedSequences.size / state.totalChunks * 100, 99)
      : null;

    return {
      transferId: state.transferId,
      packetsSent: state.packetsSent,
      packetsAcknowledged: state.acknowledgedSequences.size,
      drops: state.drops,
      retransmissions: state.retransmissions,
      retransmissionRate: transmissionCount === 0
        ? 0
        : retransmissionEvents / transmissionCount * 100,
      currentRttMs: state.currentRttMs,
      baselineRttMs: state.baselineRttMs,
      currentTimeoutMs: state.currentTimeoutMs,
      progressPercent: progressPercent,
      totalChunks: state.totalChunks
    };
  }

  function formatNumber(value) {
    return Number.isInteger(value) ? String(value) : value.toFixed(1);
  }

  function formatMilliseconds(value) {
    return value === null ? "--" : formatNumber(value) + " ms";
  }

  function render() {
    const snapshot = getSnapshot();
    values.sent.textContent = String(snapshot.packetsSent);
    values.acknowledged.textContent = String(snapshot.packetsAcknowledged);
    values.drops.textContent = String(snapshot.drops);
    values.retransmissions.textContent = String(snapshot.retransmissions);
    values.retransmissionRate.textContent = snapshot.retransmissionRate.toFixed(1) + "%";
    values.currentRtt.textContent = formatMilliseconds(snapshot.currentRttMs);
    values.baselineRtt.textContent = formatMilliseconds(snapshot.baselineRttMs);
    values.currentTimeout.textContent = formatMilliseconds(snapshot.currentTimeoutMs);
    values.progress.textContent = snapshot.totalChunks === 0
      ? "0 / 0 chunks"
      : snapshot.progressPercent === null
        ? "--"
        : snapshot.progressPercent.toFixed(1) + "%";
  }

  function recordTransmission(type) {
    state.recentTransmissions.push(type);
    if (state.recentTransmissions.length > recentTransmissionsLimit) {
      state.recentTransmissions.shift();
    }
  }

  function handleEvent(event) {
    if (!event || typeof event.type !== "string" || typeof event.transfer_id !== "string") {
      return false;
    }

    if (event.type === "transfer_start") {
      const totalChunks = Number.isInteger(event.total_chunks) && event.total_chunks >= 0
        ? event.total_chunks
        : null;
      state = createState(event.transfer_id, totalChunks);
      render();
      return true;
    }

    if (state.transferId === null) {
      state.transferId = event.transfer_id;
    } else if (state.transferId !== event.transfer_id) {
      return false;
    }

    if (event.type === "sent") {
      state.packetsSent++;
      recordTransmission("sent");
    } else if (event.type === "retransmit") {
      state.retransmissions++;
      recordTransmission("retransmit");
    } else if (event.type === "drop") {
      state.drops++;
    } else if (event.type === "ack") {
      if (isValidSequence(event.seq)) {
        state.acknowledgedSequences.add(event.seq);
      }
      if (isNonNegativeNumber(event.rtt_ms)) {
        state.currentRttMs = event.rtt_ms;
      }
    } else if (event.type === "cwnd") {
      if (isNonNegativeNumber(event.est_rtt_ms) &&
          (state.baselineRttMs === null || event.est_rtt_ms < state.baselineRttMs)) {
        state.baselineRttMs = event.est_rtt_ms;
      }
      if (isNonNegativeNumber(event.timeout_ms)) {
        state.currentTimeoutMs = event.timeout_ms;
      }
    } else if (event.type === "timeout") {
      if (isNonNegativeNumber(event.timeout_ms)) {
        state.currentTimeoutMs = event.timeout_ms;
      }
    } else if (event.type === "transfer_done") {
      state.completed = true;
    } else if (event.type === "transfer_failed") {
      // Keep the last acknowledged progress without presenting it as complete.
    } else {
      return false;
    }

    render();
    return true;
  }

  window.TransferStats = {
    handleEvent: handleEvent,
    getSnapshot: getSnapshot
  };

  window.addEventListener("mock-event", function (event) {
    handleEvent(event.detail);
  });
  render();
}());
