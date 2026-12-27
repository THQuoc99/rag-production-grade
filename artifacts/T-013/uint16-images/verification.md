# T-013 · PNG/TIFF grayscale unsigned16

26/12/2026. Chỉ dữ liệu giả và runtime Q-026 được duyệt, không package/model/skill/lockfile mới. Đây là tự code/security review, chưa độc lập/CI/production. Không Git tại project root; fingerprint chỉ có phạm vi.

## Hành vi đã triển khai

PNG/TIFF một kênh unsigned16 được đọc theo byte order thực, xoay EXIF, xử lý photometric rồi quy đổi sang8bit bằng `(sample + 128) // 257`. WhiteIsZero dùng `65535 - sample` trước quy đổi. Không lấy byte thấp, clip mọi giá trị lớn hơn255 hoặc tự stretch tương phản theo nội dung ảnh. Original giữ byte/hash. I/signed32/F vẫn bị từ chối trước transform. TIFF có custom range/transfer/gray-response không được đoán.

Mỗi nguồn giữ pixel_normalization có profile uint16-full-range-v1, source_mode (mode decoder trước transform, không mô tả byte order toàn file) và photometric. Trường chỉ hợp lệ trên image_region/docx_image_region, không native/PDF region. Reader ảnh dùng v3 khi có nguồn16bit, ảnh8bit giữ v2. DOCX giữ picture profile/reader hiện có, thêm normalization vào source/cache key, preview giải lại original để so metadata. Quality có WARNING image_bit_depth_normalized cùng OCR chưa xác minh; không tự duyệt vì có metadata.

Pillow13.0.0 được duyệt thiếu OPEN_INFO cho MM/WhiteIsZero/unsigned16/FillOrder1; red-be-white.log tái hiện invalid_image. Adapter thêm một entry process-local trong bounded child, kiểm version và hai entry nền đã biết, giữ RLock, khôi phục finally kể cả lỗi; không sửa wheel/file cài, input header hoặc config lâu dài. Nếu version/table khác thì không tự thêm/ghi đè mapping. Codec vẫn là decoder uint16 có sẵn, không viết TIFF parser mới. Kiến trúc yêu cầu chỉ gọi decoder trong child; adapter không được xem là bảo đảm cho caller Pillow tùy ý ngoài hợp đồng đó.

Nguồn chuẩn: [TIFF6.0](https://www.itu.int/itudoc/itu-t/com16/tiff-fx/docs/tiff6.pdf), PhotometricInterpretation0 là white-is-zero; [Pillow modes](https://pillow.readthedocs.io/en/stable/handbook/concepts.html) mô tả các mode unsigned16. Hành vi đúng bản13 được đối chiếu source trong .venv và fixture thực, không suy từ version stable website. P9 tái dùng Pillow/NumPy/Q-026, không cần candidate/dependency mới. P17 ghi adapter nội bộ, schema additive và khóa model/skill giữ nguyên.

## Kiểm chứng thực

- red.log: unsigned16 PNG/little-endian TIFF/big-endian TIFF đều unsupported_image_mode trước sửa.
- red-be-white.log: raw big-endian WhiteIsZero bị decoder pin từ chối trước compatibility entry; không nới kỳ vọng hoặc đổi fixture sang little endian để làm xanh.
- `python -m scripts.check_uint16_images`: **31/31,0skip,11.261s**, green.log/result.json. 28unit và3integration: PNG16, TIFF MM/WhiteIsZero hai frame, PNG16 nhúng DOCX. Actual Q-026 OCR child→canonical→quality/needs_review→approval→index→reader search/citation, ASGI/SQLite tạm/in-memory store. Preview standalone so byte với gray8 gốc trước nhân257, original16 giữ nguyên, metadata còn trong citation; cross-tenant preview bị chặn. DOCX preview metadata mismatch trả503.
- Unit có gradient0/257/32768/65535, raw/LZW/deflate/PackBits, EXIF6 PNG và TIFF, frame độc lập, pixel limits trước transform, custom-transfer/signed rejection, source schema và khôi phục codec table sau thành công/lỗi/unknown version. Payload8bit không thêm normalization.
- base-no-pillow-probe.py: subprocess giả lập Pillow vắng bằng import hook, **5test/5skip,0error** trong1.089s; không uninstall gói, không là inference hoặc toàn base-install. Guard của helper chạy trước optional import.
- Canonical/Documents OpenAPI xuất lại từ model runtime, SourceLocator web thêm kiểu optional/nullable; không migration SQL hoặc đổi API1. Full/checks ghi riêng, không lấy31targeted làm full regression.

## Giới hạn

Không claim mọi TIFF/PNG16 multichannel, signed/float/HDR, transfer/color profile/custom sample-range đều hỗ trợ; chưa xác định phải fail closed. Chuyển16→8 mất mức xám thấp, cần so original khi chữ/số mờ. Chưa corpus doanh nghiệp, benchmark16bit/holdout/SLO/peak-memory mới; fixture nhân257 không mô phỏng mọi scanner thật. Không VLM, không chữa thiếu alphabet Việt của Q-026. Q-030/Q-029 chưa duyệt; T-013/Master còn mở. Không chứng nhận production/AV/OS sandbox/independent review từ suite xanh.

## Checkpoint cuối

Full `python -m unittest discover -s tests -v` với converter pin Q-028: **262test,261pass/1skip PostgreSQL DSN,0fail/0error,196.609s,exit0**. full-suite.log/full-result.json. Snapshot13file gồm app/test/TS khớp sau chạy, không app change sau kiểm. Model/manifest/dependency8file so checkpoint trước giữ hash; git status128, không Git. Docker listing sau full không còn doc-convert container. Ruff/Black/TypeScript/pip/schema/check_repo/vibe/skills/plan đạt, checks.log giữ lệnh/kết quả. Không browser build/E2E mới cho warning generic, không PG/S3 mới/CI/production hoặc độc lập. Self review ở review.md; dependency/frontier audit ở frontier-audit.md.
