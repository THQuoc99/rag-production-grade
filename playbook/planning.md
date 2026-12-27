# Từ SPEC đến task có thể nghiệm thu

**Đầu ra mong muốn** · Biết việc đầu tiên nên làm, vì sao chọn việc đó, cách kiểm tra và những việc còn phải chờ. Người dùng chỉ cần nêu mục tiêu. AI chọn các bước [P22–P25](prompts.md) theo tình huống.

## 1. Khi nào lập kế hoạch?

| Điểm vào | AI thực hiện | Điểm dừng |
|---|---|---|
| Dự án mới · P01 | Chốt SPEC, làm rõ quyết định chặn khung. Nếu được yêu cầu dựng khung, P14 chọn công nghệ, đề xuất skill, tạo và chạy thử. P22 lập kế hoạch phần nghiệp vụ trước khi triển khai. | Nếu chỉ giao lập kế hoạch, bỏ qua tạo code. Nếu chỉ giao dựng khung, bàn giao khung và một task nháp. |
| Repo có sẵn · P02 | Kiểm kê hiện trạng và việc dở. P22 ở bước 8 chỉ lập kế hoạch cho phần còn thiếu hoặc cần kiểm lại. | Chỉ cập nhật tài liệu, chưa sửa code. Đề xuất một module thí điểm, chờ xác nhận kế hoạch. |
| Yêu cầu mới, phản hồi, phiên sau | Phản hồi chưa rõ dùng P18. Nếu phạm vi đã đổi, dùng P25. Nếu chỉ mở lại phiên cũ, P12 đối chiếu trước khi dùng P23. | Không lập lại backlog chỉ vì đổi phiên. Dùng P21 trước P12 khi nhận bàn giao phiên dài. |

## 2. Chia đến đâu là đủ?

**Một kết quả, một cách nghiệm thu** · Giữ một task. Ví dụ đổi thông báo khi tệp rỗng, kiểm đúng thông báo và xác nhận tệp hợp lệ vẫn xử lý được. Các bước sửa, viết test và review là checklist của cùng task. Nếu có task tương đương, cập nhật ngay task đó.

**Nhiều kết quả hoặc phụ thuộc** · Chia theo khả năng có thể chạy thử độc lập. Một mốc có thể gồm nhiều tính năng. Mỗi tính năng có thể cần vài task. Việc con cùng tiêu chí nằm trong checklist. Tách ID mới khi kết quả, thứ tự bắt buộc, phạm vi phê duyệt hoặc cách nghiệm thu khác nhau. Tránh chia một tính năng thành các việc “viết code”, “test”, “review” nếu không thể nghiệm thu riêng.

**Thiếu thông tin** · Chỉ hỏi 1–3 câu quan trọng mỗi lần, kèm đề xuất, lý do và lựa chọn khác. Ghi mã Q vào [sổ câu hỏi](../docs/questions.md). Phần đã rõ vẫn được lập kế hoạch. Yêu cầu chưa đủ dữ kiện giữ ở mốc tương lai hoặc trạng thái Bị chặn. Không tự đặt thời hạn, người phụ trách hay xác nhận.

## 3. P22 tạo những gì?

1. Đối chiếu [SPEC](../docs/spec.md), code, test, quyết định, dữ liệu Git và các phiếu cũ. Mỗi REQ trong phạm vi phải có AC kèm task, bằng chứng đã đạt hoặc lý do hoãn. Nếu chỉ có một task, lưu đối chiếu trong phiếu. Nếu có nhiều mốc, dùng [lộ trình](../docs/roadmap.md).
2. Cập nhật [backlog](../docs/backlog.md) theo ID. Mỗi dòng gắn một mã task bền vững, mục tiêu, mốc, REQ, ưu tiên, rủi ro, phụ thuộc và trạng thái. Tôn trọng sổ hiện có của repo, tránh lập hai nguồn trạng thái cạnh tranh. Nếu dùng hệ thống quản lý riêng, ghi liên kết và cách đối chiếu thay cho sao chép cả bảng.
3. Tạo phiếu cho từng task cụ thể. Từ thư mục gốc, dùng lệnh dưới đây với ID còn trống hoặc sao chép [mẫu](../templates/task.md) vào docs/tasks/. Lệnh chỉ tạo khung phiếu, AI điền nội dung và cập nhật bảng. Nếu đã có ID, đọc và hợp nhất, không tạo lại. Giữ nguyên phần đã được duyệt và lịch sử.
4. Kiểm tra mã trùng, phụ thuộc thiếu, tự phụ thuộc và vòng lặp. Trong kế hoạch nháp, đề xuất thứ tự và một việc có thể bắt đầu sau khi được phép. Ghi căn cứ thật khi người dùng duyệt. Nếu được phân quyền sẵn cho phạm vi đó thì dùng căn cứ đã có.
5. Liệt kê phần đã kiểm, chưa xác minh, việc hoãn và câu hỏi quyết định. Khi không có quyền ghi, trả nội dung theo đường dẫn và nói rõ chưa tạo file.

```sh
python tools/vibe.py task T-001 "Đổi thông báo khi tệp rỗng" --risk low
python tools/plan.py check
python tools/plan.py next
```

Sau lệnh tạo phiếu, thay các ô mẫu rồi thêm dòng tương ứng vào bảng. Ví dụ dưới đây minh họa một việc độc lập. Các mã chỉ là ví dụ và phải được đổi theo repo.

