from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover - optional runtime dependency
    cv2 = None


@dataclass
class HomographyCalibration:
    matrix: np.ndarray
    pitch_length_m: float = 20.12

    @classmethod
    def identity(cls) -> "HomographyCalibration":
        return cls(np.eye(3, dtype=float))

    @classmethod
    def from_points(cls, image_points: list[tuple[float, float]], world_points: list[tuple[float, float]], pitch_length_m: float = 20.12) -> "HomographyCalibration":
        if len(image_points) < 4 or len(world_points) < 4:
            raise ValueError("At least four calibration points are required")
        src = np.array(image_points, dtype=np.float32)
        dst = np.array(world_points, dtype=np.float32)
        if cv2 is not None:
            matrix, _ = cv2.findHomography(src, dst, method=0)
        else:
            matrix = _dlt_homography(src, dst)
        return cls(np.asarray(matrix, dtype=float), pitch_length_m=pitch_length_m)

    def image_to_world(self, x: float, y: float, height_m: float = 0.036) -> np.ndarray:
        p = np.array([x, y, 1.0], dtype=float)
        mapped = self.matrix @ p
        if abs(mapped[2]) < 1e-9:
            return np.array([0.0, 0.0, height_m], dtype=float)
        mapped /= mapped[2]
        return np.array([float(mapped[0]), float(mapped[1]), height_m], dtype=float)


def _dlt_homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        rows.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    a = np.asarray(rows, dtype=float)
    _, _, vh = np.linalg.svd(a)
    h = vh[-1].reshape(3, 3)
    return h / h[2, 2]

