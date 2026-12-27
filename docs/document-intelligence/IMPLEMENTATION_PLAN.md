# Implementation plan · Q-020

Mục tiêu đầy đủ theo [MASTER_SPEC](MASTER_SPEC.md). Thứ tự thực hiện theo mục35/39/41 và AGENTS. Một execution hoàn tất audit + task độc lập đầu tiên và UI tương ứng, dừng stable checkpoint. Các phase chưa đạt không được đánh dấu production-ready.

| ID | Phase | Kết quả | Phụ thuộc | Ưu tiên/rủi ro | Acceptance và bằng chứng cần có |
|---|---|---|---|---|---|
| DI-00 | 0 | Audit kiến trúc, phần cứng/dependency, gap, kế hoạch, hồ sơ trạng thái | T-007 có bằng chứng | P0/Cao | 12 tài liệu master/context, phân loại KEEP/REUSE/REFACTOR/ADD, migration/rollback, baseline thật |
| DI-01 / T-008 | 1 đầu tiên | Registry bốn reader hiện có, canonical schema/snapshot và UI xem nguồn cùng số liệu job thật | DI-00, T-007 native readers | P0/Cao | Nguồn canonical có schema/provenance/địa chỉ hợp lệ, lưu theo revision, không qua tenant/KB; UI upload→job→canonical/file; không đổi API1 hoặc fake progress |
| DI-02 | 1 | T-009 đã nghiệm thu MD AST/TXT encodings theo Q-023; T-012 đang triển khai DOCX native và DOC sandbox | DI-01, Q-021/Q-022; Q-028 cho phép converter pin chỉ synthetic sandbox | P1/Cao | UTF8/UTF16/1258 có chọn encoding, AST/source integrity; DOC cần original/derived provenance và upload→worker→review/index; DI-02 chưa hoàn tất |
| DI-03 | 2 | Shared image decode, PDF page/region routing, OCR nội bộ và layout | DI-01, phần cứng/model/dataset/giấy phép | P0/Cao | PNG/JPG/TIFF/WEBP + scanned/mixedPDF đúng vùng; limits/dedup/cache; CER/WER/number/source mapping thực |
| DI-04 | 2 | VLM vùng hình và reconstruction, targeted fallback | DI-03, chính sách dữ liệu và tài nguyên | P1/Cao | JSON grounded, tách fact/interpretation, không suy số/bbox, retry giới hạn |
| DI-05 | 3 | Quality engine, policy hierarchy và review/correction/approval UI | DI-01, có mẫu source/correction | P0/Cao | Mandatory không bypass, OCC/stale rejection, immutable machine/correction/approved layers, audit, durable resume và suspend |
| DI-06 | 4 | Token-aware chunks và parent expansion, approved-index staging | DI-05, tokenizer/model được benchmark | P0/Cao | Chỉ approved revision, token budget thực, bảng/cross-page/caches đúng, old index còn nguyên khi lỗi |
| DI-07 | 5 | Quota, multiple upload/cancel, checkpoints/partial retry, sandbox OS, monitoring | DI-03–06 | P0/Cao | Crash/retry/duplicate/OOM tests, rate+tenant bounds, metrics không raw/highcardinality, load+recovery |
| DI-08 | 5 | Pilot acceptance và deploy/rollback docs | DI-07, review độc lập và hạ tầng đích | P0/Cao | Đủ checklist mục36, benchmark ẩn danh và ngưỡng được duyệt, backup/restore/retention/encryption |
| DI-09 | 6 | Visual embeddings, query-time VLM/fusion nếu có nhu cầu | DI-08 và benchmark cho thấy cần | P2/Cao | Không bắt buộc mọi model, chỉ thêm khi cải thiện có đo |

## Mở rộng Q-024 sau nghiệm thu T-009

Người dùng đã giao lập kế hoạch và triển khai hoàn chỉnh các hướng xử lý tài liệu còn lại của Master. [Kế hoạch T-010–T-018](REMAINING_PLAN.md) và [ma trận truy vết](REQUIREMENTS.md) bổ sung các task cụ thể, giữ nguyên DI-00–DI-09. T-010 quality, T-011 review/index gate, T-012 DOC/DOCX, T-013 OCR/image/PDF, T-014 VLM/reconstruction, T-015 token/index, T-016 orchestration/UI, T-017 hardening, T-018 benchmark/nghiệm thu. Q-025 đã chốt local runtime trên máy hiện tại; đo lại và khóa engine/dependency đúng giới hạn, không chặn phần độc lập. Các dòng giới hạn chỉ giao task đầu ở checkpoint Q-020 là lịch sử; Q-024 cho phép tiếp tục viết code, vẫn không deploy/migrate thật/shutdown.

## Điểm chặn và quyết định

- Không có blocker cho DI-01, chỉ tái dùng dependency sẵn có và schema cộng thêm trên môi trường thử.
- Q-022 duyệt đúng ba dependency Markdown của T-009; DOC converter và DI-03–04 chưa có quyền cài dependency/model mới, dataset và ngân sách phù hợp. Chưa chốt engine/version/license hoặc ngưỡng chất lượng. Đây là quyết định của phase tiếp theo, không tự gửi tài liệu sang dịch vụ ngoài.
- Human Review là P0 trước production DI, không xem các revision legacy đã index là bằng chứng hệ mới đã review. DI-01 canonical chỉ là machine extraction.
- T-006/T-007 đã được người dùng nghiệm thu checkpoint kỹ thuật theo Q-034 ngày 27/12/2026, không làm lại code đã có bằng chứng. T-008 là bước tiếp nối độc lập được giao bởi Q-020; nghiệm thu Master/production vẫn riêng.
- Không commit, push, merge hoặc deploy. Sau checkpoint cập nhật PROGRESS/status; shutdown Q-020 chỉ thuộc checkpoint T-008 đã thực hiện, không lặp ở T-009.

25/12/2026: Q-021/Q-022 đã chốt. Skill UI cài đúng nguồn/hash, audit20/20; ba dependency parser đúng phiên bản đã cài trong .venv. T-008 hoàn tất checkpoint kỹ thuật, T-009 đã được người dùng nghiệm thu theo Q-023 ngày25/12/2026 sau khi làm rõ giới hạn. Chưa giao phần DOC/OCR hoặc phase mới. Không hỏi lại hai câu này. Quyền shutdown Q-020 thuộc checkpoint trước, không tự lặp lại.

