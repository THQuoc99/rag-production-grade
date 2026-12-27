# Chọn kiến trúc từ yêu cầu

Bắt đầu từ một luồng trong [SPEC](../docs/spec.md). Ghi lựa chọn vào [kiến trúc](../docs/architecture.md) và quyết định quan trọng vào [ADR](../templates/decision.md). Dùng lại quy ước hoạt động tốt trong repo cũ.

## Câu hỏi quyết định

| Dấu hiệu trong yêu cầu | Đề xuất đầu tiên và lý do | Khi nên chọn cách khác |
|---|---|---|
| Một người hoặc đội nhỏ, nghiệp vụ vừa, triển khai cùng lúc | Một ứng dụng chia module theo tính năng để dễ chạy và đổi giao diện. | Tách dịch vụ khi có ranh giới dữ liệu, chủ sở hữu và nhu cầu triển khai độc lập có bằng chứng. |
| Công cụ chạy một tác vụ, không có lưu trữ | Một entry point, hàm nghiệp vụ thuần và kiểm tra đầu vào. | Thêm service hoặc adapter khi có nghiệp vụ dùng chung hoặc tích hợp bên ngoài. |
| Logic nghiệp vụ cần kiểm thử tách khỏi DB hoặc nhà cung cấp | Đặt use case và hợp đồng ở lõi. Adapter thực hiện truy vấn hoặc gọi SDK ở ngoài. | Với CRUD đơn giản, tránh interface chỉ chuyển nguyên một lời gọi. |
| Tác vụ dài hoặc có thể chạy lại như nhập tài liệu | Chỉ tách worker khi đã biết giới hạn chờ. Dùng job ID, trạng thái và cách xử lý trùng. | Giữ đồng bộ nếu thời gian đo được phù hợp và không cần chạy nền. |
| Giao diện dùng web và mobile chung backend | Thống nhất hợp đồng API, lỗi và phiên bản. Đặt client theo tính năng. | Với một app offline, cân nhắc lưu cục bộ và chỉ thêm đồng bộ khi cần. |
| AI hoặc RAG có nhiều nguồn và model | Tách ingestion, retrieval, generation và eval ở mức module. Bọc model qua adapter để thay được. | Tách tiến trình hoặc hạ tầng vector khi có dữ liệu về tải, cách ly hoặc chất lượng. |

## Quyết định cần ghi

1. Chọn một yêu cầu thật và vẽ đường đi từ đầu vào đến đầu ra. Chỉ ra chỗ kiểm dữ liệu, kiểm quyền, ghi dữ liệu, ghi log và chuyển lỗi thành phản hồi.
2. Mỗi module có nhiệm vụ, giao diện, dữ liệu sở hữu, hướng import được phép, kiểm thử biên. Không để logic nghiệp vụ phụ thuộc trực tiếp HTTP, framework UI hoặc SDK.
3. Chọn nơi ghép các thành phần. Giữ một nguồn cho cấu hình và một cách mở ứng dụng. Ghi giới hạn giao dịch, xử lý lỗi, hủy và thử lại nếu có.
4. Ghi lựa chọn bị loại và dấu hiệu cần xem lại, ví dụ thời gian nhập tài liệu vượt giới hạn chờ đã chốt. Khi chưa có số đo, ghi cách đo thay vì tạo ngưỡng giả.
5. Kiểm cấu trúc bằng một ca đúng và một import sai có chủ ý trong fixture. Xem [bảy lớp](quality.md).

## Ví dụ ứng dụng hỏi đáp tài liệu

**Điều kiện giả định** — Một đội, một API FastAPI, tài liệu có quyền theo người dùng. Chọn ứng dụng chia module, không mặc định chia microservice.

| Vùng | Hợp đồng | Ranh giới cần giữ | Bằng chứng |
|---|---|---|---|
| API | Nhận câu hỏi và danh tính đã xác thực | Không gọi trực tiếp vector store hay LLM | Test schema, thiếu quyền và lỗi được ánh xạ |
| Hỏi đáp | Nhận câu hỏi, ngữ cảnh người dùng, trả lời cùng nguồn | Chỉ dùng interface truy xuất và sinh câu trả lời | Test nguồn hợp lệ, thiếu bằng chứng và lỗi model |
| Truy xuất | Trả đoạn và vị trí thuộc tập được phép | Lọc quyền trước khi chuyển ngữ cảnh cho model | Test hai người dùng với dữ liệu tách biệt |
| Adapter | Triển khai hợp đồng lưu trữ và model | SDK, cấu hình và timeout nằm ở đây | Test hợp đồng, hủy và phục hồi |

Đây là ví dụ mức cao vì có phân quyền và dữ liệu. Bổ sung kế hoạch và duyệt theo [quy trình task](task.md).
