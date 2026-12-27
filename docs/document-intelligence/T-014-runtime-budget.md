# T-014 · Lượt thử model thật trong ngân sách hiện tại

## Cấu hình ảnh 1024 token

Log của lượt256token có cảnh báo runtime: Qwen-VL cần tối thiểu1024image tokens cho grounding, đề nghị tăng min khi độ chính xác có vấn đề. Đây là yếu tố cấu hình cần sửa, chưa chứng minh là nguyên nhân duy nhất của A10/sai40. Harness nay mặc định1024min/max và cho chọn256chỉ để đối chứng; model và các giới hạn khác giữ nguyên.

Sau khi người dùng đồng ý thử: run `chart-smoke-1798400511391030100` dùng1024min/max, Job3GiB/no-host. Admission RAM1.802.297.344byte, nhưng dừng ở2,812s vì host physical234.385.408byte (~224MiB), trước khi có JSON; peak job commit1.295.675.392byte. Không có process model còn chạy. Chưa có kết quả1024token để so độ chính xác hoặc quy lỗi tài nguyên cho số token; lượt này dừng trong giai đoạn tải. Unit test kiểm cả hai flag nhận1024và ghi report, không dùng fake output làm chứng minh chất lượng model.

## Sau khi duyệt Q-035

Người dùng cho phép chạy thử và kill nếu không được. Chỉ override trần Job cho lần gọi, không sửa mặc định2GiB hoặc parser1GiB.

- Run `chart-smoke-1798400125359623800`: trần3GiB, sau5,343s host physical xuống171.417.600byte (~163,5MiB), harness đóng Job với stop_reason host_memory_floor. Không JSON hợp lệ; không còn process llama-mtmd-cli sau chạy.
- Sau khi RAM hồi phục, run `chart-smoke-1798400149480462400`: trần3GiB + no-host. CLI exit0 sau19,078s, không stop_reason; peak job commit2.812.497.920byte (~2,62GiB), minimum physical279.941.120byte (~267MiB). Có JSON thật: title/unit đúng, A=10 (sai, đáp án40), B=65/C=25 đúng. Uncertainties không rỗng; benchmark exit1 đúng vì không đạt tiêu chí số liệu. Không có process model còn chạy sau lượt này.

Kết luận: model đã inference được trên một hình giả khi có đủ RAM đầu vào và Job3GiB; không suy từ một cold sample thành ổn định tài nguyên hoặc chất lượng. Không gửi kết quả sai vào RAG, chưa hoàn tất T-014. Log chi tiết local theo từng run; chỉ báo cáo tổng hợp được xuất GitHub theo yêu cầu.

Model/runtime Q-029 hiện có, không thêm artifact. Ba lượt sau đã qua admission và chạy executable thật với biểu đồ giả; cả ba không có JSON trả lời và exit4294967295, không đạt acceptance:

| Run | Cấu hình | Peak job commit | Kết quả |
|---|---|---:|---|
| chart-smoke-1798399478205960300 | GPU mặc định | 2.134.040.576 byte | Vulkan allocation819.376.128 byte thất bại, ErrorOutOfDeviceMemory |
| chart-smoke-1798399519597283800 | GPU, --no-host | 2.133.975.040 byte | Không có JSON, cấp phát thất bại |
| chart-smoke-1798399543209699100 | Projector CPU | 1.629.536.256 byte | GGML_ASSERT(buffer), không có JSON |

Giữ Windows Job2GiB, CPU90s/wall120s, host physical floor256MiB và commit floor1GiB. Lượt GPU đầu admission RAM1.307.090.944byte/GPU3977MiB; không còn chỉ là chặn admission. Không đủ bằng chứng quy lỗi hoàn toàn cho VRAM hoặc Job: các peak gần2GiB ở GPU, còn projector CPU vẫn thất bại. Log chi tiết giữ local trong artifacts/T-014/local-runtime theo run ID. Harness hỗ trợ hai tùy chọn --no-host-buffer, --projector-cpu đã được binary help xác nhận; không thay model hoặc giới hạn mặc định.

Đề xuất Q-035: xin phép một lượt dev giả với trần commit riêng harness3GiB, giữ host floor và mọi giới hạn khác; mục đích phân biệt giới hạn Job với lỗi backend, không cam kết thành công. Có thể làm máy paging/chậm; dừng ngay theo floor. Phương án khác là giữ2GiB và đổi môi trường có tài nguyên/driver thích hợp, hoặc thẩm định artifact nhẹ hơn riêng trước khi xin cài. ADR-012 yêu cầu dừng khi vượt ngân sách nên chưa tăng trần. T-014 và toàn Master chưa hoàn tất.
