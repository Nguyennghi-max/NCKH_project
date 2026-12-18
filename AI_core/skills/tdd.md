# Skill: Test-Driven Development (TDD)

## 1. Triết Lý Cốt Lõi
> "Không viết bất kỳ dòng mã sản xuất nào trừ khi có một bài kiểm thử đang thất bại vì chưa có dòng mã đó."

## 2. Chu Kỳ Red - Green - Refactor

```mermaid
stateDiagram-v2
    [*] --> Red: 1. Viết Test Thất Bại
    Red --> Green: 2. Viết Code Tối Giản Để Pass
    Green --> Refactor: 3. Tối Ưu Hóa & Làm Sạch Mã
    Refactor --> Red: Tiếp Tục Chu Kỳ Tiếp Theo
```

### Bước 1: Red (Đỏ)
- Viết một bài kiểm thử cho một đơn vị hành vi nhỏ tiếp theo.
- Chạy test và **chắc chắn rằng test thất bại** vì tính năng chưa được hiện thực (hoặc lỗi biên dịch).

### Bước 2: Green (Xanh)
- Viết mã nguồn sản xuất vừa đủ nhanh nhất có thể để bài kiểm thử vượt qua.
- Chấp nhận mã có thể chưa tối ưu hoàn hảo ở bước này, miễn là pass test.

### Bước 3: Refactor (Tái Cấu Trúc)
- Loại bỏ mã trùng lặp (DRY).
- Tinh chỉnh tên biến/hàm cho rõ ràng, chuẩn hóa cấu trúc.
- Chạy lại toàn bộ test suite để đảm bảo mã vẫn giữ trạng thái **Green**.

## 3. Checklist Tuân Thủ
- [ ] Test có tính độc lập (Isolate), không phụ thuộc thứ tự chạy.
- [ ] Test nhanh (Fast), có thể chạy thường xuyên trong vài giây.
- [ ] Assertion rõ ràng, thông báo lỗi dễ hiểu khi fail.
