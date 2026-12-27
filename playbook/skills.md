# Chọn và bảo trì skill

**Nguồn** · Mục 8, 14.1–14.10 · trang 15, 23–32. Bảng chọn dưới đây diễn giải khuyến nghị của Playbook. Các thư viện bên ngoài chưa được cài hay đo trên dự án này.

## 15 skill lõi đi kèm bản 1.6

Năm quy trình đầu kế thừa bản 1.3. Bảy quy trình tiếp theo thuộc bản 1.4. Ba quy trình cuối dùng theo tình huống từ bản 1.5. Xem [chọn theo việc](skill-routing.md), [cài theo stack](skill-installation.md) và [nhật ký](../docs/skill-audit.md). Chỉ các mục trong [registry](../skill-registry.yaml) được trình cài hỗ trợ. Bảng tham khảo từ PDF phía sau có phạm vi rộng hơn.

| Khi nào | File | Đầu ra cần xem |
|---|---|---|
| Tạo module, đặt file | [repo-conventions](../.agents/skills/repo-conventions/SKILL.md) | Ranh giới, vị trí file và test |
| Trước khi tự xây hoặc thêm gói | [prior-art-research](../.agents/skills/prior-art-research/SKILL.md) | Quyết định tối đa một trang |
| Lỗi lặp hoặc pattern cấm | [add-lint-rule](../.agents/skills/add-lint-rule/SKILL.md) | Fixture sai/đúng, luật và thông báo sửa |
| Cần bằng chứng | [verify-app](../.agents/skills/verify-app/SKILL.md) | So sánh từng kỳ vọng với hành vi và đường dẫn |
| Chuẩn bị rollout | [release-checklist](../.agents/skills/release-checklist/SKILL.md) | Trạng thái, ngưỡng dừng, bằng chứng hoàn tác |
| Lập trình theo yêu cầu | [implement-feature](../.agents/skills/implement-feature/SKILL.md) | Lát cắt theo AC, phạm vi diff |
| Viết kiểm thử | [write-tests](../.agents/skills/write-tests/SKILL.md) | Ca đúng, biên, lỗi và hồi quy |
| Điều tra bug | [systematic-debugging](../.agents/skills/systematic-debugging/SKILL.md) | Tái hiện, nguyên nhân và cách kiểm |
| Review diff | [code-review](../.agents/skills/code-review/SKILL.md) | Lỗi theo mức độ, vị trí và tác động |
| Review bảo mật | [security-review](../.agents/skills/security-review/SKILL.md) | Ranh giới tin cậy và bằng chứng kiểm quyền |
| Hiệu năng | [performance-review](../.agents/skills/performance-review/SKILL.md) | Đường cơ sở và số đo cùng kịch bản |
| Đề xuất và cài skill | [skill-management](../.agents/skills/skill-management/SKILL.md) | Quyết định, lockfile và kết quả kiểm |
| Phân loại phản hồi | [triage-feedback](../.agents/skills/triage-feedback/SKILL.md) | Phiếu, check trùng và bước tiếp |
| Kiểm chéo trên đúng bản | [independent-verification](../.agents/skills/independent-verification/SKILL.md) | Ca đối chứng, bản mã và người kiểm |
| Phiên dài | [bounded-run](../.agents/skills/bounded-run/SKILL.md) | Quyền, hạn mức, quyết định, bàn giao |

Dùng tên trong prompt hoặc yêu cầu AI mở đúng file. Nếu trò chuyện chỉ có bản tri thức đọc liền, tìm tiêu đề theo tên file. Skill được cung cấp ở trạng thái thử nghiệm. Gán người bảo trì và chạy [A/B](../evals/README.md) trước khi quyết định giữ lâu dài.

## Tám quy tắc S1–S8

