-- =============================================================================
-- PROJECT: NCKH_SMART_HUB_V3
-- DATABASE TYPE: PostgreSQL
-- NOTE: Hệ thống Smart Locker tích hợp AI FaceID & IoT (Hardware / Robotics)
-- =============================================================================

-- ==========================================
-- 1. ROLES (Phân quyền: Admin, Sub-Admin, User)
-- ==========================================
CREATE TABLE IF NOT EXISTS roles (
    id VARCHAR(50) PRIMARY KEY,
    role_code VARCHAR(20) UNIQUE NOT NULL, -- 'ADMIN', 'SUB_ADMIN', 'USER'
    role_name VARCHAR(50) NOT NULL,        -- 'Trưởng phòng', 'Phó phòng', 'Nhân viên'
    permissions JSONB                      -- Lưu mảng quyền hạn chi tiết (VD: ["add_user", "open_all_lockers"])
);

-- ==========================================
-- 2. USERS (Tài khoản & Định danh)
-- ==========================================
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(50) PRIMARY KEY,
    employee_code VARCHAR(50) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE,           -- Tài khoản đăng nhập Web Admin
    password_hash VARCHAR(255),           -- Null nếu chỉ là User dùng FaceID
    full_name VARCHAR(150) NOT NULL,
    department VARCHAR(100),               -- Phòng ban công tác
    role_id VARCHAR(50) NOT NULL REFERENCES roles(id),
    status VARCHAR(20) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'LOCKED', 'INACTIVE')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 3. FACE SAMPLES (Dữ liệu AI - Tối ưu cho AI Engineer)
-- ==========================================
CREATE TABLE IF NOT EXISTS face_samples (
    id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    embedding FLOAT8[] NOT NULL,           -- Vector đặc trưng (Array 128/512 chiều tùy model)
    model_version VARCHAR(50) NOT NULL,    -- Phiên bản model (VD: 'OpenCV-SFace-128D')
    image_path TEXT,                       -- Đường dẫn ảnh gốc chụp từ camera
    is_active BOOLEAN DEFAULT TRUE,        -- Cho phép 1 user có nhiều mẫu khuôn mặt, nhưng chỉ dùng mẫu active
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 4. LOCKERS & SLOTS (Giao tiếp với Phần cứng/Robotics)
-- ==========================================
CREATE TABLE IF NOT EXISTS lockers (
    id VARCHAR(50) PRIMARY KEY,
    locker_code VARCHAR(50) UNIQUE NOT NULL, -- Mã trạm (VD: 'HUB-A01')
    mac_address VARCHAR(50) UNIQUE,          -- MAC của Raspberry Pi / ESP32 điều khiển trạm
    location VARCHAR(150) NOT NULL,          -- Vị trí đặt trạm tủ
    status VARCHAR(20) DEFAULT 'ONLINE' CHECK (status IN ('ONLINE', 'OFFLINE', 'MAINTENANCE'))
);

CREATE TABLE IF NOT EXISTS locker_slots (
    id VARCHAR(50) PRIMARY KEY,
    locker_id VARCHAR(50) NOT NULL REFERENCES lockers(id) ON DELETE CASCADE,
    slot_number INT NOT NULL,                -- Số thứ tự ngăn (Mapping trực tiếp tới chân GPIO/Relay)
    has_sensor BOOLEAN DEFAULT TRUE,         -- Ngăn có cảm biến vật cản nhận diện đồ hay không
    is_door_open BOOLEAN DEFAULT FALSE,      -- Trạng thái vật lý của cửa (Đang mở hay đóng)
    status VARCHAR(20) DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'IN_USE', 'BROKEN'))
);

