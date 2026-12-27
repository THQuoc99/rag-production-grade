# T-009 · Kết quả kiểm chứng ngày 25/12/2026

**Cập nhật nghiệm thu:** người dùng ngày25/12/2026 xác nhận “oke tôi duyệt.” sau khi được giải thích giới hạn định dạng. Đã ghi Q-023, T-009 Hoàn tất. Phần dưới giữ nguyên báo cáo tại thời điểm bàn giao; nghiệm thu không mở rộng sang toàn bộ DI-02, DOC/OCR/ảnh, production hoặc T-006/T-007. Lượt ghi nhận chỉ sửa tài liệu; đối chiếu manifest nguồn T-009 không có sai khác, không chạy lại kiểm thử ứng dụng.

**Kết quả:** đã triển khai Markdown AST/TXT đa bảng mã và UI, chờ người dùng duyệt. Q-021/Q-022 đã chốt, không hỏi lại. T-008 hoàn tất checkpoint kỹ thuật; T-006/T-007 chờ duyệt riêng. Không triển khai phase mới hoặc production.

## Phần đã thay đổi

- Cài frontend-ui-engineering đúng commit/hash đã đọc, audit20/20. Nguồn/license/refQ-021 ở [review P15](../../skill-review/20261225/review.md), [skill-audit](../../../docs/skill-audit.md). Áp dụng layout/control/loading/error/keyboard/escaped content hiện có, không cài framework/toolchain.
- Thêm đúng markdown-it-py4.4.0, mdit-py-plugins0.8.0, mdurl0.1.2 vào requirements.txt/.venv. Dry-run chỉ ba gói, cài --no-deps. [License/hash và metadata thực](dependencies.json), MIT, pip check đạt. Không thay gói khác hoặc web package lock.
- Decoder TXT strict UTF8/UTF16LEBE/Windows1258, BOM/explicit choice, NFC/LF, metadata theo revision. Owner migration cộng thêm nullable/CHECK và marker, không backfill. Fingerprint UTF8 cũ giữ nguyên; API download trả đúng charset và original byte.
- Markdown AST/source map: headings/paragraph/nestedlist/quote/code/table escapedpipe/frontmatter/footnote/math/link/image/HTML như dữ liệu. Không render hoặc gọi mạng. Reader/profile v2 tách cache; giới hạn hiện có giữ nguyên, quá khối cấu trúc900 ký tự lỗi cả job.
- UI selector theo capabilities, đổi tệp reset encoding; bản trích hiển thị encoding và loại khối. API1, quyền năm vai trò, không gian và publication giữ nguyên. Xem [ADR-006](../../../docs/decisions/ADR-006-native-text.md) cho contract/rollback.

## Lệnh và kết quả thực

