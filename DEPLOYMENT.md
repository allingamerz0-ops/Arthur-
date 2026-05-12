# Deployment Guide

## Local Broadcast Setup

1. Connect camera and optional radar device to the desktop.
2. Start the backend on all interfaces:

   ```powershell
   uvicorn backend_python.app.main:app --host 0.0.0.0 --port 8000
   ```

3. Open `http://localhost:8000` on desktop.
4. On phones/tablets connected to the same network, open `http://<desktop-ip>:8000`.

## Recommended Production Hardware

- 1080p or better high-FPS camera, preferably 60-240 FPS
- Fixed tripod or broadcast camera mount
- Radar module with timestamped radial velocity
- GPU for YOLO/ONNX inference
- Even lighting and uncluttered pitch background

## Calibration Checklist

- Mark pitch corners and stump line points.
- Confirm pitch length is 20.12 m.
- Record true camera FPS and frame timestamps.
- Validate bounce point against visible pitch markings.
- Compare release speed with radar where available.

## Accuracy Targets

With calibrated camera and radar fusion, target speed error is 2-3 km/h. Vision-only mode can be useful for coaching and demos, but should be treated as lower confidence unless frame timing and homography are controlled.

