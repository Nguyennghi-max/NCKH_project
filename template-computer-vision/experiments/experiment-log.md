# Bảng Theo Dõi Thực Nghiệm (Experiment Master Log)

Tất cả các lần chạy thử nghiệm đều phải được lưu trữ với một mã định danh duy nhất (`EXPxxx`) và cập nhật tại bảng này.

| Mã EXP | Ngày | Kiến Trúc (Backbone/Model) | Chiến Lược / Thay Đổi Chính | mAP@50 | mAP@50:95 | Latency (ms) | Đánh Giá (Verdict) | Thư Mục Chi Tiết |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EXP001** | 2026-09-14 | ResNet50-FPN Detector | Baseline model, standard SGD, no advanced augs | 0.742 | 0.510 | 28.5 | Baseline ban đầu | [EXP001/](file:///c:/Users/Nguyen%20Nghi/Documents/agen/template-computer-vision/experiments/EXP001/README.md) |
| **EXP002** | 2026-09-15 | ConvNeXt-Tiny-FPN | Chuyển đổi backbone sang ConvNeXt + Mosaic augmentation | 0.815 | 0.584 | 22.1 | Cải thiện vượt bậc (+7.3% mAP) | [EXP002/](file:///c:/Users/Nguyen%20Nghi/Documents/agen/template-computer-vision/experiments/EXP002/README.md) |
