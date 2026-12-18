"""User and Biometric Face Sample Service for NCKH_SMART_HUB_V3 (IoT & AI FaceID Edition).
Manages users, dual-auth (credentials for Admin/Sub-Admin & FaceID for Employees),
AI model versioning, active face sample states, and system logs.
"""
import uuid
import json
import time
import os
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Union
from src.data.database import get_db_connection, DB_DIR, hash_password, verify_password
from src.data.audit_service import SystemLogService

AVATARS_DIR = os.path.join(DB_DIR, "avatars")
os.makedirs(AVATARS_DIR, exist_ok=True)


class UserService:

    # ------------------ USERS MANAGEMENT ------------------

    @staticmethod
    def get_all_users() -> List[Dict[str, Any]]:
        """List all users with roles, department, face count, and active borrow counts."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status, u.created_at,
               r.role_code, r.role_name, r.permissions,
               (SELECT COUNT(*) FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1) as face_samples_count,
               (SELECT COUNT(*) FROM borrow_transactions t WHERE t.user_id = u.id AND t.status IN ('BORROWING', 'OVERDUE')) as active_borrows_count,
               (SELECT image_path FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1 ORDER BY f.created_at DESC LIMIT 1) as avatar
        FROM users u
        JOIN roles r ON u.role_id = r.id
        ORDER BY u.created_at DESC;
        """)
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status, u.created_at,
               r.role_code, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE u.id = ?;
        """, (user_id,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_user(
        employee_code: str,
        full_name: str,
        role_code: str = "USER",
        username: Optional[str] = None,
        password: Optional[str] = None,
        department: str = "",
        admin_id: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Create a new user with optional credentials and log ADMIN_ACTION."""
        conn = get_db_connection()
        cur = conn.cursor()

        # Find role
        cur.execute("SELECT id, role_code, role_name FROM roles WHERE UPPER(role_code) = ? OR UPPER(role_name) = ?;",
                    (role_code.upper().strip(), role_code.upper().strip()))
        role_row = cur.fetchone()
        if role_row:
            role_id = role_row["id"]
            actual_role_code = role_row["role_code"]
        else:
            role_id = "ROLE-USER"
            actual_role_code = "USER"

        user_id = f"USR-{uuid.uuid4().hex[:8].upper()}"
        clean_username = username.strip() if username and username.strip() else None
        password_hash = hash_password(password.strip()) if password and password.strip() else None

        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE');
        """, (user_id, employee_code.strip(), clean_username, password_hash, full_name.strip(), department.strip(), role_id))

        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={
                "action": "ADD_USER",
                "id": user_id,
                "employee_code": employee_code,
                "full_name": full_name,
                "department": department,
                "role": actual_role_code,
                "username": clean_username,
            }
        )

        return {"id": user_id, "employee_code": employee_code, "full_name": full_name, "role": actual_role_code}

    @staticmethod
    def delete_user(user_id: str, admin_id: Optional[str] = None) -> bool:
        """Delete an employee/admin account after checking for active borrows."""
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            conn.close()
            return False

        # Protect permanent fixed system admins first
        if user_row["employee_code"] in ["ADMIN-01", "ADMIN-02"] or user_row["username"] in ["admin", "subadmin"]:
            conn.close()
            raise ValueError(f"Không thể xóa tài khoản Quản trị viên cố định của hệ thống ({user_row['full_name']})!")

        # Check active borrows
        cur.execute("SELECT COUNT(*) FROM borrow_transactions WHERE user_id = ? AND status IN ('BORROWING', 'OVERDUE');", (user_id,))
        active_count = cur.fetchone()[0]
        if active_count > 0:
            conn.close()
            raise ValueError(f"Nhân viên này đang mượn {active_count} thiết bị chưa hoàn trả! Không thể xóa.")

        old_data = {
            "employee_code": user_row["employee_code"],
            "full_name": user_row["full_name"],
            "username": user_row["username"],
        }

        cur.execute("DELETE FROM users WHERE id = ?;", (user_id,))
        conn.commit()
        conn.close()

        UserService.invalidate_face_pool_cache()
        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={"action": "REMOVE_USER", "deleted_user": old_data}
        )
        return True

    @staticmethod
    def toggle_user_lock(user_id: str, admin_id: Optional[str] = None) -> Dict[str, Any]:
        """Toggle user status between ACTIVE and LOCKED."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            raise ValueError("Không tìm thấy nhân viên này!")

        # Protect permanent fixed system admins
        if row["employee_code"] in ["ADMIN-01", "ADMIN-02"] or row["username"] in ["admin", "subadmin"]:
            conn.close()
            raise ValueError(f"Không thể khóa tài khoản Quản trị viên cố định của hệ thống ({row['full_name']})!")

        old_status = row["status"]
        new_status = "LOCKED" if old_status == "ACTIVE" else "ACTIVE"
        action = "LOCK_USER" if new_status == "LOCKED" else "UNLOCK_USER"

        cur.execute("UPDATE users SET status = ? WHERE id = ?;", (new_status, user_id))
        conn.commit()
        conn.close()

        UserService.invalidate_face_pool_cache()
        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={"action": action, "employee_code": row["employee_code"], "full_name": row["full_name"], "old_status": old_status, "new_status": new_status}
        )
        return {"user_id": user_id, "status": new_status}

    # ------------------ AUTHENTICATION (CREDENTIALS) ------------------

    @staticmethod
    def verify_credentials(username: str, plain_password: str, device_info: str = "WEB_ADMIN") -> Dict[str, Any]:
        """Verify username & password for Admin / Sub-Admin access."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT u.id, u.username, u.password_hash, u.employee_code, u.full_name, u.department, u.status,
               r.role_code, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE u.username = ?;
        """, (username.strip(),))
        user_row = cur.fetchone()
        conn.close()

        if not user_row:
            SystemLogService.log(
                log_type="LOGIN",
                user_id=None,
                details={"method": "CREDENTIALS", "status": "FAILED", "reason": "Tên đăng nhập không tồn tại", "username": username, "device": device_info}
            )
            raise ValueError("Tên đăng nhập không tồn tại!")

        if user_row["status"] == "LOCKED":
            SystemLogService.log(
                log_type="LOGIN",
                user_id=user_row["id"],
                details={"method": "CREDENTIALS", "status": "FAILED", "reason": "Tài khoản bị khóa", "device": device_info}
            )
            raise ValueError("Tài khoản của bạn đang bị KHÓA (LOCKED)! Vui lòng liên hệ Trưởng phòng.")

        if not user_row["password_hash"] or not verify_password(plain_password, user_row["password_hash"]):
            SystemLogService.log(
                log_type="LOGIN",
                user_id=user_row["id"],
                details={"method": "CREDENTIALS", "status": "FAILED", "reason": "Sai mật khẩu", "device": device_info}
            )
            raise ValueError("Mật khẩu không chính xác!")

        # Success
        SystemLogService.log(
            log_type="LOGIN",
            user_id=user_row["id"],
            details={"method": "CREDENTIALS", "status": "SUCCESS", "device": device_info}
        )
        return {
            "id": user_row["id"],
            "username": user_row["username"],
            "employee_code": user_row["employee_code"],
            "full_name": user_row["full_name"],
            "department": user_row["department"],
            "role_code": user_row["role_code"],
            "role_name": user_row["role_name"],
        }

    @staticmethod
    def get_user_by_code_or_pin(code: str) -> Optional[Dict[str, Any]]:
        """Find a user by employee code, username, ID, or numeric suffix/PIN for Kiosk touch keypad."""
        if not code:
            return None
        clean_code = str(code).strip().upper()
        conn = get_db_connection()
        cur = conn.cursor()

        # 1. Exact match by employee_code, username, or id
        cur.execute("""
        SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status,
               r.role_code, r.role_name,
               (SELECT image_path FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1 ORDER BY f.created_at DESC LIMIT 1) as avatar
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE UPPER(u.employee_code) = ? OR UPPER(u.username) = ? OR u.id = ?;
        """, (clean_code, clean_code, clean_code))
        row = cur.fetchone()

        # 2. If not found, try partial match (e.g. employee entered 202601 for NV-202601 or 01 for ADMIN-01)
        if not row and len(clean_code) >= 2:
            cur.execute("""
            SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status,
                   r.role_code, r.role_name,
                   (SELECT image_path FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1 ORDER BY f.created_at DESC LIMIT 1) as avatar
            FROM users u
            JOIN roles r ON u.role_id = r.id
            WHERE UPPER(u.employee_code) LIKE ? OR UPPER(u.username) LIKE ?
            ORDER BY u.employee_code ASC
            LIMIT 1;
            """, (f"%{clean_code}%", f"%{clean_code}%"))
            row = cur.fetchone()

        # 3. Fallback for admin default PIN 'admin123' (and numeric PINs '01', '1111')
        if not row and clean_code.lower() in ["admin123", "admin", "01", "1111"]:
            cur.execute("""
            SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status,
                   r.role_code, r.role_name,
                   (SELECT image_path FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1 ORDER BY f.created_at DESC LIMIT 1) as avatar
            FROM users u
            JOIN roles r ON u.role_id = r.id
            WHERE u.employee_code = 'ADMIN-01';
            """)
            row = cur.fetchone()

        # 4. Fallback for deputy admin default PIN 'subadmin123' (and numeric PINs '02', '2222')
        if not row and clean_code.lower() in ["subadmin123", "subadmin", "02", "2222"]:
            cur.execute("""
            SELECT u.id, u.username, u.employee_code, u.full_name, u.department, u.role_id, u.status,
                   r.role_code, r.role_name,
                   (SELECT image_path FROM face_samples f WHERE f.user_id = u.id AND f.is_active = 1 ORDER BY f.created_at DESC LIMIT 1) as avatar
            FROM users u
            JOIN roles r ON u.role_id = r.id
            WHERE u.employee_code = 'ADMIN-02';
            """)
            row = cur.fetchone()

        conn.close()
        return dict(row) if row else None

    # ------------------ BIOMETRIC FACE ENROLLMENT & MATCHING ------------------

    @staticmethod
    def register_face_sample(
        user_id: str,
        embedding: np.ndarray,
        face_crop_image: Optional[np.ndarray] = None,
        model_version: str = "OpenCV-SFace-128D",
        admin_id: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Save a new face sample embedding and crop to database."""
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            conn.close()
            raise ValueError("Người dùng không tồn tại!")

        sample_id = f"FACE-{uuid.uuid4().hex[:8].upper()}"
        image_path = ""

        if face_crop_image is not None and face_crop_image.size > 0:
            avatar_filename = f"{sample_id}.jpg"
            avatar_abs_path = os.path.join(AVATARS_DIR, avatar_filename)
            cv2.imwrite(avatar_abs_path, face_crop_image)
            image_path = f"/avatars/{avatar_filename}"

        embedding_list = embedding.tolist() if isinstance(embedding, np.ndarray) else list(embedding)
        embedding_json = json.dumps(embedding_list)

        cur.execute("""
        INSERT INTO face_samples (id, user_id, embedding, model_version, image_path, is_active)
        VALUES (?, ?, ?, ?, ?, 1);
        """, (sample_id, user_id, embedding_json, model_version, image_path))

        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id or user_id,
            details={
                "action": "REGISTER_FACE",
                "sample_id": sample_id,
                "user_id": user_id,
                "model_version": model_version,
                "employee_code": user_row["employee_code"],
                "full_name": user_row["full_name"],
            }
        )

        UserService.invalidate_face_pool_cache()
        return {"sample_id": sample_id, "user_id": user_id, "image_path": image_path, "model_version": model_version}

    _cached_pool: Optional[List[Dict[str, Any]]] = None
    _cached_pool_time: float = 0.0

    @classmethod
    def invalidate_face_pool_cache(cls):
        """Invalidate the in-memory face matching pool cache."""
        cls._cached_pool = None
        cls._cached_pool_time = 0.0

    @classmethod
    def get_face_matching_pool(cls, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """Retrieve active face samples for in-memory AI matching (cached for 1.5s)."""
        now = time.time()
        if not force_refresh and cls._cached_pool is not None and (now - cls._cached_pool_time < 1.5):
            return cls._cached_pool

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT f.id as sample_id, f.user_id, f.image_path, f.embedding, f.model_version,
               u.employee_code, u.full_name, u.department, u.status as user_status, r.role_code, r.role_name
        FROM face_samples f
        JOIN users u ON f.user_id = u.id
        JOIN roles r ON u.role_id = r.id
        WHERE f.is_active = 1;
        """)
        rows = cur.fetchall()
        conn.close()

        pool = []
        for r in rows:
            try:
                emb_vec = np.array(json.loads(r["embedding"]), dtype=np.float32)
                pool.append({
                    "sample_id": r["sample_id"],
                    "user_id": r["user_id"],
                    "id": r["user_id"],
                    "employee_code": r["employee_code"],
                    "code": r["employee_code"],
                    "name": r["full_name"],
                    "full_name": r["full_name"],
                    "department": r["department"],
                    "role": r["role_name"],
                    "role_code": r["role_code"],
                    "user_status": r["user_status"],
                    "avatar": r["image_path"],
                    "model_version": r["model_version"],
                    "embedding": emb_vec,
                })
            except Exception as e:
                print(f"[FacePool Parse Error]: {e}")
        return pool

    @staticmethod
    def decode_image(image_data: Any) -> np.ndarray:
        """
        Convert various image representations (numpy array, bytes, base64 data URI, file path,
        or file-like object) to an OpenCV BGR ndarray.
        """
        if isinstance(image_data, np.ndarray):
            return image_data

        if isinstance(image_data, str):
            if "base64," in image_data:
                import base64
                encoded = image_data.split("base64,")[1]
                data_bytes = base64.b64decode(encoded)
                img = cv2.imdecode(np.frombuffer(data_bytes, np.uint8), cv2.IMREAD_COLOR)
                if img is None:
                    raise ValueError("Không thể giải mã ảnh từ chuỗi Base64!")
                return img
            elif os.path.exists(image_data):
                img = cv2.imread(image_data)
                if img is None:
                    raise ValueError(f"Không thể đọc file ảnh từ đường dẫn: {image_data}")
                return img
            else:
                try:
                    import base64
                    data_bytes = base64.b64decode(image_data)
                    img = cv2.imdecode(np.frombuffer(data_bytes, np.uint8), cv2.IMREAD_COLOR)
                    if img is not None:
                        return img
                except Exception:
                    pass
                raise ValueError("Đường dẫn file ảnh không tồn tại hoặc định dạng ảnh không hợp lệ!")

        if isinstance(image_data, (bytes, bytearray)):
            img = cv2.imdecode(np.frombuffer(image_data, np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("Không thể giải mã dữ liệu ảnh (buffer/bytes)! Định dạng tệp không được hỗ trợ.")
            return img

        if hasattr(image_data, "read"):
            data_bytes = image_data.read()
            if hasattr(image_data, "seek"):
                try:
                    image_data.seek(0)
                except Exception:
                    pass
            return UserService.decode_image(data_bytes)

        raise ValueError(f"Kiểu dữ liệu ảnh không được hỗ trợ: {type(image_data)}")

    @staticmethod
    def register_face_from_image(
        user_id: str,
        image_data: Any,
        face_engine: Any,
        admin_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a frontal photo, detect the face, extract 128D embedding vector,
        crop the avatar and register as an active face sample for user_id.
        """
        img = UserService.decode_image(image_data)
        if img is None or img.size == 0:
            raise ValueError("Ảnh không hợp lệ hoặc dữ liệu ảnh rỗng!")

        h, w = img.shape[:2]
        # Proportional resize for high resolution images to ensure optimal detection
        max_dim = max(h, w)
        if max_dim > 1280:
            scale = 1280.0 / max_dim
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]

        faces = face_engine.detect_faces(img)
        if not faces:
            raise ValueError(
                "Không phát hiện được khuôn mặt trong ảnh! Vui lòng chọn ảnh chụp chính diện, rõ nét, đủ ánh sáng và không bị che khuất."
            )

        # Select primary frontal face (largest bounding box area)
        primary_face = max(faces, key=lambda f: f["area"])
        score = float(primary_face.get("score", 0.0))
        if score < 0.40:
            raise ValueError(
                f"Độ tin cậy nhận diện khuôn mặt quá thấp ({round(score * 100, 1)}%)! Vui lòng chụp hoặc tải ảnh rõ nét hơn."
            )

        embedding = face_engine.extract_embedding(img, primary_face["raw"])

        # Face crop for avatar with 25% margin
        fx, fy, fw, fh = primary_face["bbox"]
        pad_y = int(fh * 0.25)
        pad_x = int(fw * 0.25)
        y1 = max(0, fy - pad_y)
        y2 = min(h, fy + fh + pad_y)
        x1 = max(0, fx - pad_x)
        x2 = min(w, fx + fw + pad_x)
        face_crop = img[y1:y2, x1:x2].copy()

        sample = UserService.register_face_sample(
            user_id=user_id,
            embedding=embedding,
            face_crop_image=face_crop,
            model_version="OpenCV-SFace-128D",
            admin_id=admin_id,
        )

        return {
            "sample_id": sample["sample_id"],
            "user_id": user_id,
            "image_path": sample["image_path"],
            "confidence": round(score * 100, 1),
            "bbox": primary_face["bbox"],
            "total_faces_detected": len(faces),
            "model_version": sample["model_version"],
        }

    @staticmethod
    def verify_face_image(
        image_data: Any,
        face_engine: Any,
        record_history: bool = True,
    ) -> Dict[str, Any]:
        """
        Verify identity from an input image:
        Detects face, extracts embedding, and matches against registered database pool.
        """
        img = UserService.decode_image(image_data)
        if img is None or img.size == 0:
            raise ValueError("Ảnh xác minh không hợp lệ hoặc dữ liệu rỗng!")

        h, w = img.shape[:2]
        if max(h, w) > 1280:
            scale = 1280.0 / max(h, w)
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

        faces = face_engine.detect_faces(img)
        if not faces:
            return {
                "recognized": False,
                "is_locked": False,
                "user": None,
                "confidence": 0.0,
                "similarity_score": 0.0,
                "bbox": None,
                "message": "Không tìm thấy khuôn mặt trong ảnh để xác minh! Vui lòng chọn ảnh chụp rõ mặt.",
            }

        primary_face = max(faces, key=lambda f: f["area"])
        embedding = face_engine.extract_embedding(img, primary_face["raw"])
        pool = UserService.get_face_matching_pool()
        match_user, score = face_engine.match_face(embedding, pool)

        conf_pct = round(score * 100, 1)

        if match_user:
            is_locked = match_user.get("user_status") == "LOCKED"
            if record_history:
                UserService.record_login_history(
                    user_id=match_user["user_id"],
                    login_method="IMAGE_UPLOAD",
                    status="FAILED" if is_locked else "SUCCESS",
                    device_info=f"IMAGE_VERIFY (Sim: {conf_pct}%)",
                    locker_id="HUB-A01",
                )

            return {
                "recognized": True,
                "is_locked": is_locked,
                "user": {
                    "id": match_user["user_id"],
                    "user_id": match_user["user_id"],
                    "employee_code": match_user["employee_code"],
                    "full_name": match_user["full_name"],
                    "department": match_user.get("department", ""),
                    "role_name": match_user.get("role", "Nhân viên"),
                    "role_code": match_user.get("role_code", "USER"),
                    "avatar": match_user.get("avatar", ""),
                },
                "confidence": conf_pct,
                "similarity_score": score,
                "bbox": primary_face["bbox"],
                "message": (
                    "TÀI KHOẢN ĐANG BỊ KHÓA (LOCKED)!"
                    if is_locked
                    else f"XÁC THỰC THÀNH CÔNG: {match_user['full_name']} ({conf_pct}%)"
                ),
            }
        else:
            if record_history:
                UserService.record_login_history(
                    user_id=None,
                    login_method="IMAGE_UPLOAD",
                    status="FAILED",
                    device_info=f"IMAGE_VERIFY (Unknown, Sim: {conf_pct}%)",
                    locker_id="HUB-A01",
                )
            return {
                "recognized": False,
                "is_locked": False,
                "user": None,
                "confidence": conf_pct,
                "similarity_score": score,
                "bbox": primary_face["bbox"],
                "message": f"Không nhận diện được khuôn mặt trong hệ thống (Người lạ / Chưa đăng ký, khớp: {conf_pct}%)",
            }

    @staticmethod
    def batch_import_dataset_folder(
        dataset_dir: str,
        face_engine: Any,
        admin_id: Optional[str] = "USR-ADMIN-01",
    ) -> Dict[str, Any]:
        """
        Scan a directory of frontal photos (JPG, PNG) and register them into the dataset.
        Format of filename can be:
        - [employee_code]_[full_name].jpg (e.g., NV-202601_NguyenVanNghi.jpg)
        - [employee_code].jpg (e.g., NV-202601.jpg)
        - [full_name].jpg (e.g., NguyenVanA.jpg)
        """
        if not os.path.exists(dataset_dir):
            raise FileNotFoundError(f"Thư mục bộ dữ liệu không tồn tại: {dataset_dir}")

        supported_exts = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
        files = [
            f for f in os.listdir(dataset_dir)
            if os.path.isfile(os.path.join(dataset_dir, f)) and f.lower().endswith(supported_exts)
        ]

        results = {
            "total_files": len(files),
            "enrolled": 0,
            "failed": 0,
            "details": [],
        }

        all_users = UserService.get_all_users()

        for filename in sorted(files):
            file_path = os.path.join(dataset_dir, filename)
            base_name, _ = os.path.splitext(filename)

            # Determine employee code and name
            target_user = None
            if "_" in base_name:
                parts = base_name.split("_", 1)
                emp_code = parts[0].strip()
                cand_name = parts[1].strip().replace("-", " ")
                target_user = next((u for u in all_users if u["employee_code"].upper() == emp_code.upper()), None)
            elif base_name.upper().startswith(("NV-", "ADMIN-", "USR-")):
                emp_code = base_name.strip()
                cand_name = base_name.strip()
                target_user = next((u for u in all_users if u["employee_code"].upper() == emp_code.upper()), None)
            else:
                emp_code = f"NV-{uuid.uuid4().hex[:6].upper()}"
                cand_name = base_name.strip().replace("-", " ")
                target_user = next((u for u in all_users if u["full_name"].lower() == cand_name.lower()), None)

            # If user does not exist yet, create user automatically
            if not target_user:
                final_code = emp_code if "_" in base_name or emp_code.startswith("NV-") or emp_code.startswith("ADMIN-") else f"NV-{uuid.uuid4().hex[:6].upper()}"
                final_name = cand_name if cand_name else f"Nhân viên {final_code}"
                try:
                    new_user = UserService.create_user(
                        employee_code=final_code,
                        full_name=final_name,
                        role_code="USER",
                        department="Bộ Dữ Liệu NCKH",
                        admin_id=admin_id,
                    )
                    target_user = UserService.get_user_by_id(new_user["id"])
                    all_users.append(target_user)
                except Exception as ce:
                    results["failed"] += 1
                    results["details"].append({
                        "file": filename,
                        "status": "error",
                        "error": f"Không thể tạo hồ sơ nhân sự: {ce}",
                    })
                    continue

            # Register face
            try:
                enroll_res = UserService.register_face_from_image(
                    user_id=target_user["id"],
                    image_data=file_path,
                    face_engine=face_engine,
                    admin_id=admin_id,
                )
                results["enrolled"] += 1
                results["details"].append({
                    "file": filename,
                    "status": "success",
                    "employee_code": target_user["employee_code"],
                    "full_name": target_user["full_name"],
                    "sample_id": enroll_res["sample_id"],
                    "confidence": enroll_res["confidence"],
                })
            except Exception as fe:
                results["failed"] += 1
                results["details"].append({
                    "file": filename,
                    "status": "error",
                    "error": str(fe),
                })

        return results

    # ------------------ LOGIN HISTORY & RECOGNITION ------------------

    @staticmethod
    def record_login_history(
        user_id: Optional[str],
        login_method: str = "CAMERA",
        status: str = "SUCCESS",
        device_info: str = "KIOSK-CAM-01",
        locker_id: Optional[str] = "HUB-A01",
    ):
        """Append record to system_logs table with log_type='LOGIN'."""
        SystemLogService.log(
            log_type="LOGIN",
            user_id=user_id,
            locker_id=locker_id,
            details={
                "method": login_method,
                "status": status,
                "device": device_info,
            }
        )

    @staticmethod
    def get_login_history(limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve login events from system_logs."""
        logs = SystemLogService.get_logs(limit=limit, log_type="LOGIN")
        flattened = []
        for l in logs:
            details = l["details"] or {}
            flattened.append({
                "id": l["id"],
                "user_id": l["user_id"],
                "full_name": l["user_name"],
                "employee_code": l["employee_code"],
                "role_name": l["role_name"],
                "login_method": details.get("method", "CAMERA"),
                "login_time": l["created_at"],
                "status": details.get("status", "SUCCESS"),
                "device_info": details.get("device", l.get("locker_code", "")),
            })
        return flattened

    @staticmethod
    def record_recognition_event(user_id: Optional[str], similarity_score: float, liveness_score: float = 1.0, recognition_status: str = "RECOGNIZED", captured_image: str = "", camera_id: str = "CAM-KIOSK-01"):
        stat = "SUCCESS" if recognition_status == "RECOGNIZED" else "FAILED"
        info = f"{camera_id} (Sim: {round(similarity_score * 100, 1)}%)"
        UserService.record_login_history(user_id=user_id, login_method="CAMERA", status=stat, device_info=info)

    @staticmethod
    def get_recent_recognition_events(limit: int = 50) -> List[Dict[str, Any]]:
        return UserService.get_login_history(limit=limit)
