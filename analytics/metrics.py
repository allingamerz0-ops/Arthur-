from __future__ import annotations

from statistics import mean

import numpy as np

from backend_python.app.models import DeliveryMetrics, Vec3
from physics.ballistics import kmh_to_mph, mps_to_kmh, speed_mps


class MetricsAccumulator:
    def __init__(self) -> None:
        self.speeds_kmh: list[float] = []
        self.release_speed_kmh = 0.0
        self.bounce_point: Vec3 | None = None
        self.release_x: float | None = None

    def reset(self) -> None:
        self.__init__()

    def update(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        delivery_type: str,
        radar_confidence: float,
        vision_confidence: float,
        bounced: bool = False,
    ) -> DeliveryMetrics:
        current = mps_to_kmh(speed_mps(velocity))
        self.speeds_kmh.append(current)
        if len(self.speeds_kmh) == 1:
            self.release_speed_kmh = current
            self.release_x = float(position[0])
        if bounced and self.bounce_point is None:
            self.bounce_point = Vec3(x=float(position[0]), y=float(position[1]), z=float(position[2]))

        average = mean(self.speeds_kmh[-20:]) if self.speeds_kmh else 0.0
        deviation = 0.0 if self.release_x is None else abs(float(position[0]) - self.release_x)

        return DeliveryMetrics(
            current_speed_kmh=round(current, 2),
            current_speed_mph=round(kmh_to_mph(current), 2),
            max_speed_kmh=round(max(self.speeds_kmh), 2),
            average_speed_kmh=round(float(average), 2),
            release_speed_kmh=round(self.release_speed_kmh, 2),
            bounce_point_m=self.bounce_point,
            swing_angle_deg=round(float(np.degrees(np.arctan2(velocity[0], max(abs(velocity[1]), 1e-6)))), 2),
            seam_angle_deg=0.0,
            deviation_m=round(deviation, 3),
            delivery_type=delivery_type,
            radar_confidence=round(float(radar_confidence), 3),
            vision_confidence=round(float(vision_confidence), 3),
        )

