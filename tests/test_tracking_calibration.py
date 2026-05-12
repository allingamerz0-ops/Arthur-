import numpy as np

from vision.calibration import HomographyCalibration
from vision.tracker import BallKalmanTracker


def test_identity_calibration_maps_image_to_world():
    calibration = HomographyCalibration.identity()
    point = calibration.image_to_world(1.5, 2.5, height_m=0.4)

    assert point.tolist() == [1.5, 2.5, 0.4]


def test_tracker_converges_to_measurement():
    tracker = BallKalmanTracker()
    tracker.update(np.array([0.0, 0.0, 1.8]), 1.0 / 60.0)
    result = tracker.update(np.array([0.0, 0.6, 1.7]), 1.0 / 60.0)

    state = result.state.flatten()
    assert state[1] > 0.1
    assert result.confidence > 0.1

