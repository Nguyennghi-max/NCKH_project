"""Unit tests for Face Image Recognition and Frontal Photo Dataset Registration.
Verifies:
- Decoding various image inputs.
- Registering a face from an uploaded frontal photo.
- Validating face detection and rejection of invalid/blank images.
- Verification of identity via test photo against registered dataset.
- FastAPI endpoints for photo upload, image verification, and batch dataset import.
"""
import os
import io
import cv2
import pytest
import numpy as np
from fastapi.testclient import TestClient

import uuid
from src.server.app import app, face_engine
from src.services.user_service import UserService
from src.data.database import init_db, seed_initial_data, get_db_connection


SAMPLE_IMG_PATH = "tests/fixtures/sample_face.jpg" if os.path.exists("tests/fixtures/sample_face.jpg") else "data/avatars/FACE-B09E158D.jpg"


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    seed_initial_data()


@pytest.fixture
def client():
    return TestClient(app)


def test_decode_image_formats():
    """Verify decode_image handles numpy array, raw bytes, and file path."""
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    # 1. ndarray
    assert UserService.decode_image(blank) is not None

    # 2. bytes
    _, buf = cv2.imencode(".jpg", blank)
    b_data = buf.tobytes()
    decoded = UserService.decode_image(b_data)
    assert decoded is not None
    assert decoded.shape == (200, 200, 3)

    # 3. Invalid data
    with pytest.raises(ValueError):
        UserService.decode_image(b"not an image")


def test_register_face_from_valid_image():
    """Verify registering a face sample from an existing frontal photo."""
    img_path = SAMPLE_IMG_PATH
    assert os.path.exists(img_path), f"Sample image {img_path} not found"

    active_users = [u for u in UserService.get_all_users() if u["status"] == "ACTIVE"]
    assert len(active_users) > 0
    test_user = active_users[0]

    result = UserService.register_face_from_image(
        user_id=test_user["id"],
        image_data=img_path,
        face_engine=face_engine,
        admin_id="USR-ADMIN-01",
    )

    assert result["user_id"] == test_user["id"]
    assert "sample_id" in result
    assert result["confidence"] > 50.0
    assert len(result["bbox"]) == 4

    # Verify that the new sample is in the active matching pool
    pool = UserService.get_face_matching_pool()
    sample_ids = [p["sample_id"] for p in pool]
    assert result["sample_id"] in sample_ids


