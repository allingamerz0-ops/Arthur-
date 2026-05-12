from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class FusionResult:
    velocity: np.ndarray
    speed_mps: float
    radar_weight: float


def fuse_radar_vision_velocity(
    vision_velocity: np.ndarray,
    radar_radial_velocity_mps: float | None,
    radar_confidence: float = 0.0,
    lane_direction: np.ndarray | None = None,
) -> FusionResult:
    vision_velocity = np.asarray(vision_velocity, dtype=float)
    direction = np.asarray(lane_direction if lane_direction is not None else [0.0, 1.0, 0.0], dtype=float)
    norm = np.linalg.norm(direction)
    if norm < 1e-6:
        direction = np.array([0.0, 1.0, 0.0])
    else:
        direction = direction / norm

    radar_weight = float(np.clip(radar_confidence, 0.0, 0.92))
    if radar_radial_velocity_mps is None or radar_weight <= 0.0:
        return FusionResult(vision_velocity, float(np.linalg.norm(vision_velocity)), 0.0)

    radar_velocity = direction * abs(float(radar_radial_velocity_mps))
    fused = (1.0 - radar_weight) * vision_velocity + radar_weight * radar_velocity
    return FusionResult(fused, float(np.linalg.norm(fused)), radar_weight)

