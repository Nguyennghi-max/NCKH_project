# Tài Liệu Dữ Liệu (Datasets Specification)

## 1. Nguồn Dữ Liệu (Data Sources)
- **Tập dữ liệu gốc**: [Tên bộ dữ liệu nội bộ hoặc công khai, vd: COCO, OpenImages, Custom Dataset]
- **Định dạng nhãn**: [COCO JSON | YOLO TXT | Pascal VOC XML]
- **Số lượng mẫu**:
  - Tổng số ảnh: ~10,000 ảnh
  - Phân bổ: 70% Train (~7,000) | 15% Validation (~1,500) | 15% Test (~1,500)

## 2. Danh Sách Lớp Đối Tượng (Class Taxonomy)
| ID | Tên Lớp (Class Name) | Mô Tả | Số Lượng Bounding Boxes |
| :- | :--- | :--- | :--- |
| 0 | `person` | Người đi bộ, công nhân | ~12,000 |
| 1 | `vehicle` | Xe hơi, xe tải | ~8,500 |
| 2 | `helmet` | Mũ bảo hộ lao động | ~6,000 |

## 3. Chiến Lược Tiền Xử Lý & Tăng Cường (Preprocessing & Augmentations)
- **Kích thước đầu vào chuẩn**: `640 x 640` pixels (giữ nguyên tỷ lệ có padding).
- **Chuẩn hóa**: Mean và Std theo chuẩn ImageNet (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`).
- **Augmentations khi huấn luyện**:
  - Random Horizontal Flip (p = 0.5)
  - ColorJitter (Brightness = 0.2, Contrast = 0.2)
  - Mosaic / MixUp (tắt ở 10 epochs cuối để ổn định hội tụ)
