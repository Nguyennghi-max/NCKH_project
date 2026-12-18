"""Database Manager for NCKH_SMART_HUB_V3.
Implements the 8-table relational schema with Smart Lockers, GPIO Locker Slots,
AI FaceID (model versioning & active flags), Dual-Auth, and System Logs (Audit & Door Events).
"""
import os
import json
import sqlite3
import hashlib
import uuid
import time
from typing import List, Dict, Any, Optional

DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
DB_PATH = os.path.join(DB_DIR, "smart_hub_v3.db")


def hash_password(password: str) -> str:
    """Generate SHA256 password hash with salt."""
    salt = "nckh_smart_hub_salt_2026"
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password


def get_db_connection() -> sqlite3.Connection:
    """Create a thread-safe connection to SQLite with WAL mode and Foreign Keys enabled."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Create the 8 relational tables and indexes matching NCKH_SMART_HUB_V3 (IoT & Robotics edition)."""
    conn = get_db_connection()
    cur = conn.cursor()

    # Check if migration is needed (e.g. if locker_slots does not exist)
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='locker_slots';")
    if not cur.fetchone():
        # Drop old tables if incompatible
        cur.execute("PRAGMA foreign_keys = OFF;")
        for tbl in ["audit_logs", "login_history", "recognition_events", "cameras", "borrow_transactions", "assets", "locker_slots", "lockers", "face_samples", "users", "roles", "system_logs"]:
            cur.execute(f"DROP TABLE IF EXISTS {tbl};")
        cur.execute("PRAGMA foreign_keys = ON;")

    # 1. ROLES (ADMIN, SUB_ADMIN, USER)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS roles (
        id VARCHAR(50) PRIMARY KEY,
        role_code VARCHAR(20) UNIQUE NOT NULL, -- 'ADMIN', 'SUB_ADMIN', 'USER'
        role_name VARCHAR(50) NOT NULL,        -- 'Trưởng phòng', 'Phó phòng', 'Nhân viên'
        permissions TEXT                       -- Mảng quyền hạn JSON (VD: ["add_user", "open_all_lockers"])
    );
    """)

    # 2. USERS (Tài khoản & Định danh)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id VARCHAR(50) PRIMARY KEY,
        employee_code VARCHAR(50) UNIQUE NOT NULL,
        username VARCHAR(50) UNIQUE,           -- Dùng cho Admin đăng nhập Web
        password_hash VARCHAR(255),           -- Null đối với User chỉ dùng FaceID
        full_name VARCHAR(150) NOT NULL,
        department VARCHAR(100),               -- Phòng ban công tác
        role_id VARCHAR(50) NOT NULL REFERENCES roles(id),
        status VARCHAR(20) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'LOCKED', 'INACTIVE')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 3. FACE SAMPLES (Dữ liệu AI FaceID)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS face_samples (
        id VARCHAR(50) PRIMARY KEY,
        user_id VARCHAR(50) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        embedding TEXT NOT NULL,               -- Vector khuôn mặt AI dạng JSON
        model_version VARCHAR(50) NOT NULL,    -- 'OpenCV-SFace-128D'
        image_path TEXT,                       -- Ảnh gốc chụp từ camera để đối chiếu
        is_active INTEGER DEFAULT 1,           -- 1: True, 0: False
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 4. LOCKERS (Quản lý Trạm Tủ Đồ Thông Minh)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS lockers (
        id VARCHAR(50) PRIMARY KEY,
        locker_code VARCHAR(50) UNIQUE NOT NULL, -- Mã trạm (VD: 'HUB-A01')
        mac_address VARCHAR(50) UNIQUE,          -- MAC điều khiển Raspberry Pi / ESP32
        location VARCHAR(150) NOT NULL,          -- Vị trí đặt tủ
        status VARCHAR(20) DEFAULT 'ONLINE' CHECK (status IN ('ONLINE', 'OFFLINE', 'MAINTENANCE'))
    );
    """)

    # 5. LOCKER SLOTS (Từng ngăn tủ giao tiếp Phần cứng / GPIO / Relay)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS locker_slots (
        id VARCHAR(50) PRIMARY KEY,
        locker_id VARCHAR(50) NOT NULL REFERENCES lockers(id) ON DELETE CASCADE,
        slot_number INT NOT NULL,                -- Thứ tự ngăn (Mapping chân GPIO)
        has_sensor INTEGER DEFAULT 1,            -- 1: có cảm biến vật cản, 0: không
        is_door_open INTEGER DEFAULT 0,          -- 1: Cửa mở, 0: Cửa đóng
        status VARCHAR(20) DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'IN_USE', 'BROKEN'))
    );
    """)

    # 6. ASSETS (Quản lý Đồ đạc / Thiết bị)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS assets (
        id VARCHAR(50) PRIMARY KEY,
        asset_code VARCHAR(50) UNIQUE NOT NULL,  -- Mã vạch / RFID
        asset_name VARCHAR(255) NOT NULL,
        category VARCHAR(100),
        current_slot_id VARCHAR(50) REFERENCES locker_slots(id) ON DELETE SET NULL, -- 1-1 Ngăn chứa hiện tại
        status VARCHAR(30) DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'BORROWED', 'MAINTENANCE', 'LOST')),
        condition_note TEXT,                     -- Ghi chú tình trạng vật lý
        image_url TEXT
    );
    """)

    # 7. BORROW TRANSACTIONS (Mượn & Trả Đồ)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS borrow_transactions (
        id VARCHAR(50) PRIMARY KEY,
        transaction_code VARCHAR(50) UNIQUE NOT NULL,
        user_id VARCHAR(50) NOT NULL REFERENCES users(id),
        asset_id VARCHAR(50) NOT NULL REFERENCES assets(id),
        borrow_slot_id VARCHAR(50) NOT NULL REFERENCES locker_slots(id), -- Ngăn lúc lấy
        return_slot_id VARCHAR(50) REFERENCES locker_slots(id),          -- Ngăn lúc trả
        borrow_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expected_return_time TIMESTAMP NOT NULL,
        actual_return_time TIMESTAMP,
        status VARCHAR(30) DEFAULT 'BORROWING' CHECK (status IN ('BORROWING', 'RETURNED', 'OVERDUE', 'LOST'))
    );
    """)

    # 8. SYSTEM LOGS (Lịch sử đăng nhập, cửa tủ & Audit)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS system_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        log_type VARCHAR(20) NOT NULL CHECK (log_type IN ('LOGIN', 'DOOR_OPEN', 'ADMIN_ACTION', 'ERROR')),
        user_id VARCHAR(50) REFERENCES users(id) ON DELETE SET NULL,
        locker_id VARCHAR(50) REFERENCES lockers(id) ON DELETE SET NULL,
        details TEXT,                          -- JSON chi tiết
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_emp_code ON users(employee_code);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_face_user ON face_samples(user_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_face_active ON face_samples(is_active);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_slots_locker ON locker_slots(locker_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_slots_status ON locker_slots(status);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_assets_slot ON assets(current_slot_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_assets_status ON assets(status);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_borrow_user ON borrow_transactions(user_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_borrow_status ON borrow_transactions(status);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_logs_type ON system_logs(log_type);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_logs_time ON system_logs(created_at);")

    conn.commit()
    conn.close()


def seed_initial_data():
    """Populate default Roles, Admins, Lockers, Slots, Employees, and Assets if empty."""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM roles;")
    if cur.fetchone()[0] == 0:
        # 1. Seed Roles
        roles_data = [
            ("ROLE-ADMIN", "ADMIN", "Trưởng phòng", json.dumps(["all", "add_user", "remove_user", "open_all_lockers", "manage_assets"])),
            ("ROLE-SUB-ADMIN", "SUB_ADMIN", "Phó phòng", json.dumps(["open_all_lockers", "manage_assets", "view_logs"])),
            ("ROLE-USER", "USER", "Nhân viên", json.dumps(["borrow_asset", "return_asset", "view_own_history"])),
        ]
        for r_id, r_code, r_name, r_perms in roles_data:
            cur.execute("INSERT INTO roles (id, role_code, role_name, permissions) VALUES (?, ?, ?, ?);",
                        (r_id, r_code, r_name, r_perms))

        # 2. Seed Admins (username + password credentials)
        default_admin_pass = hash_password("admin123")
        default_subadmin_pass = hash_password("subadmin123")

        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-ADMIN-01', 'ADMIN-01', 'admin', ?, 'Trưởng Phòng Quản Trị', 'Ban Giám Đốc', 'ROLE-ADMIN', 'ACTIVE');
        """, (default_admin_pass,))

        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-SUBADMIN-01', 'ADMIN-02', 'subadmin', ?, 'Phó Phòng Quản Trị', 'Phòng Điều Hành Thiết Bị', 'ROLE-SUB-ADMIN', 'ACTIVE');
        """, (default_subadmin_pass,))

        # 3. Seed Users (FaceID only, null username and password)
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-NV-202601', 'NV-202601', NULL, NULL, 'Nguyễn Văn Nghi', 'Phòng Lab AI & Robotics', 'ROLE-USER', 'ACTIVE');
        """)

        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-NV-202602', 'NV-202602', NULL, NULL, 'Trần Thị Mai', 'Phòng Nghiên Cứu IoT & Vi Mạch', 'ROLE-USER', 'ACTIVE');
        """)

        # 4. Seed Lockers (Smart Hubs)
        lockers_data = [
            ("HUB-A01", "HUB-A01", "B8:27:EB:12:34:56", "Cửa Phòng Lab R&D", "ONLINE"),
            ("HUB-B02", "HUB-B02", "B8:27:EB:78:9A:BC", "Phòng Đo Đạc & Vi Mạch", "ONLINE"),
            ("HUB-C03", "HUB-C03", "B8:27:EB:DE:F0:12", "Hội Trường Tầng 3", "ONLINE"),
        ]
        for l_id, l_code, l_mac, l_loc, l_stat in lockers_data:
            cur.execute("""
            INSERT INTO lockers (id, locker_code, mac_address, location, status)
            VALUES (?, ?, ?, ?, ?);
            """, (l_id, l_code, l_mac, l_loc, l_stat))

        # 5. Seed Locker Slots (Mapping to hardware GPIO / Relays)
        slots_data = [
            # HUB-A01 slots
            ("SLOT-A01-01", "HUB-A01", 1, 1, 0, "IN_USE"),
            ("SLOT-A01-02", "HUB-A01", 2, 1, 0, "IN_USE"),
            ("SLOT-A01-03", "HUB-A01", 3, 1, 0, "IN_USE"),
            ("SLOT-A01-04", "HUB-A01", 4, 1, 0, "AVAILABLE"),
            # HUB-B02 slots
            ("SLOT-B02-01", "HUB-B02", 1, 1, 0, "IN_USE"),
            ("SLOT-B02-02", "HUB-B02", 2, 1, 0, "AVAILABLE"),
            ("SLOT-B02-03", "HUB-B02", 3, 1, 0, "AVAILABLE"),
            # HUB-C03 slots
            ("SLOT-C03-01", "HUB-C03", 1, 1, 0, "IN_USE"),
            ("SLOT-C03-02", "HUB-C03", 2, 1, 0, "AVAILABLE"),
        ]
        for s_id, l_id, s_num, h_sens, d_open, s_stat in slots_data:
            cur.execute("""
            INSERT INTO locker_slots (id, locker_id, slot_number, has_sensor, is_door_open, status)
            VALUES (?, ?, ?, ?, ?, ?);
            """, (s_id, l_id, s_num, h_sens, d_open, s_stat))

        # 6. Seed Assets (Assigned to exact locker slot)
        assets_data = [
            ("ASSET-01", "LP-DELL-5420", "Laptop Dell Latitude 5420 (i7, 16GB, 512GB)", "Laptop", "SLOT-A01-01", "AVAILABLE", "Tình trạng mới 98%, pin tốt", "https://images.unsplash.com/photo-1593642632823-8f785ba67e45?w=200"),
            ("ASSET-02", "LP-LENOVO-X1", "ThinkPad X1 Carbon Gen 10", "Laptop", "SLOT-A01-02", "AVAILABLE", "Máy chuẩn doanh nhân, kèm sạc 65W", "https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?w=200"),
            ("ASSET-03", "OSC-RIGOL-01", "Máy Đo Xung Rigol DS1054Z 50MHz", "Thiết Bị Đo", "SLOT-B02-01", "AVAILABLE", "Kèm 4 que đo tín hiệu và cáp nguồn", "https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=200"),
            ("ASSET-04", "PRJ-SONY-01", "Máy Chiếu Sony VPL-EX570 4200 Lumens", "Máy Chiếu", "SLOT-C03-01", "AVAILABLE", "Bóng đèn 95%, kèm remote và cáp HDMI 5m", "https://images.unsplash.com/photo-1517604931442-7e0c8ed2963c?w=200"),
            ("ASSET-05", "ROBOT-AGV-01", "Xe Tự Hành AMR / Robot Tracking NCKH", "Robot", "SLOT-A01-03", "AVAILABLE", "Đã nạp firmware ROS2, pin sạc 100%", "https://images.unsplash.com/photo-1485827404703-89b55fcc595e?w=200"),
        ]
        for a_id, a_code, a_name, a_cat, a_slot, a_stat, a_note, a_img in assets_data:
            cur.execute("""
            INSERT INTO assets (id, asset_code, asset_name, category, current_slot_id, status, condition_note, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (a_id, a_code, a_name, a_cat, a_slot, a_stat, a_note, a_img))

        # Initial System Log
        cur.execute("""
        INSERT INTO system_logs (log_type, user_id, locker_id, details)
        VALUES ('ADMIN_ACTION', 'USR-ADMIN-01', 'HUB-A01', ?);
        """, (json.dumps({"action": "SYSTEM_INITIALIZE", "message": "Khởi tạo thành công NCKH_SMART_HUB_V3 với 8 bảng IoT & Robotics"}),))

        conn.commit()

    conn.close()

    # Always ensure permanent admin accounts exist with fixed credentials
    ensure_permanent_admins()


