# Shared image processing

## Q-030 · recognizer Việt dev

**Hiện hành 27/12/2026:** Q-029 đã CHỐT; đúng3artifact VLM ADR-012 đã cài local cho dev và CLI probe đạt. Synthetic inference chưa có output do giới hạn bộ nhớ/admission; chưa tích hợp VLM vào worker. [Evidence](../../artifacts/T-014/local-runtime/verification.md). Các đoạn “chờ Q-029” bên dưới là lịch sử.

Q-030 đã duyệt riêng và hoàn tất đúng2file model/dictionary ADR-013. Worker dev chọn ocr_profile="vi", kiểm hash/shape/CTC928 và giữ dictionary926entry đúng thứ tự kể cả64entry trùng; provenance ghi4hash thực (detector/classifier/recognizer/dict). Benchmark16ảnh Việt1/300 lỗi so Latin50/300; chưa là corpus doanh nghiệp. PNG/PDF/DOCX actual review/index/citation đã kiểm. [Evidence](../../artifacts/T-013/vietnamese-runtime/verification.md). Các đoạn “chưa duyệt Q-030” bên dưới là lịch sử.

## Unsigned16 grayscale · dev opt-in

PNG/TIFF một kênh unsigned16 được decode đúng byte order, EXIF và WhiteIsZero/BlackIsZero, rồi quy đổi cố định0..65535 sang0..255 với rounding. Source lưu pixel_normalization (profile/source_mode/photometric), original không đổi; quality cảnh báo mất mức xám thấp và yêu cầu so original. Ảnh16bit dùng image-ocr-v3, ảnh8bit giữ v2. TIFF nhiều frame và PNG16 nhúng DOCX đi chung decoder/OCR/source; preview DOCX kiểm metadata normalization lại. Targeted31/31,0skip qua API→review→index/citation. [Bằng chứng, chuẩn TIFF và giới hạn](../../artifacts/T-013/uint16-images/verification.md).

Pillow13 compatibility entry chỉ process-local trong child, khóa và khôi phục finally, kiểm version/table trước dùng. Signed/float/custom transfer chưa hỗ trợ bị từ chối, không auto stretch/range guessing. Chưa là corpus scanner/SLO hoặc giải thiếu alphabet Việt; Q-030/Q-029 vẫn chưa duyệt. Mô tả decoder8bit và các checkpoint trước ở dưới vẫn giữ lịch sử.

T-013 hiện có decoder PNG/JPEG/TIFF nhiều frame/WEBP và RapidOCR CPU thật qua child giới hạn 1 GiB/30 CPU giây/40 giây tường. Model/version/hash cố định theo Q-026; cạnh dài detector giới hạn 1600 để tránh bộ resize mặc định phóng ảnh ngang quá lớn. Canonical có image_region, tọa độ sau EXIF, polygon thật, engine score và ba model hash. Tệp gốc giữ nguyên, preview PNG chuẩn hóa có kiểm quyền quản lý và kiểm lại quyền sau render.

Upload ảnh chỉ bật khi factory nhận rõ `ocr_development=True` cùng DB/store được truyền vào và tenant đã bật review. Worker thử PDF cần cờ riêng cùng tên. Không có env bật production tự động; mặc định vẫn bốn format native. Luồng thử upload→OCR→quality→mandatory review→approval→index→reader search/citation đã kiểm; bản lỗi không thay bản đang phục vụ, cross-tenant/reader/revoke bị chặn ở preview. [Bằng chứng](../../artifacts/T-013/image-workflow/verification.md).

OCR tiếng Việt mẫu vẫn sai 5/37 ký tự (CER 13.51%), không phải benchmark doanh nghiệp hoặc nghiệm thu. Canonical có cảnh báo OCR chưa xác minh; không coi engine score là accuracy. Ảnh nhúng DOCX cơ bản đã có ở T-012, gồm unsigned16 mới; VLM/classification/reconstruction và cache/admission/OS sandbox còn ở T-014/016/017. Q-029/ADR-012 mới là đề xuất VLM, chưa được cài.

```mermaid
flowchart TD
 A[Standalone/embedded image] --> D[Decode với pixel/frame/expansion limits]
 D --> R[Orientation và quality]
 R --> C{Loại vùng và độ chắc chắn}
 C --> T[Text/document/table → OCR và table parser]
 C --> V[Chart/diagram/screenshot → OCR và VLM vùng]
 C --> U[Unknown → Needs review]
 C --> S[Decorative xác minh → Exclude có audit]
 T --> J[Structured visual block]
 V --> J
 U --> J
 J --> Q[Quality và approval trước index]
```

Sơ đồ là đích đầy đủ; nhánh OCR standalone/PDF đã có ở chế độ dev, các nhánh classification/VLM chưa hoàn tất. Dùng worker/DB hiện có, không tạo microservice chỉ để khớp sơ đồ.

Phải giữ original asset, caption/OCR text/description/facts/uncertainties tách biệt, provenance model/engine/config, refs và bbox chỉ khi engine cung cấp đáng tin. TIFF mỗi frame có địa chỉ riêng. Cache theo tenant/source hash/region/engine/config. Không dùng VLM tự báo confidence làm quyết định duy nhất hoặc bịa số biểu đồ. Không tự tải remote Markdown images.

Cần duyệt decoder/image preprocessing/model, kiểm licensing/CVE/VRAM/disk và dataset. GPU4GiB/RAM hiện tại chưa đủ bằng chứng chạy ứng viên mục31. External AI mặc định không được phép, không fallback âm thầm. Nghiệm thu decode bombs, max dimensions, multiframe, region source, OCR tiếng Việt và visual facts grounding trước expose.
