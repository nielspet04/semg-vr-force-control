const byId = (id) => document.getElementById(id);
const replay = { info: null, elapsed: 0, anchor: null, pending: false, next: 0, version: 0, points: [], grip: 0 };
const band = {
  connected: false, busy: false, rows: [], timer: null,
  activityLevel: 0, grip: 0, rms: null, rest: null, squeeze: null, plotMax: 100,
};
const theme = getComputedStyle(document.documentElement);
const color = (name) => theme.getPropertyValue(name).trim();
const palette = {
  grid: color("--rule"), muted: color("--muted"), emg: color("--signal"),
  prediction: color("--prediction"), reference: color("--reference"),
  cursor: color("--cursor"), window: color("--surface"), paper: color("--paper"),
  replayGrip: color("--prediction-ink"), liveGrip: color("--signal-ink"),
  sensorPad: color("--sensor-pad"),
};
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let mode = "replay";
let referenceVisible = false;

async function request(path, data) {
  const options = data === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The demo server did not respond.");
  return payload;
}

function status(message, state = "waiting") {
  const label = byId("status");
  if (label.textContent !== message) label.textContent = message;
  label.dataset.state = state;
}

function showError(message = "") {
  const label = byId("error");
  label.textContent = message;
  label.hidden = !message;
}

function syncReplayControls() {
  const running = replay.anchor !== null;
  const finished = replay.info && replay.elapsed >= replay.info.duration_s;
  byId("play").textContent = running ? "Pause" : finished ? "Play again" : "Play replay";
  byId("play").disabled = !replay.info || (finished && replay.pending);
  byId("restart").disabled = !replay.info;
  byId("reveal").disabled = !replay.points.length;
  byId("reveal").textContent = referenceVisible ? "Hide reference" : "Reveal reference";
  byId("reveal").setAttribute("aria-pressed", String(referenceVisible));
  byId("reference-key").hidden = !referenceVisible;
  const referenceValue = byId("reference-value");
  referenceValue.hidden = !referenceVisible;
  if (referenceVisible) referenceValue.textContent = `Ref ${replay.points.at(-1).reference.toFixed(1)} N`;
}

function pauseReplay() {
  replay.anchor = null;
  syncReplayControls();
}

function playReplay() {
  if (!replay.info) return;
  if (replay.elapsed >= replay.info.duration_s) resetReplay();
  showError();
  replay.anchor = performance.now() - replay.elapsed * 1000;
  status("Synthetic replay running", "active");
  syncReplayControls();
}

function resetReplay() {
  replay.version += 1;
  replay.anchor = null;
  replay.pending = false;
  replay.elapsed = 0;
  replay.next = 0;
  replay.points = [];
  replay.grip = 0;
  referenceVisible = false;
  byId("force-value").textContent = "—";
  syncReplayControls();
}

async function predictDueWindows() {
  if (replay.pending) return;
  const { window_ends_s: times, batch_windows: batch } = replay.info;
  const start = replay.next;
  const count = Math.min(batch, times.length - start);
  if (count === 0 || times[start + count - 1] > replay.elapsed) return;

  replay.pending = true;
  const version = replay.version;
  try {
    const result = await request("/api/predict", { start, count });
    if (replay.version !== version) return;
    for (let index = 0; index < count; index += 1) {
      replay.points.push({
        time: result.time_s[index], prediction: result.estimate_n[index],
        reference: result.reference_n[index],
      });
    }
    replay.next += count;
    byId("force-value").textContent = replay.points.at(-1).prediction.toFixed(1);
  } catch (error) {
    if (replay.version !== version || mode !== "replay") return;
    pauseReplay();
    status("Prediction interrupted", "warning");
    showError(error.message);
  } finally {
    if (replay.version === version) {
      replay.pending = false;
      syncReplayControls();
    }
  }
}

function syncBandControls() {
  byId("connect").disabled = band.connected || band.busy;
  byId("disconnect").disabled = !band.connected || band.busy;
  byId("replay-mode").disabled = band.busy;
  byId("band-mode").disabled = band.busy;
  byId("set-rest").disabled = !band.connected || band.busy || band.rms === null;
  byId("set-squeeze").disabled = byId("set-rest").disabled || band.rest === null;
}

function channelRms(rows) {
  return Array.from({ length: 8 }, (_, channel) => {
    const mean = rows.reduce((sum, row) => sum + row.values[channel], 0) / rows.length;
    return Math.sqrt(rows.reduce((sum, row) => sum + (row.values[channel] - mean) ** 2, 0) / rows.length);
  });
}

function livePlotRange() {
  return Number(byId("band-range").value) || band.plotMax;
}

