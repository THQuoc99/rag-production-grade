# P15 · Đánh giá skill cho DI-02 · 25/12/2026

Trạng thái đã đọc nội dung/file tham chiếu trong allow-list, đối chiếu nguồn/commit/license và hash. Chưa cài, chưa chứng minh IDE tự nạp hoặc hiệu quả A/B. [Bản inspect đầy đủ](inspect.txt), [đúng tập đề xuất cài](frontend-proposed.txt).

## Kết quả

| Skill | Nguồn/commit | Đã kiểm | Phù hợp và quyết định đề xuất |
|---|---|---|---|
| frontend-ui-engineering | addyosmani/agent-skills @57d90c8b288b6d87787e6451f24af6e095ef4488, MIT | SKILL.md12573bytes, accessibility-checklist5569bytes, LICENSE1068bytes; ba hash khớp registry, đọc cả ba | Chọn bổ sung để làm UI chọn encoding và trình bày nguồn Markdown, đồng thời lấp khoảng trống P15 của M4 |
| accessibility-engineering | cùng commit Addy Osmani, MIT | Đọc SKILL.md, shared checklist, LICENSE, hash khớp | Chưa chọn. Skill dẫn scripts/audit-a11y.sh và agents/accessibility-auditor.md ngoài gói Markdown/allow-list; còn yêu cầu axe/pa11y/NVDA chưa được kiểm. Không cài toolchain chỉ từ lệnh mẫu |
| tdd | mattpocock/skills @61703f8f71d668e40369940cc95e0d758d02e67b, MIT | Đọc SKILL.md, mocking.md, tests.md, LICENSE, bốn hash khớp | Chưa chọn đợt này. Có quy tắc xác nhận test seams và tham chiếu codebase-design chưa đóng gói, phần lớn trùng write-tests/verify-app hiện có. Giữ kiểm red/green và interface tests theo skill hiện có |
| react-nextjs cục bộ | Starter1.4.0, project license | Nội dung ngắn đã khảo sát trong gói | Không cài đồng thời với frontend-ui-engineering vì trùng phạm vi, ưu tiên gói có hướng dẫn và checklist đầy đủ hơn |

## Phạm vi gói được đề xuất

Chỉ cài frontend-ui-engineering vào .agents/skills, tổng3file Markdown/license đã liệt kê trong registry. Mã inspect đúng tập b84b05a346483f2bac48. Không sửa registry/commit, không tự tải cả repo, script hoặc agent companion, không tạo subagent, hook hay tự thực thi npm/npx từ ví dụ.

Giữ stack/design system/Context/fetch/test runner hiện có. Ví dụ React Query/Tailwind trong skill là tham khảo, không là quyền thêm package hoặc đổi kiến trúc. Bỏ qua nhận định định lượng không có bằng chứng như chi phí retrofit “3x”. Sàng lọc trước cài không phải chứng nhận toàn bộ nội dung đúng.

## Kiểm sau khi được duyệt

Cài đúng tập, audit, route UI/feature và một route backend để kiểm phân công; đọc SKILL ở vị trí cài và references. Áp dụng lên thao tác upload/chọn encoding/preview với ca đúng, lỗi, hủy/đóng, quyền, bàn phím/focus và320/768/1024/1440. Chạy TypeScript/Node tests/build và browser driver đã có, không tải test runner mới chỉ để kiểm. Nếu chưa có screen-reader/axe, ghi chưa kiểm thay vì tuyên bố WCAG đạt.

Không dùng quyền P15 của bốn gói cục bộ Q-004 để cài gói GitHub mới. Đang chờ quyết định Q-021. P17 hiện19/19 khớp; chưa có thay đổi lockfile.

## Cập nhật Q-021

Người dùng ngày25/12/2026 duyệt frontend-ui-engineering. Đã inspect lại đúng tập/hash, install --refQ-021, audit20/20; không cài hai ứng viên còn lại. Nội dung Chờduyệt ở trên là lịch sử sàng lọc. Áp dụng vào T-009, kiểm runtime/UI và IDE/A-B được ghi riêng khi có bằng chứng.

