# Điểm triển khai tiếp theo · 26/12/2026

**Frontier mới 27/12/2026 · T-013 hybrid-v9:** near-white text layer render trắng dù pypdf trích chữ đã có RED→GREEN, targeted17/17 actual OCR/ASGI, backend không converter305/299đạt/6skip và 6 SHA khớp. [Evidence](../../artifacts/T-013/pdf-near-white/verification.md). Kế tiếp full với converter Q-028 khi đủ RAM, corpus/ngưỡng và các edge độc lập; T-013/Master chưa hoàn tất.

**Frontier mới 27/12/2026 · T-013 hybrid-v8:** RED→GREEN chữ tràn mép trang dù origin ở trong, targeted38/38 gồm OCR thật/ASGI, backend không converter299/293đạt/6skip với fingerprint khớp, reader v8; [evidence](../../artifacts/T-013/pdf-edge/verification.md). Bước phụ thuộc tài nguyên tiếp theo là full với converter Docker Q-028; tiếp tục các edge/corpus độc lập và T-014 khi admission RAM đạt. Không dùng v7 để chứng nhận v8, T-013/Master còn mở.

**Frontier 27/12/2026 · T-013 hybrid-v7:** ca chữ ẩn dưới clipping path PDF có RED→GREEN targeted36/36 gồm OCR thật/ASGI, backend không converter296/290đạt/6skip và fingerprint khớp, [evidence](../../artifacts/T-013/pdf-crop/verification.md). Bước kiểm tiếp theo là full backend với đúng converter Docker Q-028 khi đủ RAM; tiếp tục corpus/edge và T-014 theo phụ thuộc. Không suy full v7 từ full v5 hoặc backend không converter. T-013/Master còn mở; Q-033 shutdown chưa đủ điều kiện.

**Hiện hành 27/12/2026:** T-013 hybrid-v6 CropBox/MediaBox, lazy OCR trang trắng và phát hiện chữ trùng tọa độ đạt actual OCR/ASGI33/33, backend không converter290/284đạt/6skip; full v6 với Q-028 converter chờ RAM, [v6 partial](../../artifacts/T-013/pdf-crop/verification.md). Hybrid-v5 trước full278/277pass/1skip PG DSN,11file source khớp. T-013 còn corpus/edge/redaction/production. Q-029/Q-030 đã CHỐT; T-014 đúng3artifact pin/probe, benchmark đã sửa đọc stdout cũ/ghi đè admission và false pass khi title/unit/uncertainty sai bằng 3/3 synthetic RED→GREEN; lượt thật chưa chạy model do RAM <1GiB. [Status](../status.md), [v5 full](../../artifacts/T-013/pdf-geometry/verification.md), [VLM evidence](../../artifacts/T-014/local-runtime/verification.md).

**Full unsigned16:** **262/261đạt/1skip PostgreSQL DSN,196.609s,exit0**, snapshot13file khớp; targeted31/31,0skip. [Verification](../../artifacts/T-013/uint16-images/verification.md), [audit đường găng](../../artifacts/T-013/uint16-images/frontier-audit.md). T-013/Master chưa xong; Q-030/Q-029 vẫn MỞ ngoài quyền Q-026.

**T-013 unsigned16:** PNG/TIFF grayscale16 (byte order/WhiteIsZero/EXIF/nhiều frame) và PNG16 nhúng DOCX đã qua actual OCR→review/index/citation; typed normalization, original/preview kiểm thật. **31/31,0skip,11.261s**; [verification](../../artifacts/T-013/uint16-images/verification.md). Q-030/Q-029 vẫn chưa duyệt; không đóng T-013 hoặc Master từ checkpoint.

**Full hybrid-v3:** **252test/251đạt/1skip PostgreSQL DSN,440.409s,exit0**; snapshot9file khớp. Targeted21/21,0skip; API/source/approval regression có, không browser/PG-S3 mới. [Bằng chứng](../../artifacts/T-013/pdf-layer-quality/verification.md). T-013/Master chưa hoàn tất.

