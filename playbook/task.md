# Từ yêu cầu đến một PR

**Nguồn** · Mục 6.1–6.2, 8–9, 13.2, 14.6 · trang 11, 15, 21, 27.

Nếu đầu vào chỉ là phản hồi, dùng Prompt 18 kiểm trùng theo [quy trình](agent-workflow.md). Trước bước 1, tra [backlog](../docs/backlog.md). Dùng [P22](planning.md) nếu cần lập kế hoạch hoặc mở task. P23 đối chiếu phạm vi và phụ thuộc. Tách việc ở bước 3 chỉ để tinh chỉnh task đang làm, tránh tạo phiếu trùng. Khi bàn giao, dùng [phiếu kiểm](../templates/review-evidence.md). Nếu phiên dài, thỏa thuận trước [điều kiện dừng](../templates/run-contract.md).

## Chọn mức cao nhất có liên quan

| Mức | Ví dụ | Trước khi triển khai | Bằng chứng tối thiểu và quyền duyệt |
|---|---|---|---|
| Thấp | Đổi chữ, lint, sửa style, refactor đã có test | Nhắc lại mục tiêu đã xác nhận. Có thể bỏ bản kế hoạch riêng. | Verify, E2E liên quan và bằng chứng thật. Chỉ tự merge nếu chính sách repo cho phép và có quyền. |
| Vừa | Tính năng mới trong một module | Làm rõ giả định, phỏng vấn ngắn khi cần và thống nhất lát cắt. | Thêm test mới, ảnh hoặc video, statechart, flag, canary và rollback. Người duyệt bằng chứng. |
| Cao | Xác thực, dữ liệu, migration, bảo mật, thanh toán, đồng thời | Kế hoạch bằng văn bản, bất biến, điều kiện dừng và người phê duyệt trước triển khai. | Tất cả yêu cầu mức vừa, thêm property test, mô hình hình thức hoặc contract, kết quả, diễn tập rollback và review sâu bởi người. |

Một dòng thay đổi trong logic phân quyền vẫn là mức cao. Mọi thay đổi UI hoặc luồng cần ảnh hay video trước và sau. Với API, chụp phiên chạy request/response đã che thông tin nhạy cảm, kèm log có thể chạy lại. Không tự miễn yêu cầu nếu thiếu công cụ chụp. Ghi thiếu bằng chứng.

## Chín bước cho mỗi thay đổi

1. **Chốt điều cần đạt.** Đọc hồ sơ, task và code sát nhất. Nhắc lại mục tiêu, giả định, ngoài phạm vi, mức rủi ro và căn cứ xác nhận. Nếu chưa có xác nhận cần thiết, làm rõ trước khi viết code.
2. **Chọn hướng làm.** Dùng [Prompt 16](skill-routing.md) để chọn skill. Xét [P9](reuse-first.md) trước thiết kế. Khi áp dụng, kiểm repo → kho gói chính thức → GitHub theo Prompt 13. Ghi nguồn, lựa chọn, lý do loại hoặc lý do miễn. Phụ thuộc mới mức vừa/cao cần người duyệt.
3. **Tách việc.** Một PR có một kết quả quan sát được, một danh sách module được sửa và cách kiểm. Gắn task với ID trong feature map.
4. **Triển khai.** Dùng pattern đã kiểm. Bug hoặc logic có tính chất rõ phải có test đỏ trước, sửa tối thiểu để xanh, rồi refactor. Với UI, tập trung vào E2E và bằng chứng thật. Cập nhật kỳ vọng khi yêu cầu được xác nhận thay đổi.
5. **Chạy verify.** Ghi lệnh, bản mã và mã thoát. Nếu đỏ, phân biệt lỗi môi trường với lỗi sản phẩm. Sửa gốc và chạy lại. Không bỏ qua bước lỗi.
6. **Chạy app.** Theo [hướng dẫn](verify.md), kiểm cả thành công, biên và lỗi. Ghi lại khác biệt giữa app và kỳ vọng.
7. **Đóng gói bằng chứng.** Điền [PR](../.github/pull_request_template.md), liên kết log, ảnh, statechart, rollback và những phần chưa chứng minh.
8. **Review và kiểm tra tái diễn.** Dùng code-review và security-review theo rủi ro, kiểm lại sau sửa. Gặp lỗi cùng loại lần hai ở bất cứ bước nào thì áp dụng [quy trình](recurrence.md) ngay. Thêm kiểm tra và chạy lại bước 5–7.
9. **CI và duyệt.** Chạy kiểm tra trên đúng commit. Chỉ merge sau khi CI xanh, đủ bằng chứng, đúng thẩm quyền. Dùng P24 cập nhật task, backlog, [trạng thái](../docs/status.md) và phiên bản liên quan.

## Cách review

Đối chiếu từng tiêu chí với log và hành vi. Xem diff tại vùng nhạy cảm, luật bị thay đổi, nhánh lỗi, thiếu test và tác dụng phụ. Ghi `mức nghiêm trọng | file và vị trí | cách tái hiện | kỳ vọng | thực tế | tác động | kiểm tra cần thêm`. Kết luận **chặn**, **thiếu bằng chứng** hoặc **đủ điều kiện để người có quyền duyệt**. Không tự nhận người dùng đã phê duyệt.

Khi cần xác minh độc lập, dùng Prompt 19. Đổi HEAD làm hết hiệu lực biên nhận cũ. Phân biệt tác giả tự rà với người kiểm độc lập. Nếu chưa có quyền PR, chỉ soạn nội dung để bàn giao.
