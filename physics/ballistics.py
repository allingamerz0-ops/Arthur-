from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

import numpy as np


G = 9.81
AIR_DENSITY = 1.225
BALL_RADIUS_M = 0.036
BALL_MASS_KG = 0.156
BALL_AREA_M2 = float(np.pi * BALL_RADIUS_M**2)


@dataclass(frozen=True)
class PhysicsParams:
    drag_coefficient: float = 0.47
    magnus_scale: float = 0.00018
    restitution: float = 0.56
    rolling_friction: float = 0.93


def speed_mps(v: np.ndarray) -> float:
    return float(np.linalg.norm(v))


def mps_to_kmh(v: float) -> float:
    return float(v * 3.6)


def kmh_to_mph(v: float) -> float:
    return float(v * 0.621371)


def acceleration(velocity: np.ndarray, spin: np.ndarray | None = None, params: PhysicsParams | None = None) -> np.ndarray:
    params = params or PhysicsParams()
    v = np.asarray(velocity, dtype=float)
    spin_vec = np.asarray(spin if spin is not None else [0.0, 0.0, 0.0], dtype=float)
    norm = np.linalg.norm(v)

    gravity = np.array([0.0, 0.0, -G], dtype=float)
    if norm < 1e-6:
        return gravity

    drag_force = 0.5 * AIR_DENSITY * params.drag_coefficient * BALL_AREA_M2 * norm * norm
    drag_acc = -(drag_force / BALL_MASS_KG) * (v / norm)
    magnus_acc = params.magnus_scale * np.cross(spin_vec, v)
    return gravity + drag_acc + magnus_acc


def integrate_step(
    position: np.ndarray,
    velocity: np.ndarray,
    dt: float,
    spin: np.ndarray | None = None,
    params: PhysicsParams | None = None,
) -> tuple[np.ndarray, np.ndarray, bool]:
    params = params or PhysicsParams()
    p = np.asarray(position, dtype=float)
    v = np.asarray(velocity, dtype=float)
    a = acceleration(v, spin=spin, params=params)

    next_v = v + a * dt
    next_p = p + next_v * dt
    bounced = False

    if next_p[2] <= BALL_RADIUS_M and next_v[2] < 0:
        next_p[2] = BALL_RADIUS_M
        next_v[2] = abs(next_v[2]) * params.restitution
        next_v[0] *= params.rolling_friction
        next_v[1] *= params.rolling_friction
        bounced = True

    return next_p, next_v, bounced


def predict_path(
    position: np.ndarray,
    velocity: np.ndarray,
    horizon_s: float = 1.2,
    dt: float = 1.0 / 60.0,
    spin: np.ndarray | None = None,
) -> list[dict[str, float]]:
    points: list[dict[str, float]] = []
    p = np.asarray(position, dtype=float)
    v = np.asarray(velocity, dtype=float)
    t = 0.0
    steps = max(1, int(horizon_s / dt))
    for _ in range(steps):
        p, v, _ = integrate_step(p, v, dt, spin=spin)
        t += dt
        points.append({"t": t, "x": float(p[0]), "y": float(p[1]), "z": float(p[2])})
        if p[1] > 22.5 or abs(p[0]) > 4.0:
            break
    return points


def distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(sqrt(float(np.sum((np.asarray(a) - np.asarray(b)) ** 2))))

