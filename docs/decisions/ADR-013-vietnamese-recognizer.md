# ADR-013 · Gỡ giới hạn bảng ký tự OCR tiếng Việt

**Q-030 đã CHỐT:** người dùng “Chỉ duyệt Q-030”; đúng2file dưới đây cho dev/benchmark dữ liệu giả. Q-029 chưa được duyệt. Các đoạn đề xuất/chưa tải bên dưới là thẩm định trước triển khai; kết quả thực ghi checkpoint riêng.

26/12/2026 · **Đề xuất Q-030, chưa tải/chạy weights mới**. Đây là thay đổi model ngoài đúng ba model Q-026, không tự suy quyền từ việc đã duyệt OCR hoặc VLM.

## Điểm chặn đã chứng minh

Metadata `character` trong model Latin hiện tại (SHA `b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a`) thiếu ệ/ồ/ề/ế/ọ và các tổ hợp NFD tương ứng. RapidOCR dùng trực tiếp `metadata['character'].splitlines()` làm CTC dictionary. Vì vậy decoder không thể phát ra đầy đủ các chữ này; không thể sửa bằng upscale, tăng thread hoặc thêm chữ vào dict mà không có đầu ra weights tương ứng. [Kiểm tra thực](../../artifacts/T-013/image-workflow/recognition-alphabet.json), [benchmark mẫu](../../artifacts/T-013/image-workflow/synthetic-benchmark.json): 5/37 ký tự Việt sai. Không đóng T-013 khi còn giới hạn này.

Nguồn upstream có [issue thiếu ký tự Việt trong Latin](https://github.com/PaddlePaddle/PaddleOCR/issues/16339); thông tin “hỗ trợ Vietnamese” trong danh sách ngôn ngữ không thay được kiểm tra đúng weights/dictionary đã pin.

## Đề xuất cụ thể

Thử thêm recognizer cộng đồng **dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588**, chỉ ONNX CPU với runtime đã cài, giữ detector/classifier và model Latin cũ để so sánh. Không dùng binary RKNN, toolkit, script bên ngoài hoặc cài thêm Python package.

Repo revision `6bf8e49a3e20eefc3b1f719b49038d22cba57706`; [manifest URL/byte/SHA](../../artifacts/T-013/recognizer-review/proposal.json). Đúng hai file, tổng8,071,024byte (khoảng7.70MiB):

| File | Byte | SHA256 |
|---|---:|---|
| ppocrv5_vi_rec.onnx | 8,068,048 | 7b024adc9b764447ed81704bf845c84ceb493bdf69b2f0053af2d29c184b84a3 |
| vi_dict.txt | 2,976 | 0081e7f08724242c40ca7be750260c158c2431a120db5f7e1bdff8a5afaba76d |

Dictionary là văn bản đã đọc phục vụ thẩm định, có926 dòng và không thiếu nhóm U+1EA0–U+1EF9 cùng các nguyên âm đặc trưng đã kiểm. Weights chưa tải hoặc import; SHA weights mới lấy registry, chưa kiểm từ byte. Chưa chứng minh dictionary/ONNX metadata/output928 khớp thực hoặc accuracy. Phải kiểm sau tải trước gắn adapter; ngăn downloader tự chọn dict/model khác khi metadata thiếu, pin cả dict/hash, không sửa trực tiếp .venv.

Nguồn: [model card chính chủ tác giả](https://huggingface.co/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588). Card/README khai báo Apache-2.0; không có LICENSE độc lập trong danh sách file. Card nói huấn luyện ảnh chữ tổng hợp, các nguồn chữ/font có giấy phép riêng, gồm Wikipedia CC BY-SA4.0. Chưa có review pháp lý/training provenance độc lập, chỉ đề xuất dữ liệu giả/dev; không clearance thương mại/production. Không lấy số accuracy tự báo của tác giả làm kết quả dự án.

## Phương án và đánh đổi

**Khuyến nghị thử hai file trên trong child cô lập với dữ liệu giả.** Giữ stack CPU và footprint nhỏ; kiểm chữ Việt, số tiền/ngày/mã định danh, English, crop rộng/hẹp và nguồn/toạ độ. Card tự ghi nhận digit accuracy có thể kém model stock; cần benchmark song song, không tự kích hoạt profile vì một câu mẫu xanh.

Đã loại `meomeo163/PP-OCRv5-vi-latin-rec-v4` khỏi đề xuất doanh nghiệp: metadata repo là CC-BY-NC4.0 và không có ONNX trong inventory đã đọc. VietOCR/Torch/PaddleOCR-VL là các hướng khác, nhưng cần stack/memory/thẩm định lớn hơn, không nằm trong Q-030. Tự training recognizer đầy đủ ký tự cần dataset, giấy phép và ngân sách riêng; chưa thực hiện.

Nếu chưa duyệt, giữ Latin profile chỉ dev với mandatory review và ghi không đáp ứng đủ tiếng Việt; không thay ký tự bằng suy đoán/ngôn ngữ hoặc xóa dấu để làm benchmark xanh. Q-029 VLM là quyết định khác cho T-014, không dùng làm lý do bỏ qua lỗi OCR nền tảng của T-013.

## Kết quả triển khai Q-030

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.