def test_register_face_no_face_detected():
    """Verify rejection when the uploaded image does not contain any human face."""
    blank = np.zeros((300, 300, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", blank)

    active_users = [u for u in UserService.get_all_users() if u["status"] == "ACTIVE"]
    test_user = active_users[0]

    with pytest.raises(ValueError, match="Không phát hiện được khuôn mặt"):
        UserService.register_face_from_image(
            user_id=test_user["id"],
            image_data=buf.tobytes(),
            face_engine=face_engine,
        )


def test_verify_face_image_matching():
    """Verify that after registering a frontal photo, verifying with that person's photo recognizes them."""
    img_path = SAMPLE_IMG_PATH

    # Verify identity from an image of that person against the dataset
    verify_res = UserService.verify_face_image(
        image_data=img_path,
        face_engine=face_engine,
        record_history=True,
    )

    assert verify_res["recognized"] is True
    assert verify_res["user"] is not None
    assert "full_name" in verify_res["user"]
    assert verify_res["confidence"] > 70.0


def test_api_upload_face(client):
    """Test POST /api/admin/users/{user_id}/upload-face endpoint."""
    img_path = SAMPLE_IMG_PATH
    users = UserService.get_all_users()
    target_user = users[0]

    with open(img_path, "rb") as f:
        file_bytes = f.read()

    response = client.post(
        f"/api/admin/users/{target_user['id']}/upload-face",
        files={"file": ("face.jpg", file_bytes, "image/jpeg")}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "enrolled"
    assert "sample" in data
    assert data["sample"]["confidence"] > 50.0


def test_api_verify_image(client):
    """Test POST /api/faces/verify-image endpoint."""
    img_path = SAMPLE_IMG_PATH
    with open(img_path, "rb") as f:
        file_bytes = f.read()

    response = client.post(
        "/api/faces/verify-image",
        files={"file": ("test_verify.jpg", file_bytes, "image/jpeg")}
    )

    assert response.status_code == 200
    data = response.json()
    assert "recognized" in data
    assert "confidence" in data
    assert "similarity_score" in data


def test_api_detect_preview(client):
    """Test POST /api/faces/detect-preview endpoint."""
    img_path = SAMPLE_IMG_PATH
    with open(img_path, "rb") as f:
        file_bytes = f.read()

    response = client.post(
        "/api/faces/detect-preview",
        files={"file": ("preview.jpg", file_bytes, "image/jpeg")}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected"] is True
    assert data["score"] > 50.0
    assert "bbox" in data


def test_api_create_user_with_photo(client):
    """Test POST /api/admin/users/create-with-photo endpoint."""
    img_path = SAMPLE_IMG_PATH
    with open(img_path, "rb") as f:
        file_bytes = f.read()

    emp_code = f"NV-P-{uuid.uuid4().hex[:6].upper()}"
    response = client.post(
        "/api/admin/users/create-with-photo",
        data={
            "employee_code": emp_code,
            "full_name": "Kỹ Sư Thử Nghiệm",
            "department": "Phòng AI Vision NCKH",
            "role": "USER",
        },
        files={"photo": ("front_portrait.jpg", file_bytes, "image/jpeg")}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "created"
    assert data["face_enrolled"] is True
    assert "Thử Nghiệm" in data["message"]


def test_batch_import_dataset_folder(tmp_path):
    """Test batch importing a directory of frontal photos."""
    img_path = SAMPLE_IMG_PATH
    img_data = cv2.imread(img_path)

    emp_code = f"NV-BATCH-{uuid.uuid4().hex[:6].upper()}"
    sample_target = tmp_path / f"{emp_code}_NhanVienMoi.jpg"
    cv2.imwrite(str(sample_target), img_data)

    results = UserService.batch_import_dataset_folder(
        dataset_dir=str(tmp_path),
        face_engine=face_engine,
    )

    assert results["total_files"] == 1
    assert results["enrolled"] == 1
    assert results["failed"] == 0
    assert len(results["details"]) == 1
    assert results["details"][0]["employee_code"] == emp_code


def test_api_capture_and_recognize(client):
    """Test POST /api/camera/capture-recognize endpoint with base64 image."""
    import base64
    img = cv2.imread(SAMPLE_IMG_PATH)
    _, buf = cv2.imencode(".jpg", img)
    b64_str = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("utf-8")

    # 1. Capture with face
    resp = client.post("/api/camera/capture-recognize", json={"image_base64": b64_str})
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected"] is True
    assert "status" in data
    assert "crop_image" in data

    # 2. Capture with blank image (no face)
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    _, b_buf = cv2.imencode(".jpg", blank)
    b_b64 = "data:image/jpeg;base64," + base64.b64encode(b_buf.tobytes()).decode("utf-8")

    resp_blank = client.post("/api/camera/capture-recognize", json={"image_base64": b_b64})
    assert resp_blank.status_code == 200
    data_blank = resp_blank.json()
    assert data_blank["status"] == "no_face"
    assert data_blank["detected"] is False


def test_api_assign_captured_face(client):
    """Test POST /api/camera/assign-captured-face endpoint."""
    import base64
    img = cv2.imread(SAMPLE_IMG_PATH)
    _, buf = cv2.imencode(".jpg", img)
    b64_str = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("utf-8")

    # 1. First trigger capture to populate latest_face in cam_manager
    snap_resp = client.post("/api/camera/capture-recognize", json={"image_base64": b64_str})
    assert snap_resp.status_code == 200

    # 2. Assign to ADMIN-01
    assign_resp = client.post("/api/camera/assign-captured-face", json={"user_id": "USR-ADMIN-01"})
    assert assign_resp.status_code == 200
    assign_data = assign_resp.json()
    assert assign_data["status"] == "success"
    assert "Trưởng Phòng" in assign_data["message"]

    # 3. Next capture should recognize the person
    verify_resp = client.post("/api/camera/capture-recognize", json={"image_base64": b64_str})
    assert verify_resp.status_code == 200
    verify_data = verify_resp.json()
    assert verify_data["status"] == "recognized"
    assert verify_data["user"]["is_recognized"] is True


def test_api_kiosk_snap_face_and_quick_enroll(client):
    """Test POST /api/kiosk/snap-face and /api/kiosk/quick-enroll with image_base64."""
    import base64
    from src.server.app import cam_manager
    img = cv2.imread(SAMPLE_IMG_PATH)
    _, buf = cv2.imencode(".jpg", img)
    b64_str = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("utf-8")

    # Set raw frame in cam_manager so snap-face has a frame to read
    with cam_manager.lock:
        cam_manager.latest_raw_frame = img.copy()

    # 1. Test snap-face
    snap_resp = client.post("/api/kiosk/snap-face")
    assert snap_resp.status_code == 200
    snap_data = snap_resp.json()
    assert snap_data["status"] == "success"
    assert snap_data["detected"] is True
    assert "crop_image" in snap_data
    assert "snapshot_image" in snap_data

    # 2. Test quick enroll using base64 image
    new_code = f"NV-SNAP-{uuid.uuid4().hex[:4].upper()}"
    enroll_resp = client.post("/api/kiosk/quick-enroll", json={
        "employee_code": new_code,
        "full_name": "Kỹ Sư Kiểm Thử Came",
        "department": "Phòng Kỹ Thuật",
        "image_base64": snap_data["crop_image"]
    })
    assert enroll_resp.status_code == 200
    enroll_data = enroll_resp.json()
    assert enroll_data["status"] == "success"
    assert enroll_data["user"]["code"] == new_code
    assert enroll_data["user"]["is_recognized"] is True


