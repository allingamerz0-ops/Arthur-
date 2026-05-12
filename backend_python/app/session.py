from __future__ import annotations

import time
import uuid
from collections import deque
from pathlib import Path

import numpy as np

from analytics.events import EventStateMachine, classify_delivery
from analytics.metrics import MetricsAccumulator
from backend_python.app.config import EXPORT_DIR
from backend_python.app.models import (
    AnalyticsFrame,
    BallObservation,
    BallState,
    CalibrationRequest,
    DeliveryMetrics,
    RadarSample,
    SessionSettings,
    SessionState,
    SessionSummary,
    TrajectoryPoint,
    Vec3,
)
from physics.ballistics import acceleration, integrate_step, predict_path
from radar.fusion import fuse_radar_vision_velocity
from vision.calibration import HomographyCalibration
from vision.tracker import BallKalmanTracker


class AetherSession:
    def __init__(self, settings: SessionSettings | None = None) -> None:
        self.session_id = str(uuid.uuid4())
        self.settings = settings or SessionSettings()
        self.active = False
        self.frame_index = 0
        self.started_at = time.time()
        self.last_timestamp = self.started_at
        self.calibration = HomographyCalibration.identity()
        self.tracker = BallKalmanTracker()
        self.events = EventStateMachine()
        self.metrics_acc = MetricsAccumulator()
        self.frames: deque[AnalyticsFrame] = deque(maxlen=5000)
        self.position = np.array([0.18, 0.0, 2.05], dtype=float)
        self.velocity = np.array([-0.42, 38.0, -4.2], dtype=float)
        self.spin = np.array([0.0, 32.0, 5.0], dtype=float)
        self.release_z = float(self.position[2])
        self.bounce_y: float | None = None
        self.last_frame = self._make_frame([], False, 1.0, None)

    def start(self) -> SessionSummary:
        self.active = True
        self.started_at = time.time()
        self.last_timestamp = self.started_at
        return self.summary()

    def stop(self) -> SessionSummary:
        self.active = False
        return self.summary()

    def reset(self) -> SessionSummary:
        settings = self.settings
        self.__init__(settings=settings)
        return self.summary()

    def set_calibration(self, request: CalibrationRequest) -> None:
        image_points = [(p.image_x, p.image_y) for p in request.points]
        world_points = [(p.world_x, p.world_y) for p in request.points]
        self.calibration = HomographyCalibration.from_points(image_points, world_points, request.pitch_length_m)

    def ingest_phone_observation(self, observation: BallObservation) -> AnalyticsFrame:
        dt = max(1.0 / self.settings.fps, observation.timestamp - self.last_timestamp)
        world = self.calibration.image_to_world(observation.center_x, observation.center_y, height_m=0.3)
        track = self.tracker.update(world, dt)
        state = track.state.flatten()
        self.position = state[:3]
        self.velocity = state[3:6]
        self.last_timestamp = observation.timestamp
        return self._make_frame([], False, observation.confidence, observation)

    def next_frame(self) -> AnalyticsFrame:
        if not self.active:
            return self.last_frame

        now = time.time()
        dt = min(0.05, max(1.0 / self.settings.fps, now - self.last_timestamp))
        self.last_timestamp = now

        self.position, self.velocity, bounced = integrate_step(self.position, self.velocity, dt, spin=self.spin)
        if bounced and self.bounce_y is None:
            self.bounce_y = float(self.position[1])

        radar = self._synthetic_radar_sample(now)
        fused = fuse_radar_vision_velocity(self.velocity, radar.radial_velocity_mps, radar.confidence)
        self.velocity = fused.velocity

        events = self.events.update(self.position, self.velocity, bounced, 1.0)
        frame = self._make_frame(events, bounced, 1.0, None, radar)
        self.frame_index += 1
        self.last_frame = frame
        return frame

    def _synthetic_radar_sample(self, timestamp: float) -> RadarSample:
        true_radial = float(abs(self.velocity[1]) + np.sin(self.frame_index * 0.13) * 0.18)
        confidence = 0.82 if self.settings.enable_radar else 0.0
        return RadarSample(timestamp=timestamp, radial_velocity_mps=true_radial, confidence=confidence)

    def _make_frame(
        self,
        events: list[str],
        bounced: bool,
        vision_confidence: float,
        observation: BallObservation | None,
        radar: RadarSample | None = None,
    ) -> AnalyticsFrame:
        acc = acceleration(self.velocity, self.spin)
        ball = BallState(
            position=Vec3(x=float(self.position[0]), y=float(self.position[1]), z=float(self.position[2])),
            velocity=Vec3(x=float(self.velocity[0]), y=float(self.velocity[1]), z=float(self.velocity[2])),
            acceleration=Vec3(x=float(acc[0]), y=float(acc[1]), z=float(acc[2])),
            spin_rpm=float(np.linalg.norm(self.spin) * 9.5493),
            confidence=vision_confidence,
        )

        delivery_type = classify_delivery(self.bounce_y, self.release_z, float(self.position[2]))
        metrics = self.metrics_acc.update(
            self.position,
            self.velocity,
            delivery_type,
            radar_confidence=0.0 if radar is None else radar.confidence,
            vision_confidence=vision_confidence,
            bounced=bounced,
        )
        predicted_raw = predict_path(self.position, self.velocity, horizon_s=0.9, dt=1.0 / self.settings.fps) if self.settings.enable_prediction else []
        predicted = [TrajectoryPoint(t=p["t"], x=p["x"], y=p["y"], z=p["z"], kind="predicted") for p in predicted_raw]

        observed_point = TrajectoryPoint(
            t=max(0.0, self.last_timestamp - self.started_at),
            x=float(self.position[0]),
            y=float(self.position[1]),
            z=float(self.position[2]),
            kind="post-bounce" if self.bounce_y is not None and self.position[1] >= self.bounce_y else "pre-bounce",
        )
        trajectory = []
        if self.frames:
            trajectory = self.frames[-1].trajectory[-120:]
        trajectory = [*trajectory, observed_point]

        return AnalyticsFrame(
            session_id=self.session_id,
            frame_index=self.frame_index,
            timestamp=self.last_timestamp,
            state=self.events.state,
            ball=ball,
            observation=observation,
            metrics=metrics,
            trajectory=trajectory,
            predicted=predicted,
            events=events,
            overlays={
                "pitch_length_m": 20.12,
                "stump_width_m": 0.2286,
                "bounce_y_m": self.bounce_y,
                "mode": self.settings.input_mode.value,
            },
        )

    def commit_frame(self, frame: AnalyticsFrame) -> None:
        self.frames.append(frame)

    def summary(self) -> SessionSummary:
        return SessionSummary(
            session_id=self.session_id,
            state=self.events.state,
            settings=self.settings,
            metrics=self.last_frame.metrics if self.last_frame else DeliveryMetrics(),
            frame_count=len(self.frames),
            active=self.active,
        )

    def export_path(self, suffix: str) -> Path:
        return EXPORT_DIR / f"{self.session_id}.{suffix}"


class SessionManager:
    def __init__(self) -> None:
        self.sessions: dict[str, AetherSession] = {}

    def create(self, settings: SessionSettings | None = None) -> AetherSession:
        session = AetherSession(settings)
        self.sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> AetherSession:
        if session_id not in self.sessions:
            raise KeyError(session_id)
        return self.sessions[session_id]

    def list(self) -> list[SessionSummary]:
        return [session.summary() for session in self.sessions.values()]


manager = SessionManager()

