# AetherTrack Pro X

AI Cricket Speed Radar Gun + 3D Ball Trajectory Intelligence Platform.

AetherTrack Pro X is a localhost-first cricket analytics stack for ball detection, tracking, bowling speed estimation, 3D trajectory reconstruction, event detection, and broadcast-style overlays.

## What Is Included

- Browser dashboard for desktop, tablet, and phone
- FastAPI backend with REST and WebSocket telemetry
- Multi-stage ball detector hooks: YOLO/ONNX, Hough circles, contours, temporal radius checks
- Kalman-based tracking and prediction
- Pitch calibration and pixel-to-world projection
- Physics simulation with gravity, drag, and Magnus force
- Radar/vision speed fusion model
- Delivery classification and event state machine
- CSV, JSON, and lightweight HTML report exports
- C++ core engine skeleton for high-FPS tracking, radar sync, and physics integration
- Smoke tests and install/deployment guides

The default runtime works without a trained model by using deterministic simulation and classical CV fallbacks. Drop trained YOLO/ONNX weights into `models/` and wire radar hardware in `radar/` for production capture.

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend_python.app.main:app --host 0.0.0.0 --port 8000 --reload
```

For the simulation dashboard without heavyweight AI packages, install `requirements-core.txt` instead.

Open:

- Desktop: http://localhost:8000
- Phone dashboard on same network: `http://<desktop-ip>:8000`

## Project Layout

```text
frontend/          Browser dashboard, controls, Three.js trajectory overlay
backend_python/    FastAPI orchestration, APIs, WebSockets, exports
backend_cpp/       C++ engine skeleton for low-latency processing
models/            Model weights and calibration artifacts
vision/            Detection, tracking, calibration
physics/           Ballistics and trajectory prediction
radar/             Radar fusion abstractions
analytics/         Events, metrics, delivery classification, exports
static/            Static runtime assets
templates/         Export report templates
logs/              Runtime logs
exports/           CSV, JSON, HTML reports
tests/             Unit tests
testing_scripts/   Smoke and validation scripts
```

## Modes

1. Desktop processing: FastAPI + AI/C++ engines run locally, browser displays UI.
2. Phone remote dashboard: phone browser connects to desktop backend.
3. Phone camera source: phone can stream camera metadata/frames over WebSocket hooks.
4. Light mobile-only demo: browser-side simulation and reduced analytics display.

## Production Notes

For accurate speed measurement, calibrate using known pitch points, set camera FPS/shutter, use a high-frame-rate camera where possible, and fuse radar velocity when available. Vision-only speed depends heavily on calibration quality and frame timing.
