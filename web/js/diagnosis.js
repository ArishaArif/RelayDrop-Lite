(function () {
  "use strict";

  const statusElement = document.getElementById("diagnosis-status");
  const detailsElement = document.getElementById("diagnosis-details");
  const retransmissionThresholdPercent = 5;
  const baselineRttMultiplier = 2;
  const estimatedRttMultiplier = 3;

  let transferId = null;
  let transferActive = false;
  let currentCwnd = null;
  let estimatedRttMs = null;
  let cwndOneStartedAt = null;
  let persistentLossObserved = null;

  function isNonNegativeNumber(value) {
    return Number.isFinite(value) && value >= 0;
  }

  function formatNumber(value) {
    return Number.isInteger(value) ? String(value) : value.toFixed(1);
  }

  function formatMilliseconds(value) {
    return formatNumber(value) + " ms";
  }

  function render(status, details) {
    statusElement.textContent = status;
    detailsElement.textContent = details;
  }

  function reset(nextTransferId) {
    transferId = nextTransferId;
    transferActive = true;
    currentCwnd = null;
    estimatedRttMs = null;
    cwndOneStartedAt = null;
    persistentLossObserved = null;
    render("Waiting for measurements", "Collecting congestion, RTT, and transmission samples.");
  }

  function recordCwnd(event) {
    if (!isNonNegativeNumber(event.cwnd)) {
      return;
    }

    if (isNonNegativeNumber(event.est_rtt_ms)) {
      estimatedRttMs = event.est_rtt_ms;
    }

    const now = performance.now();
    if (currentCwnd === 1 && event.cwnd !== 1 && cwndOneStartedAt !== null) {
      const durationMs = now - cwndOneStartedAt;
      if (isNonNegativeNumber(estimatedRttMs)) {
        const thresholdMs = estimatedRttMs * estimatedRttMultiplier;
        if (durationMs >= thresholdMs) {
          persistentLossObserved = {
            durationMs: durationMs,
            thresholdMs: thresholdMs
          };
        }
      }
      cwndOneStartedAt = null;
    } else if (event.cwnd === 1 && cwndOneStartedAt === null) {
      cwndOneStartedAt = now;
    }

    currentCwnd = event.cwnd;
  }

  function getPersistentLoss(now) {
    if (currentCwnd === 1 && cwndOneStartedAt !== null &&
        isNonNegativeNumber(estimatedRttMs)) {
      const durationMs = now - cwndOneStartedAt;
      const thresholdMs = estimatedRttMs * estimatedRttMultiplier;
      if (durationMs >= thresholdMs) {
        return { durationMs: durationMs, thresholdMs: thresholdMs };
      }
    }

    return persistentLossObserved;
  }

  function evaluate() {
    if (!transferActive || transferId === null || !window.TransferStats) {
      return;
    }

    const snapshot = window.TransferStats.getSnapshot();
    if (!snapshot || snapshot.transferId !== transferId) {
      return;
    }

    const persistentLoss = getPersistentLoss(performance.now());
    if (persistentLoss) {
      render(
        "Persistent loss, link likely unusable",
        "cwnd stayed at 1 for " + formatMilliseconds(persistentLoss.durationMs) +
          " (threshold: " + formatMilliseconds(persistentLoss.thresholdMs) +
          "; 3 x Estimated RTT)."
      );
      persistentLossObserved = null;
      return;
    }

    const hasTransmissionSamples =
      snapshot.packetsSent + snapshot.retransmissions > 0;
    if (hasTransmissionSamples &&
        snapshot.retransmissionRate > retransmissionThresholdPercent) {
      render(
        "High packet loss",
        "Retransmission rate " + snapshot.retransmissionRate.toFixed(1) +
          "% exceeds " + retransmissionThresholdPercent + "%."
      );
      return;
    }

    const hasRttSamples = isNonNegativeNumber(snapshot.currentRttMs) &&
      isNonNegativeNumber(snapshot.baselineRttMs);
    if (hasRttSamples) {
      const rttThresholdMs = snapshot.baselineRttMs * baselineRttMultiplier;
      if (snapshot.currentRttMs > rttThresholdMs) {
        render(
          "Delay or congestion",
          "Current RTT " + formatMilliseconds(snapshot.currentRttMs) +
            " exceeds 2 x baseline RTT (" + formatMilliseconds(rttThresholdMs) + ")."
        );
        return;
      }
    }

    if (currentCwnd === null || !isNonNegativeNumber(estimatedRttMs) ||
        !hasTransmissionSamples || !hasRttSamples) {
      render(
        "Waiting for measurements",
        "Need congestion-window, Estimated RTT, transmission, and valid RTT samples before diagnosing."
      );
      return;
    }

    const cwndThresholdDetails = currentCwnd === 1
      ? "cwnd stayed at 1 for " +
        formatMilliseconds(performance.now() - cwndOneStartedAt) +
        " (threshold: " +
        formatMilliseconds(estimatedRttMs * estimatedRttMultiplier) + ")"
      : "cwnd " + formatNumber(currentCwnd) +
        " (persistent-loss trigger: cwnd 1 for at least " +
        formatMilliseconds(estimatedRttMs * estimatedRttMultiplier) + ")";
    const rttThresholdMs = snapshot.baselineRttMs * baselineRttMultiplier;
    render(
      "Healthy",
      cwndThresholdDetails + "; retransmission rate " +
        snapshot.retransmissionRate.toFixed(1) + "% is at or below 5%; current RTT " +
        formatMilliseconds(snapshot.currentRttMs) + " is at or below 2 x baseline RTT (" +
        formatMilliseconds(rttThresholdMs) + ")."
    );
  }

  function handleEvent(event) {
    if (!event || typeof event.type !== "string" ||
        typeof event.transfer_id !== "string") {
      return;
    }

    if (event.type === "transfer_start") {
      reset(event.transfer_id);
      return;
    }

    if (transferId === null || event.transfer_id !== transferId) {
      return;
    }

    if (event.type === "cwnd") {
      recordCwnd(event);
    } else if (event.type === "transfer_done" || event.type === "transfer_failed") {
      transferActive = false;
      cwndOneStartedAt = null;
      persistentLossObserved = null;
      if (event.type === "transfer_failed") {
        render(
          "Transfer failed",
          "The transfer ended with a failure. Last measured network state: " +
            (currentCwnd === null ? "cwnd unavailable" : "cwnd " + formatNumber(currentCwnd)) +
            "; Estimated RTT " +
            (isNonNegativeNumber(estimatedRttMs) ? formatMilliseconds(estimatedRttMs) : "unavailable") + "."
        );
      }
    }
  }

  window.addEventListener("mock-event", function (event) {
    handleEvent(event.detail);
  });
  window.setInterval(evaluate, 1000);
}());
