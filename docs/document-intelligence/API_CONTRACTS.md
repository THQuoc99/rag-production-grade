# API contracts và dữ liệu

T-012 picture dev: GET `/v1/documents/{doc}/versions/{rev}/sources/{source_id}/image-frames/{frame}` dùng canonical block để chọn đúng original/derived DOCX package. Manager đúng tenant/KB, frame phải khớp source; kiểm bytes/hash/declared asset và quyền lại sau render, ghi file audit rồi trả PNG private/no-store/nosniff. Không nhận package path/URL từ request. Nguồn là `docx_image_region` với picture transform/profile và package locator, không phải trang Word. [ADR-014](../decisions/ADR-014-docx-picture-sources.md).

Checkpoint T-013: mặc định vẫn native-only. Dev factory/store/DB injection + tenant review mới thêm PNG/JPG/JPEG/TIF/TIFF/WEBP vào capabilities (`ocr_development_only=true`). Worker PDF hybrid phải được cấu hình dev riêng, không suy từ request người dùng. Upload UI theo capabilities thay vì regex bốn đuôi cố định; phải duyệt OCR trước index. Không mở thêm API1.

GET `/v1/documents/{doc}/versions/{rev}/image-frames/{frame}` (frame1–8) và `/pdf-pages/{page}` (page1–300) chỉ có tác dụng trong dev opt-in: quản lý đúng tenant/KB, xác minh source SHA, render child rồi kiểm lại quyền trước response PNG private/no-store/nosniff. Reader và tenant khác không lấy được preview rà soát. Canonical optional `image_region`/`pdf_region` lưu kích thước, polygon finite, coordinate_space và provenance/model hash; PDF giữ affine transform thật. Schema được xuất lại từ runtime. [Evidence](../../artifacts/T-013/image-workflow/verification.md).

Giữ host/DB API1 riêng, /v1 theo ADR-001. Host Documents dùng cookie Secure/HttpOnly/SameSiteStrict, ghi cần X-CSRF-Token. Không nhận tenant/object_key tùy ý. Schema lỗi hiện hành {"error":"code"}, job có error_info hướng xử lý.

## Baseline và T-008

| Capability | Route | Quyền và nguồn |
|---|---|---|
| Upload/revision | POST /v1/kbs/{kb}/documents; POST /v1/documents/{doc}/versions | IT quản lý đúng KB, multipart file+metadata, Idempotency-Key,202 sau durable job |
| Job | GET /v1/jobs/{job} | IT đúng KB; state/attempts/error/report thật, chưa có stage ETA/phần trăm |
| Capabilities T-008 | GET /v1/document-capabilities | Có phiên, trả đúng4formats/MIME/limits và canonical_schema khi migration đã cài |
| Canonical T-008 | GET /v1/documents/{doc}/versions/{rev}/canonical?cursor=0&limit=10 | IT đúng tenant/KB, snapshot versioned, block_count/next_cursor; snapshot thiếu404, không backfill giả |
| Original/preview/source | GET /v1/documents/{doc}/versions/{rev}/file, preview/sources, assets/{asset_id}/file | IT đúng scope; original route giữ nguyên; source trả asset_id; asset route chỉ mở original/derived canonical-declared và recheck scope/SHA; không signed URL public |
| Search/citation | POST /v1/search; GET /v1/citations/{chunk}?as_of=... | Thành viên hiện hành, date không cấp quyền mới |
| Public | POST chat, GET citations dưới /v1/public/{site} | Chỉ publication/site/validity hiện hành, không file/canonical raw |

Các endpoint retry/reprocess/cancel/review/correction/suspend/page-region/chunk operations trong Master25 thuộc phase sau. Không tạo endpoint trả OK giả hoặc trùng tên API1.

## Canonical schema1.0

Pydantic trong app/ingest/canonical.py. DOCX OMML block dùng block_type=math; source locator lưu path và projection profile omml-linear-v1. Đây là biểu diễn tuyến tính có giới hạn, không phải layout render hoặc phép tính.

Không có bbox khi không biết. Không có quality score hoặc approval giả. Loại/page/line/table/row/columns phải phù hợp source format, ID duy nhất và reading order liên tục. Char limit1M, max3000blocks. JSON Schema được sinh trực tiếp từ model, không tự viết lệch contract.

## Storage

canonical_documents(...) lưu snapshot machine. `document_assets` lưu metadata/opaque object key cho derived DOCX, FK cascade, owner migration add-only; worker insert/select/delete, API select qua RLS gắn version có original object. Key không trả qua canonical/source API. Asset route kiểm scope/quyền/SHA; purge xóa derived object, sweeper chỉ nhận prefix do app sinh.

Owner chạy python -m app.db.canonical trên Documents riêng. Migration formats/additive assets chạy idempotent; không tự migrate lúc API startup. Main API1 OpenAPI giữ nguyên. Asset route thuộc Documents service.

## Mở rộng T-009 theo Q-022

[Hợp đồng TXT/Markdown và migration](../native-text.md), [ADR-006](../decisions/ADR-006-native-text.md). Metadata text_encoding optional; capability text_encodings chỉ công bố đủ sau owner migration native_text. Canonical thêm text_encoding nullable và enum block mới, envelope1.0 giữ nguyên. Code mới đọc snapshot cũ, binary strict cũ không được bảo đảm đọc snapshot mới. UI/worker/API nâng cùng bản; original bytes/offset nguồn cũ không viết lại.

## Quality T-010 · Q-024

GET /v1/documents/{doc}/versions/{rev}/quality-report?cursor=0&limit=50: IT quản lý đúng KB, snapshot identity/SHA phải khớp, nguồn cùng revision. Trả issue_id/revision_id/version/block/source/severity/evidence/action/retry/resolution, checks/unverified_checks, issue_count/next_cursor và review_decision. Cursor0–30000, limit1–100, query lạ422; missingcanonical404/integrity503, quyền403/404/401. Không sửa snapshot/index hoặc gọi OCR/VLM trong HTTP. Đây là báo cáo/rules, chưa phải workflow approval/gate retrieval của T-011.



## Pixel normalization · unsigned16

SourceLocation thêm optional/nullable pixel_normalization chỉ cho image_region/docx_image_region: profile=uint16-full-range-v1, source_mode thuộc I;16/I;16L/I;16B (mode decoder), photometric thuộc black-is-zero/white-is-zero. Không nhận arbitrary range hoặc auto profile. PNG/TIFF16 dùng full0..65535→0..255 có rounding, original/hash giữ nguyên. Image OCR16 dùng reader-v3,8bit giữ v2; DOCX lưu metadata cùng picture source, source preview kiểm rederived metadata. Quality thêm WARNING image_bit_depth_normalized, vẫn needs_review; metadata tiếp tục qua approved chunks/citation. Pixel metadata không được gán native/PDF region. Canonical/OpenAPI export từ runtime, không SQL migration; [proof](../../artifacts/T-013/uint16-images/verification.md).
