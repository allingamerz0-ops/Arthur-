from __future__ import annotations

from dataclasses import dataclass
from math import pi

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover - optional runtime dependency
    cv2 = None


@dataclass
class Detection:
    center_x: float
    center_y: float
    radius: float
    confidence: float
    source: str


class MultiStageBallDetector:
    def __init__(self, confidence_threshold: float = 0.35, radius_tolerance: float = 0.45) -> None:
        self.confidence_threshold = confidence_threshold
        self.radius_tolerance = radius_tolerance
        self.previous_radius: float | None = None

    def detect(self, frame: np.ndarray) -> Detection | None:
        if cv2 is None:
            return None

        candidates: list[Detection] = []
        candidates.extend(self._hough_candidates(frame))
        candidates.extend(self._contour_candidates(frame))
        if not candidates:
            return None

        candidates = [c for c in candidates if self._radius_is_consistent(c.radius)]
        if not candidates:
            return None

        best = max(candidates, key=lambda c: c.confidence)
        if best.confidence < self.confidence_threshold:
            return None
        self.previous_radius = best.radius
        return best

    def _radius_is_consistent(self, radius: float) -> bool:
        if self.previous_radius is None:
            return True
        tolerance = max(2.0, self.previous_radius * self.radius_tolerance)
        return abs(radius - self.previous_radius) <= tolerance

    def _hough_candidates(self, frame: np.ndarray) -> list[Detection]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        gray = cv2.GaussianBlur(gray, (7, 7), 1.3)
        circles = cv2.HoughCircles(
            gray,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=16,
            param1=80,
            param2=14,
            minRadius=3,
            maxRadius=30,
        )
        if circles is None:
            return []
        detections = []
        for x, y, r in np.round(circles[0, :]).astype("int"):
            confidence = float(np.clip(0.55 + (r / 60.0), 0.0, 0.95))
            detections.append(Detection(float(x), float(y), float(r), confidence, "hough"))
        return detections

    def _contour_candidates(self, frame: np.ndarray) -> list[Detection]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, threshold = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: list[Detection] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 20 or area > 3000:
                continue
            perimeter = cv2.arcLength(contour, True)
            if perimeter <= 0:
                continue
            circularity = 4.0 * pi * area / (perimeter * perimeter)
            if circularity < 0.75:
                continue
            (x, y), radius = cv2.minEnclosingCircle(contour)
            if radius < 3 or radius > 30:
                continue
            confidence = float(np.clip(0.35 + circularity * 0.55, 0.0, 0.98))
            detections.append(Detection(float(x), float(y), float(radius), confidence, "contour"))
        return detections

