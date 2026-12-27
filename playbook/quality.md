# Chọn cách kiểm soát chất lượng

**Nguồn** · Mục 1–4, 7.1, 8 và 12.8 · trang 4–9, 14–15, 20.

**PHẢI** là điều kiện để merge hoặc chuyển giai đoạn. **NÊN** là khuyến nghị mạnh, bỏ qua cần ghi lý do. **CÓ THỂ** tùy rủi ro và quy mô. Các ngưỡng số là mốc khởi đầu cần hiệu chỉnh. Mục tiêu là code có thể kiểm tra được trong repo và CI dù thay model.

## Chín nguyên tắc gắn với hành động

| ID | Khi gặp tình huống này | Việc cần làm |
|---|---|---|
| P1 | Có mẫu cũ trong vùng AI sẽ sửa | Xóa hoặc chuyển mẫu cũ trước khi giao triển khai. |
| P2 | API cho phép dùng sai | Thu hẹp giao diện, biểu diễn trạng thái hợp lệ bằng type. |
| P3 | Phải sửa lỗi do agent | Để lại kiểm tra tự động. Lần hai dùng [bảng chẩn đoán](recurrence.md). |
| P4 | Báo hoàn thành | Yêu cầu kết quả lệnh và hành vi app quan sát được. |
| P5 | Mỗi lần đổi code phải chạy nhiều bước | Gom vào một lệnh dùng chung với CI và đo thời gian. |
| P6 | Muốn thêm lời nhắc | Đưa phần kiểm tự động được vào tool. Đo phần còn lại bằng eval, bỏ hướng dẫn kém hiệu quả. |
| P7 | Muốn thêm nhiều agent | Xử lý lỗi trong một vòng tác vụ trước, xem xu hướng nhiều tuần. |
| P8 | Đổi AI | Giữ nguyên test, CI và bằng chứng thuộc dự án. |
| P9 | Việc lạ, phức tạp, bài toán đã có giải pháp phổ biến hoặc thêm phụ thuộc | [Khảo sát có giới hạn](reuse-first.md) trước khi thiết kế. |

## Năm tầng dùng để chọn nơi sửa

1. **Codebase.** Thiết kế lại type, module hoặc dữ liệu để hành vi sai không diễn đạt được. Chi phí lặp lại thấp nhất.
2. **Phân tích tự động.** Nếu vẫn viết sai được, dùng compiler, lint, kiểm tra import, test và CI để chặn ngay.
3. **Kiểm chứng.** Với hành vi động, thêm kiểm tra lúc chạy, tính chất hoặc mô hình. Lưu phản ví dụ.
4. **Chỉ dẫn.** Khi ba tầng trên chưa xử lý được phán đoán, viết quy tắc ngắn hoặc skill và kiểm tra bằng A/B.
5. **Con người.** Duyệt ý định, tác động và phần rủi ro cao. Kiểm tra tự động không thay thế người duyệt bắt buộc.

Ví dụ hai cờ `loading` và `success` có thể cùng đúng. Thay bằng một kiểu phân biệt `idle | loading | success(data) | error(reason)`. Viết test “gửi lại khi đang tải không sinh hai yêu cầu”. Chỉ thêm lời nhắc nếu vẫn còn một quyết định nghiệp vụ chưa thể tự kiểm.

## Bảy lớp dùng để triển khai

### L1 · Cấu trúc code

**Phải** bật type chặt nhất phù hợp ngay từ đầu hoặc theo từng thư mục cũ. Dùng schema cho API, form, file và biến môi trường ở biên, bên trong dùng type. Tách module một trách nhiệm, thư mục cấp cao theo ranh giới. Loại dead code và ví dụ cũ trước khi cấm. **Nên** che chi tiết sau giao diện nhỏ, giới hạn API dễ dùng sai trong adapter, dùng codemod AST cho thay đổi lớn.

**Đạt khi** cấu hình type có hiệu lực, vùng đã chuyển không còn ví dụ lỗi thời và [bảng luật](../docs/rules/README.md) chỉ rõ cách thay.

### L2 · Phân tích tĩnh