def ensure_permanent_admins():
    """Ensure ADMIN-01 (admin/admin123) and ADMIN-02 (subadmin/subadmin123) are permanently fixed and active."""
    conn = get_db_connection()
    cur = conn.cursor()

    admin_pass = hash_password("admin123")
    subadmin_pass = hash_password("subadmin123")

    # 1. Ensure Roles
    roles = [
        ("ROLE-ADMIN", "ADMIN", "Trưởng phòng", json.dumps(["all", "add_user", "remove_user", "open_all_lockers", "manage_assets"])),
        ("ROLE-SUB-ADMIN", "SUB_ADMIN", "Phó phòng", json.dumps(["open_all_lockers", "manage_assets", "view_logs"])),
        ("ROLE-USER", "USER", "Nhân viên", json.dumps(["borrow_asset", "return_asset", "view_own_history"])),
    ]
    for r_id, r_code, r_name, r_perms in roles:
        cur.execute("SELECT id FROM roles WHERE id = ?;", (r_id,))
        if not cur.fetchone():
            cur.execute("INSERT INTO roles (id, role_code, role_name, permissions) VALUES (?, ?, ?, ?);",
                        (r_id, r_code, r_name, r_perms))

    # 2. Check Trưởng Phòng (ADMIN-01 / admin)
    cur.execute("SELECT id FROM users WHERE employee_code = 'ADMIN-01' OR username = 'admin';")
    adm = cur.fetchone()
    if not adm:
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-ADMIN-01', 'ADMIN-01', 'admin', ?, 'Trưởng Phòng Quản Trị', 'Ban Giám Đốc', 'ROLE-ADMIN', 'ACTIVE');
        """, (admin_pass,))
    else:
        cur.execute("""
        UPDATE users SET employee_code = 'ADMIN-01', username = 'admin', password_hash = ?,
                         full_name = 'Trưởng Phòng Quản Trị', department = 'Ban Giám Đốc',
                         role_id = 'ROLE-ADMIN', status = 'ACTIVE'
        WHERE id = ?;
        """, (admin_pass, adm["id"]))

    # 3. Check Phó Phòng (ADMIN-02 / subadmin)
    cur.execute("SELECT id FROM users WHERE employee_code = 'ADMIN-02' OR username = 'subadmin';")
    sub = cur.fetchone()
    if not sub:
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-SUBADMIN-01', 'ADMIN-02', 'subadmin', ?, 'Phó Phòng Quản Trị', 'Phòng Điều Hành Thiết Bị', 'ROLE-SUB-ADMIN', 'ACTIVE');
        """, (subadmin_pass,))
    else:
        cur.execute("""
        UPDATE users SET employee_code = 'ADMIN-02', username = 'subadmin', password_hash = ?,
                         full_name = 'Phó Phòng Quản Trị', department = 'Phòng Điều Hành Thiết Bị',
                         role_id = 'ROLE-SUB-ADMIN', status = 'ACTIVE'
        WHERE id = ?;
        """, (subadmin_pass, sub["id"]))

    conn.commit()
    conn.close()


# Auto init on module load
init_db()
seed_initial_data()
ensure_permanent_admins()

