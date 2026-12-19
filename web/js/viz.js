(function () {
  "use strict";

  const canvas = document.getElementById("packet-canvas");
  if (!canvas) {
    return;
  }

  const context = canvas.getContext("2d");
  context.imageSmoothingEnabled = false;
  const width = canvas.width;
  const height = canvas.height;
  const senderX = 94;
  const receiverX = width - 94;
  const centerY = Math.floor(height / 2);
  const packets = [];
  const maxSprites = 30;
  const visualDuration = 1200;
  const burstDuration = 300;
  const packetsBySequence = new Map();
  const speedControl = document.getElementById("packet-speed");
  const speedOutput = document.getElementById("packet-speed-value");
  let speed = 1;
  const style = getComputedStyle(document.documentElement);
  const colors = {
    ink: style.getPropertyValue("--ink").trim(),
    muted: style.getPropertyValue("--muted").trim(),
    data: style.getPropertyValue("--data").trim(),
    ack: style.getPropertyValue("--ack").trim(),
    drop: style.getPropertyValue("--drop").trim(),
    orange: style.getPropertyValue("--orange").trim(),
    blue: style.getPropertyValue("--blue").trim(),
    lavender: style.getPropertyValue("--lavender").trim(),
    lavenderSoft: style.getPropertyValue("--lavender-soft").trim(),
    pink: style.getPropertyValue("--pink").trim(),
    mint: style.getPropertyValue("--mint").trim(),
    cream: style.getPropertyValue("--cream").trim(),
    shadow: style.getPropertyValue("--shadow").trim()
  };

  function packetY(seq) {
    return centerY + ((seq % 5) - 2) * 5;
  }

  function getPacketRecord(event) {
    if (typeof event.transfer_id !== "string" || !Number.isInteger(event.seq)) {
      console.error("Packet visualization received an event without transfer_id or integer seq.", event);
      return null;
    }

    const key = JSON.stringify([event.transfer_id, event.seq]);
    let record = packetsBySequence.get(key);
    if (!record) {
      record = {
        transferId: event.transfer_id,
        seq: event.seq,
        currentData: null,
        dataArrived: false,
        ackRequested: false,
        ackDropped: false,
        ackPacket: null,
        ackReceived: false,
        complete: false
      };
      packetsBySequence.set(key, record);
    }
    return record;
  }

  function addPacket(event, kind, fromX, toX, color, size, record) {
    if (packets.length >= maxSprites) {
      return null;
    }

    const packet = {
      transferId: event.transfer_id,
      seq: event.seq,
      kind: kind,
      record: record,
      fromX: fromX,
      toX: toX,
      x: fromX,
      y: packetY(event.seq || 0),
      color: color,
      size: size,
      age: 0,
      duration: visualDuration,
      state: "moving",
      timedOut: false
    };
    packets.push(packet);
    return packet;
  }

  function getDropProgress(seq) {
    return 0.4 + (Math.abs(seq) % 31) / 30 * 0.3;
  }

  function markDropped(packet) {
    if (packet.state === "dropping" || packet.state === "burst") {
      return;
    }

    const progress = getDropProgress(packet.seq);
    const fullDistance = packet.toX - packet.fromX;
    const dropPoint = packet.fromX + fullDistance * progress;
    const currentX = packet.x;
    const targetX = fullDistance > 0
      ? Math.max(currentX, dropPoint)
      : Math.min(currentX, dropPoint);
    const remainingDistance = Math.abs(targetX - currentX);

    packet.state = "dropping";
    packet.fromX = currentX;
    packet.toX = targetX;
    packet.age = 0;
    packet.duration = fullDistance === 0
      ? 0
      : visualDuration * remainingDistance / Math.abs(fullDistance);
    packet.timedOut = false;
  }

  function startAck(record) {
    if (!record.ackRequested || !record.dataArrived || record.ackPacket) {
      return;
    }

    const packet = addPacket(
      { transfer_id: record.transferId, seq: record.seq },
      "ack",
      receiverX,
      senderX,
      colors.ack,
      5,
      record
    );
    if (!packet) {
      return;
    }

    record.ackRequested = false;
    record.ackPacket = packet;
    if (record.ackDropped) {
      markDropped(packet);
    }
  }

  function handleDrop(event, record) {
    if (event.kind !== "data" && event.kind !== "ack") {
      console.error("Packet visualization received an invalid drop kind.", event);
      return false;
    }

    if (event.kind === "data") {
      let packet = record.currentData;
      if (!packet && !record.dataArrived) {
        packet = addPacket(event, "data", senderX, receiverX, colors.data, 8, record);
        record.currentData = packet;
      }
      if (packet) {
        markDropped(packet);
      }
    } else {
      record.ackDropped = true;
      record.ackRequested = true;
      if (record.ackPacket) {
        record.ackRequested = false;
        markDropped(record.ackPacket);
      } else {
        startAck(record);
      }
    }
    return true;
  }

  function handleEvent(message) {
    if (!message || typeof message.type !== "string") {
      return false;
    }

    if (message.type === "sent") {
      const record = getPacketRecord(message);
      if (!record) return false;
      if (!record.currentData) {
        record.currentData = addPacket(message, "data", senderX, receiverX, colors.data, 8, record);
      }
      return true;
    } else if (message.type === "retransmit") {
      const record = getPacketRecord(message);
      if (!record) return false;
      record.dataArrived = false;
      record.ackRequested = false;
      record.ackDropped = false;
      record.ackReceived = false;
      record.ackPacket = null;
      record.currentData = addPacket(message, "data", senderX, receiverX, colors.orange, 8, record);
      return true;
    } else if (message.type === "ack") {
      const record = getPacketRecord(message);
      if (!record) return false;
      if (record.ackReceived) {
        return true;
      }
      record.ackReceived = true;
      record.ackRequested = true;
      startAck(record);
      return true;
    } else if (message.type === "drop") {
      const record = getPacketRecord(message);
      return record ? handleDrop(message, record) : false;
    } else if (message.type === "timeout") {
      const record = getPacketRecord(message);
      if (!record) return false;
      if (record.currentData && record.currentData.state === "moving") {
        record.currentData.timedOut = true;
      }
      return true;
    }
    if (message.type === "transfer_done" || message.type === "transfer_failed") {
      if (typeof message.transfer_id !== "string") {
        console.error("Packet visualization received a terminal event without transfer_id.", message);
        return false;
      }
      packetsBySequence.forEach(function (record) {
        if (record.transferId === message.transfer_id) {
          record.complete = true;
        }
      });
      return true;
    }
    return false;
  }

  function drawComputer(centerX, label, caseColor, keyboardColor, screenAccent) {
    const left = centerX - 35;
    const top = 18;

    context.fillStyle = colors.shadow;
    context.fillRect(left + 4, top + 5, 66, 42);
    context.fillRect(left + 1, top + 9, 69, 33);
    context.fillStyle = colors.ink;
    context.fillRect(left + 4, top + 1, 62, 44);
    context.fillRect(left + 1, top + 5, 68, 36);
    context.fillRect(left, top + 9, 70, 28);
    context.fillStyle = caseColor;
    context.fillRect(left + 6, top + 4, 58, 38);
    context.fillRect(left + 3, top + 8, 64, 29);
    context.fillStyle = colors.cream;
    context.fillRect(left + 8, top + 5, 34, 2);

    context.fillStyle = colors.shadow;
    context.fillRect(left + 9, top + 11, 52, 25);
    context.fillStyle = colors.ink;
    context.fillRect(left + 11, top + 12, 48, 21);
    context.fillStyle = screenAccent;
    context.font = "4px 'Courier New', monospace";
    context.textAlign = "left";
    context.textBaseline = "top";
    context.fillText("RELAYDROP OS", left + 14, top + 15);
    context.fillText("LINK READY", left + 14, top + 21);
    context.fillText("DATA  >  ACK", left + 14, top + 27);
    context.fillStyle = colors.cream;
    context.fillRect(left + 53, top + 27, 3, 4);

    context.fillStyle = colors.shadow;
    context.fillRect(left + 12, top + 37, 46, 4);
    context.fillStyle = colors.pink;
    context.fillRect(left + 14, top + 38, 5, 2);
    context.fillStyle = colors.blue;
    context.fillRect(left + 22, top + 38, 5, 2);
    context.fillStyle = colors.mint;
    context.fillRect(left + 30, top + 38, 5, 2);
    context.fillStyle = colors.ink;
    context.fillRect(centerX - 6, top + 43, 12, 9);
    context.fillStyle = caseColor;
    context.fillRect(centerX - 3, top + 44, 6, 8);
    context.fillStyle = colors.ink;
    context.fillRect(centerX - 20, top + 50, 40, 6);
    context.fillStyle = caseColor;
    context.fillRect(centerX - 17, top + 51, 34, 3);
    context.fillStyle = colors.cream;
    context.fillRect(centerX - 12, top + 51, 24, 1);

    const keyboardTop = top + 66;
    context.fillStyle = colors.shadow;
    context.fillRect(centerX - 30, keyboardTop, 60, 4);
    context.fillRect(centerX - 35, keyboardTop + 4, 70, 15);
    context.fillRect(centerX - 31, keyboardTop + 19, 62, 4);
    context.fillStyle = colors.ink;
    context.fillRect(centerX - 29, keyboardTop + 2, 58, 3);
    context.fillRect(centerX - 33, keyboardTop + 5, 66, 12);
    context.fillRect(centerX - 29, keyboardTop + 17, 58, 4);
    context.fillStyle = keyboardColor;
    context.fillRect(centerX - 27, keyboardTop + 3, 54, 2);
    context.fillRect(centerX - 31, keyboardTop + 6, 62, 9);
    context.fillRect(centerX - 27, keyboardTop + 17, 54, 2);

    for (let row = 0; row < 3; row++) {
      const rowOffset = row * 2;
      for (let column = 0; column < 10; column++) {
        const keyX = centerX - 25 + column * 5 + rowOffset;
        const keyY = keyboardTop + 7 + row * 3;
        if (keyX + 3 <= centerX + 29) {
          context.fillStyle = colors.ink;
          context.fillRect(keyX - 1, keyY - 1, 5, 3);
          context.fillStyle = colors.cream;
          context.fillRect(keyX, keyY, 3, 1);
        }
      }
    }

    context.fillStyle = colors.ink;
    context.fillRect(centerX - 9, keyboardTop + 17, 20, 3);
    context.fillStyle = colors.lavenderSoft;
    context.fillRect(centerX - 7, keyboardTop + 18, 16, 1);

    context.font = "bold 11px 'Courier New', monospace";
    context.textAlign = "center";
    context.fillStyle = colors.ink;
    context.textBaseline = "alphabetic";
    context.fillText(label, centerX, height - 20);
  }

  function drawLane() {
    context.fillStyle = colors.muted;
    for (let x = senderX + 12; x < receiverX - 10; x += 12) {
      context.fillRect(x, centerY - 1, 4, 2);
    }
    context.fillStyle = colors.mint;
    context.fillRect(senderX - 2, centerY - 3, 6, 6);
    context.fillRect(receiverX - 4, centerY - 3, 6, 6);
  }

  function drawPacket(packet) {
    const progress = Math.min(packet.age / packet.duration, 1);
    if (packet.state === "moving" || packet.state === "dropping") {
      packet.x = packet.fromX + (packet.toX - packet.fromX) * progress;
    }
    const alpha = packet.state === "burst" ? 1 - progress : 1;
    const size = packet.size;

    context.globalAlpha = alpha;
    context.fillStyle = colors.ink;
    context.fillRect(
      Math.round(packet.x - size / 2) - 1,
      Math.round(packet.y - size / 2) - 1,
      size + 2,
      size + 2
    );
    context.fillStyle = packet.color;
    context.fillRect(
      Math.round(packet.x - size / 2),
      Math.round(packet.y - size / 2),
      size,
      size
    );
    context.globalAlpha = 1;

    if (packet.state === "burst") {
      context.globalAlpha = alpha;
      context.strokeStyle = colors.drop;
      context.lineWidth = 2;
      context.beginPath();
      context.arc(packet.x, packet.y, 3 + progress * 8, 0, Math.PI * 2);
      context.stroke();
      context.globalAlpha = 1;
    }

    if (packet.timedOut && packet.state === "moving") {
      context.fillStyle = colors.ink;
      context.font = "bold 9px 'Courier New', monospace";
      context.textAlign = "center";
      context.fillText("!", packet.x, packet.y - 7);
    }
  }

  function drawFrame() {
    context.clearRect(0, 0, width, height);
    drawComputer(54, "SENDER", colors.lavender, colors.pink, colors.mint);
    drawComputer(width - 54, "RECEIVER", colors.mint, colors.blue, colors.pink);
    drawLane();
    packets.forEach(drawPacket);
  }

  let previousTime = 0;
  function animate(time) {
    const elapsed = previousTime ? Math.min(time - previousTime, 50) : 0;
    previousTime = time;

    for (let index = packets.length - 1; index >= 0; index--) {
      const packet = packets[index];
      if (packet.state === "moving" || packet.state === "dropping" || packet.state === "burst") {
        packet.age += elapsed * speed;
      }
      if ((packet.state === "moving" || packet.state === "dropping") &&
          packet.age >= packet.duration) {
        packet.age = packet.duration;
        packet.x = packet.toX;
        if (packet.state === "dropping") {
          packet.state = "burst";
          packet.color = colors.drop;
          packet.age = 0;
          packet.duration = burstDuration;
        } else if (packet.kind === "data") {
          packets.splice(index, 1);
          if (packet.record.currentData === packet) {
            packet.record.currentData = null;
            packet.record.dataArrived = true;
            startAck(packet.record);
          }
        } else {
          packets.splice(index, 1);
          if (packet.record.ackPacket === packet) {
            packet.record.ackPacket = null;
          }
        }
      } else if (packet.state === "burst" && packet.age >= packet.duration) {
        packets.splice(index, 1);
        if (packet.kind === "data" && packet.record.currentData === packet) {
          packet.record.currentData = null;
        } else if (packet.kind === "ack" && packet.record.ackPacket === packet) {
          packet.record.ackPacket = null;
        }
      }
    }

    packetsBySequence.forEach(function (record) {
      startAck(record);
    });
    packetsBySequence.forEach(function (record, key) {
      if (record.complete && !record.currentData && !record.ackPacket && !record.ackRequested) {
        packetsBySequence.delete(key);
      }
    });

    drawFrame();
    window.requestAnimationFrame(animate);
  }

  function setSpeed(multiplier) {
    if (!Number.isFinite(multiplier) || multiplier < 0.5 || multiplier > 2) {
      throw new RangeError("Animation speed must be between 0.5x and 2x.");
    }
    speed = multiplier;
    if (speedControl) {
      speedControl.value = String(multiplier);
    }
    if (speedOutput) {
      speedOutput.textContent = multiplier + "×";
    }
  }

  function resize() {
    const shell = canvas.parentElement;
    if (!shell) {
      return;
    }

    const scale = Math.max(1, Math.floor(Math.min(
      shell.clientWidth / width,
      shell.clientHeight / height
    )));
    if (canvas.width !== width * scale || canvas.height !== height * scale) {
      canvas.width = width * scale;
      canvas.height = height * scale;
      context.imageSmoothingEnabled = false;
    }
    context.setTransform(scale, 0, 0, scale, 0, 0);
    drawFrame();
  }

  window.PacketViz = {
    setSpeed: setSpeed,
    handleEvent: handleEvent,
    resize: resize,
    getSpeed: function () {
      return speed;
    }
  };

  if (speedControl) {
    speedControl.addEventListener("input", function () {
      setSpeed(Number(speedControl.value));
    });
  }

  window.addEventListener("mock-event", function (event) {
    handleEvent(event.detail);
  });
  resize();
  window.requestAnimationFrame(animate);
}());
