# Biên Bản Đánh Giá Hiệu Năng Phần Cứng (Benchmark Review)

- **Mô hình**: [Tên model / EXP ID]
- **Thiết bị đo**: [NVIDIA RTX 4090 / NVIDIA Jetson Orin Nano / Intel Xeon CPU]
- **Runtime**: [PyTorch Eager | ONNX Runtime GPU | TensorRT FP16 | TensorRT INT8]

---

## 1. Bảng Đo Lường Hiệu Năng Chi Tiết
| Batch Size | Precision | Latency p50 (ms) | Latency p95 (ms) | FPS | GPU Mem (MB) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | FP32 (PyTorch) | 22.1 | 24.5 | 45.2 | 2,450 |
| 1 | FP16 (TensorRT) | 9.8 | 10.5 | 102.0 | 1,180 |
| 8 | FP16 (TensorRT) | 38.2 | 41.0 | 209.4 | 1,850 |

## 2. So Sánh Với SLA Mục Tiêu
- Mục tiêu: Latency <= 30ms, FPS >= 30.
- Kết quả: **ĐẠT** vượt trội ở cấu hình TensorRT FP16 (9.8ms, 102 FPS).

## 3. Khuyến Nghị Vận Hành
- Triển khai mô hình bằng TensorRT FP16 engine với dynamic batch size (tối ưu nhất từ 1 đến 4).
