import numpy as np

from physics.ballistics import integrate_step, mps_to_kmh, predict_path, speed_mps


def test_speed_conversion():
    assert round(mps_to_kmh(40.0), 1) == 144.0


def test_integrate_step_keeps_ball_above_pitch():
    position = np.array([0.0, 10.0, 0.04])
    velocity = np.array([0.0, 30.0, -8.0])
    next_position, next_velocity, bounced = integrate_step(position, velocity, 1.0 / 60.0)

    assert next_position[2] >= 0.036
    assert bounced is True
    assert next_velocity[2] > 0.0


def test_predict_path_moves_down_pitch():
    path = predict_path(np.array([0.0, 0.0, 2.0]), np.array([0.0, 36.0, -4.0]), horizon_s=0.3)

    assert len(path) > 4
    assert path[-1]["y"] > path[0]["y"]
    assert speed_mps(np.array([0.0, 36.0, -4.0])) > 36.0

