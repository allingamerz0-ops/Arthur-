from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TrackResult:
    state: np.ndarray
    confidence: float
    predicted: bool = False


class BallKalmanTracker:
    """Constant-acceleration Kalman tracker for x, y, z ball state."""

    def __init__(self) -> None:
        self.x = np.zeros((9, 1), dtype=float)
        self.p = np.eye(9, dtype=float) * 8.0
        self.q_base = np.eye(9, dtype=float) * 0.02
        self.r = np.eye(3, dtype=float) * 0.08
        self.initialized = False
        self.missed = 0

    def reset(self) -> None:
        self.__init__()

    def _transition(self, dt: float) -> np.ndarray:
        f = np.eye(9, dtype=float)
        for axis in range(3):
            f[axis, axis + 3] = dt
            f[axis, axis + 6] = 0.5 * dt * dt
            f[axis + 3, axis + 6] = dt
        return f

    def predict(self, dt: float) -> TrackResult:
        f = self._transition(dt)
        self.x = f @ self.x
        self.p = f @ self.p @ f.T + self.q_base
        self.missed += 1
        confidence = max(0.05, 1.0 - self.missed * 0.18)
        return TrackResult(self.x.copy(), confidence, predicted=True)

    def update(self, measurement_xyz: np.ndarray, dt: float) -> TrackResult:
        z = np.asarray(measurement_xyz, dtype=float).reshape(3, 1)
        if not self.initialized:
            self.x[:3] = z
            self.initialized = True
            self.missed = 0
            return TrackResult(self.x.copy(), 0.65)

        self.predict(dt)
        h = np.zeros((3, 9), dtype=float)
        h[0, 0] = h[1, 1] = h[2, 2] = 1.0
        innovation = z - h @ self.x
        s = h @ self.p @ h.T + self.r
        k = self.p @ h.T @ np.linalg.inv(s)
        self.x = self.x + k @ innovation
        self.p = (np.eye(9) - k @ h) @ self.p
        self.missed = 0
        residual = float(np.linalg.norm(innovation))
        confidence = float(np.clip(1.0 / (1.0 + residual), 0.1, 1.0))
        return TrackResult(self.x.copy(), confidence)