**Phải** có type check, lint, kiểm định dạng, luật cho từng pattern cấm, đồ thị import, chu trình, export không dùng và dead code trong verify/CI. Chặn disable và nới cấu hình nếu chưa có phê duyệt. Thông báo vi phạm chỉ cách sửa và đường dẫn luật. Giới hạn comment theo [quy ước](recurrence.md).

**Đạt khi** ví dụ sai thất bại với thông báo đúng, ví dụ hợp lệ qua. Kiểm cả trường hợp đổi alias và import gián tiếp nếu công cụ hỗ trợ.

### L3 · Kiểm thử

**Phải** có integration và E2E đường chính, test hồi quy cho từng lỗi sửa. Với lỗi và logic có tính chất rõ, viết ca đỏ tái hiện trước. **Nên** chọn phép kiểm theo mục tiêu.

| Muốn phát hiện | Phép kiểm | Minh họa |
|---|---|---|
| Định dạng đầu ra thay đổi | Golden hoặc snapshot | Đối chiếu báo cáo đã chuẩn hóa thời gian. |
| Vi phạm bất biến với dữ liệu biên | Property-based và fuzz | Mọi tổng thời lượng hợp lệ bằng tổng các phiên. |
| Sai lệch khi tối ưu hoặc thay cách làm | Differential | So phiên bản cũ và mới trên cùng dữ liệu. |
| Hai service hiểu API khác nhau | Contract | Khóa tên trường, kiểu và lỗi dự kiến. |
| Bộ test vẫn xanh dù code sai | Mutation định kỳ | Đổi `<` thành `<=` và xem test nào phát hiện. |

**Đạt khi** E2E cốt lõi xanh trên CI, lỗi sản xuất đã sửa đều có test chặn tái diễn.

### L4 · Kiểm chứng hình thức

**Phải** liệt kê vùng rủi ro cao trong [kiến trúc](../docs/architecture.md). Ghi tiền điều kiện, hậu điều kiện và bất biến. Với từng vùng cao, lưu mô hình, chứng minh hoặc contract cùng kết quả. Tính năng nhiều trạng thái chưa có kiểm chứng hình thức phải có tối thiểu [statechart](../templates/statechart.md). Mức cao vẫn cần property test và mô hình hoặc contract.

**Nên** chọn TLA+ cho đồng thời hoặc nhiều thiết bị, Lean/Coq cho thuật toán nhỏ quan trọng, Z3 cho ràng buộc và phản ví dụ. Có thể sinh tương tác UI ngẫu nhiên để kiểm bất biến.

**Đạt khi** reviewer thấy được phạm vi đã kiểm, kết quả và giả định còn lại. Sơ đồ không tự chứng minh tính đúng.

### L5 · Runtime

**Phải** có assertion, bất biến, log và trace đủ tái hiện. Che dữ liệu nhạy cảm. Mỗi luồng có feature map, đường vào, kỳ vọng và bằng chứng từ app chạy thật. Mức vừa trở lên dùng flag và canary. Luôn có cách rollback. **Nên** đóng gói driver thành CLI có test. Với hệ thống phức tạp, lưu và phát lại sự kiện hoặc dùng mô phỏng xác định.

**Đạt khi** agent tái hiện được hành trình, lưu chứng cứ và thực hiện được diễn tập hoàn tác trong vài phút.

### L6 · Phản hồi

**Phải** có một lệnh verify thống nhất, CI bắt buộc, môi trường tái lập, phiên bản và lockfile, sandbox cho mã lạ, quét lỗ hổng và giấy phép. Mỗi phụ thuộc mới phải có quyết định. **Nên** hướng tới dưới 5 phút cục bộ và dưới 15 phút trên CI.

**Đạt khi** cùng đầu vào cho cùng kết quả trên hai môi trường. Lỗi phải trả mã khác 0, chỉ ra bước và cách chạy lại.

### L7 · Phán đoán

**Phải** giữ chỉ dẫn chính ngắn, khoảng 60 dòng trở xuống. Chuyển điều tự động hóa được vào type, lint hoặc test rồi xóa lời nhắc trùng. Đo hướng dẫn, skill, prompt quan trọng bằng [eval](../evals/README.md). Mức cao do người review. **Nên** audit định kỳ.

**Đạt khi** mỗi quy tắc còn lại có mục đích cần phán đoán, bằng chứng eval và người bảo trì.
