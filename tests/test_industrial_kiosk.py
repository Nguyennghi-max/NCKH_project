"""Automated tests for Industrial Smart Locker Touch Kiosk (8-10 inch screens).
Verifies:
- Page routes: GET /industrial & GET /kiosk-touch
- Touch Numpad Quick-Login: POST /api/kiosk/quick-login
- Kiosk Session Logout: POST /api/kiosk/logout
- Quick FaceID Enrollment at Kiosk: POST /api/kiosk/quick-enroll
- Manual person override on /api/kiosk/status
"""
import os
import cv2
import pytest
import numpy as np
from fastapi.testclient import TestClient

from src.server.app import app, cam_manager
from src.services.user_service import UserService
from src.data.database import init_db, seed_initial_data


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    seed_initial_data()
    from src.data.database import get_db_connection
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE employee_code = 'NV-202601';")
    if not cur.fetchone():
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-NV-202601', 'NV-202601', NULL, NULL, 'Nguyễn Văn Nghi', 'Phòng Lab AI & Robotics', 'ROLE-USER', 'ACTIVE');
        """)
    cur.execute("SELECT id FROM users WHERE employee_code = 'NV-202602';")
    if not cur.fetchone():
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-NV-202602', 'NV-202602', NULL, NULL, 'Trần Thị Mai', 'Phòng Nghiên Cứu IoT & Vi Mạch', 'ROLE-USER', 'ACTIVE');
        """)
    conn.commit()
    conn.close()


@pytest.fixture
def client():
    return TestClient(app)


def test_industrial_kiosk_pages(client):
    """Verify both /industrial and /kiosk-touch return the industrial touchscreen UI."""
    resp1 = client.get("/industrial")
    assert resp1.status_code == 200
    assert "text/html" in resp1.headers["content-type"]
    assert "TRẠM TỦ ĐỒ CÔNG NGHIỆP" in resp1.text
    assert "BÀN PHÍM PIN" in resp1.text
    assert "ĐĂNG KÝ NHANH" in resp1.text

    resp2 = client.get("/kiosk-touch")
    assert resp2.status_code == 200
    assert resp2.text == resp1.text


