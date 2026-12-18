# Biên Bản Đánh Giá Thực Nghiệm (Experiment Review)

- **Mã Thí Nghiệm Đánh Giá**: [vd: EXP002]
- **Người đánh giá**: Reviewer Agent / Lead Engineer
- **Ngày đánh giá**: [YYYY-MM-DD]
- **Trạng thái phê duyệt**: [APPROVED (Promote to Champion) | REVISE | REJECTED]

---

## 1. Tóm Tắt Kết Quả (Results Summary)
- So sánh trực tiếp với Baseline/Champion hiện tại:
  - `Δ mAP@50`: [+X.X%]
  - `Δ Latency`: [-X.X ms]
  - `VRAM change`: [±X MB]

## 2. Kiểm Tra Tính Hợp Lệ (Sanity & Integrity Checks)
- [ ] Không có hiện tượng rò rỉ dữ liệu (Data leakage) giữa Train và Val.
- [ ] Không có hiện tượng overfitting cực đoan (Train loss tiếp tục giảm mạnh trong khi Val loss tăng vọt).
- [ ] Các metrics được đo trên cùng một tập test cố định và cùng một cấu hình phần cứng.

## 3. Quyết Định & Hành Động Kế Tiếp (Action Plan)
- Nếu APPROVED: Đóng gói checkpoint, cập nhật `experiments/experiment-log.md` và đưa vào nhánh release.
