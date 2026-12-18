# BỘ DỮ LIỆU KHUÔN MẶT (FACE DATASET) - NCKH SMART HUB

Thư mục này dùng để lưu trữ các ảnh chụp chính diện của nhân sự / thành viên phục vụ nhận diện khuôn mặt tự động.

## 1. Quy ước đặt tên tệp ảnh:
Hệ thống tự động phân tích tên tệp để nhận dạng nhân sự hoặc tự động tạo nhân sự mới:
- **`[Mã_Nhân_Viên]_[Họ_Và_Tên].jpg`** (Khuyến nghị tốt nhất)
  - Ví dụ: `NV-202601_NguyenVanNghi.jpg`
  - Ví dụ: `NV-202602_TranThiMai.png`
- **`[Mã_Nhân_Viên].jpg`** (Nếu nhân sự đã có trong hệ thống)
  - Ví dụ: `NV-202601.jpg`
- **`[Họ_Và_Tên].jpg`** (Tự động sinh mã nhân sự mới)
  - Ví dụ: `HoangMinhTri.jpg`

## 2. Tiêu chuẩn ảnh:
- Ảnh chụp chính diện khuôn mặt (Frontal Face), mắt nhìn thẳng.
- Không đeo khẩu trang hoặc kính râm tối màu.
- Độ sáng đều, không bị chói sáng hoặc quá tối.
- Định dạng hỗ trợ: `.jpg`, `.jpeg`, `.png`, `.webp`.

## 3. Cách nạp vào hệ thống:
### Cách 1: Nạp qua dòng lệnh (CLI):
```powershell
python tools/import_dataset.py --dir dataset
```

### Cách 2: Nạp qua Giao diện Web Admin:
- Truy cập Cổng Quản Lý -> Quản Lý Tài Khoản & FaceID.
- Bấm **"Đăng Ký Mẫu FaceID"** -> Chọn tab **"Tải Lên Ảnh Chụp Chính Diện"** để tải từng ảnh.
- Hoặc bấm **"Nhập Thư Mục Dataset"** để tự động quét toàn bộ thư mục này.
