# Skill: Root Cause Analysis (Phân Tích Nguyên Nhân Gốc Rễ - RCA)

## 1. Mục Đích
Xác định tận gốc nguồn cơn của sự cố nghiêm trọng hoặc lỗi logic lặp lại, nhằm đưa ra giải pháp phòng ngừa vĩnh viễn thay vì chỉ vá phần ngọn.

## 2. Kỹ Thuật 5 Whys (5 Câu Hỏi Tại Sao)
Lặp lại câu hỏi "Tại sao?" ít nhất 5 lần để đào sâu qua từng tầng biểu hiện:

1. **Hiện tượng**: Tại sao hệ thống trả về HTTP 500?
   - *Trả lời*: Vì hàm xử lý đơn hàng ném ngoại lệ `NullReferenceException`.
2. **Tại sao lại có Null?**:
   - *Trả lời*: Vì trường `discount_code` trong payload không tồn tại đối tượng tương ứng trong DB.
3. **Tại sao không tồn tại nhưng vẫn gọi?**:
   - *Trả lời*: Vì API không kiểm tra tính hợp lệ của mã giảm giá trước khi áp dụng.
4. **Tại sao API không kiểm tra?**:
   - *Trả lời*: Vì tài liệu kỹ thuật không định nghĩa validation rule cho trường này.
5. **Tại sao tài liệu thiếu? (Nguyên nhân gốc)**:
   - *Trả lời*: Vì quy trình thiết kế tính năng thiếu bước duyệt của `architect.md` và `reviewer.md`.

## 3. Biểu Đồ Xương Cá (Ishikawa / Fishbone Diagram)
Phân tích theo 4 nhóm yếu tố:
- **Con người (People)**: Thiếu đào tạo, hiểu sai yêu cầu.
- **Quy trình (Process)**: Thiếu checklist, bỏ qua khâu review.
- **Công nghệ (Technology)**: Lỗi thư viện bên thứ ba, timeout kết nối.
- **Môi trường (Environment)**: Cấu hình server, tài nguyên quá tải.

## 4. Hành Động Phòng Ngừa (Corrective & Preventative Actions - CAPA)
- Biện pháp khắc phục tức thời (Sửa lỗi, hồi phục dịch vụ).
- Biện pháp phòng ngừa lâu dài (Cập nhật quy trình, bổ sung linter/test tự động).
