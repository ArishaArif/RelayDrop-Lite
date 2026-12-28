const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function createHarness() {
  const ids = [
    "stat-packets-sent",
    "stat-packets-acknowledged",
    "stat-drops",
    "stat-retransmissions",
    "stat-retransmission-rate",
    "stat-current-rtt",
    "stat-baseline-rtt",
    "stat-current-timeout",
    "stat-progress"
  ];
  const elements = new Map(ids.map(function (id) {
    return [id, { textContent: "" }];
  }));
  const document = {
    getElementById: function (id) {
      return elements.get(id);
    }
  };
  const window = { addEventListener: function () {} };
  const script = fs.readFileSync(
    path.join(__dirname, "..", "js", "stats.js"),
    "utf8"
  );
  vm.runInNewContext(script, { document, window, console, Math, Number, Set, String });

  return { elements, api: window.TransferStats };
}

test("keeps fully acknowledged transfers below 100% until transfer_done", function () {
  const { elements, api } = createHarness();
  api.handleEvent({ type: "transfer_start", transfer_id: "success", total_chunks: 2 });
  api.handleEvent({ type: "ack", transfer_id: "success", seq: 0, rtt_ms: 10 });
  api.handleEvent({ type: "ack", transfer_id: "success", seq: 1, rtt_ms: 10 });

  assert.equal(api.getSnapshot().progressPercent, 99);
  assert.equal(elements.get("stat-progress").textContent, "99.0%");

  api.handleEvent({ type: "transfer_done", transfer_id: "success" });
  assert.equal(api.getSnapshot().progressPercent, 100);
  assert.equal(elements.get("stat-progress").textContent, "100.0%");
});

test("preserves failed and empty transfer progress without inventing completion", function () {
  const { elements, api } = createHarness();
  api.handleEvent({ type: "transfer_start", transfer_id: "failed", total_chunks: 1 });
  api.handleEvent({ type: "ack", transfer_id: "failed", seq: 0, rtt_ms: null });
  api.handleEvent({ type: "transfer_failed", transfer_id: "failed", reason: "peer left" });

  assert.equal(api.getSnapshot().progressPercent, 99);
  assert.equal(elements.get("stat-progress").textContent, "99.0%");

  api.handleEvent({ type: "transfer_start", transfer_id: "empty", total_chunks: 0 });
  assert.equal(api.getSnapshot().progressPercent, null);
  assert.equal(elements.get("stat-progress").textContent, "0 / 0 chunks");
  api.handleEvent({ type: "transfer_done", transfer_id: "empty" });
  assert.equal(elements.get("stat-progress").textContent, "0 / 0 chunks");
});
