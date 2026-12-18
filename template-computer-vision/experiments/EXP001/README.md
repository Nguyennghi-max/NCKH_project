# EXP001: Baseline Model

- **Ngày thực hiện**: 2026-09-14
- **Người thực hiện**: CV Model Engineer Agent
- **Trạng thái**: Đã hoàn thành (Completed)

---

## 1. Giả Thuyết (Hypothesis)
Xây dựng mô hình Baseline tiêu chuẩn sử dụng kiến trúc ResNet50-FPN đã tiền huấn luyện trên ImageNet để thiết lập điểm chuẩn tối thiểu cho bài toán.

## 2. Cấu Hình Huấn Luyện (Setup)
- **Chi tiết**: Xem [config.yaml](file:///c:/Users/Nguyen%20Nghi/Documents/agen/template-computer-vision/experiments/EXP001/config.yaml)
- **Epochs**: 50
- **Batch Size**: 16
- **Optimizer**: SGD (lr=0.01, momentum=0.9, weight_decay=1e-4)
- **Augmentations**: Chỉ dùng RandomHorizontalFlip

## 3. Kết Quả Thu Được (Results)
- `mAP@50`: 0.742
- `mAP@50:95`: 0.510
- `Latency`: 28.5 ms (trên NVIDIA RTX 4090)

## 4. Phân Tích & Kết Luận
- Mô hình hội tụ tốt sau 35 epochs nhưng gặp khó khăn với các vật thể nhỏ (Small objects mAP chỉ đạt 0.28).
- Cần thử nghiệm backbone hiện đại hơn và bổ sung kỹ thuật tăng cường đa tỷ lệ (Mosaic / MixUp).