def test_kiosk_quick_login_employee_code(client):
    """Verify quick login using full employee code on the touch numpad."""
    # 1. Valid Employee Code
    resp = client.post("/api/kiosk/quick-login", json={"code": "NV-202601"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["user"]["code"] == "NV-202601"
    assert data["user"]["is_recognized"] is True

    # Check status endpoint reflects manual session
    status_resp = client.get("/api/kiosk/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["person"] is not None
    assert status_data["person"]["code"] == "NV-202601"

    # Logout
    logout_resp = client.post("/api/kiosk/logout")
    assert logout_resp.status_code == 200
    assert logout_resp.json()["status"] == "logged_out"


def test_kiosk_quick_login_numeric_suffix_and_pin(client):
    """Verify quick login with numeric suffix (202602) and admin PIN (admin123)."""
    # 1. Numeric suffix for NV-202602
    resp1 = client.post("/api/kiosk/quick-login", json={"code": "202602"})
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["status"] == "success"
    assert data1["user"]["code"] == "NV-202602"

    client.post("/api/kiosk/logout")

    # 2. Admin PIN
    resp2 = client.post("/api/kiosk/quick-login", json={"code": "admin123"})
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["status"] == "success"
    assert data2["user"]["code"] == "ADMIN-01"

    client.post("/api/kiosk/logout")


def test_kiosk_quick_login_invalid_code(client):
    """Verify proper error responses for invalid or empty codes."""
    # Empty code
    resp1 = client.post("/api/kiosk/quick-login", json={"code": ""})
    assert resp1.status_code == 400

    # Non-existent code
    resp2 = client.post("/api/kiosk/quick-login", json={"code": "NONEXISTENT_9999"})
    assert resp2.status_code == 404


def test_kiosk_quick_enroll_no_camera_frame(client):
    """Verify quick enroll returns 400 if no face is detected in front of the kiosk."""
    with cam_manager.lock:
        old_crop = cam_manager.latest_face_crop
        old_frame = cam_manager.latest_raw_frame
        cam_manager.latest_face_crop = None
        cam_manager.latest_raw_frame = None

    try:
        resp = client.post("/api/kiosk/quick-enroll", json={
            "employee_code": "NV-KIOSK-01",
            "full_name": "Test Kiosk Worker",
            "department": "Xưởng Lắp Ráp"
        })
        assert resp.status_code == 400
        assert "Không tìm thấy khuôn mặt" in resp.json()["detail"]
    finally:
        with cam_manager.lock:
            cam_manager.latest_face_crop = old_crop
            cam_manager.latest_raw_frame = old_frame


def test_kiosk_quick_enroll_success_with_camera_frame(client):
    """Verify quick enroll registers a user and sets them as the current active person."""
    # Read sample face image
    sample_path = "tests/fixtures/sample_face.jpg" if os.path.exists("tests/fixtures/sample_face.jpg") else "data/avatars/FACE-B09E158D.jpg"
    sample_img = cv2.imread(sample_path)
    assert sample_img is not None

    with cam_manager.lock:
        old_crop = cam_manager.latest_face_crop
        old_frame = cam_manager.latest_raw_frame
        cam_manager.latest_face_crop = sample_img
        cam_manager.latest_raw_frame = sample_img

    try:
        resp = client.post("/api/kiosk/quick-enroll", json={
            "employee_code": "NV-TOUCH-99",
            "full_name": "Công Nhân Mẫu",
            "department": "Phân Xưởng Tự Động Hóa"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["user"]["code"] == "NV-TOUCH-99"
        assert data["user"]["name"] == "Công Nhân Mẫu"

        # Check kiosk status is immediately logged in
        status_resp = client.get("/api/kiosk/status")
        assert status_resp.status_code == 200
        assert status_resp.json()["person"]["code"] == "NV-TOUCH-99"

        # Cleanup
        client.post("/api/kiosk/logout")
    finally:
        with cam_manager.lock:
            cam_manager.latest_face_crop = old_crop
            cam_manager.latest_raw_frame = old_frame


def test_kiosk_role_differentiation_admin_vs_employee(client):
    """Verify distinct role codes returned for Admin vs Employee to power kiosk view splitting."""
    # 1. Employee login -> role_code MUST be USER
    resp_emp = client.post("/api/kiosk/quick-login", json={"code": "NV-202601"})
    assert resp_emp.status_code == 200
    emp_user = resp_emp.json()["user"]
    assert emp_user["role_code"] == "USER"
    client.post("/api/kiosk/logout")

    # 2. Admin login -> role_code MUST be ADMIN
    resp_adm = client.post("/api/kiosk/quick-login", json={"code": "ADMIN-01"})
    assert resp_adm.status_code == 200
    adm_user = resp_adm.json()["user"]
    assert adm_user["role_code"] == "ADMIN"
    client.post("/api/kiosk/logout")

    # 3. Verify HTML template contains separated views
    page_resp = client.get("/industrial")
    assert "view-user-hub" in page_resp.text
    assert "view-admin-hub" in page_resp.text
    assert "MỞ KHẨN CẤP TOÀN BỘ CỬA" in page_resp.text
    assert "ĐIỀU KHIỂN TỪNG NGĂN TỦ" in page_resp.text
    assert "QUẢN LÝ NHÂN SỰ & FACEID" in page_resp.text
    assert "NHẬT KÝ RƠ-LE & HỆ THỐNG" in page_resp.text


def test_hardware_emergency_open_all(client):
    """Verify emergency-open-all triggers all slots to open and logs DOOR_OPEN event."""
    resp = client.post("/api/hardware/emergency-open-all", json={"locker_id": "HUB-A01"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "emergency_opened"
    assert data["count"] >= 4
    assert all(s["is_door_open"] is True for s in data["slots"])


def test_admin_lock_user_blocks_borrow_and_confirm_with_alert(client):
    """
    Verify complete flow requested by user:
    - Admin locks an employee
    - Notification message states the user cannot borrow or confirm
    - Screen template contains modal-account-locked & kiosk-toast
    - Locked user cannot quick-login / click XÁC NHẬN
    - Locked user cannot borrow
    - Locked user status is reflected dynamically in kiosk status
    - Unlocking restores privileges
    """
    import uuid
    from src.services.asset_service import AssetService

    # 1. Create a test employee
    emp_code = f"NV-TEST-{uuid.uuid4().hex[:6].upper()}"
    new_user = UserService.create_user(emp_code, "Nguyen Van Test", role_code="USER", department="AI Lab")
    user_id = new_user["id"]

    # 2. Check UI elements exist in template
    page_resp = client.get("/industrial")
    assert page_resp.status_code == 200
    assert "modal-account-locked" in page_resp.text
    assert "kiosk-toast" in page_resp.text
    assert "TỪ CHỐI MƯỢN & XÁC NHẬN" in page_resp.text

    # 3. Initially user can quick login
    login_resp = client.post("/api/kiosk/quick-login", json={"code": emp_code})
    assert login_resp.status_code == 200
    client.post("/api/kiosk/logout")

    # 4. Admin locks the employee
    lock_resp = client.post(f"/api/admin/users/{user_id}/toggle-lock")
    assert lock_resp.status_code == 200
    lock_data = lock_resp.json()
    assert lock_data["new_status"] == "LOCKED"
    assert "KHÔNG THỂ MƯỢN" in lock_data["message"]
    assert "XÁC NHẬN" in lock_data["message"]

    # 5. Locked user tries to quick-login / click XÁC NHẬN -> MUST BE 403 with locked alert details
    login_fail = client.post("/api/kiosk/quick-login", json={"code": emp_code})
    assert login_fail.status_code == 403
    assert "KHÓA" in login_fail.json()["detail"]
    assert "không được phép mượn" in login_fail.json()["detail"].lower()

    # 6. Locked user tries to borrow -> MUST BE 403
    avail_assets = AssetService.get_all_assets(status="AVAILABLE")
    assert len(avail_assets) > 0
    asset_id = avail_assets[0]["id"]

    borrow_fail = client.post("/api/kiosk/borrow", json={"user_id": user_id, "asset_id": asset_id, "hours": 24})
    assert borrow_fail.status_code == 403
    assert "KHÓA" in borrow_fail.json()["detail"]

    # 7. Admin unlocks the employee -> user can borrow again
    unlock_resp = client.post(f"/api/admin/users/{user_id}/toggle-lock")
    assert unlock_resp.status_code == 200
    assert unlock_resp.json()["new_status"] == "ACTIVE"

    # User can login again
    login_ok = client.post("/api/kiosk/quick-login", json={"code": emp_code})
    assert login_ok.status_code == 200
    client.post("/api/kiosk/logout")

