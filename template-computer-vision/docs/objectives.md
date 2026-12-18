# Đặc Tả Mục Tiêu Dự Án (Project Objectives)

## 1. Bài Toán Cốt Lõi (Problem Statement)
- **Loại bài toán**: [Object Detection | Semantic Segmentation | Instance Segmentation | Image Classification | Pose Estimation]
- **Mô tả ngắn gọn**: Xây dựng hệ thống thị giác máy tính nhận diện và định vị các đối tượng mục tiêu trong điều kiện thực tế.

## 2. Mục Tiêu Định Lượng (Quantitative Targets)
- **Độ chính xác tối thiểu**:
  - `mAP@50` >= 0.85
  - `mAP@50:95` >= 0.60
- **Hiệu năng thực thi (SLA)**:
  - Độ trễ xử lý (Latency): <= 30ms mỗi khung hình (trên NVIDIA RTX 4090 / T4)
  - Thông lượng (Throughput): >= 30 FPS
  - Bộ nhớ GPU tối đa (VRAM Footprint): <= 4GB

## 3. Phạm Vi Áp Dụng (Scope)
- **Môi trường hoạt động**: [Camera tĩnh góc rộng | Camera di động robot | Môi trường trong nhà / ngoài trời]
- **Điều kiện ánh sáng**: [Ban ngày | Ánh sáng nhân tạo | Ban đêm thiếu sáng]
- **Các trường hợp ngoài phạm vi (Out of Scope)**: Không áp dụng cho hình ảnh y tế CT/MRI hoặc ảnh vệ tinh viễn thám.
