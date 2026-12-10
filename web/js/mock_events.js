(function (root) {
  "use strict";

  function round(value, places) {
    const factor = Math.pow(10, places);
    return Math.round(value * factor) / factor;
  }

  function createTransferTimeline(options) {
    const settings = Object.assign({
      transferId: "mock-transfer-001",
      fileName: "project_notes.zip",
      fileSize: 30000,
      totalChunks: 30,
      durationS: 6.8
    }, options || {});

    const events = [];
    let cwnd = 4;
    let ssthresh = 16;
    let estRtt = 48;
    let devRtt = 8;
    let timeoutMs = 80;
    let retransmissions = 0;
    let elapsed = 0;

    function add(type, fields) {
      events.push(Object.assign({
        type: type,
        t: round(elapsed, 3),
        transfer_id: settings.transferId
      }, fields));
    }

    add("transfer_start", {
      file_name: settings.fileName,
      file_size: settings.fileSize,
      total_chunks: settings.totalChunks
    });

    for (let seq = 0; seq < settings.totalChunks; seq++) {
      elapsed += 0.08 + (seq % 4) * 0.018;
      add("sent", { seq: seq });

      if (seq === 7) {
        elapsed += 0.025;
        add("drop", { seq: seq, kind: "data" });
        elapsed += 0.18;
        add("timeout", { seq: seq, timeout_ms: timeoutMs });
        elapsed += 0.055;
        add("retransmit", { seq: seq, reason: "timeout" });
        retransmissions++;
        cwnd = 1;
        ssthresh = 8;
        timeoutMs = 104;
        elapsed += 0.02;
        add("cwnd", {
          cwnd: cwnd,
          ssthresh: ssthresh,
          rwnd: 32,
          est_rtt_ms: estRtt,
          dev_rtt_ms: devRtt,
          timeout_ms: timeoutMs
        });
        elapsed += 0.12;
        add("ack", { seq: seq, rtt_ms: null });
      } else if (seq === 18) {
        elapsed += 0.025;
        add("drop", { seq: seq, kind: "ack" });
        elapsed += 0.18;
        add("timeout", { seq: seq, timeout_ms: timeoutMs });
        elapsed += 0.055;
        add("retransmit", { seq: seq, reason: "timeout" });
        retransmissions++;
        elapsed += 0.14;
        add("ack", { seq: seq, rtt_ms: null });
      } else {
        estRtt = Math.round(estRtt * 0.75 + (42 + (seq % 5) * 4) * 0.25);
        devRtt = Math.max(6, Math.round(devRtt * 0.7 + Math.abs(estRtt - 46) * 0.3));
        timeoutMs = Math.round(estRtt + 4 * devRtt);
        elapsed += 0.045;
        add("ack", { seq: seq, rtt_ms: 42 + (seq % 5) * 4 });
      }

      if (seq === 11 || seq === 24) {
        cwnd = seq === 11 ? 8 : 12;
        elapsed += 0.02;
        add("cwnd", {
          cwnd: cwnd,
          ssthresh: ssthresh,
          rwnd: 32,
          est_rtt_ms: estRtt,
          dev_rtt_ms: devRtt,
          timeout_ms: timeoutMs
        });
      }
    }

    elapsed = settings.durationS;
    add("cwnd", {
      cwnd: cwnd,
      ssthresh: ssthresh,
      rwnd: 32,
      est_rtt_ms: estRtt,
      dev_rtt_ms: devRtt,
      timeout_ms: timeoutMs
    });
    add("transfer_done", {
      duration_s: settings.durationS,
      retransmissions: retransmissions
    });

    return events;
  }

  function emitMockEvents(events, intervalMs) {
    let index = 0;
    const delay = typeof intervalMs === "number" ? intervalMs : 120;
    let timer = null;

    function emitNext() {
      if (index >= events.length) {
        return;
      }
      const event = events[index++];
      console.log("[RelayDrop event]", event);
      if (typeof root.dispatchEvent === "function") {
        root.dispatchEvent(new root.CustomEvent("mock-event", { detail: event }));
      }
      if (index < events.length) {
        timer = root.setTimeout(emitNext, delay);
      }
    }

    emitNext();

    return {
      stop: function () {
        if (timer !== null) {
          root.clearTimeout(timer);
          timer = null;
        }
      }
    };
  }

  const api = {
    createTransferTimeline: createTransferTimeline,
    emitMockEvents: emitMockEvents,
    start: function (options) {
      if (root.__relayDropMockRunning) {
        return root.__relayDropMockRunning;
      }
      const settings = options || {};
      root.__relayDropMockRunning = emitMockEvents(
        createTransferTimeline(settings.timeline),
        settings.intervalMs
      );
      return root.__relayDropMockRunning;
    }
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }

  if (typeof window !== "undefined") {
    window.MockEventGenerator = api;
  }

  if (typeof root.document !== "undefined") {
    if (root.document.readyState === "loading") {
      root.document.addEventListener("DOMContentLoaded", function () {
        api.start({ intervalMs: 120 });
      }, { once: true });
    } else {
      api.start({ intervalMs: 120 });
    }
  }
}(typeof window !== "undefined" ? window : globalThis));
