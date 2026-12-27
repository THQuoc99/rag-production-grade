# ADR-010 · Cấu trúc native và kết quả field được lưu

25/12/2026 · T-012 · Đang triển khai trong Q-024, không thêm dependency hoặc skill.

## P9 và cách lưu nguồn

Dùng python-docx/lxml/ZIP/XML hiện có cho DOCX; stdlib cho TXT. Không cần cài một NLP framework chỉ để nhận diện ký hiệu cơ bản. charset-normalizer là preferred candidate trong Master11, không bắt buộc: tiếp tục decoding BOM/encoding strict đã duyệt, không đoán hoặc thay ký tự lỗi.

Canonical thêm trường optional, không ghi lại snapshot cũ. SourceLocation giữ thông tin nguyên bản part/path/role/grid/notes/fields; original_text của ô là nội dung hiển thị trong nguồn máy, không được hiểu là ô đã được người dùng sửa. Correction vẫn giữ source reference và đánh dấu source_layer riêng.

TXT readerprofile đổi thành documents-text-v3/... khi nhận diện câu/tiêu đề/list. Upload business fingerprint và ID lịch sử không đổi; cache/reader mới có version riêng, không tự reparse/backfill dữ liệu cũ. Chỉ LF làm mốc dòng vật lý; U+2028 vẫn là ký tự, không làm lệch dòng so viewer và offset. Không tạo source page từ marker ngắt trang.

## Sentence/list metadata

TextStructure nằm trên CanonicalBlock, không đặt các span của nội dung hiện tại lên SourceReference gốc. Span dùng code point của text đã chuẩn hóa; validator kiểm giới hạn/thứ tự. Khi human sửa text, recompute span cho block đó; machine snapshot và source refs không đổi.

Sentence detection là quy tắc dấu câu/abbreviation nhẹ có giới hạn, không phải lời hứa phân đoạn ngôn ngữ hoàn hảo. Heading/list chỉ nhận marker rõ, giữ nguyên chữ/ký hiệu; marker inference có WARNING để đối chiếu. Không tạo điểm confidence hoặc tự duyệt. T-015 tiếp tục token budget/structural/parent context, không coi metadata sentence là tokenizer model.

Heading rename/drop còn cập nhật context của descendant dựa trên ID/thứ tự và ranh giới section gốc; cùng tên ở peer không bị đổi nhầm. Nội dung máy/source reference giữ nguyên, ngữ cảnh phục vụ là lớp đã hiệu chỉnh. Đây chưa phải toàn dependency graph/reparent từ reading-order ở T-014/T-016.

## Word fields và content controls

Chỉ lấy cache hiển thị, không chạy lệnh field, cập nhật ngày, tính biểu thức hoặc truy cập target. Field code và cached display được tách bằng state machine có nesting/size/association bounds. Kết quả trung gian trong instruction không vào text phục vụ. DDE/DDEAUTO/INCLUDETEXT/INCLUDEPICTURE/LINK/MACROBUTTON/GOTOBUTTON bị chặn; kiểu chưa biết, cache thiếu hoặc marker không cân bằng trả lỗi rõ.

Field provenance chỉ lưu loại, hash instruction, cache flag và XML path; không đưa nguyên instruction/operand ẩn vào text RAG. Quality WARNING buộc người duyệt đối chiếu cache. Wrapper content-control của row/cell/paragraph được duyệt theo thứ tự, không bỏ phần tử vì API high-level không liệt kê. Empty cell separators không được tạo thành fact; continuation giữ origin reference, không nhân đôi giá trị merged cell.

Công thức OMML cơ bản được chiếu thành chuỗi tuyến tính có nguồn; parser không tính giá trị và fail-closed với cấu trúc chưa hỗ trợ. Đây không phải bản render Word hoặc phép biến đổi lossless về layout. Hình ảnh/revision/converter còn các phần phụ thuộc; ADR-009/Q-027 chỉ là đề xuất Office XSLT, chưa được phép chạy. Chưa tuyên bố DOCX đầy đủ hoặc production-ready.

## Reader DOCX v3 · không làm mất hay trộn biểu diễn

`documents-docx-structure-v3/docx1.2.0` bổ sung phép chiếu `w:noBreakHyphen` thành U+2011 và `w:softHyphen` thành U+00AD. Cùng một tập text-leaf được dùng khi tách field instruction/cache và khi trích text; ký tự nằm trong instruction không rò vào nội dung hiển thị. Đây là quy ước biểu diễn text, không phải kết quả dựng trang hoặc suy mã glyph. Snapshot/ID cũ không được ghi lại, profile mới tách cache mới.

Ngày 26/12/2026, `documents-docx-structure-v4/docx1.2.0` bổ sung `section_refs` có section index và header/footer variant (`default`, `first`, `even`) vào source locator. Mỗi part được ghi một lần và liệt kê các reference section trực tiếp; parser không suy header được link kế thừa sang section khác nếu OOXML không có reference tường minh. Canonical field tùy chọn, strict-validated; snapshot cũ không backfill. Unit và HTTP canonical fixture kiểm hai header khác nhau ở hai section. Đây là quan hệ part reference, không phải bằng chứng header đang hiển thị theo first-page/even-page setting.

Cùng reader v4, table-row locator chỉ gom fields/hyperlinks/notes/formulas từ paragraph trực tiếp của các cell trong row. Nested table phát source row riêng nên metadata không được sao lên parent. `formula_locations` áp cùng visibility của field projection với text, tránh lưu provenance cho công thức trong instruction ẩn. RED test chứng minh row cha nhận nhầm hyperlink và formula từ nested row; targeted và full regression chạy sau sửa.

