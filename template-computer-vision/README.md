# Computer Vision Project Template

Template tiêu chuẩn cho các dự án Computer Vision (CV) từ giai đoạn nghiên cứu, thực nghiệm (experimentation) đến tối ưu hóa và triển khai sản phẩm (production deployment).

---

## 1. Mối Quan Hệ Với AI_core (Architecture Hierarchy)

Dự án này sử dụng mô hình kế thừa 2 tầng:

```mermaid
graph TD
    subgraph Global_AI_Core ["../AI_core (Global Foundation)"]
        A[Core Agents: Architect, Researcher, Developer, Reviewer, Tester, Security]
        B[Core Skills: TDD, Debug, Refactor, Deep Research, RCA]
        C[Core Workflows: New Feature, Bug Fix, Code Review, Release]
    end

    subgraph Project_CV ["template-computer-vision (Project Level)"]
        D[ai/: CV Specialized Agents & Skills]
        E[docs/: Problem Specs, Datasets, Metrics, Deployment]
        F[experiments/: Versioned Runs EXP001, EXP002...]
        G[memory/: Lessons, Failed Experiments, Winning Patterns]
        H[reviews/: Paper Reviews, Experiment Reviews, Benchmark Reviews]
        I[src/: Modular CV Source Code]
        J[tests/: Data, Model, Metric & Export Tests]
    end

    Global_AI_Core -->|Kế thừa & Chuyên biệt hóa| Project_CV
```

### Nguyên tắc phân chia:
- **`AI_core/`**: Chứa tri thức chung về kỹ nghệ phần mềm và quy chuẩn agent (không chứa mã nguồn hay config cụ thể của bài toán CV).
- **`template-computer-vision/`**:
  - `ai/`: Chuyên biệt hóa các agent của AI Core vào miền thị giác máy tính (CV Architect, Data Specialist, Model Engineer,...).
  - `docs/`: Hồ sơ kỹ thuật của bài toán thị giác máy tính cụ thể.
  - `experiments/`: Nơi lưu vết từng lần huấn luyện/thử nghiệm (tái lập 100%).
  - `memory/`: Bộ nhớ dài hạn giúp AI Agent học từ quá khứ (không lặp lại thí nghiệm hỏng, áp dụng công thức thành công).
  - `reviews/`: Bộ lọc chất lượng cho papers, kết quả thực nghiệm và benchmark phần cứng.
  - `src/` & `tests/`: Mã nguồn triển khai và kiểm thử tự động.

---

## 2. Cấu Trúc Thư Mục Tổng Thể

```text
template-computer-vision/
├── ai/                      # Domain AI specialization & integration with AI_core
│   ├── AGENTS.md            # Mapping AI_core agents sang vai trò Computer Vision
│   ├── skills/              # Kỹ năng đặc thù CV (paper-to-code, dataset-audit,...)
│   └── workflows/           # Quy trình thực nghiệm & đóng gói mô hình CV
│
├── docs/                    # Đặc tả bài toán & kỹ thuật
│   ├── objectives.md        # Mục tiêu, bài toán, phạm vi, SLA
│   ├── datasets.md          # Nguồn dữ liệu, cấu trúc thư mục, annotation format
│   ├── metrics.md           # Chỉ số đánh giá định lượng (mAP, IoU, FPS, Latency)
│   ├── deployment.md        # Mục tiêu phần cứng, runtime, quantization, API
│   └── roadmap.md           # Lộ trình từ Baseline tới Production
│
├── experiments/             # Quản lý thực nghiệm có phiên bản
│   ├── experiment-log.md    # Bảng tổng kết so sánh các đợt chạy
│   ├── EXP001/              # Thí nghiệm Baseline (config, logs, metrics)
│   └── EXP002/              # Thí nghiệm cải tiến (Ablation / New augmentations)
│
├── memory/                  # Bộ nhớ dài hạn cho AI & Kỹ sư
│   ├── lessons.md           # Bài học kinh nghiệm thực chiến
│   ├── failed-experiments.md # Thí nghiệm thất bại & phân tích nguyên nhân
│   └── successful-patterns.md# Các công thức/kỹ thuật đã chứng minh hiệu quả
│
├── reviews/                 # Đánh giá có cấu trúc
│   ├── paper-review.md      # Khảo cứu bài báo SOTA từ ArXiv/CVPR
│   ├── experiment-review.md # Đánh giá kết quả đợt chạy trước khi promote
│   └── benchmark-review.md  # Đánh giá đo lường FPS, Latency trên phần cứng
│
├── src/                     # Mã nguồn chính
│   ├── data/                # Dataset loaders, transforms, augmentations
│   ├── models/              # Kiến trúc mô hình, backbones, heads, losses
│   ├── pipelines/           # Scripts: train, evaluate, export, infer
│   └── utils/               # Metrics calculation, visualization, logging
│
└── tests/                   # Kiểm thử tự động
    ├── test_data.py         # Kiểm tra tính toàn vẹn của data & transforms
    ├── test_models.py       # Kiểm tra forward pass & loss computation
    ├── test_metrics.py      # Kiểm tra độ chính xác của hàm tính mAP/IoU
    └── test_export.py       # Kiểm tra sai số PyTorch vs ONNX/TensorRT
```
