from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"
EXPORT_DIR = ROOT_DIR / "exports"
LOG_DIR = ROOT_DIR / "logs"
MODEL_PATH = os.getenv("AETHER_MODEL_PATH", "")
DEFAULT_CONFIDENCE = float(os.getenv("AETHER_CONFIDENCE", "0.35"))

EXPORT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

