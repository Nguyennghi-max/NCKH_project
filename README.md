# NCKH Vision AI - Hệ Thống Nhận Diện Khuôn Mặt & Điều Khiển Hướng

Hệ thống Web chạy cục bộ (Local Web App) kết hợp công nghệ Thị giác máy tính (Computer Vision) và Điều khiển tự động phục vụ nghiên cứu khoa học (NCKH), bám mục tiêu camera / xe tự hành / robot pan-tilt.

---

## 1. Tính Năng Nổi Bật

### 🎯 1. Màn Hình Điều Khiển Hiển Thị Hướng Điều Khiển
- **La bàn / Đồng hồ hướng động**: Tự động tính toán góc lệch vector ($\theta^\circ$), độ lệch ngang ($dx$), độ lệch dọc ($dy$) và khoảng cách tương đối của khuôn mặt so với tâm camera.
- **Hiển thị trực quan hướng điều khiển**:
  - `⬆️ TIẾN`: Khi khuôn mặt ở xa (tỉ lệ diện tích nhỏ).
  - `⬇️ LÙI`: Khi khuôn mặt quá gần camera.
  - `⬅️ RẼ TRÁI`: Khi khuôn mặt lệch sang trái.
  - `➡️ RẼ PHẢI`: Khi khuôn mặt lệch sang phải.
  - `🎯 CHÍNH GIỮA (ĐÃ KHÓA)`: Khi mục tiêu nằm gọn trong vùng an toàn (deadband) ở tâm màn hình.
  - `⏹️ DỪNG`: Khi không có khuôn mặt trong khung hình hoặc người dùng can thiệp dừng.
- **Bàn điều khiển D-Pad & Phím tắt bàn phím**:
  - Nút bấm trực quan (Lên, Xuống, Trái, Phải, Dừng khẩn cấp).
  - Hỗ trợ phím tắt: `W`, `A`, `S`, `D` và `Space`.
  - Thanh trượt điều chỉnh tốc độ di chuyển (10% - 100%).
  - Chuyển đổi linh hoạt giữa 2 chế độ:
    - **Tự động bám mặt (Auto-Tracking)**: Tự động tính toán hướng lái theo vị trí khuôn mặt.
    - **Thủ công (Manual Control)**: Người dùng điều khiển trực tiếp qua giao diện hoặc bàn phím.

### 👤 2. Nhận Diện Khuôn Mặt & Hiển Thị Thông Tin Hồ Sơ
- **Nhận diện thời gian thực (Real-time Face Recognition)**:
  - Sử dụng mô hình Deep Learning **YuNet** (Face Detection) và **SFace** (Face Recognition 128D) từ OpenCV Zoo.
  - Tốc độ xử lý siêu nhanh (~15 - 25ms, đạt 30+ FPS trên CPU).
- **Thẻ thông tin người dùng (Identity Card)**:
  - Khi camera nhận diện được khuôn mặt đã đăng ký:
    - Hiển thị huy hiệu `✅ ĐÃ XÁC MINH` kèm âm báo (Chime).
    - Ảnh chân dung đã đăng ký.
    - Họ và tên, Mã định danh / MSSV / ID.
    - Chức vụ / Đơn vị / Phòng ban.
    - Thanh đo độ khớp nhận diện (% Confidence).
    - Thời điểm nhận diện và Ghi chú đề tài.
  - Khi phát hiện người chưa có trong hệ thống:
    - Hiển thị trạng thái `⚠️ NGƯỜI LẠ (CHƯA ĐĂNG KÝ)`.
    - Nút bấm `Đăng ký người này vào hệ thống` để đăng ký tức thời chỉ với 1 click!
- **Hệ thống Quản lý Danh mục Khuôn mặt**:
  - Xem danh sách thành viên đã lưu trong cơ sở dữ liệu `data/faces_db.json`.
  - Hỗ trợ xóa hồ sơ hoặc tải ảnh từ máy tính để thêm thành viên mới.

