"""Unit tests for FaceEngine."""
import numpy as np
import pytest
from src.models.face_engine import FaceEngine


def test_face_engine_initialization():
    engine = FaceEngine(
        detector_path="models_cache/face_detection_yunet_2023mar.onnx",
        recognizer_path="models_cache/face_recognition_sface_2021dec.onnx",
    )
    assert engine is not None
    assert engine.conf_threshold == 0.6


def test_detect_faces_empty_canvas():
    engine = FaceEngine(
        detector_path="models_cache/face_detection_yunet_2023mar.onnx",
        recognizer_path="models_cache/face_recognition_sface_2021dec.onnx",
    )
    blank_img = np.zeros((480, 640, 3), dtype=np.uint8)
    faces = engine.detect_faces(blank_img)
    assert isinstance(faces, list)
    assert len(faces) == 0


def test_compute_similarity():
    engine = FaceEngine(
        detector_path="models_cache/face_detection_yunet_2023mar.onnx",
        recognizer_path="models_cache/face_recognition_sface_2021dec.onnx",
    )
    v1 = np.random.randn(128).astype(np.float32)
    v1 /= np.linalg.norm(v1)

    # Same vector -> similarity should be close to 1.0
    sim_self = engine.compute_similarity(v1, v1)
    assert abs(sim_self - 1.0) < 1e-4

    # Opposite vector -> similarity should be close to -1.0
    sim_opp = engine.compute_similarity(v1, -v1)
    assert abs(sim_opp - (-1.0)) < 1e-4
