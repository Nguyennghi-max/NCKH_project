"""FastAPI Web Application for NCKH_SMART_HUB_V3.
Integrated with AI FaceID & IoT / Robotics Hardware (Smart Lockers, Relay Door Control, Sensors).
Features:
- Role-Gate Landing Portal ([NHÂN VIÊN] vs [QUẢN LÝ])
- Kiosk: FaceID Camera verification, automatic Relay door opening on borrow & return, Personal history.
- Admin: Lockers management, hardware slot status monitoring & live door opening simulation,
  Assets management, User & FaceID enrollment, System logs (LOGIN, DOOR_OPEN, ADMIN_ACTION, ERROR).
"""
import os
import sys
import time
import threading
import base64
from typing import Optional, Dict, Any, List
import cv2
import numpy as np
from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Add project root to sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.models.face_engine import FaceEngine
from src.controllers.motion_controller import MotionController
from src.data.database import init_db, seed_initial_data, DB_DIR, get_db_connection
from src.data.audit_service import SystemLogService, AuditService
from src.services.asset_service import AssetService
from src.services.user_service import UserService, AVATARS_DIR

# Initialize Database & Seed
init_db()
seed_initial_data()

app = FastAPI(title="NCKH SMART HUB V3 - AI FaceID & Smart Locker Hub", version="3.1.0")

# Setup directories
TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(AVATARS_DIR, exist_ok=True)

