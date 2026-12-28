"""Non-sensitive, actionable diagnostics for failed ingestion jobs."""

GUIDANCE = {
    "gemini_rate_limited": "Gemini đang giới hạn quota. Chờ hoặc kiểm tra quota của project; không đổi key để vượt giới hạn. Chưa có nội dung VLM được duyệt; tệp đầu vào vẫn được giữ.",
    "gemini_keys_exhausted": "Tất cả key cấu hình đã bị từ chối xác thực. Quản trị viên cần kiểm tra hoặc thay key cục bộ; không gửi key qua giao diện hoặc log.",
    "gemini_transport_failed": "Không kết nối được Gemini hoặc đã hết thời gian chờ. Tệp đầu vào được giữ; chưa tạo nội dung để tra cứu.",
    "gemini_invalid_output": "Gemini trả nội dung không đúng hợp đồng. Chưa tạo bản nháp hoặc chỉ mục; cần kiểm tra lại bằng dữ liệu được phép.",
    "visual_review_required": "Bật quy trình review cho tenant thử nghiệm trước khi phân tích hình; không gửi ảnh ra ngoài khi chưa có review.",
    "external_vision_not_allowed": "Tenant chưa được cho phép gửi ảnh đến provider ngoài trong cấu hình thử nghiệm. Không có ảnh nào được gửi bởi lượt xử lý này.",
    "invalid_docx_sections": "Cấu trúc section hoặc liên kết đầu/chân trang trong DOCX không hợp lệ. Lưu lại tài liệu từ nguồn tin cậy, kiểm tra các section và tải lại.",
    "unresolved_docx_revision": "Tệp còn thay đổi được theo dõi, gồm nội dung di chuyển hoặc định dạng cũ. Chấp nhận hoặc từ chối các thay đổi trên bản được phép rồi tải lại; hệ thống giữ nguyên bản gốc.",
    "unsupported_docx_alternate": "Tệp chứa các bản biểu diễn thay thế chưa được hỗ trợ chọn nhánh. Xuất bản DOCX có nội dung tĩnh tương ứng từ nguồn tin cậy và giữ bản gốc để đối chiếu.",
    "unsupported_docx_symbol": "Tệp có ký hiệu mã hóa theo phông chữ chưa thể ánh xạ chắc chắn. Thay ký hiệu bằng ký tự Unicode đúng nghĩa trên bản được phép rồi tải lại.",
    "unsupported_docx_math_construct": "Công thức có cấu trúc OMML chưa hỗ trợ chiếu an toàn. Giữ bản gốc; xuất lại công thức thành phân số, chỉ số, căn hoặc phép toán cơ bản được hỗ trợ, rồi kiểm tra bản xem trước.",
    "invalid_docx_math": "Cấu trúc công thức trong DOCX không hợp lệ. Lưu lại DOCX từ nguồn tin cậy và kiểm tra công thức trước khi tải lại.",
    "docx_math_limit": "Công thức vượt giới hạn cấu trúc hoặc dung lượng. Chia công thức thành biểu thức nhỏ hơn trên bản được phép.",
    "structural_block_limit": "Chia khối mã, hàng bảng, danh sách, trích dẫn, chú thích hoặc công thức quá dài thành các khối có địa chỉ rõ ràng, không vượt 900 ký tự mỗi khối.",
    "ocr_required": "Cung cấp bản PDF có lớp chữ đầy đủ. Hệ thống hiện không chạy OCR.",
    "encrypted_pdf": "Gỡ mật khẩu trên bản được phép sử dụng rồi tải lại.",
    "invalid_pdf": "Xuất lại PDF từ tài liệu gốc và thử lại.",
    "txt_structure_limit": "Cấu trúc câu hoặc danh sách vượt giới hạn xử lý. Chia tệp thành các phần có nguồn rõ ràng.",
    "field_cache_missing": "Tệp thiếu kết quả field đã lưu. Dùng bản có giá trị field tĩnh hoặc đã lưu đầy đủ từ nguồn tin cậy.",
    "invalid_docx_field": "Cấu trúc field không đầy đủ hoặc lồng nhau không hợp lệ. Xuất lại bản DOCX từ nguồn tin cậy.",
    "unsupported_docx_field": "Kiểu field chưa được hỗ trợ. Cung cấp nội dung tĩnh tương ứng và giữ bản gốc để đối chiếu.",
    "docx_field_limit": "Số lượng, độ lồng hoặc mã field vượt giới hạn xử lý. Chia tài liệu thành phần có nguồn rõ ràng.",
    "invalid_docx": "Lưu lại dưới dạng DOCX hợp lệ rồi tải lại.",
    "unsupported_table": "Dùng bảng đơn giản, giữ đầu cột và bỏ ô gộp hoặc bố cục bảng phức tạp.",
    "unsupported_docx_content": "Xuất nội dung trong hình, hộp văn bản hoặc thay đổi chưa chấp nhận thành tài liệu có chữ đầy đủ.",
    "active_content": "Loại bỏ macro, nội dung nhúng hoặc hành động tự chạy rồi tải lại bản sạch.",
    "unsafe_docx_package": "Xuất lại DOCX từ ứng dụng tin cậy.",
    "unsafe_xml": "Xuất lại DOCX không chứa khai báo thực thể ngoài.",
    "docx_expansion_limit": "Giảm số thành phần hoặc dung lượng sau giải nén của DOCX.",
    "invalid_doc_input": "Tệp DOC không hợp lệ hoặc vượt giới hạn xử lý.",
    "converter_unavailable": "Bộ chuyển đổi DOC local chưa được cấu hình hoặc Docker không khả dụng.",
    "converter_timeout": "Bộ chuyển đổi DOC vượt thời gian xử lý; thử lại sau hoặc chuyển sang duyệt thủ công.",
    "converter_failed": "Không thể chuyển tệp DOC an toàn. Giữ nguyên bản gốc và gửi tệp để kiểm tra.",
    "converter_output_limit": "Bản chuyển đổi DOC vượt giới hạn dung lượng.",
    "converter_sandbox_unverified": "Không xác minh được cấu hình cô lập của bộ chuyển đổi DOC.",
    "converter_cleanup_failed": "Không xác nhận được container chuyển đổi đã dừng và được dọn.",
    "page_limit": "Chia tài liệu thành các tệp tối đa 300 trang, không bỏ trang có nội dung.",
    "pdf_ocr_page_limit": "Tệp có hơn 8 trang cần OCR trong một lượt. Chia thành các tệp tối đa 8 trang cần OCR, giữ thứ tự trang và kiểm từng bản trước khi duyệt.",
    "pdf_render_pixel_limit": "Tổng vùng PDF cần OCR vượt giới hạn 12 triệu pixel mỗi lượt. Chia tài liệu thành các phần nhỏ hơn, giữ thứ tự trang và kiểm từng bản trước khi duyệt.",
    "too_many_characters": "Chia tài liệu thành các phần không vượt một triệu ký tự trích xuất.",
    "invalid_chunk_count": "Chia tài liệu thành các phần không vượt 3.000 đoạn.",
    "schedule_conflict": "Kiểm tra lịch hiệu lực đang có trước khi tải bản thay thế.",
    "parser_timeout": "Giản lược bố cục hoặc chia tài liệu thành các phần nhỏ hơn.",
    "parser_resource_limit": "Giảm độ phức tạp hoặc dung lượng giải nén rồi thử lại.",
    "empty_document": "Kiểm tra tài liệu có nội dung chữ đọc được.",
}


def diagnostics(error):
    if not error:
        return None
    code, *details = error.split(":")
    pages = [
        int(item[5:])
        for item in details
        if item.startswith("page=") and item[5:].isdigit()
    ]
    return {
        "code": code,
        "pages": pages,
        "remediation": GUIDANCE.get(
            code, "Kiểm tra định dạng và nội dung tệp trước khi thử lại."
        ),
    }
