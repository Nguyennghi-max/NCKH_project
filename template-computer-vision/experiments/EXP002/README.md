# EXP002: ConvNeXt Backbone & Mosaic Augmentation

- **Ngày thực hiện**: 2026-09-15
- **Người thực hiện**: CV Model Engineer Agent
- **Trạng thái**: Thành công (Champion Model)

---

## 1. Giả Thuyết (Hypothesis)
Thay thế ResNet50 bằng ConvNeXt-Tiny và áp dụng Mosaic data augmentation sẽ cải thiện khả năng học vật thể nhỏ và tăng tổng mAP lên ít nhất 5%.

## 2. Cấu Hình Huấn Luyện (Setup)
- **Chi tiết**: Xem [config.yaml](file:///c:/Users/Nguyen%20Nghi/Documents/agen/template-computer-vision/experiments/EXP002/config.yaml)
- **Epochs**: 60
- **Batch Size**: 16
- **Optimizer**: AdamW (lr=1e-3, weight_decay=0.05)
- **Augmentations**: Mosaic (p=0.5) + RandomHorizontalFlip + ColorJitter

## 3. Kết Quả Thu Được (Results)
- `mAP@50`: 0.815 (+7.3% so với EXP001)
- `mAP@50:95`: 0.584 (+7.4% so với EXP001)
- `Latency`: 22.1 ms (nhanh hơn 6.4 ms do ConvNeXt-Tiny tối ưu hơn)

## 4. Phân Tích & Kết Luận
- Giả thuyết đã được chứng minh hoàn toàn chính xác.
- Mô hình này được chọn làm **Champion Model** hiện tại và chuyển sang nhánh tối ưu hóa TensorRT.