function showLivePlotRange() {
  byId("band-scale").textContent = `Centered voltage · ±${livePlotRange()} µV per channel`;
}

function showActivity() {
  const end = band.rows.at(-1)?.time;
  const recent = band.rows.filter((row) => row.time > end - 0.2);
  const channels = recent.length >= 75 ? channelRms(recent) : null;
  band.rms = channels && Math.sqrt(channels.reduce((sum, rms) => sum + rms ** 2, 0) / 8);
  band.activityLevel = 0;
  if (band.rms !== null && band.squeeze !== null) {
    const fraction = (band.rms - band.rest) / (band.squeeze - band.rest);
    band.activityLevel = Math.max(0, Math.min(1, fraction));
  }
  byId("activity-value").textContent = band.rms?.toFixed(1) ?? "—";
  byId("activity-fill").style.width = `${100 * band.activityLevel}%`;
  showLivePlotRange();
  syncBandControls();
}

function setRest() {
  if (band.rms === null) return;
  band.rest = band.rms;
  band.squeeze = null;
  band.plotMax = 100;
  byId("band-reference").textContent = "Rest set. Hold a steady squeeze and select Set squeeze.";
  showActivity();
}

function setSqueeze() {
  if (band.rms === null || band.rest === null) return;
  if (band.rms - band.rest < Math.max(0.1, 0.15 * band.rest)) {
    byId("band-reference").textContent = "Squeeze was too close to rest. Hold a steady squeeze and try again.";
    return;
  }
  const end = band.rows.at(-1).time;
  const recent = band.rows.filter((row) => row.time > end - 0.2);
  const peakRms = Math.max(...channelRms(recent));
  band.squeeze = band.rms;
  band.plotMax = Math.max(10, Math.ceil(peakRms * 4 / 10) * 10);
  byId("band-reference").textContent = "Activity bar runs from rest to your reference squeeze.";
  showActivity();
}

async function pollBand() {
  if (!band.connected) return;
  try {
    const data = await request("/api/band");
    if (!band.connected) return;
    if (data.stale) {
      band.rows = [];
      status("Band signal unavailable", "warning");
    } else if (data.time_s.length) {
      const end = data.time_s.at(-1);
      band.rows = band.rows.filter((row) => row.time >= end - 3.2);
      for (let index = 0; index < data.time_s.length; index += 1) {
        const time = data.time_s[index];
        if (time >= end - 3.2) band.rows.push({ time, values: data.emg_uv[index] });
      }
      status("Live MindRove signal", "active");
    }
    showActivity();
  } catch (error) {
    if (!band.connected) return;
    await disconnectBand();
    status("Band connection interrupted", "warning");
    showError(error.message);
  } finally {
    if (band.connected) band.timer = window.setTimeout(pollBand, 100);
  }
}

async function connectBand() {
  showError();
  band.busy = true;
  status("Connecting to MindRove");
  syncBandControls();
  try {
    await request("/api/band/connect", {});
    band.connected = true;
    status("Waiting for band samples");
    void pollBand();
  } catch (error) {
    status("Band unavailable", "warning");
    showError(`${error.message} Check the band’s Wi-Fi connection and try again.`);
  } finally {
    band.busy = false;
    syncBandControls();
  }
}

async function disconnectBand() {
  if (!band.connected) return;
  band.connected = false;
  band.busy = true;
  band.rows = [];
  band.rest = null;
  band.squeeze = null;
  band.plotMax = 100;
  byId("band-reference").textContent = "Relax your hand and select Set rest.";
  window.clearTimeout(band.timer);
  showActivity();
  syncBandControls();
  try {
    await request("/api/band/disconnect", {});
  } catch (error) {
    showError(error.message);
  } finally {
    band.busy = false;
    if (mode === "live") status("Band disconnected");
    syncBandControls();
  }
}

function selectMode(next) {
  if (mode === next || band.busy) return;
  mode = next;
  showError();
  pauseReplay();
  if (mode === "replay") void disconnectBand();
  byId("replay").hidden = mode !== "replay";
  byId("live").hidden = mode !== "live";
  byId("replay-mode").setAttribute("aria-pressed", String(mode === "replay"));
  byId("band-mode").setAttribute("aria-pressed", String(mode === "live"));
  status(mode === "replay" ? "Synthetic replay ready" : "Band disconnected");
}

function chart(id) {
  const canvas = byId(id);
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const ratio = window.devicePixelRatio || 1;
  if (!width || !height) return null;
  const pixelWidth = Math.round(width * ratio);
  const pixelHeight = Math.round(height * ratio);
  if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
    canvas.width = pixelWidth;
    canvas.height = pixelHeight;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  ctx.font = `12px ${theme.fontFamily}`;
  ctx.fillStyle = palette.muted;
  return { ctx, width, height };
}

