# Chỉ mục nguồn và phạm vi áp dụng

**Nguồn chính** · Vibecoding Playbook v1.2, 17/12/2026, 34 trang. Mã SHA-256 của PDF đã dùng là `b4225e3af39a861411769f75e428af9c362c46965ddbf1debf2f580f39864b84`. PDF gốc được lưu riêng để đối chiếu. Trang 1–3 là bìa, mục lục. Trang 22 chỉ có chân trang.

## Tra từ Playbook đến file làm việc

| Mục | Trang | Nội dung | File áp dụng |
|---|---|---|---|
| 1 | 4 | Phạm vi, cấp độ bắt buộc, ngưỡng | [Chất lượng](quality.md), [setup](setup.md) |
| 2 | 5 | P1–P9 | [Bảng hành động](quality.md) |
| 3 | 6 | Năm tầng và cách chọn tầng | [Chọn tầng](quality.md), [xử lý lỗi](recurrence.md) |
| 4 | 7–9 | Bảy lớp kỹ thuật và tiêu chí đạt | [Bảy lớp](quality.md), [kiến trúc](../docs/architecture.md), [verify](verify.md) |
| 5 | 10 | GĐ 0–8, dự án mới và repo cũ | [Setup](setup.md), [trạng thái](../docs/status.md) |
| 6 | 11–13 | Vòng trong, rủi ro, khảo sát | [Task](task.md), [reuse-first](reuse-first.md), [quyết định](../templates/decision.md) |
| 7 | 14 | Lỗi lặp, comment | [Chẩn đoán](recurrence.md), [sổ luật](../docs/rules/README.md), [add-lint-rule](../.agents/skills/add-lint-rule/SKILL.md) |
| 8 | 15 | AGENTS, prompt, audit và eval | [Chỉ dẫn](../AGENTS.md), [prompt](prompts.md), [eval](../evals/README.md) |
| 9 | 15 | Bằng chứng và review | [Verify](verify.md), [PR](../.github/pull_request_template.md), [statechart](../templates/statechart.md) |
| 10 | 16 | 12 chỉ số | [Cách tính](metrics.md), [bảng tuần](../evals/weekly.csv) |
| 11 | 16–17 | Mười lỗi thường gặp | [Dấu hiệu và xử lý](recurrence.md) |
| 12 | 18–20 | AGENTS, type, lint, CI, feature map, prompt, PR, công cụ | [Lệnh và ví dụ TS](verify.md), [CI mẫu](../templates/ci.yml.example), [map mẫu](../templates/feature-map.yaml), [prompt](prompts.md), [PR](../.github/pull_request_template.md) |
| 13 | 21 | Khởi tạo, merge, release, mở rộng, 30–60–90 | [Setup](setup.md), [PR](../.github/pull_request_template.md), [release](release.md) |
| 14 | 23–32 | Độ tin cậy, thư viện, nền tảng, lựa chọn, mẫu skill, A/B | [Skill](skills.md), [eval](../evals/README.md), [sổ skill](../evals/skills.csv) |
| A | 33 | Thuật ngữ | [Tra cứu](glossary.md) |
| B | 33–34 | Nguồn tri thức và giới hạn | [Ghi chú nguồn](sources.md), [đối chiếu đường dẫn](skills.md) |

## Cách đánh giá nguồn

- **Quy tắc của Playbook** gồm cấp độ bắt buộc, P1–P9, 5 tầng, 7 lớp, GĐ 0–8, rủi ro, giới hạn khảo sát, checklist và eval. Tra trang ở bảng khi cần nguyên văn.
- **Gợi ý của Playbook** gồm ngưỡng, công cụ, thư viện, số liệu dẫn lại và lựa chọn theo nền tảng. Các báo cáo trải nghiệm, điểm chủ quan hay lượt cài không thay cho kết quả của dự án.
- **Phần được bổ sung để dùng ngay** gồm vai trò, biểu mẫu trạng thái, CLI Python, cú pháp JSON tương thích YAML, bảng phiên bản, 10 đề A/B cụ thể và ví dụ StudyPlan. Mẫu chưa điền không phải quyết định đã duyệt.
- **Điểm đã chuẩn hóa** gồm sửa dấu tiếng Việt bị lỗi trong khối mã, chuyển ví dụ desktop thành lựa chọn, đưa đủ format, E2E và kiểm giấy phép vào quy trình kiểm, điều chỉnh đường dẫn skill theo tài liệu được liên kết. Không tự cài công cụ hoặc kế thừa hook từ thư viện.