| Mã | Áp dụng |
|---|---|
| S1 | Ưu tiên tri thức đặc thù repo, nhất là verify và phát hành. |
| S2 | Tối đa một thư viện ép quy trình. Chỉ chọn từng skill khác để lấp khoảng trống. |
| S3 | Mỗi thư mục chứa SKILL.md với hai trường đầu file `name`, `description`. |
| S4 | Mô tả nêu khi nào dùng. Việc ít gặp nên gọi tay. |
| S5 | Không nhắc lại trong skill điều type, lint hoặc test đã kiểm. |
| S6 | Nếu xung đột với AGENTS.md hoặc lint, sửa hoặc bỏ skill xung đột. |
| S7 | Mỗi skill có chủ sở hữu, phiên bản và đánh giá A/B. |
| S8 | Kiểm tra nguồn, đọc mã, ghim bản và tắt tự cập nhật mã thực thi. |

## Đường dẫn và cách kiểm tra tại máy

Bộ khung đặt bản gốc duy nhất ở `.agents/skills/<name>/SKILL.md`. Bảng trang 25 của PDF có một số đường dẫn theo cộng đồng. Khi áp dụng, đối chiếu đúng bề mặt công cụ và phiên bản. Tài liệu đối chiếu trực tiếp nằm trong từng hàng.

