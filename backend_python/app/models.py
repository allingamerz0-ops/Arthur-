from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SessionState(str, Enum):
    IDLE = "IDLE"
    RELEASE = "RELEASE"
    FLIGHT = "FLIGHT"
    BOUNCE = "BOUNCE"
    BAT_CONTACT = "BAT_CONTACT"
    STUMPS_HIT = "STUMPS_HIT"
    END = "END"


class InputMode(str, Enum):
    SIMULATION = "simulation"
    WEBCAM = "webcam"
    UPLOAD = "upload"
    PHONE = "phone"


class Vec3(BaseModel):
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


class BallObservation(BaseModel):
    frame_index: int
    timestamp: float
    center_x: float
    center_y: float
    radius: float
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = "vision"


class BallState(BaseModel):
    position: Vec3
    velocity: Vec3
    acceleration: Vec3 = Field(default_factory=lambda: Vec3(z=-9.81))
    radius_m: float = 0.036
    spin_rpm: float = 0.0
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class RadarSample(BaseModel):
    timestamp: float
    radial_velocity_mps: float
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class CalibrationPoint(BaseModel):
    image_x: float
    image_y: float
    world_x: float
    world_y: float


class CalibrationRequest(BaseModel):
    points: list[CalibrationPoint]
    pitch_length_m: float = 20.12


class SessionSettings(BaseModel):
    input_mode: InputMode = InputMode.SIMULATION
    fps: float = 60.0
    confidence_threshold: float = 0.35
    enable_radar: bool = True
    enable_prediction: bool = True
    mobile_light_mode: bool = False


class DeliveryMetrics(BaseModel):
    current_speed_kmh: float = 0.0
    current_speed_mph: float = 0.0
    max_speed_kmh: float = 0.0
    average_speed_kmh: float = 0.0
    release_speed_kmh: float = 0.0
    bounce_point_m: Vec3 | None = None
    swing_angle_deg: float = 0.0
    seam_angle_deg: float = 0.0
    deviation_m: float = 0.0
    delivery_type: str = "unknown"
    radar_confidence: float = 0.0
    vision_confidence: float = 0.0


class TrajectoryPoint(BaseModel):
    t: float
    x: float
    y: float
    z: float
    kind: str = "observed"


class AnalyticsFrame(BaseModel):
    session_id: str
    frame_index: int
    timestamp: float
    state: SessionState
    ball: BallState | None
    observation: BallObservation | None = None
    metrics: DeliveryMetrics
    trajectory: list[TrajectoryPoint] = Field(default_factory=list)
    predicted: list[TrajectoryPoint] = Field(default_factory=list)
    events: list[str] = Field(default_factory=list)
    overlays: dict[str, Any] = Field(default_factory=dict)


class SessionSummary(BaseModel):
    session_id: str
    state: SessionState
    settings: SessionSettings
    metrics: DeliveryMetrics
    frame_count: int
    active: bool

