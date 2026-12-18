# Định Nghĩa Chỉ Số Đánh Giá (Evaluation Metrics)

## 1. Chỉ Số Chất Lượng Mô Hình (Accuracy Metrics)

### Mean Average Precision (mAP)
- **IoU Thresholds**: Đánh giá tại IoU = 0.50 (`mAP@50`) và trung bình qua 10 ngưỡng IoU từ 0.50 đến 0.95 với bước nhảy 0.05 (`mAP@50:95`).
- **Precision - Recall Curve**: Đo đạc diện tích dưới đường cong PR cho từng class riêng biệt.

### Confusion Matrix
- Đo đạc tỷ lệ nhầm lẫn giữa các class và tỷ lệ nhầm lẫn giữa vật thể với nền (Background False Positives).

## 2. Chỉ Số Hiệu Năng Vận Hành (Operational Metrics)
- **Latency (ms)**: Thời gian từ khi nhận tensor ảnh đầu vào đến khi trả về danh sách bounding boxes sau NMS.
- **FPS (Frames Per Second)**: Tần số xử lý liên tục ở chế độ streaming.
- **VRAM Utilization**: Dung lượng bộ nhớ đồ họa tiêu thụ ở batch size = 1 và batch size = 8.
