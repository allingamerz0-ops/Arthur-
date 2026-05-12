import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.164.1/build/three.module.js";

const state = {
  sessionId: null,
  socket: null,
  videoSocket: null,
  latestFrame: null,
  cameraStream: null,
  lastFpsStamp: performance.now(),
  framesThisSecond: 0,
};

const el = {
  connection: document.getElementById("connectionState"),
  sessionId: document.getElementById("sessionId"),
  stateBadge: document.getElementById("stateBadge"),
  deliveryType: document.getElementById("deliveryType"),
  currentSpeed: document.getElementById("currentSpeed"),
  maxSpeed: document.getElementById("maxSpeed"),
  releaseSpeed: document.getElementById("releaseSpeed"),
  deviation: document.getElementById("deviation"),
  frameCounter: document.getElementById("frameCounter"),
  confidence: document.getElementById("confidence"),
  eventList: document.getElementById("eventList"),
  canvas: document.getElementById("videoCanvas"),
  video: document.getElementById("phoneVideo"),
  startBtn: document.getElementById("startBtn"),
  stopBtn: document.getElementById("stopBtn"),
  resetBtn: document.getElementById("resetBtn"),
  cameraBtn: document.getElementById("cameraBtn"),
  csvBtn: document.getElementById("csvBtn"),
  reportBtn: document.getElementById("reportBtn"),
  trajectory: document.getElementById("trajectory3d"),
};

const ctx = el.canvas.getContext("2d", { alpha: true });

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x070a0d);
const camera = new THREE.PerspectiveCamera(44, 1, 0.1, 120);
camera.position.set(0, -12, 8);
camera.lookAt(0, 10, 0);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
el.trajectory.appendChild(renderer.domElement);

const ambient = new THREE.AmbientLight(0xffffff, 0.65);
scene.add(ambient);
const key = new THREE.DirectionalLight(0xffffff, 1.1);
key.position.set(4, -6, 8);
scene.add(key);

const pitch = new THREE.Mesh(
  new THREE.BoxGeometry(3.05, 20.12, 0.035),
  new THREE.MeshStandardMaterial({ color: 0x2e7d4f, roughness: 0.85 })
);
pitch.position.set(0, 10.06, -0.02);
scene.add(pitch);

const creaseMat = new THREE.LineBasicMaterial({ color: 0xdde8ef, transparent: true, opacity: 0.8 });
for (const y of [0, 20.12, 17.5, 13.5, 8]) {
  const geometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-1.65, y, 0.03),
    new THREE.Vector3(1.65, y, 0.03),
  ]);
  scene.add(new THREE.Line(geometry, creaseMat));
}

const ballMesh = new THREE.Mesh(
  new THREE.SphereGeometry(0.14, 24, 24),
  new THREE.MeshStandardMaterial({ color: 0xff4b5c, emissive: 0x551018, roughness: 0.4 })
);
scene.add(ballMesh);

let observedLine = null;
let predictedLine = null;
let bounceMarker = null;

function resizeThree() {
  const rect = el.trajectory.getBoundingClientRect();
  const width = Math.max(240, rect.width);
  const height = Math.max(190, rect.height);
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
}

window.addEventListener("resize", resizeThree);
resizeThree();