| Lệnh | Kết quả |
|---|---|
| tools/vibe.py skills install frontend-ui-engineering --approve b84b05a346483f2bac48 --ref Q-021 | Cài đúng3file đã inspect; audit20/20, không phải chứng nhận IDE/production |
| pip install --no-deps --disable-pip-version-check markdown-it-py==4.4.0 mdit-py-plugins==0.8.0 mdurl==0.1.2 | Đúng3gói đã duyệt; pip check không có yêu cầu hỏng |
| python -m unittest discover -s tests -v | 96ca:95đạt,1skip DSN PostgreSQL API1. [Log đầy đủ](../../T-009-tests.log) |
| python -m unittest tests.integration.test_native_text tests.unit.test_document_reader tests.unit.test_canonical -v | Lượt cuối19/19đạt, gồm ca Unicode separator bổ sung sau fullsuite và kiểm search/citation/revoke UTF16. [Log](targeted-final.log). Không cộng lượt lặp thành số ca mới |
| node --experimental-transform-types --test tests/*.test.mjs (web) | 9/9đạt; Node cảnh báo experimental transform/types và package không khai báo module type, không thay package chỉ để xóa warning |
| npm.cmd exec --offline -- tsc --noEmit (web) | Đạt, dùng TypeScript đã có |
| npm.cmd run build (web) live rồi default demo | Cả hai exit0,10/10trang. [Live](web-live-build.log), [demo cuối](web-demo-build.log); default build không trỏ API thử đã xóa |
| python -m scripts.check_documents, TEST_OPENSSL executable đã có, DOCUMENTS_UI_CHECK=1 | PostgreSQL restricted API/worker + MinIO riêng, **12/12nhóm**. [Kết quả](check-documents.json), [stdout](postgres-ui.stdout.log), [stderr/container lifecycle](postgres-ui.stderr.log) |
| python browser_acceptance.py qua Edge CDP cục bộ | **8/8nhóm** với API live/worker/S3 thật trong môi trường thử. [Kết quả](browser.json), driver và fixture tổng hợp cùng thư mục; không thêm thư viện |
| python -m app.evaluation.run / run local hash/extract, configured=False | 10câu x4mode offline. Exact source set lexical/dense/hybrid0.9, graph1.0, không benchmark doanh nghiệp/OCR. [JSON](evaluation.json) |
| python -m scripts.check_repo | Exit0:54lessons/local links/15APIpaths/auth checked |
| black --line-length105; ruff --select F cho phạm vi Python thay đổi | Đạt, không áp format toàn codebase |
| vibe.py check / intake / status / skills list / audit / route thường và nhạy cảm | Khung/nguồn hợp lệ, không có câu mở,20skillkhớp; phân biệt route/UI dùng thực với IDE/A-B chưa đo |
| plan.py check / next | 9taskhợp lệ; T-009 chờ duyệt nên không chọn task mới |
| vibe.py verify | **Exit1 đã có sẵn:** chưa nối lệnh verify ứng dụng vào vibe.json. Không sửa gate để làm xanh; kiểm ứng dụng trực tiếp như trên |
| git status --short | Không có .git; không có Gitdiff/untracked/commitSHA. [Manifest nguồn cuối](source-changes.json), baseline13file T-008 đã khớp trước sửa |

Fullsuite chạy trên app source cuối; sau đó chỉ bổ sung assertions/case Unicode ở test và docs/artifact. Lượt targeted cuối kiểm lại19ca liên quan. Một ca PostgreSQL API1 bị skip không được tính đã kiểm bằng harness Documents: hai hợp đồng/DB khác nhau.

## Luồng và ảnh

[Ảnh trước nạp](ui-native-before-upload.png), [lỗi BOM](ui-native-bom-error.png), [320](ui-native-upload-320.png), [768](ui-native-upload-768.png), [1024](ui-native-upload-1024.png), [1440](ui-native-upload-1440.png), [canonical UTF16](ui-native-canonical-utf16.png), [Markdown](ui-native-canonical-markdown.png), [Markdown320](ui-native-canonical-markdown-320.png).

Trình duyệt login IT → chọn TXT → Tab/ArrowDown vào native select có accessible name → mismatch BOM chặn và giữ form → auto upload → workerready → xem canonical/dấu/encoding → download khớp bytes/charset. Markdown không có encoding selector, hiển thị cấu trúc và HTML đã escape, không có img/remote request/script execution. Không tràn ngang tại4width. Đã xem ảnh320 và desktop để tự rà. Chưa chạy NVDA/JAWS/axe, không tuyên bố WCAG đầy đủ.

Driver đầu tiên chưa đợi inventory tải xong và dùng selector dialog chung khi trang có cả dialog điều hướng đang đóng; đã chỉnh chờ list/selector dialog[open] rồi chạy toàn lượt8nhóm đạt. Đây là sửa driver kiểm chứng, không sửa logic ứng dụng theo lỗi công cụ.

PostgreSQL kiểm bốn định dạng cũ + UTF16LE/BE/1258 + MD AST, idempotency, Unicode/source/original, RLS read-only/cross-tenant/revoke, public PDF source,97/100reuse và8originals sau MinIOrecreate. Anonymous S3 bị403. Metadata migration chỉ chạy DB thử. Nguồn master/model/tokenizer/quality review không được thay bằng kết quả này.

## Tự review, sự cố và cleanup

[Tự rà code/security](review.md), không có reviewer độc lập. Snapshot1.0 cũ đọc được, binary strict cũ không được bảo đảm đọc snapshot mới; giữ bộ đọc mới nếu rollback, không drop/backfill. DOC/OCR/VLM, machine-quality/human-review đầy đủ và pilot/hạ tầng production chưa triển khai. Không cài thêm dependency/skill khác, commit/push/merge/deploy hoặc migrate dữ liệu thật; không shutdown.

Lượt foreground PG đầu mất session/các tiến trình, chưa có completion marker nên không tính hoàn tất. Đã kiểm lại và chạy lượt riêng có log/check-documents.json12nhóm. VB-003/VB-004 ghi vấn đề công cụ trong Starter-v1.6/note..md, không sửa CLI/prompt Starter.

Lượt mới đã compose down, không còn container chạy, API/worker/cert/credential tạm được harness dọn. Đã dừng Next3108 và Edge24618, kiểm không còn listener. Default demo build đã phục hồi. Hai container cũ Exited255 của lượt gián đoạn đã xóa bằng docker rm đúng tên sau xác minh, **giữ volume dữ liệu giả** theo harness. Docker Desktop còn mở, không shutdown máy.

Kiểm duyệt tự động từ chối lệnh kết hợp dọn container/profile với lý do “blocked by policy”. Dọn container riêng an toàn đã đạt; profile Edge thử còn tại C:/Users/Admin/AppData/Local/Temp/rag-t009-edge, chưa xóa, không có Edge thử đang chạy. Không thử cách khác để vượt chặn xóa thư mục. Đây là giới hạn cleanup, không làm thay đổi kết quả luồng ứng dụng.
