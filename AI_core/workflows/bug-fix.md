# Workflow: Xử Lý Lỗi (Bug Fix)

Quy trình phát hiện, khoanh vùng và khắc phục lỗi hệ thống triệt để.

```mermaid
flowchart TD
    A[Báo cáo lỗi / Bug Report] --> B[Tester: Tái hiện lỗi & tạo Test thất bại]
    B --> C[Developer: Áp dụng kỹ năng Debug & RCA]
    C --> D[Developer: Sửa lỗi mã nguồn]
    D --> E[Chạy lại Test thất bại ban đầu]
    E -- Vẫn Thất Bại --> C
    E -- Thành Công --> F[Tester: Chạy bộ Regression Test toàn diện]
    F --> G[Reviewer: Đánh giá bản vá & tác dụng phụ]
    G --> H[Hoàn thành sửa lỗi & cập nhật tài liệu]
```

## Các Bước Thực Hiện
1. **Tái hiện (Reproduce)**: Tester tái hiện lỗi và tạo kịch bản test tự động thất bại (Failing Test Case).
2. **Chẩn đoán (Diagnose)**: Developer dùng `skills/debug.md` và `skills/root-cause-analysis.md` để tìm gốc rễ vấn đề.
3. **Khắc phục (Fix)**: Sửa mã nguồn sao cho test thất bại ở Bước 1 chuyển sang màu xanh (Pass).
4. **Kiểm thử hồi quy (Regression Testing)**: Tester chạy toàn bộ test suite để đảm bảo bản vá không làm hỏng chức năng sẵn có.
5. **Duyệt & Đóng bug (Sign-off)**: Reviewer kiểm duyệt code và Documenter cập nhật nhật ký sự cố.
