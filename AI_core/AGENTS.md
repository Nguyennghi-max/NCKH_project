# AI Core - Multi-Agent Architecture & Orchestration Framework

Chào mừng đến với hệ thống **AI Core**. Đây là trung tâm điều phối và quản lý toàn bộ các AI Agents, kỹ năng (Skills), quy trình làm việc (Workflows) và biểu mẫu chuẩn (Templates) phục vụ quá trình nghiên cứu, thiết kế, phát triển và vận hành hệ thống phần mềm.

---

## 1. Cấu Trúc Thư Mục (Directory Layout)

```text
AI_core/
├── agents/            # Định nghĩa các Persona / Agent chuyên trách
│   ├── architect.md       # Kiến trúc sư hệ thống (System Architecture, ADRs)
│   ├── researcher.md      # Nghiên cứu giải pháp, công nghệ, thư viện
│   ├── developer.md       # Kỹ sư phát triển phần mềm (Implementation)
│   ├── reviewer.md        # Đánh giá mã nguồn, chất lượng, tiêu chuẩn
│   ├── tester.md          # Kiểm thử, viết test suite, đảm bảo chất lượng
│   ├── security.md        # Bảo mật, rà soát lỗ hổng, tuân thủ an toàn
│   └── documenter.md      # Tài liệu hóa kỹ thuật, API docs, changelog
│
├── skills/            # Hướng dẫn quy chuẩn kỹ năng và phương pháp luận
│   ├── deep-research.md   # Phương pháp nghiên cứu chuyên sâu
│   ├── tdd.md             # Test-Driven Development (Red-Green-Refactor)
│   ├── debug.md           # Kỹ thuật khoanh vùng và xử lý lỗi hệ thống
│   ├── refactor.md        # Nguyên lý tái cấu trúc mã nguồn an toàn
│   ├── root-cause-analysis.md # Phân tích nguyên nhân gốc rễ (RCA, 5 Whys)
│   ├── benchmark.md       # Đo lường hiệu năng và profiling
│   └── code-review.md     # Checklist và tiêu chí đánh giá mã nguồn
│
├── workflows/         # Quy trình phối hợp đa tác nhân (Multi-Agent Workflows)
│   ├── new-feature.md     # Quy trình phát triển tính năng mới
│   ├── bug-fix.md         # Quy trình chẩn đoán và khắc phục lỗi
│   ├── review.md          # Quy trình rà soát và kiểm duyệt mã nguồn
│   └── release.md         # Quy trình đóng gói và phát hành sản phẩm
│
├── templates/         # Biểu mẫu tài liệu chuẩn hóa
│   ├── adr-template.md        # Mẫu ghi nhận quyết định kiến trúc (ADR)
│   ├── experiment-template.md # Mẫu ghi nhận thử nghiệm công nghệ
│   └── review-template.md     # Mẫu biên bản review mã nguồn
│
└── AGENTS.md          # Tài liệu tổng quan (File này)
```

---

## 2. Danh Mục Agents & Trách Nhiệm

| Agent | Vai Trò Chính | Đầu Vào (Inputs) | Sản Phẩm Đầu Ra (Outputs) |
| :--- | :--- | :--- | :--- |
| **Architect** | Thiết kế hệ thống, phân rã module, quyết định kiến trúc | Yêu cầu nghiệp vụ, giới hạn hệ thống | Bản vẽ kiến trúc, ADR, Interface specs |
| **Researcher** | Khảo sát công nghệ, giải thuật, thư viện tối ưu | Bài toán cần giải quyết, tiêu chí đánh giá | Báo cáo so sánh, đề xuất giải pháp khả thi |
| **Developer** | Hiện thực hóa mã nguồn chất lượng cao | Spec kiến trúc, API design, Task breakdown | Source code, unit test cơ bản, tài liệu nội bộ |
| **Reviewer** | Đánh giá chất lượng mã nguồn, phát hiện lỗi thiết kế | Pull Request, Diff, Tiêu chuẩn dự án | Feedback review, đề xuất cải tiến, phê duyệt |
| **Tester** | Thiết kế kịch bản kiểm thử, kiểm định chất lượng | Codebase, specs, user stories | Test cases, Integration tests, Test report |
| **Security** | Rà soát an toàn thông tin, bảo mật mã nguồn | Source code, cấu hình, dependencies | Báo cáo lỗ hổng, checklist khắc phục bảo mật |
| **Documenter** | Quản lý tri thức, tài liệu hóa toàn diện | Mã nguồn, tính năng mới, release notes | API Docs, README, Changelog, Guide |

---

## 3. Quy Trình Phối Hợp Giữa Các Agent (Collaboration Model)

```mermaid
graph TD
    User([Người dùng / Product Owner]) --> Architect[Architect Agent]
    Architect --> Researcher[Researcher Agent]
    Researcher --> Architect
    Architect --> Developer[Developer Agent]
    Developer --> Tester[Tester Agent]
    Developer --> Reviewer[Reviewer Agent]
    Reviewer --> Security[Security Agent]
    Tester --> Developer
    Security --> Developer
    Reviewer --> Documenter[Documenter Agent]
    Documenter --> Release([Hoàn thành / Release])
```

---

## 4. Nguyên Tắc Hoạt Động Cốt Lõi
1. **Chuyên môn hóa (Separation of Concerns)**: Mỗi agent tập trung vào vai trò chuyên biệt và giao tiếp qua các artifact chuẩn hóa.
2. **Kiểm chứng độc lập (Independent Verification)**: Code do Developer viết phải được Tester và Reviewer kiểm định độc lập trước khi tích hợp.
3. **Tài liệu song hành (Living Documentation)**: Mọi thay đổi kiến trúc hoặc tính năng đều cập nhật tài liệu tương ứng thông qua Documenter.
