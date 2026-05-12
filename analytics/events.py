from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from backend_python.app.models import SessionState


@dataclass
class EventStateMachine:
    state: SessionState = SessionState.IDLE
    has_bounced: bool = False
    events: list[str] = field(default_factory=list)

    def reset(self) -> None:
        self.state = SessionState.IDLE
        self.has_bounced = False
        self.events.clear()

    def update(self, position: np.ndarray, velocity: np.ndarray, bounced: bool, confidence: float) -> list[str]:
        current: list[str] = []
        speed = float(np.linalg.norm(velocity))

        if self.state == SessionState.IDLE and speed > 6.0 and confidence > 0.2:
            self.state = SessionState.RELEASE
            current.append("RELEASE")
        elif self.state == SessionState.RELEASE:
            self.state = SessionState.FLIGHT

        if bounced and not self.has_bounced:
            self.has_bounced = True
            self.state = SessionState.BOUNCE
            current.append("BOUNCE")
        elif self.state == SessionState.BOUNCE:
            self.state = SessionState.FLIGHT

        if position[1] >= 20.12 and position[2] < 0.85 and abs(position[0]) < 0.23:
            self.state = SessionState.STUMPS_HIT
            current.append("STUMPS_HIT")
            current.append("BOWLED")
        elif position[1] >= 18.5 and position[2] < 1.5 and speed > 8.0:
            current.append("BAT_ZONE")

        if position[1] > 22.0 or speed < 1.5:
            self.state = SessionState.END
            current.append("END")

        self.events.extend(current)
        return current


def classify_delivery(bounce_y_m: float | None, release_z_m: float, ball_z_at_batter: float | None = None) -> str:
    if bounce_y_m is None:
        if ball_z_at_batter is not None and ball_z_at_batter > 1.0:
            return "full toss"
        return "in flight"
    if bounce_y_m > 17.5:
        return "yorker"
    if bounce_y_m > 13.5:
        return "full length"
    if bounce_y_m > 8.0:
        return "good length"
    if release_z_m > 1.8:
        return "bouncer"
    return "short ball"