function drawGrip(id, state, target, elapsed, ink) {
  const surface = chart(id);
  if (!surface) return;
  const { ctx, width, height } = surface;
  const amount = Math.max(0, Math.min(1, target));
  const easing = reducedMotion.matches ? 1 : 1 - Math.exp(-elapsed / 110);
  state.grip += (amount - state.grip) * easing;
  const grip = state.grip;
  const scale = Math.min(width, height) / 168;
  ctx.translate((width - 184 * scale) / 2, (height - 168 * scale) / 2);
  ctx.scale(scale, scale);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.lineWidth = 2.3;
  // The palm sits behind the sensor. The fingers and thumb wrap over its front.
  ctx.strokeStyle = ink;
  ctx.fillStyle = palette.paper;
  ctx.beginPath();
  ctx.moveTo(98, 148);
  ctx.bezierCurveTo(85, 137, 64, 142, 52, 127);
  ctx.bezierCurveTo(42, 116, 40, 103, 43, 88);
  ctx.bezierCurveTo(44, 76, 54, 65, 67, 65);
  ctx.bezierCurveTo(86, 66, 96, 48, 114, 51);
  ctx.bezierCurveTo(128, 53, 125 - 6 * grip, 76, 124 - 4 * grip, 88);
  ctx.bezierCurveTo(121 - 3 * grip, 109, 136, 127, 149, 139);
  ctx.quadraticCurveTo(133, 156, 112, 162);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  drawDynamometer(ctx);
  drawGripFingers(ctx, grip, ink);
}

function drawDynamometer(ctx) {
  ctx.fillStyle = palette.sensorPad;
  ctx.strokeStyle = palette.liveGrip;
  ctx.lineWidth = 1.25;
  ctx.beginPath();
  ctx.roundRect(61, 54, 12, 72, 4);
  ctx.roundRect(103, 54, 12, 72, 4);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = palette.emg;
  ctx.beginPath();
  ctx.roundRect(66, 11, 45, 133, 5);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = palette.liveGrip;
  ctx.beginPath();
  ctx.roundRect(71, 18, 35, 28, 2);
  ctx.fill();
  ctx.fillStyle = palette.paper;
  ctx.font = 'bold 7px "Helvetica Neue", sans-serif';
  ctx.textAlign = "center";
  ctx.fillText("GDX-HD", 88.5, 29);
  ctx.fillStyle = palette.sensorPad;
  ctx.beginPath();
  ctx.arc(88.5, 38, 2.5, 0, 2 * Math.PI);
  ctx.fill();
}

const gripFingers = [
  { y: 66, base: 52, resting: 68, reach: 30, width: 7 },
  { y: 83, base: 48, resting: 70, reach: 30, width: 7.5 },
  { y: 101, base: 49, resting: 68, reach: 28, width: 7 },
  { y: 117, base: 53, resting: 65, reach: 25, width: 6 },
];

function drawGripFingers(ctx, grip, ink) {
  ctx.fillStyle = palette.paper;
  ctx.strokeStyle = ink;
  ctx.lineWidth = 2;
  for (const { y, base, resting, reach, width } of gripFingers) {
    const tip = resting + reach * grip;
    const curl = grip * 4;
    ctx.beginPath();
    ctx.moveTo(base, y + width - 2);
    ctx.bezierCurveTo(base - 8, y + 1, base - 4, y - width, base + 3, y - width);
    ctx.bezierCurveTo(base + 13, y - width - curl, tip - 5, y - width - curl, tip, y - width / 2);
    ctx.bezierCurveTo(tip + 7, y - 2, tip + 6, y + width, tip - 1, y + width);
    ctx.quadraticCurveTo(base + 9, y + width + 2, base, y + width - 2);
    ctx.fill();
    ctx.stroke();
  }

  const thumb = 115 - 16 * grip;
  ctx.beginPath();
  ctx.moveTo(120, 95);
  ctx.bezierCurveTo(122, 82, 119, 73, thumb + 4, 69);
  ctx.bezierCurveTo(thumb - 7, 67, thumb - 8, 58, thumb, 54);
  ctx.bezierCurveTo(thumb + 8, 49, 124, 54, 129, 63);
  ctx.bezierCurveTo(135, 73, 133, 86, 128, 95);
  ctx.fill();
  ctx.stroke();
}