async function ensureSession() {
  if (state.sessionId) return state.sessionId;
  const existing = await fetch("/api/sessions").then((r) => r.json());
  if (existing.length) {
    state.sessionId = existing[0].session_id;
  } else {
    const created = await fetch("/api/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then((r) => r.json());
    state.sessionId = created.session_id;
  }
  el.sessionId.textContent = state.sessionId;
  return state.sessionId;
}

async function startAnalysis() {
  const id = await ensureSession();
  await fetch(`/api/sessions/${id}/start`, { method: "POST" });
  connectAnalytics(id);
}

async function stopAnalysis() {
  if (!state.sessionId) return;
  await fetch(`/api/sessions/${state.sessionId}/stop`, { method: "POST" });
  state.socket?.close();
  setConnection(false);
}

async function resetAnalysis() {
  if (!state.sessionId) return;
  await fetch(`/api/sessions/${state.sessionId}/reset`, { method: "POST" });
  clearEvents();
}

function connectAnalytics(id) {
  state.socket?.close();
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  state.socket = new WebSocket(`${protocol}//${location.host}/ws/analytics/${id}`);
  state.socket.addEventListener("open", () => setConnection(true));
  state.socket.addEventListener("close", () => setConnection(false));
  state.socket.addEventListener("message", (event) => {
    const frame = JSON.parse(event.data);
    state.latestFrame = frame;
    renderFrame(frame);
  });
}

function setConnection(live) {
  el.connection.textContent = live ? "live" : "offline";
  el.connection.classList.toggle("live", live);
}

function renderFrame(frame) {
  const metrics = frame.metrics || {};
  el.stateBadge.textContent = frame.state;
  el.deliveryType.textContent = metrics.delivery_type || "unknown";
  el.currentSpeed.textContent = fixed(metrics.current_speed_kmh, 1);
  el.maxSpeed.textContent = fixed(metrics.max_speed_kmh, 1);
  el.releaseSpeed.textContent = fixed(metrics.release_speed_kmh, 1);
  el.deviation.textContent = fixed(metrics.deviation_m, 3);
  el.confidence.textContent = `${Math.round((metrics.vision_confidence || 0) * 100)}%`;

  state.framesThisSecond += 1;
  const now = performance.now();
  if (now - state.lastFpsStamp > 1000) {
    el.frameCounter.textContent = `${state.framesThisSecond} fps`;
    state.framesThisSecond = 0;
    state.lastFpsStamp = now;
  }

  for (const eventName of frame.events || []) addEvent(eventName, metrics.current_speed_kmh);
  drawVideoOverlay(frame);
  drawTrajectory(frame);
}

function fixed(value, digits) {
  return Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : (0).toFixed(digits);
}

function addEvent(name, speed) {
  const li = document.createElement("li");
  const label = document.createElement("span");
  const value = document.createElement("strong");
  label.textContent = name.replaceAll("_", " ");
  value.textContent = `${fixed(speed, 1)} km/h`;
  li.append(label, value);
  el.eventList.appendChild(li);
  while (el.eventList.children.length > 18) el.eventList.removeChild(el.eventList.firstChild);
}

function clearEvents() {
  el.eventList.replaceChildren();
}

function drawVideoOverlay(frame) {
  const width = el.canvas.width;
  const height = el.canvas.height;
  ctx.clearRect(0, 0, width, height);

  if (state.cameraStream && el.video.readyState >= 2) {
    ctx.drawImage(el.video, 0, 0, width, height);
  } else {
    drawSyntheticPitch(width, height);
  }

  const trajectory = frame.trajectory || [];
  ctx.lineWidth = 4;
  ctx.lineCap = "round";
  drawPath2d(trajectory.filter((p) => p.kind === "pre-bounce"), "#64d7ff");
  drawPath2d(trajectory.filter((p) => p.kind !== "pre-bounce"), "#ff5d6c");

  const ball = frame.ball?.position;
  if (ball) {
    const p = worldToCanvas(ball, width, height);
    ctx.beginPath();
    ctx.arc(p.x, p.y, 11, 0, Math.PI * 2);
    ctx.fillStyle = "#ff5d6c";
    ctx.shadowBlur = 18;
    ctx.shadowColor = "#ff5d6c";
    ctx.fill();
    ctx.shadowBlur = 0;
  }
}

function drawSyntheticPitch(width, height) {
  const grad = ctx.createLinearGradient(0, 0, width, height);
  grad.addColorStop(0, "#10202a");
  grad.addColorStop(0.48, "#1c5f46");
  grad.addColorStop(1, "#273239");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "rgba(244,248,251,0.28)";
  ctx.lineWidth = 2;
  for (const y of [0.15, 0.5, 0.85]) {
    ctx.beginPath();
    ctx.moveTo(width * 0.18, height * y);
    ctx.lineTo(width * 0.82, height * y);
    ctx.stroke();
  }
}

function drawPath2d(points, color) {
  if (points.length < 2) return;
  ctx.strokeStyle = color;
  ctx.beginPath();
  points.forEach((point, index) => {
    const p = worldToCanvas(point, el.canvas.width, el.canvas.height);
    if (index === 0) ctx.moveTo(p.x, p.y);
    else ctx.lineTo(p.x, p.y);
  });
  ctx.stroke();
}

function worldToCanvas(point, width, height) {
  return {
    x: width * 0.5 + point.x * width * 0.16,
    y: height * 0.88 - (point.y / 22.5) * height * 0.76 - point.z * height * 0.035,
  };
}

function drawTrajectory(frame) {
  const ball = frame.ball?.position;
  if (ball) ballMesh.position.set(ball.x, ball.y, ball.z);

  if (observedLine) scene.remove(observedLine);
  if (predictedLine) scene.remove(predictedLine);
  if (bounceMarker) scene.remove(bounceMarker);

  observedLine = makeLine(frame.trajectory || [], (p) => p.kind === "pre-bounce" ? 0x64d7ff : 0xff5d6c);
  predictedLine = makeLine(frame.predicted || [], () => 0xffd166);
  if (observedLine) scene.add(observedLine);
  if (predictedLine) scene.add(predictedLine);

  const bounce = frame.metrics?.bounce_point_m;
  if (bounce) {
    bounceMarker = new THREE.Mesh(
      new THREE.RingGeometry(0.22, 0.32, 32),
      new THREE.MeshBasicMaterial({ color: 0xffd166, side: THREE.DoubleSide })
    );
    bounceMarker.rotation.x = Math.PI / 2;
    bounceMarker.position.set(bounce.x, bounce.y, 0.04);
    scene.add(bounceMarker);
  }
}

function makeLine(points, colorForPoint) {
  if (points.length < 2) return null;
  const positions = [];
  const colors = [];
  for (const point of points) {
    positions.push(point.x, point.y, point.z);
    const color = new THREE.Color(colorForPoint(point));
    colors.push(color.r, color.g, color.b);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  const material = new THREE.LineBasicMaterial({ vertexColors: true, linewidth: 3 });
  return new THREE.Line(geometry, material);
}

function animate() {
  renderer.render(scene, camera);
  requestAnimationFrame(animate);
}
animate();

async function startPhoneCamera() {
  await ensureSession();
  if (!navigator.mediaDevices?.getUserMedia) return;
  state.cameraStream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } },
    audio: false,
  });
  el.video.srcObject = state.cameraStream;
  await el.video.play();
  connectVideoSocket();
  requestAnimationFrame(sendPhoneObservationLoop);
}

