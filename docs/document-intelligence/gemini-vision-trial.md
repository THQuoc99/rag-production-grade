# VLM hai backend · thử Gemini

**Checkpoint mới nhất 28/12:** Đã có nhánh worker→canonical→UI review→approved index cho ảnh PNG/JPEG một frame, opt-in infrastructure thử nghiệm + tenant allowlist, giữ OCR. Browser thật/Gemini thật đã chạy trên ảnh giả. Các mô tả “chưa nối worker/UI” bên dưới là lịch sử checkpoint CLI. Xem [phạm vi, kiểm chứng và giới hạn hiện hành](T-014-image-review.md).

## Nhiều key dự phòng · Q-037

Người dùng đã giao hỗ trợ key hết hạn thì đổi key ngày 28/12/2026. Có thể đặt danh sách CSV trong `.env`:

```dotenv
RAG_GEMINI_API_KEYS=key_thu_nhat,key_thu_hai,key_thu_ba
```

Hoặc JSON array trong một chuỗi dotenv: `RAG_GEMINI_API_KEYS='["key_thu_nhat","key_thu_hai"]'`. Danh sách có giá trị sẽ được ưu tiên hơn `RAG_GEMINI_API_KEY` cũ; biến số ít vẫn hoạt động khi không cấu hình danh sách. Tối đa 16 mục, loại trùng và giữ thứ tự. Key có khoảng trắng hoặc danh sách lỗi bị chặn, không in giá trị ra lỗi.

Chỉ chuyển khi HTTP 401, hoặc HTTP 400/403 có reason cấu trúc `API_KEY_INVALID`/`API_KEY_EXPIRED`. Tối đa một lần mỗi key khác nhau trong một lượt; tất cả bị từ chối thì trả `gemini_keys_exhausted`, không tạo draft. Thành công sẽ ưu tiên key đó trong các lần gọi tiếp theo của cùng adapter; CLI mới khởi động lại từ đầu danh sách. Chưa có lưu trạng thái/chia sẻ giữa process và adapter không dùng đồng thời nhiều thread.

Không đổi key cho lỗi nội dung/safety, output sai, network/timeout, model, quyền thông thường, 5xx hay 429. [Quota áp dụng theo project](https://aistudio.google.com/docs/rate-limits), nên nhiều key cùng project không tăng quota. Không tự chuyển project để vượt giới hạn. Timeout HTTP vẫn theo từng thao tác của mỗi request; chưa có deadline chung cho toàn danh sách. Không retry lại cùng key trong một lượt. Các mô tả “một request/không retry” bên dưới là checkpoint trước Q-037; nay mỗi lượt tối đa số key khác nhau đã cấu hình.

## Quyết định P25 · 28/12/2026

Người dùng cho phép VLM API bên ngoài, ưu tiên thử Gemini; vẫn giữ local. Quyết định này mở rộng Q-025 cho thử nghiệm VLM, không cho phép gửi tự động tài liệu doanh nghiệp. Tiếp tục T-014 hiện có; không tạo task trùng. OCR vẫn dùng nhánh riêng. Model mô tả ảnh không thay OCR và không tự xác nhận số liệu.

Adapter `app/providers/gemini_vision.py` dùng REST chính thức qua httpx đã có. Không thêm SDK, dependency, skill hay lockfile (đối chiếu P17). So với SDK Google, REST giảm phụ thuộc cho một endpoint nhưng repo tự chịu trách nhiệm cập nhật hợp đồng và xử lý lỗi. Local giữ quyền riêng tư nhưng vẫn bị giới hạn RAM và chất lượng đã ghi nhận; Gemini giảm tải inference tại máy, đổi lại có độ trễ mạng, chi phí và gửi nội dung ảnh ra nhà cung cấp.

Nguồn đã đối chiếu: [GenerateContent REST](https://aistudio.google.com/api-reference/generate-content/generate-content), [cấu hình và response](https://aistudio.google.com/api-reference/generate-content), [image understanding](https://aistudio.google.com/docs/image-understanding). Không pin tên model chưa xác nhận truy cập; người vận hành chọn model hỗ trợ ảnh/JSON trong tài khoản. Chưa xác minh quota, giá, chính sách lưu dữ liệu theo tài khoản hoặc chất lượng thật. Chưa đủ điều kiện production.

## Thử tại máy

Trong `.env` cục bộ đã được Git bỏ qua, đặt các biến sau; không đưa key vào chat, frontend hoặc commit:

```dotenv
RAG_VLM_BACKEND=gemini
RAG_VLM_MODEL=<model ID được tài khoản cho phép>
RAG_GEMINI_API_KEY=<API key cục bộ>
```

Từ project root chạy bằng CMD hoặc PowerShell:

```text
.venv\Scripts\python.exe -m scripts.describe_image "D:\cun\OCR_Gate_Testset_27\inputs\01_no_text\N01_product.jpg" --synthetic --provider gemini --allow-external
```

Chỉ dùng dữ liệu giả được phép gửi ra ngoài. `--allow-external` xác nhận rõ cho lượt gọi; không có cờ sẽ chặn trước mạng. Mỗi lượt tối đa một request, không retry/fallback tự động. Chọn local bằng `--provider local`; harness local giữ kiểm hash, admission và kill budget hiện có. Có thể gọi harness cũ trực tiếp khi cần cờ image token/CPU projector.

Chỉ nhận PNG/JPEG tối đa 6 MiB, endpoint HTTPS cố định, không redirect/proxy môi trường/URL ảnh hoặc tools. Key đặt trong header, lỗi trả mã chung, không lưu raw response. Giới hạn output nhận 1 MiB; timeout HTTP 45 giây cho từng thao tác mạng, chưa là deadline toàn lượt. Kiểm magic định dạng là kiểm transport, chưa thay full image decode ở pipeline.

Kết quả JSON chứa provider/model/hash, mô tả, quan sát và điều chưa chắc chắn. Luôn `needs_review`, `verified=false`. Safety block, output bị cắt/sai schema, HTTP lỗi hoặc thiếu cấu hình không tạo bản nháp. Hash hiện tham chiếu tệp ảnh độc lập; khi nối PDF phải gắn thêm nguồn trang/vùng, không dùng hash ảnh làm hash PDF.

## Bằng chứng và bước còn lại

Unit dùng MockTransport và giả lập subprocess để kiểm lựa chọn backend, chặn gửi ngoài, hợp đồng JSON, giới hạn, lỗi HTTP, không lộ key và không fallback. Không gọi Gemini thật trong kiểm thử; không có bằng chứng chất lượng hoặc chi phí thật.

CLI/adapter này là bước thử độc lập T-014, chưa nối worker, chính sách tenant/space, hàng đợi vùng PDF, lưu revision hoặc UI review nội dung VLM. Bước nhỏ nhất tiếp theo: cấu hình model/key cục bộ, thử đúng ảnh giả trên, đối chiếu mô tả với ảnh gốc rồi mới tích hợp pipeline. Việc index vẫn phải qua review, không tự mở khóa `visual_processing_pending`.
