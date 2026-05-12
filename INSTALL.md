# Install Guide

## Requirements

- Python 3.10+
- Optional: CMake 3.20+ and a C++17 compiler
- Optional GPU inference: CUDA, TensorRT, ONNX Runtime GPU

## Python Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend_python.app.main:app --host 0.0.0.0 --port 8000 --reload
```

For a fast local simulation/dashboard install:

```powershell
pip install -r requirements-core.txt
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend_python.app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Optional C++ Engine

```powershell
cmake -S backend_cpp -B backend_cpp/build
cmake --build backend_cpp/build --config Release
```

The C++ engine is intentionally decoupled from the Python API in this baseline. Production deployments can connect it through pybind11, gRPC, shared memory, or a local subprocess bridge.

## Optional Models

Place trained model files in `models/`, for example:

```text
models/cricket_ball_yolo.onnx
models/cricket_ball_yolo.pt
```

Set environment variables:

```powershell
$env:AETHER_MODEL_PATH="models/cricket_ball_yolo.onnx"
$env:AETHER_CONFIDENCE="0.35"
```
