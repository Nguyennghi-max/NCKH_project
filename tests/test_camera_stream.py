"""Unit tests for Camera Video Streaming and Face Status APIs."""
import pytest
from fastapi.testclient import TestClient
from src.server.app import app, cam_manager, generate_frames


@pytest.fixture
def client():
    return TestClient(app)


def test_stream_routes_registered():
    """Verify that both /video_feed and /api/stream routes are registered in FastAPI."""
    routes = [r.path for r in app.routes]
    assert "/video_feed" in routes, "Route /video_feed chua duoc dang ky tren app!"
    assert "/api/stream" in routes, "Route /api/stream chua duoc dang ky tren app!"
    assert "/api/camera/face-status" in routes, "Route /api/camera/face-status chua duoc dang ky!"


def test_camera_face_status_endpoint(client):
    """Verify /api/camera/face-status returns valid JSON structure."""
    response = client.get("/api/camera/face-status")
    assert response.status_code == 200
    data = response.json()
    assert "detected" in data
    assert "has_sample" in data
    assert "person" in data
    assert "fps" in data
    assert "latency_ms" in data


def test_generate_frames_output():
    """Verify generate_frames yields valid multipart JPEG chunks."""
    gen = generate_frames(raw=False)
    chunk = next(gen)
    assert isinstance(chunk, bytes)
    assert b"--frame\r\n" in chunk
    assert b"Content-Type: image/jpeg\r\n\r\n" in chunk
    gen.close()
