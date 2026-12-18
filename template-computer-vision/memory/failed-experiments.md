# Nhật Ký Thí Nghiệm Thất Bại (Failed Experiments Log)

Mọi thử nghiệm không đạt kỳ vọng đều có giá trị lớn nếu được ghi chép nguyên nhân rõ ràng, giúp dự án tiết kiệm tài nguyên GPU trong tương lai.

---

## 1. Thí Nghiệm: Thử Nghiệm Focal Loss Alpha Quá Cao
- **Thời gian**: 2026-09-10
- **Ý tưởng**: Dùng Focal Loss với `alpha = 0.75` và `gamma = 3.0` để khắc phục mất cân bằng lớp.
- **Kết quả**: Mô hình triệt tiêu hoàn toàn gradient của các mẫu dễ học, gradient dao động dữ dội và loss ném ra `NaN` ở epoch thứ 4.
- **Nguyên nhân gốc rễ**: Giá trị gamma = 3.0 quá dốc trong khi learning rate ban đầu (0.01) quá lớn.
- **Bài học rút ra**: Khi tăng gamma lên > 2.0, cần giảm learning rate xuống ít nhất 5 lần và áp dụng gradient clipping (`max_norm = 10.0`).

## 2. Thí Nghiệm: Áp Dụng RandomErasing Quá Mạnh Cho Vật Thể Nhỏ
- **Thời gian**: 2026-09-12
- **Ý tưởng**: Áp dụng RandomErasing với tỷ lệ che phủ lên tới 40% diện tích ảnh.
- **Kết quả**: `mAP` của lớp vật thể nhỏ (`helmet`) sụt giảm từ 0.45 xuống 0.21.
- **Nguyên nhân**: Hộp che ngẫu nhiên xóa hoàn toàn các vật thể kích thước nhỏ mà nhãn ground-truth vẫn tồn tại, khiến mô hình bị phạt sai vô lý.
- **Bài học rút ra**: Giới hạn diện tích xóa tối đa không quá 10% hoặc chỉ áp dụng xóa cục bộ bên trong bounding box của vật thể lớn.
