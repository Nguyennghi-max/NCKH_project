# Skill: Code Review (Đánh Giá Mã Nguồn)

## 1. Mục Tiêu Đánh Giá
Đảm bảo mã nguồn trước khi merge đáp ứng đầy đủ tiêu chuẩn về logic, bảo mật, hiệu năng, phong cách và khả năng bảo trì.

## 2. Checklist Đánh Giá Toàn Diện

### A. Tính Đúng Đắn (Correctness & Logic)
- [ ] Mã nguồn có thực hiện đúng và đủ yêu cầu nghiệp vụ không?
- [ ] Các trường hợp biên (Null, Empty, Negative, Overflow) đã được xử lý chưa?
- [ ] Luồng xử lý lỗi và ngoại lệ có hợp lý và an toàn không?

### B. Kiến Trúc & Thiết Kế (Architecture & Design)
- [ ] Mã nguồn có tuân thủ cấu trúc phân tầng và thiết kế của `architect.md` không?
- [ ] Có vi phạm nguyên lý SOLID hay lặp mã (DRY) không?
- [ ] Giao diện hàm (Signature) và kiểu dữ liệu có tường minh không?

### C. Hiệu Năng & Tài Nguyên (Performance & Resource Management)
- [ ] Có truy vấn CSDL trong vòng lặp (N+1 query problem) không?
- [ ] Có rò rỉ tài nguyên (File handles, database connections, streams không đóng) không?
- [ ] Độ phức tạp thời gian/không gian ($O(N)$) có tối ưu cho bài toán không?

### D. Kiểm Thử & An Toàn (Testing & Security)
- [ ] Có bài kiểm thử tự động đi kèm cho các luồng mới không?
- [ ] Có hardcode secrets, tokens, passwords trong mã nguồn không?
- [ ] Dữ liệu đầu vào từ bên ngoài đã được kiểm duyệt/sanitize chưa?