---

## 2. Cấu Trúc Dự Án

```text
project_NCKH/
├── data/
│   ├── avatars/                  # Lưu ảnh chân dung các thành viên
│   └── faces_db.json             # Cơ sở dữ liệu thông tin & vector đặc trưng 128D
├── models_cache/
│   ├── face_detection_yunet_...  # Mô hình YuNet phát hiện khuôn mặt
│   └── face_recognition_sface_...# Mô hình SFace trích xuất đặc trưng
├── src/
│   ├── controllers/
│   │   └── motion_controller.py  # Thuật toán tính toán hướng bám & điều khiển
│   ├── data/
│   │   └── face_db.py            # Quản lý cơ sở dữ liệu hồ sơ khuôn mặt
│   ├── models/
│   │   └── face_engine.py        # Module nhận diện YuNet + SFace
│   └── server/
│       ├── app.py                # Máy chủ FastAPI & API luồng video
│       └── templates/
│           └── index.html        # Giao diện Web Dashboard công nghệ cao
├── tests/
│   ├── test_face_engine.py       # Kiểm thử tự động nhận diện khuôn mặt
│   └── test_motion_controller.py # Kiểm thử thuật toán điều khiển hướng
├── run_app.py                    # Script một chạm khởi động ứng dụng
└── README.md
```

---

## 3. Hướng Dẫn Khởi Chạy

Chỉ cần chạy lệnh sau tại thư mục dự án:

```powershell
python run_app.py
```

Hệ thống sẽ:
1. Nạp mô hình nhận diện khuôn mặt.
2. Mở camera webcam máy tính.
3. Khởi chạy máy chủ FastAPI tại cổng 8000.
4. Tự động mở trình duyệt web tại địa chỉ: `http://localhost:8000`.

---

## 4. Kiểm Thử Hệ Thống

Chạy toàn bộ bài kiểm thử tự động bằng pytest:

```powershell
python -m pytest tests/test_face_engine.py tests/test_motion_controller.py -v
```
cấu trúc bổ sung 
# HỆ THỐNG QUẢN LÝ MƯỢN TRẢ THIẾT BỊ BẰNG NHẬN DIỆN KHUÔN MẶT

## 1. Tổng quan

Hệ thống được xây dựng nhằm quản lý quá trình mượn và trả thiết bị trong doanh nghiệp thông qua xác thực người dùng bằng nhận diện khuôn mặt.

Mục tiêu:

- Quản lý nhân viên.
- Quản lý thiết bị.
- Quản lý mượn trả thiết bị.
- Xác thực người dùng bằng khuôn mặt.
- Ghi nhận toàn bộ lịch sử thao tác.
- Truy vết đầy đủ ngày giờ và người thực hiện.
- Hỗ trợ triển khai thực tế tại doanh nghiệp.

---

# 2. Kiến trúc hệ thống

```text
┌─────────────────┐
│ Webcam / Camera │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Recognition AI  │
│ InsightFace     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ FastAPI Backend │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ PostgreSQL      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Web Dashboard   │
│ React / NextJS  │
└─────────────────┘
```

---

# 3. Phân quyền hệ thống

## 3.1 Administrator

Administrator có toàn quyền trên hệ thống.

### Quản lý người dùng

- Thêm nhân viên
- Cập nhật thông tin nhân viên
- Xóa nhân viên
- Khóa tài khoản
- Mở khóa tài khoản
- Đăng ký khuôn mặt nhân viên

### Quản lý thiết bị

- Thêm thiết bị
- Chỉnh sửa thiết bị
- Xóa thiết bị
- Cập nhật trạng thái thiết bị

### Quản lý mượn trả

- Tạo giao dịch mượn
- Xác nhận trả thiết bị
- Theo dõi lịch sử mượn trả
- Xem báo cáo

### Quản lý hệ thống