function line(ctx, x1, y1, x2, y2, color) {
  ctx.strokeStyle = color;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

function drawLiveEmg() {
  const surface = chart("live-emg");
  if (!surface) return;
  const { ctx, width, height } = surface;
  const left = 43;
  const right = width - 8;
  const top = 4;
  const bottom = height - 23;
  if (right <= left || bottom <= top) return;

  const lane = (bottom - top) / 8;
  const end = band.rows.at(-1)?.time ?? 0;
  const start = end - 2;
  const rows = band.rows.filter((row) => row.time >= start);
  const x = (time) => left + (time - start) * (right - left) / 2;
  const scale = 0.43 * lane / livePlotRange();

  ctx.fillStyle = palette.window;
  for (let channel = 0; channel < 8; channel += 2) {
    ctx.fillRect(left, top + channel * lane, right - left, lane);
  }
  ctx.fillStyle = palette.muted;
  for (let tick = 0; tick <= 4; tick += 1) {
    const position = x(start + tick * 0.5);
    line(ctx, position, top, position, bottom, palette.grid);
    ctx.textAlign = tick === 0 ? "left" : tick === 4 ? "right" : "center";
    ctx.fillText(tick === 4 ? "Now" : `−${2 - tick * 0.5} s`, position, height - 5);
  }
  ctx.textAlign = "left";
  for (let channel = 0; channel < 8; channel += 1) {
    const center = top + (channel + 0.5) * lane;
    line(ctx, left, center, right, center, palette.grid);
    ctx.fillText(`CH ${channel + 1}`, 0, center + 4);
    if (!rows.length) continue;

    const mean = rows.reduce((sum, row) => sum + row.values[channel], 0) / rows.length;
    ctx.save();
    ctx.beginPath();
    ctx.rect(left, center - 0.46 * lane, right - left, 0.92 * lane);
    ctx.clip();
    ctx.strokeStyle = palette.liveGrip;
    ctx.beginPath();
    let last = -Infinity;
    for (const { time, values } of rows) {
      const y = center - (values[channel] - mean) * scale;
      if (time - last > 0.065) ctx.moveTo(x(time), y);
      else ctx.lineTo(x(time), y);
      last = time;
    }
    ctx.stroke();
    ctx.restore();
  }
}

function drawEmg(id, end, rows, highlight) {
  const surface = chart(id);
  if (!surface) return;
  const { ctx, width, height } = surface;
  const left = 37;
  const right = width - 6;
  const bottom = height - 23;
  const lane = (bottom - 4) / 8;
  const x = (time) => right - (end - time) * (right - left) / 3;
  const stride = Math.max(1, Math.floor(rows.length / (2 * (right - left))));

  if (highlight && rows.length) {
    const start = x(Math.max(0, end - 0.2));
    ctx.fillStyle = palette.window;
    ctx.fillRect(start, 4, right - start, bottom - 4);
    ctx.fillStyle = palette.muted;
  }
  for (let channel = 0; channel < 8; channel += 1) {
    const center = 4 + (channel + 0.5) * lane;
    line(ctx, left, center, right, center, palette.grid);
    ctx.fillText(`CH ${channel + 1}`, 0, center + 4);
    if (!rows.length) continue;

    let min = Infinity;
    let max = -Infinity;
    for (const row of rows) {
      const value = row.values[channel];
      min = Math.min(min, value);
      max = Math.max(max, value);
    }
    const mid = (min + max) / 2;
    const scale = 0.8 * lane / (max - min || 1);
    ctx.strokeStyle = palette.emg;
    ctx.beginPath();
    let last = -Infinity;
    for (let i = 0; i < rows.length; i += stride) {
      const { time, values } = rows[i];
      const y = center - (values[channel] - mid) * scale;
      if (time - last > 0.065) ctx.moveTo(x(time), y);
      else ctx.lineTo(x(time), y);
      last = time;
    }
    ctx.stroke();
  }
  ctx.textAlign = "left";
  ctx.fillText("3 s ago", left, height - 5);
  ctx.textAlign = "right";
  ctx.fillText(highlight ? "200 ms window" : "Latest samples", right, height - 5);
  ctx.textAlign = "left";
}

function drawForce() {
  const surface = chart("force-plot");
  if (!surface) return;
  const { ctx, width, height } = surface;
  const left = 42;
  const right = width - 10;
  const top = 13;
  const bottom = height - 25;
  const duration = replay.info?.duration_s || 20;
  const forceScale = replay.info?.reference_n || 200;
  const lower = Math.min(0, ...replay.points.map((point) => point.prediction));
  const upper = Math.max(forceScale, ...replay.points.map((point) => point.prediction));
  const step = forceScale / 4;
  const min = Math.floor(lower / step) * step;
  const max = Math.ceil(upper / step) * step;
  const x = (time) => left + time * (right - left) / duration;
  const y = (force) => bottom - (force - min) * (bottom - top) / (max - min);
  ctx.textAlign = "right";
  for (let tick = min; tick <= max; tick += step) {
    line(ctx, left, y(tick), right, y(tick), palette.grid);
    ctx.fillText(tick.toFixed(0), left - 7, y(tick) + 4);
  }
  ctx.textAlign = "center";
  for (let time = 0; time <= duration; time += 5) {
    ctx.fillText(`${time} s`, Math.min(right - 10, x(time)), height - 4);
  }
  line(ctx, x(replay.elapsed), top, x(replay.elapsed), bottom, palette.cursor);
  drawForceSeries(ctx, x, y, "prediction", palette.prediction, []);
  if (referenceVisible) drawForceSeries(ctx, x, y, "reference", palette.reference, [5, 5]);
}

function drawForceSeries(ctx, x, y, key, color, dash) {
  ctx.setLineDash(dash);
  ctx.lineWidth = 2.5;
  ctx.strokeStyle = color;
  ctx.beginPath();
  let last = -Infinity;
  for (const point of replay.points) {
    const draw = point.time - last > 0.16 ? "moveTo" : "lineTo";
    ctx[draw](x(point.time), y(point[key]));
    last = point.time;
  }
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.lineWidth = 1;
}

let lastDraw = 0;
function frame(now) {
  window.requestAnimationFrame(frame);
  const elapsed = now - lastDraw;
  if (elapsed < 32) return;
  lastDraw = now;
  if (mode === "live") {
    drawLiveEmg();
    drawGrip("band-grip", band, band.activityLevel, elapsed, palette.liveGrip);
    return;
  }
  const info = replay.info;
  let rows = [];
  if (info) {
    if (replay.anchor !== null) {
      replay.elapsed = Math.min(info.duration_s, (now - replay.anchor) / 1000);
      void predictDueWindows();
      if (replay.elapsed >= info.duration_s && replay.next === info.window_ends_s.length) {
        pauseReplay();
        status("Replay complete");
      }
    }
    const first = Math.max(0, Math.ceil((replay.elapsed - 3) * info.rate_hz));
    const last = Math.min(info.raw_emg.length, Math.floor(replay.elapsed * info.rate_hz) + 1);
    if (replay.elapsed > 0) {
      rows = info.raw_emg.slice(first, last).map((values, i) => ({
        time: (i + first) / info.rate_hz, values,
      }));
    }
  }
  drawEmg("replay-emg", replay.elapsed, rows, true);
  drawForce();
  const estimate = replay.points.at(-1)?.prediction || 0;
  const gripLevel = info ? estimate / info.reference_n : 0;
  drawGrip("replay-grip", replay, gripLevel, elapsed, palette.replayGrip);
  byId("replay-clock").textContent = `${replay.elapsed.toFixed(1)} s`;
}

byId("play").addEventListener("click", () => {
  if (replay.anchor === null) playReplay();
  else {
    pauseReplay();
    status("Replay paused");
  }
});
byId("restart").addEventListener("click", () => { resetReplay(); playReplay(); });
byId("reveal").addEventListener("click", () => {
  referenceVisible = !referenceVisible;
  syncReplayControls();
});
byId("replay-mode").addEventListener("click", () => selectMode("replay"));
byId("band-mode").addEventListener("click", () => selectMode("live"));
byId("connect").addEventListener("click", connectBand);
byId("disconnect").addEventListener("click", disconnectBand);
byId("set-rest").addEventListener("click", setRest);
byId("set-squeeze").addEventListener("click", setSqueeze);
byId("band-range").addEventListener("change", showLivePlotRange);
byId("fullscreen").addEventListener("click", async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch (error) {
    showError(error.message);
  }
});
document.addEventListener("fullscreenchange", () => {
  byId("fullscreen").textContent = document.fullscreenElement ? "Exit full screen" : "Full screen";
});
window.addEventListener("pagehide", () => {
  if (band.connected || band.busy) {
    navigator.sendBeacon("/api/band/disconnect", new Blob(["{}"], { type: "application/json" }));
  }
});
if (new URLSearchParams(window.location.search).get("view") === "live") selectMode("live");

request("/api/replay").then((info) => {
  replay.info = info;
  byId("calibration-fit").textContent = `Paired synthetic EMG and force · ${info.training_windows} training windows · ${info.validation_windows} validation windows`;
  if (mode === "replay") status("Synthetic replay ready");
  syncReplayControls();
}).catch((error) => {
  status("Replay unavailable", "warning");
  showError(error.message);
});
window.requestAnimationFrame(frame);
