# ADR-012 · Đề xuất VLM cục bộ cho T-014

**Q-029 đã CHỐT ngày26/12/2026:** người dùng duyệt đúng3artifact dưới đây, chỉ dev/benchmark cô lập bằng dữ liệu giả. Không thêm Python package hoặc thay model; dừng inference nếu vượt ngân sách. Các đoạn “đề xuất/chưa duyệt” bên dưới giữ lịch sử trước triển khai; kết quả thực tại artifacts/T-014/local-runtime.

Trạng thái lịch sử trước Q-029: **Đề xuất, khi đó chưa chốt**. Q-026 chỉ cho phép nhóm OCR 19 wheel/3 model, không bao gồm VLM. Quyết định hiện hành là dòng CHỐT ở đầu và [bằng chứng runtime](../../artifacts/T-014/local-runtime/verification.md).

T-013 đã có OCR thực và nguồn ảnh/PDF; biểu đồ, sơ đồ, quan hệ trực quan và reconstruction của T-014 cần engine khác. Máy hiện tại có RTX 3050 Ti Laptop 4 GiB, snapshot khoảng 3977 MiB VRAM trống; RAM khoảng 0.8 GiB trống khi nghỉ kiểm thử. Không suy từ dung lượng model là chạy vừa hoặc đạt chất lượng.

Đề xuất thử **llama.cpp b13718 Windows x64 Vulkan**, **Qwen3-VL-2B-Instruct Q4_K_M** và **vision projector F16** chính chủ. Tổng ba artifact 1,957,996,718 byte, khoảng 1.82 GiB tải, chưa gồm giải nén/KV/scratch. Dùng bản chạy riêng trong repo, không thêm Python package, không thay lockfile/skill hiện có. Đây là bản llama.cpp prerelease, chỉ dữ liệu giả và benchmark phát triển; chưa có security/production clearance.

## Manifest cụ thể

URL cố định theo revision, số byte và SHA256 registry nằm trong [proposal.json](../../artifacts/T-014/runtime-review/proposal.json). Đây là metadata registry, chưa là SHA tự kiểm từ byte tải về.

| Artifact | Byte | SHA256 |
|---|---:|---|
| llama-b13718-bin-win-vulkan-x64.zip | 31,191,918 | 5d23e70dfc05201518b05ec7d5b3f475c8a068febf9faf86e79d6d717597f5af |
| Qwen3VL-2B-Instruct-Q4_K_M.gguf | 1,107,409,952 | 089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae |
| mmproj-Qwen3VL-2B-Instruct-F16.gguf | 819,394,848 | c3d5afbef5287953acd57b4043d2269456e5761a4eaccb3b71b062996970aea5 |

Model revision `52d6c8ffea26cc873ac5ad116f8631268d7eb503`, card khai báo Apache-2.0. llama.cpp dùng MIT; cần lưu/đọc notices đi kèm ZIP sau khi được tải, kiểm manifest ZIP, hash, binary version/backend và advisory/callpath trước chạy. Không coi giấy phép ở card hoặc attestation registry là kiểm định toàn bộ dependency.

Nguồn chính thức: [Qwen model](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF), [release b13718](https://github.com/ggml-org/llama.cpp/releases/tag/b13718), [llama.cpp](https://github.com/ggml-org/llama.cpp). Snapshot registry giữ tại artifacts/T-014/runtime-review/. `/releases/latest` hiện trỏ v1.2.0 với một asset, không phải nhóm Windows Vulkan; đã đối chiếu danh sách release và chọn bản cụ thể có đúng asset, không tải theo tên latest.

## Đánh đổi và cách thử khi được duyệt

- Khuyến nghị: projector F16 giữ độ trung thực ảnh hơn phương án lượng tử hóa projector ngay từ đầu; đổi lại dùng thêm khoảng 374 MB so với Q8. Giới hạn context 2048, một crop/một job, giới hạn ảnh/output, không chạy OCR và VLM cùng lúc. GPU offload và memory budget chỉ được chốt sau phép đo thật.
- Phương án khác: projector Q8 nhẹ hơn nhưng cần benchmark sai lệch riêng; không nằm trong ba file đề xuất. Server nội bộ nhiều RAM là phương án vận hành sau này, hiện tuân theo Q-025 chạy tại máy này. Transformers/Torch/Paddle thêm stack lớn và footprint cao hơn; chưa đề xuất cài.
- Dữ liệu ảnh là đầu vào không tin cậy. CLI nhận file crop đã chuẩn hóa trong workspace tạm; không mở HTTP public, không tool calling/remote URLs, không tự tải theo model name. Chỉ output schema facts/interpretations/uncertainties có nguồn, không coi model tự báo confidence là xác minh số liệu.
- Nếu backend/driver/giấy phép/hash/advisory không phù hợp hoặc vượt RAM/VRAM, dừng phần inference, giữ nguyên pipeline hiện có và báo đúng nguyên nhân. Không tải bản khác hoặc đổi model âm thầm.
- Tiếp tục phần schema/nguồn/layout độc lập khi Q-029 chưa được chốt. OCR tiếng Việt còn lỗi cần benchmark/cải thiện riêng; VLM không mặc nhiên giải quyết chất lượng OCR.