- Xem log
- Xem audit log
- Quản lý camera
- Quản lý AI Recognition
- Quản lý cấu hình hệ thống

---

## 3.2 User (Nhân viên)

Nhân viên chỉ được phép thực hiện nghiệp vụ mượn trả.

### Chức năng

- Xem danh sách thiết bị
- Mượn thiết bị
- Trả thiết bị
- Xem lịch sử mượn trả của bản thân

### Không được phép

- Thêm người dùng
- Xóa người dùng
- Chỉnh sửa thiết bị
- Xóa thiết bị
- Truy cập dữ liệu của người khác
- Truy cập cấu hình hệ thống

---

# 4. Luồng nghiệp vụ

## Mượn thiết bị

```text
Nhân viên
     │
     ▼
Nhận diện khuôn mặt
     │
     ▼
Xác thực thành công
     │
     ▼
Chọn thiết bị
     │
     ▼
Tạo giao dịch mượn
     │
     ▼
Ghi Audit Log
```

---

## Trả thiết bị

```text
Nhân viên
     │
     ▼
Nhận diện khuôn mặt
     │
     ▼
Xác thực thành công
     │
     ▼
Trả thiết bị
     │
     ▼
Cập nhật giao dịch
     │
     ▼
Ghi Audit Log
```

---

# 5. Thiết kế cơ sở dữ liệu

## 5.1 Roles

Lưu thông tin các nhóm quyền.

```sql
roles
```

| Column | Type |
|----------|---------|
| id | UUID |
| role_name | VARCHAR |
| description | TEXT |
| created_at | TIMESTAMP |

Ví dụ:

```text
ADMIN
USER
```

---

## 5.2 Users

Lưu thông tin người sử dụng hệ thống.

```sql
users
```

| Column | Type |
|----------|---------|
| id | UUID |
| employee_code | VARCHAR |
| full_name | VARCHAR |
| email | VARCHAR |
| phone | VARCHAR |
| department | VARCHAR |
| role_id | UUID |
| status | VARCHAR |
| created_at | TIMESTAMP |
| updated_at | TIMESTAMP |
| deleted_at | TIMESTAMP |

### Trạng thái

```text
ACTIVE
INACTIVE
LOCKED
```

---

## 5.3 Face Samples

Lưu dữ liệu khuôn mặt của nhân viên.

```sql
face_samples
```

| Column | Type |
|----------|---------|
| id | UUID |
| user_id | UUID |
| image_path | TEXT |
| embedding_id | VARCHAR |
| quality_score | DECIMAL |
| model_version | VARCHAR |
| created_at | TIMESTAMP |

Một nhân viên có thể có nhiều mẫu khuôn mặt.

Ví dụ:

```text
Front
Left
Right
With Glasses
```

---

## 5.4 Assets

Lưu thông tin thiết bị.

```sql
assets
```

| Column | Type |
|----------|---------|
| id | UUID |
| asset_code | VARCHAR |
| asset_name | VARCHAR |
| category | VARCHAR |
| serial_number | VARCHAR |
| location | VARCHAR |
| status | VARCHAR |
| created_at | TIMESTAMP |
| updated_at | TIMESTAMP |

### Trạng thái

```text
AVAILABLE
BORROWED
BROKEN
MAINTENANCE
LOST
```

---

## 5.5 Borrow Transactions

Lưu lịch sử mượn trả.

```sql
borrow_transactions
```

| Column | Type |
|----------|---------|
| id | UUID |
| transaction_code | VARCHAR |
| user_id | UUID |
| asset_id | UUID |
| borrow_time | TIMESTAMP |
| expected_return_time | TIMESTAMP |
| actual_return_time | TIMESTAMP |
| status | VARCHAR |
| created_at | TIMESTAMP |

### Trạng thái

```text
BORROWING
RETURNED
OVERDUE
```

---

## 5.6 Cameras

Quản lý camera nhận diện.

```sql
cameras
```

