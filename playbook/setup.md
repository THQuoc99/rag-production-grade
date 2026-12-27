# Setup dự án và điều kiện chuyển giai đoạn

**Nguồn** · Mục 1, 5, 13, 14.6–14.7 · trang 4, 10, 21, 27–30.

## Bắt đầu từ SPEC hoặc ý tưởng

Kiểm tra yêu cầu, nguồn đã gửi, [SPEC](../docs/spec.md), [sổ câu hỏi](../docs/questions.md) và [trạng thái](../docs/status.md). Nếu chưa rõ, hỏi “Bạn đã có SPEC cơ bản của dự án chưa?” kèm gợi ý gửi bản nháp hoặc mô tả ý tưởng trong một câu.

- **Có SPEC** — Đọc trước, ghi căn cứ và chỉ hỏi các điểm thiếu hoặc mâu thuẫn.
- **Chưa có SPEC** — Hỏi 1–3 câu mỗi lượt, đề xuất phương án cho từng câu và viết SPEC từ lựa chọn của người dùng.

Thực hiện [quy trình làm rõ](project-discovery.md). Khi đã chốt phạm vi và được giao dựng ứng dụng mới, đi tiếp vào [7 hướng dẫn khởi tạo codebase](codebase-initialization.md) và dùng bảng GĐ bên dưới để đối chiếu. Nếu có repo, dùng kiến trúc và lệnh hiện có làm điểm xuất phát.

Khi có stack, AI chạy [quy trình đề xuất skill](skill-installation.md) ở cuối GĐ 0 hoặc khi đổi công nghệ. Giữ bộ lõi nếu người dùng bỏ qua. Tại GĐ 4 kiểm lại [cách chọn theo task](skill-routing.md), kết quả thực tế và xung đột. Việc chưa duyệt một skill tùy chọn không chặn công việc độc lập.

Dùng [P22](planning.md) sau khi kiểm tra khung mới hoặc ở bước 8 của P02. Nếu chỉ lập kế hoạch thì dùng ngay sau SPEC, chưa tạo khung. Trong GĐ 5, dùng P23 trước khi làm và P24 sau khi kiểm tra. Kích hoạt P25 nếu phạm vi thay đổi.

## Hai điểm xuất phát

**Repo mới.** Chọn luồng nhỏ nhất đi từ thao tác tới đầu ra có thể kiểm tra. Chốt ranh giới thư mục trước khi sinh file. Ghim phiên bản, thêm formatter, type chặt, test khung, verify và CI từ đầu. Cấm những pattern có cơ sở rõ ràng. Chưa cần dựng hàng loạt service hoặc bộ điều phối agent.

**Repo đang chạy.** Đọc hướng dẫn trong vùng, manifest, lockfile, CI và test. Ghi commit và đo hiện trạng trước. Giữ lệnh, conventions và thay đổi đang dở của người dùng. Tạo nhánh hoặc bản làm việc riêng khi thích hợp. Khoanh một module, chặn vi phạm mới, dọn mẫu cũ theo thư mục rồi bật luật chặt trên vùng đã sạch. Theo dõi số lỗi còn lại, người xử lý và thời hạn. Không bật đồng loạt rồi tắt luật để qua CI.

## Chín giai đoạn

