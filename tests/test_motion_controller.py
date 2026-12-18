"""Unit tests for MotionController."""
import pytest
from src.controllers.motion_controller import MotionController


def test_motion_controller_no_target():
    ctrl = MotionController(frame_width=640, frame_height=480)
    res = ctrl.compute_tracking(None)
    assert res["direction"] == MotionController.DIRECTION_STOP
    assert res["target_locked"] is False


def test_motion_controller_steer_left():
    ctrl = MotionController(frame_width=640, frame_height=480)
    # Face placed far to the left (x=50, w=100 -> cx=100, which is far left of center 320)
    res = ctrl.compute_tracking([50, 200, 100, 100])
    assert res["direction"] == MotionController.DIRECTION_LEFT
    assert res["offset_x"] < -ctrl.deadband_x


def test_motion_controller_steer_right():
    ctrl = MotionController(frame_width=640, frame_height=480)
    # Face placed far to the right (x=500, w=100 -> cx=550, which is far right of center 320)
    res = ctrl.compute_tracking([500, 200, 100, 100])
    assert res["direction"] == MotionController.DIRECTION_RIGHT
    assert res["offset_x"] > ctrl.deadband_x


def test_motion_controller_centered():
    ctrl = MotionController(frame_width=640, frame_height=480)
    # Face placed right in the center (center is 320, 240)
    # box: x = 270, y = 190, w = 100, h = 100 -> cx = 320, cy = 240
    # area = 10000, total = 307200, area_ratio ~ 0.0325
    # Let's adjust w, h to be within optimal area: w=150, h=150 -> area=22500 -> area_ratio=0.073
    res = ctrl.compute_tracking([320 - 75, 240 - 75, 150, 150])
    assert res["direction"] == MotionController.DIRECTION_CENTERED
    assert res["target_locked"] is True


def test_motion_controller_manual_mode():
    ctrl = MotionController(frame_width=640, frame_height=480)
    ctrl.set_mode("MANUAL")
    ctrl.set_manual_command("FORWARD", speed=80)
    res = ctrl.compute_tracking([50, 200, 100, 100]) # Even with face on left, manual takes priority
    assert res["mode"] == "MANUAL"
    assert res["direction"] == MotionController.DIRECTION_FORWARD
    assert res["speed"] == 80
