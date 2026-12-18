# Workflow: Phát Triển Tính Năng Mới (New Feature)

Quy trình chuẩn mực từ khi tiếp nhận yêu cầu đến khi tích hợp tính năng mới vào hệ thống.

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant Arch as Architect
    participant Res as Researcher
    participant Dev as Developer
    participant Test as Tester
    participant Sec as Security
    participant Rev as Reviewer
    participant Doc as Documenter

    User->>Arch: Yêu cầu tính năng mới
    opt Cần tìm hiểu công nghệ
        Arch->>Res: Nghiên cứu thư viện / giải pháp
        Res-->>Arch: Báo cáo kỹ thuật
    end
    Arch->>Arch: Thiết kế module & lập ADR
    Arch->>Dev: Bàn giao đặc tả kỹ thuật
    Dev->>Dev: Triển khai theo TDD
    Dev->>Test: Chuyển giao code & unit tests
    Test->>Test: Viết integration tests & kiểm định
    Test-->>Dev: Phản hồi lỗi (nếu có)
    Dev->>Sec: Rà soát bảo mật
    Sec-->>Dev: Duyệt an toàn
    Dev->>Rev: Yêu cầu Code Review
    Rev-->>Dev: Phê duyệt (Approved)
    Rev->>Doc: Cập nhật tài liệu
    Doc->>User: Thông báo hoàn thành tính năng
```

## Các Giai Đoạn Chi Tiết

1. **Phân Tích & Thiết Kế (Architect & Researcher)**
   - Tiếp nhận bài toán, phân tích tác động tới hệ thống hiện tại.
   - Viết ADR nếu có quyết định công nghệ quan trọng (`templates/adr-template.md`).

2. **Hiện Thực Hóa (Developer)**
   - Lập trình tính năng áp dụng phương pháp TDD (`skills/tdd.md`).
   - Tự kiểm thử toàn diện trên môi trường dev.

3. **Kiểm Định & Đảm Bảo Chất Lượng (Tester & Security)**
   - Viết kịch bản kiểm thử tích hợp, kiểm thử biên.
   - Quét lỗ hổng và rà soát an toàn thông tin.

4. **Kiểm Duyệt & Đóng Gói (Reviewer & Documenter)**
   - Tiến hành review mã nguồn (`skills/code-review.md`).
   - Cập nhật tài liệu kỹ thuật, hướng dẫn sử dụng và changelog.
