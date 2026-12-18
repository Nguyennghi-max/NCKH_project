# Skill: Refactoring (Tái Cấu Trúc Mã Nguồn)

## 1. Khái Niệm
Tái cấu trúc là quá trình thay đổi cấu trúc bên trong của phần mềm nhằm làm cho nó dễ hiểu, dễ mở rộng và ít tốn chi phí bảo trì hơn mà **không làm thay đổi hành vi bên ngoài** của hệ thống.

## 2. Dấu Hiệu Mã Cần Tái Cấu Trúc (Code Smells)
- **Long Method**: Hàm quá dài, làm nhiều việc cùng lúc.
- **Large Class**: Lớp đảm nhận quá nhiều trách nhiệm (vi phạm Single Responsibility).
- **Duplicated Code**: Logic giống nhau xuất hiện ở nhiều nơi.
- **Primitive Obsession**: Lạm dụng kiểu dữ liệu nguyên thủy thay vì tạo Value Objects / Types.
- **Feature Envy**: Một hàm truy cập dữ liệu của đối tượng khác nhiều hơn đối tượng của chính nó.

## 3. Quy Tắc Vàng Khi Tái Cấu Trúc
1. **Phải có bài kiểm thử bảo vệ (Safety Net)**: Không bao giờ tái cấu trúc nếu chưa có bộ test bao phủ đầy đủ.
2. **Từng bước nhỏ (Baby Steps)**: Mỗi lần thay đổi một chi tiết nhỏ và chạy lại test ngay lập tức.
3. **Tách biệt thêm tính năng và tái cấu trúc**: Không vừa refactor vừa thêm tính năng mới trong cùng một commit.