| Công cụ | Vị trí thử trước | Cách xác nhận |
|---|---|---|
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/` trong repo | Mở repo tại gốc. Gọi `$verify-app` hoặc yêu cầu đọc file. Tránh thêm bản trùng vào `.codex/skills/`. |
| [Cursor](https://cursor.com/docs/context/skills) | Thử `.agents/skills/`, kiểm tra `.cursor/skills/` nếu phiên bản yêu cầu | Xem danh sách skill tại IDE, kiểm tra có đúng tên và chỉ một bản. |
| [Antigravity](https://antigravity.google/docs/skills/) | App/CLI dùng `.agents/skills/`. Kiểm riêng IDE nếu dùng bản cũ. | Gọi theo tên và yêu cầu chỉ ra file đã mở. PDF còn nhắc `.agent/skills/`. |
| Claude Code hoặc công cụ đọc file thủ công | Có `CLAUDE.md` tham chiếu `@AGENTS.md` | Nếu không nạp tự động, đưa đường dẫn AGENTS.md và SKILL.md trực tiếp. |

Cách thử không làm thay đổi repo theo sau.

> Hãy đọc repo-conventions, nêu đường dẫn đã mở, các module đã xác nhận và phần chưa rõ. Chỉ khảo sát, chưa tạo file.

Nếu chưa thấy skill, mở file trực tiếp. Chỉ liên kết hoặc sao chép thư mục khi bản công cụ thực sự cần, không ghi đè thư mục đã tồn tại. Windows có thể dùng bản sao có kiểm soát và so diff khi cập nhật. Hook, cấu hình model, slash command và plugin manifest cần xem riêng từng công cụ.

## Chọn theo giai đoạn

| GĐ | Gợi ý của Playbook | Cách bắt đầu bằng bộ khung |
|---|---|---|
| 0 | grill-me, có thể dùng Spec Kit hoặc OpenSpec khi cần spec duyệt | Prompt 01/03 và hồ sơ 5 câu |
| 1 | improve-codebase-architecture, architect khi cần | repo-conventions và bảng ranh giới |
| 2 | add-lint-rule, cân nhắc no-comments hoặc unslop | Biến sự cố thật thành rule có fixture |
| 3 | create-verification-skill, driver agent-browser hoặc control-cli | verify-app, feature map và E2E |
| 4 | skill-creator hoặc audit hướng dẫn | Prompt 09 và 10 tình huống A/B |
| 5 | tdd, diagnosing-bugs hoặc poteto-mode khi phù hợp | Prompt 04/06, một lát cắt mỗi lần |
| 6 | code-review, differential review cho vùng nhạy cảm, maintain-verification-skill | Một quy trình review, đối chiếu app, bảo trì driver, mô hình khi cần |
| 7 | release-checklist riêng, tham khảo CI/CD và launch | Dùng hạ tầng thật, thẩm quyền thật và hồ sơ phát hành |
| 8 | using-git-worktrees, swarm hoặc loop khi đã đủ điều kiện | Chỉ số ổn định, vùng ghi độc lập và giới hạn quyền |

## Đọc bảng so sánh ở trang 23–30

Đây là **điểm chủ quan trong PDF**, thang 1–5, không phải benchmark của bộ khung. Điểm cao ở cột ít xung đột có nghĩa dễ ghép với repo. Tổng lượt cài và ước tính token phụ thuộc phiên bản, không dùng để quyết định an toàn hay hiệu quả.

| Thư viện | Di động | Nhẹ | Khớp bảy lớp | Ít xung đột | Bảo trì và kiểm chứng | Phạm vi nên cân nhắc |
|---|---|---|---|---|---|---|
| pstack | 3 | 5 | 5 | 4 | 3 | Feature map và kiểm chứng, lưu ý chi phí tích hợp ngoài Cursor. |
| mattpocock/skills | 5 | 4 | 3 | 5 | 2 | Công cụ nhỏ cho mục tiêu, TDD và debug. Tự đo hiệu quả. |
| Superpowers | 4 | 3 | 4 | 2 | 3 | Kỷ luật quy trình. Tránh ép cả chu trình lên việc nhỏ. |
| addyosmani/agent-skills | 4 | 2 | 4 | 3 | 3 | Chọn phần CI/CD, bảo mật hoặc phát hành. |
| Spec Kit / OpenSpec | 5 | 3 | 3 | 4 | 3 | Spec cần duyệt và lưu diff. Vẫn cần quy trình thực thi. |
| Trail of Bits | 3 | 5 | 3 | 5 | 4 | Review chuyên sâu, xem phạm vi và giấy phép. |
| gstack | 2 | 2 | 3 | 2 | 4 | QA trình duyệt, rà sản phẩm, kiểm soát hành động ngoài repo. |

Với tài liệu, UI, Git, SDK, ưu tiên quy ước nhóm và hướng dẫn từ nguồn phát hành phù hợp. Kiểm quyền sử dụng trước khi sao chép. Các ghi nhận của Lauren Tan, Etienne Segal, Addy Osmani, Pulumi, Stephan Miller, Microsoft và Vercel được PDF tổng hợp từ trải nghiệm, so sánh và eval khác bối cảnh. Bài học thực hành là giữ ít skill, tránh chèn cả kho lúc mở phiên, đo mức kích hoạt thật, giữ kiểm tra quan trọng trong repo và CI.

## Ba cách ghép

- **Lõi nhẹ** dùng skill cục bộ, bổ sung có chọn lọc một cách hỏi mục tiêu, một TDD, debug và một review. Cursor có thể xem xét pstack. Codex và Antigravity ưu tiên file thuần có thể đọc trực tiếp.
- **Kỷ luật cao** dùng một quy trình như Superpowers thay cho các phần TDD, review trùng nhau. Thêm kiểm chứng hình thức và review chuyên môn theo rủi ro.
- **Đặc tả bền vững** bổ sung một công cụ spec khi có người thực sự đọc và duyệt spec trong PR.

Khi quy trình mâu thuẫn, chọn mức kế hoạch theo rủi ro, TDD bắt buộc cho bug và logic rõ, giao diện dùng E2E và bằng chứng. Xin xác nhận khi mục tiêu mơ hồ, thao tác khó đảo ngược hoặc ngoài repo chưa được ủy quyền. Viết chỉ dẫn ngắn, đặt xác minh vào script.

## Trước khi nhận skill bên ngoài

- [ ] Kiểm đúng tác giả, repo, tên skill, giấy phép và commit. Đọc SKILL.md, scripts, hook, cấu hình MCP và quyền truy cập.
- [ ] Không tải chỉ dẫn động từ nhánh chưa ghim, không chạy `@latest`, tắt tự cập nhật. Chỉ nhận thay đổi sau khi đọc diff.
- [ ] Ưu tiên chọn từng skill, thử trong sandbox không có bí mật. Không chồng workflow hoặc bản trùng tên.
- [ ] Gán chủ sở hữu, ghi phiên bản, kiểm kích hoạt và chạy A/B. Đo lại khi đổi model hoặc phiên bản.
