# Skill: Systematic Debugging (Gỡ Lỗi Có Hệ Thống)

## 1. Mục Đích
Phương pháp luận chẩn đoán, cô lập và loại bỏ lỗi phần mềm một cách khoa học, tránh đoán mò (No Guesswork).

## 2. Các Giai Đoạn Gỡ Lỗi

### 1. Tái Hiện Lỗi (Reproduce)
- Tìm tập dữ liệu đầu vào tối thiểu gây ra lỗi (Minimal Reproducible Example).
- Xác định môi trường xuất hiện lỗi (OS, runtime version, configurations).

### 2. Cô Lập Phạm Vi (Isolate)
- Sử dụng phương pháp chia đôi (Binary Search / Git Bisect) hoặc log tracing để thu hẹp vùng nghi vấn.
- Đặt câu hỏi: "Dữ liệu bắt đầu bị sai lệch từ module / hàm nào?".

### 3. Đặt Giả Thuyết (Hypothesize)
- Đưa ra giả thuyết nguyên nhân dựa trên luồng logic và dữ liệu.
- Giả thuyết phải có khả năng kiểm chứng được (Falsifiable).

### 4. Kiểm Chứng Giả Thuyết (Test Hypothesis)
- Thêm assertions, breakpoints hoặc structured logs để xác minh giả thuyết.
- Nếu giả thuyết sai: Quay lại bước cô lập với dữ kiện mới.

### 5. Khắc Phục & Bổ Sung Hàng Rào (Fix & Guard)
- Viết một bài kiểm thử tự động thất bại mô phỏng chính xác lỗi vừa tìm thấy (Regression Test).
- Sửa lỗi trong mã nguồn cho đến khi test này chuyển sang trạng thái thành công.
- Xác nhận không có tác dụng phụ (Side effects).