Theo [Microsoft về nonbreaking hyphen](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.nobreakhyphen?view=openxml-3.0.1) và [optional hyphen](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.softhyphen?view=openxml-3.0.1), hai phần tử có nghĩa ký tự riêng; bỏ chúng có thể nối sai mã định danh.

## Reader DOCX v5 · nội dung hiển thị của phantom OMML

P23 tiếp T-012, P9 tái dùng `docx_math`/python-docx đã có; đây là sửa phép chiếu native, không thêm thư viện hoặc stack. Theo [Open XML ShowPhantom](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.math.showphantom?view=openxml-3.0.1), `m:show` bằng 0/false/off ẩn phần `e`; khi bỏ thuộc tính hoặc bật thì nội dung được hiển thị. Reader trước đây phát `phantom(999HiddenValue)` trong cả hai trường hợp, tạo text/fact không có trong phần hiển thị.

`documents-docx-structure-v5/docx1.2.0` và `omml-linear-v2` giữ đúng nhánh hiển thị. Phantom bị ẩn không phát text; công thức hoàn toàn ẩn không tạo block/provenance hiển thị. Walker paragraph giao toàn bộ subtree công thức cho math projector, tránh đọc lại các Word run bên trong nội dung đã ẩn. Giới hạn depth/node kiểm trên toàn cây kể cả nhánh bị ẩn, output vẫn kiểm trong lúc emit; boolean không hợp lệ bị từ chối. Bộ duyệt dùng iterator để giữ stack theo độ sâu.

Không tự reparse/backfill hoặc sửa snapshot cũ. Canonical tiếp tục đọc `omml-linear-v1`; reader mới và cache mới dùng v5/v2. Nếu reprocess tài liệu, phải tạo revision mới qua luồng đã duyệt. Corpus/render fidelity rộng, các thuộc tính layout còn lại và Q-027 Office stylesheet vẫn chưa được nghiệm thu.

Canonical JSON Schema được sinh cùng Documents OpenAPI bằng `python -m scripts.export_documents_openapi`; `scripts.check_repo` kiểm schema xuất sẵn khớp model runtime. Đây là kiểm đồng bộ contract, không chứng minh fidelity nội dung; nội dung có unit RED/GREEN và HTTP upload→worker→review→approval→search→citation bằng DOCX tổng hợp.

## Reader DOCX v6 · kế thừa header/footer và cấu hình variant

P23/T-012 tái dùng loader/relationship/python-docx hiện có; logic nguồn tách vào `docx_sections.py`, không thêm dependency. Mỗi slot gồm role header/footer và variant default/first/even. Khi section thiếu reference, giữ definition trước đó của đúng slot; definition rỗng tường minh chặn kế thừa. [Microsoft về HeaderReference](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.headerreference) và [FooterReference](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.footerreference?view=openxml-3.0.1) mô tả cơ chế này. Với variant default, áp dụng [hành vi Word đã đính chính](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-oi29500/02af532c-6791-4f63-b4b2-cd20e58dce91): odd/default kế thừa odd/default, không đổi sang even.

Source `section_refs` có `inherited_from_section` trỏ section chứa definition và `enabled_by_settings` theo [titlePg](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.titlepage) / [evenAndOddHeaders](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.evenandoddheaders). Cờ bật nghĩa là cấu hình cho phép chọn variant; parser không biết section có bao nhiêu trang hoặc variant có thực sự được render. Part bị tắt ở mọi section không phát text phục vụ. Part được bật ở section sau vẫn giữ các reference trước đó cùng cờ false để không mất dấu nguồn.

Chặn duplicate slot/section properties, section terminal sai vị trí, boolean không hợp lệ, external/wrong-role/wrong-root relationship. Không tạo settings part khi nguồn thiếu. Giới hạn 3.000 section/reference mỗi part và 50.000 lượt reference khi dựng source locator để metadata không nhân lên vô hạn. Body source vẫn có section index, không có page/bbox giả.

Reader mới dùng `documents-docx-structure-v6/docx1.2.0`, OMML giữ v2. Hai trường mới optional để đọc snapshot v4/v5; origin kế thừa phải dương và nhỏ hơn section hiện tại. Không backfill/reparse; binary cũ với schema strict không được xem là reader rollback cho snapshot mới. 46 test targeted và harness `scripts.check_docx_sections` kiểm canonical/review/approve/search/citation, cùng file gốc nguyên byte. Harness ghi request/response giả qua ASGI/SQLite/in-memory store, chưa chứng minh TLS/PostgreSQL/S3/rendering Word.

Tracked insertion/deletion/move và property revision trả `unresolved_docx_revision`; không tự chấp nhận/từ chối thay đổi thay người có quyền. `mc:AlternateContent` trả `unsupported_docx_alternate` trước khi bỏ một nhánh block hoặc nối cả Choice và Fallback. `w:sym` trả `unsupported_docx_symbol` vì chưa có ánh xạ glyph theo phông đáng tin cậy. Các mã có hướng khắc phục qua `error_info` của job, không lộ raw XML/instruction. Đây là chặn nội dung chưa hỗ trợ, chưa phải hỗ trợ đầy đủ các cấu trúc ấy.

[Microsoft về tracked revisions](https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document) và [AlternateContent](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.alternatecontent?view=openxml-3.0.1) được đối chiếu cho chính sách này. Không thêm thư viện, skill hoặc schema. Chính sách tệp bị parser từ chối hiện vẫn loại quarantine và không cho tải qua file route; chỉ tệp đã tiếp nhận vào review mới có original lưu bất biến. Cần đối chiếu retention/malware/quota của các ca từ chối khi làm T-016/T-017, không nói đã giữ mọi tệp lỗi để tái xử lý.
