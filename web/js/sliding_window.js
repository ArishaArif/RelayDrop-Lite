(function () {
  "use strict";

  const statusElement = document.getElementById("sliding-window-status");
  const detailsElement = document.getElementById("sliding-window-details");
  const slotsElement = document.getElementById("sliding-window-slots");
  if (!statusElement || !detailsElement || !slotsElement) {
    return;
  }

  const maxVisibleSlots = 32;
  let state = createState(null, null);

  function createState(transferId, totalChunks) {
    return {
      transferId: transferId,
      totalChunks: totalChunks,
      base: 0,
      nextSequence: 0,
      statuses: new Map(),
      cwnd: null,
      ssthresh: null,
      rwnd: null,
      effectiveWindow: null,
      terminalStatus: null
    };
  }

  function formatValue(value) {
    return value === null ? "--" : String(Number(value.toFixed(2)));
  }

  function getSnapshot() {
    return {
      transferId: state.transferId,
      totalChunks: state.totalChunks,
      base: state.base,
      nextSequence: state.nextSequence,
      cwnd: state.cwnd,
      ssthresh: state.ssthresh,
      rwnd: state.rwnd,
      effectiveWindow: state.effectiveWindow,
      statuses: new Map(state.statuses)
    };
  }

  function render() {
    slotsElement.replaceChildren();
    if (state.terminalStatus !== null) {
      statusElement.textContent = state.terminalStatus;
    } else if (state.effectiveWindow === null) {
      statusElement.textContent = "Waiting for congestion events";
      detailsElement.textContent = "Base -- · Next -- · CWND -- · RWND -- · Effective --";
      return;
    } else {
      statusElement.textContent = state.effectiveWindow === 0
        ? "Sending paused by a zero window"
        : "Sending window active";
    }

    if (state.effectiveWindow === null) {
      detailsElement.textContent = "Base -- · Next -- · CWND -- · RWND -- · Effective --";
      return;
    }
    detailsElement.textContent =
      "Base " + state.base +
      " · Next " + state.nextSequence +
      " · CWND " + formatValue(state.cwnd) +
      " · RWND " + formatValue(state.rwnd) +
      " · Effective " + state.effectiveWindow;

    const chunkLimit = state.totalChunks === null
      ? state.base + state.effectiveWindow
      : state.totalChunks;
    const slotCount = Math.min(
      state.effectiveWindow,
      Math.max(0, chunkLimit - state.base),
      maxVisibleSlots
    );
    for (let offset = 0; offset < slotCount; offset++) {
      const sequence = state.base + offset;
      const slot = document.createElement("li");
      const packetStatus = state.statuses.get(sequence) || "ready";
      const labels = {
        "in-flight": "Flight",
        retry: "Retry",
        dropped: "Dropped",
        acknowledged: "ACK",
        ready: "Ready"
      };
      slot.className = "window-slot " + packetStatus;
      slot.textContent = sequence + " " + labels[packetStatus];
      slot.setAttribute(
        "aria-label",
        "Sequence " + sequence + ", " + labels[packetStatus]
      );
      slotsElement.appendChild(slot);
    }
  }

  function handleEvent(event) {
    if (!event || typeof event.type !== "string" ||
        typeof event.transfer_id !== "string") {
      return false;
    }

    if (event.type === "transfer_start") {
      if (!Number.isInteger(event.total_chunks) || event.total_chunks < 0) {
        console.error("Sliding window received an invalid transfer_start event.", event);
        return false;
      }
      state = createState(event.transfer_id, event.total_chunks);
      render();
      return true;
    }

    if (state.transferId === null) {
      state.transferId = event.transfer_id;
    } else if (state.transferId !== event.transfer_id) {
      return false;
    }

    if (event.type === "cwnd") {
      if (!Number.isFinite(event.cwnd) || event.cwnd < 0 ||
          !Number.isFinite(event.ssthresh) || event.ssthresh < 0 ||
          !Number.isFinite(event.rwnd) || event.rwnd < 0) {
        console.error("Sliding window received an invalid cwnd event.", event);
        return false;
      }
      state.cwnd = event.cwnd;
      state.ssthresh = event.ssthresh;
      state.rwnd = event.rwnd;
      state.effectiveWindow = Math.floor(Math.min(event.cwnd, event.rwnd));
    } else if (event.type === "sent" || event.type === "retransmit" ||
               (event.type === "drop" && event.kind === "data")) {
      if (!Number.isInteger(event.seq) || event.seq < state.base ||
          (state.totalChunks !== null && event.seq >= state.totalChunks)) {
        return false;
      }
      const status = event.type === "retransmit"
        ? "retry"
        : event.type === "drop"
          ? "dropped"
          : "in-flight";
      state.statuses.set(event.seq, status);
      state.nextSequence = Math.max(state.nextSequence, event.seq + 1);
    } else if (event.type === "ack") {
      if (!Number.isInteger(event.seq) || event.seq < state.base ||
          (state.totalChunks !== null && event.seq >= state.totalChunks)) {
        return false;
      }
      state.statuses.set(event.seq, "acknowledged");
      state.nextSequence = Math.max(state.nextSequence, event.seq + 1);
      while (state.statuses.get(state.base) === "acknowledged") {
        state.statuses.delete(state.base);
        state.base++;
      }
    } else if (event.type === "transfer_done") {
      state.terminalStatus = "Transfer complete";
    } else if (event.type === "transfer_failed") {
      state.terminalStatus = "Transfer failed";
    } else if (event.type !== "drop" && event.type !== "timeout") {
      return false;
    }

    render();
    return true;
  }

  window.SlidingWindow = {
    handleEvent: handleEvent,
    getSnapshot: getSnapshot
  };

  window.addEventListener("mock-event", function (event) {
    handleEvent(event.detail);
  });
  render();
}());