| Column | Type |
|----------|---------|
| id | UUID |
| camera_name | VARCHAR |
| camera_ip | VARCHAR |
| location | VARCHAR |
| status | VARCHAR |
| created_at | TIMESTAMP |

---

## 5.7 Recognition Events

Lưu toàn bộ dữ liệu nhận diện khuôn mặt.

```sql
recognition_events
```

| Column | Type |
|----------|---------|
| id | UUID |
| user_id | UUID |
| camera_id | UUID |
| similarity_score | DECIMAL |
| liveness_score | DECIMAL |
| recognition_status | VARCHAR |
| captured_image | TEXT |
| captured_at | TIMESTAMP |

### Trạng thái

```text
RECOGNIZED
UNKNOWN
REJECTED
```

---

## 5.8 Login History

Lưu lịch sử đăng nhập.

```sql
login_history
```

| Column | Type |
|----------|---------|
| id | UUID |
| user_id | UUID |
| login_time | TIMESTAMP |
| logout_time | TIMESTAMP |
| ip_address | VARCHAR |
| device_info | TEXT |
| login_status | VARCHAR |

---

## 5.9 Audit Logs

Bảng quan trọng nhất của hệ thống.

Lưu toàn bộ hành động được thực hiện.

```sql
audit_logs
```

| Column | Type |
|----------|---------|
| id | UUID |
| user_id | UUID |
| action | VARCHAR |
| entity_type | VARCHAR |
| entity_id | UUID |
| old_data | JSONB |
| new_data | JSONB |
| ip_address | VARCHAR |
| user_agent | TEXT |
| created_at | TIMESTAMP |

---

# 6. Các hành động cần ghi Audit

## Quản lý người dùng

```text
CREATE_USER
UPDATE_USER
DELETE_USER
LOCK_USER
UNLOCK_USER
```

## Quản lý khuôn mặt

```text
REGISTER_FACE
UPDATE_FACE
DELETE_FACE
```

## Quản lý thiết bị

```text
CREATE_ASSET
UPDATE_ASSET
DELETE_ASSET
CHANGE_ASSET_STATUS
```

## Mượn trả thiết bị

```text
BORROW_ASSET
RETURN_ASSET
EXTEND_BORROW
```

## Hệ thống

```text
LOGIN
LOGOUT
CHANGE_SETTING
```

---

# 7. Quan hệ dữ liệu

```text
roles
 └── users

users
 ├── face_samples
 ├── borrow_transactions
 ├── recognition_events
 ├── login_history
 └── audit_logs

assets
 └── borrow_transactions

cameras
 └── recognition_events
```

---

# 8. Truy vết dữ liệu

Hệ thống phải lưu đầy đủ:

- Người thực hiện
- Thao tác thực hiện
- Thiết bị bị tác động
- Địa chỉ IP
- Trình duyệt
- Thời gian thực hiện

Ví dụ:

```text
2026-09-26 08:01:15
ADMIN tạo nhân viên Nguyễn Văn A

2026-09-26 08:15:12
Nguyễn Văn A nhận diện thành công

2026-09-26 08:15:15
Nguyễn Văn A mượn Laptop Dell 5420

2026-09-26 08:15:16
Ghi Audit Log BORROW_ASSET
```

---

# 9. Định hướng mở rộng

Giai đoạn tiếp theo có thể bổ sung:

- QR Code Check-in
- RFID
- Mobile App
- Notification Email
- Telegram Bot
- Dashboard KPI
- AI Camera RTSP
- Multi Branch
- Multi Warehouse
- Asset Maintenance Management
- Asset Depreciation Tracking

---

# 10. Công nghệ đề xuất

## Frontend

```text
NextJS
React
TypeScript
TailwindCSS
```

## Backend

```text
FastAPI
Python
SQLAlchemy
JWT Authentication
```

## AI Service

```text
InsightFace 2.0
ONNX Runtime
```

## Database

```text
PostgreSQL
``