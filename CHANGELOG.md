# Lịch sử bộ khung

## 1.6.0 · 24/12/2026

- Thêm [P26](playbook/prompts.md) với bản gọi nhanh và bản đầy đủ cho repo có sẵn. Chỉ cần đường dẫn đến repo và thư mục Starter đã giải nén. P26 tự chuyển sang P02 rồi P22, dừng ở kế hoạch nháp.
- Thêm [bốn prompt](playbook/prompts.md) để lập kế hoạch theo phạm vi, chọn việc, đồng bộ kết quả và điều chỉnh khi thay đổi.
- Nối P22 vào P01, P14 và bước 8 của P02. Tách một việc nhỏ khỏi kế hoạch nhiều mốc. Bổ sung [hướng dẫn và ví dụ](playbook/planning.md), [lộ trình](docs/roadmap.md), [backlog](docs/backlog.md) và trường liên kết phiếu.
- Thêm công cụ chỉ đọc để kiểm bảng task và gợi ý việc. Không cài agent chạy nền hoặc tự động phê duyệt.
- Giữ số P01–P21 và 15 skill lõi. Xem [cách nâng cấp](VERSIONS.md).

## 1.5.0 · 21/12/2026

- Đối chiếu pstack 0.15.51 do Lauren Tan phát triển. Thêm luồng phân loại phản hồi, xác minh riêng trên cùng bản mã, giới hạn phiên dài và rà nhật ký.
- Bổ sung Prompt 18–21, ba skill cục bộ, ba mẫu, hai tài liệu, lệnh `proof run`, `proof check` và chín ca kiểm thử.
- Duy trì cách sử dụng Prompt 01–17. Chấp nhận ca đánh giá UI, API và CLI ở dự án không có giao diện đồ họa.
- Không cài plugin hoặc dịch vụ ngoài. Không có số đo chứng minh tăng tốc, giảm token hay khả năng tự triển khai an toàn.

## 1.4.0 · 18/12/2026

- Giữ nguyên hai hướng có hoặc chưa có SPEC. Nối khởi tạo với đề xuất skill theo stack, kiểm nguồn, cài trong repo sau khi duyệt và kiểm tra lại.
- Thêm 7 skill lõi, 6 gói ngoại tuyến và danh mục 8 skill GitHub ghim commit. Bản mẫu chỉ kích hoạt sẵn 12 skill lõi trong thư mục dự án.
- Thêm Prompt 15–17, sổ kiểm tra, bảng chọn theo task, registry, lockfile, nhóm lệnh `skills` và kiểm thử.
- Làm rõ P9 sẵn có ở Prompt 04 và 13. Thêm dấu vết khảo sát hoặc lý do miễn vào task, ADR và PR.

## 1.3.0 · 17/12/2026

- Thêm Prompt 01 theo hai hướng có hoặc chưa có SPEC, nối 02 và 12 với thông tin đã chốt, bổ sung Prompt 14 để tạo codebase.
- Thêm sổ câu hỏi, mẫu SPEC, 14 nhóm câu hỏi, hướng dẫn và hai hội thoại minh họa. Mỗi câu có đề xuất, lựa chọn khác và tác động.
- Thêm 7 hướng dẫn từ chọn kiến trúc đến kiểm chứng, cập nhật AGENTS, README, hồ sơ, trạng thái và chỉ mục nguồn.
- Bổ sung `intake`, `scaffold`, mẫu FastAPI tùy chọn Docker và ca kiểm thử quy trình. Lưu riêng phiên bản 1.2.

## 1.2.0 · 17/12/2026

- Chuyển 14 chương và hai phụ lục thành hướng dẫn theo công việc, hồ sơ dự án, quyết định, biểu mẫu PR và chỉ mục truy vết.
- Viết lại tiếng Việt bị khuyết dấu trong các khối mã mẫu. Chọn năm quy trình cục bộ, gồm bốn mẫu ở mục 14.9 và quy trình phát hành ở mục 14.7.
- Bổ sung lệnh tạo bản riêng, mở task, kiểm tài liệu và nối kiểm tra ứng dụng. Mẫu kiểm tra bao gồm định dạng mã, giấy phép, lỗ hổng và E2E.
- Thêm ví dụ FastAPI riêng, bộ 10 tình huống A/B và bản đọc cho AI. Chưa có số đo A/B trên dự án cá nhân.
- Điều chỉnh đường dẫn kỹ năng dùng chung theo [đối chiếu nền tảng](playbook/skills.md). Không cài plugin bên ngoài.
