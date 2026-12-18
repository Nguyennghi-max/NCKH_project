# Workflow: Đánh Giá & Kiểm Duyệt (Code Review Workflow)

Quy trình kiểm soát chất lượng mã nguồn trước khi tích hợp vào nhánh chính.

## 1. Tiêu Chí Tiếp Nhận Review
Trước khi gửi yêu cầu review:
- [ ] Mã nguồn đã được format chuẩn và không có lỗi linter/compiler.
- [ ] Tất cả các bài kiểm thử cục bộ (Unit/Integration Tests) đều pass.
- [ ] Bản mô tả PR/Diff nêu rõ: Mục đích thay đổi, cách thức kiểm tra, ảnh hưởng liên quan.

## 2. Các Bước Đánh Giá
1. **Kiểm Tra Tổng Thể**: Reviewer đối chiếu thay đổi với yêu cầu thiết kế từ `architect.md`.
2. **Rà Soát Chi Tiết**: Áp dụng `skills/code-review.md` để đánh giá từng dòng code.
3. **Phản Hồi & Thảo Luận**: Ghi nhận đánh giá vào `templates/review-template.md`.
4. **Chỉnh Sửa (Nấc lặp)**: Developer tiếp thu phản hồi, chỉnh sửa mã và cập nhật PR.
5. **Phê Duyệt Cuối Cùng**: Reviewer xác nhận đạt yêu cầu và cho phép tích hợp.
