# Các Công Thức Thành Công (Proven Successful Patterns)

Những cấu hình, kỹ thuật và siêu tham số đã được chứng minh mang lại hiệu quả vượt trội trong dự án này.

---

### 1. Quy Trình Warmup & Cosine Annealing Learning Rate
- **Công thức**: 5 epochs đầu chạy Linear Warmup từ `lr = 1e-6` lên `lr = 1e-3`, sau đó giảm dần theo đồ thị Cosine Annealing về `1e-6`.
- **Hiệu quả**: Giúp weights của backbone tiền huấn luyện không bị phá hủy ở những bước cập nhật đầu tiên, độ hội tụ mượt mà và ổn định hơn hẳn StepLR.

### 2. Kết Hợp ConvNeXt + FPN Cho Feature Extraction
- **Công thức**: Sử dụng ConvNeXt-Tiny làm backbone kết hợp với Feature Pyramid Network (FPN) chuẩn.
- **Hiệu quả**: Đạt tỷ lệ mAP/Latency tối ưu hơn 25% so với ResNet50 cổ điển trên cùng một tập dữ liệu thử nghiệm.

### 3. Lượng Tử Hóa FP16 Với TensorRT Engine
- **Công thức**: Sử dụng cờ `--half` khi xuất ONNX và `trtexec --fp16` khi build TensorRT.
- **Hiệu quả**: Giảm 50% dung lượng VRAM (từ 2.4GB xuống 1.2GB) và tăng gấp 2.1 lần FPS trong khi độ suy giảm mAP < 0.3%.
