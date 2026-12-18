# Workflow: Đóng Gói & Phát Hành Sản Phẩm (Release)

Quy trình đưa phiên bản mới của phần mềm ra môi trường vận hành một cách an toàn và có kiểm soát.

## 1. Giai Đoạn Đóng Băng Tính Năng (Feature Freeze)
- Ngừng tiếp nhận mã nguồn tính năng mới vào nhánh release.
- Tester chạy toàn bộ kiểm thử hồi quy (Full Regression Suite) và kiểm tra hiệu năng (`skills/benchmark.md`).

## 2. Chuẩn Bị Bản Phát Hành (Release Preparation)
- **Tăng số phiên bản**: Tuân thủ Semantic Versioning (`MAJOR.MINOR.PATCH`).
- **Soạn Release Notes**: Documenter thu thập các thay đổi từ commit history và tạo bản ghi thay đổi hoàn chỉnh.
- **Kiểm tra an ninh**: Security Agent thực hiện quét lần cuối đối với các dependencies đóng gói.

## 3. Triển Khai & Giám Sát (Rollout & Monitoring)
- Triển khai lên môi trường Staging/UAT để nghiệm thu lần cuối.
- Triển khai dần (Canary / Blue-Green Deployment) trên môi trường Production.
- Giám sát logs, error rates và tài nguyên hệ thống trong 24 giờ đầu tiên sau phát hành.