```text
| T-001 | — | REQ-01 | Báo đúng lỗi tệp rỗng | P1 | Thấp | — | Nháp | Chờ chốt câu thông báo |
```

Hai lệnh cuối chỉ đọc bảng Markdown theo mẫu v1.6 và đối chiếu tệp task. Có thể dùng quy trình thủ công nếu repo dùng cấu trúc khác. Công cụ không hiểu nội dung SPEC, không kiểm tra tính xác thực của phê duyệt và không khởi chạy agent.

## 4. P23 chọn việc và P24 chốt kết quả

- Ưu tiên việc đang làm hợp lệ. Với việc mới, chỉ xét **Sẵn sàng** khi mục tiêu và AC đã rõ, đủ quyền, không có câu hỏi chặn và các phụ thuộc đã **Hoàn tất**. Mức Cao cần kế hoạch, điều kiện dừng, cách hoàn tác và người duyệt theo [quy trình task](task.md).
- P0 trước P1 trước P2. Cùng mức thì ưu tiên việc mở đường cho nhiều task trực tiếp đang chờ, sau đó theo thứ tự bảng. Ưu tiên là mức cần làm sớm, rủi ro là mức kiểm soát. Việc P0 vẫn có thể bị chặn.
- Người dùng chỉ hỏi “làm gì tiếp?” thì dừng ở đề xuất. Khi có căn cứ duyệt và mọi phụ thuộc đã đạt, chuyển từ Nháp sang Sẵn sàng ở cả phiếu và bảng. Khi đã giao triển khai, cập nhật phiếu, backlog và [trạng thái](../docs/status.md). Dùng P03, P16, P13 khi quy tắc P9 áp dụng, rồi P04 hoặc P06. Giữ quyền chỉ đọc nếu được giao review.
- P24 ghi nhận bằng chứng trên đúng bản mã sau P05 và P10, kèm P19 khi có người kiểm riêng. Thiếu bằng chứng thì chưa hoàn tất. Khi có lỗi, sửa đúng phạm vi rồi kiểm lại. Đã đạt nhưng còn chờ phê duyệt thì ghi Chờ duyệt. Mở lại P23 nếu còn việc được giao. Nếu hết việc đã duyệt, bàn giao và dừng.
- Nếu việc chưa xong bị chặn, lưu trạng thái trước đó và cách gỡ. Khi đủ điều kiện, cập nhật lại sau khi kiểm tra. Không tự chuyển sang task ngoài quyền. Ghi rõ khác biệt nếu phiếu, Git và bảng chưa khớp.

## 5. P25 khi SPEC đổi

So với bản đã chốt, ghi thay đổi, lý do, ảnh hưởng tới AC, mốc, task và test. Giữ lịch sử ID cũ. Với phần đã bàn giao, tạo task mới nếu tiêu chí thay đổi. Khi cần thay một task, ghi mã thay thế, rà lại từng phụ thuộc và chỉ đổi sau khi có căn cứ. Tạm ngừng các việc phụ thuộc vào quyết định mới. Sau khi chốt, chạy lại P22 trên phần thay đổi rồi P23. Nếu chưa có ứng viên, trả lý do cụ thể.

## 6. Ví dụ minh họa · Tìm kiếm trong PDF

Giả sử SPEC đã chốt việc nhập PDF và tìm theo nội dung. P22 đề xuất hai mốc, M1 cho phép nhập và đọc văn bản, M2 cho phép tìm kiếm và xác minh nguồn. Ví dụ sau minh họa trạng thái sau khi người phụ trách giao mốc đầu, không phải dữ liệu sẵn có trong repo.

| Task | Mốc · Yêu cầu | Kết quả kiểm được | Phụ thuộc | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|
| T-001 | M1 · REQ-01 | Nhận PDF hợp lệ và báo lỗi tệp rỗng | — | P0 | Sẵn sàng |
| T-002 | M1 · REQ-02 | Đọc được từng trang, giữ đúng số trang | T-001 | P0 | Nháp |
| T-003 | M2 · REQ-03 | Tìm đoạn văn và trả đúng trang nguồn | T-002 | P1 | Nháp |
| T-004 | M2 · REQ-04 | Đo kết quả tìm kiếm theo bộ câu hỏi có đáp án | T-003 | P1 | Bị chặn |

**Phiếu T-002 rút gọn** · Với PDF thử có hai trang, khi trích xuất thì đoạn ở trang 2 phải mang số trang 2. Với trang chỉ có ảnh, trả trạng thái cần OCR nếu đó là quy ước đã chốt. Gắn AC-02 với test mẫu, chỉ sửa module trích xuất cùng test. Lưu kết quả trong phiếu. Đánh giá rủi ro dữ liệu và quyền trước khi làm.

P23 đề xuất T-001. Nếu P24 ghi T-001 còn chờ duyệt, T-002 chưa thể bắt đầu. Sau khi T-001 đạt, xét lại điều kiện T-002. T-004 còn chờ bộ đáp án, cần ghi ai cung cấp và khi nào xem lại nếu đã biết.

**Repo có sẵn** · Nếu T-001 và T-002 đã được kiểm ở bản hiện tại, ghi bằng chứng trong đối chiếu phạm vi. Không mở lại hai việc đã xong. Nếu T-003 là việc mới đầu tiên, dẫn bằng chứng phần trích xuất trong phiếu thay vì trỏ tới ID không tồn tại. Nếu có code nhưng chưa chứng minh đúng, tạo việc kiểm lại trước khi quyết định viết thêm.
