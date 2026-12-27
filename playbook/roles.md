# Chọn vai trò theo việc

**Phần bổ sung để vận hành** · Phân vai dựa trên mục 5–9 và 14.6–14.7. Một AI có thể đổi vai theo từng lượt. Đây là hướng dẫn phân trách nhiệm, không tự khởi chạy nhiều agent hay thay thế người duyệt.

| Vai trò | Nhận gì | Cần trả ra | Giới hạn |
|---|---|---|---|
| Phân tích sản phẩm | SPEC hoặc ý tưởng, repo và ràng buộc | SPEC có tiêu chí, sổ câu hỏi kèm đề xuất và nguồn quyết định, tóm tắt trong `docs/project.md` | Không tự chốt yêu cầu thay người phụ trách. |
| Kiến trúc | Hồ sơ đã chốt, code và lockfile | Module, hợp đồng, hướng phụ thuộc, vùng rủi ro và quyết định dùng lại | Không khóa stack theo ví dụ minh họa. |
| Lập trình | Task, kiến trúc, luồng, quyết định | Lát cắt nhỏ, test đỏ/xanh nếu cần, diff và lệnh đã chạy | Không mở rộng scope hoặc hạ luật. |
| Kiểm thử | Feature map, tiêu chí và bản mã | Bảng kỳ vọng/thực tế, test biên, bằng chứng theo ID | Không sửa kỳ vọng để hợp thức hóa lỗi. |
| Review | Task, diff, log, ảnh, rủi ro | Phát hiện theo độ nghiêm trọng, cách tái hiện và điều kiện còn thiếu | Không tự ký thay reviewer được chỉ định. |
| Phát hành | Bản đã duyệt, quyền, ngưỡng | Kế hoạch rollout/rollback, số đo, bảng phiên bản | Không tự triển khai chỉ vì đã viết kế hoạch. |

Khi đổi vai, bàn giao mã Q còn mở, phương án đề nghị và tác động. Bàn giao cả ID, quyết định đã duyệt, file được sửa, bằng chứng, điều còn thiếu và bước tiếp. Dùng [status](../docs/status.md) để phiên sau tiếp tục. Nếu reviewer chính là model đã viết code, nêu rõ đây là tự rà soát.

Đổi vai trong cùng một phiên vẫn là tự rà. Xem [quy trình kiểm tra chéo](agent-workflow.md) và Prompt 19. Việc tách người kiểm cần người hoặc phiên độc lập được giao và thực sự kiểm tra.
