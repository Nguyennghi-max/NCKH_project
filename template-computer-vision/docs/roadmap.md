# Lộ Trình Phát Triển Dự Án (Project Roadmap)

```mermaid
gantt
    title Kế Hoạch Dự Án Computer Vision
    dateFormat  YYYY-MM-DD
    section Giai Đoạn 1: Chuẩn Bị
    Đặc tả bài toán & thu thập dữ liệu   :done, 2026-09-01, 7d
    Audit dữ liệu & xây dựng pipeline baseline :active, 2026-09-08, 7d
    section Giai Đoạn 2: Thực Nghiệm
    Huấn luyện Baseline (EXP001)         :2026-09-15, 5d
    Thực nghiệm Augmentations & Loss (EXP002): 2026-09-20, 7d
    Ablation Studies & Tinh Chỉnh        :2026-09-27, 7d
    section Giai Đoạn 3: Tối Ưu & Triển Khai
    Lượng tử hóa FP16 / TensorRT         :2026-10-04, 5d
    Kiểm thử tải & Tích hợp API          :2026-10-09, 5d
    Đóng gói Release v1.0                :2026-10-14, 3d
```

## Các Mốc Chính (Milestones)
- **Milestone 1**: Hoàn thành Baseline đạt mAP@50 >= 0.75.
- **Milestone 2**: Tối ưu mô hình đạt mAP@50 >= 0.85, mAP@50:95 >= 0.60.
- **Milestone 3**: Đóng gói TensorRT đạt <= 30ms latency trên server mục tiêu.