-- ==========================================
-- 5. ASSETS (Quản lý Thiết bị)
-- ==========================================
CREATE TABLE IF NOT EXISTS assets (
    id VARCHAR(50) PRIMARY KEY,
    asset_code VARCHAR(50) UNIQUE NOT NULL,  -- Mã vạch / RFID của thiết bị
    asset_name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    current_slot_id VARCHAR(50) REFERENCES locker_slots(id) ON DELETE SET NULL, -- Đang nằm chính xác ở ngăn nào (1-1 relationship)
    status VARCHAR(30) DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'BORROWED', 'MAINTENANCE', 'LOST')),
    condition_note TEXT,                     -- Ghi chú tình trạng vật lý (Trầy xước, hỏng...)
    image_url TEXT
);

-- ==========================================
-- 6. BORROW TRANSACTIONS (Quy trình Mượn/Trả)
-- ==========================================
CREATE TABLE IF NOT EXISTS borrow_transactions (
    id VARCHAR(50) PRIMARY KEY,
    transaction_code VARCHAR(50) UNIQUE NOT NULL,
    user_id VARCHAR(50) NOT NULL REFERENCES users(id),
    asset_id VARCHAR(50) NOT NULL REFERENCES assets(id),
    borrow_slot_id VARCHAR(50) NOT NULL REFERENCES locker_slots(id), -- Ngăn tủ lúc lấy ra
    return_slot_id VARCHAR(50) REFERENCES locker_slots(id),          -- Ngăn tủ lúc cất vào (Có thể khác lúc lấy)
    borrow_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expected_return_time TIMESTAMP NOT NULL,
    actual_return_time TIMESTAMP,
    status VARCHAR(30) DEFAULT 'BORROWING' CHECK (status IN ('BORROWING', 'RETURNED', 'OVERDUE', 'LOST'))
);

-- ==========================================
-- 7. SYSTEM LOGS (Lịch sử & Audit)
-- ==========================================
CREATE TABLE IF NOT EXISTS system_logs (
    id BIGSERIAL PRIMARY KEY,
    log_type VARCHAR(20) NOT NULL CHECK (log_type IN ('LOGIN', 'DOOR_OPEN', 'ADMIN_ACTION', 'ERROR')),
    user_id VARCHAR(50) REFERENCES users(id) ON DELETE SET NULL,
    locker_id VARCHAR(50) REFERENCES lockers(id) ON DELETE SET NULL,
    details JSONB,                           -- Chi tiết log: Tọa độ face bounding box, thao tác admin, hoặc lỗi phần cứng
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- INDEXES FOR HIGH-PERFORMANCE
-- ==========================================
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_emp_code ON users(employee_code);
CREATE INDEX IF NOT EXISTS idx_face_user ON face_samples(user_id);
CREATE INDEX IF NOT EXISTS idx_face_active ON face_samples(is_active);
CREATE INDEX IF NOT EXISTS idx_slots_locker ON locker_slots(locker_id);
CREATE INDEX IF NOT EXISTS idx_slots_status ON locker_slots(status);
CREATE INDEX IF NOT EXISTS idx_assets_slot ON assets(current_slot_id);
CREATE INDEX IF NOT EXISTS idx_assets_status ON assets(status);
CREATE INDEX IF NOT EXISTS idx_borrow_user ON borrow_transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_borrow_status ON borrow_transactions(status);
CREATE INDEX IF NOT EXISTS idx_logs_type ON system_logs(log_type);
CREATE INDEX IF NOT EXISTS idx_logs_time ON system_logs(created_at);

-- ==========================================
-- INITIAL SEED DATA
-- ==========================================
INSERT INTO roles (id, role_code, role_name, permissions) VALUES 
('ROLE-ADMIN', 'ADMIN', 'Trưởng phòng', '["all", "add_user", "remove_user", "open_all_lockers", "manage_assets"]'::jsonb),
('ROLE-SUB-ADMIN', 'SUB_ADMIN', 'Phó phòng', '["open_all_lockers", "manage_assets", "view_logs"]'::jsonb),
('ROLE-USER', 'USER', 'Nhân viên', '["borrow_asset", "return_asset", "view_own_history"]'::jsonb)
ON CONFLICT (id) DO NOTHING;