**T-013 hybrid-v3:** alpha0/white/optional-OFF đã có RED→GREEN và bốn API workflow kiểm actual pixels/canonical/review/index/citation; **21/21,0skip,125.834s**. Pure native, nền trắng rồi restore và state không dùng vẫn giữ native. [Verification](../../artifacts/T-013/pdf-layer-quality/verification.md). Q-030/Q-029 chưa duyệt; T-013/Master còn mở. Các checkpoint v2 dưới đây là lịch sử.

**Checkpoint cuối:** full242/241đạt/1skip PostgreSQL DSN,367.746s,exit0 sau cả ảnh DOC/DOCX và hybrid-v2; snapshot mã khớp sau chạy. [Bằng chứng](../../artifacts/T-013/pdf-layer-trust/verification.md). Không CI/production hoặc đóng toàn Master.

**T-013 hybrid-v2:** ca đỏ chữ ẩn mode3/7 đã sửa ở dev, gồm nested Form; cả trang dùng rendered OCR thay vì giữ/mask native đáng ngờ. API→review→index→citation và actual white pixels được kiểm: **11/11,0skip,67.905s**. [Bằng chứng](../../artifacts/T-013/pdf-layer-trust/verification.md). Default native không đổi; transparency/occlusion/duplicate/OCG còn thiếu. T-013 còn mở, Q-030/Q-029 chưa duyệt.

**Frontier mới:** T-013 đã có ảnh/PDF hybrid→canonical/source→review→approve/index/citation/UI ở dev opt-in. [Evidence](../../artifacts/T-013/image-workflow/verification.md). Điểm chặn hiện tại là recognizer Latin thiếu alphabet Việt thực (không chỉ tham số ảnh): cần Q-030/ADR-013 trước thử đúng model/dict khác. Q-029/ADR-012 chuẩn bị VLM bước T-014, không thay việc gỡ OCR nền tảng. Giữ T-013 Đang làm, không tái triển khai các luồng đã có bằng chứng hoặc gọi Q-026 là pending. Những mô tả inventory/pending trong phần audit dưới là lịch sử trước cài Q-026.

**Cập nhật sau audit:** người dùng đã duyệt Q-026 đúng nhóm ADR-008. 19 wheel đã cài trong .venv và 3 model đúng hash đã tải; [runtime evidence](../../artifacts/T-013/runtime/verification.md). Điểm chặn quyền OCR đã gỡ, T-013 đang làm. Smoke CPU có dữ liệu Việt/Anh, lỗi dấu tiếng Việt còn rõ, chưa là nghiệm thu OCR; chưa mở public capabilities. Các dòng Q-026 pending bên dưới giữ làm lịch sử trước quyết định.

Mục tiêu Q-024 vẫn là toàn Master, chưa đạt mục 36/37. Checkpoint native không thay OCR/visual/token-aware orchestration hoặc production acceptance. Đây là đối chiếu thực tế để chọn bước chính, không tự đóng task hay nới quyền.

