# Chọn skill theo công việc

Dùng **Prompt 16** trong [bộ prompt](prompts.md). Khi mở task, đọc phạm vi, tiêu chí nghiệm thu, vùng sửa và [mức rủi ro](task.md). Chạy `python tools/vibe.py skills route` kèm loại việc. Kết quả cho biết thứ tự mở file. Agent đọc các hướng dẫn phù hợp, thực hiện và báo bằng chứng. Lệnh không tự tìm GitHub, viết code, chạy test hay tự duyệt PR.

```sh
python tools/vibe.py skills route api --text "FastAPI, JWT và phân quyền" --risk high
python tools/vibe.py skills route bug --text "Lỗi phân trang" --repeat
python tools/vibe.py skills route review --risk high
```

| Loại việc | Skill chính theo thứ tự | Cần bàn giao |
|---|---|---|
| `setup` | skill-management → repo-conventions | Kiểm kê, đề xuất, danh sách đã xác nhận, vị trí file |
| `triage` | triage-feedback | Phân loại phản hồi, chỉ đọc. Không tự thực hiện đề xuất. |
| `independent` | independent-verification → code-review | Kiểm độc lập nếu có người kiểm khác, ghi rõ khi tự rà. |
| `handoff` | bounded-run | Hợp đồng phiên, hạn mức và bàn giao. Không khởi chạy vòng lặp. |
| `research` | prior-art-research | Quyết định P9 trước thiết kế |
| `feature`, `api`, `ui`, `ai`, `database` | prior-art-research → repo-conventions → chuyên môn phù hợp → implement-feature → write-tests | Khảo sát, thay đổi theo AC và test |
| `bug` | systematic-debugging → write-tests, thêm add-lint-rule khi `--repeat` | Tái hiện, nguyên nhân, test hồi quy và cách ngăn lặp |
| `refactor`, `test` | Quy ước khi refactor, write-tests | Hành vi cũ được bảo toàn, kiểm tra biên và lỗi |
| `review`, `feedback` | code-review | Vị trí, tác động, cách tái hiện, mức độ và kiểm chứng |
| `security` | security-review | Luồng dữ liệu, kiểm soát quyền, bí mật và rủi ro còn lại |
| `performance` | performance-review | Kịch bản, số đo trước/sau và giới hạn |
| `release` | verify-app → release-checklist | Kết quả thật và điều kiện hoàn tác |
| `docs` | repo-conventions | Đúng vị trí, liên kết và lệnh đã kiểm tra |

Khác với `feedback` dành cho nhận xét review, `triage` tiếp nhận phản hồi người dùng. Lệnh `route` chỉ chọn hướng dẫn. Xem [cách làm và giới hạn](agent-workflow.md).

## Điều kiện bổ sung

1. Với tính năng, xét [P9](reuse-first.md) trước thiết kế. Trước khi thêm thư viện hoặc gặp việc lạ trong task khác, dùng `research` hoặc `--complex` khi phù hợp. Ghi căn cứ nếu được miễn.
2. Nếu có `--text`, nêu cả công nghệ và vùng nhạy cảm. Chỉ thêm chuyên môn khi có trong lockfile, khớp loại việc và ngữ cảnh. Ví dụ route API có FastAPI chỉ thêm `fastapi-development` sau khi đã cài. Nếu chưa cài, dùng bộ lõi cùng tài liệu chính thức, đề xuất bổ sung qua [luồng cài](skill-installation.md) khi có lợi.
3. Với việc sửa code, kết thúc bằng verify-app và code-review. API và AI thêm security-review. DB, bảo mật và việc mức cao phải có security-review cùng người duyệt. Thêm kiểm tra hiệu năng khi có mục tiêu độ trễ hoặc tải. Từ khóa có thể bỏ sót rủi ro, cần đánh giá thủ công trước khi sửa.
4. Lượt review chỉ đọc. Nếu có skill theo công nghệ, chỉ dùng làm tiêu chí đối chiếu trong lượt này. Báo lỗi theo mức độ và vị trí kèm ca tái hiện. Khi được giao sửa, mở lượt sửa riêng, chạy lại kiểm tra và review. Không lấy việc đã đọc skill làm bằng chứng phần mềm đạt.
5. Nếu CLI không chạy, đọc trực tiếp [danh mục lõi](skills.md) và áp dụng bảng trên. Nếu phát hiện sai lệch nội dung, tránh dùng skill bị ảnh hưởng cho tới khi kiểm chứng nguồn. Ghi bước đã làm, đã bỏ qua và lý do.
