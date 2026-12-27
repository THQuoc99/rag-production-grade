# Audit phần còn lại và quyết định cần có

Goal vẫn là hoàn tất các task theo toàn bộ Master, không thay bằng decoder hoặc suite xanh. Lượt trước là progress (PDF hybrid-v3 có code/API proof); lượt hiện tại là progress (unsigned16 qua pipeline, schema và proof), không là verified wait hay hoàn tất goal.

| Task | Hiện trạng đã có bằng chứng | Điều kiện để hoàn tất/tiếp đường găng |
|---|---|---|
| T-012 | Native DOC/DOCX, converter pin, source lifecycle và ảnh nhúng, thêm unsigned16 | Complex visual/layout cần T-014; public DOC/executor cần T-017; corpus/edge acceptance chưa đủ. Không đóng từ31targeted |
| T-013 | Ảnh/PDF hybrid, source/review/index/UI và unsigned16 có actual OCR; full262 | AC tiếng Việt chưa đạt. recognition-alphabet.json của chính model SHA b20bd37... thiếu ệ/ồ/ề/ế/ọ và NFD tương ứng; model hiện tại không thể xuất đủ lớp ký tự bằng tuning ảnh. Q-030/ADR-013 cho model/dict khác vẫn MỞ |
| T-014 | Kế hoạch/runtime manifest và scope nguồn | Phụ thuộc T-013; VLM artifacts Q-029/ADR-012 vẫn MỞ, chưa có inference đã duyệt. Không dùng stub hoặc suy mô tả/facts từ OCR để gọi là VLM |
| T-015 | Kế hoạch và approved canonical nền đã có | Phiếu yêu cầu T-011/T-014 và model/tokenizer được xác minh. Không bắt đầu khi T-014 chưa đạt hoặc gắn nhãn token_count lên900ký tự |
| T-016 | SQL queue/lease/review nền có checkpoint | Phiếu phụ thuộc T-011–015; durable model stages/retry/index chưa thể nghiệm thu bằng placeholder |
| T-017 | Sandbox/converter controls có bằng chứng riêng | Phụ thuộc T-016, OS executor/AV/ops/security acceptance còn thiếu; quyền Q-028 chỉ sandbox fake, không production |
| T-018 | Requirements matrix/fixture evidence | Phụ thuộc T-017, corpus được phép/ngưỡng/reviewer và benchmark variants chưa đủ. Không thay bằng synthetic-only |

Đã đọc lại status/questions/remaining plan và các phiếu T-014–018. Git status thực exit128. Q-026 đã CHỐT đúng19wheel/3model dev-only; Q-030 là2file khác, Q-029 là3artifact khác. Không có câu trả lời duyệt hai nhóm trong các lượt continuation. Q-027 vẫn optional; không lấy nó chặn OCR nền.

Cùng blocker Q-030/Q-029 hiện diện liên tiếp ở checkpoint pdf-layer-trust, pdf-layer-quality và unsigned16, qua ba lượt goal. Trong các lượt đó đã hoàn thiện phần độc lập có kết quả thật. Đường P23 để hoàn tất task kế tiếp hiện cần quyết định model; bổ sung thêm edge hardening không thay được AC tiếng Việt/VLM hoặc cho phép bỏ phụ thuộc. Không thu nhỏ Master hoặc gọi mọi phần còn lại đã xong.

Quyền user Q-026 giới hạn artifact cụ thể. Skill prior-art-research yêu cầu: “Trước khi thêm phụ thuộc mức vừa hoặc cao, cần xác nhận của người.” Nguồn .agents/skills/prior-art-research/SKILL.md; áp dụng cho model/runtime mới ngoài nhóm được duyệt. Đề xuất gỡ Q-030 trước (nhóm nhỏ, cùng ONNX đã cài), rồi Q-029 cho VLM; các đánh đổi/license/resource đã nằm ở ADR-013/012. Không hỏi lại quyền Q-025/Q-026/Q-028, không suy approval từ auto continuation.
