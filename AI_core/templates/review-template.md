# Biên Bản Đánh Giá Mã Nguồn (Code Review Feedback)

- **Người đánh giá**: [Reviewer Agent / Tên]
- **Mã PR / Task**: [#PR_ID hoặc Tên nhánh]
- **Thời gian**: [YYYY-MM-DD]
- **Kết quả đánh giá**: [APPROVED | REQUEST_CHANGES | COMMENT]

---

## 1. Tóm Tắt Đánh Giá (Summary)
Tóm tắt ngắn gọn về chất lượng tổng thể của mã nguồn và mức độ hoàn thiện so với yêu cầu đề ra.

## 2. Điểm Tốt (Strengths)
- Cấu trúc mã nguồn rõ ràng, tuân thủ tốt nguyên lý phân tầng.
- Bộ test đi kèm đầy đủ, xử lý tốt các trường hợp biên.

## 3. Vấn Đề Cần Khắc Phục (Issues & Improvements)

### Mức độ: Khẩn cấp / Chặn merge (Blocker 🔴)
- **Vị trí**: `path/to/file.ext:L123`
- **Vấn đề**: [Mô tả lỗi logic, lỗ hổng bảo mật hoặc nguy cơ crash]
- **Giải pháp đề xuất**: [Đoạn mã gợi ý hoặc hướng dẫn khắc phục]

### Mức độ: Đề xuất cải tiến (Improvement 🟡)
- **Vị trí**: `path/to/file.ext:L45`
- **Vấn đề**: [Tối ưu hóa hiệu năng, đặt tên biến rõ nghĩa hơn]
- **Giải pháp đề xuất**: [Đoạn mã gợi ý]

### Mức độ: Góp ý nhỏ (Nitpick 🟢)
- **Vị trí**: `path/to/file.ext:L78`
- **Góp ý**: [Định dạng, khoảng trắng, typo trong comments]

## 4. Kết Luận
[Ghi chú thêm hoặc điều kiện để được phê duyệt lần review tiếp theo]
