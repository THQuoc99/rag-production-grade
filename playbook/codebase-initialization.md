# Từ SPEC đến codebase chạy được

**Bắt đầu bằng Prompt 01** trong [bộ prompt](prompts.md). Nếu cần tiếp tục từ SPEC đã chốt, dùng Prompt 14. Đây là phần mở rộng GĐ 0–4 của bộ khung v1.6. Lệnh `init` chỉ cài bộ tài liệu và công cụ. Coding agent thực hiện quy trình dưới đây trên repo đã được giao.

## 1. Đọc và kiểm tra đầu vào

Đọc [AGENTS](../AGENTS.md), [trạng thái](../docs/status.md), [câu hỏi](../docs/questions.md), [SPEC](../docs/spec.md), [hồ sơ](../docs/project.md), các quyết định và cấu trúc hiện có. Nếu chưa biết dự án có SPEC chưa hoặc còn khuyết quyết định nền, theo [hai hướng làm rõ](project-discovery.md). Khi người dùng đã đưa đủ thông tin, dùng luôn thông tin đó.

Tóm tắt một luồng dưới dạng **người dùng → đầu vào → xử lý → kết quả quan sát được → lỗi cần thấy**. Chốt tiêu chí đúng, biên và lỗi. Chỉ triển khai phần đã được xác nhận. Nếu còn điểm chặn, có thể kiểm kê repo và soạn kế hoạch phần độc lập.

## 2. Lập bản đồ trước khi tạo file

| Thứ tự | Việc AI thực hiện | Nơi ghi và điều kiện kiểm tra |
|---|---|---|
| 1 | Đọc cây thư mục, trạng thái Git, quy ước, manifest, lockfile, CI và lệnh chuẩn. | [Kiến trúc](../docs/architecture.md) ghi hiện trạng, vùng được sửa và vùng giữ nguyên. |
| 2 | [Chọn công nghệ](tech-stack-selection.md), khảo sát giải pháp có sẵn. | Sổ quyết định ghi phương án, lý do, rủi ro, chi phí và điều kiện thay. |
| 2a | Dùng Prompt 15 để [đề xuất skill](skill-installation.md) theo stack vừa chọn. | Ghi quyết định thật và kết quả vào [nhật ký](../docs/skill-audit.md). Mặc định giữ bộ lõi nếu chưa duyệt. |
| 3 | [Chọn kiến trúc](architecture-selection.md) theo luồng và ràng buộc. | Gắn REQ/AC với module, chiều phụ thuộc, hợp đồng, cách test. |
| 4 | [Lập kế hoạch tạo file](project-scaffolding.md). | Phân biệt tạo mới, sửa, giữ và hoãn. Mỗi module có lý do và test. |
| 5 | [Dựng môi trường](environment-setup.md) và áp dụng [chuẩn kỹ thuật](engineering-standards.md). | Cài tái lập, cấu hình mẫu không chứa bí mật, entry point, test khung, kiểm tĩnh và CI. |
| 5a | Chạy thử khung và kiểm tra. Gọi [P22](planning.md) trước phần nghiệp vụ, đối chiếu kế hoạch cũ nếu có. | Nếu chỉ được giao dựng khung, đề xuất một task nháp rồi bàn giao. |
| 6 | Nếu được giao, P23 chọn việc đủ điều kiện. Làm luồng đầu tiên trong phạm vi, thêm map, test và driver. | Phân biệt kiểm tra app khởi động với nghiệm thu nghiệp vụ. Có kết quả thật cho từng AC. |
| 7 | [Kiểm chứng codebase](codebase-validation.md), cập nhật hướng dẫn và bàn giao. | Lệnh đã chạy, bằng chứng, lỗi, việc còn thiếu, task tiếp theo và trạng thái từng GĐ. |

## 3. Thực hiện trong repo

- **Dự án mới** — Tạo file thật, cài từ phiên bản đã kiểm, viết cấu hình và một phép thử khởi động. Nếu được giao triển khai nghiệp vụ, hoàn thành một lát cắt dọc nhỏ có test. Nếu yêu cầu chỉ dựng khung, dừng ở khung chạy được và soạn task tiếp theo, ghi rõ GĐ 3 chưa đủ hành trình.
- **Repo có sẵn** — Đo tình trạng trước khi sửa. Dùng cách tổ chức hiện có, thay đổi nhỏ và giữ file người dùng. Không chạy trình tạo dự án ghi đè vào repo đang dùng. Khi có trùng tên, so diff và hợp nhất phần cần thiết.
- **Chỉ có giao diện chat** — Trả bản đồ file, nội dung từng file cần tạo và lệnh kiểm tra. Không báo đã tác động repo hoặc đã chạy CI.
- **Mức cao** — Ghi kế hoạch, bất biến, điều kiện dừng, cách hoàn tác và căn cứ duyệt trước khi sửa. Quyết định dùng công nghệ không tự cấp quyền cho các hành động bên ngoài.

## 4. Hợp đồng bàn giao

| Nội dung | Ví dụ cách ghi |
|---|---|
| Đầu vào | SPEC v0.2, REQ-001, AC-001, Q-003 đã chốt. |
| Kết quả | File đã tạo hoặc thay đổi, lý do và cách chạy từ thư mục gốc. |
| Kiểm tra | Từng lệnh, mã thoát, quan sát, vị trí bằng chứng đã che dữ liệu. |
| Còn thiếu | Ví dụ chưa có môi trường CI nên chưa xác nhận kiểm tra từ xa. |
| Bước tiếp | Một task có ranh giới sửa, tiêu chí nghiệm thu, mức rủi ro và người duyệt. |

Xem [lộ trình và tiêu chí chuyển giai đoạn](setup.md). Không đánh dấu hoàn tất toàn bộ vì đã sinh đủ thư mục.
