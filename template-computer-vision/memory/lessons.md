# Bài Học Kinh Nghiệm (Project Lessons Learned)

Tập hợp các bài học kỹ thuật thực tế tích lũy trong quá trình phát triển dự án này nhằm giúp các AI Agents và kỹ sư không lặp lại sai lầm.

---

### 1. Sự Khác Biệt Không Gian Màu (BGR vs RGB)
- **Vấn đề**: OpenCV đọc ảnh mặc định ở không gian màu BGR (`cv2.imread`), trong khi PyTorch torchvision và PIL mặc định dùng RGB.
- **Hậu quả**: Nạp nhầm BGR vào mô hình tiền huấn luyện trên RGB khiến mAP giảm hơn 30% mà không xuất hiện bất kỳ lỗi code nào.
- **Quy tắc**: Luôn chuẩn hóa bằng `cv2.cvtColor(img, cv2.COLOR_BGR2RGB)` ngay tại lớp DataLoader.

### 2. Rò Rỉ Dữ Liệu Video (Video Frame Leakage)
- **Vấn đề**: Chia ngẫu nhiên các khung hình (random train_test_split) từ cùng 1 đoạn video vào cả tập Train và Val.
- **Hậu quả**: Điểm số validation cao giả tạo (Overfitting cực nặng) vì 2 frame cách nhau 0.1 giây gần như giống hệt nhau.
- **Quy tắc**: Bắt buộc nhóm dữ liệu theo từng video clip / buổi quay (GroupKFold theo Clip ID).

### 3. Tắt Mosaic Augmentation ở Cuối Chu Kỳ Train
- **Vấn đề**: Bật Mosaic augmentation xuyên suốt 100% epochs làm mô hình liên tục nhận ảnh ghép dị thường ở giai đoạn hội tụ cuối.
- **Quy tắc**: Luôn tắt Mosaic trong 10-15 epochs cuối để mô hình ổn định weights trên các phân bổ ảnh tự nhiên.