## Nguồn gốc do PDF liệt kê

Lauren Tan (poteto), bài nói “All Code Is Slop (Except Mine)” và các bài về bảy lớp. Bài “7 lớp kỹ thuật giúp AI Agent code đáng tin cậy hơn” của Hỏi Dân IT và các bài tóm tắt là nguồn diễn giải. Mẹo reuse-first được dẫn lại từ @jedeeai. Các ngưỡng và các mẫu triển khai là phần chuẩn hóa của Playbook.

Về skill, PDF tham khảo Dbggr, Pulumi, Stephan Miller, DEV Community, Etienne Segal, kho plugin Cursor, Flavio Copes, ohbarye, skills.sh, các bảng xếp hạng liên quan, tài liệu Antigravity, CLI skills của Vercel và đặc tả Agent Skills. Nhiều con số trong đó qua nguồn thứ cấp. Chưa tái lập các nghiên cứu hay đánh giá độc lập từng thư viện. Xem trang 23–28 và 33–34 để tra số liệu và bối cảnh gốc.

## Phần mở rộng 1.3 do người dùng yêu cầu

- [Hai hướng tiếp nhận](project-discovery.md), [hội thoại mẫu](discovery-examples.md), [sổ câu hỏi](../docs/questions.md) và [SPEC làm việc](../docs/spec.md) cụ thể hóa GĐ 0.
- [Khởi tạo codebase](codebase-initialization.md) nối GĐ 0–4 với chọn công nghệ, kiến trúc, tạo file, môi trường, chuẩn kỹ thuật và kiểm chứng.
- [Prompt 01, 02, 12 và 14](prompts.md) dùng chung quy trình. Các lệnh `intake`, `scaffold` và profile FastAPI là tiện ích của bộ khung 1.3. PDF nguồn vẫn là 1.2.

## Phần mở rộng 1.4 · 18/12/2026

[P9](reuse-first.md) có trong PDF 1.2 và các bản trước. Phần mới đưa điều kiện kiểm tra, chứng cứ GitHub và lý do miễn vào quy trình. [Luồng cài](skill-installation.md), [bảng chọn](skill-routing.md), [nhật ký](../docs/skill-audit.md), Prompt 15–17, công cụ, 7 skill lõi bổ sung và 6 gói theo stack thuộc bản 1.4.

| Nguồn cố định của skill tùy chọn | Tên trong danh mục |
|---|---|
| [mattpocock/skills](https://github.com/mattpocock/skills/tree/61703f8f71d668e40369940cc95e0d758d02e67b) | tdd |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488) | api-and-interface-design, code-simplification, accessibility-engineering, documentation-and-adrs, performance-optimization, frontend-ui-engineering |
| [obra/superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195) | receiving-code-review |

Đối chiếu commit, danh sách file và SHA-256 trong [registry](../skill-registry.yaml). ZIP chỉ lưu thông tin nguồn cho 8 lựa chọn bên ngoài. Khi được duyệt, trình cài lấy bản tài liệu có kèm giấy phép, không bao gồm toàn bộ cấu hình hoặc tích hợp của kho gốc. Trước khi dùng vẫn cần đọc nội dung, rà xung đột và đo trên dự án.

## Phần mở rộng 1.5 · 21/12/2026

[Bảng kiểm chứng pstack v0.15.51](pstack-review.md) có commit, liên kết cố định, nguồn của các số liệu, phần chưa xác minh và quyết định áp dụng. [Quy trình](agent-workflow.md), Prompt 18–21, 3 skill cục bộ, 3 phiếu và CLI `proof` do Vibecoding triển khai. Không cài plugin gốc hay thêm kết nối ngoài.

## Phần mở rộng 1.6 · 24/12/2026

Bổ sung theo nhu cầu của người dùng về lập kế hoạch và tách việc có điều kiện. [P22–P25](planning.md), mẫu lộ trình, backlog, lệnh kiểm tra và ví dụ PDF là phần thiết kế cho Vibecoding. Các số prompt là quy ước nội bộ.