| GĐ | Hành động và nơi lưu | Điều kiện để chuyển tiếp |
|---|---|---|
| 0 · Mục tiêu | Ghi bài toán, người dùng, thước đo, ngoài phạm vi và danh sách cần khảo sát vào [project](../docs/project.md). | SPEC và sổ câu hỏi đồng bộ, mục tiêu trong 5 câu, không còn P0 chặn khung và có căn cứ xác nhận. |
| 1 · Khung | Lập [bản đồ module](../docs/architecture.md), type chặt, format, cài tái lập, verify và CI. Dùng smoke test có ý nghĩa trên khung tối thiểu. | Verify khung chạy thành công. Có lệnh thật và CI dùng chung. |
| 2 · Chặn lỗi | [Ghi luật](../docs/rules/README.md), chặn import sai, vòng phụ thuộc, dead code. Dọn ví dụ cũ. | Fixture sai bị chặn đúng lý do, fixture đúng qua. Có log và chỉ dẫn sửa. |
| 3 · Luồng cốt lõi | Tạo [feature map](../docs/feature-map.yaml), driver và 3–5 E2E chạy app trên dữ liệu thử. | E2E xanh ở máy phát triển và CI. Có bằng chứng từng luồng. |
| 4 · AI | Cá nhân hóa [AGENTS.md](../AGENTS.md), chọn skill, mẫu prompt, PR và [eval](../evals/README.md). | Có kết quả cơ sở đã đo. Mẫu chưa điền chưa đáp ứng điều kiện. |
| 5 · Task | Theo [chín bước](task.md) cho từng thay đổi. Ghi số PR phải sửa sau review. | Tỷ lệ làm lại thấp và ổn định so với ngưỡng dự án đã chốt. |
| 6 · Bằng chứng | Duyệt theo feature ID, log, ảnh hoặc video, statechart, model hoặc contract phù hợp. | Reviewer đối chiếu kết quả với tiêu chí và chấp nhận bằng chứng. |
| 7 · Phát hành | Dùng [kế hoạch phát hành](release.md), flag, canary, giám sát, cảnh báo, diễn tập rollback. | Có thể quay lại bản ổn định trong vài phút, biết cách xác nhận phục hồi. |
| 8 · Mở rộng | Đọc [chỉ số](metrics.md). Tách worktree, phạm vi ghi và quyền của routine. | Chỉ triển khai song song khi chỉ số đạt ổn định nhiều tuần và được giao quyền. |

Mỗi giai đoạn phải có đầu ra và bằng chứng trước khi đánh dấu đạt. Khi thiếu môi trường, ghi rõ đang chờ gì và phần chuẩn bị nào đã làm. Repo cũ có thể dùng bằng chứng còn hiệu lực để xác nhận lại các giai đoạn trước. Kiểm chứng và review vẫn thực hiện trên từng PR từ đầu.

## Checklist setup GĐ 0–4

- [ ] Chọn đúng hướng SPEC hoặc ý tưởng. Câu hỏi có đề xuất, quyết định có nguồn và tiêu chí được ghi trong SPEC.
- [ ] Có mục tiêu, chỉ số đo được, việc loại khỏi MVP và điểm cần khảo sát.
- [ ] Cây thư mục phản ánh kiến trúc, type chặt, formatter, toolchain, lockfile và sandbox.
- [ ] Verify thật ở máy phát triển và CI, đã đặt điều kiện bắt buộc trước merge.
- [ ] Mỗi pattern cấm có cách thay, fixture đúng/sai, lint chỉ chỗ sửa, vùng áp dụng đã sạch.
- [ ] Có kiểm tra import chéo, vòng phụ thuộc, dead code, lỗ hổng và giấy phép.
- [ ] Có 3–5 E2E cho đường đi cốt lõi, driver và bằng chứng theo ID.
- [ ] AGENTS.md ngắn, mẫu PR và prompt sẵn sàng, có người quản lý skill và đánh giá cơ sở.

## Lộ trình tham khảo

| Thời gian | Kết quả ưu tiên |
|---|---|
| Ngày 1–30 | Khung, verify, CI, type, dọn mẫu lỗi, tối đa 5 pattern ưu tiên đầu tiên theo vấn đề thật, import, dead code, 5 đường đi dự kiến, hướng dẫn và PR. |
| Ngày 31–60 | E2E cốt lõi, driver thu bằng chứng, property test, mutation lần đầu, statechart và eval. |
| Ngày 61–90 | Flag, canary, giám sát, rollback, hợp đồng hoặc mô hình cho một luồng quan trọng và bảng số liệu. Cân nhắc tự merge mức thấp và thử 2–3 agent khi đủ điều kiện. |

Mốc ngày là gợi ý. Điều kiện chuyển giai đoạn vẫn dựa vào kết quả.
