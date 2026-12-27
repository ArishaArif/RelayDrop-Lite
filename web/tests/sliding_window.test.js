const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function createHarness() {
  class Element {
    constructor() {
      this.attributes = {};
      this.children = [];
      this.className = "";
      this.textContent = "";
    }

    appendChild(child) {
      this.children.push(child);
    }

    replaceChildren() {
      this.children = [];
    }

    setAttribute(name, value) {
      this.attributes[name] = value;
    }
  }

  const elements = new Map([
    ["sliding-window-status", new Element()],
    ["sliding-window-details", new Element()],
    ["sliding-window-slots", new Element()]
  ]);
  const document = {
    getElementById: function (id) {
      return elements.get(id);
    },
    createElement: function () {
      return new Element();
    }
  };
  const window = { addEventListener: function () {} };
  const script = fs.readFileSync(
    path.join(__dirname, "..", "js", "sliding_window.js"),
    "utf8"
  );
  vm.runInNewContext(script, { document, window, console, Map, Math, Number, String });

  return { elements, api: window.SlidingWindow };
}

test("renders the effective window and advances base across ordered acknowledgments", function () {
  const { elements, api } = createHarness();
  const event = function (type, fields) {
    return Object.assign({ type, transfer_id: "transfer-1" }, fields || {});
  };

  api.handleEvent(event("transfer_start", { total_chunks: 5 }));
  api.handleEvent(event("cwnd", { cwnd: 3.5, ssthresh: 8, rwnd: 2.4 }));
  assert.equal(api.getSnapshot().effectiveWindow, 2);
  assert.equal(elements.get("sliding-window-slots").children.length, 2);

  api.handleEvent(event("sent", { seq: 0 }));
  api.handleEvent(event("drop", { seq: 1, kind: "data" }));
  assert.match(elements.get("sliding-window-slots").children[0].textContent, /Flight/);
  assert.match(elements.get("sliding-window-slots").children[1].textContent, /Dropped/);

  api.handleEvent(event("ack", { seq: 1 }));
  assert.equal(api.getSnapshot().base, 0);
  api.handleEvent(event("ack", { seq: 0 }));
  assert.equal(api.getSnapshot().base, 2);
  assert.equal(elements.get("sliding-window-details").textContent.includes("Base 2"), true);
});

test("keeps transfers isolated and shows an empty window when the receiver window is zero", function () {
  const { elements, api } = createHarness();
  const start = { type: "transfer_start", transfer_id: "transfer-1", total_chunks: 0 };

  api.handleEvent(start);
  api.handleEvent({
    type: "cwnd",
    transfer_id: "transfer-1",
    cwnd: 4,
    ssthresh: 8,
    rwnd: 0
  });
  assert.equal(elements.get("sliding-window-status").textContent, "Sending paused by a zero window");
  assert.equal(elements.get("sliding-window-slots").children.length, 0);
  api.handleEvent({ type: "transfer_done", transfer_id: "transfer-1" });
  assert.equal(elements.get("sliding-window-status").textContent, "Transfer complete");
  assert.equal(api.handleEvent({
    type: "ack",
    transfer_id: "other-transfer",
    seq: 0
  }), false);
  assert.equal(api.getSnapshot().base, 0);
});
