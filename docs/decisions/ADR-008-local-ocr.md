# ADR-008 · Đề xuất OCR nhẹ chạy local

25/12/2026 · T-013 · Q-025 đã chốt máy hiện tại; **Q-026 đã duyệt đúng 19 wheel và 3 model, chỉ phát triển/benchmark cô lập**.

Người dùng đã chốt Q-026 bằng câu trả lời trực tiếp; giữ cảnh báo và các điều kiện dưới đây. Lượt cài/kiểm thật được ghi tại artifacts/T-013/runtime; các mô tả chưa cài trong proposal bên dưới là lịch sử trước quyết định. Không suy quyền production hoặc Q-027.

## Chọn và đánh đổi

Đề xuất RapidOCR3.10.1 + ONNX Runtime CPU1.32.0, PDFium qua pypdfium2 5.16.0 và Pillow13.0.0 cho image decoding. Chọn PP-OCRv5 mobile detection + Latin recognition và bộ nhận hướng v2.0 theo registry đóng gói RapidOCR3.10.1. Latin phục vụ tiếng Việt/Anh; chất lượng thực phải đo, chưa cam kết CER/WER. Giữ GPU4GiB cho VLM sau, không nạp OCR/VLM đồng thời. Không cài Torch/Paddle/GPU CUDA từ đề xuất này.

Nguồn đã khảo sát: [RapidOCR](https://github.com/RapidAI/RapidOCR), [hướng dẫn PP-OCRv5](https://rapidai.github.io/RapidOCRDocs/main/en/install_usage/rapidocr/how_to_use_ppocrv5/), [PyPI](https://pypi.org/project/rapidocr/3.10.1/), [ONNX Runtime](https://pypi.org/project/onnxruntime/1.32.0/), [PDFium wrapper](https://pypi.org/project/pypdfium2/5.16.0/). RapidOCR mới được duy trì; không dùng nhánh rapidocr-onnxruntime cũ. Tesseract CLI là phương án khác, nhẹ nhưng Windows dùng binary đóng gói bên thứ ba và phải kiểm riêng; độ chính xác tài liệu phức tạp cần benchmark. PaddleOCR-VL/Qwen3-VL là ứng viên phần visual, chưa được đề xuất cài trong Q-026.

## Tập artifact cụ thể

- [ocr-resolve.json](../../artifacts/document-intelligence/20261225/ocr-resolve.json): pip **dry-run, only-binary**, chính xác19wheel dự kiến cài với URL/version/hash. Tổng119,292,907byte (~114MiB) compressed; chưa cài vào .venv. Cache wheel RapidOCR có model kèm gói, chỉ đọc như archive, chưa import/chạy inference.
- [ocr-static-review.json](../../artifacts/document-intelligence/20261225/ocr-static-review.json): SHA256 của19wheel khớp registry; metadata/advisories và toàn văn notices/license theo encoding rõ; source loader/downloader/ONNX adapter/config đã giữ để đối chiếu. pypdfium có37notice, tqdm dùng tên LICENCE. Đây không thay kiểm CVE toàn native dependency hoặc review pháp lý phân phối.
- [ocr-model-proposal.json](../../artifacts/document-intelligence/20261225/ocr-model-proposal.json): đúng3URL/registrySHA256 trong release v3.10.0 của RapidAI. Model Latin/detection chưa tải riêng; chỉ được tải khi duyệt và phải so hash trước dùng. Không dùng tên model latest/master để bỏ khóa phiên bản.
- RapidOCR/model registry Apache2, ONNX MIT; OpenCV/NumPy/PDFium/Shapely và dependency có thirdparty notices riêng. GEOS LGPL2.1, tqdm MPL2/MIT và FFmpeg nếu có phải giữ đầy đủ nghĩa vụ phân phối. Chưa đóng gói phát hành ứng dụng.

## Advisory và giới hạn bắt buộc

Pillow13 có GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940, metadata chưa có fixed_in. Điều kiện được mô tả là ImageMath chia/modulo mode I; đã đọc advisory, **không chạy PoC**. RapidOCR loader được đọc có Image/ImageOps, không dùng ImageMath, nhưng nó nhận cả URL/path/pointer. Vì vậy **không phơi loader tổng quát ra API**.

Đề xuất chấp nhận dependency cho phát triển/benchmark có điều kiện: decoder riêng kiểm format/kích thước/frame/bomb, từ chối signed mode I, không import/gọi ImageMath; OCR chỉ nhận ndarray uint8 BGR do service kiểm soát. Không nhận URL/path/memory address từ người dùng. Chỉ model_path được khóa hash, không tự tải model/font lúc xử lý request. Decode/render/inference phải chạy worker có giới hạn thời gian/tài nguyên và không có đường gửi dữ liệu ra mạng; rollout thật chờ hardening T-017. Nếu phát hiện callpath chạm advisory hoặc engine không tương thích, dừng activation và báo lỗi có mã; không ép dùng để làm benchmark xanh.

Phương án thận trọng hơn là chờ bản Pillow sửa advisory rồi chọn lại stack. Đánh đổi: phần ảnh/OCR bị chậm; phần DOCX/native/review độc lập vẫn tiếp tục. Không suy user chấp nhận advisory chỉ vì đã chọn máy local.

## Ngân sách và kiểm chứng

Khởi đầu1job/engine, CPU intra2/inter1, disable arena nếu hợp engine, giới hạn cạnh ảnh/megapixel và batch recognition; chỉ OCR region thiếu chữ/native thấp, cache theo originalSHA/region/transform/modelhash. Lazyload và unload sau idle/budget; đo RSS/VRAM/thời gian thật, không dùng thông số quảng cáo để báo hiệu năng. RAM trống đo lại ~0.47GiB dù disk đã trống, nên admission/backpressure có mã lý do bắt buộc. Bounded budgets sẽ hiệu chỉnh theo benchmark, không giả định cài gói là chạy ổn.

Phải có actual Vietnamese/English image/scanned/mixed PDF, corrupt/bombs/EXIF/TIFF/frame limits, bbox/source refs, no redundant OCR, offline/timeout/OOM/retry. Adapter hoặc mock không là bằng chứng engine thật. Chưa cài, chưa benchmark, chưa bổ sung vào capability hoặc config production.