templates = Jinja2Templates(directory=TEMPLATES_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/avatars", StaticFiles(directory=AVATARS_DIR), name="avatars")

# Core Engine Instances
face_engine = FaceEngine(
    detector_path=os.path.join(BASE_DIR, "models_cache", "face_detection_yunet_2023mar.onnx"),
    recognizer_path=os.path.join(BASE_DIR, "models_cache", "face_recognition_sface_2021dec.onnx"),
    cosine_threshold=0.363,
)
motion_ctrl = MotionController()


# Global Threading & Video Stream State
class CameraManager:
    def __init__(self):
        self.cap: Optional[cv2.VideoCapture] = None
        self.lock = threading.Lock()
        self.running = False
        self.thread: Optional[threading.Thread] = None

        self.latest_annotated_frame: Optional[np.ndarray] = None
        self.latest_raw_frame: Optional[np.ndarray] = None
        self.latest_face_crop: Optional[np.ndarray] = None
        self.latest_face_embedding: Optional[np.ndarray] = None
        self.latest_jpeg_annotated: Optional[bytes] = None
        self.latest_jpeg_raw: Optional[bytes] = None
        self.frame_id: int = 0

        self.fps: float = 0.0
        self.latency_ms: float = 0.0
        self.active_person: Optional[Dict[str, Any]] = None
        self.manual_person: Optional[Dict[str, Any]] = None
        self.manual_person_expiry: float = 0.0
        self.face_detected: bool = False
        self.last_log_time: float = 0.0

    def set_manual_person(self, person: Dict[str, Any], duration: float = 45.0):
        with self.lock:
            self.manual_person = person
            self.manual_person_expiry = time.time() + duration

    def clear_manual_person(self):
        with self.lock:
            self.manual_person = None
            self.manual_person_expiry = 0.0

    @property
    def current_person(self) -> Optional[Dict[str, Any]]:
        if self.manual_person and time.time() < self.manual_person_expiry:
            return self.manual_person
        return self.active_person

    def start(self, camera_index: int = 0):
        if self.running:
            return
        
        indices = [camera_index]
        for idx in [0, 1]:
            if idx not in indices:
                indices.append(idx)

        opened = False
        for idx in indices:
            try:
                if sys.platform == "win32":
                    self.cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
                    if not self.cap.isOpened():
                        self.cap = cv2.VideoCapture(idx)
                else:
                    self.cap = cv2.VideoCapture(idx)
                if self.cap.isOpened():
                    opened = True
                    break
            except Exception:
                pass

        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        else:
            print("[CameraManager Warning] Chua the mo webcam truc tiep.")

        self.running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap:
            self.cap.release()

    def _process_loop(self):
        prev_time = time.time()
        while self.running:
            if not self.cap or not self.cap.isOpened():
                time.sleep(0.1)
                continue

            ret, frame = self.cap.read()
            if not ret or frame is None:
                time.sleep(0.03)
                continue

            t0 = time.time()
            h, w = frame.shape[:2]
            motion_ctrl.update_frame_size(w, h)

            # Detect faces
            faces = face_engine.detect_faces(frame)
            annotated = frame.copy()

            if faces:
                self.face_detected = True
                primary_face = max(faces, key=lambda f: f["area"])
                bbox = primary_face["bbox"]
                raw_face = primary_face["raw"]

                # Extract embedding
                try:
                    embedding = face_engine.extract_embedding(frame, raw_face)
                    self.latest_face_embedding = embedding

                    # Extract face crop for registration
                    fx, fy, fw, fh = bbox
                    pad = int(min(fw, fh) * 0.15)
                    crop_y1 = max(0, fy - pad)
                    crop_y2 = min(h, fy + fh + pad)
                    crop_x1 = max(0, fx - pad)
                    crop_x2 = min(w, fx + fw + pad)
                    self.latest_face_crop = frame[crop_y1:crop_y2, crop_x1:crop_x2].copy()

                    # Match with relational database face_samples
                    pool = UserService.get_face_matching_pool()
                    match_user, score = face_engine.match_face(embedding, pool)

                    now_ts = time.time()
                    should_log_event = (now_ts - self.last_log_time) > 6.0

                    if match_user:
                        is_locked = match_user.get("user_status") == "LOCKED"
                        if is_locked:
                            self.active_person = {
                                "is_recognized": True,
                                "is_locked": True,
                                "id": match_user["user_id"],
                                "name": match_user["name"],
                                "code": match_user["employee_code"],
                                "role": match_user["role"],
                                "role_code": match_user.get("role_code", "USER"),
                                "department": match_user.get("department", ""),
                                "avatar": match_user.get("avatar", ""),
                                "confidence": round(score * 100, 1),
                                "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
                                "status_msg": "TÀI KHOẢN ĐANG BỊ KHÓA (LOCKED)",
                            }
                            box_color = (0, 0, 255)
                            label_text = f"{match_user['name']} [KHOA]"
                            if should_log_event:
                                UserService.record_login_history(
                                    user_id=match_user["user_id"],
                                    login_method="CAMERA",
                                    status="FAILED",
                                    device_info=f"KIOSK-CAM-01 (Account Locked, Sim: {round(score * 100, 1)}%)",
                                    locker_id="HUB-A01"
                                )
                                self.last_log_time = now_ts
                        else:
                            self.active_person = {
                                "is_recognized": True,
                                "is_locked": False,
                                "id": match_user["user_id"],
                                "name": match_user["name"],
                                "code": match_user["employee_code"],
                                "role": match_user["role"],
                                "role_code": match_user.get("role_code", "USER"),
                                "department": match_user.get("department", ""),
                                "avatar": match_user.get("avatar", ""),
                                "confidence": round(score * 100, 1),
                                "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
                                "status_msg": "XÁC THỰC THÀNH CÔNG",
                            }
                            box_color = (0, 220, 0)
                            label_text = f"{match_user['name']} ({round(score * 100, 1)}%)"
                            if should_log_event:
                                UserService.record_login_history(
                                    user_id=match_user["user_id"],
                                    login_method="CAMERA",
                                    status="SUCCESS",
                                    device_info=f"KIOSK-CAM-01 (FaceID, Sim: {round(score * 100, 1)}%)",
                                    locker_id="HUB-A01"
                                )
                                self.last_log_time = now_ts

                    else:
                        self.active_person = {
                            "is_recognized": False,
                            "is_locked": False,
                            "id": "UNKNOWN",
                            "name": "Người Lạ / Chưa Đăng Ký",
                            "code": "N/A",
                            "role": "Khách Chưa Định Danh",
                            "role_code": "UNKNOWN",
                            "department": "",
                            "avatar": "",
                            "confidence": round(score * 100, 1),
                            "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
                            "status_msg": "CHƯA XÁC THỰC",
                        }
                        box_color = (0, 165, 255)
                        label_text = f"Nguoi La ({round(score * 100, 1)}%)"
                        if should_log_event:
                            UserService.record_login_history(
                                user_id=None,
                                login_method="CAMERA",
                                status="FAILED",
                                device_info=f"KIOSK-CAM-01 (Unknown Face, Sim: {round(score * 100, 1)}%)",
                                locker_id="HUB-A01"
                            )
                            self.last_log_time = now_ts

                except Exception as ex:
                    print(f"[FaceProcess Error]: {ex}")
                    box_color = (0, 255, 255)
                    label_text = "Nhan dien..."

                # Draw Face Bounding Box & Label
                fx, fy, fw, fh = bbox
                cv2.rectangle(annotated, (fx, fy), (fx + fw, fy + fh), box_color, 2, lineType=cv2.LINE_AA)
                cv2.rectangle(annotated, (fx, fy - 26), (fx + fw, fy), box_color, -1)
                cv2.putText(annotated, label_text, (fx + 5, fy - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2, cv2.LINE_AA)
                cv2.putText(annotated, label_text, (fx + 5, fy - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

                # Motion direction
                motion_ctrl.compute_tracking(bbox)
                motion_ctrl.render_hud(annotated, bbox)

            else:
                self.face_detected = False
                self.active_person = None
                self.latest_face_crop = None
                self.latest_face_embedding = None
                motion_ctrl.compute_tracking(None)
                motion_ctrl.render_hud(annotated, None)

            # Performance timing
            t1 = time.time()
            self.latency_ms = round((t1 - t0) * 1000, 1)
            now = time.time()
            dt = now - prev_time
            if dt > 0:
                self.fps = round(1.0 / dt, 1)
            prev_time = now

            status_line = f"FPS: {self.fps} | Latency: {self.latency_ms}ms"
            cv2.putText(annotated, status_line, (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 180), 1, cv2.LINE_AA)

            ret_ann, buf_ann = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            ret_raw, buf_raw = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])

            with self.lock:
                self.latest_annotated_frame = annotated
                self.latest_raw_frame = frame
                self.frame_id += 1
                if ret_ann:
                    self.latest_jpeg_annotated = buf_ann.tobytes()
                if ret_raw:
                    self.latest_jpeg_raw = buf_raw.tobytes()


cam_manager = CameraManager()


@app.on_event("startup")
def startup_event():
    cam_manager.start()


@app.on_event("shutdown")
def shutdown_event():
    cam_manager.stop()


# ---------------------- PAGE ROUTES ----------------------

@app.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/industrial", response_class=HTMLResponse)
@app.get("/kiosk-touch", response_class=HTMLResponse)
async def get_industrial_kiosk(request: Request):
    return templates.TemplateResponse(request=request, name="industrial_kiosk.html")


def generate_frames(raw: bool = False):
    blank_bytes = None
    try:
        while True:
            with cam_manager.lock:
                frame_bytes = cam_manager.latest_jpeg_raw if raw else cam_manager.latest_jpeg_annotated

            if frame_bytes is None:
                if blank_bytes is None:
                    blank = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(blank, "Dang khoi tao camera...", (160, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
                    ret, buffer = cv2.imencode(".jpg", blank)
                    if ret:
                        blank_bytes = buffer.tobytes()
                out = blank_bytes or b""
            else:
                out = frame_bytes

            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + out + b"\r\n")
            time.sleep(0.033)
    except GeneratorExit:
        pass
    except Exception:
        pass


@app.get("/video_feed")
@app.get("/api/stream")
async def video_feed(raw: bool = False):
    """Multipart live video stream supporting both /video_feed and /api/stream endpoints."""
    return StreamingResponse(
        generate_frames(raw=raw),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


# ---------------------- AUTH & CREDENTIALS APIs ----------------------

@app.get("/api/auth/camera-check")
async def check_admin_camera_status():
    """Live camera status check specifically for Admin portal login."""
    person = cam_manager.active_person
    is_admin = False
    if person and person.get("is_recognized") and not person.get("is_locked"):
        is_admin = person.get("role_code") in ["ADMIN", "SUB_ADMIN"]
    return JSONResponse({
        "detected": cam_manager.face_detected,
        "person": person,
        "is_admin": is_admin
    })


@app.post("/api/auth/camera-login")
async def auth_camera_login():
    """Authenticate administrator or sub-admin directly via Camera FaceID."""
    person = cam_manager.active_person
    if not person or not person.get("is_recognized"):
        raise HTTPException(status_code=400, detail="Chưa nhận diện được khuôn mặt trước camera! Vui lòng nhìn thẳng vào camera.")

    if person.get("is_locked"):
        raise HTTPException(status_code=403, detail="Tài khoản quản trị viên này đang bị KHÓA (LOCKED)!")

    role_code = person.get("role_code", "")
    if role_code not in ["ADMIN", "SUB_ADMIN"]:
        raise HTTPException(
            status_code=403,
            detail=f"Nhân viên '{person['name']}' ({person.get('role', 'USER')}) không có quyền truy cập Cổng Quản Lý!"
        )

    # Success Log
    SystemLogService.log(
        log_type="LOGIN",
        user_id=person["id"],
        locker_id="HUB-A01",
        details={
            "method": "CAMERA_FACEID",
            "status": "SUCCESS",
            "role": role_code,
            "confidence": person.get("confidence"),
            "device": "Web Admin (Camera Check)"
        }
    )

    return JSONResponse({
        "valid": True,
        "token": f"admin-face-{person['id']}-{int(time.time())}",
        "user": {
            "id": person["id"],
            "full_name": person["name"],
            "employee_code": person["code"],
            "role_code": role_code,
            "role_name": person["role"],
            "department": person.get("department", ""),
            "avatar": person.get("avatar", ""),
        }
    })


@app.post("/api/auth/login")
async def auth_login(payload: Dict[str, Any]):
    """Verify administrator or sub-admin credentials (username + password)."""
    username = payload.get("username", "")
    password = payload.get("password", "")
    device_info = payload.get("device_info", "Trình duyệt Web (Admin Portal)")

    if not username or not password:
        raise HTTPException(status_code=400, detail="Vui lòng nhập tên đăng nhập và mật khẩu!")

    try:
        user = UserService.verify_credentials(username=username, plain_password=password, device_info=device_info)
        return JSONResponse({
            "valid": True,
            "token": f"auth-{user['id']}-{int(time.time())}",
            "user": user,
        })
    except ValueError as ve:
        raise HTTPException(status_code=401, detail=str(ve))
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi xác thực: {ex}")


@app.post("/api/admin/verify-pin")
async def verify_admin_pin(payload: Dict[str, Any]):
    """Backward compatible PIN route that proxies to admin & deputy admin credentials."""
    pin = str(payload.get("pin", "")).strip()
    if pin in ["admin123", "admin"]:
        try:
            user = UserService.verify_credentials("admin", "admin123", device_info="Web Admin (Fast Login)")
            return JSONResponse({"valid": True, "token": "admin-session-authenticated", "user": user})
        except Exception:
            return JSONResponse({"valid": True, "token": "admin-session-authenticated"})
    elif pin in ["subadmin123", "subadmin"]:
        try:
            user = UserService.verify_credentials("subadmin", "subadmin123", device_info="Web SubAdmin (Fast Login)")
            return JSONResponse({"valid": True, "token": "admin-session-authenticated", "user": user})
        except Exception:
            return JSONResponse({"valid": True, "token": "admin-session-authenticated"})
    return JSONResponse({"valid": False, "message": "Mã PIN không chính xác! (Trưởng: admin123 | Phó: subadmin123)"}, status_code=401)


# ---------------------- KIOSK (USER) APIs ----------------------

@app.get("/api/kiosk/status")
async def get_kiosk_status():
    """Live Kiosk status: recognized person, active borrows, available assets, and telemetry."""
    person = cam_manager.current_person

    # Dynamically verify DB status in case admin toggled lock for this person
    if person and person.get("id") and person.get("id") != "UNKNOWN":
        db_user = UserService.get_user_by_id(person["id"])
        if db_user:
            is_locked = db_user.get("status") == "LOCKED"
            person["is_locked"] = is_locked
            if is_locked:
                person["status_msg"] = "TÀI KHOẢN ĐANG BỊ KHÓA (LOCKED)"
                if cam_manager.manual_person and cam_manager.manual_person.get("id") == person["id"]:
                    cam_manager.clear_manual_person()

    active_borrows = []
    if person and person.get("is_recognized") and not person.get("is_locked"):
        active_borrows = AssetService.get_user_active_borrows(person["id"])

    available_assets = AssetService.get_all_assets(status="AVAILABLE")
    lockers = AssetService.get_all_lockers()
    telemetry = motion_ctrl.get_telemetry()

    return JSONResponse({
        "person": person,
        "active_borrows": active_borrows,
        "available_assets": available_assets,
        "lockers": lockers,
        "telemetry": telemetry,
        "face_detected": cam_manager.face_detected,
        "metrics": {
            "fps": cam_manager.fps,
            "latency_ms": cam_manager.latency_ms,
        }
    })


@app.get("/api/kiosk/my-history")
async def get_my_history(user_id: str):
    """Retrieve personal borrow history of the authenticated employee."""
    if not user_id:
        raise HTTPException(status_code=400, detail="Thiếu user_id")

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT t.id, t.transaction_code, t.borrow_time, t.expected_return_time, t.actual_return_time, t.status,
           a.asset_code, a.asset_name, a.category, a.image_url,
           bs.slot_number as borrow_slot_number, bl.locker_code as borrow_locker_code,
           rs.slot_number as return_slot_number, rl.locker_code as return_locker_code
    FROM borrow_transactions t
    JOIN assets a ON t.asset_id = a.id
    LEFT JOIN locker_slots bs ON t.borrow_slot_id = bs.id
    LEFT JOIN lockers bl ON bs.locker_id = bl.id
    LEFT JOIN locker_slots rs ON t.return_slot_id = rs.id
    LEFT JOIN lockers rl ON rs.locker_id = rl.id
    WHERE t.user_id = ?
    ORDER BY t.borrow_time DESC
    LIMIT 50;
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    return JSONResponse({"history": [dict(r) for r in rows]})


@app.post("/api/kiosk/borrow")
async def kiosk_borrow_asset(payload: Dict[str, Any]):
    """Execute borrow request from Kiosk and trigger door open."""
    user_id = payload.get("user_id")
    asset_id = payload.get("asset_id")
    hours = payload.get("hours", 24)

    if not user_id or not asset_id:
        raise HTTPException(status_code=400, detail="Thiếu thông tin user_id hoặc asset_id!")

    try:
        res = AssetService.borrow_device(user_id=user_id, asset_id=asset_id, duration_hours=hours)
        return JSONResponse({"status": "success", "data": res})
    except ValueError as ve:
        status_code = 403 if "KHÓA" in str(ve) else 400
        raise HTTPException(status_code=status_code, detail=str(ve))
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {ex}")


@app.post("/api/kiosk/return")
async def kiosk_return_asset(payload: Dict[str, Any]):
    """Execute return request from Kiosk into a locker slot."""
    transaction_id = payload.get("transaction_id")
    return_slot_id = payload.get("return_slot_id")

    if not transaction_id:
        raise HTTPException(status_code=400, detail="Thiếu thông tin transaction_id!")

    try:
        res = AssetService.return_device(transaction_id=transaction_id, return_slot_id=return_slot_id)
        return JSONResponse({"status": "success", "data": res})
    except ValueError as ve:
        status_code = 403 if "KHÓA" in str(ve) else 400
        raise HTTPException(status_code=status_code, detail=str(ve))
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {ex}")


@app.post("/api/kiosk/quick-login")
async def kiosk_quick_login(payload: Dict[str, Any]):
    """Authenticate an employee or admin via PIN code or Employee Code on the touch keypad."""
    code = payload.get("code") or payload.get("pin") or payload.get("employee_code")
    if not code:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã nhân viên hoặc Mã PIN!")

    user = UserService.get_user_by_code_or_pin(str(code))
    if not user:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy nhân viên với mã '{code}'!")

    if user.get("status") == "LOCKED":
        raise HTTPException(
            status_code=403,
            detail=f"Tài khoản của nhân viên '{user['full_name']}' ({user['employee_code']}) đang bị KHÓA! Bạn không được phép mượn thiết bị hay xác nhận."
        )

    person_dict = {
        "is_recognized": True,
        "is_locked": False,
        "id": user["id"],
        "name": user["full_name"],
        "code": user["employee_code"],
        "role": user.get("role_name", "Nhân viên"),
        "role_code": user.get("role_code", "USER"),
        "department": user.get("department", ""),
        "avatar": user.get("avatar", ""),
        "confidence": 100.0,
        "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
        "status_msg": "XÁC THỰC MÃ PIN / THẺ THÀNH CÔNG",
    }
    # Keep session active for 60 seconds of touch interaction
    cam_manager.set_manual_person(person_dict, duration=60.0)

    # Record login
    UserService.record_login_history(
        user_id=user["id"],
        login_method="PIN_CODE",
        status="SUCCESS",
        device_info="KIOSK-TOUCH-8INCH (Touch Numpad)",
        locker_id="HUB-A01"
    )

    return JSONResponse({
        "status": "success",
        "user": person_dict,
        "message": f"Xin chào {user['full_name']}! Đăng nhập thành công."
    })


@app.post("/api/camera/capture-recognize")
@app.post("/api/kiosk/capture-recognize")
async def capture_and_recognize(payload: Optional[Dict[str, Any]] = None):
    """
    Take a crisp snapshot from live camera (or decode uploaded frame),
    detect face, extract 128D SFace embedding, match against database pool,
    and activate recognized user session.
    """
    frame = None
    data_uri = (payload or {}).get("image_base64")

    if data_uri:
        try:
            frame = UserService.decode_image(data_uri)
        except Exception as e:
            print(f"[CaptureRecognize Decode Error]: {e}")

    if frame is None:
        with cam_manager.lock:
            if cam_manager.latest_raw_frame is not None:
                frame = cam_manager.latest_raw_frame.copy()
            elif cam_manager.cap and cam_manager.cap.isOpened():
                ret, cam_frame = cam_manager.cap.read()
                if ret and cam_frame is not None:
                    frame = cam_frame.copy()

    if frame is None:
        raise HTTPException(
            status_code=400,
            detail="Không nhận được tín hiệu hình ảnh từ Camera! Vui lòng kiểm tra lại thiết bị webcam."
        )

    # Detect faces
    faces = face_engine.detect_faces(frame)
    if not faces:
        return JSONResponse({
            "status": "no_face",
            "detected": False,
            "recognized": False,
            "message": "Không phát hiện được khuôn mặt trước camera! Vui lòng đứng chính diện, đủ ánh sáng và nhìn thẳng vào camera."
        })

    # Select primary face (largest area)
    primary_face = max(faces, key=lambda f: f["area"])
    bbox = primary_face["bbox"]
    raw_face = primary_face["raw"]

    # Extract 128D embedding
    try:
        embedding = face_engine.extract_embedding(frame, raw_face)
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi trích xuất đặc trưng khuôn mặt: {ex}")

    # Generate face crop & base64 preview
    h, w = frame.shape[:2]
    fx, fy, fw, fh = bbox
    pad = int(min(fw, fh) * 0.15)
    crop_y1 = max(0, fy - pad)
    crop_y2 = min(h, fy + fh + pad)
    crop_x1 = max(0, fx - pad)
    crop_x2 = min(w, fx + fw + pad)
    face_crop = frame[crop_y1:crop_y2, crop_x1:crop_x2].copy()

    # Cache latest face in cam_manager so 1-click enrollment can use it immediately
    with cam_manager.lock:
        cam_manager.latest_face_embedding = embedding
        cam_manager.latest_face_crop = face_crop
        cam_manager.face_detected = True

    ret_crop, buf_crop = cv2.imencode(".jpg", face_crop, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    crop_b64 = "data:image/jpeg;base64," + base64.b64encode(buf_crop.tobytes()).decode("utf-8") if ret_crop else ""

    ret_raw, buf_raw = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    raw_b64 = "data:image/jpeg;base64," + base64.b64encode(buf_raw.tobytes()).decode("utf-8") if ret_raw else ""

    # Match with database pool
    pool = UserService.get_face_matching_pool(force_refresh=True)
    match_user, score = face_engine.match_face(embedding, pool)

    if match_user:
        is_locked = match_user.get("user_status") == "LOCKED"
        if is_locked:
            UserService.record_login_history(
                user_id=match_user["user_id"],
                login_method="CAMERA",
                status="FAILED",
                device_info=f"KIOSK-CAM-CAPTURE (Account Locked, Sim: {round(score * 100, 1)}%)",
                locker_id="HUB-A01"
            )
            return JSONResponse({
                "status": "locked",
                "detected": True,
                "recognized": True,
                "is_locked": True,
                "user": {
                    "id": match_user["user_id"],
                    "name": match_user["name"],
                    "code": match_user["employee_code"],
                    "role": match_user["role"],
                    "role_code": match_user.get("role_code", "USER"),
                    "department": match_user.get("department", ""),
                    "avatar": match_user.get("avatar", ""),
                },
                "score": round(score * 100, 1),
                "crop_image": crop_b64,
                "snapshot_image": raw_b64,
                "message": f"Tài khoản của nhân viên '{match_user['name']}' ({match_user['employee_code']}) đang bị KHÓA! Bạn không được phép mượn thiết bị hay xác nhận."
            })

        # Success Match
        person_dict = {
            "is_recognized": True,
            "is_locked": False,
            "id": match_user["user_id"],
            "name": match_user["name"],
            "code": match_user["employee_code"],
            "role": match_user["role"],
            "role_code": match_user.get("role_code", "USER"),
            "department": match_user.get("department", ""),
            "avatar": match_user.get("avatar", ""),
            "confidence": round(score * 100, 1),
            "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
            "status_msg": "XÁC THỰC THÀNH CÔNG (CHỤP CAMERA)",
        }
        cam_manager.set_manual_person(person_dict, duration=60.0)
        UserService.record_login_history(
            user_id=match_user["user_id"],
            login_method="CAMERA",
            status="SUCCESS",
            device_info=f"KIOSK-CAM-CAPTURE (FaceID, Sim: {round(score * 100, 1)}%)",
            locker_id="HUB-A01"
        )
        return JSONResponse({
            "status": "recognized",
            "detected": True,
            "recognized": True,
            "is_locked": False,
            "user": person_dict,
            "score": round(score * 100, 1),
            "crop_image": crop_b64,
            "snapshot_image": raw_b64,
            "message": f"Nhận diện thành công: {match_user['name']} ({round(score * 100, 1)}% khớp)"
        })

    # Unrecognized / Stranger / Empty pool
    unregistered_accounts = [
        {"id": u["id"], "name": u["full_name"], "code": u["employee_code"], "role": u["role_name"]}
        for u in UserService.get_all_users()
        if u.get("face_samples_count", 0) == 0 and u.get("status") == "ACTIVE"
    ]
    UserService.record_login_history(
        user_id=None,
        login_method="CAMERA",
        status="FAILED",
        device_info=f"KIOSK-CAM-CAPTURE (Unknown Face, Best Sim: {round(score * 100, 1)}%)",
        locker_id="HUB-A01"
    )
    return JSONResponse({
        "status": "unknown",
        "detected": True,
        "recognized": False,
        "is_locked": False,
        "score": round(score * 100, 1),
        "crop_image": crop_b64,
        "snapshot_image": raw_b64,
        "unregistered_accounts": unregistered_accounts,
        "message": f"Khuôn mặt chưa được đăng ký trong hệ thống! (Độ tương đồng cao nhất: {round(score * 100, 1)}%)"
    })


@app.post("/api/kiosk/snap-face")
async def kiosk_snap_face():
    """
    Capture a crisp snapshot from the live camera for enrollment preview & verification.
    Detects face, generates crop, and returns base64 images so user can review before registering.
    """
    frame = None
    with cam_manager.lock:
        if cam_manager.latest_raw_frame is not None:
            frame = cam_manager.latest_raw_frame.copy()
        elif cam_manager.cap and cam_manager.cap.isOpened():
            ret, cam_frame = cam_manager.cap.read()
            if ret and cam_frame is not None:
                frame = cam_frame.copy()

    if frame is None:
        raise HTTPException(
            status_code=400,
            detail="Không nhận được hình ảnh từ Camera! Vui lòng kiểm tra thiết bị webcam."
        )

    faces = face_engine.detect_faces(frame)
    if not faces:
        ret_frame, buf_frame = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        raw_b64 = "data:image/jpeg;base64," + base64.b64encode(buf_frame.tobytes()).decode("utf-8") if ret_frame else ""
        return JSONResponse({
            "status": "no_face",
            "detected": False,
            "snapshot_image": raw_b64,
            "message": "Không phát hiện khuôn mặt! Vui lòng đứng chính diện, đủ ánh sáng và nhìn vào camera."
        })

    primary_face = max(faces, key=lambda f: f["area"])
    bbox = primary_face["bbox"]
    h, w = frame.shape[:2]
    fx, fy, fw, fh = bbox
    pad = int(min(fw, fh) * 0.20)
    crop_y1 = max(0, fy - pad)
    crop_y2 = min(h, fy + fh + pad)
    crop_x1 = max(0, fx - pad)
    crop_x2 = min(w, fx + fw + pad)
    face_crop = frame[crop_y1:crop_y2, crop_x1:crop_x2].copy()

    ret_crop, buf_crop = cv2.imencode(".jpg", face_crop, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    crop_b64 = "data:image/jpeg;base64," + base64.b64encode(buf_crop.tobytes()).decode("utf-8") if ret_crop else ""

    ret_frame, buf_frame = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    raw_b64 = "data:image/jpeg;base64," + base64.b64encode(buf_frame.tobytes()).decode("utf-8") if ret_frame else ""

    with cam_manager.lock:
        cam_manager.latest_face_crop = face_crop
        cam_manager.face_detected = True

    return JSONResponse({
        "status": "success",
        "detected": True,
        "crop_image": crop_b64,
        "snapshot_image": raw_b64,
        "bbox": bbox,
        "message": "Đã chụp ảnh khuôn mặt thành công! Bạn có thể xem trước và xác nhận lưu FaceID."
    })


@app.post("/api/camera/assign-captured-face")
async def assign_captured_face(payload: Dict[str, Any]):
    """Assign the most recently captured face to an existing user (Admin, Phó phòng, or Employee)."""
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="Vui lòng chọn tài khoản cần gán khuôn mặt!")

    with cam_manager.lock:
        embedding = cam_manager.latest_face_embedding
        crop = cam_manager.latest_face_crop

    if embedding is None or crop is None:
        raise HTTPException(
            status_code=400,
            detail="Chưa có mẫu ảnh chụp khuôn mặt gần nhất! Vui lòng bấm 'Chụp để nhận diện' trước khi gán."
        )

    try:
        res = UserService.register_face_sample(
            user_id=user_id,
            embedding=embedding,
            face_crop_image=crop,
            model_version="OpenCV-SFace-128D",
            admin_id="USR-ADMIN-01",
        )
        user = UserService.get_user_by_id(user_id) or {}
        return JSONResponse({
            "status": "success",
            "message": f"Đã gán thành công FaceID cho '{user.get('full_name', user_id)}'! Bây giờ bạn có thể nhận diện ngay bằng Camera.",
            "user": user,
            "sample": res,
        })
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@app.post("/api/kiosk/quick-enroll")
async def kiosk_quick_enroll(payload: Dict[str, Any]):
    """Instantly enroll a new face right at the kiosk camera screen."""
    emp_code = (payload.get("employee_code") or "").strip()
    full_name = (payload.get("full_name") or "").strip()
    dept = (payload.get("department") or "Phòng Vận Hành").strip()
    image_b64 = (payload.get("image_base64") or payload.get("image_b64") or "").strip()

    if not emp_code or not full_name:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã nhân viên và Họ tên!")

    img_to_register = None
    if image_b64:
        try:
            img_to_register = UserService.decode_image(image_b64)
        except Exception as e:
            print(f"[QuickEnroll Decode Error]: {e}")

    if img_to_register is None:
        with cam_manager.lock:
            crop = cam_manager.latest_face_crop
            frame = cam_manager.latest_raw_frame

        if crop is not None:
            img_to_register = crop
        elif frame is not None:
            img_to_register = frame

    if img_to_register is None:
        raise HTTPException(
            status_code=400,
            detail="Không tìm thấy khuôn mặt trước camera! Vui lòng đứng đối diện camera màn hình và bấm chụp ảnh xác nhận."
        )

    try:
        user = UserService.get_user_by_code_or_pin(emp_code)
        if not user:
            created = UserService.create_user(
                employee_code=emp_code,
                full_name=full_name,
                role_code="USER",
                department=dept,
                admin_id="USR-ADMIN-01"
            )
            user_id = created["id"]
        else:
            user_id = user["id"]

        enroll_res = UserService.register_face_from_image(
            user_id=user_id,
            image_data=img_to_register,
            face_engine=face_engine,
            admin_id="USR-ADMIN-01"
        )

        person_dict = {
            "is_recognized": True,
            "is_locked": False,
            "id": user_id,
            "name": full_name,
            "code": emp_code,
            "role": "Nhân viên",
            "role_code": "USER",
            "department": dept,
            "avatar": enroll_res.get("sample", {}).get("image_path", ""),
            "confidence": enroll_res.get("confidence", 95.0),
            "last_seen": time.strftime("%H:%M:%S %d/%m/%Y"),
            "status_msg": "ĐĂNG KÝ VÀ XÁC THỰC THÀNH CÔNG",
        }
        cam_manager.set_manual_person(person_dict, duration=60.0)

        return JSONResponse({
            "status": "success",
            "user": person_dict,
            "confidence": enroll_res.get("confidence", 95.0),
            "message": f"Đăng ký khuôn mặt cho {full_name} ({emp_code}) thành công!"
        })
    except Exception as ex:
        raise HTTPException(status_code=400, detail=f"Lỗi đăng ký FaceID: {ex}")


@app.post("/api/kiosk/logout")
async def kiosk_logout():
    """Clear manual touch login session."""
    cam_manager.clear_manual_person()
    return JSONResponse({"status": "logged_out", "message": "Đã kết thúc phiên làm việc."})


# ---------------------- ADMIN LOCKERS & SLOTS APIs ----------------------

@app.get("/api/admin/lockers")
async def get_admin_lockers():
    """List all smart storage lockers."""
    lockers = AssetService.get_all_lockers()
    return JSONResponse({"lockers": lockers})


@app.post("/api/admin/lockers")
async def create_admin_locker(payload: Dict[str, Any]):
    """Create a new smart locker station with hardware slots."""
    code = payload.get("locker_code")
    loc = payload.get("location") or payload.get("location_name")
    mac = payload.get("mac_address")
    slots = payload.get("total_slots", 4)

    if not code or not loc:
        raise HTTPException(status_code=400, detail="Mã tủ và vị trí là bắt buộc!")

    try:
        res = AssetService.create_locker(
            locker_code=code,
            location=loc,
            mac_address=mac,
            total_slots=int(slots),
            admin_id="USR-ADMIN-01"
        )
        return JSONResponse({"status": "created", "locker": res})
    except Exception as ex:
        raise HTTPException(status_code=400, detail=f"Không thể tạo tủ: {ex}")


@app.put("/api/admin/lockers/{locker_id}/status")
async def update_admin_locker_status(locker_id: str, payload: Dict[str, Any]):
    """Update locker operational status."""
    new_status = payload.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="Thiếu trạng thái mới!")

    success = AssetService.update_locker_status(locker_id, new_status, admin_id="USR-ADMIN-01")
    if not success:
        raise HTTPException(status_code=404, detail="Không tìm thấy tủ đồ!")
    return JSONResponse({"status": "updated", "locker_id": locker_id, "new_status": new_status})


@app.get("/api/admin/lockers/{locker_id}/slots")
async def get_admin_locker_slots(locker_id: str):
    """Retrieve all physical slots of a locker station."""
    slots = AssetService.get_slots_by_locker(locker_id)
    return JSONResponse({"slots": slots})


@app.post("/api/hardware/slots/{slot_id}/toggle-door")
async def toggle_slot_door_relay(slot_id: str, payload: Dict[str, Any]):
    """Simulate hardware door open/close via Relay / GPIO trigger."""
    is_open = payload.get("is_open", True)
    try:
        res = AssetService.toggle_slot_door(slot_id=slot_id, is_open=is_open, user_id="USR-ADMIN-01")
        return JSONResponse({"status": "success", "slot": res})
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


@app.post("/api/hardware/emergency-open-all")
async def emergency_open_all_slots(payload: Optional[Dict[str, Any]] = None):
    """Emergency master release: Triggers Relay door opening for ALL slots of the locker."""
    locker_id = (payload or {}).get("locker_id", "HUB-A01")
    slots = AssetService.get_slots_by_locker(locker_id)
    results = []
    for s in slots:
        res = AssetService.toggle_slot_door(s["id"], is_open=True, user_id="USR-ADMIN-01")
        results.append(res)

    SystemLogService.log(
        log_type="DOOR_OPEN",
        user_id="USR-ADMIN-01",
        locker_id=locker_id,
        details={
            "action": "EMERGENCY_OPEN_ALL",
            "slots_count": len(slots),
            "message": f"KÍCH HOẠT MỞ KHẨN CẤP TOÀN BỘ {len(slots)} NGĂN TỦ TẠI {locker_id} BẰNG RƠ-LE"
        }
    )
    return JSONResponse({"status": "emergency_opened", "slots": results, "count": len(results)})


# ---------------------- ADMIN ASSET MANAGEMENT APIs ----------------------

@app.get("/api/admin/assets")
async def get_admin_assets(status: Optional[str] = None, category: Optional[str] = None, locker_id: Optional[str] = None):
    assets = AssetService.get_all_assets(status=status, category=category, locker_id=locker_id)
    return JSONResponse({"assets": assets})


@app.post("/api/admin/assets")
async def create_admin_asset(payload: Dict[str, Any]):
    code = payload.get("asset_code")
    name = payload.get("asset_name")
    cat = payload.get("category")
    slot_id = payload.get("current_slot_id")
    note = payload.get("condition_note", "")
    img = payload.get("image_url", "")

    if not code or not name or not cat:
        raise HTTPException(status_code=400, detail="Mã thiết bị, tên và danh mục là bắt buộc!")

    try:
        res = AssetService.create_asset(
            asset_code=code,
            asset_name=name,
            category=cat,
            current_slot_id=slot_id,
            condition_note=note,
            image_url=img,
            admin_id="USR-ADMIN-01",
        )
        return JSONResponse({"status": "created", "asset": res})
    except Exception as ex:
        raise HTTPException(status_code=400, detail=f"Không thể tạo thiết bị: {ex}")


@app.put("/api/admin/assets/{asset_id}/status")
async def update_admin_asset_status(asset_id: str, payload: Dict[str, Any]):
    new_status = payload.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="Thiếu trạng thái mới!")

    success = AssetService.update_asset_status(asset_id, new_status, admin_id="USR-ADMIN-01")
    if not success:
        raise HTTPException(status_code=404, detail="Không tìm thấy thiết bị!")
    return JSONResponse({"status": "updated", "asset_id": asset_id, "new_status": new_status})


@app.delete("/api/admin/assets/{asset_id}")
async def delete_admin_asset(asset_id: str):
    """Delete an asset."""
    success = AssetService.delete_asset(asset_id, admin_id="USR-ADMIN-01")
    if not success:
        raise HTTPException(status_code=404, detail="Thiết bị không tồn tại!")
    return JSONResponse({"status": "deleted", "id": asset_id})


# ---------------------- ADMIN USER MANAGEMENT APIs ----------------------

@app.get("/api/admin/users")
async def get_admin_users():
    users = UserService.get_all_users()
    return JSONResponse({"users": users})


@app.get("/api/camera/face-status")
async def get_camera_face_status():
    """Live status of camera face detection for FaceID preview and registration test."""
    detected = cam_manager.face_detected
    has_sample = (cam_manager.latest_face_embedding is not None and cam_manager.latest_face_crop is not None)
    person = cam_manager.active_person
    return JSONResponse({
        "detected": detected,
        "has_sample": has_sample,
        "person": person,
        "fps": cam_manager.fps,
        "latency_ms": cam_manager.latency_ms,
    })


@app.post("/api/admin/users")
async def create_admin_user(payload: Dict[str, Any]):
    emp_code = payload.get("employee_code")
    full_name = payload.get("full_name")
    dept = payload.get("department", "")
    role = payload.get("role", "USER")
    username = payload.get("username")
    password = payload.get("password")
    auto_enroll_face = payload.get("auto_enroll_face", False)

    if not emp_code or not full_name:
        raise HTTPException(status_code=400, detail="Mã nhân viên và Họ tên là bắt buộc!")

    try:
        res = UserService.create_user(
            employee_code=emp_code,
            full_name=full_name,
            role_code=role,
            username=username,
            password=password,
            department=dept,
            admin_id="USR-ADMIN-01",
        )

        face_enrolled = False
        face_msg = "Đã lưu thông tin nhân sự thành công!"

        if auto_enroll_face:
            if cam_manager.latest_face_embedding is not None and cam_manager.latest_face_crop is not None:
                UserService.register_face_sample(
                    user_id=res["id"],
                    embedding=cam_manager.latest_face_embedding,
                    face_crop_image=cam_manager.latest_face_crop,
                    model_version="OpenCV-SFace-128D",
                    admin_id="USR-ADMIN-01",
                )
                face_enrolled = True
                face_msg = f"Đã tạo hồ sơ cho {full_name} và ĐĂNG KÝ MẪU FACEID thành công từ Camera!"
            else:
                face_msg = f"Đã tạo hồ sơ cho {full_name}, tuy nhiên tại thời điểm bấm lưu chưa bắt được khuôn mặt rõ trước camera. Bạn có thể bấm 'Gán FaceID' sau khi nhân viên đứng trước camera."

        return JSONResponse({
            "status": "created",
            "user": res,
            "face_enrolled": face_enrolled,
            "message": face_msg
        })
    except Exception as ex:
        raise HTTPException(status_code=400, detail=f"Lỗi tạo người dùng: {ex}")


@app.post("/api/admin/users/{user_id}/toggle-lock")
async def toggle_admin_user_lock(user_id: str):
    try:
        res = UserService.toggle_user_lock(user_id, admin_id="USR-ADMIN-01")
        new_status = res.get("status")
        user_info = UserService.get_user_by_id(user_id) or {}
        user_name = user_info.get("full_name", "Nhân viên")
        emp_code = user_info.get("employee_code", "")

        # If locked user is currently logged in at kiosk, clear session immediately!
        if new_status == "LOCKED":
            if cam_manager.manual_person and cam_manager.manual_person.get("id") == user_id:
                cam_manager.clear_manual_person()
            if cam_manager.active_person and cam_manager.active_person.get("id") == user_id:
                cam_manager.active_person["is_locked"] = True
                cam_manager.active_person["status_msg"] = "TÀI KHOẢN ĐANG BỊ KHÓA (LOCKED)"

        message = (
            f"Đã KHÓA tài khoản nhân viên {user_name} ({emp_code}) thành công. Nhân viên này sẽ KHÔNG THỂ MƯỢN hoặc XÁC NHẬN trên hệ thống nữa!"
            if new_status == "LOCKED"
            else f"Đã MỞ KHÓA tài khoản nhân viên {user_name} ({emp_code}) thành công. Nhân viên có thể mượn thiết bị và xác nhận bình thường."
        )

        return JSONResponse({
            "status": "success",
            "data": res,
            "user": user_info,
            "new_status": new_status,
            "message": message
        })
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@app.delete("/api/admin/users/{user_id}")
async def delete_admin_user(user_id: str):
    """Remove user from system."""
    try:
        success = UserService.delete_user(user_id, admin_id="USR-ADMIN-01")
        if not success:
            raise HTTPException(status_code=404, detail="Nhân viên không tồn tại!")
        return JSONResponse({"status": "deleted", "id": user_id})
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@app.post("/api/admin/users/{user_id}/register-face")
async def register_user_face_from_webcam(user_id: str):
    if cam_manager.latest_face_embedding is None or cam_manager.latest_face_crop is None:
        raise HTTPException(status_code=400, detail="Hiện tại chưa phát hiện được khuôn mặt rõ trước camera! Vui lòng nhìn thẳng vào camera và thử lại.")

    try:
        res = UserService.register_face_sample(
            user_id=user_id,
            embedding=cam_manager.latest_face_embedding,
            face_crop_image=cam_manager.latest_face_crop,
            model_version="OpenCV-SFace-128D",
            admin_id="USR-ADMIN-01",
        )
        return JSONResponse({
            "status": "enrolled",
            "sample": res,
            "message": "Đã chụp và lưu mẫu khuôn mặt (FaceID) thành công!"
        })
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


@app.post("/api/admin/users/{user_id}/upload-face")
async def upload_user_face_image(user_id: str, file: UploadFile = File(...)):
    """Enroll a user's FaceID by uploading a clear frontal photo."""
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Tệp ảnh tải lên bị rỗng!")

        result = UserService.register_face_from_image(
            user_id=user_id,
            image_data=content,
            face_engine=face_engine,
            admin_id="USR-ADMIN-01",
        )
        return JSONResponse({
            "status": "enrolled",
            "sample": result,
            "message": f"Đã nạp ảnh chính diện và trích xuất FaceID thành công! (Độ tin cậy: {result['confidence']}%)"
        })
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý ảnh: {ex}")


@app.post("/api/faces/verify-image")
async def verify_face_by_image(file: UploadFile = File(...)):
    """Verify person identity by uploading a test/captured image."""
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Tệp ảnh xác minh bị rỗng!")

        result = UserService.verify_face_image(
            image_data=content,
            face_engine=face_engine,
            record_history=True,
        )
        return JSONResponse(result)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Lỗi xác minh ảnh: {ex}")


@app.post("/api/faces/detect-preview")
async def detect_face_preview(file: UploadFile = File(...)):
    """Quick face preview and quality check on uploaded image before enrolling."""
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Tệp ảnh rỗng!")

        img = UserService.decode_image(content)
        h, w = img.shape[:2]
        if max(h, w) > 1280:
            scale = 1280.0 / max(h, w)
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]

        faces = face_engine.detect_faces(img)
        if not faces:
            return JSONResponse({"detected": False, "message": "Không tìm thấy khuôn mặt trong ảnh!"})

        primary = max(faces, key=lambda f: f["area"])
        return JSONResponse({
            "detected": True,
            "faces_count": len(faces),
            "bbox": primary["bbox"],
            "score": round(primary["score"] * 100, 1),
            "message": f"Phát hiện {len(faces)} khuôn mặt (Độ nét: {round(primary['score'] * 100, 1)}%)"
        })
    except Exception as ex:
        return JSONResponse({"detected": False, "message": str(ex)})


@app.post("/api/admin/users/create-with-photo")
async def create_user_with_photo(
    employee_code: str = Form(...),
    full_name: str = Form(...),
    department: str = Form(""),
    role: str = Form("USER"),
    username: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
):
    """Create user and optionally enroll FaceID directly from an uploaded frontal photo."""
    try:
        res = UserService.create_user(
            employee_code=employee_code,
            full_name=full_name,
            role_code=role,
            username=username,
            password=password,
            department=department,
            admin_id="USR-ADMIN-01",
        )

        face_enrolled = False
        face_msg = "Đã lưu thông tin nhân sự thành công!"

        if photo is not None and photo.filename:
            photo_bytes = await photo.read()
            if len(photo_bytes) > 0:
                enroll_res = UserService.register_face_from_image(
                    user_id=res["id"],
                    image_data=photo_bytes,
                    face_engine=face_engine,
                    admin_id="USR-ADMIN-01",
                )
                face_enrolled = True
                face_msg = f"Đã tạo hồ sơ cho {full_name} và nạp ảnh FaceID thành công! (Độ tin cậy: {enroll_res['confidence']}%)"

        return JSONResponse({
            "status": "created",
            "user": res,
            "face_enrolled": face_enrolled,
            "message": face_msg
        })
    except Exception as ex:
        raise HTTPException(status_code=400, detail=f"Lỗi: {ex}")


@app.post("/api/admin/dataset/import-folder")
async def import_dataset_folder(payload: Optional[Dict[str, Any]] = None):
    """Batch import photos from a dataset folder into the system."""
    folder = (payload or {}).get("folder_path") or os.path.join(BASE_DIR, "dataset")
    if not os.path.isabs(folder):
        folder = os.path.join(BASE_DIR, folder)
    try:
        res = UserService.batch_import_dataset_folder(
            dataset_dir=folder,
            face_engine=face_engine,
            admin_id="USR-ADMIN-01"
        )
        return JSONResponse(res)
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


# ---------------------- ADMIN SYSTEM LOGS & STATS APIs ----------------------

@app.get("/api/admin/transactions")
async def get_admin_transactions(limit: int = 100):
    trxs = AssetService.get_all_transactions(limit=limit)
    return JSONResponse({"transactions": trxs})


@app.get("/api/admin/system-logs")
async def get_admin_system_logs(limit: int = 100, log_type: Optional[str] = None):
    """Retrieve all system logs (LOGIN, DOOR_OPEN, ADMIN_ACTION, ERROR)."""
    logs = SystemLogService.get_logs(limit=limit, log_type=log_type)
    return JSONResponse({"system_logs": logs})


@app.get("/api/admin/audit-logs")
async def get_admin_audit_logs(limit: int = 100):
    logs = SystemLogService.get_logs(limit=limit, log_type="ADMIN_ACTION")
    return JSONResponse({"audit_logs": logs})


@app.get("/api/admin/login-history")
async def get_admin_login_history(limit: int = 50):
    history = UserService.get_login_history(limit=limit)
    return JSONResponse({"login_history": history})


@app.get("/api/admin/recognition-events")
async def get_admin_recognition_events(limit: int = 50):
    history = UserService.get_login_history(limit=limit)
    return JSONResponse({"events": history})


@app.get("/api/admin/stats")
async def get_admin_stats():
    stats = AssetService.get_kpi_stats()
    return JSONResponse({"stats": stats})
