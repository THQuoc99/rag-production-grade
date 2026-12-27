# pstack của Lauren Tan · Điều nên áp dụng vào Vibecoding

**Đối chiếu ngày 21/12/2026 · Từ v1.4.0 lên v1.5.0**  
Khuyến nghị bắt đầu với **một agent làm trọn một thay đổi nhỏ, có phép thử mà người khác chạy lại được**. Sau đó mới thử kiểm tra chéo. Giữ người có thẩm quyền quyết định những việc liên quan đến quyền truy cập, dữ liệu và phát hành.

[Quy trình áp dụng](agent-workflow.md) · [Prompt 18–21](prompts.md) · [Lịch sử phiên bản](../VERSIONS.md)

## Nguồn và độ tin cậy

Đã kiểm tra ảnh chụp kho [cursor/plugins tại commit 6e5454d](https://github.com/cursor/plugins/tree/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack). SHA đầy đủ là `6e5454d3122958dd6a90e7299668a37cf2440ec3`. Đây là commit của kho chứa nhiều plugin. Bản pstack tại đây ghi **0.15.51**, tác giả **Lauren Tan**, giấy phép **MIT**. Đếm trực tiếp 60 tệp `pstack/skills/<tên>/SKILL.md`, trong đó 24 tên bắt đầu bằng `principle-`. Riêng `poteto-mode/playbooks/` có 22 tệp Markdown. Không cộng bản sinh cho Claude Code, tài liệu tham chiếu hay bộ tự động hóa Benny vào số skill.

Đã so định danh blob của các tệp đọc với cây GitHub tại commit trên, xem manifest và đọc các quy trình được nêu dưới đây. Đây là rà soát tài liệu và mã nguồn tĩnh. Chưa chạy plugin gốc, kiểm toán toàn bộ script, đo hiệu năng của đội Lauren hoặc truy cập lịch sử PR nội bộ.

| Phát biểu trong bài chia sẻ | Kết quả đối chiếu | Quyết định cho dự án |
|---|---|---|
| Tự đi tìm việc từ Slack, X | Benny trong kho mô tả hai tự động hóa Cursor cho Slack, phải cài đặt và cấu hình riêng. Việc tổng hợp nhiều kênh là cách vận hành bên ngoài plugin. | Prompt 18 chỉ phân loại phản hồi được cung cấp. Gom báo cáo trùng, giữ riêng tín hiệu chưa chắc. Không tự mở ticket hay sửa từ một bình luận. |
| Luôn viết test đỏ rồi xanh | Playbook gốc yêu cầu tái hiện trên đúng giao diện và điều tra bằng quan sát. TDD có ngoại lệ khi test cục bộ quá tốn kém hoặc không rõ. | Giữ yêu cầu test hồi quy trong v1.4. Nếu chưa tái hiện, ghi chưa đủ bằng chứng và tìm cách quan sát. Không tự kết luận bug đã hết. |
| Agent khác kiểm chéo sau khi code đổi | Có luồng kiểm độc lập đúng SHA. Tài liệu gốc cho phép thay đổi cường độ theo phạm vi, kể cả trường hợp chỉ sửa chữ. | Prompt 19 ghi rõ ai viết và ai kiểm. V1.5 áp dụng cách thận trọng hơn với biên nhận cục bộ, HEAD đổi thì chạy lại các bước xanh. |
| Đóng gói kinh nghiệm thành skill | `poteto-mode` chọn playbook rồi gọi phần cần dùng. Nhiều thao tác phụ thuộc công cụ, agent và quyền cụ thể. | Đưa bước lặp xác định được vào CLI hoặc test. Dùng skill cho phần phán đoán, thử ca nên gọi và không nên gọi rồi đo A/B. |
| Làm một agent tốt trước khi nhân lên | Hướng dẫn phiên dài yêu cầu đã quan sát thành công, có công cụ kiểm, vùng làm việc tách biệt và điểm dừng. | Prompt 20–21 chọn một task, một người giữ quyền ghi, ngân sách, quyết định mỗi vòng và bàn giao. Mặc định dừng trước push hoặc merge. |

## Các con số có thể kết luận đến đâu?

- [Bản chép lời buổi trao đổi với Colin](https://www.usetranscribe.io/yt/PcO998TSzIs/ai-agents-productivity) ở khoảng 03:36 và 04:45 ghi Lauren kể có lần thức dậy thấy khoảng 20 PR đã được gộp và tháng trước chuyển giao khoảng 1.000 PR. [Bản chép lời khác của cùng video](https://viewrankai.com/tools/youtube-transcript/PcO998TSzIs) hỗ trợ đối chiếu lời kể. Hai bản chép cùng một video vẫn chỉ là một nguồn phát biểu.
- Mốc 30+ agent xuất hiện trong [tiêu đề và mô tả video do Ai insider đăng lại](https://www.youtube.com/watch?v=6hxp0SpGxz8). Chưa có nhật ký thực thi để xác nhận số phiên đồng thời, chi phí hay tỷ lệ lỗi. Các mốc trên không chứng minh pstack làm tăng năng suất theo một tỷ lệ nhất định.
- [Phỏng vấn với Matt Pocock](https://www.youtube.com/watch?v=MN9dGgmLyso) và [bản tổng hợp không chính thức](https://poteto.fyi/en/interviews/live-poteto-creator-of-pstack-on-shipping-1-000s-of-prs-a-month-at-space/) là ngữ cảnh cho cách thu nhận tín hiệu ngoài repo. Không dùng thông tin này để hứa plugin tự theo dõi X.
- Khi thử tại dự án, đo thời gian tới khi có bản sửa đã kiểm, tỷ lệ đạt lần đầu, vòng sửa, lỗi lọt, thời gian người review và chi phí mỗi task được chấp nhận. Đối chiếu các task có độ khó tương đương. Một người có thể chia nhỏ cùng một thay đổi thành nhiều PR.

## Những gì v1.5 thực sự bổ sung

| Đã có trong v1.4 | Thay đổi đã tích hợp ở v1.5 |
|---|---|
| SPEC, P9, task và lựa chọn skill | Thêm bước tiếp nhận trước task và 3 skill cục bộ theo tình huống. Giữ luồng cũ cho dự án mới. |
| Test đỏ/xanh, verify-app và feature map | Ghi biên nhận theo Git, đối chiếu câu lệnh, đầu ra và bản mã. Kiểm bảo trì driver bằng một ca sai chủ động. |
| Review, CI và phê duyệt theo rủi ro | Phiếu người kiểm độc lập, ca đối chứng, tình trạng kiểm lại khi bản vá đổi. Không giả định đã có reviewer. |
| Ghi tiến độ, phát hành và đo A/B | Hợp đồng phiên dài, nhật ký và kiểm tra lại sau phiên. Cho phép dùng ca API hoặc CLI trong bộ đánh giá dự án không có UI. |

### Một ca kiểm chứng thật trên chính bộ khung

Ở bản cũ, chuyển hai ca giao diện mẫu qua loại `api` làm `check` từ chối vì bộ đếm chỉ chấp nhận `ui`. Đã tái hiện trong repo Git tạm, thêm test hồi quy, sửa điều kiện thành ít nhất hai ca thuộc tổng các nhóm `ui`, `api`, `cli`. Còn giữ các nhóm bug, feature và refactor. Đã chạy lại cùng test, chạy trực tiếp CLI trên fixture API, chạy bộ hồi quy và đối chiếu HEAD. Sau khi thêm một commit, `proof check` từ chối biên nhận cũ như dự kiến. Đây là bằng chứng cho luồng CLI mẫu, chưa đo năng suất, chất lượng model hay độ chính xác RAG.

Muốn thử trên bản phân phối sạch, chạy `python tools/test_proof.py`. Test tự tạo kho tạm. Đọc [hướng dẫn biên nhận](agent-workflow.md) trước khi chạy lệnh cho ứng dụng thật.

## Có cần cài pstack gốc không?

Bộ 1.5 chạy được với hướng dẫn cục bộ, không phụ thuộc pstack. Không thêm kho ngoài vào trình cài tự động. Không tải cấu hình vào máy người dùng. Ba skill mới và CLI do bộ khung tự triển khai, không đóng gói mã plugin của Lauren.

Nếu chủ dự án chủ động chọn pstack chính thức, kiểm tra [README và hướng dẫn cài](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/README.md) cùng phiên bản thực tế. Trên Cursor, tài liệu ghi `/add-plugin pstack`, sau đó `/setup-pstack` và `/poteto-mode`. Trên Claude Code, tài liệu ghi các lệnh dưới đây. Hai lệnh sau là bước cấu hình và sử dụng.

```text
/plugin marketplace add cursor/plugins
/plugin install pstack@cursor-plugins
/pstack:setup-pstack
/pstack:poteto-mode
```

Các lệnh marketplace không tự ghim vào commit đã rà. Cấu hình Claude Code có thể ghi ngoài repo vào thư mục người dùng. Kiểm công cụ và quyền trước khi dùng. Một số chức năng chỉ có ở Cursor như Automations hoặc Bugbot không được thay thế tự động trên Claude Code. Không mặc định những slash command này hoạt động trong Codex. Không đồng thời giao hai bộ điều phối toàn quyền cùng một task.

## Bản đồ nguồn gốc

| Phần cần kiểm | Liên kết cố định ở phiên bản đã đọc |
|---|---|
| Tác giả, phiên bản, bản quyền | [Manifest](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/.cursor-plugin/plugin.json) · [LICENSE](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/LICENSE) |
| Điều phối và môi trường | [poteto-mode](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/poteto-mode/SKILL.md) · [Claude Code](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/docs/harness/claude-code.md) · [Marketplace](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/.claude-plugin/marketplace.json) |
| Phản hồi và chống trùng | [Benny](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/automations/benny/README.md) · [Triage](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/automations/benny/skills/triage-issue-reports/SKILL.md) |
| Lỗi và bằng chứng | [Bug fix](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/poteto-mode/playbooks/bug-fix.md) · [Verify and ship](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/docs/guide/06-verify-and-ship.md) |
| Kiểm tra chéo và giới hạn | [Autopilot full](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/poteto-mode/playbooks/autopilot-full.md) · [Autopilot stack](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/poteto-mode/playbooks/autopilot-stack.md) · [Swarm](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/swarm/SKILL.md) |
| Thử nghiệm và bàn giao | [Eval](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/skills/poteto-mode/playbooks/eval.md) · [Overnight](https://github.com/cursor/plugins/blob/6e5454d3122958dd6a90e7299668a37cf2440ec3/pstack/docs/guide/07-overnight.md) |

Hạn mức, tên lệnh `proof`, ba skill mới và đánh số prompt là lựa chọn của Vibecoding. Để kiểm lại khi upstream thay đổi, lấy commit mới, so từng tệp liên quan, thử trong repo tách biệt và cập nhật bảng phiên bản.
