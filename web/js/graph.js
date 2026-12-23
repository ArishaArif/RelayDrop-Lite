(function () {
  "use strict";

  const canvas = document.getElementById("graph-canvas");
  if (!canvas) {
    return;
  }

  const context = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  const style = getComputedStyle(document.documentElement);
  const colors = {
    ink: style.getPropertyValue("--ink").trim(),
    muted: style.getPropertyValue("--muted").trim(),
    grid: style.getPropertyValue("--border").trim(),
    cwnd: style.getPropertyValue("--blue").trim(),
    ssthresh: style.getPropertyValue("--orange").trim()
  };
  const chart = {
    left: 62,
    right: width - 16,
    top: 16,
    bottom: height - 42
  };
  const samples = [];
  const valueLabels = document.querySelectorAll(".graph-values strong");
  let transferId = null;
  let latestTime = 0;

  function niceStep(range, targetTicks) {
    const rawStep = range / targetTicks;
    const magnitude = Math.pow(10, Math.floor(Math.log10(rawStep)));
    const normalized = rawStep / magnitude;
    const factor = normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10;
    return factor * magnitude;
  }

  function formatTick(value, step) {
    const decimals = Math.max(0, -Math.floor(Math.log10(step)));
    return value.toFixed(decimals);
  }

  function drawAxes(xStart, xEnd, yMax) {
    const plotWidth = chart.right - chart.left;
    const plotHeight = chart.bottom - chart.top;
    const xStep = niceStep(xEnd - xStart, 5);
    const yStep = niceStep(yMax, 4);

    context.font = "9px 'Courier New', monospace";
    context.textAlign = "right";
    context.textBaseline = "middle";
    context.fillStyle = colors.muted;
    context.strokeStyle = colors.grid;
    context.lineWidth = 1;
    context.setLineDash([]);

    for (let value = 0; value <= yMax + yStep * 0.01; value += yStep) {
      const y = chart.bottom - (value / yMax) * plotHeight;
      context.beginPath();
      context.moveTo(chart.left, y);
      context.lineTo(chart.right, y);
      context.stroke();
      context.fillText(formatTick(value, yStep), chart.left - 7, y);
    }

    context.textAlign = "center";
    context.textBaseline = "top";
    const firstTick = Math.ceil(xStart / xStep) * xStep;
    for (let value = firstTick; value <= xEnd + xStep * 0.01; value += xStep) {
      const x = chart.left + ((value - xStart) / (xEnd - xStart)) * plotWidth;
      context.beginPath();
      context.moveTo(x, chart.top);
      context.lineTo(x, chart.bottom);
      context.stroke();
      context.fillText(formatTick(value, xStep), x, chart.bottom + 5);
    }

    context.strokeStyle = colors.ink;
    context.lineWidth = 1.5;
    context.beginPath();
    context.moveTo(chart.left, chart.top);
    context.lineTo(chart.left, chart.bottom);
    context.lineTo(chart.right, chart.bottom);
    context.stroke();

    context.fillStyle = colors.ink;
    context.font = "bold 9px 'Courier New', monospace";
    context.textBaseline = "middle";
    context.save();
    context.translate(13, (chart.top + chart.bottom) / 2);
    context.rotate(-Math.PI / 2);
    context.textAlign = "center";
    context.fillText("Window (packets)", 0, 0);
    context.restore();

    context.textAlign = "center";
    context.textBaseline = "bottom";
    context.fillText("Time (seconds)", (chart.left + chart.right) / 2, height - 2);
  }

  function drawSeries(xStart, xEnd, yMax) {
    const plotWidth = chart.right - chart.left;
    const plotHeight = chart.bottom - chart.top;
    let anchorIndex = -1;
    for (let index = 0; index < samples.length; index++) {
      if (samples[index].t <= xStart) {
        anchorIndex = index;
      } else {
        break;
      }
    }

    const visibleSamples = [];
    if (anchorIndex >= 0) {
      visibleSamples.push(Object.assign({}, samples[anchorIndex], { t: xStart }));
    }
    for (let index = anchorIndex + 1; index < samples.length; index++) {
      if (samples[index].t <= xEnd) {
        visibleSamples.push(samples[index]);
      }
    }
    if (visibleSamples.length > 0 && visibleSamples[visibleSamples.length - 1].t < xEnd) {
      visibleSamples.push(Object.assign({}, visibleSamples[visibleSamples.length - 1], { t: xEnd }));
    }
    if (visibleSamples.length === 0) {
      return;
    }

    const pointX = function (time) {
      return chart.left + ((time - xStart) / (xEnd - xStart)) * plotWidth;
    };
    const pointY = function (value) {
      return chart.bottom - (value / yMax) * plotHeight;
    };

    context.lineWidth = 2;
    context.lineJoin = "round";
    context.lineCap = "round";
    context.strokeStyle = colors.ssthresh;
    context.setLineDash([6, 4]);
    context.beginPath();
    context.moveTo(pointX(visibleSamples[0].t), pointY(visibleSamples[0].ssthresh));
    for (let index = 1; index < visibleSamples.length; index++) {
      const previous = visibleSamples[index - 1];
      const current = visibleSamples[index];
      context.lineTo(pointX(current.t), pointY(previous.ssthresh));
      context.lineTo(pointX(current.t), pointY(current.ssthresh));
    }
    context.stroke();

    context.strokeStyle = colors.cwnd;
    context.setLineDash([]);
    context.beginPath();
    context.moveTo(pointX(visibleSamples[0].t), pointY(visibleSamples[0].cwnd));
    for (let index = 1; index < visibleSamples.length; index++) {
      context.lineTo(pointX(visibleSamples[index].t), pointY(visibleSamples[index].cwnd));
    }
    context.stroke();

    context.fillStyle = colors.cwnd;
    samples.forEach(function (sample) {
      if (sample.t >= xStart && sample.t <= xEnd) {
        context.fillRect(Math.round(pointX(sample.t)) - 2, Math.round(pointY(sample.cwnd)) - 2, 4, 4);
      }
    });
    context.setLineDash([]);
  }

  function draw() {
    context.clearRect(0, 0, width, height);
    const lastSample = samples[samples.length - 1];
    if (!lastSample) {
      drawAxes(0, 30, 16);
      context.fillStyle = colors.muted;
      context.font = "10px 'Courier New', monospace";
      context.textAlign = "center";
      context.textBaseline = "middle";
      context.fillText("Waiting for congestion events...", width / 2, height / 2);
      return;
    }

    const xEnd = Math.max(latestTime, 1);
    const xStart = Math.max(0, xEnd - 30);
    const maxValue = Math.max.apply(null, samples.map(function (sample) {
      return Math.max(sample.cwnd, sample.ssthresh);
    }));
    const yStep = niceStep(Math.max(maxValue * 1.15, 1), 4);
    const yMax = Math.ceil((maxValue * 1.15) / yStep) * yStep || 1;

    drawAxes(xStart, xEnd, yMax);
    drawSeries(xStart, xEnd, yMax);

    if (valueLabels.length >= 2) {
      valueLabels[0].textContent = String(lastSample.cwnd);
      valueLabels[1].textContent = String(lastSample.ssthresh);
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
    }
    context.setTransform(scale, 0, 0, scale, 0, 0);
    draw();
  }

  function reset(nextTransferId) {
    transferId = nextTransferId;
    samples.length = 0;
    latestTime = 0;
    if (valueLabels.length >= 2) {
      valueLabels[0].textContent = "--";
      valueLabels[1].textContent = "--";
    }
  }

  function advanceTime(time) {
    latestTime = Math.max(latestTime, time);
    const cutoff = latestTime - 30;
    while (samples.length > 1 && samples[1].t < cutoff) {
      samples.shift();
    }
  }

  function handleEvent(event) {
    if (!event || typeof event.type !== "string") {
      return false;
    }

    if (event.type === "transfer_start") {
      if (typeof event.transfer_id !== "string") {
        console.error("Congestion graph received a transfer_start without transfer_id.", event);
        return false;
      }
      reset(event.transfer_id);
      if (Number.isFinite(event.t) && event.t >= 0) {
        latestTime = event.t;
      }
      draw();
      return true;
    }

    if (event.type !== "cwnd") {
      if (typeof event.transfer_id !== "string" ||
          !Number.isFinite(event.t) ||
          event.t < 0 ||
          (transferId !== null && transferId !== event.transfer_id)) {
        return false;
      }
      if (transferId === null) {
        transferId = event.transfer_id;
      }
      advanceTime(event.t);
      draw();
      return true;
    }

    if (typeof event.transfer_id !== "string" ||
        !Number.isFinite(event.t) ||
        !Number.isFinite(event.cwnd) ||
        !Number.isFinite(event.ssthresh) ||
        event.t < 0 ||
        event.cwnd < 0 ||
        event.ssthresh < 0) {
      console.error("Congestion graph received an invalid cwnd event.", event);
      return false;
    }

    if (transferId !== event.transfer_id) {
      reset(event.transfer_id);
    }

    const sample = {
      t: event.t,
      cwnd: event.cwnd,
      ssthresh: event.ssthresh
    };
    const insertAt = samples.findIndex(function (existing) {
      return existing.t > sample.t;
    });
    if (insertAt === -1) {
      samples.push(sample);
    } else {
      samples.splice(insertAt, 0, sample);
    }

    advanceTime(sample.t);
    draw();
    return true;
  }

  window.CwndGraph = {
    handleEvent: handleEvent,
    resize: resize
  };

  window.addEventListener("mock-event", function (event) {
    handleEvent(event.detail);
  });
  reset(null);
  resize();
}());