| Phần | Bằng chứng hiện có | Phần còn thiếu và bước cần thiết |
|---|---|---|
| T-012 DOC/DOCX | Native v6/OMMLv2; converter/link/macro/lifecycle checkpoint riêng; picture-v2 dev original/derived package→OCR→review/citation/viewer với transform/context,16/16 và Edge8nhóm; full239/238/1 | Ảnh raster cơ bản đã nối T-013. Còn alphabet Việt Q-030, complex visual/Word layout/corpus và edge events; public DOC cần executor T-017. Không chạy lại native chỉ để tăng số test. |
| T-013 images/scanned/mixed PDF | 19wheel/3model Q-026 đã cài; dev image/PDF hybrid/review/UI thật, mặc định native giữ nguyên; benchmark/metadata xác định alphabet Việt thiếu | **Bước chính:** Q-030/ADR-013 cho đúng2file7.70MiB ngoài nhóm Q-026; kiểm model/dict/shape/hash và benchmark rồi mới profile mới. Không sửa dict đơn lẻ hoặc đoán thêm dấu. |
| T-014 visual | Mới có thiết kế/ứng viên; chưa runtime/model benchmark | T-013, thẩm định model/license/resources; không thay bằng adapter hoặc confidence tự báo. |
| T-015 chunk/index | Native approved gate/reuse có; chưa token budget theo tokenizer thật hoặc toàn visual structure | T-014 và model/tokenizer được xác minh. Không coi split ký tự/FeatureHash hiện có là hoàn thành yêu cầu embedding/token budget. |
| T-016 orchestration/UI | SQL lease/retry/review resume cơ bản; review event có trạng thái cancelled nội bộ | Durable per-stage/page/region checkpoints, public cancel/resume/retry, quota/multi-upload và UI tiến trình toàn pipeline chưa có. Một enum cancelled không chứng minh API hủy. Kế hoạch hiện phụ thuộc T-011–015; không âm thầm bỏ các phụ thuộc. |
| T-017 hardening | Converter resource template và hậu kiểm, partial lease/retry/lifecycle evidence | Executor/daemon boundary, AV, TLS/encryption/IAM/retention, metrics, backup/restore/load và review độc lập còn thiếu. Không nâng synthetic-only thành production permission. |
| T-018 acceptance | Ma trận yêu cầu và dữ liệu giả kiểm chức năng | Cần corpus được phép/ẩn danh, ngưỡng và reviewer, hạ tầng cùng benchmark variants; không bịa CER/WER/Recall/SLO từ suite xanh. |

## Q-026: quyền chưa được chốt

Q-025 chỉ chốt chạy local; Q-028 chỉ duyệt nhóm LibreOffice/UNO và synthetic sandbox. Cả hai không cấp quyền cài engine/model OCR. `tools/vibe.py intake` vẫn trả Q-026 P0 và Q-027 P1; không có câu trả lời Q-026 trong sổ. Q-027 Office stylesheet là tùy chọn, không phải điều kiện bắt buộc để khởi động OCR.

Đã kiểm lại metadata PyPI của đúng 19 wheel trong proposal: 19/19 có file khớp SHA256 đã lưu, không yanked, không lỗi truy vấn; Pillow vẫn có advisory. [Runtime/registry evidence](../../artifacts/document-intelligence/frontier-20261226/runtime-registry.json), [ADR-008](../decisions/ADR-008-local-ocr.md). Đây không phải tải/kiểm lại byte wheel, full CVE clearance hoặc inference. Chưa cài dependency, chưa tải model mới, không thay version/hash/stack/skill/lockfile.

Đề xuất giữ phương án Q-026 đã ghi: nhóm CPU local có decoder riêng và giới hạn, 19 wheel khóa + 3 model khóa, phát triển/benchmark có điều kiện trong ADR-008; giữ GPU cho visual về sau. Phương án khác là chờ bản sửa advisory rồi thẩm định delta, hoặc thẩm định Tesseract riêng; đổi lại phần ảnh/OCR tiếp tục chậm. Không tự chuyển provider hay cài nhóm khác để vượt quyết định còn mở. Nếu người dùng chốt Q-026, cần P17 đối chiếu nhóm/skill/lockfile rồi thực hiện đúng nhóm đã duyệt; không hỏi lại Q-025/Q-028.

## Phạm vi audit

Đọc remaining plan, task T-012–T-018, processor registry, API/review/queue và mục 36/37 Master; kiểm installed distribution bằng importlib.metadata, không import/chạy OCR model. Git status xác nhận project root không có Git. Các snapshot/test trước giữ riêng: full201/200/1; DOC/VBA workflow2/0 skip; PG29/0 skip. Lượt audit này không chạy lại chúng và không suy suite xanh là hoàn thành toàn Master. Những hardening/corpus tests native còn có thể bổ sung độc lập không thay được bước OCR đang thiếu quyền.
