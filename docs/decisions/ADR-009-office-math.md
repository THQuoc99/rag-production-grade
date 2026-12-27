# ADR-009 · Công thức DOCX từ OMML sang MathML

25/12/2026 · T-012 · **Đề xuất, chờ Q-027**, chưa chạy stylesheet.

Máy có tài nguyên C:\\Program Files\\Microsoft Office\\root\\Office16\\OMML2MML.XSL,115781byte,SHA2568072257af5ccaf5c92cda3fb734f171d4414582625dbeade07ec9044ea8f8024. Kiểm XML tĩnh có50template, không include/import hoặc khai báo extension. [Artifact](../../artifacts/document-intelligence/20261225/installed-office-math-review.json). File tồn tại/hash không chứng minh license, độ đúng mọi công thức hoặc an toàn toàn bộ transform.

P9: repo đã có lxml qua python-docx và Office resource local, không cần cài gói mới hoặc chạy Word COM. [Microsoft MathML](https://learn.microsoft.com/office/math/mathml) mô tả định dạng/giới hạn chuyển đổi; [EASA](https://www.easa.europa.eu/en/faq/136270) mô tả dùng OMML2MML.XSL có trong Office để chuyển OMML bằng XML-DOM/XSLT. Không sao chép stylesheet proprietary vào repo hoặc phân phối nó. Chưa lấy bản XSL từ web hay một gói port không rõ quyền phân phối.

Đề xuất dùng resource Office hiện có **chỉ khi được duyệt**, theo giấy phép người vận hành. Adapter local tùy chọn có path/hash do admin cấu hình; không bắt Office là dependency mặc định toàn deployment. Khi thiếu/hỏng/hash đổi thì báo cần cấu hình/chặn công thức, không bỏ công thức hoặc nối số thành chuỗi sai. Không cài Office, không gọi tiến trình Word, macro, COM, Internet hoặc đổi file nguồn.

lxml transform phải parser no-network/no-entities và XSLTAccessControl.DENY_ALL, input/output/node/depth/time bounds. Chỉ nhận OMML từ DOCX đã qua preflight. Kết quả MathML được validate allow-list, không script/link/URL/annotation-xml tùy ý, UI render bằng phần tử/text allow-list, không raw HTML. Lưu original OMML hash/part/elementpath với normalized MathML và plain representation không làm mất cấu trúc. Tách conversion quality với semantic correctness/human review; sourceversion/modelprofile gắn converterhash.

Tradeoff: local có thể tận dụng nhanh, nhưng resource gắn bản Office và cần quyền sử dụng; khả năng chuyển tới máy không Office phải provision converter được duyệt khác. Phương án khác là khảo sát codec mở thay thế (chưa chọn/cài), thêm thời gian/verification nhưng giảm ràng buộc Office. Không tự chuyển sang service ngoài hoặc OCR toàn DOCX.

Phải đo thật và kiểm fractions/subscript/superscript/root/matrix/operators/mixedinline/Unicode, no-network/hashmissing/malformed/timeout/source refs và UI safe render trước công bố support. Q-027 mới chỉ duyệt tái dùng resource, không duyệt rollout thật hoặc tự coi kết quả là đúng tuyệt đối.
