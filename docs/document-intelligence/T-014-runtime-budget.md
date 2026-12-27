# T-014 · Lượt thử model thật trong ngân sách hiện tại

Model/runtime Q-029 hiện có, không thêm artifact. Ba lượt sau đã qua admission và chạy executable thật với biểu đồ giả; cả ba không có JSON trả lời và exit4294967295, không đạt acceptance:

| Run | Cấu hình | Peak job commit | Kết quả |
|---|---|---:|---|
| chart-smoke-1798399478205960300 | GPU mặc định | 2.134.040.576 byte | Vulkan allocation819.376.128 byte thất bại, ErrorOutOfDeviceMemory |
| chart-smoke-1798399519597283800 | GPU, --no-host | 2.133.975.040 byte | Không có JSON, cấp phát thất bại |
| chart-smoke-1798399543209699100 | Projector CPU | 1.629.536.256 byte | GGML_ASSERT(buffer), không có JSON |

Giữ Windows Job2GiB, CPU90s/wall120s, host physical floor256MiB và commit floor1GiB. Lượt GPU đầu admission RAM1.307.090.944byte/GPU3977MiB; không còn chỉ là chặn admission. Không đủ bằng chứng quy lỗi hoàn toàn cho VRAM hoặc Job: các peak gần2GiB ở GPU, còn projector CPU vẫn thất bại. Log chi tiết giữ local trong artifacts/T-014/local-runtime theo run ID. Harness hỗ trợ hai tùy chọn --no-host-buffer, --projector-cpu đã được binary help xác nhận; không thay model hoặc giới hạn mặc định.

Đề xuất Q-035: xin phép một lượt dev giả với trần commit riêng harness3GiB, giữ host floor và mọi giới hạn khác; mục đích phân biệt giới hạn Job với lỗi backend, không cam kết thành công. Có thể làm máy paging/chậm; dừng ngay theo floor. Phương án khác là giữ2GiB và đổi môi trường có tài nguyên/driver thích hợp, hoặc thẩm định artifact nhẹ hơn riêng trước khi xin cài. ADR-012 yêu cầu dừng khi vượt ngân sách nên chưa tăng trần. T-014 và toàn Master chưa hoàn tất.
