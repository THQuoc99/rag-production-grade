---
name: rag-engineering
description: Dùng khi làm RAG, đánh giá retrieval, trích dẫn hoặc thay model và chỉ mục.
---
# rag-engineering

1. Xác định dữ liệu cho phép, quyền của tài liệu và phần nào được gửi cho nhà cung cấp. Lập bộ câu hỏi có nguồn đúng, thiếu nguồn và khác quyền.
2. Đánh giá tách ingestion, chia đoạn, retrieval, reranking nếu có và sinh câu trả lời. Đo Recall@k cùng chất lượng trích dẫn trên cùng tập.
3. So với đường cơ sở, ghi model và phiên bản dữ liệu, thời gian và chi phí. Từ chối kết luận khi thiếu bằng chứng.
4. Kiểm lọc quyền, cập nhật và xóa tài liệu, dữ liệu truy xuất không trở thành lệnh. Báo lỗi theo bước và ca hồi quy.