function connectVideoSocket() {
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  state.videoSocket?.close();
  state.videoSocket = new WebSocket(`${protocol}//${location.host}/ws/video/${state.sessionId}`);
  state.videoSocket.addEventListener("message", (event) => renderFrame(JSON.parse(event.data)));
}

let lastPhoneSend = 0;
function sendPhoneObservationLoop(now) {
  if (!state.cameraStream) return;
  if (state.videoSocket?.readyState === WebSocket.OPEN && now - lastPhoneSend > 100) {
    lastPhoneSend = now;
    const detection = detectBrightBallFromVideo();
    if (detection) {
      state.videoSocket.send(JSON.stringify({
        frame_index: Math.round(now),
        timestamp: Date.now() / 1000,
        center_x: detection.x,
        center_y: detection.y,
        radius: detection.r,
        confidence: detection.confidence,
        source: "phone-browser",
      }));
    }
  }
  requestAnimationFrame(sendPhoneObservationLoop);
}

function detectBrightBallFromVideo() {
  if (el.video.readyState < 2) return null;
  const sampleW = 240;
  const sampleH = 135;
  const off = document.createElement("canvas");
  off.width = sampleW;
  off.height = sampleH;
  const offCtx = off.getContext("2d", { willReadFrequently: true });
  offCtx.drawImage(el.video, 0, 0, sampleW, sampleH);
  const img = offCtx.getImageData(0, 0, sampleW, sampleH).data;
  let sx = 0, sy = 0, count = 0;
  for (let y = 0; y < sampleH; y += 2) {
    for (let x = 0; x < sampleW; x += 2) {
      const i = (y * sampleW + x) * 4;
      const r = img[i], g = img[i + 1], b = img[i + 2];
      if (r > 145 && g > 70 && b < 120 && r > g * 1.25) {
        sx += x;
        sy += y;
        count += 1;
      }
    }
  }
  if (count < 3) return null;
  return {
    x: (sx / count) * (1280 / sampleW),
    y: (sy / count) * (720 / sampleH),
    r: Math.max(4, Math.sqrt(count)),
    confidence: Math.min(0.9, 0.35 + count / 80),
  };
}

function exportFile(kind) {
  if (!state.sessionId) return;
  location.href = `/api/sessions/${state.sessionId}/export/${kind}`;
}

el.startBtn.addEventListener("click", startAnalysis);
el.stopBtn.addEventListener("click", stopAnalysis);
el.resetBtn.addEventListener("click", resetAnalysis);
el.cameraBtn.addEventListener("click", startPhoneCamera);
el.csvBtn.addEventListener("click", () => exportFile("csv"));
el.reportBtn.addEventListener("click", () => exportFile("html"));

ensureSession().then(() => drawVideoOverlay({ trajectory: [] }));

